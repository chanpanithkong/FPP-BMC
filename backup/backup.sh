#!/bin/sh
# Encrypted backups of the database and the uploaded files (SRS SEC-26, NFR-35).
#   backup.sh         one full backup now and every 24 hours, and every change within about a minute
#   backup.sh once    one full backup, then stop
#
# A full backup is kampufarm_<time>.db.enc, .base.enc, .files.enc and .sig. The .sig file proves that nobody changed the others.
# The changes after it are in wal/<database>/ (database) and files_<time>.inc.enc (uploaded files).
# Without BACKUP_PASSPHRASE nothing can be opened, so keep a copy of it outside this server.
# /second is a second place for every file (BACKUP_SECOND_DIR). Only a copy on another machine survives the loss of this one.
set -eu
set -o pipefail
umask 077
. /usr/local/bin/lib.sh
MODE=${1:-service}
KEEP_DAYS=${BACKUP_KEEP_DAYS:-14}
SECOND=/second
SLOT=kf_backup
IN="$DIR/.wal-in"

if [ "${#BACKUP_PASSPHRASE}" -lt 16 ]; then
  echo "Backup stopped: BACKUP_PASSPHRASE must have at least 16 characters" >&2
  exit 1
fi
case "$BACKUP_PASSPHRASE" in change_me* | REPLACE_WITH*) echo "WARNING: BACKUP_PASSPHRASE still has its public example value. Set your own in .env" >&2 ;; esac
mkdir -p "$DIR" "$WAL" "$IN"
chmod 755 "$WAL"

# ---------------------------------------------------------------- the second place
two_places() { [ -d "$SECOND" ] && ! [ "$SECOND" -ef "$DIR" ]; }
finished() { (cd "$1" && find . -type f \( -name '*.enc' -o -name '*.sig' \) ! -path './.*/*' | sort); }
# Copies what the second place does not have yet, so a drive that was away catches up by itself.
copy_out() {
  two_places || return 0
  finished "$DIR" > "$DIR/.here-$MODE" && finished "$SECOND" > "$DIR/.there-$MODE" || return 1
  comm -23 "$DIR/.here-$MODE" "$DIR/.there-$MODE" | while read -r f; do
    mkdir -p "$SECOND/$(dirname "$f")" && cp "$DIR/$f" "$SECOND/$f.part-$MODE" && mv "$SECOND/$f.part-$MODE" "$SECOND/$f" || return 1
  done
}
forget_old() {
  for d in "$DIR" "$SECOND"; do
    [ "$d" = "$DIR" ] || two_places || continue
    find "$d" -maxdepth 1 \( -name 'kampufarm_*.enc' -o -name 'kampufarm_*.sig' \) -mtime "+$KEEP_DAYS" -delete || true
    # Changes live two days longer, so the oldest full backup still has all of its own.
    find "$d" \( -path "$d/wal/*.enc" -o -name 'files_*.inc.enc' \) -mtime "+$((KEEP_DAYS + 2))" -delete || true
  done
}

# ---------------------------------------------------------------- the full backup
one() {
  ts=$(date +%Y%m%d_%H%M%S)
  tmp="$DIR/.incoming-$MODE"
  n="kampufarm_$ts"
  rm -rf "$tmp" && mkdir "$tmp" || return 1
  pg_dump -Fc | lock "$tmp/$n.db.enc" || return 1
  # Read it back: a backup that cannot be opened is not a backup.
  open "$tmp/$n.db.enc" | all_of pg_restore -l > /dev/null || return 1
  # A copy of the database files. The changes after it can be replayed on top.
  pg_basebackup -D - -Ft -X fetch -c fast | gzip | lock "$tmp/$n.base.enc" || return 1
  open "$tmp/$n.base.enc" | gzip -dc | all_of tar -tf - > /dev/null || return 1
  mkdir -p /data
  touch "$tmp/files-since"
  tar -C /data -cf - . | lock "$tmp/$n.files.enc" || return 1
  open "$tmp/$n.files.enc" | all_of tar -tf - > /dev/null || return 1
  (cd "$tmp" && sign "$n.db.enc" "$n.files.enc" "$n.base.enc" > "$n.sig") || return 1
  # The health page shows names, sizes and times only. The content stays encrypted.
  chmod 644 "$tmp/$n".*
  mv "$tmp/$n.files.enc" "$tmp/$n.base.enc" "$tmp/$n.sig" "$DIR/" && mv "$tmp/$n.db.enc" "$DIR/" || return 1
  [ -e "$DIR/.files-since" ] || mv "$tmp/files-since" "$DIR/.files-since"
  rm -rf "$tmp"
  echo "Backup written: $n"
  # The service copies in its next round.
  [ "$MODE" = service ] || copy_out || echo "WARNING: the second place could not be written" >&2
  # Old backups go only after a new one succeeded.
  forget_old
}

# ---------------------------------------------------------------- changes, within about a minute
sql() { psql -XAtqc "$1"; }

# PostgreSQL keeps each change until this slot has received it.
make_slot() {
  if [ "$(sql "SELECT wal_status FROM pg_replication_slots WHERE slot_name = '$SLOT'")" = lost ]; then
    echo "WARNING: the change log was interrupted too long. A new full backup starts now" >&2
    sql "SELECT pg_drop_replication_slot('$SLOT')" > /dev/null || return 1
    rm -f "${IN:?}"/*.partial
    touch "$DIR/.full-now"
  fi
  pg_receivewal --slot="$SLOT" --create-slot --if-not-exists
}
receive() {
  while true; do
    make_slot && pg_receivewal -D "$IN" --slot="$SLOT" --no-loop || true
    sleep 5
  done
}
ship() {
  for f in "$IN"/*; do
    case "$f" in *'*' | *.partial | *.tmp) continue ;; esac
    b=$(basename "$f")
    # Encrypted, read back and compared before the plain copy goes.
    wal_lock "$f" "$DIR/.wal-out" && wal_open "$DIR/.wal-out" "$b" | cmp -s - "$f" || return 1
    chmod 644 "$DIR/.wal-out"
    mv "$DIR/.wal-out" "$WAL/$SYS/$b.enc" && rm "$f" || return 1
  done
}
new_files() {
  [ -e "$DIR/.files-since" ] || return 0
  # Two minutes of overlap: a file may get its final name a moment after it was written. A file kept twice does no harm.
  touch -d "@$(($(date +%s) - 120))" "$DIR/.files-next"
  (cd /data && find . -type f -newer "$DIR/.files-since" ! -path '*/.minio.sys/*') > "$DIR/.files-list" || return 1
  if [ -s "$DIR/.files-list" ]; then
    tar -C /data -cf - -T "$DIR/.files-list" | lock "$DIR/.files-out" || return 1
    open "$DIR/.files-out" | all_of tar -tf - > /dev/null || return 1
    chmod 644 "$DIR/.files-out"
    mv "$DIR/.files-out" "$DIR/files_$(date +%Y%m%d_%H%M%S).inc.enc" || return 1
  fi
  mv "$DIR/.files-next" "$DIR/.files-since"
}
# One round. recovery_point then says: everything up to this moment can be restored.
round() {
  at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  SYS=$(sql "SELECT system_identifier FROM pg_control_system()") && [ -n "$SYS" ] || return 1
  mkdir -p "$WAL/$SYS" && chmod 755 "$WAL/$SYS"
  last=$(sql "SELECT pg_walfile_name(pg_switch_wal())") && [ -n "$last" ] || return 1
  tries=0
  until ship && [ -e "$WAL/$SYS/$last.enc" ]; do
    tries=$((tries + 1))
    [ "$tries" -lt 20 ] || return 1
    sleep 1
  done
  new_files || return 1
  copy_out || return 1
  echo "$at" > "$DIR/.point" && chmod 644 "$DIR/.point" && mv "$DIR/.point" "$DIR/recovery_point"
}
changes() {
  while true; do
    sleep "${BACKUP_CHANGE_SECONDS:-60}"
    round || echo "WARNING: the latest changes are not backed up yet. Trying again" >&2
  done
}

if [ "$MODE" = once ]; then
  one
  exit
fi
wal_key || { echo "Backup stopped: the encryption key could not be made" >&2; exit 1; }
receive &
changes &
while true; do
  rm -f "$DIR/.full-now"
  if one; then
    wait_for=86400
  else
    echo "Backup FAILED. Trying again in 5 minutes" >&2
    wait_for=300
  fi
  end=$(($(date +%s) + wait_for))
  while [ "$(date +%s)" -lt "$end" ] && ! [ -e "$DIR/.full-now" ]; do sleep 20; done
done

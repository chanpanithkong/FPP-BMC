#!/bin/sh
# Encrypted daily backup of the database and the uploaded files (SRS SEC-26).
#   backup.sh         one backup now, then one every 24 hours
#   backup.sh once    one backup, then stop
#
# Each run writes kampufarm_<time>.db.enc, kampufarm_<time>.files.enc and kampufarm_<time>.sig. The .sig file proves that nobody
# changed the other two. Without BACKUP_PASSPHRASE the files cannot be opened, so keep a copy of it outside this server.
set -eu
set -o pipefail
umask 077
DIR=${BACKUP_DIR:-/backups}
KEEP_DAYS=${BACKUP_KEEP_DAYS:-14}

if [ "${#BACKUP_PASSPHRASE}" -lt 16 ]; then
  echo "Backup stopped: BACKUP_PASSPHRASE must have at least 16 characters" >&2
  exit 1
fi
case "$BACKUP_PASSPHRASE" in change_me* | REPLACE_WITH*) echo "WARNING: BACKUP_PASSPHRASE still has its public example value. Set your own in .env" >&2 ;; esac
mkdir -p "$DIR"

lock() { openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass env:BACKUP_PASSPHRASE -out "$1"; }
open() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass env:BACKUP_PASSPHRASE -in "$1"; }
# Runs a command on stdin and reads what it leaves. Without this, a reader that stops early makes openssl report an error.
all_of() { rc=0; "$@" || rc=$?; cat > /dev/null; return $rc; }
sign() { openssl dgst -sha256 -mac HMAC -macopt "key:$BACKUP_PASSPHRASE" "$@"; }

one() {
  ts=$(date +%Y%m%d_%H%M%S)
  tmp="$DIR/.incoming"
  rm -rf "$tmp" && mkdir "$tmp" || return 1
  pg_dump -Fc | lock "$tmp/kampufarm_$ts.db.enc" || return 1
  # Read it back: a backup that cannot be opened is not a backup.
  open "$tmp/kampufarm_$ts.db.enc" | all_of pg_restore -l > /dev/null || return 1
  mkdir -p /data
  tar -C /data -cf - . | lock "$tmp/kampufarm_$ts.files.enc" || return 1
  open "$tmp/kampufarm_$ts.files.enc" | all_of tar -tf - > /dev/null || return 1
  (cd "$tmp" && sign "kampufarm_$ts.db.enc" "kampufarm_$ts.files.enc" > "kampufarm_$ts.sig") || return 1
  mv "$tmp/kampufarm_$ts.files.enc" "$tmp/kampufarm_$ts.sig" "$DIR/" && mv "$tmp/kampufarm_$ts.db.enc" "$DIR/" || return 1
  rmdir "$tmp"
  # The health page shows names, sizes and times only. The content stays encrypted.
  chmod 644 "$DIR/kampufarm_$ts".*
  echo "Backup written: kampufarm_$ts"
  # Old backups go only after a new one succeeded.
  find "$DIR" -maxdepth 1 \( -name 'kampufarm_*.enc' -o -name 'kampufarm_*.sig' \) -mtime "+$KEEP_DAYS" -delete || true
}

if [ "${1:-}" = once ]; then
  one
  exit
fi
while true; do
  if one; then
    sleep 86400
  else
    echo "Backup FAILED. Trying again in 5 minutes" >&2
    sleep 300
  fi
done

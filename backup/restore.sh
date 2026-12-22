#!/bin/sh
# Checks or restores a backup.
#   restore.sh check   <time>             open all files and compare the signature; changes nothing
#   restore.sh recover <time> [moment]    fill an EMPTY folder /restore with the database files and the uploaded files, with every
#                                         change up to the end, or up to a moment such as "2026-12-22 14:05:00+07"
#   restore.sh restore <time>             fill an EMPTY database and an EMPTY /restore folder with the full backup only
# <time> is the part of the file name after "kampufarm_", for example 20261222_020000.
set -eu
set -o pipefail
. /usr/local/bin/lib.sh
stop() { echo "Stopped: $1" >&2; exit 1; }
what=${1:?use check, recover or restore}
ts=${2:?give the time from the backup file name}
moment=${3:-}
name="kampufarm_$ts"
cd "$DIR"

base=
[ ! -e "$name.base.enc" ] || base="$name.base.enc"
# Print only the verdict: the signature line itself is of no use to a person.
# shellcheck disable=SC2086
[ "$(sign "$name.db.enc" "$name.files.enc" $base)" = "$(cat "$name.sig")" ] || stop "the backup was changed, or the passphrase is wrong"
open "$name.db.enc" | all_of pg_restore -l > /dev/null
open "$name.files.enc" | all_of tar -tf - > /dev/null
echo "Backup $name is complete and unchanged"
case "$what" in check) exit 0 ;; recover | restore) ;; *) stop "use check, recover or restore" ;; esac

mkdir -p /restore
[ -z "$(ls -A /restore)" ] || stop "the folder /restore is not empty"

if [ "$what" = recover ]; then
  [ -n "$base" ] || stop "this backup has no copy of the database files. Use restore"
  wal_key
  pg=/restore/pgdata
  mkdir -p "$pg/kf_wal" /restore/files
  open "$base" | gzip -dc | all_of tar -C "$pg" -xf -
  sys=$(LC_ALL=C pg_controldata "$pg" | sed -n 's/^Database system identifier: *//p')
  [ -n "$sys" ] || stop "the database copy cannot be read"

  # Position of a change file in the log, without its timeline.
  place() { echo $((0x$(printf %s "$1" | cut -c9-16) * 256 + 0x$(printf %s "$1" | cut -c17-24))); }
  # The copy holds its own first change files. All later ones must follow without a hole: PostgreSQL would stop at a hole without a word.
  inside=$(ls "$pg/pg_wal" | grep -E '^[0-9A-F]{24}$' | sort | tail -1)
  [ -n "$inside" ] || stop "the database copy has no change files"
  inside=$(place "$inside")
  last=$inside
  for f in $(ls "$WAL/$sys" 2>/dev/null | sort -k1.9,1.24 -k1.1,1.8); do
    b=${f%.enc}
    case "$b" in
      *.history) ;;
      *)
        n=$(place "$b")
        [ "$n" -ge "$inside" ] || continue
        [ "$n" -le $((last + 1)) ] || stop "a change file before $b is missing. Use a later backup"
        last=$n
        ;;
    esac
    wal_open "$WAL/$sys/$f" "$b" > "$pg/kf_wal/$b" || stop "the change file $b was changed, or the passphrase is wrong"
  done
  {
    echo "restore_command = 'cp kf_wal/%f %p'"
    echo "recovery_target_action = 'promote'"
    echo "hot_standby = 'off'"
    [ -z "$moment" ] || echo "recovery_target_time = '$(printf %s "$moment" | tr -cd '0-9A-Za-z:+. -')'"
  } >> "$pg/postgresql.auto.conf"
  touch "$pg/recovery.signal"

  open "$name.files.enc" | all_of tar -C /restore/files -xf -
  # Uploaded files that came after the full backup. With a chosen moment, later files are there too, but no record names them.
  for f in files_*.inc.enc; do
    [ -e "$f" ] || continue
    [ "$(printf '%s\n%s\n' "$f" "files_$ts" | sort | head -1)" != "$f" ] || continue
    open "$f" | all_of tar -C /restore/files -xf -
  done
  chown -R postgres:postgres "$pg"
  chmod 700 "$pg"
  echo "Ready. Database files: /restore/pgdata, with $(ls "$pg/kf_wal" | wc -l) change files. Uploaded files: /restore/files/minio and /restore/files/uploads"
  echo "PostgreSQL replays the changes when it starts"
  exit 0
fi

[ "$(psql -Atc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")" = 0 ] || stop "the database $PGDATABASE is not empty. Create a new one and restore into that"
# The backup names this role in its grants. A new server does not have it yet.
psql -qc "DO \$\$ BEGIN CREATE ROLE kf_trader NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END \$\$"
open "$name.db.enc" | all_of pg_restore --exit-on-error --no-owner -d "$PGDATABASE"
open "$name.files.enc" | all_of tar -C /restore -xf -
echo "Restored. Database: $PGDATABASE. Files: /restore/minio and /restore/uploads"

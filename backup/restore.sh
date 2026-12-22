#!/bin/sh
# Checks or restores a backup.
#   restore.sh check   <time>    open both files and compare the signature; changes nothing
#   restore.sh restore <time>    fill an EMPTY database and an EMPTY /restore folder
# <time> is the part of the file name after "kampufarm_", for example 20261222_020000.
set -eu
set -o pipefail
DIR=${BACKUP_DIR:-/backups}
name="kampufarm_${2:?give the time from the backup file name}"
cd "$DIR"

open() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass env:BACKUP_PASSPHRASE -in "$1"; }

# Runs a command on stdin and reads what it leaves. Without this, a reader that stops early makes openssl report an error.
all_of() { rc=0; "$@" || rc=$?; cat > /dev/null; return $rc; }

# Print only the verdict: the signature line itself is of no use to a person.
if [ "$(openssl dgst -sha256 -mac HMAC -macopt "key:$BACKUP_PASSPHRASE" "$name.db.enc" "$name.files.enc")" != "$(cat "$name.sig")" ]; then
  echo "Stopped: the backup was changed, or the passphrase is wrong" >&2
  exit 1
fi
open "$name.db.enc" | all_of pg_restore -l > /dev/null
open "$name.files.enc" | all_of tar -tf - > /dev/null
echo "Backup $name is complete and unchanged"
[ "$1" = restore ] || exit 0

if [ "$(psql -Atc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")" != 0 ]; then
  echo "Stopped: the database $PGDATABASE is not empty. Create a new one and restore into that" >&2
  exit 1
fi
if [ -n "$(ls -A /restore 2>/dev/null)" ]; then
  echo "Stopped: the folder /restore is not empty" >&2
  exit 1
fi
# The backup names this role in its grants. A new server does not have it yet.
psql -qc "DO \$\$ BEGIN CREATE ROLE kf_trader NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END \$\$"
open "$name.db.enc" | all_of pg_restore --exit-on-error --no-owner -d "$PGDATABASE"
mkdir -p /restore
open "$name.files.enc" | all_of tar -C /restore -xf -
echo "Restored. Database: $PGDATABASE. Files: /restore/minio and /restore/uploads"

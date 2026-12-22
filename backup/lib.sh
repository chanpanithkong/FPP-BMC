# Shared by backup.sh and restore.sh.
DIR=${BACKUP_DIR:-/backups}
WAL="$DIR/wal"

lock() { openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass env:BACKUP_PASSPHRASE -out "$1"; }
open() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass env:BACKUP_PASSPHRASE -in "$1"; }
# Runs a command on stdin and reads what it leaves. Without this, a reader that stops early makes openssl report an error.
all_of() { rc=0; "$@" || rc=$?; cat > /dev/null; return $rc; }
sign() { openssl dgst -sha256 -mac HMAC -macopt "key:$BACKUP_PASSPHRASE" "$@"; }

# The change log is one small file a minute. The slow step from passphrase to key is done once, not once per file.
wal_key() {
  WAL_KEY=$(openssl kdf -keylen 32 -kdfopt digest:SHA256 -kdfopt "pass:$BACKUP_PASSPHRASE" -kdfopt salt:kampufarm-change-log -kdfopt iter:600000 PBKDF2 | tr -d ':\n')
  [ "${#WAL_KEY}" -eq 64 ] || return 1
  export WAL_KEY
}
# The name is part of the proof, so two files cannot be exchanged.
wal_mac() { { printf '%s\n' "$1"; cat; } | openssl dgst -sha256 -mac HMAC -macopt "hexkey:$WAL_KEY" -r | cut -c1-64; }
# wal_lock <plain file> <encrypted file>
wal_lock() {
  gzip -c "$1" | openssl enc -aes-256-cbc -pbkdf2 -iter 1 -salt -pass env:WAL_KEY -out "$2" || return 1
  proof=$(wal_mac "$(basename "$1")" < "$2") && echo "$proof" >> "$2"
}
# wal_open <encrypted file> <original name>: writes the content to stdout. The last 65 bytes are the proof.
wal_open() {
  size=$(($(stat -c %s "$1") - 65))
  [ "$size" -gt 0 ] || return 1
  [ "$(head -c "$size" "$1" | wal_mac "$2")" = "$(tail -c 65 "$1" | head -c 64)" ] || return 1
  head -c "$size" "$1" | openssl enc -d -aes-256-cbc -pbkdf2 -iter 1 -pass env:WAL_KEY | gzip -dc
}

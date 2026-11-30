#!/bin/sh
# Initialize shared Kultura stack secrets before dependent services start.
set -eu

DB_DIR=${KULTURA_DB_DIR:-/var/lib/postgresql/data}
SHARED_DIR=${KULTURA_SHARED_DIR:-/var/lib/kultura-shared}
PASSWORD_FILE="$SHARED_DIR/postgres_password"
CUSTOM_PASSWORD=${POSTGRES_PASSWORD:-}

mkdir -p "$SHARED_DIR"

has_existing_db() {
  find "$DB_DIR" -mindepth 1 -maxdepth 3 -name PG_VERSION -type f -size +0c -print -quit 2>/dev/null | grep -q .
}

generate_password() {
  LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c 32
}

write_password() {
  tmp_file=$(mktemp "$SHARED_DIR/.postgres_password.XXXXXX")
  printf '%s' "$1" > "$tmp_file"
  chmod 0644 "$tmp_file" 2>/dev/null || true
  mv "$tmp_file" "$PASSWORD_FILE"
}

if [ -n "$CUSTOM_PASSWORD" ]; then
  write_password "$CUSTOM_PASSWORD"
  echo "kultura-init: using configured POSTGRES_PASSWORD."
elif [ -s "$PASSWORD_FILE" ]; then
  echo "kultura-init: reusing existing generated PostgreSQL password."
elif has_existing_db; then
  # Existing volume created before kultura-init; preserve default compatibility
  write_password "kultura"
  echo "kultura-init: existing database detected without secret file; preserving compatibility password."
else
  new_pw=$(generate_password)
  write_password "$new_pw"
  echo "kultura-init: generated random 32-char PostgreSQL password in shared volume."
fi

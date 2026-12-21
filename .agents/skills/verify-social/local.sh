#!/usr/bin/env bash
set -euo pipefail

action=${1:?use launch or doctor}
run=${2:?provide the absolute verification run directory}
[[ "$run" = /* && -d "$run/evidence" && -f "$run/app/clients/flutter/build/web/main.dart.js" ]]
web="$run/app/clients/flutter/build/web"
live="$run/live"

if [[ "$action" == doctor ]]; then
  read -r pid <"$live/server.pid"
  [[ "$pid" =~ ^[1-9][0-9]*$ && "$(readlink "/proc/$pid/cwd")" == "$run/app" ]]
  url=$(jq -er 'select(.mediaUploadsAvailable == false) | .url | select(test("^http://127[.]0[.]0[.]1:[0-9]+$"))' "$run/evidence/server.log")
  curl --noproxy '*' -fsS --max-time 5 "$url/api/health" | jq -e '.status == "ok" and .mode == "local-development"' >/dev/null
  actual=$(curl --noproxy '*' -fsS --max-time 30 "$url/main.dart.js" | sha256sum | cut -d ' ' -f 1)
  expected=$(sha256sum "$web/main.dart.js" | cut -d ' ' -f 1)
  [[ "$actual" == "$expected" ]]
  printf 'READY %s main.dart.js=%s\n' "$url" "$expected"
  exit
fi

[[ "$action" == launch ]]
pg_bin=${PG_BIN:?set PG_BIN to the absolute PostgreSQL 17+ bin directory}
[[ "$pg_bin" = /* && -x "$pg_bin/initdb" && -x "$pg_bin/pg_ctl" ]]
node_bin=$(command -v node)
mkdir -m 700 "$live"
pg_dir=
server_pid=
cleanup() {
  local status=$?
  trap - EXIT
  if [[ -n "$server_pid" ]]; then
    kill -TERM "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
  if [[ -n "$pg_dir" ]]; then
    if "$pg_bin/pg_ctl" -D "$pg_dir/data" status >/dev/null 2>&1; then
      if ! "$pg_bin/pg_ctl" -D "$pg_dir/data" -m fast -w stop >>"$run/evidence/postgres.log" 2>&1; then
        printf 'PostgreSQL still needs cleanup at %s\n' "$pg_dir" >&2
        exit 1
      fi
    fi
    rm -r -- "$pg_dir"
  fi
  rm -r -- "$live"
  exit "$status"
}
trap cleanup EXIT
trap 'exit 0' INT TERM
pg_dir=$(mktemp -d /tmp/social-verify-pg.XXXXXXXX)
umask 077
openssl rand -hex 24 >"$live/pg-password"
pg_port=$("$node_bin" --input-type=module -e 'import net from "node:net"; const s = net.createServer().listen(0, "127.0.0.1", () => {console.log(s.address().port); s.close();});')
printf '%s\n' "$pg_port" >"$live/pg-port"
"$pg_bin/initdb" -D "$pg_dir/data" -U social_verify --encoding=UTF8 --locale=C \
  --auth=scram-sha-256 --pwfile="$live/pg-password" >"$run/evidence/postgres-init.log" 2>&1
"$pg_bin/pg_ctl" -D "$pg_dir/data" -l "$run/evidence/postgres.log" \
  -o "-h 127.0.0.1 -k $pg_dir -p $pg_port" -w start >/dev/null
local_node() {
  env -i PATH="$PATH" HOME="$HOME" SOCIAL_PG_HOST=127.0.0.1 SOCIAL_PG_PORT="$pg_port" \
    SOCIAL_PG_USER=social_verify SOCIAL_PG_DATABASE=postgres SOCIAL_PG_SSL=disable \
    SOCIAL_PG_PASSWORD="$(cat "$live/pg-password")" "$node_bin" "$@"
}
cd "$run/app"
local_node scripts/postgres-migrate.js --initialize >"$run/evidence/schema.log" 2>&1
local_node scripts/postgres-migrate.js --verify >>"$run/evidence/schema.log" 2>&1
# Run Node directly so the recorded PID and the signal target are the HTTP process.
env -i PATH="$PATH" HOME="$HOME" SOCIAL_PG_HOST=127.0.0.1 SOCIAL_PG_PORT="$pg_port" \
  SOCIAL_PG_USER=social_verify SOCIAL_PG_DATABASE=postgres SOCIAL_PG_SSL=disable \
  SOCIAL_PG_PASSWORD="$(cat "$live/pg-password")" "$node_bin" scripts/server.js --postgres \
  --web-root "$web" --port 0 >"$run/evidence/server.log" 2>&1 &
server_pid=$!
printf '%s\n' "$server_pid" >"$live/server.pid"
wait "$server_pid"

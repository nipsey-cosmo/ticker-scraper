#!/usr/bin/env bash
# Starts the bundled Postgres (unless STOCKY_DB_DSN points elsewhere), then the
# scheduler and the API. If any of them exits, the container stops so Docker's
# restart policy can bring it back.
set -euo pipefail

pids=()
pg_started=0

shutdown() {
  trap - TERM INT
  for pid in "${pids[@]}"; do kill -TERM "$pid" 2>/dev/null || true; done
  wait "${pids[@]}" 2>/dev/null || true
  if [[ $pg_started == 1 ]]; then pg_ctl stop -m fast -w >/dev/null || true; fi
}
trap 'shutdown; exit 0' TERM INT

if [[ -z "${STOCKY_DB_DSN:-}" ]]; then
  if [[ ! -s "$PGDATA/PG_VERSION" ]]; then
    echo "[entrypoint] initialising database in $PGDATA"
    initdb --username=stocky --auth=trust --encoding=UTF8 --locale=C.UTF-8 >/dev/null
  fi
  pg_ctl start -w -l "$PGDATA/postgres.log" \
    -o "-c listen_addresses='' -c unix_socket_directories=/run/postgresql" >/dev/null
  pg_started=1
  psql -h /run/postgresql -U stocky -d postgres -tAc \
    "SELECT 1 FROM pg_database WHERE datname='stocky'" | grep -q 1 \
    || createdb -h /run/postgresql -U stocky stocky
  export STOCKY_DB_DSN="postgresql://stocky@/stocky?host=/run/postgresql"
  echo "[entrypoint] bundled Postgres ready ($(postgres --version))"
fi

if [[ "${STOCKY_SCHEDULER:-1}" != "0" ]]; then
  python scheduler.py &
  pids+=($!)
fi

uvicorn main:app --host "$STOCKY_HOST" --port "$STOCKY_PORT" --proxy-headers &
pids+=($!)

set +e
wait -n "${pids[@]}"
status=$?
set -e
echo "[entrypoint] a process exited with status $status; stopping"
shutdown
exit "$status"

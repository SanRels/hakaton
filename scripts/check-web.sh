#!/usr/bin/env bash
# Полная HTTP-проверка для обычного терминала и CI.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
make
mkdir -p evidence
python3 web/server.py --port 18765 > evidence/web-server.txt 2>&1 &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true; wait "$server_pid" 2>/dev/null || true' EXIT
curl --silent --show-error --fail --retry 10 --retry-connrefused --retry-delay 1 \
  http://127.0.0.1:18765/ > /dev/null
curl --silent --show-error --fail -H 'Content-Type: text/csv' \
  --data-binary @data/telemetry_100.csv \
  http://127.0.0.1:18765/api/process > evidence/web.txt
./telemetry data/telemetry_100.csv > evidence/web-native.txt
diff -u evidence/web-native.txt evidence/web.txt
echo 'Веб-сервер вернул тот же отчёт, что и программа C++.'

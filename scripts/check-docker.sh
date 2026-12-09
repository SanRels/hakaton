#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
make
mkdir -p evidence
docker build -t hakaton:local .
./telemetry data/telemetry_100.csv > evidence/native.txt
docker run --rm hakaton:local > evidence/docker.txt
diff -u evidence/native.txt evidence/docker.txt
echo 'Вывод контейнера совпал с обычным запуском.'

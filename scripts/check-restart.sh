#!/usr/bin/env bash
# Временно подставляем отсутствующий CSV и сохраняем журнал рестартов.
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "$0")/.." && pwd)"
unit_dir="$HOME/.config/systemd/user/telemetry.service.d"
override="$unit_dir/restart-demo.conf"
mkdir -p "$project_dir/evidence" "$unit_dir"
if [[ -e "$override" ]]; then
  echo "Файл $override уже существует. Проверьте его вручную." >&2
  exit 1
fi
restore() {
  rm -f -- "$override"
  systemctl --user daemon-reload
  systemctl --user reset-failed telemetry.service
  systemctl --user start telemetry.service
}
trap restore EXIT
python3 - "$project_dir" "$override" <<'PY'
from pathlib import Path
import sys
project = str(Path(sys.argv[1])).replace('%', '%%')
Path(sys.argv[2]).write_text('[Service]\nExecStart=\n'
    f'ExecStart="{project}/telemetry" "{project}/data/not-existing-demo.csv"\n')
PY
systemctl --user daemon-reload
systemctl --user restart telemetry.service
# Быстро завершающаяся программа демонстрирует сбой по отсутствующему файлу.
sleep 7
systemctl --user show telemetry.service -p NRestarts -p Result | tee "$project_dir/evidence/restarts.txt"
journalctl --user -u telemetry.service -n 100 --no-pager | tee "$project_dir/evidence/restart-journal.txt"
# При выходе trap удалит временную настройку и вернёт рабочий CSV.

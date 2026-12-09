#!/usr/bin/env bash
# Устанавливает службу только для текущего пользователя, без sudo.
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$project_dir"
make
mkdir -p "$HOME/.config/systemd/user"
python3 - "$project_dir" "$HOME/.config/systemd/user/telemetry.service" <<'PY'
from pathlib import Path
import sys
project = Path(sys.argv[1])
# В unit-файлах знак процента обозначает спецификатор systemd.
text = (project/'systemd/telemetry.service.in').read_text()
Path(sys.argv[2]).write_text(text.replace('@PROJECT@', str(project).replace('%', '%%')))
PY
systemctl --user daemon-reload
systemctl --user start telemetry.service
journalctl --user -u telemetry.service -n 40 --no-pager
echo 'Служба обработала файл. Состояние inactive после успешного выхода нормально.'

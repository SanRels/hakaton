"""Замер отдельно от сборки + независимая проверка всего большого CSV."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import subprocess
import time

root = Path(__file__).resolve().parents[1]
evidence = root / 'evidence'
evidence.mkdir(exist_ok=True)
source = root / 'data/telemetry_1000000.csv'
report = evidence / 'report.txt'
started = time.perf_counter()
with report.open('wb') as output:
    subprocess.run([str(root/'telemetry'), str(source)], stdout=output, check=True)
elapsed = time.perf_counter() - started

# Эталонный расчёт идёт ПОСЛЕ замера и в него не входит.
pattern = re.compile(r'([A-Za-z0-9_-]{1,32});([0-2][0-9]:[0-5][0-9]);(soil_pct|temp_c);(-?[0-9]{1,3})')
groups = defaultdict(list)
alerts = []
valid = 0
with source.open(encoding='utf-8', newline='') as stream:
    for line in stream:
        line = line.removesuffix('\n').removesuffix('\r')
        match = pattern.fullmatch(line)
        if not match:
            continue
        device, timestamp, metric, value = match.groups()
        value = int(value)
        if int(timestamp[:2]) > 23:
            continue
        low, high, threshold = (0, 100, 80) if metric == 'soil_pct' else (-50, 150, 70)
        if not low <= value <= high:
            continue
        valid += 1
        groups[device, metric].append(value)
        if value > threshold:
            alerts.append(f'ALERT;{device};{timestamp};{metric};{value}\n')
expected = []
for (device, metric), values in sorted(groups.items()):
    mean = (Decimal(sum(values))/len(values)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if mean == 0:
        mean = Decimal('0.00')
    expected.append(f'SUMMARY;{device};{metric};{min(values)};{max(values)};{mean:.2f}\n')
expected.extend(alerts)
assert report.read_text() == ''.join(expected), 'Результат отличается от эталона'
assert (valid, len(groups), len(alerts)) == (991151, 64, 21088)
message = (f'real: {elapsed:.3f} s\nКорректных записей: {valid}\n'
           f'Строк сводки: {len(groups)}\nПревышений: {len(alerts)}\n'
           'Полный вывод совпал с независимым расчётом.\n')
(evidence/'benchmark.txt').write_text(message)
print(message, end='')
if elapsed > 5:
    raise SystemExit('Лимит 5 секунд превышен')

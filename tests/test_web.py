"""Проверяем, что веб-обёртка возвращает тот же результат C++."""
import importlib.util
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('server', ROOT/'web/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class WebTests(unittest.TestCase):
    def test_same_report(self):
        source = ROOT/'data/telemetry_100.csv'
        expected = subprocess.check_output([str(ROOT/'telemetry'), str(source)])
        self.assertEqual(server.process_csv(source.read_bytes()), expected)

    def test_invalid_input(self):
        self.assertEqual(server.process_csv(b'bad data\n'), b'')


if __name__ == '__main__':
    unittest.main()

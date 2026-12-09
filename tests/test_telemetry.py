"""Проверки поведения программы. Только стандартная библиотека Python."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run_csv(text):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'input.csv'
        path.write_bytes(text.encode('utf-8'))
        return subprocess.run([str(ROOT / 'telemetry'), str(path)],
                              capture_output=True, text=True)


class TelemetryTests(unittest.TestCase):
    def check(self, data, expected):
        result = run_csv(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected)
        self.assertEqual(result.stderr, '')

    def test_control_example(self):
        data = (ROOT / 'data/telemetry_100.csv').read_text().splitlines()[:10]
        self.check('\n'.join(data),
                   'SUMMARY;bed-a;soil_pct;28;41;34.33\n'
                   'SUMMARY;bed-a;temp_c;70;71;70.50\n'
                   'SUMMARY;bed-b;soil_pct;80;81;80.50\n'
                   'ALERT;bed-b;09:11;soil_pct;81\n'
                   'ALERT;bed-a;09:11;temp_c;71\n')

    def test_invalid_records(self):
        rows = ['', 'a;00:00;soil_pct', 'a;00:00;soil_pct;1;2',
                ';00:00;soil_pct;1', 'a;;soil_pct;1', 'a;00:00;;1',
                'a;00:00;soil_pct;', 'a;24:00;soil_pct;1',
                'a;09:60;soil_pct;1', 'a;9:00;soil_pct;1',
                'a;00:00;SOIL_PCT;1', 'a;00:00;soil_pct;101',
                'a;00:00;soil_pct;-1', 'a;00:00;temp_c;-51',
                'a;00:00;temp_c;151', 'a;00:00;temp_c;10А',
                'a;00:00;temp_c;34.5', 'a;00:00;temp_c;+1',
                'a;00:00;temp_c;0000', 'a;00:00;temp_c;-',
                'a;00:00;temp_c; 1', 'a;00:00;temp_c;1\t',
                'я;00:00;temp_c;1', 'a'*33+';00:00;temp_c;1',
                '\ufeffa;00:00;temp_c;1', 'a;00:00;temp_c;１']
        self.check('\n'.join(rows)+'\n', '')

    def test_sorting_groups_and_duplicates(self):
        self.check('z;00:00;temp_c;2\na;00:00;temp_c;3\n'
                   'A;00:00;temp_c;-2\na;00:00;soil_pct;1\n'
                   'a;00:00;temp_c;3\na;00:00;temp_c;0\n',
                   'SUMMARY;A;temp_c;-2;-2;-2.00\n'
                   'SUMMARY;a;soil_pct;1;1;1.00\n'
                   'SUMMARY;a;temp_c;0;3;2.00\n'
                   'SUMMARY;z;temp_c;2;2;2.00\n')

    def test_thresholds_and_order(self):
        self.check('b;23:59;soil_pct;80\nb;23:59;soil_pct;081\n'
                   'a;00:00;temp_c;70\na;00:00;temp_c;071\n'
                   'b;23:59;soil_pct;081\n',
                   'SUMMARY;a;temp_c;70;71;70.50\n'
                   'SUMMARY;b;soil_pct;80;81;80.67\n'
                   'ALERT;b;23:59;soil_pct;81\n'
                   'ALERT;a;00:00;temp_c;71\n'
                   'ALERT;b;23:59;soil_pct;81\n')

    def test_boundaries(self):
        self.check('_-09AZaz'+'x'*24+';23:59;temp_c;-050\n'
                   'a;00:00;soil_pct;-000\na;23:59;soil_pct;100\n'
                   'a;00:00;temp_c;150\n',
                   'SUMMARY;_-09AZaz'+'x'*24+';temp_c;-50;-50;-50.00\n'
                   'SUMMARY;a;soil_pct;0;100;50.00\n'
                   'SUMMARY;a;temp_c;150;150;150.00\n'
                   'ALERT;a;23:59;soil_pct;100\nALERT;a;00:00;temp_c;150\n')

    def test_rounding_half_away_from_zero(self):
        for value, mean in [(1, '0.13'), (-1, '-0.13')]:
            data = 'a;00:00;temp_c;0\n'*7 + f'a;00:00;temp_c;{value}\n'
            self.check(data, f'SUMMARY;a;temp_c;{min(0,value)};{max(0,value)};{mean}\n')

    def test_zero_rounding(self):
        self.check('a;00:00;temp_c;-1\n'+'a;00:00;temp_c;0\n'*300,
                   'SUMMARY;a;temp_c;-1;0;0.00\n')

    def test_newlines(self):
        for ending in ['\n', '\r\n', '']:
            self.check('a;00:00;temp_c;0'+ending, 'SUMMARY;a;temp_c;0;0;0.00\n')
        self.check('a;00:00;temp_c;0\r', '')

    def test_empty(self):
        self.check('', '')

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([str(ROOT/'telemetry'), directory+'/missing.csv'],
                                    capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(result.stderr)
        self.assertEqual(result.stdout, '')

    def test_missing_argument(self):
        result = subprocess.run([str(ROOT/'telemetry')], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(result.stderr)


if __name__ == '__main__':
    unittest.main()

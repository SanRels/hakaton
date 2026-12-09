"""Небольшая HTTP-обёртка: вычисления выполняет программа на C++."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAX_SIZE = 30 * 1024 * 1024


def process_csv(data):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'upload.csv'
        path.write_bytes(data)
        result = subprocess.run([str(ROOT/'telemetry'), str(path)],
                                capture_output=True, timeout=15)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', errors='replace'))
    return result.stdout


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        files = {'/': (ROOT/'web/index.html', 'text/html; charset=utf-8'),
                 '/sample.csv': (ROOT/'data/telemetry_100.csv', 'text/csv; charset=utf-8')}
        if self.path not in files:
            self.reply(404, b'Not found', 'text/plain')
            return
        path, content_type = files[self.path]
        self.reply(200, path.read_bytes(), content_type)

    def do_POST(self):
        if self.path != '/api/process':
            self.reply(404, b'Not found', 'text/plain')
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_SIZE:
                self.reply(413, 'Выберите непустой CSV размером до 30 МБ'.encode(), 'text/plain; charset=utf-8')
                return
            data = self.rfile.read(size)
            self.reply(200, process_csv(data), 'text/plain; charset=utf-8')
        except ValueError:
            self.reply(400, b'Invalid Content-Length', 'text/plain')
        except subprocess.TimeoutExpired:
            self.reply(504, 'Превышено время обработки'.encode(), 'text/plain; charset=utf-8')
        except (OSError, RuntimeError):
            self.reply(500, 'Ошибка запуска обработчика'.encode(), 'text/plain; charset=utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Веб-прототип телеметрии')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    if not (ROOT/'telemetry').is_file():
        raise SystemExit('Сначала выполните make')
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'Откройте http://{args.host}:{args.port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

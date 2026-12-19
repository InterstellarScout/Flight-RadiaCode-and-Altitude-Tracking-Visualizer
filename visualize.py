"""Open the offline viewer on loopback and keep personal chart marks on disk."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import mimetypes
import os
import re
import secrets
import tempfile
import webbrowser

ROOT = Path(__file__).resolve().parent
SETTINGS = ROOT / '.local' / 'outliers.json'
DEFAULT = {'version': 1, 'hide': True, 'marks': []}
TOKEN = secrets.token_hex(24)


def validate_settings(state):
    if (not isinstance(state, dict) or set(state) != set(DEFAULT)
            or state['version'] != 1 or type(state['hide']) is not bool
            or not isinstance(state['marks'], list)
            or not all(isinstance(key, str) and re.fullmatch(r'[0-9a-f]{24}:(dose|count|temp|total)', key)
                       for key in state['marks'])):
        raise ValueError('Invalid outlier settings')
    return state


def save_settings(state, path=None):
    if path is None:
        path = SETTINGS
    content = json.dumps(validate_settings(state), indent=2) + '\n'
    path.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        stream.write(content)
    os.replace(stream.name, path)


def public_files():
    flight = ROOT / 'Flight Rad Logs'
    paths = [ROOT / 'Recording Viewer/Recording Viewer.html']
    for folder in [flight, *(flight / 'Devices').glob('*')]:
        paths.extend([folder / 'main.html', folder / 'Scripts/Map-License.txt'])
        for pattern in ('Reports/**/*.html', 'Visualizations/*.html', 'Processed/**/*.csv'):
            paths.extend(folder.glob(pattern))
    return {'/' + p.relative_to(ROOT).as_posix(): p for p in paths
            if p.is_file() and p.resolve() == p}


class Viewer(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host') != self.server.host:
            return self.send_error(403)
        path = self.server.files.get(unquote(urlsplit(self.path).path))
        if not path:
            return self.send_error(404)
        data = path.read_bytes()
        if path.suffix == '.html':
            state = validate_settings(json.loads(SETTINGS.read_text()))
            config = json.dumps(dict(token=TOKEN, state=state)).encode()
            data = data.replace(b'null/* local outlier settings */', config, 1)
        self.send_response(200)
        self.send_header('Content-Type', mimetypes.guess_type(path)[0] or 'application/octet-stream')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if (self.path != '/outliers' or self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or self.headers.get('X-Viewer-Token') != TOKEN):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 8_000_000:
                return self.send_error(413)
            state = validate_settings(json.loads(self.rfile.read(n)))
            save_settings(state)
        except ValueError:
            return self.send_error(400)
        except OSError:
            return self.send_error(500)
        self.send_response(204)
        self.end_headers()


if __name__ == '__main__':
    if not (ROOT / 'Flight Rad Logs/main.html').is_file():
        import subprocess, sys
        subprocess.run([sys.executable, str(ROOT / 'build.py')], check=True)
    if not SETTINGS.exists():
        save_settings(DEFAULT)
    validate_settings(json.loads(SETTINGS.read_text()))
    with HTTPServer(('127.0.0.1', 0), Viewer) as server:
        server.files = public_files()
        server.host = '127.0.0.1:' + str(server.server_port)
        url = 'http://' + server.host + '/Flight%20Rad%20Logs/main.html'
        print('Open', url, '— press Ctrl+C to stop.', flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

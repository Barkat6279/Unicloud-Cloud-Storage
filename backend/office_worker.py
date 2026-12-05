"""Private Office conversion worker; run in the constrained deployment container."""
import hmac, os, shutil, subprocess, tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):

    def do_POST(self):
        token = os.environ.get('OFFICE_WORKER_TOKEN', '')
        if len(token) < 32 or not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + token):
            return self.reply(403, b'Forbidden')
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.reply(400, b'Invalid length')
        if self.path != '/convert' or not 0 < length <= 20 * 1024 * 1024:
            return self.reply(413, b'Invalid conversion request')
        extension = self.headers.get('X-File-Extension', '').lower()
        if extension not in ('.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'):
            return self.reply(400, b'Unsupported format')
        with tempfile.TemporaryDirectory(prefix='office-') as directory:
            work = Path(directory)
            source = work / ('input' + extension)
            source.write_bytes(self.rfile.read(length))
            out = work / 'output'
            out.mkdir()
            env = {k: v for k, v in os.environ.items() if k in ('PATH', 'LANG', 'LC_ALL')}
            env.update(HOME=str(work), TMPDIR=str(work))
            try:
                r = subprocess.run(['libreoffice', '--headless', '-env:UserInstallation=' + (work / 'profile').as_uri(), '--convert-to', 'pdf', '--outdir', str(out), str(source)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, cwd=work, timeout=30, check=False)
            except subprocess.TimeoutExpired:
                return self.reply(504, b'Conversion timed out')
            except OSError:
                return self.reply(503, b'Converter unavailable')
            pdf = out / 'input.pdf'
            if r.returncode or not pdf.is_file():
                return self.reply(422, b'Conversion failed')
            if pdf.stat().st_size > 50 * 1024 * 1024:
                return self.reply(413, b'Preview too large')
            return self.reply(200, pdf.read_bytes(), 'application/pdf')

    def reply(self, status, body, content_type='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass
if __name__ == '__main__':
    if len(os.environ.get('OFFICE_WORKER_TOKEN', '')) < 32:
        raise SystemExit('OFFICE_WORKER_TOKEN is required')
    HTTPServer(('0.0.0.0', 8081), Handler).serve_forever()

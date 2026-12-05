from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer as BaseThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs,unquote
import base64,hashlib,mimetypes,os,select,shutil,socket,sys,time
from . import core
from .http_utils import allowed_origin, session,static_path

def websocket_frame(payload, opcode=1):
    size = len(payload)
    if size < 126:
        header = bytes((0x80 | opcode, size))
    elif size <= 65535:
        header = bytes((0x80 | opcode, 126)) + size.to_bytes(2, "big")
    else:
        header = bytes((0x80 | opcode, 127)) + size.to_bytes(8, "big")
    return header + payload

class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def reject_method(self):
        self.close_connection=True
        self.send_result(core.jsonresp({'error':'Method not allowed.'},405,{'Allow':'GET, POST'}))
    def do_PUT(self):self.reject_method()
    def do_PATCH(self):self.reject_method()
    def do_DELETE(self):self.reject_method()
    def do_OPTIONS(self):self.reject_method()
    def do_GET(self):self.route('GET')
    def do_POST(self):self.route('POST')
    def route(self,method):
        self.request_started=time.monotonic()
        from .operations import request_id
        self.correlation=request_id(self.headers.get("X-Request-ID",""))
        p=urlsplit(self.path);path=unquote(p.path)
        if method == 'GET' and path == '/api/live':
            return self.live()
        if path.startswith('/api/'):
            if method=='POST' and not allowed_origin(self.headers.get('Origin'),self.headers.get('Host'),self.headers.get('Sec-Fetch-Site','')):return self.send_result(core.jsonresp({'error':'Cross-origin request blocked.'},403))
            try:n=int(self.headers.get('Content-Length','0'))
            except ValueError:return self.send_result(core.jsonresp({'error':'Invalid length.'},400))
            if n<0 or n>core.MAX_FILE:return self.send_result(core.jsonresp({'error':'Maximum upload size: 20 MB.'},413))
            body=self.rfile.read(n) if n else b''
            return self.send_result(core.handle(method,path,{k:v[0] for k,v in parse_qs(p.query).items()},session(self.headers.get('Cookie','')),body,self.client_address[0]))
        f=static_path(path)
        if method!='GET' or not f:return self.send_result((404,b'Not found',{'Content-Type':'text/plain'}))
        return self.send_result((200,f.read_bytes(),{'Content-Type':mimetypes.guess_type(f.name)[0] or 'application/octet-stream'}))
    def send_result(self,r):
        s,b,h=r
        streaming=hasattr(b,'read')
        try:
            self.send_response(s)
            self.send_header("X-Request-ID",getattr(self,"correlation",""))
            for k,v in h.items():self.send_header(k,v)
            size=os.fstat(b.fileno()).st_size if streaming else len(b)
            self.send_header('Content-Length',str(size));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','SAMEORIGIN')
            self.end_headers()
            if streaming:shutil.copyfileobj(b,self.wfile,length=256*1024)
            else:self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError):
            pass
        finally:
            if streaming:b.close()
            from .operations import record_http
            record_http(self.command,self.path,s,(time.monotonic()-getattr(self,"request_started",time.monotonic()))*1000,getattr(self,"correlation",""))
    def live(self):
        if (
            self.headers.get('Upgrade', '').lower() != 'websocket'
            or 'upgrade' not in self.headers.get('Connection', '').lower()
            or self.headers.get('Sec-WebSocket-Version') != '13'
        ):
            return self.send_result(core.jsonresp({'error':'A WebSocket upgrade is required.'},426,{'Upgrade':'websocket'}))
        if not allowed_origin(self.headers.get('Origin'),self.headers.get('Host'),self.headers.get('Sec-Fetch-Site','')):
            return self.send_result(core.jsonresp({'error':'Cross-origin connection blocked.'},403))
        key = self.headers.get('Sec-WebSocket-Key', '')
        try:
            if len(base64.b64decode(key, validate=True)) != 16:
                raise ValueError()
        except (ValueError,TypeError):
            return self.send_result(core.jsonresp({'error':'Invalid WebSocket handshake.'},400))
        token = session(self.headers.get('Cookie',''))
        connection = core.connect()
        try:
            user = core.user(connection, token)
            owner = user['id']
            admin = user['role'] == 'admin'
            cursor = core.now()
        except core.Error as error:
            return self.send_result(core.jsonresp({'error':error.msg},error.status))
        finally:
            connection.close()
        accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        self.send_response(101,'Switching Protocols')
        self.send_header('Upgrade','websocket')
        self.send_header('Connection','Upgrade')
        self.send_header('Sec-WebSocket-Accept',accept)
        self.end_headers()
        self.wfile.flush()
        while True:
            try:
                readable,_,_ = select.select([self.connection],[],[],1)
            except OSError:
                break
            if readable:
                try:
                    frame = self.connection.recv(2, socket.MSG_PEEK)
                except OSError:
                    break
                if not frame:
                    break
                try:
                    self.connection.sendall(websocket_frame(b'',8))
                except OSError:
                    pass
                break
            connection = core.connect()
            try:
                current = core.user(connection,token)
                if current['id'] != owner:
                    break
                if admin:
                    latest = core.one(connection,'SELECT MAX(created) AS latest FROM events')['latest']
                else:
                    latest = core.one(connection,'SELECT MAX(created) AS latest FROM notifications WHERE owner=?',(owner,))['latest']
            except core.Error:
                try:
                    self.connection.sendall(websocket_frame((1008).to_bytes(2,'big'),8))
                except OSError:
                    pass
                break
            finally:
                connection.close()
            if latest and latest > cursor:
                try:
                    self.connection.sendall(websocket_frame(b'{"type":"changed"}'))
                except OSError:
                    break
                cursor = latest

    def log_message(self,fmt,*args):
        # Avoid logging share tokens and filenames.
        pass

class ThreadingHTTPServer(BaseThreadingHTTPServer):
    def handle_error(self, request, client_address):
        error = sys.exc_info()[1]
        if isinstance(error,(BrokenPipeError,ConnectionResetError,ConnectionAbortedError)):
            return
        super().handle_error(request,client_address)

def run():
    core.initialize();print('Unicloud local server: http://127.0.0.1:5173',flush=True);ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('PORT','5173'))),Handler).serve_forever()
if __name__=='__main__':run()

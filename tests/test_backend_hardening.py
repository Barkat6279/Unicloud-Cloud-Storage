import io, json, os, re, runpy, secrets, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_api
from backend import core, features, operations, maintenance
ROOT = Path(__file__).resolve().parents[1]

class BackendHardeningTests(unittest.TestCase):
    setUpClass = classmethod(lambda cls: test_api.TestAPI.setUpClass())
    call = test_api.TestAPI.call
    obj = test_api.TestAPI.obj
    login = test_api.TestAPI.login

    def test_startup_accepts_additional_accounts(self):
        with core.tx() as c:
            if not core.one(c, 'SELECT id FROM users WHERE email=?', ('startup-third@example.test',)):
                core.q(c, 'INSERT INTO users VALUES (?,?,?,?,?,?,?)', (core.uid(), 'startup-third@example.test', 'Startup third', core.hashpass('Third-Startup-12345'), 'customer', 'active', 1024 ** 3))
        with patch('backend.local_server.run') as run:
            runpy.run_path(str(ROOT / 'start.py'), run_name='__main__')
            run.assert_called_once()

    def test_reset_tokens_invalidated_by_password_change_and_recovery(self):
        sent = []
        settings = {'SMTP_HOST': 'smtp.test.invalid', 'SMTP_FROM_EMAIL': 'no-reply@example.test', 'PUBLIC_BASE_URL': 'http://127.0.0.1:5173'}
        with patch.dict(os.environ, settings), patch.object(features, 'send_auth_email', side_effect=lambda recipient, subject, message, settings=None: sent.append(message)):
            c = self.login('customer')
            self.call('POST', 'password-reset/request', {'email': 'customer@unicloud.local'})
            old = re.search('reset=([A-Za-z0-9_-]+)', sent[-1]).group(1)
            self.call('POST', 'password', {'old': 'Customer-Unique-12345', 'new': 'Changed-For-Regression-12345'}, t=c)
            self.call('POST', 'password-reset/confirm', {'token': old, 'password': 'Must-Not-Work-12345'}, status=400)
            r = self.call('POST', 'login', {'email': 'customer@unicloud.local', 'password': 'Changed-For-Regression-12345', 'role': 'customer'})
            token = r[2]['Set-Cookie'].split(';')[0].split('=', 1)[1]
            code = self.obj('POST', 'recovery/code', {'password': 'Changed-For-Regression-12345'}, t=token)['code']
            self.call('POST', 'password-reset/request', {'email': 'customer@unicloud.local'})
            old = re.search('reset=([A-Za-z0-9_-]+)', sent[-1]).group(1)
            self.call('POST', 'recover', {'email': 'customer@unicloud.local', 'code': code, 'password': 'Customer-Unique-12345'})
            self.call('POST', 'password-reset/confirm', {'token': old, 'password': 'Must-Not-Work-12345'}, status=400)

    def test_storage_rollback_and_deferred_deletion(self):
        c = self.login('customer')
        id = self.obj('POST', 'upload', b'keep on rollback', t=c, query={'name': 'durable-delete.txt'}, status=201)['id']
        with core.tx() as db:
            u = core.user(db, c)
            key = core.owned(db, u, id)['object_key']
        with self.assertRaises(RuntimeError):
            with core.tx():
                core.store_delete(key)
                raise RuntimeError('rollback')
        self.assertEqual(core.store_get(key), b'keep on rollback')
        self.call('POST', 'action', {'id': id, 'action': 'trash'}, t=c)
        with patch.object(operations, 'raw_delete', side_effect=OSError('store offline')):
            self.call('POST', 'action', {'id': id, 'action': 'purge'}, t=c)
            db = core.connect()
            try:
                self.assertIsNotNone(core.one(db, 'SELECT object_key FROM pending_deletes WHERE object_key=?', (key,)))
            finally:
                db.close()
        operations.flush_deletes()
        self.assertFalse((core.DATA / 'objects' / key).exists())
        before = set((core.DATA / 'objects').iterdir())
        with self.assertRaises(RuntimeError):
            with core.tx() as db:
                u = core.user(db, c)
                with patch.object(core, 'event', side_effect=RuntimeError('event failure')):
                    core.add(db, u, 'rollback-object.txt', 'file', '', b'rollback')
        self.assertEqual(before, set((core.DATA / 'objects').iterdir()))

    def test_checksums_scanner_and_readiness_fail_closed(self):
        c = self.login('customer')
        id = self.obj('POST', 'upload', b'original integrity', t=c, query={'name': 'tampered.txt'}, status=201)['id']
        db = core.connect()
        try:
            key = core.one(db, 'SELECT object_key FROM items WHERE id=?', (id,))['object_key']
        finally:
            db.close()
        path = core.DATA / 'objects' / key
        path.write_bytes(b'tampered')
        try:
            self.call('GET', 'items/' + id + '/download', t=c, status=503)
        finally:
            path.write_bytes(b'original integrity')
        self.call('POST', 'upload', b'EICAR-STANDARD-ANTIVIRUS-TEST-FILE', t=c, query={'name': 'rejected.txt'}, status=422)
        with patch.dict(os.environ, {'UNICLOUD_ENV': 'production', 'UPLOAD_SCANNER_COMMAND': ''}):
            with self.assertRaises(core.Error):
                operations.validate_upload('test.txt', b'test', 'text/plain')
            self.call('GET', 'ready', status=503)
        with patch.dict(os.environ, {'VALIDATE_FILE_SIGNATURES': '1'}):
            with self.assertRaises(core.Error):
                operations.validate_upload('fake.pdf', b'not PDF', 'application/pdf')

    def test_cleanup_analytics_and_backup_restore_drill(self):
        c = self.login('customer')
        a = self.login('admin')
        id = self.obj('POST', 'upload', b'system backup bytes', t=c, query={'name': 'system-drill.txt'}, status=201)['id']
        self.call('GET', 'admin/analytics', t=c, status=403)
        self.call('GET', 'admin/analytics', t=a)
        self.call('GET', 'health')
        self.call('GET', 'ready')
        with core.tx() as db:
            core.q(db, 'INSERT INTO sessions VALUES (?,?,?)', (core.uid(), 'expired-user', 1))
        self.assertGreater(operations.cleanup(True)['sessions'], 0)
        operations.cleanup(False)
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'system.zip'
            destination = Path(directory) / 'restored'
            maintenance.system_backup(archive)
            r = maintenance.restore_to_directory(archive, destination)
            self.assertTrue(r['verified'])
            import sqlite3
            db = sqlite3.connect(destination / 'database.sqlite3')
            try:
                key = db.execute('SELECT object_key FROM items WHERE id=?', (id,)).fetchone()[0]
            finally:
                db.close()
            self.assertEqual((destination / 'objects' / key).read_bytes(), b'system backup bytes')
            with self.assertRaises(ValueError):
                maintenance.restore_to_directory(archive, destination)

    def test_scanner_protocol_and_orphan_reconciliation(self):
        import socket, struct, threading
        from backend.scan_client import scan
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        received = []

        def read_exact(connection, size):
            data = b''
            while len(data) < size:
                data += connection.recv(size - len(data))
            return data

        def worker():
            connection, _ = listener.accept()
            with connection:
                self.assertEqual(read_exact(connection, 10), b'zINSTREAM\x00')
                while True:
                    length = struct.unpack('!I', read_exact(connection, 4))[0]
                    if not length:
                        break
                    received.append(read_exact(connection, length))
                connection.sendall(b'stream: OK\x00')
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        with tempfile.NamedTemporaryFile(delete=False) as file:
            file.write(b'benign scanner bytes')
            name = file.name
        try:
            self.assertEqual(scan(name, '127.0.0.1', listener.getsockname()[1]), 0)
        finally:
            Path(name).unlink(missing_ok=True)
            thread.join(5)
            listener.close()
        self.assertEqual(b''.join(received), b'benign scanner bytes')
        key = core.uid()
        orphan = core.DATA / 'objects' / key
        orphan.write_bytes(b'orphan')
        unrelated = core.DATA / 'objects' / 'unrelated-service-file'
        unrelated.write_bytes(b'leave alone')
        try:
            self.assertIn(key, operations.reconcile(True, grace=-1)['orphaned_objects'])
            self.assertNotIn(unrelated.name, operations.reconcile(True, grace=-1)['orphaned_objects'])
            operations.reconcile(False, grace=-1)
            self.assertFalse(orphan.exists())
            self.assertTrue(unrelated.exists())
        finally:
            unrelated.unlink(missing_ok=True)

    def test_proxy_trust_and_production_throttling(self):
        from types import SimpleNamespace
        from backend.middleware import TrustedProxyMiddleware
        from backend.http_utils import client_ip
        with patch.dict(os.environ, {'TRUST_PROXY_HEADERS': '1', 'TRUSTED_PROXY_CIDRS': '10.0.0.1/32'}):
            request = SimpleNamespace(META={'REMOTE_ADDR': '203.0.113.5', 'HTTP_X_FORWARDED_PROTO': 'https'})
            TrustedProxyMiddleware(lambda r: r)(request)
            self.assertNotIn('HTTP_X_FORWARDED_PROTO', request.META)
            self.assertEqual(client_ip('203.0.113.5', '192.0.2.10'), '203.0.113.5')
            self.assertEqual(client_ip('10.0.0.1', '192.0.2.10'), '192.0.2.10')
        with patch.dict(os.environ, {'UNICLOUD_ENV': 'production'}):
            for i in range(30):
                operations.throttle('POST', 'login', '', '192.0.2.200')
            with self.assertRaises(core.Error):
                operations.throttle('POST', 'login', '', '192.0.2.200')

    def test_snapshot_lease_and_redacted_routes(self):
        from contextlib import contextmanager
        c = self.login('customer')
        id = self.obj('POST', 'upload', b'leased snapshot bytes', t=c, query={'name': 'leased-backup.txt'}, status=201)['id']
        db = core.connect()
        try:
            key = core.one(db, 'SELECT object_key FROM items WHERE id=?', (id,))['object_key']
        finally:
            db.close()
        original = core.store_open
        deleted = []

        @contextmanager
        def during_copy(object_key):
            if object_key == key and (not deleted):
                self.call('POST', 'action', {'id': id, 'action': 'trash'}, t=c)
                self.call('POST', 'action', {'id': id, 'action': 'purge'}, t=c)
                self.assertTrue((core.DATA / 'objects' / key).exists())
                deleted.append(True)
            with original(object_key) as source:
                yield source
        with tempfile.TemporaryDirectory() as directory, patch.object(core, 'store_open', during_copy):
            archive = Path(directory) / 'leased.zip'
            maintenance.system_backup(archive)
            with zipfile.ZipFile(archive) as backup:
                self.assertEqual(backup.read('objects/' + key), b'leased snapshot bytes')
        self.assertTrue(deleted)
        self.assertFalse((core.DATA / 'objects' / key).exists())
        self.assertNotIn('private-token', operations.route_label('/api/password-reset/private-token'))
        self.assertNotIn('private-token', operations.route_label('/api/public/private-token/download?grant=private-token'))
        self.assertNotIn('private-token', operations.route_label('/api/items/id/private-token'))

    def test_concurrent_quota_enforcement(self):
     from concurrent.futures import ThreadPoolExecutor
     c=self.login('customer');a=self.login('admin');state=self.obj('GET','state',t=c);owner=state['user']['id'];quota=state['user']['quota']
     self.call('POST','admin/user',{'id':owner,'quota':state['used']+1000,'status':'active'},t=a)
     try:
      def upload(index):return core.handle('POST','/api/upload',{'name':'quota-race-'+core.uid()+'.txt'},c,b'x'*700)[0]
      with ThreadPoolExecutor(max_workers=2) as executor:statuses=list(executor.map(upload,range(2)))
      self.assertEqual(sorted(statuses),[201,413])
     finally:self.call('POST','admin/user',{'id':owner,'quota':quota,'status':'active'},t=a)
    def test_s3_contract_and_cross_customer_isolation(self):
     c=self.login('customer');objects={}
     class FakeS3:
      def put_object(self,**kw):
       self_test.assertEqual(kw['ServerSideEncryption'],'AES256');self_test.assertIn('sha256',kw['Metadata']);objects[kw['Key']]=kw['Body']
      def get_object(self,**kw):return {'Body':io.BytesIO(objects[kw['Key']])}
      def delete_object(self,**kw):objects.pop(kw['Key'],None)
     self_test=self
     with patch.object(core,'STORE','s3'),patch.object(core,'BUCKET','test-bucket'),patch('boto3.client',return_value=FakeS3()):
      id=self.obj('POST','upload',b'S3 contract bytes',t=c,query={'name':'s3-contract.txt'},status=201)['id']
      self.assertEqual(self.call('GET','items/'+id+'/download',t=c)[1],b'S3 contract bytes')
      self.call('POST','action',{'id':id,'action':'trash'},t=c);self.call('POST','action',{'id':id,'action':'purge'},t=c)
      self.assertFalse(objects)
     with core.tx() as db:
      email='isolation-'+core.uid()+'@example.test';core.q(db,'INSERT INTO users VALUES (?,?,?,?,?,?,?)',(core.uid(),email,'Isolation customer',core.hashpass('Isolation-Customer-12345'),'customer','active',1024**3))
     r=self.call('POST','login',{'email':email,'password':'Isolation-Customer-12345','role':'customer'});other=r[2]['Set-Cookie'].split(';')[0].split('=',1)[1]
     id=self.obj('POST','upload',b'private bytes',t=c,query={'name':'private-isolation-'+core.uid()+'.txt'},status=201)['id']
     self.call('GET','items/'+id+'/download',t=other,status=404)
     self.call('POST','action',{'id':id,'action':'trash'},t=other,status=404)
     self.call('POST','share',{'id':id,'download':True},t=other,status=404)
     self.call('GET','versions',t=other,query={'id':id},status=404)
     self.assertFalse(self.obj('GET','state',t=other)['items'])

    def test_django_csrf_http_validation_and_settings(self):
        code = "\nimport os,secrets,tempfile,json\nos.environ.update(UNICLOUD_DATA=tempfile.mkdtemp(),DB_MODE='sqlite',STORAGE_MODE='local',UNICLOUD_ENV='development',JWT_SECRET=secrets.token_hex(48),DJANGO_SECRET_KEY=secrets.token_hex(48),DJANGO_SETTINGS_MODULE='backend.django_settings',DJANGO_ALLOWED_HOSTS='testserver')\nimport django;django.setup()\nfrom backend import core\nfrom django.test import Client\ncore.initialize();core.seed_accounts('Admin-Unique-12345','Customer-Unique-12345')\nc=Client(enforce_csrf_checks=True,raise_request_exception=False)\nassert c.get('/').status_code==200\nassert c.post('/api/login',data=json.dumps({'email':'customer@unicloud.local','password':'Customer-Unique-12345','role':'customer'}),content_type='application/json').status_code==403\nheaders={'HTTP_X_CSRFTOKEN':c.cookies['csrftoken'].value}\nr=c.post('/api/login',data=json.dumps({'email':'customer@unicloud.local','password':'Customer-Unique-12345','role':'customer'}),content_type='application/json',**headers);assert r.status_code==200\nc.cookies.load(r.headers['Set-Cookie'])\nheaders={'HTTP_X_CSRFTOKEN':c.cookies['csrftoken'].value}\nassert c.get('/api/state').json()['live_transport']=='polling'\nfor length,expected in [('bad',400),('-1',400),(str(core.MAX_FILE+1),413)]:\n r=c.post('/api/profile',data=b'{}',content_type='application/json',CONTENT_LENGTH=length,**headers);assert r.status_code==expected,(length,r.status_code)\nassert c.get('/api/live').status_code==426\nassert c.get('/api/state')['X-Request-ID']\nprint('Django CSRF, cookie auth, polling, request validation and correlation passed')\n"
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT, text=True, capture_output=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

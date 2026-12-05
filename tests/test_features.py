import io, json, zipfile, unittest, sys
import os, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_api
from backend import core

class FeatureTests(unittest.TestCase):
    setUpClass = classmethod(lambda cls: test_api.TestAPI.setUpClass())
    call = test_api.TestAPI.call
    obj = test_api.TestAPI.obj
    login = test_api.TestAPI.login

    def stage(self, token, name, data, parent='', **kw):
        job = self.obj('POST', 'uploads/start', dict(name=name, size=len(data), parent=parent, **kw), t=token, status=201)['id']
        self.call('POST', 'uploads/chunk', data, t=token, query={'id': job, 'offset': '0'})
        return self.obj('POST', 'uploads/finish', {'id': job}, t=token, status=201)['id']

    def test_feature_resume_replace_restore_versions(self):
        c = self.login('customer')
        admin = self.login('admin')
        job = self.obj('POST', 'uploads/start', {'name': 'resume-version.txt', 'size': 6}, t=c, status=201)['id']
        self.call('POST', 'uploads/chunk', b'abc', t=c, query={'id': job, 'offset': '0'})
        self.assertEqual(self.obj('GET', 'uploads/status', t=c, query={'id': job})['offset'], 3)
        self.call('POST', 'uploads/chunk', b'bad', t=c, query={'id': job, 'offset': '0'}, status=409)
        self.call('POST', 'uploads/chunk', b'def', t=c, query={'id': job, 'offset': '3'})
        id = self.obj('POST', 'uploads/finish', {'id': job}, t=c, status=201)['id']
        self.assertEqual(self.obj('POST', 'uploads/finish', {'id': job}, t=c, status=201)['id'], id)
        self.call('GET', 'versions', t=admin, query={'id': id}, status=403)
        self.call('POST', 'uploads/start', {'name': 'resume-version.txt', 'size': 3}, t=c, status=409)
        self.stage(c, 'resume-version.txt', b'new', replace=True)
        versions = self.obj('GET', 'versions', t=c, query={'id': id})
        self.assertEqual(len(versions), 1)
        self.assertEqual(self.call('GET', 'items/' + id + '/download', t=c)[1], b'new')
        self.call('POST', 'versions/restore', {'id': versions[0]['id']}, t=c)
        self.assertEqual(self.call('GET', 'items/' + id + '/download', t=c)[1], b'abcdef')
        remaining = self.obj('GET', 'versions', t=c, query={'id': id})
        self.call('POST', 'versions/delete', {'id': remaining[0]['id']}, t=c)
        self.assertEqual(self.obj('GET', 'versions', t=c, query={'id': id}), [])

    def test_feature_folder_upload_and_zip_import(self):
        c = self.login('customer')
        id = self.stage(c, 'nested.txt', b'nested', path='Folder upload/Sub/nested.txt')
        item = next((r for r in self.obj('GET', 'state', t=c)['items'] if r['id'] == id))
        self.assertTrue(item['parent'])
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            archive.writestr('A/B.txt', b'import bytes')
            archive.writestr('Empty/', b'')
        result = self.obj('POST', 'restore-backup', output.getvalue(), t=c, status=201)
        items = self.obj('GET', 'state', t=c)['items']
        r = next((r for r in items if r['name'] == 'B.txt'))
        self.assertEqual(self.call('GET', 'items/' + r['id'] + '/download', t=c)[1], b'import bytes')
        self.assertTrue(any((x['name'] == 'Empty' for x in items)))
        self.assertTrue(result['id'])
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, 'w') as archive:
            archive.writestr('../escape.txt', b'bad')
        before = len(items)
        self.call('POST', 'restore-backup', bad.getvalue(), t=c, status=400)
        self.assertEqual(len(self.obj('GET', 'state', t=c)['items']), before)

    def test_feature_copy_folder_tree_and_contents(self):
        c = self.login('customer')
        root = self.obj('POST', 'folder', {'name': 'Copy source'}, t=c, status=201)['id']
        nested = self.obj('POST', 'folder', {'name': 'Nested'}, t=c, query=None, status=201)['id']
        self.call('POST', 'action', {'id': nested, 'action': 'move', 'parent': root}, t=c)
        file_id = self.obj('POST', 'upload', b'Folder copy content', t=c, query={'name': 'inside.txt', 'parent': nested}, status=201)['id']
        self.call('POST', 'action', {'id': root, 'action': 'copy', 'name': 'Copy destination'}, t=c)
        items = self.obj('GET', 'state', t=c)['items']
        copied_root = next(item for item in items if item['name'] == 'Copy destination')
        copied_nested = next(item for item in items if item['name'] == 'Nested' and item['parent'] == copied_root['id'])
        copied_file = next(item for item in items if item['name'] == 'inside.txt' and item['parent'] == copied_nested['id'])
        self.assertNotEqual(copied_file['id'], file_id)
        self.assertEqual(self.call('GET', 'items/' + copied_file['id'] + '/download', t=c)[1], b'Folder copy content')

    def test_feature_recovery_single_use(self):
        c = self.login('customer')
        self.call('POST', 'recovery/code', {'password': 'wrong'}, t=c, status=403)
        code = self.obj('POST', 'recovery/code', {'password': 'Customer-Unique-12345'}, t=c)['code']
        self.call('POST', 'recover', {'email': 'customer@unicloud.local', 'code': 'bad', 'password': 'Recovered-Password-12345'}, status=403)
        self.call('POST', 'recover', {'email': 'customer@unicloud.local', 'code': code, 'password': 'Recovered-Password-12345'})
        self.call('GET', 'state', t=c, status=401)
        self.call('POST', 'recover', {'email': 'customer@unicloud.local', 'code': code, 'password': 'Recovered-Password-12345'}, status=403)
        r = self.call('POST', 'login', {'email': 'customer@unicloud.local', 'password': 'Recovered-Password-12345', 'role': 'customer'})
        token = r[2]['Set-Cookie'].split(';')[0].split('=', 1)[1]
        self.call('POST', 'password', {'old': 'Recovered-Password-12345', 'new': 'Customer-Unique-12345'}, t=token)

    def test_feature_email_verified_signup_and_password_reset(self):
        from unittest.mock import patch
        from backend import features
        email = 'verified-signup@example.test'
        with patch.dict(os.environ, {'SMTP_HOST':'smtp.example.test','SMTP_FROM_EMAIL':'no-reply@example.test','PUBLIC_BASE_URL':'https://drive.example.test'}), patch.object(features, 'send_auth_email') as send:
            try:
                result = self.obj('POST', 'register', {'name':'Verified User','email':email,'password':'Signup-Password-12345'}, status=202)
                self.assertIn('verification link', result['message'])
                verification = re.search(r'\?verify=([A-Za-z0-9_-]+)', send.call_args.args[2]).group(1)
                self.call('POST', 'login', {'email':email,'password':'Signup-Password-12345','role':'customer'}, status=401)
                self.call('POST', 'verify-email', {'token':'invalid-token'}, status=400)
                self.call('POST', 'verify-email', {'token':verification})
                self.call('POST', 'verify-email', {'token':verification}, status=400)
                session = self.call('POST', 'login', {'email':email,'password':'Signup-Password-12345','role':'customer'})[2]['Set-Cookie'].split(';')[0].split('=',1)[1]
                reset = self.obj('POST', 'password-reset/request', {'email':email})
                self.assertIn('If an active account', reset['message'])
                reset_token = re.search(r'\?reset=([A-Za-z0-9_-]+)', send.call_args.args[2]).group(1)
                self.call('POST', 'password-reset/confirm', {'token':reset_token,'password':'Reset-Password-54321'})
                self.call('POST', 'password-reset/confirm', {'token':reset_token,'password':'Reset-Password-54321'}, status=400)
                self.call('GET', 'state', t=session, status=401)
                self.call('POST', 'login', {'email':email,'password':'Signup-Password-12345','role':'customer'}, status=401)
                self.call('POST', 'login', {'email':email,'password':'Reset-Password-54321','role':'customer'})
                self.call('POST', 'password-reset/request', {'email':'missing@example.test'})
            finally:
                with core.tx() as c:
                    user = core.one(c, 'SELECT id FROM users WHERE email=?', (email,))
                    if user:
                        for table, column in (('sessions','user_id'),('recovery','owner'),('password_resets','user_id'),('notifications','owner')):
                            core.q(c, 'DELETE FROM ' + table + ' WHERE ' + column + '=?', (user['id'],))
                        core.q(c, 'DELETE FROM events WHERE actor=?', (email,))
                        core.q(c, 'DELETE FROM users WHERE id=?', (user['id'],))
                    core.q(c, 'DELETE FROM pending_users WHERE email=?', (email,))

    def test_feature_email_configuration_and_unicloud_sender(self):
        from unittest.mock import patch
        from backend import features
        with patch.dict(os.environ, {'SMTP_HOST':'smtp.example.test','SMTP_FROM_EMAIL':'no-reply@example.test','SMTP_USERNAME':'mailer','SMTP_PASSWORD':'secret','PUBLIC_BASE_URL':'https://drive.example.test'}), patch.object(features.smtplib, 'SMTP') as smtp_factory:
            smtp = smtp_factory.return_value
            smtp.__enter__.return_value = smtp
            features.send_auth_email('person@example.test', 'Verify', 'Test message')
            sent_message = smtp.send_message.call_args.args[0]
            self.assertIn('Unicloud', sent_message['From'])
            smtp.starttls.assert_called_once()
            smtp.login.assert_called_once_with('mailer', 'secret')
        with patch.dict(os.environ, {'SMTP_HOST':'','SMTP_FROM_EMAIL':''}):
            with self.assertRaises(core.Error) as error:
                features.smtp_settings()
            self.assertEqual(error.exception.status, 503)

    def test_feature_local_signup_verification_without_smtp(self):
        from unittest.mock import patch
        email = 'local-verification@example.test'
        with patch.dict(os.environ, {'UNICLOUD_ENV':'development','SMTP_HOST':'','SMTP_FROM_EMAIL':'','SMTP_USERNAME':'','SMTP_PASSWORD':''}):
            try:
                result = self.obj('POST', 'register', {'name':'Local Signup','email':email,'password':'Local-Signup-Password-12345'}, status=202)
                self.assertIn('verification_url', result)
                token = re.search(r'\?verify=([A-Za-z0-9_-]+)', result['verification_url']).group(1)
                self.call('POST', 'login', {'email':email,'password':'Local-Signup-Password-12345','role':'customer'}, status=401)
                self.call('POST', 'verify-email', {'token':token})
                self.call('POST', 'login', {'email':email,'password':'Local-Signup-Password-12345','role':'customer'})
                with patch.dict(os.environ, {'UNICLOUD_ENV':'production'}):
                    self.call('POST', 'register', {'name':'Production Signup','email':'remote-verification@example.test','password':'Local-Signup-Password-12345'}, status=503)
            finally:
                with core.tx() as c:
                    user = core.one(c, 'SELECT id FROM users WHERE email=?', (email,))
                    if user:
                        for table, column in (('sessions','user_id'),('recovery','owner'),('password_resets','user_id'),('notifications','owner')):
                            core.q(c, 'DELETE FROM ' + table + ' WHERE ' + column + '=?', (user['id'],))
                        core.q(c, 'DELETE FROM users WHERE id=?', (user['id'],))
                    core.q(c, 'DELETE FROM pending_users WHERE email IN (?,?)', (email,'remote-verification@example.test'))

    def test_feature_existing_database_migrates_role_constraint(self):
        import sqlite3, tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'unicloud.sqlite3'
            connection = sqlite3.connect(path)
            connection.execute('CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT UNIQUE NOT NULL, status TEXT NOT NULL, quota BIGINT NOT NULL)')
            connection.execute('INSERT INTO users VALUES (?,?,?,?,?,?,?)', ('existing-admin','admin@example.test','Admin',core.hashpass('Admin-Password-12345'),'admin','active',1024))
            connection.execute('INSERT INTO users VALUES (?,?,?,?,?,?,?)', ('existing-customer','customer@example.test','Customer',core.hashpass('Customer-Password-12345'),'customer','active',1024))
            connection.commit()
            connection.close()
            with patch.object(core, 'DATA', Path(directory)):
                core.initialize()
                with core.tx() as c:
                    self.assertEqual(len(core.allrows(c, 'SELECT id FROM users')), 2)
                    core.q(c, 'INSERT INTO users VALUES (?,?,?,?,?,?,?)', ('new-customer','new@example.test','New',core.hashpass('New-Password-12345'),'customer','active',1024))
                    self.assertEqual(len(core.allrows(c, 'SELECT id FROM users WHERE role=?', ('customer',))), 2)

    def test_feature_private_office_preview_conversion(self):
        import subprocess
        from unittest.mock import patch
        c = self.login('customer')
        admin = self.login('admin')
        item = self.obj('POST', 'upload', b'private docx bytes', t=c, query={'name':'preview.docx'}, status=201)['id']
        path = 'items/' + item + '/preview'
        with patch.dict(os.environ, {'OFFICE_PREVIEW_ENABLED':'1','LIBREOFFICE_PATH':'soffice'}), patch.object(core.shutil, 'which', return_value='soffice'):
            def convert(command, **kwargs):
                source = Path(command[-1])
                output = Path(command[command.index('--outdir') + 1]) / (source.stem + '.pdf')
                self.assertEqual(source.read_bytes(), b'private docx bytes')
                self.assertNotIn('JWT_SECRET', kwargs['env'])
                output.write_bytes(b'%PDF-1.4\\nprivate preview')
                return subprocess.CompletedProcess(command, 0, b'')
            with patch.object(core.subprocess, 'run', side_effect=convert):
                status, content, headers = core.handle('GET', '/api/' + path, {'format':'pdf'}, c)
                self.assertEqual(status, 200)
                self.assertEqual(content, b'%PDF-1.4\\nprivate preview')
                self.assertEqual(headers['Content-Type'], 'application/pdf')
                self.assertIn('no-store', headers['Cache-Control'])
                self.assertEqual(core.handle('GET', '/api/' + path, {'format':'pdf'}, admin)[0], 403)
        with patch.dict(os.environ, {'OFFICE_PREVIEW_ENABLED':'0'}):
            self.assertEqual(core.handle('GET', '/api/' + path, {'format':'pdf'}, c)[0], 503)

    def test_feature_websocket_sends_authenticated_notification_updates(self):
        import json, threading, time
        from websockets.sync.client import connect
        from websockets.exceptions import InvalidStatus
        from backend.local_server import Handler, ThreadingHTTPServer
        c = self.login('customer')
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        address = '127.0.0.1:' + str(server.server_port)
        try:
            with connect(
                'ws://' + address + '/api/live',
                origin='http://' + address,
                additional_headers={'Cookie':'unicloud_session=' + c},
                open_timeout=3,
                ping_interval=None,
                proxy=None,
            ) as websocket:
                time.sleep(0.1)
                self.obj('POST', 'folder', {'name':'Live event'}, t=c, status=201)
                self.assertEqual(json.loads(websocket.recv(timeout=6)), {'type':'changed'})
            with self.assertRaises(InvalidStatus) as unauthorized:
                connect(
                    'ws://' + address + '/api/live',
                    origin='http://' + address,
                    open_timeout=3,
                    ping_interval=None,
                    proxy=None,
                )
            self.assertEqual(unauthorized.exception.response.status_code, 401)
            with self.assertRaises(InvalidStatus) as cross_origin:
                connect(
                    'ws://' + address + '/api/live',
                    origin='http://attacker.example',
                    additional_headers={'Cookie':'unicloud_session=' + c},
                    open_timeout=3,
                    ping_interval=None,
                    proxy=None,
                )
            self.assertEqual(cross_origin.exception.response.status_code, 403)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_feature_notification_read_scope(self):
        c = self.login('customer')
        self.obj('POST', 'folder', {'name': 'Notification folder'}, t=c, status=201)
        rows = self.obj('GET', 'state', t=c)['notifications']
        self.assertTrue(rows)
        self.assertTrue(any((not x['seen'] for x in rows)))
        admin = self.login('admin')
        self.call('POST', 'notifications/read', {'ids': [x['id'] for x in rows]}, t=admin)
        self.assertTrue(any(not x['seen'] for x in self.obj('GET', 'state', t=c)['notifications']))
        self.call('POST', 'notifications/read', {'ids': [x['id'] for x in rows]}, t=c)
        self.assertTrue(all((x['seen'] for x in self.obj('GET', 'state', t=c)['notifications'])))

    def test_feature_upload_limits_and_zip_failures(self):
        c = self.login('customer')
        admin = self.login('admin')
        self.call('POST', 'uploads/start', {'name': 'too-big.txt', 'size': core.MAX_FILE + 1}, t=c, status=413)
        job = self.obj('POST', 'uploads/start', {'name': 'incomplete.txt', 'size': 6}, t=c, status=201)['id']
        self.call('GET', 'uploads/status', t=admin, query={'id': job}, status=403)
        self.call('POST', 'uploads/finish', {'id': job}, t=c, status=400)
        self.call('POST', 'uploads/chunk', b'oversized', t=c, query={'id': job, 'offset': '0'}, status=413)
        self.call('POST', 'restore-backup', b'not a ZIP', t=c, status=400)
        self.call('POST', 'restore-backup', b'not a ZIP', t=admin, status=403)
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            archive.writestr('A.txt', b'one')
            archive.writestr('a.txt', b'two')
        self.call('POST', 'restore-backup', output.getvalue(), t=c, status=400)

    def test_feature_import_rollback_and_recovery_limits(self):
        c = self.login('customer')
        before = self.obj('GET', 'state', t=c)
        objects_before = set((core.DATA / 'objects').iterdir())
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            archive.writestr('first.txt', b'created then rolled back')
            archive.writestr('conflict', b'file instead of folder')
            archive.writestr('conflict/child.txt', b'invalid hierarchy')
        self.call('POST', 'restore-backup', output.getvalue(), t=c, status=400)
        self.assertEqual(len(self.obj('GET', 'state', t=c)['items']), len(before['items']))
        self.assertEqual(set((core.DATA / 'objects').iterdir()), objects_before)
        for _ in range(8):
            self.call('POST', 'recover', {'email': 'unknown@example.test', 'code': 'wrong', 'password': 'Long-Password-12345'}, status=403)
        self.call('POST', 'recover', {'email': 'unknown@example.test', 'code': 'wrong', 'password': 'Long-Password-12345'}, status=429)

    def test_malformed_json_requests_return_actionable_errors(self):
        c = self.login('customer')
        for path in ('login', 'action', 'share', 'uploads/start', 'recover', 'notifications/read'):
            self.call('POST', path, b'[]', t=c, status=400)
            self.call('POST', path, b'{invalid', t=c, status=400)
        self.call('POST', 'action', {'id': {'invalid': True}, 'action': 'trash'}, t=c, status=400)
        self.call('POST', 'notifications/read', {'ids': 'not-a-list'}, t=c, status=400)
        self.call('POST', 'share', {'id': 'missing', 'download': 'false'}, t=c, status=400)

    def test_feature_share_permissions(self):
        c = self.login('customer')
        admin = self.login('admin')
        folder = self.obj('POST', 'folder', {'name': 'Shared protected folder'}, t=c, status=201)['id']
        id = self.stage(c, 'shared-view.txt', b'preview content', folder)
        share = self.obj('POST', 'share', {'id': folder, 'download': False, 'password': 'Share-Password-123', 'days': 1}, t=c, status=201)['id']
        self.assertTrue(self.obj('GET', 'public/' + share)['locked'])
        self.call('GET', 'public/' + share + '/items/' + id + '/preview', status=403)
        self.call('POST', 'public/' + share + '/unlock', {'password': 'incorrect'}, status=403)
        grant = self.obj('POST', 'public/' + share + '/unlock', {'password': 'Share-Password-123'})['grant']
        data = self.obj('GET', 'public/' + share, query={'grant': grant})
        self.assertEqual(data['kind'], 'folder')
        self.assertEqual(self.call('GET', 'public/' + share + '/items/' + id + '/preview', query={'grant': grant})[1], b'preview content')
        self.call('GET', 'public/' + share + '/items/' + id + '/download', query={'grant': grant}, status=403)
        self.call('GET', 'public/' + share + '/items/nonexistent/preview', query={'grant': grant}, status=404)
        self.call('POST', 'revoke', {'id': share}, t=c)
        self.call('GET', 'public/' + share, query={'grant': grant}, status=404)
        invited = self.obj('POST', 'share', {'id': id, 'download': True, 'recipient': 'admin@unicloud.local'}, t=c, status=201)['id']
        self.call('GET', 'public/' + invited, status=401)
        self.assertEqual(self.call('GET', 'public/' + invited + '/download', t=admin)[1], b'preview content')
        self.call('GET', 'items/' + id + '/download', t=admin, status=403)
if __name__ == '__main__':
    unittest.main()

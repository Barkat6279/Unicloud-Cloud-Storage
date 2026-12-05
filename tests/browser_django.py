"""Real browser through Waitress + Django, including framework CSRF enforcement."""
import os, sys, tempfile, secrets, threading, io, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.update(UNICLOUD_DATA=tempfile.mkdtemp(), UNICLOUD_ENV='development', DB_MODE='sqlite', STORAGE_MODE='local', JWT_SECRET=secrets.token_hex(48), DJANGO_SECRET_KEY=secrets.token_hex(48), DJANGO_SETTINGS_MODULE='backend.django_settings', DJANGO_ALLOWED_HOSTS='127.0.0.1,localhost')
os.environ.pop('SECURE_COOKIE', None)
from backend import core
core.initialize()
core.seed_accounts('Admin-Unique-12345', 'Customer-Unique-12345')
from backend.wsgi import application
from waitress import create_server
server = create_server(application, host='127.0.0.1', port=0, threads=4)
threading.Thread(target=server.run, daemon=True).start()
base = 'http://127.0.0.1:' + str(server.effective_port)
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        errors = []
        sockets = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('websocket', lambda socket: sockets.append(socket.url))
        page.set_default_timeout(10000)
        page.goto(base)
        page.get_by_role('heading', name='Welcome back', exact=True).wait_for()
        cookies = page.context.cookies()
        assert any((c['name'] == 'csrftoken' for c in cookies))
        bad = page.request.post(base + '/api/login', data={'email': 'customer@unicloud.local', 'password': 'Customer-Unique-12345', 'role': 'customer'})
        assert bad.status == 403
        page.locator('input[name=email]').fill('customer@unicloud.local')
        page.locator('input[name=password]').fill('Customer-Unique-12345')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.get_by_role('heading', name='Welcome back, Customer', exact=True).wait_for()
        assert not sockets
        state = page.request.get(base + '/api/state')
        assert state.status == 200
        assert state.json()['live_transport'] == 'polling'
        assert state.headers.get('x-request-id')
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='My Drive', exact=True).click()
        page.get_by_role('button', name='New Folder', exact=True).click()
        page.get_by_role('textbox', name='Name', exact=True).fill('Django CSRF folder')
        page.get_by_role('button', name='Create folder', exact=True).click()
        page.get_by_text('Folder created', exact=True).wait_for()
        page.locator('#file-upload').set_input_files({'name': 'Django real browser.txt', 'mimeType': 'text/plain', 'buffer': b'Actual Django upload'})
        page.get_by_text('Saved', exact=True).wait_for()
        page.get_by_role('button', name='Close uploads', exact=True).click()
        item = next((r for r in page.request.get(base + '/api/state').json()['items'] if r['name'] == 'Django real browser.txt'))
        assert page.request.get(base + '/api/items/' + item['id'] + '/download').body() == b'Actual Django upload'
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='Settings', exact=True).click()
        page.get_by_role('navigation', name='Settings sections').get_by_role('button', name='Backup', exact=True).click()
        with page.expect_download() as pending:
            page.get_by_role('button', name='Download backup', exact=True).click()
        with zipfile.ZipFile(pending.value.path()) as archive:
            assert archive.read('Django real browser.txt') == b'Actual Django upload'
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            archive.writestr('Imported.txt', b'CSRF import')
        page.locator('#restore-backup').set_input_files({'name': 'backup.zip', 'mimeType': 'application/zip', 'buffer': output.getvalue()})
        page.get_by_text('Backup restored into a new folder', exact=True).wait_for()
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='Sign out', exact=True).click()
        page.get_by_role('button', name='Sign in', exact=True).wait_for()
        assert page.request.get(base + '/api/state').status == 401
        assert not errors, errors
        print('Waitress + Django: CSRF rejection, rotating-cookie login, polling, folder/chunk upload, download, backup/import, logout and request IDs passed', flush=True)
        browser.close()
finally:
    server.close()
    server.task_dispatcher.shutdown()

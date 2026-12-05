"""Keyboard, responsive controls and recoverable HTTP error acceptance tests."""
import os, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['UNICLOUD_DATA'] = tempfile.mkdtemp()
os.environ['DB_MODE'] = 'sqlite'
os.environ['STORAGE_MODE'] = 'local'
os.environ.pop('SECURE_COOKIE', None)
from backend import core
from backend.local_server import Handler, ThreadingHTTPServer
core.initialize()
core.seed_accounts('Admin-Unique-12345', 'Customer-Unique-12345')
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:' + str(server.server_port)
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(7000)
        page.route('**/api/state', lambda route: route.fulfill(status=503, json={'error': 'Service temporarily unavailable'}))
        page.goto(base)
        page.get_by_role('heading', name='Unable to load Unicloud').wait_for()
        page.get_by_role('alert').filter(has_text='Service temporarily unavailable').wait_for()
        page.unroute('**/api/state')
        page.get_by_role('button', name='Retry connection', exact=True).click()
        page.get_by_role('button', name='Sign in', exact=True).wait_for()
        page.get_by_role('button', name='Create an account', exact=True).click()
        page.get_by_role('heading', name='Create your account').wait_for()
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({'width':width,'height':844})
            page.wait_for_function('document.documentElement.scrollWidth<=innerWidth')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'signup overflow at {width}px'
        page.get_by_role('button', name='Back to sign in', exact=True).click()
        page.get_by_role('button', name='Forgot password?', exact=True).click()
        page.get_by_role('heading', name='Reset your password').wait_for()
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({'width':width,'height':844})
            page.wait_for_function('document.documentElement.scrollWidth<=innerWidth')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'email reset overflow at {width}px'
        page.get_by_role('button', name='Back to sign in', exact=True).click()
        page.set_viewport_size({'width':390,'height':844})
        page.locator('input[name=email]').fill('customer@unicloud.local')
        page.locator('input[name=password]').fill('Incorrect-12345')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.get_by_role('alert').wait_for()
        assert page.locator('input[name=email]').input_value() == 'customer@unicloud.local'
        page.locator('input[name=password]').fill('Customer-Unique-12345')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.locator('.app-shell').wait_for()
        assert page.get_by_role('button', name='Notifications', exact=True).is_visible()
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='Close navigation', exact=True).wait_for()
        assert page.evaluate('document.activeElement.classList.contains("close-navigation")')
        for _ in range(14):
            page.keyboard.press('Tab')
            assert page.evaluate('Boolean(document.activeElement.closest(".sidebar"))')
        page.get_by_role('button', name='My Drive', exact=True).click()
        page.get_by_role('heading', name='My Drive', exact=True).wait_for()
        assert page.evaluate('document.activeElement.tagName') == 'H1'
        page.locator('.skip-link').focus()
        page.keyboard.press('Enter')
        assert page.evaluate('document.activeElement.id') == 'main-content'
        page.get_by_role('button', name='Open profile menu', exact=True).click()
        assert page.evaluate('document.activeElement.textContent') == 'Manage profile'
        page.keyboard.press('ArrowDown')
        assert page.evaluate('document.activeElement.textContent') == 'Settings'
        page.keyboard.press('Escape')
        assert page.get_by_role('button', name='Open profile menu', exact=True).evaluate('(e)=>e===document.activeElement')
        page.locator('#file-upload').set_input_files({'name': 'Keyboard test.txt', 'mimeType': 'text/plain', 'buffer': b'Keyboard content'})
        page.get_by_text('Saved', exact=True).wait_for()
        page.get_by_role('button', name='Close uploads').click()
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='Manage storage', exact=True).click()
        page.get_by_role('heading', name='Storage', exact=True).wait_for()
        for label in ('Browse My Drive', 'Review Trash', 'Download backup'):
            page.get_by_role('button', name=label, exact=True).wait_for()
        with page.expect_download() as backup:
            page.get_by_role('button', name='Download backup', exact=True).click()
        assert backup.value.suggested_filename == 'Unicloud-backup.zip'
        page.get_by_role('button', name='Review Trash', exact=True).click()
        page.get_by_role('heading', name='Trash', exact=True).wait_for()
        page.get_by_role('button', name='Open navigation', exact=True).click()
        page.get_by_role('button', name='Manage storage', exact=True).click()
        page.get_by_role('heading', name='Storage', exact=True).wait_for()
        page.get_by_role('checkbox', name='Select Keyboard test.txt', exact=True).check()
        actions = page.get_by_role('group', name='Selected file actions')
        actions.get_by_role('button', name='Move to Trash', exact=True).click()
        page.get_by_role('dialog').get_by_text('Move the selected items to trash?', exact=True).wait_for()
        page.get_by_role('dialog').get_by_role('button', name='Cancel', exact=True).click()
        actions.get_by_role('button', name='Clear selection', exact=True).click()
        page.get_by_role('button', name='Browse My Drive', exact=True).click()
        page.get_by_role('heading', name='My Drive', exact=True).wait_for()
        trigger = page.get_by_role('button', name='Actions for Keyboard test.txt', exact=True)
        trigger.focus()
        page.keyboard.press('Enter')
        assert page.evaluate('document.activeElement.getAttribute("role")') == 'menuitem'
        page.keyboard.press('End')
        assert 'Move to trash' in page.evaluate('document.activeElement.textContent')
        page.keyboard.press('Home')
        assert 'Preview' in page.evaluate('document.activeElement.textContent')
        page.keyboard.press('Escape')
        assert trigger.evaluate('(e)=>e===document.activeElement')
        trigger.click()
        page.get_by_role('menuitem', name='Rename', exact=False).click()
        name = page.get_by_role('textbox', name='Name', exact=True)
        assert name.evaluate('(e)=>e===document.activeElement')
        for _ in range(12):
            page.keyboard.press('Tab')
            assert page.evaluate('Boolean(document.activeElement.closest("[role=dialog]"))')
        page.route('**/api/action', lambda route: route.fulfill(status=409, json={'error': 'A file with this name already exists.'}))
        name.fill('Conflicting name.txt')
        page.get_by_role('button', name='Save', exact=True).click()
        page.get_by_text('A file with this name already exists.', exact=True).first.wait_for()
        assert name.input_value() == 'Conflicting name.txt'
        assert name.is_visible()
        page.unroute('**/api/action')
        page.get_by_role('button', name='Save', exact=True).click()
        page.get_by_role('dialog').wait_for(state='hidden')
        page.route('**/api/state', lambda route: route.fulfill(status=503, body='temporarily down', content_type='text/html'))
        page.get_by_role('button', name='New Folder', exact=True).click()
        page.get_by_role('textbox', name='Name', exact=True).fill('Saved with refresh failure')
        page.get_by_role('button', name='Create folder', exact=True).click()
        page.locator('.connection-banner').wait_for()
        page.get_by_role('button', name='Retry connection', exact=True).click()
        page.locator('.connection-banner').wait_for()
        page.unroute('**/api/state')
        page.get_by_role('button', name='Retry connection', exact=True).click()
        page.locator('.connection-banner').wait_for(state='hidden')
        response = page.request.post(base + '/api/upload?name=Broken-preview.png', data=b'invalid image bytes', headers={'Content-Type': 'application/octet-stream'})
        assert response.status == 201
        page.reload()
        page.locator('.app-shell').wait_for()
        page.get_by_role('button', name='Broken-preview.png Image', exact=False).click()
        page.get_by_role('status').filter(has_text='This preview could not be loaded.').wait_for()
        page.get_by_role('button', name='Close dialog', exact=True).click()
        folder=page.request.post(base+'/api/folder',data={'name':'Bulk regression folder'}).json()['id']
        page.request.post(base+'/api/upload?name=Bulk%20regression%20child.txt&parent='+folder,data=b'Bulk test')
        page.reload();page.locator('.app-shell').wait_for()
        page.get_by_role('textbox',name='Search files and folders',exact=True).fill('Bulk regression')
        page.get_by_role('checkbox',name='Select visible files',exact=True).check()
        page.get_by_role('button',name='Trash 2',exact=True).click();page.get_by_role('button',name='Move to trash',exact=True).click()
        page.get_by_text('Selected items updated',exact=True).wait_for()
        state=page.request.get(base+'/api/state').json()
        assert all(item['trash'] for item in state['items'] if item['name'].startswith('Bulk regression'))
        page.get_by_role('textbox',name='Search files and folders',exact=True).fill('')
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if width <= 700:
                assert page.get_by_role('button', name='Actions for Broken-preview.png', exact=True).evaluate('(e)=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth;}')
        assert not errors, errors
        print('Signup/reset responsive forms, startup retry, failed login, phone notifications, drawer focus, skip link, menu keys, modal trap, retained drafts, failed refresh retry, corrupt preview fallback and responsive widths passed', flush=True)
        browser.close()
finally:
    server.shutdown()
    server.server_close()

"""Capture every route and settings section at desktop, tablet and phone widths."""
import base64, json, os, struct, sys, tempfile, threading, zlib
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

def sample_image():
    width, height = 240, 140
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            if (x - 190) ** 2 + (y - 34) ** 2 < 18 ** 2:
                color = (255, 202, 92)
            elif abs(x - 78) < 48 and y > 110 - (48 - abs(x - 78)):
                color = (102, 171, 126)
            elif y > 119 - abs(x - 188) // 5:
                color = (61, 143, 96)
            else:
                color = (204, 231, 248)
            row.extend(color)
        rows.append(row)

    def chunk(kind, data):
        body = kind + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))

def call(method, path, data=None, token='', query=None):
    r = core.handle(method, '/api/' + path, query or {}, token, data if isinstance(data, bytes) else json.dumps(data or {}).encode())
    assert 200 <= r[0] < 300, (path, r[0], r[1])
    return (json.loads(r[1]), r[2])
u, headers = call('POST', 'login', {'email': 'customer@unicloud.local', 'password': 'Customer-Unique-12345', 'role': 'customer'})
token = headers['Set-Cookie'].split(';')[0].split('=', 1)[1]
folder, _ = call('POST', 'folder', {'name': 'Project documents'}, token)
file, _ = call('POST', 'upload', b'Quarterly review notes and acceptance criteria.', token, {'name': 'Quarterly Project Review and Acceptance Criteria for Cloud Storage Migration 2026.txt'})
call('POST', 'upload', sample_image(), token, {'name': 'Product reference image.png'})
protected_file, _ = call('POST', 'upload', b'Preview-only sample contents.', token, {'name': 'Preview-only sample.txt'})
trash, _ = call('POST', 'upload', b'trash', token, {'name': 'Old draft.txt'})
call('POST', 'action', {'id': trash['id'], 'action': 'trash'}, token)
share, _ = call('POST', 'share', {'id': file['id'], 'download': True}, token)
locked, _ = call('POST', 'share', {'id': protected_file['id'], 'download': False, 'password': 'Protected-12345'}, token)
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:' + str(server.server_port)
output = Path(os.environ.get('UNICLOUD_REVIEW_OUTPUT', str(ROOT / 'docs' / 'visual-review')))
output.mkdir(parents=True, exist_ok=True)
report = []
errors = []
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True)
        for role in ('customer', 'admin'):
            context = browser.new_context(reduced_motion='reduce')
            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base)
            page.locator('input[name=email]').fill(role + '@unicloud.local')
            page.locator('input[name=password]').fill(role.title() + '-Unique-12345')
            if role == 'admin':
                page.get_by_role('button', name='Administrator', exact=True).click()
            page.get_by_role('button', name='Sign in', exact=True).click()
            page.locator('.app-shell').wait_for()
            routes = ['home', 'drive', 'shared', 'trash', 'storage', 'activity', 'notifications', 'profile', 'settings'] if role == 'customer' else ['home', 'users', 'adminfiles', 'storage', 'adminshares', 'activity', 'settings']
            for width, height in [(1440, 900), (768, 1024), (390, 844), (320, 740)]:
                page.set_viewport_size({'width': width, 'height': height})
                targets = [(r, None) for r in routes] + ([('settings', s) for s in ['Storage', 'Activity tracking', 'Backup', 'Security']] if role == 'customer' else [])
                for route, section in targets:
                    page.goto(base + '/#/' + route)
                    page.locator('.app-shell').wait_for()
                    page.locator('h1').first.wait_for()
                    if route == 'settings' and role == 'customer' and (not section):
                        page.get_by_role('navigation', name='Settings sections').get_by_role('button', name='Overview', exact=True).click()
                    if section:
                        page.get_by_role('navigation', name='Settings sections').get_by_role('button', name=section, exact=True).click()
                    page.wait_for_timeout(80)
                    filename = role + '-' + route + ('-' + section.replace(' ', '-') if section else '') + '-' + str(width) + '.png'
                    page.screenshot(path=str(output / filename), full_page=True)
                    info = page.evaluate("()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,unnamed:[...document.querySelectorAll('button,a,input:not([type=hidden]),select,textarea')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.hidden&&!e.closest('[inert]')&&!(e.getAttribute('aria-label')||e.getAttribute('aria-labelledby')||e.innerText?.trim()||e.labels?.length||e.querySelector('img[alt],svg[aria-label],[role=img]'))).map(e=>e.outerHTML.slice(0,180)),tableOverflow:(()=>{const t=document.querySelector('.admin-files');return t? t.parentElement.scrollWidth>t.parentElement.clientWidth:false})(),folderSize:(()=>{const r=[...document.querySelectorAll('.admin-files tbody tr')].find(x=>x.innerText.includes('Project documents'));return r?.cells[4]?.innerText.trim()??null})(),textClamp:(()=>{const e=document.querySelector('.activity-row strong, .notice-row strong');return e?getComputedStyle(e).webkitLineClamp:null})()})")
                    report.append({'role': role, 'route': route, 'section': section, 'image': filename, **info})
            for width in (1440, 390):
                page.set_viewport_size({'width': width, 'height': 844})
                if role == 'customer':
                    page.goto(base + '/#/drive')
                    page.locator('.app-shell').wait_for()
                    page.get_by_role('button', name='New Folder', exact=True).click()
                    page.get_by_role('dialog').wait_for()
                    label = 'customer-new-folder-' + str(width) + '.png'
                    page.screenshot(path=str(output / label), full_page=True)
                    report.append({'role': role, 'route': 'new-folder-dialog', 'image': label, **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
                    page.keyboard.press('Escape')
                    for action in ['Preview', 'Share link', 'Make a copy', 'Version history', 'File details', 'Rename', 'Move', 'Move to trash']:
                        page.get_by_role('button', name='Actions for Quarterly Project Review and Acceptance Criteria for Cloud Storage Migration 2026.txt', exact=True).click()
                        page.get_by_role('menuitem', name=action, exact=True).click()
                        page.get_by_role('dialog').wait_for()
                        if action == 'Version history':
                            page.get_by_text('No earlier versions yet.', exact=True).wait_for()
                        label = 'customer-dialog-' + action.replace(' ', '-') + '-' + str(width) + '.png'
                        page.screenshot(path=str(output / label), full_page=True)
                        report.append({'role': role, 'route': action + ' dialog', 'image': label, **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
                        page.keyboard.press('Escape')
                    page.get_by_role('textbox', name='Search files and folders', exact=True).fill('No matching files in this workspace')
                    page.locator('.empty').wait_for()
                    label = 'customer-empty-search-' + str(width) + '.png'
                    page.screenshot(path=str(output / label), full_page=True)
                    report.append({'role': role, 'route': 'empty-search', 'image': label, **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
                    page.get_by_role('textbox', name='Search files and folders', exact=True).fill('')
                else:
                    page.goto(base + '/#/users')
                    page.locator('.app-shell').wait_for()
                    page.get_by_role('button', name='Manage', exact=True).click()
                    page.get_by_role('dialog').wait_for()
                    label = 'admin-manage-user-' + str(width) + '.png'
                    page.screenshot(path=str(output / label), full_page=True)
                    report.append({'role': role, 'route': 'manage-user-dialog', 'image': label, **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
                    page.keyboard.press('Escape')
            context.close()
        context = browser.new_context(reduced_motion='reduce')
        page = context.new_page()
        for width in (1440, 390, 320):
            page.set_viewport_size({'width': width, 'height': 844})
            for name, url in [('login', base), ('public', base + '/#/share/' + share['id']), ('protected', base + '/#/share/' + locked['id']), ('expired', base + '/#/share/invalid-link')]:
                page.goto(url)
                page.locator('h1,h2').first.wait_for()
                page.wait_for_timeout(100)
                filename = name + '-' + str(width) + '.png'
                page.screenshot(path=str(output / filename), full_page=True)
                report.append({'role': 'guest', 'route': name, 'image': filename, **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
            page.goto(base)
            page.get_by_role('button', name='Forgot password?', exact=True).click()
            page.screenshot(path=str(output / ('recovery-' + str(width) + '.png')), full_page=True)
            report.append({'role': 'guest', 'route': 'recovery', 'image': 'recovery-' + str(width) + '.png', **page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')})
        browser.close()
finally:
    server.shutdown()
    server.server_close()
(output / 'report.json').write_text(json.dumps({'pages': report, 'errors': errors}, indent=2))
print('Screenshots:', output, flush=True)
print('Pages reviewed:', len(report), 'overflow:', [r['image'] for r in report if r['scrollWidth'] > r['width']], 'unnamed:', [(r['image'], r.get('unnamed')) for r in report if r.get('unnamed')], 'JS errors:', errors, flush=True)
assert not errors, errors
assert not [r for r in report if r['scrollWidth'] > r['width']], 'Page overflow detected'
assert not [r for r in report if r.get('unnamed')], 'Unnamed control detected'
assert all(r['textClamp'] == '2' for r in report if r['role'] == 'customer' and r['route'] in ('activity', 'notifications')), 'Long text should be clamped to two lines'
assert not [r for r in report if r['role'] == 'admin' and r['width'] <= 1050 and r['route'] in ('home', 'adminfiles') and r['tableOverflow']], 'Admin metadata table overflows its viewport'
assert all(r['folderSize'] == '\u2014' for r in report if r['role'] == 'admin' and r['route'] == 'home'), 'Folder size dash is not rendered as an em dash'
import html
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None, headless=True)
    for offset in range(0, len(report), 24):
        page = browser.new_page(viewport={'width': 1440, 'height': 1800})
        tiles = ''.join(('<figure><figcaption>' + html.escape(row['image']) + '</figcaption><img src="data:image/png;base64,' + base64.b64encode((output / row['image']).read_bytes()).decode() + '"></figure>' for row in report[offset:offset + 24]))
        page.set_content('<style>body{margin:0;background:#e7eaf0;font:12px Arial;display:grid;grid-template-columns:repeat(4,1fr);gap:8px}figure{margin:0;background:white;padding:8px;height:288px}figcaption{height:26px}img{width:100%;height:254px;object-fit:contain;object-position:top}</style>' + tiles)
        page.screenshot(path=str(output / ('sheet-' + str(offset // 24 + 1) + '.png')), full_page=True)
        page.close()
    browser.close()

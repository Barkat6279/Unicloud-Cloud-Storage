"""Operational controls. No secrets or bearer tokens are written to request logs."""
import os, json, time, uuid, logging, hashlib, hmac, tempfile, subprocess, shutil, ipaddress
from pathlib import Path
from . import core as C
LOGGER = logging.getLogger('unicloud.requests')
SCHEMA = ['CREATE TABLE IF NOT EXISTS object_integrity (object_key TEXT PRIMARY KEY, sha256 TEXT NOT NULL, size BIGINT NOT NULL)', 'CREATE TABLE IF NOT EXISTS pending_deletes (object_key TEXT PRIMARY KEY, created BIGINT NOT NULL, attempts INTEGER NOT NULL)', 'CREATE TABLE IF NOT EXISTS audit_events (id TEXT PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL, status INTEGER NOT NULL, created TEXT NOT NULL)', 'CREATE TABLE IF NOT EXISTS http_metrics (id TEXT PRIMARY KEY, route TEXT NOT NULL, method TEXT NOT NULL, status INTEGER NOT NULL, duration_ms BIGINT NOT NULL, created TEXT NOT NULL)', 'CREATE TABLE IF NOT EXISTS backup_leases (id TEXT PRIMARY KEY, expires BIGINT NOT NULL)', 'CREATE TABLE IF NOT EXISTS service_checks (name TEXT PRIMARY KEY, verified BIGINT NOT NULL)']

def raw_delete(key):
    if C.STORE == 's3':
        import boto3
        boto3.client('s3').delete_object(Bucket=C.BUCKET, Key=key)
    else:
        (C.DATA / 'objects' / key).unlink(missing_ok=True)

def flush_deletes(limit=50):
    try:
        with C.LOCK:
            c = C.connect()
            try:
                if C.one(c, 'SELECT id FROM backup_leases WHERE expires>?', (int(time.time()),)):
                    return
                for row in C.allrows(c, 'SELECT object_key FROM pending_deletes ORDER BY created LIMIT ?', (limit,)):
                    key = row['object_key']
                    referenced = C.one(c, 'SELECT id FROM items WHERE object_key=?', (key,)) or C.one(c, 'SELECT id FROM versions WHERE object_key=?', (key,))
                    if referenced:
                        continue
                    try:
                        raw_delete(key)
                    except Exception:
                        C.q(c, 'UPDATE pending_deletes SET attempts=attempts+1 WHERE object_key=?', (key,))
                        continue
                    C.q(c, 'DELETE FROM object_integrity WHERE object_key=?', (key,))
                    C.q(c, 'DELETE FROM pending_deletes WHERE object_key=?', (key,))
                c.commit()
            finally:
                c.close()
    except Exception:
        LOGGER.error('deletion_retry_pending')

def integrity(key):
    c = getattr(C.TRANSACTION, 'connection', None)
    owned = c is None
    if owned:
        c = C.connect()
    try:
        return C.one(c, 'SELECT sha256,size FROM object_integrity WHERE object_key=?', (key,))
    finally:
        if owned:
            c.close()

def validate_upload(name, data, mime=''):
    if b'EICAR-STANDARD-ANTIVIRUS-TEST-FILE' in data:
        raise C.Error('The upload was rejected by the safety check.', 422)
    strict = os.environ.get('VALIDATE_FILE_SIGNATURES', '1' if os.environ.get('UNICLOUD_ENV') == 'production' else '0') == '1'
    if strict:
        signatures = {'application/pdf': (b'%PDF-',), 'image/png': (b'\x89PNG\r\n\x1a\n',), 'image/jpeg': (b'\xff\xd8\xff',), 'image/gif': (b'GIF87a', b'GIF89a')}
        if mime in signatures and (not data.startswith(signatures[mime])):
            raise C.Error('The file contents do not match the declared type.', 422)
    command = os.environ.get('UPLOAD_SCANNER_COMMAND', '')
    if not command:
        if os.environ.get('UNICLOUD_ENV') == 'production':
            raise C.Error('Upload scanning is not configured. Contact the administrator.', 503)
        return
    try:
        args = json.loads(command)
        if not isinstance(args, list) or not args or (not all((isinstance(x, str) for x in args))) or (not any(('{file}' in x for x in args))):
            raise ValueError()
    except (ValueError, TypeError):
        raise C.Error('Upload scanner configuration is invalid.', 503)
    with tempfile.TemporaryDirectory(prefix='unicloud-scan-') as directory:
        target = Path(directory) / 'upload.bin'
        target.write_bytes(data)
        try:
            r = subprocess.run([x.replace('{file}', str(target)) for x in args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, env={k: v for k, v in os.environ.items() if k in ('PATH', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP')}, check=False)
        except (OSError, subprocess.TimeoutExpired):
            raise C.Error('Upload scanning is unavailable; upload was not accepted.', 503)
        if r.returncode == 1:
            raise C.Error('Upload was rejected by the scanner.', 422)
        if r.returncode != 0:
            raise C.Error('Upload scanning failed; please retry later.', 503)

def audit(c, actor, action, target='', status=200):
    C.q(c, 'INSERT INTO audit_events VALUES (?,?,?,?,?,?)', (C.uid(), actor or '', action, target[:180], status, C.now()))

def route_label(path):
    parts = path.split('?')[0].strip('/').split('/')
    if len(parts) < 2 or parts[0] != 'api':
        return 'static'
    if parts[1] == 'public':
        return '/api/public/{share}/' + (parts[-1] if parts[-1] in ('preview', 'download', 'unlock') else 'metadata')
    if parts[1] == 'items':
        return '/api/items/{item}/' + parts[-1] if parts[-1] in ('preview', 'download') else '/api/other'
    plain = {'login', 'logout', 'state', 'me', 'profile', 'password', 'register', 'verify-email', 'recover', 'upload', 'folder', 'action', 'share', 'revoke', 'backup', 'restore-backup', 'health', 'ready', 'live', 'versions'}
    nested = {'password-reset': {'request', 'confirm'}, 'recovery': {'code'}, 'uploads': {'start', 'chunk', 'finish', 'status'}, 'versions': {'restore', 'delete'}, 'notifications': {'read'}, 'admin': {'user', 'revoke', 'analytics', 'diagnostics'}}
    if len(parts) == 2 and parts[1] in plain:
        return '/api/' + parts[1]
    if len(parts) == 3 and parts[2] in nested.get(parts[1], set()):
        return '/api/' + parts[1] + '/' + parts[2]
    return '/api/other'

def request_id(value=''):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        return str(uuid.uuid4())

def record_http(method, path, status, duration, correlation):
    route = route_label(path)
    LOGGER.info(json.dumps({'request_id': correlation, 'method': method, 'route': route, 'status': status, 'duration_ms': int(duration)}, separators=(',', ':')))
    if route == 'static':
        return
    try:
        with C.tx() as c:
            C.q(c, 'INSERT INTO http_metrics VALUES (?,?,?,?,?,?)', (C.uid(), route, method, status, int(duration), C.now()))
    except Exception:
        LOGGER.error('request_metrics_unavailable')

def config_issues():
    issues = []
    if os.environ.get('UNICLOUD_ENV') != 'production':
        return issues
    for name in ('JWT_SECRET', 'DJANGO_SECRET_KEY', 'DJANGO_ALLOWED_HOSTS', 'PUBLIC_BASE_URL', 'UPLOAD_SCANNER_COMMAND', 'BACKUP_SIGNING_KEY', 'SMTP_HOST', 'SMTP_FROM_EMAIL'):
        if not os.environ.get(name):
            issues.append('missing ' + name)
    if os.environ.get('JWT_SECRET') == os.environ.get('DJANGO_SECRET_KEY'):
        issues.append('signing secrets must differ')
    if not os.environ.get('PUBLIC_BASE_URL', '').startswith('https://'):
        issues.append('PUBLIC_BASE_URL must use HTTPS')
    if C.MODE != 'postgres':
        issues.append('production database must be PostgreSQL')
    if C.STORE != 's3':
        issues.append('production object storage must be S3')
    if os.environ.get('OFFICE_PREVIEW_ENABLED') == '1' and (not os.environ.get('OFFICE_PREVIEW_WORKER_URL') or len(os.environ.get('OFFICE_WORKER_TOKEN', '')) < 32):
        issues.append('Office conversion requires a private worker URL and token')
    return issues

def ready():
    issues = config_issues()
    try:
        c = C.connect()
        try:
            if not C.one(c, "SELECT id FROM users WHERE role='admin' AND status='active'"):
                issues.append('active administrator required')
            if C.one(c, 'SELECT COUNT(*) AS n FROM pending_deletes')['n'] > 100:
                issues.append('object deletion backlog')
            if os.environ.get('UNICLOUD_ENV') == 'production':
                for service in ('postgres', 's3', 'smtp_delivery', 'scanner'):
                    check = C.one(c, 'SELECT verified FROM service_checks WHERE name=?', (service,))
                    if not check or check['verified'] < time.time() - 86400:
                        issues.append(service + ' verification required')
        finally:
            c.close()
    except Exception:
        issues.append('database unavailable')
    return issues

def throttle(method, key, token, ip):
    if os.environ.get('UNICLOUD_ENV') != 'production' or key in ('health', 'ready'):
        return
    try:
        subject = C.token_claim(token)['sub'] if token else ''
    except C.Error:
        subject = ''
    identities = [('ip', hashlib.sha256(ip.encode()).hexdigest(), 1200)]
    if subject:
        identities.append(('account', hashlib.sha256(subject.encode()).hexdigest(), 600))
    auth = key in ('login', 'register', 'recover', 'password-reset/request', 'password-reset/confirm')
    expensive = key in ('backup', 'restore-backup') or key.endswith('/preview')
    exceeded = False
    with C.tx() as c:
        for kind, identity, limit in identities:
            suffix = ':auth' if auth else ':expensive' if expensive else ':general'
            bucket = 'request:' + kind + ':' + identity + ':' + str(int(time.time()) // 60) + suffix
            if auth:
                limit = 30
            elif expensive:
                limit = 10 if kind == 'account' else 20
            row = C.one(c, 'SELECT count FROM attempts WHERE key=?', (bucket,))
            count = (row['count'] if row else 0) + 1
            C.q(c, 'DELETE FROM attempts WHERE key=?', (bucket,))
            C.q(c, 'INSERT INTO attempts VALUES (?,?,?)', (bucket, count, int(time.time()) + 120))
            exceeded = exceeded or count > limit
    if exceeded:
        raise C.Error('Request limit reached. Please retry in one minute.', 429)

def dispatch(method, key, query, token):
    if key == 'health' and method == 'GET':
        return C.jsonresp({'status': 'ok'})
    if key == 'ready' and method == 'GET':
        issues = ready()
        return C.jsonresp({'ready': not issues}, 503 if issues else 200)
    if key not in ('admin/analytics', 'admin/diagnostics'):
        return None
    with C.tx() as c:
        u = C.user(c, token)
        if u['role'] != 'admin':
            raise C.Error('Administrator access required.', 403)
        if method != 'GET':
            raise C.Error('Method not allowed.', 405)
        if key == 'admin/diagnostics':
            return C.jsonresp({'ready': not ready(), 'issues': ready(), 'pending_deletions': C.one(c, 'SELECT COUNT(*) AS n FROM pending_deletes')['n']})
        daily = C.allrows(c, 'SELECT SUBSTR(created,1,10) AS day, action, COUNT(*) AS count FROM audit_events WHERE created>=? GROUP BY SUBSTR(created,1,10),action ORDER BY day DESC', (time.strftime('%Y-%m-%d', time.gmtime(time.time() - 30 * 86400)),))
        requests = C.allrows(c, 'SELECT route,status,COUNT(*) AS count,AVG(duration_ms) AS average_ms FROM http_metrics GROUP BY route,status')
        return C.jsonresp({'daily_events': daily, 'requests': requests, 'users': C.one(c, 'SELECT COUNT(*) AS n FROM users')['n'], 'storage_bytes': C.one(c, 'SELECT COALESCE(SUM(size),0) AS n FROM items')['n'] + C.one(c, 'SELECT COALESCE(SUM(size),0) AS n FROM versions')['n']})

def cleanup(dry_run=True):
    result = {}
    now = int(time.time())
    with C.tx() as c:
        tables = [('backup_leases', 'expires'), ('sessions', 'expires'), ('pending_users', 'expires'), ('password_resets', 'expires'), ('share_grants', 'expires'), ('upload_results', 'expires'), ('attempts', 'until_time')]
        for table, column in tables:
            result[table] = C.one(c, f'SELECT COUNT(*) AS n FROM {table} WHERE {column}<?', (now,))['n']
            if not dry_run:
                C.q(c, f'DELETE FROM {table} WHERE {column}<?', (now,))
        jobs = C.allrows(c, 'SELECT id FROM upload_jobs WHERE expires<?', (now,))
        result['upload_jobs'] = len(jobs)
        if not dry_run:
            for job in jobs:
                (C.DATA / 'uploads' / job['id']).unlink(missing_ok=True)
                C.q(c, 'DELETE FROM upload_jobs WHERE id=?', (job['id'],))
        for table, column in [('share_rules', 'share_id'), ('share_grants', 'share_id')]:
            result[table] = C.one(c, f'SELECT COUNT(*) AS n FROM {table} WHERE {column} NOT IN (SELECT id FROM shares)')['n']
            if not dry_run:
                C.q(c, f'DELETE FROM {table} WHERE {column} NOT IN (SELECT id FROM shares)')
        cutoff = time.strftime('%Y-%m-%d', time.gmtime(now - int(os.environ.get('AUDIT_RETENTION_DAYS', '90')) * 86400))
        for table in ('audit_events', 'http_metrics', 'events', 'notifications'):
            result[table] = C.one(c, f'SELECT COUNT(*) AS n FROM {table} WHERE created<?', (cutoff,))['n']
            if not dry_run:
                C.q(c, f'DELETE FROM {table} WHERE created<?', (cutoff,))
    if not dry_run:
        flush_deletes(1000)
    return result

def reconcile(dry_run=True, grace=86400):
    c = C.connect()
    try:
        referenced = {r['object_key'] for r in C.allrows(c, "SELECT object_key FROM items WHERE object_key<>'' UNION SELECT object_key FROM versions")}
    finally:
        c.close()
    found = {}
    if C.STORE == 'local':
        for file in (C.DATA / 'objects').glob('*'):
            if file.is_file():
                found[file.name] = file.stat().st_mtime
    else:
        import boto3
        for page in boto3.client('s3').get_paginator('list_objects_v2').paginate(Bucket=C.BUCKET):
            for obj in page.get('Contents', []):
                found[obj['Key']] = obj['LastModified'].timestamp()
    missing = sorted(referenced - set(found))
    orphans = sorted((key for key, modified in found.items() if len(key) == 32 and all((ch in '0123456789abcdef' for ch in key)) and (key not in referenced) and (modified < time.time() - grace)))
    if not dry_run:
        with C.tx() as c:
            for key in orphans:
                C.store_delete(key)
    return {'missing_objects': missing, 'orphaned_objects': orphans, 'dry_run': dry_run}

def office_preview(item, token):
    import urllib.request, urllib.error
    from urllib.parse import urlsplit
    url = os.environ.get('OFFICE_PREVIEW_WORKER_URL', '').rstrip('/')
    secret = os.environ.get('OFFICE_WORKER_TOKEN', '')
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password or (len(secret) < 32):
        raise C.Error('Isolated Office conversion is not configured.', 503)
    request = urllib.request.Request(url + '/convert', data=C.store_get(item['object_key']), headers={'Authorization': 'Bearer ' + secret, 'X-File-Extension': Path(item['name']).suffix.lower(), 'Content-Type': 'application/octet-stream'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            content = response.read(C.MAX_PREVIEW_PDF + 1)
    except urllib.error.HTTPError as error:
        raise C.Error('Office conversion could not complete.', error.code if error.code in (413, 422, 503, 504) else 503) from error
    except OSError as error:
        raise C.Error('The Office worker is unavailable.', 503) from error
    if len(content) > C.MAX_PREVIEW_PDF or not content.startswith(b'%PDF-'):
        raise C.Error('The Office worker returned an invalid preview.', 502)
    with C.tx() as c:
        C.owned(c, C.user(c, token), item['id'])
    return (200, content, {'Content-Type': 'application/pdf', 'Content-Disposition': 'inline; filename="Office-preview.pdf"', 'Cache-Control': 'private, no-store', 'Content-Security-Policy': "default-src 'none'", 'X-Content-Type-Options': 'nosniff'})

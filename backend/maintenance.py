"""Explicit operator commands. Defaults report rather than remove data."""
import argparse, hashlib, hmac, json, os, shutil, sqlite3, subprocess, tempfile, time, zipfile
from pathlib import Path
from urllib.parse import urlsplit, unquote, parse_qs
from . import core as C, operations as O

def verify_integrity():
    c = C.connect()
    try:
        keys = [row['object_key'] for row in C.allrows(c, "SELECT object_key FROM items WHERE object_key<>'' UNION SELECT object_key FROM versions")]
    finally:
        c.close()
    verified = 0
    untracked = 0
    failed = []
    for key in keys:
        try:
            expected = O.integrity(key)
            with C.store_open(key) as source:
                while source.read(256 * 1024):
                    pass
            if expected:
                verified += 1
            else:
                untracked += 1
        except Exception:
            failed.append(key)
    return {'verified': verified, 'legacy_objects_without_checksum': untracked, 'failed_objects': failed}

def pg_environment():
    uri = urlsplit(os.environ['DATABASE_URL'])
    if uri.scheme not in ('postgres', 'postgresql'):
        raise ValueError('Invalid PostgreSQL URL.')
    env = os.environ.copy()
    env.update(PGHOST=uri.hostname or '', PGPORT=str(uri.port or 5432), PGUSER=unquote(uri.username or ''), PGPASSWORD=unquote(uri.password or ''), PGDATABASE=unquote(uri.path.lstrip('/')))
    query = parse_qs(uri.query)
    for key in ('sslmode', 'sslrootcert'):
        if key in query:
            env['PG' + key.upper()] = query[key][0]
    return env

def system_backup(output):
    signing_key=os.environ.get('BACKUP_SIGNING_KEY','')
    if os.environ.get('UNICLOUD_ENV')=='production' and len(signing_key)<32:raise ValueError('A separate BACKUP_SIGNING_KEY is required for production snapshots.')
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Backup destination already exists; choose a new filename.')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    lease = C.uid()
    try:
        with tempfile.TemporaryDirectory(prefix='unicloud-snapshot-') as directory:
            directory = Path(directory)
            with C.tx() as c:
                C.q(c, 'INSERT INTO backup_leases VALUES (?,?)', (lease, int(time.time()) + 7200))
                keys = [r['object_key'] for r in C.allrows(c, "SELECT object_key FROM items WHERE object_key<>'' UNION SELECT object_key FROM versions")]
                database = directory / ('database.sqlite3' if C.MODE == 'sqlite' else 'database.dump')
                if C.MODE == 'sqlite':
                    source = C.connect()
                    destination = sqlite3.connect(database)
                    try:
                        source.backup(destination)
                    finally:
                        source.close()
                        destination.close()
                else:
                    subprocess.run(['pg_dump', '--format=custom', '--file', str(database)], env=pg_environment(), check=True, timeout=600, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            fd, name = tempfile.mkstemp(prefix='.backup-', dir=output.parent)
            os.close(fd)
            temporary = Path(name)
            manifest = {'format': 1, 'database': C.MODE, 'storage': C.STORE, 'created': C.now(), 'files': {}}
            with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as archive:

                def append(name, source):
                    digest = hashlib.sha256()
                    size = 0
                    with archive.open(name, 'w', force_zip64=True) as dest:
                        while True:
                            block = source.read(256 * 1024)
                            if not block:
                                break
                            digest.update(block)
                            size += len(block)
                            dest.write(block)
                    manifest['files'][name] = {'sha256': digest.hexdigest(), 'size': size}
                with database.open('rb') as source:
                    append(database.name, source)
                for key in keys:
                    with C.store_open(key) as source:
                        append('objects/' + key, source)
                    with C.tx() as c:
                        C.q(c, 'UPDATE backup_leases SET expires=? WHERE id=?', (int(time.time()) + 7200, lease))
                if signing_key:manifest['signature']=hmac.new(signing_key.encode(),json.dumps(manifest,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
                archive.writestr('manifest.json', json.dumps(manifest))
            os.replace(temporary, output)
            temporary = None
        return {'backup': str(output), 'objects': len(keys), 'database': C.MODE}
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
        with C.tx() as c:
            C.q(c, 'DELETE FROM backup_leases WHERE id=?', (lease,))

def restore_to_directory(archive_path, destination):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError('Restore destination must not exist. Existing data will never be overwritten.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='unicloud-restore-', dir=destination.parent) as staging:
        staging = Path(staging)
        with zipfile.ZipFile(archive_path) as archive:
            if archive.getinfo('manifest.json').file_size>16*1024*1024:raise ValueError('Backup manifest is too large.')
            manifest = json.loads(archive.read('manifest.json'))
            signature=manifest.pop('signature',None);signing_key=os.environ.get('BACKUP_SIGNING_KEY','')
            if signature or os.environ.get('UNICLOUD_ENV')=='production':
                expected_signature=hmac.new(signing_key.encode(),json.dumps(manifest,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
                if not signing_key or not signature or not hmac.compare_digest(signature,expected_signature):raise ValueError('Backup signature verification failed.')
            if manifest.get('format') != 1:
                raise ValueError('Unsupported backup format.')
            expected = manifest['files']
            if manifest.get('database') not in ('sqlite','postgres') or ('database.sqlite3' if manifest['database']=='sqlite' else 'database.dump') not in expected:raise ValueError('Backup database declaration is invalid.')
            total=sum(entry.file_size for entry in archive.infolist())
            if total>shutil.disk_usage(destination.parent).free:raise ValueError('Not enough free space for the system restore.')
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError('Backup contains duplicate entries.')
            if set(archive.namelist()) != set(expected) | {'manifest.json'}:
                raise ValueError('Backup manifest does not match contents.')
            for name, metadata in expected.items():
                if name not in ('database.sqlite3', 'database.dump') and (not (name.startswith('objects/') and len(name.split('/')) == 2 and (len(name.split('/')[1]) == 32) and all((ch in '0123456789abcdef' for ch in name.split('/')[1])))):
                    raise ValueError('Unsafe backup path.')
                if archive.getinfo(name).file_size!=metadata['size']:raise ValueError('Backup size does not match manifest.')
                target = staging / name
                target.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                size = 0
                with archive.open(name) as source, target.open('wb') as output:
                    while True:
                        block = source.read(256 * 1024)
                        if not block:
                            break
                        digest.update(block)
                        size += len(block)
                        output.write(block)
                if size != metadata['size'] or digest.hexdigest() != metadata['sha256']:
                    raise ValueError('Backup checksum verification failed.')
            (staging / 'manifest.json').write_text(json.dumps(manifest, indent=2))
            if manifest['database'] == 'sqlite':
                db = sqlite3.connect(staging / 'database.sqlite3')
                try:
                    if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                        raise ValueError('Restored database integrity check failed.')
                finally:
                    db.close()
            destination.mkdir()
            for child in staging.iterdir():
                shutil.move(str(child), str(destination / child.name))
    return {'destination': str(destination), 'database': manifest['database'], 'verified': True, 'next_step': 'For PostgreSQL, restore database.dump into a NEW database using pg_restore; never overwrite the running database.' if manifest['database'] == 'postgres' else 'Point a stopped development instance at the restored directory; use separately stored signing secrets.'}

def verify_services(email=None):
    from .features import smtp_settings, send_auth_email
    checks = {}
    if C.MODE == 'postgres':
        with C.tx() as c:
            C.one(c, 'SELECT 1 AS ok')
        checks['postgres'] = True
    if C.STORE == 's3':
        key = C.uid()
        payload = os.urandom(128)
        try:
            C.store_put(key, payload)
            checks['s3'] = C.store_get(key) == payload
        finally:
            O.raw_delete(key)
    if os.environ.get('UPLOAD_SCANNER_COMMAND'):
        O.validate_upload('connectivity-check.txt', b'Unicloud benign scanner connectivity check', 'text/plain')
        checks['scanner'] = True
    else:
        checks['scanner'] = False
    settings = smtp_settings()
    if email:
        send_auth_email(email, 'Unicloud delivery verification', 'This operator-requested message verifies the configured Unicloud SMTP delivery path.', settings)
        checks['smtp_delivery'] = True
    else:
        checks['smtp_delivery'] = 'not tested; supply --email to send an explicit test message'
    with C.tx() as c:
        for name, value in checks.items():
            if value is True:
                C.q(c, 'DELETE FROM service_checks WHERE name=?', (name,))
                C.q(c, 'INSERT INTO service_checks VALUES (?,?)', (name, int(time.time())))
    return checks

def main():
    parser = argparse.ArgumentParser(description='Unicloud backend operations; destructive cleanup requires --apply.')
    parser.add_argument('command', choices=['init', 'status', 'cleanup', 'reconcile', 'verify-integrity', 'verify-services', 'backup-system', 'restore-system', 'maintain'])
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--output')
    parser.add_argument('--archive')
    parser.add_argument('--email')
    parser.add_argument('--interval', type=int, default=300)
    parser.add_argument('--backup-dir')
    args = parser.parse_args()
    C.initialize()
    if args.command == 'init':
        result = {'initialized': True}
    elif args.command == 'status':
        result = {'ready': not O.ready(), 'issues': O.ready()}
    elif args.command == 'cleanup':
        result = O.cleanup(not args.apply)
    elif args.command == 'reconcile':
        result = O.reconcile(not args.apply)
    elif args.command == 'verify-integrity':
        result = verify_integrity()
    elif args.command == 'verify-services':
        result = verify_services(args.email)
    elif args.command == 'backup-system':
        if not args.output:
            parser.error('--output is required')
        result = system_backup(args.output)
    elif args.command == 'restore-system':
        if not args.output or not args.archive:
            parser.error('--archive and a NEW --output directory are required')
        result = restore_to_directory(args.archive, args.output)
    else:
        if args.interval < 30:
            parser.error('Maintenance interval must be at least 30 seconds')
        last_backup = 0
        last_reconcile = 0
        while True:
            result = {}
            try:
                result['cleanup'] = O.cleanup(False)
            except Exception as error:
                result['cleanup'] = {'error': type(error).__name__}
            if time.time() - last_reconcile >= 3600:
                try:
                    result['reconcile'] = O.reconcile(True)
                except Exception as error:
                    result['reconcile'] = {'error': type(error).__name__}
                last_reconcile = time.time()
            if args.backup_dir and time.time() - last_backup >= 86400:
                try:
                    folder = Path(args.backup_dir)
                    result['backup'] = system_backup(folder / ('unicloud-' + time.strftime('%Y%m%d-%H%M%S') + '.zip'))
                    last_backup = time.time()
                    cutoff = time.time() - int(os.environ.get('BACKUP_RETENTION_DAYS', '7')) * 86400
                    for old in folder.glob('unicloud-*.zip'):
                        if old.resolve().parent == folder.resolve() and old.is_file() and (old.stat().st_mtime < cutoff):
                            try:
                                with zipfile.ZipFile(old) as archive:
                                    valid = json.loads(archive.read('manifest.json')).get('format') == 1
                            except (ValueError, KeyError, zipfile.BadZipFile):
                                valid = False
                            if valid:
                                old.unlink()
                except Exception as error:
                    result['backup'] = {'error': type(error).__name__}
            print(json.dumps(result), flush=True)
            time.sleep(args.interval)
    print(json.dumps(result, indent=2))
    if args.command == 'status' and (not result['ready']):
        raise SystemExit(1)
if __name__ == '__main__':
    main()

"""Shared application service. Local SQLite/files or PostgreSQL/private S3.
No sample data or automatic demo login. All mutations are serialized per process;
PostgreSQL also uses a transaction-scoped advisory lock for quota consistency.
"""

import io, zipfile, tempfile, shutil
import os, json, sqlite3, hashlib, hmac, base64, secrets, time, uuid, mimetypes, threading, re
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("UNICLOUD_DATA", str(ROOT / "data")))
DATA.mkdir(parents=True, exist_ok=True)
MODE = os.environ.get("DB_MODE", "sqlite")
BUCKET = os.environ.get("AWS_BUCKET", "")
STORE = os.environ.get("STORAGE_MODE", "local")
if MODE not in ("sqlite", "postgres") or STORE not in ("local", "s3"):
    raise RuntimeError("Invalid DB_MODE or STORAGE_MODE")
if STORE == "s3" and not BUCKET:
    raise RuntimeError("Set AWS_BUCKET for S3 storage")
MAX_FILE = 20 * 1024 * 1024
MAX_PREVIEW_PDF = 50 * 1024 * 1024
LOCK = threading.RLock()
TRANSACTION = threading.local()
SECRET = os.environ.get("JWT_SECRET")
if not SECRET:
    if MODE != "sqlite" or STORE != "local" or os.environ.get("UNICLOUD_ENV")=="production":
        raise RuntimeError("Set JWT_SECRET for configured services")
    p = DATA / "jwt.key"
    if not p.exists():
        try:
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(48))
        except FileExistsError:
            pass
    SECRET = p.read_text().strip()
if len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters")
SECRET = SECRET.encode()


class Error(Exception):
    def __init__(self, msg, status=400):
        self.msg = msg
        self.status = status


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def uid():
    return uuid.uuid4().hex


def connect():
    if MODE == "postgres":
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
    c = sqlite3.connect(DATA / "unicloud.sqlite3", timeout=20)
    c.row_factory = sqlite3.Row
    return c


def q(c, sql, args=()):
    return c.execute(sql.replace("?", "%s") if MODE == "postgres" else sql, args)


def one(c, sql, args=()):
    a = q(c, sql, args).fetchone()
    return dict(a) if a is not None else None


def allrows(c, sql, args=()):
    return [dict(x) for x in q(c, sql, args).fetchall()]


@contextmanager
def tx():
    active=getattr(TRANSACTION,'connection',None)
    if active is not None:
        yield active
        return
    committed=False
    with LOCK:
        c=connect();TRANSACTION.connection=c;TRANSACTION.new_objects=[]
        try:
            if MODE=='postgres':q(c,'SELECT pg_advisory_xact_lock(71829301)')
            else:q(c,'BEGIN IMMEDIATE')
            yield c
            c.commit();committed=True
        except Exception:
            c.rollback()
            from .operations import raw_delete
            for key in TRANSACTION.new_objects:
                try:raw_delete(key)
                except Exception:pass # Reconciliation handles an unavailable object store.
            raise
        finally:
            TRANSACTION.connection=None;TRANSACTION.new_objects=[];c.close()
    if committed and os.environ.get("UNICLOUD_ENV")!="production":
        from .operations import flush_deletes
        flush_deletes()


def initialize():
    with tx() as c:
        for s in [
            "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT UNIQUE NOT NULL, status TEXT NOT NULL, quota BIGINT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires BIGINT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY, owner TEXT NOT NULL, parent TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL, mime TEXT NOT NULL, size BIGINT NOT NULL, object_key TEXT NOT NULL, created TEXT NOT NULL, modified TEXT NOT NULL, trash INTEGER NOT NULL, pinned INTEGER NOT NULL, trash_group TEXT NOT NULL DEFAULT '')",
            "CREATE TABLE IF NOT EXISTS archived_items (item_id TEXT PRIMARY KEY)",
            "CREATE TABLE IF NOT EXISTS shares (id TEXT PRIMARY KEY, item_id TEXT NOT NULL, owner TEXT NOT NULL, expires BIGINT NOT NULL, download INTEGER NOT NULL, revoked INTEGER NOT NULL)",
            "CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL, created TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS attempts (key TEXT PRIMARY KEY, count INTEGER NOT NULL, until_time BIGINT NOT NULL)",
            "CREATE INDEX IF NOT EXISTS items_owner_parent ON items(owner,parent,trash)",
            "CREATE INDEX IF NOT EXISTS shares_owner ON shares(owner)",
        ]:
            q(c, s)
        if MODE == "postgres":
            q(c, "ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_key")
        else:
            for index in q(c, "PRAGMA index_list(users)").fetchall():
                if index["unique"]:
                    columns = [
                        row["name"]
                        for row in q(
                            c,
                            'PRAGMA index_info("'
                            + index["name"].replace('"', '""')
                            + '")',
                        ).fetchall()
                    ]
                    if columns == ["role"]:
                        q(
                            c,
                            "CREATE TABLE users_migrated (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, status TEXT NOT NULL, quota BIGINT NOT NULL)",
                        )
                        q(
                            c,
                            "INSERT INTO users_migrated SELECT id,email,name,password,role,status,quota FROM users",
                        )
                        q(c, "DROP TABLE users")
                        q(c, "ALTER TABLE users_migrated RENAME TO users")
                        break
        from .features import SCHEMA

        for statement in SCHEMA:
            q(c, statement)
        from .operations import SCHEMA as OPERATIONAL_SCHEMA
        for statement in OPERATIONAL_SCHEMA:q(c,statement)


def hashpass(p, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + "$"
        + hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(salt), 600000).hex()
    )


def checkpass(p, h):
    return hmac.compare_digest(hashpass(p, h.split("$")[0]), h)


def seed_accounts(admin_password, customer_password):
    if min(len(admin_password), len(customer_password)) < 12:
        raise Error("Passwords must contain at least 12 characters")
    with tx() as c:
        for role, email, name, pw in [
            ("admin", "admin@unicloud.local", "Administrator", admin_password),
            ("customer", "customer@unicloud.local", "Customer", customer_password),
        ]:
            if not one(c, "SELECT id FROM users WHERE role=?", (role,)):
                q(
                    c,
                    "INSERT INTO users VALUES (?,?,?,?,?,?,?)",
                    (uid(), email, name, hashpass(pw), role, "active", 1024**3),
                )


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def issue(c, u):
    sid = uid()
    exp = int(time.time()) + 8 * 3600
    q(c, "INSERT INTO sessions VALUES (?,?,?)", (sid, u["id"], exp))
    h = b64(b'{"alg":"HS256","typ":"JWT"}')
    p = b64(
        json.dumps(
            {"sub": u["id"], "jti": sid, "exp": exp, "role": u["role"]},
            separators=(",", ":"),
        ).encode()
    )
    s = h + "." + p
    return s + "." + b64(hmac.new(SECRET, s.encode(), hashlib.sha256).digest())


def token_claim(token):
    try:
        h, p, s = token.split(".")
        if json.loads(decode(h)).get("alg") != "HS256" or not hmac.compare_digest(
            s, b64(hmac.new(SECRET, (h + "." + p).encode(), hashlib.sha256).digest())
        ):
            raise ValueError()
        claims = json.loads(decode(p))
        if claims["exp"] <= time.time():
            raise ValueError()
        return claims
    except Exception:
        raise Error("Please sign in again.", 401)


def user(c, token):
    t = token_claim(token)
    u = one(
        c,
        "SELECT u.* FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.id=? AND u.id=? AND s.expires>?",
        (t["jti"], t["sub"], int(time.time())),
    )
    if not u or u["status"] != "active":
        raise Error("Session ended or account suspended.", 401)
    return u


def public(u):
    return {k: u[k] for k in ("id", "email", "name", "role", "status", "quota")}


def event(c, u, action, target):
    from .features import notify

    notify(c, u, action, target)
    from .operations import audit
    audit(c,u["id"],action,target)
    q(
        c,
        "INSERT INTO events VALUES (?,?,?,?,?)",
        (uid(), u["email"], action, target, now()),
    )


def cleanname(n):
    n = str(n or "").strip()
    if not n or len(n) > 180 or n in (".", "..") or re.search(r"[\\/\x00-\x1f]", n):
        raise Error("Enter a valid name (1–180 characters; no slashes).")
    return n


def owned(c, u, id, active=True):
    r = one(c, "SELECT * FROM items WHERE id=? AND owner=?", (id, u["id"]))
    if not r or (active and r["trash"]):
        raise Error("File or folder not found.", 404)
    return r


def parent(c, u, p):
    if p and owned(c, u, p)["kind"] != "folder":
        raise Error("Destination must be a folder.")
    return p


def usage(c, owner):
    version_size = int(
        one(
            c, "SELECT COALESCE(SUM(size),0) AS n FROM versions WHERE owner=?", (owner,)
        )["n"]
    )
    return version_size + int(
        one(
            c,
            "SELECT COALESCE(SUM(size),0) AS total FROM items WHERE owner=? AND kind='file'",
            (owner,),
        )["total"]
    )


def children(c, u, id):
    rows = allrows(c, "SELECT id,parent FROM items WHERE owner=?", (u["id"],))
    result = [id]
    seen = {id}
    for p in result:
        for r in rows:
            if r["parent"] == p and r["id"] not in seen:
                seen.add(r["id"])
                result.append(r["id"])
    return result


def store_put(key, data):
    connection=getattr(TRANSACTION,'connection',None)
    if connection is not None:TRANSACTION.new_objects.append(key)
    digest=hashlib.sha256(data).hexdigest()
    if STORE=='s3':
        import boto3
        boto3.client('s3').put_object(Bucket=BUCKET,Key=key,Body=data,ServerSideEncryption='AES256',Metadata={'sha256':digest})
    else:
        directory=DATA/'objects';directory.mkdir(exist_ok=True)
        fd,path=tempfile.mkstemp(prefix='.upload-',dir=directory)
        try:
            with os.fdopen(fd,'wb') as file:file.write(data);file.flush();os.fsync(file.fileno())
            os.replace(path,directory/key)
        finally:Path(path).unlink(missing_ok=True)
    if connection is not None:q(connection,'INSERT INTO object_integrity VALUES (?,?,?)',(key,digest,len(data)))


def store_get(key):
    if STORE=='s3':
        import boto3
        response=boto3.client('s3').get_object(Bucket=BUCKET,Key=key)['Body']
        try:data=response.read(MAX_FILE+1)
        finally:response.close()
    else:
        with (DATA/'objects'/key).open('rb') as source:data=source.read(MAX_FILE+1)
    if len(data)>MAX_FILE:raise Error('Stored object exceeds the permitted file size.',503)
    from .operations import integrity
    expected=integrity(key)
    if expected and (len(data)!=expected['size'] or hashlib.sha256(data).hexdigest()!=expected['sha256']):raise Error('Stored file integrity verification failed. Contact the administrator.',503)
    return data


def store_delete(key):
    connection=getattr(TRANSACTION,'connection',None)
    if connection is not None:
        q(connection,'INSERT INTO pending_deletes VALUES (?,?,?) ON CONFLICT(object_key) DO NOTHING',(key,int(time.time()),0))
    else:
        from .operations import raw_delete
        raw_delete(key)


def is_archived(c, u, id):
    seen = set()
    while id and id not in seen:
        seen.add(id)
        r = owned(c, u, id, False)
        if one(c, "SELECT item_id FROM archived_items WHERE item_id=?", (id,)):
            return True
        id = r["parent"]
    return False


def mark_archived(c, u, id, archived):
    for item_id in children(c, u, id):
        q(c, "DELETE FROM archived_items WHERE item_id=?", (item_id,))
        if archived:
            q(c, "INSERT INTO archived_items VALUES (?)", (item_id,))


def add(c, u, name, kind, p, body=b"", mime=""):
    name = cleanname(name)
    parent(c, u, p)
    if one(
        c,
        "SELECT id FROM items WHERE owner=? AND parent=? AND name=? AND trash=0",
        (u["id"], p, name),
    ):
        raise Error("A file or folder with this name already exists.", 409)
    if kind == "file" and (
        len(body) > MAX_FILE or usage(c, u["id"]) + len(body) > u["quota"]
    ):
        raise Error("File exceeds 20 MB or your storage quota.", 413)
    if kind=="file":
        from .operations import validate_upload
        validate_upload(name,body,mime)
    id = uid()
    key = uid() if kind == "file" else ""
    t = now()
    if key:
        store_put(key, body)
    try:
        q(
            c,
            "INSERT INTO items (id,owner,parent,name,kind,mime,size,object_key,created,modified,trash,pinned) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (id, u["id"], p, name, kind, mime, len(body), key, t, t, 0, 0),
        )
    except Exception:
        if key:
            store_delete(key)
        raise
    if is_archived(c, u, p):
        mark_archived(c, u, id, True)
    event(c, u, "Uploaded" if key else "Created folder", name)
    return id


def safeitem(r):
    return {k: v for k, v in r.items() if k not in ("object_key", "trash_group")}


def file_response(r, preview=False):
    if r["kind"] != "file":
        raise Error("Not a file.")
    allowed = {
        "image/png",
        "image/jpeg",
        "image/gif",
        "image/webp",
        "application/pdf",
        "text/plain",
        "video/mp4",
        "audio/mpeg",
        "audio/wav",
    }
    inline = preview and r["mime"] in allowed
    return (
        200,
        store_get(r["object_key"]),
        {
            "Content-Type": r["mime"] if inline else "application/octet-stream",
            "Content-Disposition": ("inline" if inline else "attachment")
            + "; filename*=UTF-8''"
            + quote(r["name"], safe=""),
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "default-src 'none'"
                if inline and r["mime"] == "application/pdf"
                else "sandbox; default-src 'none'"
            ),
        },
    )

def office_file(r):
    return r["kind"] == "file" and Path(r["name"]).suffix.lower() in {
        ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"
    }

def office_preview_response(token, item_id):
    if os.environ.get("OFFICE_PREVIEW_ENABLED") != "1":
        raise Error("Office previews are not enabled on this server.", 503)
    with tx() as c:
        u = user(c, token)
        if u["role"] != "customer":
            raise Error("Administrators cannot access customer file contents.", 403)
        r = owned(c, u, item_id)
        if not office_file(r):
            raise Error("This file is not a supported Office document.", 415)
        item = dict(r)
    if os.environ.get('UNICLOUD_ENV')=='production':
        from .operations import office_preview
        return office_preview(item,token)
    converter = os.environ.get("LIBREOFFICE_PATH", "").strip()
    if not converter:
        converter = shutil.which("soffice") or shutil.which("libreoffice") or ""
    elif not Path(converter).is_file():
        converter = shutil.which(converter) or ""
    if not converter:
        raise Error("Office preview conversion is unavailable. Configure LibreOffice on the server.", 503)
    try:
        original = store_get(item["object_key"])
    except OSError as error:
        raise Error("The Office file could not be read from storage.", 503) from error
    try:
        with tempfile.TemporaryDirectory(prefix="unicloud-office-") as workdir:
            work = Path(workdir)
            source = work / cleanname(item["name"])
            output_dir = work / "converted"
            output_dir.mkdir()
            profile = (work / "profile").as_uri()
            source.write_bytes(original)
            env = {
                key: value
                for key, value in os.environ.items()
                if key in ("PATH", "SystemRoot", "WINDIR", "LANG", "LC_ALL")
            }
            env.update({"HOME": str(work), "TMP": str(work), "TEMP": str(work), "TMPDIR": str(work)})
            try:
                result = subprocess.run(
                    [
                        converter,
                        "--headless",
                        "-env:UserInstallation=" + profile,
                        "--convert-to",
                        "pdf",
                        "--outdir",
                        str(output_dir),
                        str(source),
                    ],
                    cwd=work,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=30,
                    check=False,
                )
            except subprocess.TimeoutExpired as error:
                raise Error("Office preview conversion timed out. Try again later.", 504) from error
            except OSError as error:
                raise Error("LibreOffice could not be started. Check the server configuration.", 503) from error
            pdf = output_dir / (source.stem + ".pdf")
            if result.returncode != 0 or not pdf.is_file():
                raise Error("This Office document could not be converted to a preview.", 422)
            if pdf.stat().st_size > MAX_PREVIEW_PDF:
                raise Error("The converted PDF exceeds the preview size limit.", 413)
            content = pdf.read_bytes()
    except OSError as error:
        raise Error("Temporary storage for the Office preview is unavailable.", 503) from error
    return (
        200,
        content,
        {
            "Content-Type": "application/pdf",
            "Content-Disposition": 'inline; filename="Office-preview.pdf"',
            "Cache-Control": "private, no-store",
            "Content-Security-Policy": "default-src 'none'",
            "X-Content-Type-Options": "nosniff",
        },
    )


def jsonresp(x, status=200, headers=None):
    return (
        status,
        json.dumps(x).encode(),
        {"Content-Type": "application/json; charset=utf-8", **(headers or {})},
    )


def cookie(t=""):
    return (
        "unicloud_session="
        + t
        + "; HttpOnly; SameSite=Strict; Path=/; Max-Age="
        + ("28800" if t else "0")
        + ("; Secure" if os.environ.get("SECURE_COOKIE") == "1" else "")
    )


@contextmanager
def store_open(key):
    if STORE == "s3":
        import boto3

        stream = boto3.client("s3").get_object(Bucket=BUCKET, Key=key)["Body"]
    else:
        stream = (DATA / "objects" / key).open("rb")
    try:
        from .operations import integrity
        expected=integrity(key)
        class CheckedReader:
            def __init__(self):self.digest=hashlib.sha256();self.size=0
            def read(self,size=-1):
                chunk=stream.read(size)
                self.digest.update(chunk);self.size+=len(chunk)
                if self.size>MAX_FILE:raise Error('Stored object exceeds the permitted file size.',503)
                if not chunk and expected and (self.size!=expected['size'] or self.digest.hexdigest()!=expected['sha256']):raise Error('Stored file integrity verification failed.',503)
                return chunk
        yield CheckedReader()
    finally:
        stream.close()


def backup_response(token):
    # Snapshot metadata only. Disk/network work must not hold the application lock.
    with tx() as c:
        u = user(c, token)
        if u["role"] != "customer":
            raise Error("Administrators cannot access customer file contents.", 403)
        items = allrows(c, "SELECT * FROM items WHERE owner=? AND trash=0", (u["id"],))
    lookup = {r["id"]: r for r in items}
    resolved = {}
    used = set()

    def backup_path(r, seen=None):
        if r["id"] in resolved:
            return resolved[r["id"]]
        seen = set() if seen is None else seen
        if r["id"] in seen:
            raise Error("Folder structure could not be backed up.")
        seen.add(r["id"])
        parent_item = lookup.get(r["parent"])
        prefix = backup_path(parent_item, seen) + "/" if parent_item else ""
        name = (
            re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", r["name"]).strip().rstrip(".")
            or "Untitled"
        )
        path = prefix + name
        if path.casefold() in used:
            path += "-" + r["id"]
        used.add(path.casefold())
        resolved[r["id"]] = path
        return path

    output = tempfile.TemporaryFile(mode="w+b")
    try:
        with zipfile.ZipFile(
            output, "w", zipfile.ZIP_DEFLATED, allowZip64=True
        ) as archive:
            for r in items:
                path = backup_path(r)
                if r["kind"] == "folder":
                    archive.writestr(path + "/", b"")
                else:
                    with store_open(r["object_key"]) as source:
                        with archive.open(path, "w", force_zip64=True) as destination:
                            shutil.copyfileobj(source, destination, length=256 * 1024)
        # Recheck access after preparation, including suspension/session revocation.
        with tx() as c:
            u = user(c, token)
            event(c, u, "Prepared backup", "My Drive")
        output.seek(0)
        return (
            200,
            output,
            {
                "Content-Type": "application/zip",
                "Content-Disposition": 'attachment; filename="Unicloud-backup.zip"',
                "Cache-Control": "no-store",
            },
        )
    except Exception:
        output.close()
        raise


def handle(method, path, query, token, body=b"", ip="local"):
    # shared transport-neutral service; both adapters enforce same-origin writes.
    try:
        parts = path.strip("/").split("/")[1:]
        key = "/".join(parts)
        if method == "POST" and key not in (
            "upload",
            "uploads/chunk",
            "restore-backup",
        ):
            try:
                payload = json.loads(body or b"{}")
            except (ValueError, UnicodeDecodeError):
                raise Error("Request body must contain valid JSON.")
            if not isinstance(payload, dict):
                raise Error("Request body must be a JSON object.")
            for field in (
                "id",
                "parent",
                "name",
                "email",
                "password",
                "code",
                "recipient",
                "action",
                "old",
                "new",
                "path",
                "token",
            ):
                if field in payload and not isinstance(payload[field], str):
                    raise Error("Invalid field: " + field + ". Expected text.")
            for field in ("download", "replace"):
                if field in payload and not isinstance(payload[field], bool):
                    raise Error("Invalid field: " + field + ". Expected true or false.")
            if "ids" in payload and (
                not isinstance(payload["ids"], list)
                or not all(isinstance(x, str) for x in payload["ids"])
            ):
                raise Error("Expected a list of notification IDs.")
        from . import operations
        operations.throttle(method,key,token,ip)
        operational=operations.dispatch(method,key,query,token)
        if operational is not None:return operational
        from .features import dispatch

        extended = dispatch(method, key, query, token, body, ip)
        if extended is not None:
            return extended
        if method == "POST" and key == "login":
            d = json.loads(body or b"{}")
            email = str(d.get("email", "")).lower().strip()
            pw = str(d.get("password", ""))[:256]
            role = d.get("role")
            failed = False
            with tx() as c:
                k = hashlib.sha256((ip + "|" + email).encode()).hexdigest()
                a = one(c, "SELECT * FROM attempts WHERE key=?", (k,))
                t = int(time.time())
                if a and a["until_time"] > t and a["count"] >= 8:
                    raise Error("Too many attempts. Try again in 15 minutes.", 429)
                u = one(c, "SELECT * FROM users WHERE email=?", (email,))
                valid = checkpass(pw, u["password"] if u else "0" * 32 + "$" + "0" * 64)
                if (
                    not u
                    or not valid
                    or u["status"] != "active"
                    or (role and role != u["role"])
                ):
                    count = a["count"] + 1 if a and a["until_time"] > t else 1
                    q(c, "DELETE FROM attempts WHERE key=?", (k,))
                    q(c, "INSERT INTO attempts VALUES (?,?,?)", (k, count, t + 900))
                    from .operations import audit
                    audit(c,"","Failed login",hashlib.sha256(email.encode()).hexdigest(),401)
                    failed = True
                else:
                    q(c, "DELETE FROM attempts WHERE key=?", (k,))
                    jwt = issue(c, u)
                    event(c, u, "Signed in", "Account")
            if failed:
                raise Error("Incorrect email, password or role.", 401)
            return jsonresp(public(u), headers={"Set-Cookie": cookie(jwt)})
        if method == "GET" and key == "backup":
            return backup_response(token)
        if (
            method == "GET"
            and query.get("format") == "pdf"
            and len(parts) == 3
            and parts[0] == "items"
            and parts[2] == "preview"
        ):
            return office_preview_response(token, parts[1])
        with tx() as c:
            u = user(c, token)
            if method == "POST" and key == "logout":
                q(c, "DELETE FROM sessions WHERE id=?", (token_claim(token)["jti"],))
                return jsonresp({"ok": True}, headers={"Set-Cookie": cookie()})
            if method == "GET" and key == "me":
                return jsonresp(public(u))
            if method == "GET" and key == "state":
                if u["role"] == "admin":
                    users = allrows(
                        c, "SELECT id,email,name,role,status,quota FROM users"
                    )
                    items = allrows(c, "SELECT * FROM items ORDER BY modified DESC")
                    shares = allrows(c, "SELECT * FROM shares")
                    events = allrows(
                        c, "SELECT * FROM events ORDER BY created DESC LIMIT 200"
                    )
                    return jsonresp(
                        {
                            "user": public(u),
                            "users": [dict(x, used=usage(c, x["id"])) for x in users],
                            "items": [safeitem(x) for x in items],
                            "shares": shares,
                            "events": events,
                            "storage": STORE,
                            "database": MODE,
                        }
                    )
                return jsonresp(
                    {
                        "user": public(u),
                        "items": [
                            safeitem(x)
                            for x in allrows(
                                c,
                                "SELECT items.*, CASE WHEN archived_items.item_id IS NULL THEN 0 ELSE 1 END AS archived FROM items LEFT JOIN archived_items ON items.id=archived_items.item_id WHERE owner=? ORDER BY modified DESC",
                                (u["id"],),
                            )
                        ],
                        "shares": allrows(
                            c,
                            "SELECT shares.*, COALESCE(share_rules.recipient, '') AS recipient, CASE WHEN share_rules.password IS NOT NULL AND share_rules.password<>'' THEN 1 ELSE 0 END AS protected FROM shares LEFT JOIN share_rules ON shares.id=share_rules.share_id WHERE shares.owner=?",
                            (u["id"],),
                        ),
                        "events": allrows(
                            c,
                            "SELECT * FROM events WHERE actor=? ORDER BY created DESC LIMIT 50",
                            (u["email"],),
                        ),
                        "used": usage(c, u["id"]),
                        "notifications": allrows(
                            c,
                            "SELECT * FROM notifications WHERE owner=? ORDER BY created DESC LIMIT 200",
                            (u["id"],),
                        ),
                        "sessions": [
                            {
                                "id": str(i),
                                "expires": x["expires"],
                                "current": x["id"] == token_claim(token)["jti"],
                            }
                            for i, x in enumerate(
                                allrows(
                                    c,
                                    "SELECT id,expires FROM sessions WHERE user_id=? AND expires>?",
                                    (u["id"], int(time.time())),
                                )
                            )
                        ],
                        "storage": STORE,
                        "database": MODE,
                    }
                )
            if method == "POST" and key == "profile":
                d = json.loads(body)
                name = cleanname(d.get("name"))
                q(c, "UPDATE users SET name=? WHERE id=?", (name, u["id"]))
                return jsonresp({"ok": True})
            if method == "POST" and key == "password":
                d = json.loads(body)
                pw = str(d.get("new", ""))
                if (
                    len(pw) < 12
                    or len(pw) > 128
                    or not checkpass(str(d.get("old", "")), u["password"])
                ):
                    raise Error(
                        "Check your current password and use 12–128 characters for the new one."
                    )
                q(c, "UPDATE users SET password=? WHERE id=?", (hashpass(pw), u["id"]))
                q(c, "DELETE FROM sessions WHERE user_id=?", (u["id"],))
                q(c, "DELETE FROM password_resets WHERE user_id=?", (u["id"],))
                q(c, "DELETE FROM recovery WHERE owner=?", (u["id"],))
                return jsonresp({"ok": True}, headers={"Set-Cookie": cookie()})
            if u["role"] == "admin":
                if method == "POST" and key == "admin/user":
                    d = json.loads(body)
                    target = one(
                        c,
                        "SELECT * FROM users WHERE id=? AND role='customer'",
                        (d.get("id"),),
                    )
                    if not target:
                        raise Error("Only customer accounts can be managed here.", 403)
                    quota = int(d.get("quota", target["quota"]))
                    status = d.get("status", target["status"])
                    if (
                        quota < usage(c, target["id"])
                        or quota > 100 * 1024**3
                        or status not in ("active", "suspended")
                    ):
                        raise Error("Invalid quota or status.")
                    q(
                        c,
                        "UPDATE users SET quota=?,status=? WHERE id=?",
                        (quota, status, target["id"]),
                    )
                    if status == "suspended":
                        q(c, "DELETE FROM sessions WHERE user_id=?", (target["id"],))
                        q(c, "DELETE FROM password_resets WHERE user_id=?", (target["id"],))
                        q(c, "DELETE FROM recovery WHERE owner=?", (target["id"],))
                        q(
                            c,
                            "UPDATE shares SET revoked=1 WHERE owner=?",
                            (target["id"],),
                        )
                    event(c, u, "Updated account", target["email"])
                    return jsonresp({"ok": True})
                if method == "POST" and key == "admin/revoke":
                    d = json.loads(body)
                    q(c, "UPDATE shares SET revoked=1 WHERE id=?", (d.get("id"),))
                    event(c, u, "Revoked share", str(d.get("id")))
                    return jsonresp({"ok": True})
                raise Error("Administrators cannot access customer file contents.", 403)
            if key.startswith("admin/"):
                raise Error("Administrator access required.", 403)
            if method == "POST" and key == "sessions/revoke":
                q(
                    c,
                    "DELETE FROM sessions WHERE user_id=? AND id<>?",
                    (u["id"], token_claim(token)["jti"]),
                )
                event(c, u, "Signed out other sessions", "Account")
                return jsonresp({"ok": True})
            if method == "POST" and key == "upload":
                name = query.get("name", "")
                p = query.get("parent", "")
                mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
                return jsonresp({"id": add(c, u, name, "file", p, body, mime)}, 201)
            if method == "POST" and key == "folder":
                d = json.loads(body)
                return jsonresp(
                    {"id": add(c, u, d.get("name"), "folder", d.get("parent", ""))}, 201
                )
            if (
                method == "GET"
                and len(parts) == 3
                and parts[0] == "items"
                and parts[2] in ("preview", "download")
            ):
                r = owned(c, u, parts[1])
                if parts[2] == "download":
                    event(c, u, "Downloaded", r["name"])
                return file_response(r, parts[2] == "preview")
            if method == "POST" and key == "action":
                d = json.loads(body)
                a = d.get("action")
                r = owned(c, u, d.get("id"), False)
                id = r["id"]
                if a not in ("restore", "purge") and r["trash"]:
                    raise Error("Restore the item first.")
                if a == "rename":
                    name = cleanname(d.get("name"))
                    if one(
                        c,
                        "SELECT id FROM items WHERE owner=? AND parent=? AND name=? AND trash=0 AND id<>?",
                        (u["id"], r["parent"], name, id),
                    ):
                        raise Error("Name already exists.", 409)
                    q(
                        c,
                        "UPDATE items SET name=?,modified=? WHERE id=?",
                        (name, now(), id),
                    )
                elif a in ("archive", "unarchive"):
                    if a == "unarchive":
                        p = r["parent"]
                        while p and is_archived(c, u, p):
                            p = owned(c, u, p)["parent"]
                        if p != r["parent"]:
                            if one(
                                c,
                                "SELECT id FROM items WHERE owner=? AND parent=? AND name=? AND trash=0 AND id<>?",
                                (u["id"], p, r["name"], id),
                            ):
                                raise Error(
                                    "An item with this name exists in the active destination. Rename this item before unarchiving.",
                                    409,
                                )
                            q(
                                c,
                                "UPDATE items SET parent=?,modified=? WHERE id=?",
                                (p, now(), id),
                            )
                    mark_archived(c, u, id, a == "archive")
                elif a == "pin":
                    q(c, "UPDATE items SET pinned=? WHERE id=?", (1 - r["pinned"], id))
                elif a == "move":
                    p = parent(c, u, d.get("parent", ""))
                    if p in children(c, u, id):
                        raise Error(
                            "Cannot move a folder inside itself or a descendant."
                        )
                    if one(
                        c,
                        "SELECT id FROM items WHERE owner=? AND parent=? AND name=? AND trash=0 AND id<>?",
                        (u["id"], p, r["name"], id),
                    ):
                        raise Error("Name already exists in destination.", 409)
                    q(
                        c,
                        "UPDATE items SET parent=?,modified=? WHERE id=?",
                        (p, now(), id),
                    )
                    if is_archived(c, u, p):
                        mark_archived(c, u, id, True)
                elif a == "trash":
                    for i in children(c, u, id):
                        q(
                            c,
                            "UPDATE items SET trash=1,pinned=0,modified=?,trash_group=? WHERE id=? AND trash=0",
                            (now(), id, i),
                        )
                        q(c, "UPDATE shares SET revoked=1 WHERE item_id=?", (i,))
                elif a == "restore":
                    if not r["trash"]:
                        raise Error("Not in trash.")
                    p = r["parent"]
                    pr = (
                        one(
                            c,
                            "SELECT * FROM items WHERE id=? AND owner=?",
                            (p, u["id"]),
                        )
                        if p
                        else None
                    )
                    if p and (not pr or pr["trash"]):
                        p = ""
                    if one(
                        c,
                        "SELECT id FROM items WHERE owner=? AND parent=? AND name=? AND trash=0",
                        (u["id"], p, r["name"]),
                    ):
                        raise Error(
                            "An item with this name already exists at the restore destination.",
                            409,
                        )
                    q(c, "UPDATE items SET parent=? WHERE id=?", (p, id))
                    for i in children(c, u, id):
                        q(
                            c,
                            "UPDATE items SET trash=0,modified=?,trash_group='' WHERE id=? AND trash_group=?",
                            (now(), i, r["trash_group"]),
                        )
                    if is_archived(c, u, p):
                        mark_archived(c, u, id, True)
                elif a == "purge":
                    if not r["trash"]:
                        raise Error("Move to trash before permanent deletion.")
                    ids = children(c, u, id)
                    for i in reversed(ids):
                        x = owned(c, u, i, False)
                        for version in allrows(
                            c, "SELECT object_key FROM versions WHERE item_id=?", (i,)
                        ):
                            store_delete(version["object_key"])
                        q(c, "DELETE FROM versions WHERE item_id=?", (i,))
                        if x["object_key"]:
                            store_delete(x["object_key"])
                        q(c, "DELETE FROM archived_items WHERE item_id=?", (i,))
                        q(c, "DELETE FROM shares WHERE item_id=?", (i,))
                        q(c, "DELETE FROM items WHERE id=?", (i,))
                elif a == "copy":
                    name = cleanname(d.get("name") or ("Copy of " + r["name"]))
                    copied = {}
                    created_keys = []
                    try:
                        for source_id in children(c, u, id):
                            source = owned(c, u, source_id, False)
                            if source["trash"] or (
                                source_id != id and source["parent"] not in copied
                            ):
                                continue
                            target_parent = (
                                r["parent"]
                                if source_id == id
                                else copied[source["parent"]]
                            )
                            target_name = name if source_id == id else source["name"]
                            body = (
                                store_get(source["object_key"])
                                if source["kind"] == "file"
                                else b""
                            )
                            target_id = add(
                                c,
                                u,
                                target_name,
                                source["kind"],
                                target_parent,
                                body,
                                source["mime"],
                            )
                            copied[source_id] = target_id
                            if source["kind"] == "file":
                                created_keys.append(
                                    owned(c, u, target_id, False)["object_key"]
                                )
                            if is_archived(c, u, source_id):
                                mark_archived(c, u, target_id, True)
                    except Exception:
                        for key in created_keys:
                            store_delete(key)
                        raise
                else:
                    raise Error("Unknown file action.")
                event(c, u, a.capitalize(), r["name"])
                return jsonresp({"ok": True})
            if method == "POST" and key == "revoke":
                d = json.loads(body)
                q(
                    c,
                    "UPDATE shares SET revoked=1 WHERE id=? AND owner=?",
                    (d.get("id"), u["id"]),
                )
                event(c, u, "Revoked share", "Link")
                return jsonresp({"ok": True})
            raise Error("Unknown endpoint.", 404)
    except Error as e:
        return jsonresp({"error": e.msg}, e.status)
    except (ValueError, TypeError, KeyError):
        return jsonresp({"error": "Invalid request data."}, 400)
    except Exception as e:
        from .operations import LOGGER
        LOGGER.error("backend_operation_failed: %s",type(e).__name__)
        return jsonresp(
            {"error": "Storage or database operation failed. Check server logs."}, 500
        )

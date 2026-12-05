"""Local-first recovery, versions, imports, uploads, notifications and sharing."""

import io, json, time, secrets, hashlib, zipfile, stat, mimetypes, ipaddress
import os, re, smtplib, ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from . import core as C

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS recovery (owner TEXT PRIMARY KEY, secret TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS versions (id TEXT PRIMARY KEY, item_id TEXT NOT NULL, owner TEXT NOT NULL, object_key TEXT NOT NULL, size BIGINT NOT NULL, mime TEXT NOT NULL, created TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS notifications (id TEXT PRIMARY KEY, owner TEXT NOT NULL, message TEXT NOT NULL, created TEXT NOT NULL, seen INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS upload_jobs (id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, parent TEXT NOT NULL, size BIGINT NOT NULL, offset BIGINT NOT NULL, expires BIGINT NOT NULL, replacement TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS upload_results (id TEXT PRIMARY KEY, owner TEXT NOT NULL, item_id TEXT NOT NULL, expires BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS share_rules (share_id TEXT PRIMARY KEY, password TEXT NOT NULL, recipient TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS share_grants (id TEXT PRIMARY KEY, share_id TEXT NOT NULL, expires BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS pending_users (email TEXT PRIMARY KEY, name TEXT NOT NULL, password TEXT NOT NULL, token_hash TEXT NOT NULL, expires BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS password_resets (token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires BIGINT NOT NULL)",
]


def smtp_settings():
    host = os.environ.get("SMTP_HOST", "").strip()
    sender = os.environ.get(
        "SMTP_FROM_EMAIL", os.environ.get("SMTP_USERNAME", "")
    ).strip()
    username = os.environ.get("SMTP_USERNAME", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    if not host or any(char in host for char in "\r\n") or not sender:
        raise C.Error(
            "Email is not configured. Ask the administrator to configure SMTP.", 503
        )
    if not re.fullmatch(
        r"(?=.{3,254}$)[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+",
        sender,
    ):
        raise C.Error(
            "SMTP sender address is invalid. Ask the administrator to check email settings.",
            503,
        )
    if bool(username) != bool(password):
        raise C.Error(
            "SMTP credentials are incomplete. Ask the administrator to check email settings.",
            503,
        )
    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
        timeout = int(os.environ.get("SMTP_TIMEOUT", "15"))
    except ValueError as error:
        raise C.Error(
            "SMTP settings are invalid. Ask the administrator to check email settings.",
            503,
        ) from error
    if not 1 <= port <= 65535 or not 1 <= timeout <= 60:
        raise C.Error(
            "SMTP settings are invalid. Ask the administrator to check email settings.",
            503,
        )
    use_ssl = os.environ.get("SMTP_USE_SSL") == "1"
    starttls = os.environ.get("SMTP_STARTTLS", "1") != "0"
    if username and not (use_ssl or starttls):
        raise C.Error(
            "SMTP authentication requires TLS. Ask the administrator to check email settings.",
            503,
        )
    base_url = os.environ.get("PUBLIC_BASE_URL", "").strip()
    try:
        parsed_base = urlsplit(base_url)
    except ValueError as error:
        raise C.Error("Set a valid PUBLIC_BASE_URL for email links.", 503) from error
    if (
        parsed_base.scheme not in ("http", "https")
        or not parsed_base.netloc
        or parsed_base.username
        or parsed_base.password
    ):
        raise C.Error("Set a valid PUBLIC_BASE_URL for email links.", 503)
    if parsed_base.scheme != "https" and parsed_base.hostname not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ):
        raise C.Error("PUBLIC_BASE_URL must use HTTPS outside local development.", 503)
    display_name = os.environ.get("SMTP_FROM_NAME", "Unicloud").strip()
    if not display_name or any(char in display_name for char in "\r\n"):
        raise C.Error(
            "SMTP sender name is invalid. Ask the administrator to check email settings.",
            503,
        )
    return {
        "host": host,
        "port": port,
        "sender": sender,
        "username": username,
        "password": password,
        "ssl": use_ssl,
        "starttls": starttls,
        "timeout": timeout,
        "base_url": base_url.rstrip("/"),
        "display_name": display_name,
    }


def send_auth_email(recipient, subject, message, settings=None):
    settings = settings or smtp_settings()
    mail = EmailMessage()
    mail["Subject"] = subject
    mail["From"] = formataddr((settings["display_name"], settings["sender"]))
    mail["To"] = recipient
    mail.set_content(message)
    try:
        if settings["ssl"]:
            server = smtplib.SMTP_SSL(
                settings["host"],
                settings["port"],
                timeout=settings["timeout"],
                context=ssl.create_default_context(),
            )
        else:
            server = smtplib.SMTP(
                settings["host"], settings["port"], timeout=settings["timeout"]
            )
        with server:
            if settings["starttls"] and not settings["ssl"]:
                server.starttls(context=ssl.create_default_context())
            if settings["username"]:
                server.login(settings["username"], settings["password"])
            server.send_message(mail)
    except (OSError, smtplib.SMTPException) as error:
        raise C.Error(
            "Email could not be sent. Check SMTP settings and try again.", 503
        ) from error


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def email_link(settings, name, token):
    return settings["base_url"] + "/?" + name + "=" + token


def local_email_fallback_allowed(ip):
    if os.environ.get("UNICLOUD_ENV") == "production":
        return False
    if ip == "local":
        return True
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def auth_rate_limit(c, prefix, ip, email):
    key = prefix + ":" + hashlib.sha256((ip + "|" + email).encode()).hexdigest()
    attempt = C.one(c, "SELECT * FROM attempts WHERE key=?", (key,))
    current = int(time.time())
    if attempt and attempt["until_time"] > current and attempt["count"] >= 5:
        raise C.Error("Too many requests. Try again in 15 minutes.", 429)
    count = attempt["count"] + 1 if attempt and attempt["until_time"] > current else 1
    C.q(c, "DELETE FROM attempts WHERE key=?", (key,))
    C.q(c, "INSERT INTO attempts VALUES (?,?,?)", (key, count, current + 900))


def issue_recovery(c, u):
    code = secrets.token_urlsafe(24)
    C.q(c, "DELETE FROM recovery WHERE owner=?", (u["id"],))
    C.q(c, "INSERT INTO recovery VALUES (?,?)", (u["id"], C.hashpass(code)))
    return code


def notify(c, u, action, target):
    C.q(
        c,
        "INSERT INTO notifications VALUES (?,?,?,?,?)",
        (C.uid(), u["id"], action + ": " + target, C.now(), 0),
    )


def preserve(c, u, r):
    C.q(
        c,
        "INSERT INTO versions VALUES (?,?,?,?,?,?,?)",
        (
            C.uid(),
            r["id"],
            u["id"],
            r["object_key"],
            r["size"],
            r["mime"],
            r["modified"],
        ),
    )


def replace(c, u, r, body):
    from .operations import validate_upload

    validate_upload(r["name"], body, r["mime"])
    if C.usage(c, u["id"]) + len(body) > u["quota"]:
        raise C.Error(
            "Not enough storage for the replacement and version history.", 413
        )
    key = C.uid()
    C.store_put(key, body)
    try:
        preserve(c, u, r)
        C.q(
            c,
            "UPDATE items SET object_key=?,size=?,modified=? WHERE id=?",
            (key, len(body), C.now(), r["id"]),
        )
    except Exception:
        C.store_delete(key)
        raise
    C.event(c, u, "Replaced file", r["name"])
    return r["id"]


def import_backup(c, u, body):
    keys = []
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            entries = archive.infolist()
            if len(entries) > 2000:
                raise C.Error("Backup contains too many entries (maximum 2000).")
            total = sum((e.file_size for e in entries))
            if total + C.usage(c, u["id"]) > u["quota"]:
                raise C.Error("Backup exceeds available storage.", 413)
            paths = set()
            for entry in entries:
                path = PurePosixPath(entry.filename)
                if (
                    not entry.filename
                    or entry.filename.startswith("/")
                    or "\\" in entry.filename
                    or any(
                        (
                            x in ("", "..", ".")
                            for x in entry.filename.rstrip("/").split("/")
                        )
                    )
                    or (":" in entry.filename)
                    or stat.S_ISLNK(entry.external_attr >> 16)
                ):
                    raise C.Error("Backup contains an unsafe path.")
                if entry.file_size > C.MAX_FILE:
                    raise C.Error("A restored file exceeds the 20 MB limit.", 413)
                if str(path).casefold() in paths:
                    raise C.Error("Backup contains duplicate paths.")
                paths.add(str(path).casefold())
            root = C.add(c, u, "Restored backup " + C.uid()[:8], "folder", "")
            folders = {"": root}

            def folder(path):
                if path in folders:
                    return folders[path]
                pp = PurePosixPath(path)
                parent = folder("" if str(pp.parent) == "." else str(pp.parent))
                existing = C.one(
                    c,
                    "SELECT id,kind FROM items WHERE owner=? AND parent=? AND name=? AND trash=0",
                    (u["id"], parent, pp.name),
                )
                if existing and existing["kind"] != "folder":
                    raise C.Error("A file conflicts with a folder in the backup.")
                folders[path] = (
                    existing["id"]
                    if existing
                    else C.add(c, u, pp.name, "folder", parent)
                )
                return folders[path]

            for entry in entries:
                path = PurePosixPath(entry.filename)
                if entry.is_dir():
                    folder(str(path))
                    continue
                parent = folder("" if str(path.parent) == "." else str(path.parent))
                item = C.add(
                    c,
                    u,
                    path.name,
                    "file",
                    parent,
                    archive.read(entry),
                    mimetypes.guess_type(path.name)[0] or "application/octet-stream",
                )
                keys.append(C.owned(c, u, item)["object_key"])
            C.event(c, u, "Restored backup", str(len(entries)) + " entries")
            return C.jsonresp({"id": root, "count": len(entries)}, 201)
    except Exception as error:
        for key in keys:
            C.store_delete(key)
        if isinstance(error, (zipfile.BadZipFile, NotImplementedError, RuntimeError)):
            raise C.Error(
                "This ZIP is damaged, encrypted, or uses unsupported compression."
            ) from error
        raise


def dispatch(method, key, query, token, body, ip):
    if method == "POST" and key == "register":
        d = json.loads(body)
        name = C.cleanname(d.get("name"))
        email = str(d.get("email", "")).strip().lower()
        password = str(d.get("password", ""))
        if not re.fullmatch(
            r"(?=.{3,254}$)[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+",
            email,
        ):
            raise C.Error("Enter a valid email address.")
        if len(name) > 80:
            raise C.Error("Name must be 80 characters or fewer.")
        if not 12 <= len(password) <= 128:
            raise C.Error("Use a password with 12-128 characters.")
        smtp_configured = any(
            os.environ.get(key, "").strip()
            for key in (
                "SMTP_HOST",
                "SMTP_FROM_EMAIL",
                "SMTP_USERNAME",
                "SMTP_PASSWORD",
            )
        )
        local_verification = not smtp_configured and local_email_fallback_allowed(ip)
        settings = None if local_verification else smtp_settings()
        token = secrets.token_urlsafe(32)
        with C.tx() as c:
            auth_rate_limit(c, "register", ip, email)
            if C.one(c, "SELECT id FROM users WHERE email=?", (email,)):
                raise C.Error("An account already uses this email address.", 409)
            C.q(
                c,
                "DELETE FROM pending_users WHERE email=? OR expires<?",
                (email, int(time.time())),
            )
            C.q(
                c,
                "INSERT INTO pending_users VALUES (?,?,?,?,?)",
                (
                    email,
                    name,
                    C.hashpass(password),
                    token_hash(token),
                    int(time.time()) + 86400,
                ),
            )
        if local_verification:
            return C.jsonresp(
                {
                    "ok": True,
                    "message": "Account created. Use the local verification link to activate it.",
                    "verification_url": "/?verify=" + token,
                },
                202,
            )
        link = email_link(settings, "verify", token)
        send_auth_email(
            email,
            "Verify your Unicloud account",
            "Hello "
            + name
            + ",\n\nVerify your email address to activate your Unicloud account:\n"
            + link
            + "\n\nThis link expires in 24 hours. If you did not request this account, you can ignore this message.",
        )
        return C.jsonresp(
            {
                "ok": True,
                "message": "Check your email for a verification link. It expires in 24 hours.",
            },
            202,
        )
    if method == "POST" and key == "verify-email":
        d = json.loads(body)
        token = str(d.get("token", ""))
        if not 20 <= len(token) <= 200:
            raise C.Error("This verification link is invalid or expired.", 400)
        with C.tx() as c:
            pending = C.one(
                c,
                "SELECT * FROM pending_users WHERE token_hash=? AND expires>?",
                (token_hash(token), int(time.time())),
            )
            if not pending:
                raise C.Error("This verification link is invalid or expired.", 400)
            if C.one(c, "SELECT id FROM users WHERE email=?", (pending["email"],)):
                C.q(c, "DELETE FROM pending_users WHERE email=?", (pending["email"],))
                raise C.Error("An account already uses this email address.", 409)
            user_id = C.uid()
            C.q(
                c,
                "INSERT INTO users VALUES (?,?,?,?,?,?,?)",
                (
                    user_id,
                    pending["email"],
                    pending["name"],
                    pending["password"],
                    "customer",
                    "active",
                    1024**3,
                ),
            )
            C.q(c, "DELETE FROM pending_users WHERE email=?", (pending["email"],))
        return C.jsonresp(
            {"ok": True, "message": "Email verified. You can now sign in."}
        )
    if method == "POST" and key == "password-reset/request":
        d = json.loads(body)
        email = str(d.get("email", "")).strip().lower()
        if not re.fullmatch(
            r"(?=.{3,254}$)[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+",
            email,
        ):
            raise C.Error("Enter a valid email address.")
        settings = smtp_settings()
        token = secrets.token_urlsafe(32)
        user_record = None
        with C.tx() as c:
            auth_rate_limit(c, "password-reset", ip, email)
            user_record = C.one(
                c,
                "SELECT id,name FROM users WHERE email=? AND status=?",
                (email, "active"),
            )
            if user_record:
                C.q(
                    c,
                    "DELETE FROM password_resets WHERE user_id=? OR expires<?",
                    (user_record["id"], int(time.time())),
                )
                C.q(
                    c,
                    "INSERT INTO password_resets VALUES (?,?,?)",
                    (token_hash(token), user_record["id"], int(time.time()) + 3600),
                )
        if user_record:
            link = email_link(settings, "reset", token)
            try:
                send_auth_email(
                    email,
                    "Reset your Unicloud password",
                    "Hello "
                    + user_record["name"]
                    + ",\n\nUse this link to reset your Unicloud password:\n"
                    + link
                    + "\n\nThis link expires in 1 hour. If you did not request a reset, you can ignore this message.",
                )
            except C.Error:
                with C.tx() as c:
                    C.q(
                        c,
                        "DELETE FROM password_resets WHERE token_hash=?",
                        (token_hash(token),),
                    )
                raise
        return C.jsonresp(
            {
                "ok": True,
                "message": "If an active account matches that email, a password reset link will be sent.",
            }
        )
    if method == "POST" and key == "password-reset/confirm":
        d = json.loads(body)
        token = str(d.get("token", ""))
        password = str(d.get("password", ""))
        if not 12 <= len(password) <= 128:
            raise C.Error("Use a password with 12-128 characters.")
        if not 20 <= len(token) <= 200:
            raise C.Error("This reset link is invalid or expired.", 400)
        with C.tx() as c:
            reset = C.one(
                c,
                "SELECT * FROM password_resets WHERE token_hash=? AND expires>?",
                (token_hash(token), int(time.time())),
            )
            if not reset:
                raise C.Error("This reset link is invalid or expired.", 400)
            u = C.one(
                c,
                "SELECT * FROM users WHERE id=? AND status=?",
                (reset["user_id"], "active"),
            )
            if not u:
                raise C.Error("This reset link is invalid or expired.", 400)
            C.q(
                c,
                "UPDATE users SET password=? WHERE id=?",
                (C.hashpass(password), u["id"]),
            )
            C.q(c, "DELETE FROM password_resets WHERE user_id=?", (u["id"],))
            C.q(c, "DELETE FROM sessions WHERE user_id=?", (u["id"],))
            C.q(c, "DELETE FROM recovery WHERE owner=?", (u["id"],))
            C.event(c, u, "Reset password", "Account")
        return C.jsonresp(
            {"ok": True, "message": "Password reset. Sign in with your new password."}
        )
    if method == "POST" and key == "recover":
        d = json.loads(body)
        with C.tx() as c:
            k = (
                "recovery:"
                + hashlib.sha256(
                    (ip + "|" + str(d.get("email", "")).lower()).encode()
                ).hexdigest()
            )
            attempt = C.one(c, "SELECT * FROM attempts WHERE key=?", (k,))
            t = int(time.time())
            if attempt and attempt["until_time"] > t and (attempt["count"] >= 8):
                raise C.Error("Too many attempts. Try again in 15 minutes.", 429)
            u = C.one(
                c,
                "SELECT * FROM users WHERE email=?",
                (str(d.get("email", "")).lower().strip(),),
            )
            recovery = (
                C.one(c, "SELECT secret FROM recovery WHERE owner=?", (u["id"],))
                if u
                else None
            )
            valid = (
                recovery
                and C.checkpass(str(d.get("code", "")), recovery["secret"])
                and (u["status"] == "active")
            )
            if not valid:
                count = (
                    attempt["count"] + 1 if attempt and attempt["until_time"] > t else 1
                )
                C.q(c, "DELETE FROM attempts WHERE key=?", (k,))
                C.q(c, "INSERT INTO attempts VALUES (?,?,?)", (k, count, t + 900))
            else:
                password = str(d.get("password", ""))
                if not 12 <= len(password) <= 128:
                    raise C.Error("Use a password with 12-128 characters.")
                C.q(
                    c,
                    "UPDATE users SET password=? WHERE id=?",
                    (C.hashpass(password), u["id"]),
                )
                C.q(c, "DELETE FROM recovery WHERE owner=?", (u["id"],))
                C.q(c, "DELETE FROM password_resets WHERE user_id=?", (u["id"],))
                C.q(c, "DELETE FROM sessions WHERE user_id=?", (u["id"],))
                C.q(c, "DELETE FROM attempts WHERE key=?", (k,))
                C.event(c, u, "Recovered account", "Password reset")
        if not valid:
            raise C.Error("Email or recovery code is invalid.", 403)
        return C.jsonresp({"ok": True})
    if key.startswith("public/"):
        return public_share(method, key, query, token, body, ip)
    supported = (
        "recovery/code",
        "notifications/read",
        "restore-backup",
        "versions",
        "versions/restore",
        "versions/delete",
        "uploads/start",
        "uploads/chunk",
        "uploads/finish",
        "uploads/status",
        "share",
    )
    if key not in supported:
        return None
    with C.tx() as c:
        u = C.user(c, token)
        if key == "recovery/code" and method == "POST":
            d = json.loads(body)
            if not C.checkpass(str(d.get("password", "")), u["password"]):
                raise C.Error("Current password is incorrect.", 403)
            return C.jsonresp({"code": issue_recovery(c, u)})
        if key == "notifications/read" and method == "POST":
            d = json.loads(body)
            ids = d.get("ids", [])
            for id in ids[:200]:
                C.q(
                    c,
                    "UPDATE notifications SET seen=1 WHERE owner=? AND id=?",
                    (u["id"], id),
                )
            return C.jsonresp({"ok": True})
        if u["role"] != "customer":
            raise C.Error("Customer account required.", 403)
        if key == "restore-backup" and method == "POST":
            return import_backup(c, u, body)
        if key == "versions" and method == "GET":
            C.owned(c, u, query.get("id"))
            return C.jsonresp(
                C.allrows(
                    c,
                    "SELECT id,size,mime,created FROM versions WHERE item_id=? AND owner=? ORDER BY created DESC",
                    (query.get("id"), u["id"]),
                )
            )
        if key in ("versions/restore", "versions/delete") and method == "POST":
            d = json.loads(body)
            v = C.one(
                c,
                "SELECT * FROM versions WHERE id=? AND owner=?",
                (d.get("id"), u["id"]),
            )
            if not v:
                raise C.Error("Version not found.", 404)
            r = C.owned(c, u, v["item_id"])
            if key.endswith("/restore"):
                preserve(c, u, r)
                C.q(
                    c,
                    "UPDATE items SET object_key=?,size=?,mime=?,modified=? WHERE id=?",
                    (v["object_key"], v["size"], v["mime"], C.now(), r["id"]),
                )
            else:
                C.store_delete(v["object_key"])
            C.q(c, "DELETE FROM versions WHERE id=?", (v["id"],))
            C.event(
                c,
                u,
                "Restored version" if key.endswith("/restore") else "Deleted version",
                r["name"],
            )
            return C.jsonresp({"ok": True})
        if key.startswith("uploads/"):
            return upload(c, u, method, key, query, body)
        if key == "share" and method == "POST":
            d = json.loads(body)
            r = C.owned(c, u, d.get("id"))
            days = int(d.get("days", 7))
            if days not in (1, 7, 30):
                raise C.Error("Invalid expiry.")
            recipient = str(d.get("recipient", "")).lower().strip()
            if recipient and (
                not C.one(
                    c,
                    "SELECT id FROM users WHERE email=? AND status=?",
                    (recipient, "active"),
                )
            ):
                raise C.Error("Recipient must have an active Unicloud account.")
            download = bool(d.get("download", True))
            if not download:
                files = [C.owned(c, u, id) for id in C.children(c, u, r["id"])]
                if any(
                    (
                        x["kind"] == "file"
                        and x["mime"]
                        not in (
                            "image/png",
                            "image/jpeg",
                            "image/gif",
                            "image/webp",
                            "application/pdf",
                            "text/plain",
                            "video/mp4",
                            "audio/mpeg",
                            "audio/wav",
                        )
                        for x in files
                    )
                ):
                    raise C.Error("Preview-only sharing requires previewable files.")
            id = secrets.token_urlsafe(32)
            C.q(
                c,
                "INSERT INTO shares VALUES (?,?,?,?,?,?)",
                (
                    id,
                    r["id"],
                    u["id"],
                    int(time.time()) + days * 86400,
                    int(download),
                    0,
                ),
            )
            password = str(d.get("password", ""))
            if password and len(password) < 8:
                raise C.Error("Share passwords need at least 8 characters.")
            C.q(
                c,
                "INSERT INTO share_rules VALUES (?,?,?)",
                (id, C.hashpass(password) if password else "", recipient),
            )
            C.event(c, u, "Shared", r["name"])
            return C.jsonresp({"id": id}, 201)
    raise C.Error("Method not allowed.", 405)


def upload(c, u, method, key, query, body):
    if key == "uploads/start" and method == "POST":
        d = json.loads(body)
        name = C.cleanname(d.get("name"))
        size = int(d.get("size", 0))
        parent = C.parent(c, u, d.get("parent", ""))
        if not 0 <= size <= C.MAX_FILE:
            raise C.Error("Maximum file size is 20 MB.", 413)
        relative = d.get("path", "")
        if relative:
            parts = relative.replace("\\", "/").split("/")
            for part in parts[:-1]:
                part = C.cleanname(part)
                r = C.one(
                    c,
                    "SELECT * FROM items WHERE owner=? AND parent=? AND name=? AND trash=0",
                    (u["id"], parent, part),
                )
                if r and r["kind"] != "folder":
                    raise C.Error("Folder path conflicts with a file.", 409)
                parent = r["id"] if r else C.add(c, u, part, "folder", parent)
        existing = C.one(
            c,
            "SELECT * FROM items WHERE owner=? AND parent=? AND name=? AND trash=0",
            (u["id"], parent, name),
        )
        if existing and (existing["kind"] != "file" or not d.get("replace")):
            raise C.Error(
                "A file already exists. Confirm replacement to keep its history.", 409
            )
        if size + C.usage(c, u["id"]) > u["quota"]:
            raise C.Error("Storage quota exceeded.", 413)
        for old in C.allrows(
            c,
            "SELECT id FROM upload_jobs WHERE owner=? AND expires<?",
            (u["id"], int(time.time())),
        ):
            (C.DATA / "uploads" / old["id"]).unlink(missing_ok=True)
            C.q(c, "DELETE FROM upload_jobs WHERE id=?", (old["id"],))
        jobs = C.allrows(c, "SELECT size FROM upload_jobs WHERE owner=?", (u["id"],))
        if len(jobs) >= 10:
            raise C.Error(
                "Too many paused uploads. Resume them or wait for expiry.", 429
            )
        if sum((x["size"] for x in jobs)) + size + C.usage(c, u["id"]) > u["quota"]:
            raise C.Error("Pending uploads exceed available storage.", 413)
        C.q(
            c,
            "DELETE FROM upload_results WHERE owner=? AND expires<?",
            (u["id"], int(time.time())),
        )
        id = C.uid()
        (C.DATA / "uploads").mkdir(exist_ok=True)
        (C.DATA / "uploads" / id).touch()
        C.q(
            c,
            "INSERT INTO upload_jobs VALUES (?,?,?,?,?,?,?,?)",
            (
                id,
                u["id"],
                name,
                parent,
                size,
                0,
                int(time.time()) + 86400,
                existing["id"] if existing else "",
            ),
        )
        return C.jsonresp({"id": id, "offset": 0}, 201)
    d = json.loads(body) if key == "uploads/finish" else query
    job = C.one(
        c, "SELECT * FROM upload_jobs WHERE id=? AND owner=?", (d.get("id"), u["id"])
    )
    if not job:
        completed = C.one(
            c,
            "SELECT * FROM upload_results WHERE id=? AND owner=? AND expires>?",
            (d.get("id"), u["id"], int(time.time())),
        )
        if completed:
            return C.jsonresp(
                {"id": completed["item_id"], "complete": True, "offset": 0},
                201 if key == "uploads/finish" else 200,
            )
        raise C.Error("Upload expired. Select the file again.", 404)
    if job["expires"] < time.time():
        raise C.Error("Upload expired. Select the file again.", 404)
    path = C.DATA / "uploads" / job["id"]
    if key == "uploads/status" and method == "GET":
        return C.jsonresp(
            {"id": job["id"], "offset": job["offset"], "size": job["size"]}
        )
    if key == "uploads/chunk" and method == "POST":
        offset = int(query.get("offset", -1))
        if offset != job["offset"]:
            raise C.Error("Upload offset changed. Retry to resume.", 409)
        if len(body) > 1024 * 1024 or offset + len(body) > job["size"]:
            raise C.Error("Invalid upload chunk.", 413)
        with path.open("r+b") as target:
            target.seek(offset)
            target.write(body)
            target.truncate(offset + len(body))
        C.q(
            c,
            "UPDATE upload_jobs SET offset=? WHERE id=?",
            (offset + len(body), job["id"]),
        )
        return C.jsonresp({"offset": offset + len(body)})
    if key == "uploads/finish" and method == "POST":
        if job["offset"] != job["size"]:
            raise C.Error("Upload is incomplete.")
        C.parent(c, u, job["parent"])
        data = path.read_bytes()
        if job["replacement"]:
            id = replace(c, u, C.owned(c, u, job["replacement"]), data)
        else:
            id = C.add(
                c,
                u,
                job["name"],
                "file",
                job["parent"],
                data,
                mimetypes.guess_type(job["name"])[0] or "application/octet-stream",
            )
        C.q(
            c,
            "INSERT INTO upload_results VALUES (?,?,?,?)",
            (job["id"], u["id"], id, int(time.time()) + 86400),
        )
        C.q(c, "DELETE FROM upload_jobs WHERE id=?", (job["id"],))
        path.unlink(missing_ok=True)
        return C.jsonresp({"id": id}, 201)
    raise C.Error("Method not allowed.", 405)


def public_share(method, key, query, token, body, ip):
    parts = key.split("/")
    id = parts[1]
    with C.tx() as c:
        share = C.one(c, "SELECT * FROM shares WHERE id=?", (id,))
        r = (
            C.one(c, "SELECT * FROM items WHERE id=?", (share["item_id"],))
            if share
            else None
        )
        if (
            not share
            or share["revoked"]
            or share["expires"] < time.time()
            or (not r)
            or r["trash"]
        ):
            raise C.Error("This link is expired, revoked or unavailable.", 404)
        rules = C.one(c, "SELECT * FROM share_rules WHERE share_id=?", (id,)) or {
            "password": "",
            "recipient": "",
        }
        grant = C.one(
            c,
            "SELECT * FROM share_grants WHERE id=? AND share_id=? AND expires>?",
            (query.get("grant", ""), id, int(time.time())),
        )
        if rules["recipient"]:
            try:
                viewer = C.user(c, token)
            except C.Error:
                raise C.Error(
                    "Sign in with the invited account to access this link.", 401
                )
            if viewer["email"] != rules["recipient"] and viewer["id"] != share["owner"]:
                raise C.Error("This link is restricted to the invited account.", 403)
        if rules["password"] and (not grant):
            if method == "POST" and len(parts) == 3 and (parts[2] == "unlock"):
                k = "share:" + id + ":" + ip
                t = int(time.time())
                attempt = C.one(c, "SELECT * FROM attempts WHERE key=?", (k,))
                if attempt and attempt["until_time"] > t and (attempt["count"] >= 8):
                    raise C.Error("Too many attempts. Try again later.", 429)
                valid = C.checkpass(
                    str(json.loads(body).get("password", "")), rules["password"]
                )
                if valid:
                    grant = secrets.token_urlsafe(32)
                    C.q(
                        c,
                        "INSERT INTO share_grants VALUES (?,?,?)",
                        (grant, id, min(share["expires"], t + 3600)),
                    )
                    return C.jsonresp({"grant": grant})
                count = (
                    attempt["count"] + 1 if attempt and attempt["until_time"] > t else 1
                )
                C.q(c, "DELETE FROM attempts WHERE key=?", (k,))
                C.q(c, "INSERT INTO attempts VALUES (?,?,?)", (k, count, t + 900))
            elif len(parts) > 2:
                raise C.Error("Unlock this link before accessing files.", 403)
            else:
                return C.jsonresp({"locked": True, "id": id})
        else:
            owner = C.one(c, "SELECT * FROM users WHERE id=?", (share["owner"],))
            ids = C.children(c, owner, r["id"])
            selected = r
            if len(parts) >= 4 and parts[2] == "items":
                if parts[3] not in ids:
                    raise C.Error("File not found.", 404)
                selected = C.owned(c, owner, parts[3])
            action = parts[-1]
            if action in ("download", "preview"):
                if action == "download" and (not share["download"]):
                    raise C.Error("Download is disabled for this link.", 403)
                if action == "preview" and selected["mime"] not in (
                    "image/png",
                    "image/jpeg",
                    "image/gif",
                    "image/webp",
                    "application/pdf",
                    "text/plain",
                    "video/mp4",
                    "audio/mpeg",
                    "audio/wav",
                ):
                    raise C.Error("Preview unavailable.", 403)
                from .operations import audit

                audit(c, "", "Public share " + action, selected["id"])
                return C.file_response(selected, action == "preview")
            items = [
                C.safeitem(C.owned(c, owner, x))
                for x in ids
                if not C.owned(c, owner, x, False)["trash"]
            ]
            lookup = {item["id"]: item for item in items}
            for item in items:
                names = [item["name"]]
                parent_id = item["parent"]
                seen = {item["id"]}
                while (
                    parent_id in lookup
                    and parent_id != r["id"]
                    and parent_id not in seen
                ):
                    seen.add(parent_id)
                    names.insert(0, lookup[parent_id]["name"])
                    parent_id = lookup[parent_id]["parent"]
                item["relative_path"] = "/".join(names)

            return C.jsonresp(
                {
                    "id": id,
                    "name": r["name"],
                    "kind": r["kind"],
                    "size": r["size"],
                    "expires": share["expires"],
                    "download": bool(share["download"]),
                    "items": items,
                }
            )
    raise C.Error("Incorrect sharing password.", 403)

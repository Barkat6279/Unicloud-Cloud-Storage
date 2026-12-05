# Required cloud stack: Django + PostgreSQL + AWS S3 + JWT/RBAC

**Not connected to production services yet.** The project requires your PostgreSQL and AWS configuration before it can use those services; local mode uses SQLite and local disk. The Django adapter shares the same core business logic and uses psycopg directly rather than Django ORM models. Its HTTP/Waitress integration has been exercised locally, but production PostgreSQL/S3 connectivity has not been verified. Django's built-in admin/auth UI is not used; the core service enforces the two application roles.

## 1. Install and configure PostgreSQL

Install PostgreSQL for Windows using https://www.postgresql.org/download/windows/ and keep its service running. In pgAdmin Query Tool while connected as the database administrator, create a dedicated non-superuser and database (use a unique password, not the example):

```sql
CREATE ROLE unicloud_app LOGIN PASSWORD 'REPLACE_WITH_A_STRONG_PASSWORD';
CREATE DATABASE unicloud OWNER unicloud_app;
```

Do not put your password in source code or commit it to Git. URL-encode special characters in a PostgreSQL connection URL (e.g. @ becomes %40). For testing, use a fresh database. The service creates its own tables; it does not run Django ORM migrations.

## 2. Create a private S3 bucket

Open the AWS S3 console, choose a globally unique general-purpose bucket name and your selected region (e.g. ap-south-1, Mumbai). Keep Block Public Access enabled, ACLs disabled, SSE-S3 default encryption enabled. Set up billing alerts (not a hard spending cap). Use an IAM role or restricted developer credentials through the standard AWS credential provider chain; never use root credentials or put credentials in React. For a deployed backend, prefer a temporary IAM role. The minimal object permissions used by this version are:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::YOUR_UNIQUE_BUCKET/*"
    }
  ]
}
```

If bucket policies or customer-managed encryption keys impose further conditions, adjust them through your AWS administrator. This app proxies authorized content through the backend (20 MB maximum); it does not expose S3 keys or URLs to the browser. S3 requests/storage can incur charges. Versioning, lifecycle retention and backup are deployment decisions, not implemented by this ZIP.

## 3. Install Django and database/storage drivers

From the project root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Using the venv executable directly avoids PowerShell activation restrictions. Install official AWS CLI if you need it, and configure your approved named profile/temporary credentials. Boto3 will read the AWS credential chain. Do not paste access keys into chat.

Set environment variables in the terminal (substitute your own values):

```powershell
$env:DB_MODE = 'postgres'
$env:DATABASE_URL = 'postgresql://unicloud_app:URL_ENCODED_PASSWORD@127.0.0.1:5432/unicloud'
$env:STORAGE_MODE = 's3'
$env:AWS_BUCKET = 'YOUR_UNIQUE_BUCKET'
$env:AWS_DEFAULT_REGION = 'ap-south-1'
$env:AWS_PROFILE = 'YOUR_CONFIGURED_PROFILE'
$env:JWT_SECRET = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(48))")
$env:DJANGO_ALLOWED_HOSTS = 'localhost,127.0.0.1'
```

Use a stable, securely stored JWT secret in production. Generating a new one invalidates previous sessions. Enable `$env:SECURE_COOKIE='1'` for HTTPS only. For local HTTP testing leave that variable unset. Django development server is not a production deployment.

## 4. Configure account email

Email verification and password-reset links require an SMTP provider. Set these server-side environment variables (never commit credentials):

```powershell
$env:SMTP_HOST = 'smtp.your-provider.example'
$env:SMTP_PORT = '587'
$env:SMTP_FROM_EMAIL = 'no-reply@your-domain.example'
$env:SMTP_FROM_NAME = 'Unicloud'
$env:SMTP_USERNAME = 'YOUR_SMTP_USERNAME'
$env:SMTP_PASSWORD = 'YOUR_SMTP_PASSWORD'
$env:PUBLIC_BASE_URL = 'https://your-domain.example'
```

STARTTLS is enabled by default for port 587. For an implicit-TLS provider, set `SMTP_USE_SSL='1'` and its required port. Reset links expire after one hour; verification links expire after 24 hours. Links are single-use. The provided two initial accounts are still provisioned locally/by setup; newly registered customers must verify their email before they can sign in. Email sending is synchronous, so production deployments should use a reliable SMTP provider and monitor delivery failures.

## 5. Verify connectivity, provision accounts and run Django

```powershell
.\.venv\Scripts\python.exe -m backend.check_services
.\.venv\Scripts\python.exe setup_accounts.py
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:5173
```

The explicit service check performs a PostgreSQL SELECT and writes, reads, compares and deletes a small S3 test object. Run only after setting the correct account/bucket. Open http://127.0.0.1:5173/. Create the initial accounts in PostgreSQL using setup; they are not copied from the local SQLite store.

## Local real-time updates and Office previews

The dependency-free local HTTP server provides the authenticated `/api/live` WebSocket endpoint. The Django adapter in this project is WSGI and does not provide that endpoint; the UI falls back to polling. A production WebSocket/ASGI service and its authentication/origin handling must be configured and tested separately before claiming live push on Django.

Word, Excel and PowerPoint preview conversion requires LibreOffice. The local `python start.py` launcher detects a standard Windows installation or `soffice` on `PATH` and enables previews automatically; set `OFFICE_PREVIEW_ENABLED=0` to disable. For another installation path, set `LIBREOFFICE_PATH` to the executable. Direct Django deployments must set `OFFICE_PREVIEW_ENABLED=1` and configure the converter themselves. Conversion is limited by timeout and output size, but this is not a hardened public document-processing environment. Before public use, run conversion in an isolated, resource-limited worker/container, validate files, and perform security review.

## 6. Acceptance before deployment

Verify the account records in PostgreSQL and an uploaded object in S3; verify downloaded bytes exactly match the original. Confirm customer cannot access admin APIs; admin cannot access private customer content. Test a revoked share from a separate browser/device and confirm access is denied. Check quota violations, folder cycles, persistence after process restart, storage failures, large uploads and malformed inputs. Deploy only after independent security review and dependency updates. Add robust backup/restore, audit retention, protected secret management, HTTPS, malware scanning, cleanup of orphaned S3 objects and monitoring. The sample architecture serializes operations and is suitable for a small project, not proven production scale. S3 and database writes are not distributed transactions: interrupted commits/purges can require reconciliation. Scheduled backups, external notification delivery, shared editing and paid subscriptions are not implemented. Public signup and reset emails need a configured SMTP provider; browser push notifications are not implemented. Local in-app notifications, local-server WebSocket signals, manual ZIP backup/import, recovery codes, resumable uploads and version history are implemented; see the README for their limits.

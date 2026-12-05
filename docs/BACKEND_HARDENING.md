# Backend hardening and operations

## Implemented changes

- Startup checks for an active administrator instead of rejecting databases with more than two users. Setup remains compatible with existing customers.
- Password changes, recovery-code resets and account suspension invalidate outstanding email reset links. Password changes also invalidate old recovery codes and sessions.
- Django uses framework CSRF middleware and an issued CSRF cookie; browser API/upload requests send X-CSRFToken. Login/logout and credential-changing operations rotate the token. API CSRF failures return JSON.
- Content-Length is validated as a nonnegative integer. Invalid lengths return 400 and oversized bodies return 413. A production Waitress entry point provides HTTP/body/channel limits.
- Production requires separate JWT and Django secrets, explicit allowed hosts, secure cookies, HTTPS redirects, initial HSTS and explicit proxy trust. Forwarding headers from untrusted peers are removed before security middleware evaluates them.
- WSGI explicitly advertises polling in API state, so the frontend does not retry unsupported WebSockets. The local development adapter retains its authenticated WebSocket path.
- Atomic local object writes, SHA-256/size records for new objects, bounded reads and checksum validation. Rollback removes newly created objects. Deletions enter a durable database queue and are physically applied only after commit; failed deletion attempts remain retryable. Production deletion work runs in the maintenance process instead of delaying request completion.
- System snapshots contain database data, current/versioned objects, a checksummed manifest and Zip64 entries. Snapshot leases defer deletion while object copying proceeds outside the metadata lock. Restores verify hashes and SQLite integrity into a NEW directory; existing data is never overwritten.
- Expired sessions, reset/signup/share tokens, upload staging, obsolete grants, request metrics and audit records can be cleaned up. Reconciliation reports missing objects and managed orphan objects; pruning is explicit and protects unrelated object names.
- Protected analytics/diagnostic APIs, health/readiness probes, request IDs and redacted structured request metrics. Audit events include failed login and public-share access. Rate limits cover production IP/account/auth/expensive request classes.
- Upload signature validation in production, a fail-closed antivirus command interface, ClamD streaming client and private scanner deployment. Office conversion is opt-in; production uses a private nonroot, read-only, memory/CPU/PID-limited worker with no external network route. It receives no database or cloud credentials. Development can use a local LibreOffice executable explicitly.

## Run locally

Existing development launch remains `python start.py`. Restart it after backend changes. No cloud credentials are required for SQLite/local development. The antivirus integration is optional in development; production rejects uploads if scanning is unconfigured or fails.

Local account signup works without SMTP: requests from loopback receive a one-time verification link in the browser. This fallback is disabled in production and for non-local clients; production signup and password recovery require working SMTP delivery.

To exercise the Django adapter locally, install the runtime dependencies and run:

```powershell
python manage_backend.py init
python manage.py runserver 127.0.0.1:8000
```

Django uses an independent private development key in the data directory if DJANGO_SECRET_KEY is absent. The production entry is `python serve.py`, using Waitress rather than Django's development server. It defaults to localhost unless BIND_HOST is explicitly configured.

## Production configuration

Copy `.env.example` to `.env`, fill the blank values privately, and use Docker Compose's `--env-file .env`. The Python launch scripts do not automatically load .env. Never commit that file or paste its contents into chat.

Required values include independent random JWT_SECRET/DJANGO_SECRET_KEY, PostgreSQL DATABASE_URL, private S3 bucket and region, SMTP sender/server/TLS credentials, public HTTPS hostname/base URL and the scanning command. Prefer the AWS SDK's IAM role/provider chain over static access keys. Backend credentials never belong in frontend files. Rotate secrets through the deployment environment; rotating JWT_SECRET revokes existing sessions.

The scanner example command is `["python","-m","backend.scan_client","--host","scanner","{file}"]`. The Compose scanner is internal and has no published port. Its engine requires sufficient RAM and current signatures. The pinned image feature line should be reviewed before image upgrades; pin approved image digests for a release.

```powershell
docker compose --env-file .env -f deploy/compose.yaml build
docker compose --env-file .env -f deploy/compose.yaml run --rm web python setup_accounts.py
docker compose --env-file .env -f deploy/compose.yaml up -d scanner
# Wait for the antivirus engine/signatures to be ready.
docker compose --env-file .env -f deploy/compose.yaml run --rm web python manage_backend.py verify-services --email YOUR_OWN_TEST_ADDRESS
docker compose --env-file .env -f deploy/compose.yaml up -d web maintenance proxy
```

The explicit verify-services command writes/reads/deletes a small S3 object, checks PostgreSQL, sends a benign scan and submits an operator-requested SMTP message. Only use it against your intended account, dedicated bucket and test email. SMTP acceptance is not proof of inbox delivery: confirm receipt and exercise actual signup/reset links. Successful checks record expiring readiness evidence; repeat service verification as part of operational checks. No real credentials or test email were used by the coding agent.

The example proxy has a fixed private address trusted by the application. Adjust TRUSTED_PROXY_CIDRS when deploying differently; do not trust arbitrary forwarding headers. Configure DNS, firewall, TLS certificate issuance, private database connectivity and restricted IAM policies in the hosting environment. Reconciliation additionally needs s3:ListBucket on the dedicated bucket, alongside object Get/Put/Delete permissions. Do not use a bucket shared with unrelated applications.

Office conversion remains disabled in the default deployment. To enable it, generate a separate OFFICE_WORKER_TOKEN, set OFFICE_PREVIEW_ENABLED=1 and OFFICE_PREVIEW_WORKER_URL=http://office:8081, and launch with the Compose `--profile office` option. The conversion network is internal; never expose the worker to the Internet. Docker is not installed on the inspected host, so container isolation/image startup and real LibreOffice conversion have not been runtime-verified here.

## Operations

```powershell
python manage_backend.py status
python manage_backend.py cleanup                 # dry run
python manage_backend.py cleanup --apply
python manage_backend.py reconcile               # reports only
python manage_backend.py reconcile --apply       # removes old managed orphans; use a dedicated bucket
python manage_backend.py verify-integrity
python manage_backend.py backup-system --output backups/manual-snapshot.zip
python manage_backend.py restore-system --archive backups/manual-snapshot.zip --output restored-new-directory
python manage_backend.py maintain --interval 300 --backup-dir backups
```

The maintenance loop cleans every five minutes, reports reconciliation hourly and creates a system snapshot daily. It retries deletion failures, retains only its recognized system archives according to BACKUP_RETENTION_DAYS (default seven), and reports task failures without printing secrets. Store snapshots on encrypted, access-controlled volumes and replicate them off-host. Test recovery regularly. Signing keys must be backed up through a separate secret-management process; snapshots intentionally exclude key files.

SQLite restores are verified into a new stopped-instance data directory. PostgreSQL snapshots contain a custom-format database.dump; restore that file into a NEW PostgreSQL database with pg_restore, restore the verified objects into a NEW private bucket, and validate counts/checksums before switching traffic. The CLI intentionally does not overwrite a running database or bucket. PostgreSQL dump/restore tools must match the database service. Live PostgreSQL/S3 recovery remains unverified without those services.

Legacy objects created before this change have no historical checksum baseline. verify-integrity reports them separately instead of claiming their bytes were verified against an original hash. Missing/corrupted objects are reported and are never silently deleted or repaired. New uploads and versions are checksummed automatically.

## Probes and analytics

- GET /api/health: minimal liveness, no credentials or service details.
- GET /api/ready: 200/503 readiness. Production checks configuration, database access, deletion backlog and recent service verification evidence. It intentionally stays unready when production setup is incomplete.
- GET /api/admin/diagnostics: administrator-only readiness reasons/backlog.
- GET /api/admin/analytics: administrator-only daily event counts, request status/latency aggregates and storage/user totals.
- X-Request-ID correlates responses and structured logs. Request paths are normalized; query strings, cookie values, passwords, reset/share grants and file contents are not written to request logs.

Use the hosting monitor to alert on readiness failures, 5xx/error rates, deletion backlogs, failed maintenance jobs, missing objects and backup age. A real alert destination, log collector and on-call policy require operator configuration; none was fabricated.

## Verification and limits

Run the API suite and `python tests/browser_django.py` for actual Waitress/Django browser flows, plus the existing browser suites. Hardening regressions cover signup restart, reset invalidation, CSRF/body validation, transactional failure/retry, checksums, scanner protocol, proxy spoofing, production throttling, snapshot leases and a SQLite recovery drill. Dependency snapshot/audit: requirements-lock.txt and docs/backend-dependency-audit.json.

Django deployment checks deliberately retain warnings for domain-wide HSTS/preload and SAMEORIGIN framing. Domain-wide/preload settings require ownership/control of every subdomain and are opt-in. SAMEORIGIN is required by authenticated file previews; blindly switching to DENY would break them.

The architecture retains custom SQL and authentication behind Django, rather than adding DRF/ORM without a requirement. Real cloud/email/scanner/conversion hosting, Docker images, production load, penetration testing and disaster recovery must be verified in the target environment before claiming production readiness.

Reference guidance: [Django CSRF](https://docs.djangoproject.com/en/5.2/howto/csrf/), [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [ClamAV scanning](https://docs.clamav.net/manual/Usage/Scanning.html), [ClamAV Docker setup](https://docs.clamav.net/manual/Installing/Docker.html).

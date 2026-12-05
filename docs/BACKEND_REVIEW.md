> Update: the confirmed defects and local hardening work below have now been addressed. See [BACKEND_HARDENING.md](BACKEND_HARDENING.md) for implemented controls, tests and remaining environment-dependent verification. This file preserves the original review findings.

# Backend review ? 5 December 2026

This was an inspection and isolated verification pass. No production authentication, account, file or cloud configuration was changed. Test databases and generated credentials were temporary. No SMTP email was sent; delivery was mocked for authentication probes. Credential values were not printed.

## Verified

- All 29 existing backend tests passed.
- Cross-customer download, mutation, sharing and version access returned 404; another customer's state excluded the private files.
- Django 5.2.20, psycopg 3.3.8 and boto3 1.44.18 are installed in the inspected Python environment.
- The Django WSGI adapter was exercised through a real temporary HTTP server, SQLite and local objects: unauthenticated denial, cookie login/state, folder creation, upload/download byte equality, rename, public sharing, streamed ZIP backup, cross-origin POST rejection and logout/session denial passed.
- Password hashing uses salted PBKDF2-HMAC-SHA256; JWT signature and expiry checks are combined with server-side session and account-status checks. Cookie flags include HttpOnly and SameSite=Strict; Secure is configurable for HTTPS.
- Narrow client-source pattern checks found no AWS access-key, OpenAI-style secret or private-key matches. This is not a comprehensive secret audit.

## Confirmed defects to fix first

1. **Restart after signup:** `start.py:34` exits unless the total user count equals two. After a third email-verified account was created in a temporary database, startup exited with code 1 and asked to run account setup. Validate required roles/accounts instead of rejecting additional customers. Update setup assumptions and add a restart-after-signup regression test.
2. **Outstanding reset links survive a password change:** a reset link issued before an authenticated password change was subsequently accepted (HTTP 200) and changed the password again. Clear outstanding password-reset tokens after every credential-changing operation. The recovery-code path also lacks that cleanup on inspection. Add tests for change, recovery, suspension and reset-token invalidation policy.
3. **Django malformed request handling:** an invalid Content-Length header returned HTTP 500 through actual WSGI HTTP. The adapter directly calls int() without validation. Reject malformed/negative lengths as 400, oversized requests as 413, and consistently return JSON for API errors.

## Django integration and deployment gaps

- Django is a thin HTTP adapter over the custom SQL/authentication service, not a Django ORM/auth/DRF implementation: INSTALLED_APPS is empty and the configured default database is a dummy backend. That is an architectural choice, not proof that the local business logic fails. ORM models, migrations, serializers, Django admin or OpenAPI need additional work only if those are project requirements.
- `manage.py check --deploy` under temporary valid settings reported missing Django CSRF middleware, HSTS and HTTPS redirection. The custom same-origin guard rejected a cross-origin POST in testing, but framework CSRF protection is disabled and the view is csrf_exempt. Define and test a production CSRF policy and trusted reverse-proxy/HTTPS settings.
- The fourth deployment warning concerns SAMEORIGIN framing. Same-origin frames are intentionally used for file previews; do not switch blindly to DENY without checking previews.
- The local server implements /api/live; Django WSGI returns 404 there. Production live updates require an ASGI/WebSocket adapter or an explicit polling-only deployment.
- The Django SECRET_KEY currently reuses JWT_SECRET. Production configuration should distinguish framework and token-signing secrets, enforce secure cookies on HTTPS, and document rotation and storage.
- Runtime Django HTTP verification was completed in this review; earlier documentation describing that adapter as entirely untested is now superseded for the SQLite/local happy paths. PostgreSQL/S3 behavior is still unverified.

## Keys and external configuration

The inspection shell had no DATABASE_URL, AWS bucket/profile/region variables, SMTP variables, PUBLIC_BASE_URL, JWT_SECRET, SECURE_COOKIE or explicit Django host list set. Defaults therefore select SQLite/local storage; local development can generate its signing secret in data/jwt.key. This shell observation does not establish whether a separately launched process or a standard AWS credential provider has configuration.

Required production configuration:

- A stable server-side JWT signing secret and separate Django secret; neither belongs in frontend files.
- PostgreSQL connection URL, restricted database account, connection/backup policy.
- Private S3 bucket, region and restricted IAM role or standard credential-provider setup. Do not place AWS keys in the frontend.
- SMTP host, sender, credentials/TLS as needed, and a public HTTPS base URL. Test actual signup verification and reset email delivery without mocking.
- Public host/proxy/HTTPS configuration and secure-cookie enforcement.

An extra generic API key is not required for the application's own browser login APIs; those already use authenticated sessions. Service credentials and JWT signing keys serve different purposes.

## Remaining reliability/security work

- Database commits and object-store writes/deletes are not one transaction. Add reconciliation/recovery for orphaned objects and metadata referring to deleted objects; test storage and commit failures.
- The service serializes mutations with an application lock and PostgreSQL advisory lock. Load-test concurrent users; move expensive work to bounded workers where necessary. Do not claim production scalability from the small local tests.
- Add content validation/quarantine/scanning appropriate for untrusted uploads. Office conversion has temporary files, timeout and a reduced environment, but lacks a verified resource-limited isolation boundary and concurrency controls.
- Add scheduled cleanup of expired sessions, pending signups, reset tokens, share grants, abandoned upload staging and orphaned objects. Current cleanup is partial/lazy.
- Strengthen rate controls for expensive endpoints and distributed/account attacks, and configure trusted client-IP handling behind a proxy. Existing login/reset/recovery/share limits are useful but are not comprehensive service-wide abuse protection.
- MFA, a dependency/security audit, automated backup/restore drills, health/readiness endpoints and production monitoring remain outside the existing checks.

## Analytics and audit

Current events, notifications, counts and storage totals are real. They are not a complete analytics or security-monitoring service. Define retention, failed-login/admin-change audit coverage, public-share access/download logging, request IDs, structured error logs, metrics and alerting. The local HTTP adapter intentionally suppresses ordinary request logs; privacy-conscious observability must be added separately.

## Suggested order

Fix reset-token invalidation and startup-after-signup; fix Django request validation and add adapter regression tests. Then establish production secrets/HTTPS/CSRF and the live-update deployment path. Next verify actual SMTP, PostgreSQL and S3, add storage reconciliation and cleanup, and finish isolation, monitoring and load/failure testing.

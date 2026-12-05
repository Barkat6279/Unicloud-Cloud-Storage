# Verification record

## Latest backend verification

- `python -m unittest discover -s tests` — all 41 backend tests passed, including a regression for local account verification without SMTP.
- `python tests/browser_django.py` — passed against a real local Waitress/Django server, including CSRF rejection, cookie login, upload/download, backup/import, logout, request IDs, and the documented polling fallback.
- `python tests/browser_features.py` — passed the local HTTP feature flows, including signup/reset, WebSocket refresh, uploads/retries, file actions, backup/restore, sharing, and recovery.
- `python -m pip_audit -r requirements-lock.txt` — no known vulnerabilities found in the pinned dependencies.
- `manage_backend.py status` reported ready with local SQLite/disk defaults; this is a local-mode check, not production-service verification.
- Django `check --deploy` ran with test-only production settings. It reported three deliberate warnings: HSTS subdomains and preload are disabled until every affected hostname is confirmed HTTPS-only, and `X-Frame-Options` remains `SAMEORIGIN` for same-origin document previews. These warnings should be revisited for the final deployment domain and preview architecture.
- The running `python start.py` app was tested in Chromium after restart: local signup returned a clickable verification link; login was rejected before verification; following the link activated the account; login opened the customer dashboard; re-registering the verified email returned 409. The test used two temporary accounts, which were removed afterward without touching existing user files or accounts.
- The screenshot error was caused by the old Python server process still running backend modules imported before the local SMTP fallback was added. Static assets came from disk and were current, but backend code remained cached until that process was restarted.

The browser and API acceptance flows use temporary accounts and storage; saved user files were not used.

## Frontend verification record

- The frontend test report recorded 29 API tests at that time, feature/keyboard/error and isolated customer/admin browser suites, and successful Chromium/Firefox/WebKit checks. Firefox initially crashed in a sandbox probe; the rerun outside the sandbox passed all three engines.
- Visual capture recorded 117 states across desktop, tablet and phone, with no page-level overflow, unnamed controls in the reviewed route matrix, or page JavaScript errors.
- Frontend syntax check and build passed, with a non-blocking outdated Browserslist data warning.
- These checks are useful evidence, not exhaustive cross-browser certification or manual screen-reader testing.

## Current checks

- API suite: `python -m unittest discover -s tests` — 41 tests passed. Coverage includes authentication/roles, quotas, cookies/origin checks, account isolation, password reset invalidation, local signup verification, storage rollback/deletion recovery, checksums, scanner behavior, maintenance, snapshot races, backups and Django request validation.
- Real HTTP browser suite: `python tests/browser_features.py` — passed signup and reset flows, WebSocket-driven notification refresh, uploads/retry/folder selection, grid and file actions, replacement/version restore, sharing, notifications, ZIP backup/restore and recovery-code flows. The Office-preview UI success/error/retry paths are exercised with mocked preview responses.
- Isolated customer/admin suite: `python tests/browser_isolated.py` — passed profile/settings, upload and file actions, sharing, trash/restore, admin quota/account controls, metadata table behavior, navigation, mobile width and JavaScript-error checks. Storage page actions were checked, including per-customer quota editing and ensuring admin metadata tables expose no file-selection or content-action controls.
- Keyboard/responsive/error suite: `python tests/browser_accessibility.py` — passed signup/reset widths, startup and connection retry, failed login, mobile notifications/drawer focus, skip navigation, menu keyboard behavior, dialog focus and retained values, corrupt-preview feedback, and customer storage actions (backup download, Trash navigation, selecting files, and cancelling a bulk-trash confirmation).
- Browser matrix: `python tests/browser_matrix.py` — Chromium, Firefox and WebKit passed the selected sign-in, signup, live connection, responsive-width and drive flows. Axe checks passed for sign-in, signup, notifications, mobile navigation and preview dialog in each engine.
- Visual review: `python tests/visual_review.py` — 117 states across desktop, tablet and phone sizes; no page-level horizontal overflow, unnamed controls in the reviewed matrix, or page JavaScript errors.
- Frontend: `npm.cmd run check` and `npm.cmd run build` passed. The build emitted a non-blocking warning that Browserslist's `caniuse-lite` data is outdated.

## Practical limits

Browser and API tests use temporary SQLite/local storage and generated credentials. PostgreSQL/S3, SMTP delivery, the scanner service/signature database, Docker deployment, a production hosting environment, and actual Office document conversion have not been verified. The local HTTP adapter has an authenticated WebSocket endpoint; Django WSGI intentionally advertises polling and does not implement `/api/live`. Production live push needs a separately configured and verified ASGI/WebSocket service.

Restart `python start.py` after updating backend source files. Static frontend files are served from disk, but the Python server keeps its already-imported backend code in memory; leaving an old process running can create a frontend/backend version mismatch.

Office preview API conversion tests mock LibreOffice, and browser preview success is supplied by a mocked response. LibreOffice is not installed/verified here, so actual document conversion remains unverified. Conversion is disabled by default; configure `OFFICE_PREVIEW_ENABLED=1` and `LIBREOFFICE_PATH` (or install `soffice` on `PATH`). Public use requires an isolated, resource-limited conversion worker and security review.

The browser matrix covers three engines and selected axe-audited states; it is not exhaustive cross-browser certification or manual screen-reader testing. Media/PDF rendering varies by browser. Production load/concurrency, alert delivery, and disaster-recovery execution remain unverified.

## Reproduction

From the project root:

```powershell
python -m unittest discover -s tests
python tests/browser_features.py
python tests/browser_isolated.py
python tests/browser_accessibility.py
python tests/browser_matrix.py
python tests/visual_review.py
Set-Location frontend
npm.cmd run check
npm.cmd run build
```

Install the Python browser dependencies from `requirements-dev.txt` and the Playwright Chromium, Firefox and WebKit browser binaries before running browser suites. Set `CHROMIUM_PATH` to use an existing compatible Chromium executable.

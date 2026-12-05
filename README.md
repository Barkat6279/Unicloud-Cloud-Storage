# Unicloud — Cloud Storage Management System

A reference-led React frontend with a real local Python API, persistent accounts, file bytes and metadata. The interface is reconstructed from `docs/design-reference.webp`. It is not a measured pixel-perfect reproduction; sample invoices, avatars and storage totals from the screenshot are deliberately not shipped as application data.

## Start here (Windows, VS Code)

1. Extract the ZIP. Open the **Unicloud_Project** folder itself in VS Code. You should see `start.py`, `setup_accounts.py`, `frontend`, and `backend` at its root.
2. Stop an older project server with Ctrl+C if it is using port 5173.
3. Check Python: `python --version` (or `py --version`). Use Python 3.10+.
4. In the project root run `python setup_accounts.py`. Enter two distinct passwords of at least 12 characters, or press Enter at each prompt to generate strong passwords. Password input is hidden while typing. Save the printed credentials privately. No credentials or account database are included in the ZIP. Running setup again does not overwrite existing passwords.
5. Run `python start.py` and open http://127.0.0.1:5173/. If using `py` instead of `python`, use it for both commands. Keep the terminal running.

There is no npm installation needed for this initial launch. There is no Vite/Rollup native binary, avoiding the previous Windows Application Control problem. Do not open `frontend/index.html` directly: the frontend requires the API server. If port 5173 is busy, stop the other server or use `$env:PORT='5174'` before starting, then open that port.

## Two initial provisioned accounts

| Role | Email | Password |
| --- | --- | --- |
| Administrator | admin@unicloud.local | Created/generated in setup |
| Customer | customer@unicloud.local | Created/generated in setup |

Choose the corresponding login tab. The server validates the password and actual database role, not the selected tab alone. Customers can also sign up, but must verify their email before signing in. There is no demo-login button or bypass. Password hashes use PBKDF2-HMAC-SHA256 with per-account salt. Sessions use signed expiring JWTs in HttpOnly SameSite cookies with server-side revocation. Changing a password revokes existing sessions. No real passwords are stored in browser localStorage.

For local development, signup works without SMTP: requests from the local machine receive a one-time verification link in the browser, and the account remains inactive until that link is used. This local fallback is disabled in production and for non-local clients. Production email verification and password-reset links require SMTP. Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, optional `SMTP_USERNAME` / `SMTP_PASSWORD`, `SMTP_FROM_NAME=Unicloud`, and `PUBLIC_BASE_URL` before offering those production flows. Set `PUBLIC_BASE_URL` to `http://127.0.0.1:5173` for localhost development and to the public HTTPS address when deployed. TLS is enabled by default (STARTTLS on port 587); use `SMTP_USE_SSL=1` for implicit TLS providers. Keep credentials out of source control.

## What is real in local mode

- Customer uploads original bytes (20 MB/file limit), downloads them, creates folders/subfolders, searches, filters, sorts, renames, moves, copies files and complete folder trees, pins folders, trashes, restores and permanently deletes items.
- Local metadata persists in SQLite; original file bytes persist in the private `data/objects` directory. Trash counts toward storage until permanent deletion. No fake quota values or sample files are created.
- Expiring, revocable downloadable links are stored on the server. Localhost links are not accessible on another computer; public HTTPS hosting is needed for cross-device sharing.
- Admin reviews actual user/file metadata, usage and event history, adjusts customer quota, suspends/reactivates the customer, revokes sharing links. Admin cannot download private customer files.
- Changes refresh after successful operations. The local HTTP server provides authenticated, same-origin WebSocket change signals; the browser reloads current data through the API and retains 12-second polling as a fallback. The Django WSGI adapter does not expose the WebSocket endpoint, so production live push needs a separately configured ASGI/WebSocket service.
- Image, PDF, text and browser-compatible audio/video previews, with a download fallback for unsupported formats. Word, Excel and PowerPoint previews use server-side LibreOffice conversion. The local `python start.py` launcher detects LibreOffice and enables previews automatically; set `OFFICE_PREVIEW_ENABLED=0` to disable or configure `LIBREOFFICE_PATH` when it is installed outside the standard location. Direct Django deployments must configure `OFFICE_PREVIEW_ENABLED=1` and LibreOffice themselves. PDF and multimedia playback still depend on browser support.

## Project map / implementation order

```text
Unicloud_Project/
  frontend/
    index.html            HTML entry
    app.js                React components, API client, routes and UI events
    style.css             Reference-matched CSS, responsive layout and motion
    utilities.css         Compiled Tailwind utilities
    tailwind.input.css    Tailwind source
    tailwind.config.cjs   Tailwind settings for optional build
    package.json          Modern React/Tailwind dependency configuration
    build.cjs             Optional browser bundle refresh (no native bundler)
    assets/               Logo and locally authored SVG illustration
    vendor/               Offline React runtime and license
  backend/
    core.py               Accounts, JWT, DB, file actions, quotas, sharing, audit
    local_server.py       Dependency-free local HTTP adapter
    http_utils.py         Same-origin, cookie and static-file helpers
    django_settings.py    Django configuration
    django_urls.py        Django HTTP adapter to the same service
    check_services.py     Explicit PostgreSQL and S3 live connection check
  tests/                  Backend and isolated React browser tests
  docs/                   Design reference, screenshots, setup and test reports
  setup_accounts.py       First-run account provisioning
  start.py                Local server entry
  manage.py               Django entry point
  requirements.txt        Django, psycopg and boto3 dependencies
  data/                   Generated at runtime; not included in the ZIP
```

1. Run and inspect the frontend with the local API.
2. Verify login, upload/download, sharing, admin restrictions and UI using the local database.
3. Install/configure PostgreSQL and AWS S3; set environment variables and run the service check.
4. Install Django dependencies, create the two accounts in PostgreSQL, run the Django server with S3 enabled, repeat all tests.
5. Harden and deploy (HTTPS, production server, secrets manager, private bucket, backups, rate limits, file validation/scanning, monitoring).

See `docs/CLOUD_SETUP.md` for Windows commands and `docs/TEST_REPORT.md` for the actual verification record. Do not migrate real files simply by switching environment variables: local data and PostgreSQL/S3 data are separate; a migration must preserve IDs and object mapping.

## Frontend runtime and repeatable build

The bundled browser runtime is React and ReactDOM **18.3.1**. Tailwind **3.4.17** generates the CSS utilities. `frontend/package-lock.json` pins the installed dependency tree. Initial launch still needs no npm installation.

To reproduce the bundled assets from `frontend`:

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run build
npm.cmd run check
```

## Customer features

- **Selection:** list and grid checkboxes expose Share, Archive, Copy, Move and Trash actions; Trash supports bulk restore and permanent deletion.
- **Storage management:** customers can browse their drive, review Trash, download a backup, and select large files for sharing, archiving, copying, moving or trashing. The view separates non-trash file rows from Trash while the quota total still includes Trash and saved versions. Administrators see per-account usage and quota controls plus read-only file metadata; private customer file contents are not exposed.
- **Archive:** descendants inherit archived status, including new uploads, folders, copies and moved items. Unarchiving an individual item moves it to its nearest active ancestor; conflicts require renaming first.
- **Settings:** separate Storage, Activity tracking, Backup, Security and Manage profile sections; the avatar opens an account dropdown.
- **Accounts and recovery:** New customers verify email before activation. Forgot password sends a single-use, one-hour reset link; changing the password revokes all sessions and recovery codes. A saved recovery code remains available as an alternative. Verification and reset email delivery require SMTP configuration. If no email or recovery code is available, the trusted computer owner can run `python recover_account.py` in the project root and enter the account email to issue a code locally. Access to that command must be restricted like access to the database. Regenerating a code invalidates the old one.
- **Uploads:** sequential 1 MB chunks, automatic retry, Retry / resume for paused/failed files, and an Upload folder picker preserving relative folder paths. Upload identifiers persist in browser localStorage; after a page reload, select the same unchanged file/folder again to resume. File bytes and credentials are not stored there. Pending uploads expire after 24 hours; at most ten may be paused, and their reserved sizes must fit available storage. Files remain limited to **20 MB each**.
- **Replacement and versions:** uploading a duplicate asks for replacement confirmation. Replace file also appears in the action menu. Earlier versions are retained under Version history, where they can be restored or permanently deleted. Versions count toward storage; permanent file deletion removes its history. Restoring a version preserves the current version.
- **Restore backup:** import a ZIP up to 20 MB into a newly created folder without overwriting existing files. Maximum 2,000 entries; expanded files must fit quota and each file must meet the 20 MB limit. Unsafe paths, symlinks, duplicate paths, encrypted and invalid ZIPs are rejected. Backups contain current files and folders, not account settings, permissions or version history.
- **Sharing:** files and folders support expiring, revocable links, optional passwords (8+ characters), and optional invitations to an existing active account. Invited viewers must sign in with that account and reopen the link. An explicitly invited administrator can access that share, while private file APIs remain blocked. Preview-only links permit supported image, PDF, text, audio and video formats and deny the download endpoint. Viewers can still capture visible content; this is not copy protection. Shared folder pages list their files. Localhost links still work only on the hosting computer.
- **Notifications:** the bell opens an in-app inbox with unread counts and individual/all read actions. File and account events create records. The local server's authenticated WebSocket signals prompt a refresh; 12-second polling remains the fallback. Email and browser-push delivery are not implemented. Django WSGI has no WebSocket endpoint.
- **Office previews:** Word, Excel and PowerPoint files can be converted to PDF for an in-app preview when LibreOffice is installed. The local launcher detects the standard Windows installation or a `soffice` executable on `PATH` and enables previews automatically; `OFFICE_PREVIEW_ENABLED=0` disables them. Direct Django deployments require explicit server configuration. Conversion failures show a retry/download path. Treat document conversion as untrusted-file processing and isolate/harden the converter before public deployment.

## Tests

The local application uses Python's standard library. Browser tests use the separately listed development dependency:

```powershell
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m unittest discover -s tests -p "test_*.py"
python tests/browser_features.py
python tests/browser_isolated.py
python tests/browser_accessibility.py
python tests/browser_matrix.py
python tests/visual_review.py
```

Browser suites and API tests use temporary databases and generated credentials, not your saved files. `browser_features.py` exercises the application through a real local HTTP server and browser cookies. `browser_isolated.py` also checks customer/admin flows using its test bridge and writes screenshots into `docs`. `browser_matrix.py` smoke-tests Chromium, Firefox and WebKit and runs axe checks on selected sign-in, signup, notification, navigation and preview states; it is not a full browser compatibility or screen-reader certification. Install the Playwright browser binaries with `python -m playwright install chromium firefox webkit`. Set `CHROMIUM_PATH` to use a compatible existing Chromium executable.

## Large backup downloads

Customer Settings > Backup downloads a ZIP of active and archived files, excluding Trash. The server prepares it in a temporary disk file using 256 KB copy buffers, outside the database transaction and application lock. The browser handles the download directly. Temporary files close on completion, failure, or client disconnect. Allow sufficient temporary disk space. A file removed during preparation can cause the backup to fail; retry after file changes finish.

## Resilience and accessible navigation

Connection failures keep your current page and show Retry connection. Failed form submissions preserve entered values. Initial connection failures have a separate retry screen. File previews that cannot load show a download fallback. Bulk updates keep failed items selected for retry.

Keyboard users can skip to main content, use arrow keys/Home/End in action and profile menus, press Escape to close overlays, and navigate dialogs and the mobile drawer without focus escaping behind them. Page navigation moves focus to the heading. Phone tables keep file actions visible; File details exposes size, owner and dates. Small-screen notification controls remain visible. Reduced-motion preferences are respected.

The visual review captures desktop, tablet, phone, public-link and dialog states. See `docs/TEST_REPORT.md` for coverage and limitations.

## Hardened backend and production operations

The startup-after-signup and stale-reset-token bugs are fixed. Django now enforces CSRF, uses independent signing secrets and advertises polling instead of an unavailable WSGI WebSocket endpoint. Added transactional object cleanup/deletion retries, checksums, system backup/restore, maintenance commands, health/readiness, request IDs, redacted audit metrics, production throttling, scanner integration and an isolated Office worker deployment.

See [Backend hardening and deployment](docs/BACKEND_HARDENING.md). Production configuration is in `.env.example`; do not commit real `.env` values. Runtime versions are captured in `requirements-lock.txt`, and the dependency audit is recorded in `docs/backend-dependency-audit.json`. Install the locked runtime with `python -m pip install -r requirements-lock.txt`. New regression commands:

```powershell
python -m unittest discover -s tests
python tests/browser_django.py
```

Cloud/SMTP/Docker integration and production load must be verified in the target environment. The local frontend does not require those services to keep working.

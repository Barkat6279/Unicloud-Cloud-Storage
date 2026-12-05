"""Real HTTP browser acceptance tests; uses a temporary isolated database."""

import io, os, re, sys, tempfile, threading, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["UNICLOUD_DATA"] = tempfile.mkdtemp()
os.environ["DB_MODE"] = "sqlite"
os.environ["STORAGE_MODE"] = "local"
os.environ.pop("SECURE_COOKIE", None)
from backend import core, features
from backend.local_server import Handler, ThreadingHTTPServer

os.environ.update({"SMTP_HOST":"smtp.example.test","SMTP_FROM_EMAIL":"no-reply@example.test","PUBLIC_BASE_URL":"http://127.0.0.1:5173"})
sent_mail = []
features.send_auth_email = lambda recipient, subject, message, settings=None: sent_mail.append((recipient, subject, message))
core.initialize()
core.seed_accounts("Admin-Unique-12345", "Customer-Unique-12345")
server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = "http://127.0.0.1:" + str(server.server_port)
try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None, headless=True
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900}, accept_downloads=True
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(8000)
        page.goto(base)
        assert page.evaluate("React.version") == "18.3.1"
        page.get_by_role("button", name="Create an account", exact=True).click()
        page.locator("input[name=name]").fill("Browser Signup")
        page.locator("input[name=email]").fill("browser-signup@example.test")
        page.locator("input[name=password]").fill("Browser-Signup-Password-12345")
        page.locator("input[name=confirmPassword]").fill("Browser-Signup-Password-12345")
        page.get_by_role("button", name="Create account", exact=True).click()
        page.get_by_text("Check your email for a verification link.", exact=False).wait_for()
        verify_token = re.search(r"\?verify=([A-Za-z0-9_-]+)", sent_mail[-1][2]).group(1)
        page.goto(base + "/?verify=" + verify_token)
        page.get_by_text("Email verified. You can now sign in.", exact=True).wait_for()
        page.get_by_role("button", name="Forgot password?", exact=True).click()
        page.locator("input[name=email]").fill("browser-signup@example.test")
        page.get_by_role("button", name="Send reset link", exact=True).click()
        page.get_by_text("If an active account matches that email", exact=False).wait_for()
        reset_token = re.search(r"\?reset=([A-Za-z0-9_-]+)", sent_mail[-1][2]).group(1)
        page.goto(base + "/?reset=" + reset_token)
        page.get_by_role("heading", name="Choose a new password").wait_for()
        page.locator("input[name=password]").fill("Browser-Reset-Password-54321")
        page.locator("input[name=confirmPassword]").fill("Browser-Reset-Password-54321")
        page.get_by_role("button", name="Reset password", exact=True).click()
        page.get_by_text("Password reset. Sign in with your new password.", exact=True).wait_for()
        page.locator("input[name=email]").fill("browser-signup@example.test")
        page.locator("input[name=password]").fill("Browser-Reset-Password-54321")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.get_by_role("heading", name="Welcome back, Browser Signup").wait_for()
        page.get_by_role("button", name="Sign out", exact=True).click()
        print("Email-verified browser signup, email reset and new-password login passed", flush=True)
        smtp_values = {key: os.environ.pop(key, None) for key in ("SMTP_HOST", "SMTP_FROM_EMAIL", "SMTP_USERNAME", "SMTP_PASSWORD")}
        try:
            page.get_by_role("button", name="Create an account", exact=True).click()
            page.locator("input[name=name]").fill("Local Link Signup")
            page.locator("input[name=email]").fill("local-link-signup@example.test")
            page.locator("input[name=password]").fill("Local-Link-Signup-Password-12345")
            page.locator("input[name=confirmPassword]").fill("Local-Link-Signup-Password-12345")
            page.get_by_role("button", name="Create account", exact=True).click()
            page.get_by_text("Account created. Use the local verification link to activate it.", exact=True).wait_for()
            page.get_by_role("link", name="Verify local account", exact=True).click()
            page.get_by_text("Email verified. You can now sign in.", exact=True).wait_for()
            print("Local signup verification link works without SMTP", flush=True)
        finally:
            for key, value in smtp_values.items():
                if value is not None:
                    os.environ[key] = value
        page.locator("input[name=email]").fill("customer@unicloud.local")
        page.locator("input[name=password]").fill("Customer-Unique-12345")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.get_by_role("heading", name="Welcome back, Customer").wait_for()
        page.get_by_role("button", name="My Drive", exact=True).click()
        page.get_by_role("status").filter(has_text="Live updates connected.").wait_for()
        response = page.request.post(
            base + "/api/folder",
            data={"name":"Remote live notification"},
            headers={"Content-Type":"application/json"},
        )
        assert response.status == 201
        page.get_by_role("button", name="Notifications", exact=True).click()
        page.get_by_text("Created folder: Remote live notification", exact=True).wait_for(timeout=5000)
        page.get_by_role("button", name="My Drive", exact=True).click()
        print("Authenticated WebSocket updates refreshed the notification inbox", flush=True)
        page.route("**/api/uploads/chunk?*", lambda route: route.abort())
        page.locator("#file-upload").set_input_files(
            {"name": "retry.txt", "mimeType": "text/plain", "buffer": b"Retry content"}
        )
        page.get_by_role("button", name="Retry / resume", exact=True).wait_for()
        page.locator(".toast.toast-error").wait_for()
        assert "not saved" in page.locator(".toast").inner_text()
        page.unroute("**/api/uploads/chunk?*")
        page.get_by_role("button", name="Retry / resume", exact=True).click()
        page.get_by_text("Saved", exact=True).wait_for()
        page.get_by_role("button", name="Close uploads", exact=True).click()
        folder = Path(tempfile.mkdtemp()) / "Uploaded folder"
        (folder / "Nested").mkdir(parents=True)
        (folder / "Nested" / "folder.txt").write_text("Folder upload content")
        page.locator("#folder-upload").set_input_files(str(folder))
        page.get_by_text("Saved", exact=True).wait_for()
        page.get_by_role("button", name="Close uploads", exact=True).click()
        print("Failed upload retry/resume and folder picker passed", flush=True)
        page.route(
            re.compile(r".*/api/items/[^/]+/preview\?format=pdf$"),
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body='{"error":"LibreOffice preview is unavailable."}',
            ),
        )
        page.locator("#file-upload").set_input_files(
            {
                "name":"private-preview.docx",
                "mimeType":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "buffer":b"Private Office test document",
            }
        )
        page.get_by_text("Upload queue finished. Review each file status.", exact=True).wait_for()
        page.get_by_role("button", name="Close uploads").click()
        page.get_by_role("button", name="Actions for private-preview.docx", exact=True).click()
        page.get_by_role("menuitem", name="Preview", exact=True).click()
        page.get_by_text("LibreOffice preview is unavailable.", exact=True).wait_for()
        page.unroute(re.compile(r".*/api/items/[^/]+/preview\?format=pdf$"))
        page.route(
            re.compile(r".*/api/items/[^/]+/preview\?format=pdf$"),
            lambda route: route.fulfill(
                status=200,
                headers={"Content-Type":"application/pdf"},
                body=b"%PDF-1.4\n% Office preview test",
            ),
        )
        page.get_by_role("button", name="Retry preview", exact=True).click()
        page.locator('iframe[title="private-preview.docx PDF preview"]').wait_for()
        page.get_by_role("button", name="Close dialog", exact=True).click()
        page.unroute(re.compile(r".*/api/items/[^/]+/preview\?format=pdf$"))
        print("Office PDF preview loading, accessible frame, retry and failure state passed", flush=True)
        page.locator("#file-upload").set_input_files(
            {
                "name": "browser.txt",
                "mimeType": "text/plain",
                "buffer": b"Original version",
            }
        )
        page.get_by_text(
            "Upload queue finished. Review each file status.", exact=True
        ).wait_for()
        page.get_by_role("button", name="Close uploads").click()
        page.get_by_role("button", name="Grid view", exact=True).click()
        page.get_by_role("checkbox", name="Select browser.txt", exact=True).check()
        page.get_by_role("button", name="Share file", exact=True).wait_for()
        page.get_by_role("checkbox", name="Select browser.txt", exact=True).uncheck()
        print("React 18, real HTTP upload and grid selection passed", flush=True)
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="File details", exact=True).click()
        page.get_by_role("dialog").get_by_text("Size:", exact=False).wait_for()
        page.get_by_role("button", name="Close dialog", exact=True).click()
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Preview", exact=True).click()
        with page.expect_download() as pending:
            page.get_by_role("dialog").get_by_role(
                "button", name="Download", exact=True
            ).click()
        assert Path(pending.value.path()).read_bytes() == b"Original version"
        page.get_by_role("button", name="Close dialog", exact=True).click()
        with page.expect_download() as pending:
            page.get_by_role(
                "button", name="Actions for browser.txt", exact=True
            ).click()
            page.get_by_role("menuitem", name="Download", exact=True).click()
        assert Path(pending.value.path()).read_bytes() == b"Original version"
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Make a copy", exact=True).click()
        page.get_by_role("textbox", name="Name", exact=True).fill(
            "Button audit copy.txt"
        )
        page.get_by_role("button", name="Save", exact=True).click()
        page.get_by_role(
            "button", name="Actions for Button audit copy.txt", exact=True
        ).wait_for()
        page.get_by_role("button", name="New Folder", exact=True).click()
        page.get_by_role("textbox", name="Name", exact=True).fill(
            "Button audit destination"
        )
        page.get_by_role("button", name="Create folder", exact=True).click()
        page.get_by_text("Folder created", exact=True).wait_for()
        page.get_by_role(
            "button", name="Button audit destination", exact=True
        ).wait_for()
        folder_id = next(
            item["id"]
            for item in page.request.get(base + "/api/state").json()["items"]
            if item["name"] == "Button audit destination"
        )
        page.get_by_role(
            "button", name="Actions for Button audit destination", exact=True
        ).click()
        page.get_by_role("menuitem", name="Pin", exact=True).click()
        page.get_by_text("Pinned status updated", exact=True).wait_for()
        pinned = page.locator(".pinned").get_by_role(
            "button", name="Button audit destination", exact=False
        )
        pinned.wait_for()
        page.get_by_role(
            "button", name="Actions for Button audit destination", exact=True
        ).click()
        page.get_by_role("menuitem", name="Unpin", exact=True).click()
        page.get_by_text("Pinned status updated", exact=True).wait_for()
        pinned.wait_for(state="detached")
        page.get_by_role("combobox", name="File type", exact=True).select_option(
            "image"
        )
        assert (
            page.get_by_role(
                "button", name="Actions for browser.txt", exact=True
            ).count()
            == 0
        )
        page.get_by_role("combobox", name="File type", exact=True).select_option("all")
        page.get_by_role("combobox", name="Modified date", exact=True).select_option(
            "7"
        )
        page.get_by_role("combobox", name="Sort by", exact=True).select_option("size")
        page.get_by_role("button", name="List view", exact=True).click()
        page.locator(".files-table").wait_for()
        page.get_by_role("button", name="Grid view", exact=True).click()
        page.get_by_role("textbox", name="Search files and folders", exact=True).fill(
            "browser.txt"
        )
        page.get_by_role(
            "button", name="Actions for browser.txt", exact=True
        ).wait_for()
        page.get_by_role("button", name="Clear search", exact=True).click()
        page.get_by_role("checkbox", name="Select browser.txt", exact=True).check()
        page.get_by_role(
            "checkbox", name="Select Button audit destination", exact=True
        ).check()
        page.get_by_role("button", name="Copy selected", exact=True).click()
        page.get_by_text("Selected items updated", exact=True).wait_for()
        copied_selected = page.request.get(base + "/api/state").json()["items"]
        assert any(item["name"] == "Copy of browser.txt" for item in copied_selected)
        assert any(
            item["name"] == "Copy of Button audit destination"
            and item["kind"] == "folder"
            for item in copied_selected
        )
        page.get_by_role(
            "button", name="Actions for Button audit copy.txt", exact=True
        ).wait_for()
        page.get_by_role(
            "checkbox", name="Select Button audit copy.txt", exact=True
        ).check()
        page.get_by_role("button", name="Move selected", exact=True).click()
        page.get_by_role("combobox", name="Destination", exact=True).select_option(
            folder_id
        )
        page.get_by_role("dialog").get_by_role(
            "button", name="Move selected", exact=True
        ).click()
        page.get_by_text("Selected items updated", exact=True).wait_for()
        moved = next(
            item
            for item in page.request.get(base + "/api/state").json()["items"]
            if item["name"] == "Button audit copy.txt"
        )
        assert moved["parent"] == folder_id
        page.get_by_role(
            "button", name="Actions for Button audit destination", exact=True
        ).click()
        page.get_by_role("menuitem", name="Make a copy", exact=True).click()
        page.get_by_role("textbox", name="Name", exact=True).fill(
            "Copied destination tree"
        )
        page.get_by_role("button", name="Save", exact=True).click()
        page.get_by_text("Item copied", exact=True).wait_for()
        copied_tree = page.request.get(base + "/api/state").json()["items"]
        copied_folder = next(
            item for item in copied_tree if item["name"] == "Copied destination tree"
        )
        copied_child = next(
            item
            for item in copied_tree
            if item["name"] == "Button audit copy.txt"
            and item["parent"] == copied_folder["id"]
        )
        assert (
            page.request.get(base + "/api/items/" + copied_child["id"] + "/download").body()
            == b"Original version"
        )
        page.get_by_role("button", name="Button audit destination", exact=True).click()
        page.get_by_role(
            "checkbox", name="Select Button audit copy.txt", exact=True
        ).check()
        page.get_by_role("button", name="Trash 1", exact=True).click()
        page.get_by_role("button", name="Move to trash", exact=True).click()
        page.get_by_text("Selected items updated", exact=True).wait_for()
        page.get_by_role("button", name="Trash", exact=True).click()
        page.get_by_role(
            "checkbox", name="Select Button audit copy.txt", exact=True
        ).check()
        page.get_by_role("button", name="Restore selected", exact=True).click()
        page.get_by_text("Selected items updated", exact=True).wait_for()
        assert not any(
            item["name"] == "Button audit copy.txt" and item["trash"]
            for item in page.request.get(base + "/api/state").json()["items"]
        )
        page.get_by_role("button", name="My Drive", exact=True).click()
        page.get_by_role(
            "button", name="Actions for Copy of browser.txt", exact=True
        ).click()
        page.get_by_role("menuitem", name="Move to trash", exact=True).click()
        page.get_by_role("button", name="Move to trash", exact=True).click()
        page.get_by_text("Moved to trash", exact=True).wait_for()
        page.get_by_role("button", name="Trash", exact=True).click()
        page.get_by_role(
            "checkbox", name="Select Copy of browser.txt", exact=True
        ).check()
        page.get_by_role("button", name="Delete selected", exact=True).click()
        page.get_by_role("button", name="Delete permanently", exact=True).click()
        page.get_by_text("Selected items updated", exact=True).wait_for()
        assert not any(
            item["name"] == "Copy of browser.txt"
            for item in page.request.get(base + "/api/state").json()["items"]
        )
        page.get_by_role("button", name="My Drive", exact=True).click()
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Archive", exact=True).click()
        page.get_by_text("Item archived", exact=True).wait_for()
        page.get_by_role("button", name="Archived files", exact=True).click()
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Unarchive", exact=True).click()
        page.get_by_text("Item unarchived", exact=True).wait_for()
        page.get_by_role("button", name="Back to My Drive", exact=True).click()
        print(
            "File details, preview/download, copy, move and archive menu actions passed",
            flush=True,
        )
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Replace file", exact=False).click()
        page.locator("#file-upload").set_input_files(
            {
                "name": "browser.txt",
                "mimeType": "text/plain",
                "buffer": b"Replacement version",
            }
        )
        page.get_by_role("button", name="Close uploads").wait_for()
        page.get_by_text("Saved", exact=True).wait_for()
        page.get_by_role("button", name="Close uploads").click()
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Version history", exact=False).click()
        page.get_by_role("button", name="Restore", exact=True).click()
        page.get_by_text("Version restored", exact=True).wait_for()
        page.get_by_role("button", name="Close dialog", exact=True).click()
        data = page.request.get(base + "/api/state").json()
        item = next((r for r in data["items"] if r["name"] == "browser.txt"))
        assert (
            page.request.get(base + "/api/items/" + item["id"] + "/download").body()
            == b"Original version"
        )
        print("Replacement and version restoration passed", flush=True)
        page.get_by_role("button", name="Actions for browser.txt", exact=True).click()
        page.get_by_role("menuitem", name="Share link", exact=False).click()
        page.locator("select[name=permission]").select_option("view")
        page.locator("input[name=password]").fill("Protected-12345")
        page.get_by_role("button", name="Create link", exact=True).click()
        url = page.get_by_label("Share URL").input_value()
        page.get_by_role("button", name="Done", exact=True).click()
        guest = browser.new_context()
        shared = guest.new_page()
        shared.goto(url)
        shared.locator("input[name=password]").fill("Protected-12345")
        shared.get_by_role("button", name="Unlock link", exact=True).click()
        shared.get_by_role("link", name="Preview", exact=True).wait_for()
        assert shared.get_by_role("link", name="Download", exact=True).count() == 0
        print("Password-protected preview-only public link passed", flush=True)
        guest.close()
        page.get_by_role("button", name="Notifications", exact=True).click()
        page.get_by_role("heading", name="Notifications", exact=True).wait_for()
        page.get_by_role("button", name="Mark all as read", exact=True).click()
        page.get_by_text("Notifications marked as read", exact=True).wait_for()
        page.get_by_role("button", name="Settings", exact=True).click()
        nav = page.get_by_role("navigation", name="Settings sections")
        nav.get_by_role("button", name="Backup", exact=True).click()
        with page.expect_download() as pending:
            page.get_by_role("button", name="Download backup", exact=True).click()
        with zipfile.ZipFile(pending.value.path()) as archive:
            assert archive.read("browser.txt") == b"Original version"
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("Imported/restore.txt", b"Restored through UI")
        page.locator("#restore-backup").set_input_files(
            {
                "name": "backup.zip",
                "mimeType": "application/zip",
                "buffer": output.getvalue(),
            }
        )
        page.get_by_text("Backup restored into a new folder", exact=True).wait_for()
        print("Notifications, native ZIP download and ZIP restore passed", flush=True)
        page.get_by_role("button", name="Settings", exact=True).click()
        page.get_by_role("navigation", name="Settings sections").get_by_role(
            "button", name="Security", exact=True
        ).click()
        recovery_form = page.locator("form").filter(
            has=page.get_by_role("button", name="Generate recovery code", exact=True)
        )
        recovery_form.locator("input[name=password]").fill("Customer-Unique-12345")
        recovery_form.get_by_role(
            "button", name="Generate recovery code", exact=True
        ).click()
        page.locator(".recovery-code code").wait_for()
        code = page.locator(".recovery-code code").inner_text()
        page.get_by_role("button", name="Sign out", exact=True).click()
        page.get_by_role("button", name="Forgot password?", exact=True).click()
        page.get_by_role("button", name="Use a recovery code instead", exact=True).click()
        page.locator("input[name=email]").fill("customer@unicloud.local")
        page.locator("input[name=code]").fill(code)
        page.locator("input[name=password]").fill("Recovered-Through-UI-12345")
        page.get_by_role("button", name="Reset password", exact=True).click()
        page.get_by_role("button", name="Sign in", exact=True).wait_for()
        page.locator("input[name=email]").fill("customer@unicloud.local")
        page.locator("input[name=password]").fill("Recovered-Through-UI-12345")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.get_by_role("heading", name="Welcome back, Customer").wait_for()
        print(
            "Recovery code generation, password reset and new-password login passed",
            flush=True,
        )
        assert not errors, errors
        browser.close()
finally:
    with core.tx() as c:
        user = core.one(c, "SELECT id FROM users WHERE email=?", ("browser-signup@example.test",))
        if user:
            for table, column in (("sessions","user_id"),("recovery","owner"),("password_resets","user_id"),("notifications","owner")):
                core.q(c, "DELETE FROM " + table + " WHERE " + column + "=?", (user["id"],))
            core.q(c, "DELETE FROM events WHERE actor=?", ("browser-signup@example.test",))
            core.q(c, "DELETE FROM users WHERE id=?", (user["id"],))
        core.q(c, "DELETE FROM pending_users WHERE email=?", ("browser-signup@example.test",))
        local_user = core.one(c, "SELECT id FROM users WHERE email=?", ("local-link-signup@example.test",))
        if local_user:
            for table, column in (("sessions","user_id"),("recovery","owner"),("password_resets","user_id"),("notifications","owner")):
                core.q(c, "DELETE FROM " + table + " WHERE " + column + "=?", (local_user["id"],))
            core.q(c, "DELETE FROM events WHERE actor=?", ("local-link-signup@example.test",))
            core.q(c, "DELETE FROM users WHERE id=?", (local_user["id"],))
        core.q(c, "DELETE FROM pending_users WHERE email=?", ("local-link-signup@example.test",))
    server.shutdown()
    server.server_close()

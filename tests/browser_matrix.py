"""Cross-browser UI smoke tests and targeted axe accessibility checks."""

import os
import sys
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["UNICLOUD_DATA"] = tempfile.mkdtemp()
os.environ["DB_MODE"] = "sqlite"
os.environ["STORAGE_MODE"] = "local"
os.environ.pop("SECURE_COOKIE", None)
from backend import core
from backend.local_server import Handler, ThreadingHTTPServer

core.initialize()
core.seed_accounts("Admin-Unique-12345", "Customer-Unique-12345")
server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = "http://127.0.0.1:" + str(server.server_port)
axe = ROOT / "frontend" / "node_modules" / "axe-core" / "axe.min.js"


def audit(page, location):
    results = page.evaluate(
        """async () => {
          const result = await axe.run(document, {
            runOnly: {type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"]}
          });
          return result.violations.map(item => ({
            id: item.id,
            impact: item.impact,
            description: item.help,
            elements: item.nodes.map(node => ({target: node.target, summary: node.failureSummary}))
          }));
        }"""
    )
    if results:
        raise AssertionError(f"{location}: {results}")


try:
    with sync_playwright() as playwright:
        for name in ("chromium", "firefox", "webkit"):
            engine = getattr(playwright, name)
            browser = engine.launch(
                executable_path=os.environ.get("CHROMIUM_PATH") if name == "chromium" else None,
                headless=True,
            )
            page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base)
            page.get_by_role("heading", name="Welcome back").wait_for()
            page.add_script_tag(path=str(axe))
            audit(page, name + " sign-in")
            page.get_by_role("button", name="Create an account", exact=True).click()
            page.get_by_role("heading", name="Create your account").wait_for()
            audit(page, name + " signup")
            page.get_by_role("button", name="Back to sign in", exact=True).click()
            page.locator("input[name=email]").fill("customer@unicloud.local")
            page.locator("input[name=password]").fill("Customer-Unique-12345")
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.get_by_role("heading", name="Welcome back, Customer").wait_for()
            page.get_by_role("status").filter(has_text="Live updates connected.").wait_for()
            for width in (320, 390, 768, 1440):
                page.set_viewport_size({"width": width, "height": 844})
                page.wait_for_function("document.documentElement.scrollWidth <= innerWidth")
            page.set_viewport_size({"width": 390, "height": 844})
            page.get_by_role("button", name="Notifications", exact=True).click()
            page.get_by_role("heading", name="Notifications").wait_for()
            audit(page, name + " notifications")
            page.get_by_role("button", name="Open navigation", exact=True).click()
            page.get_by_role("dialog", name="Main navigation").wait_for()
            audit(page, name + " mobile navigation")
            page.get_by_role("button", name="My Drive", exact=True).click()
            page.get_by_role("button", name="New Folder", exact=True).click()
            page.get_by_role("textbox", name="Name", exact=True).fill(name + " browser folder")
            page.get_by_role("button", name="Create folder", exact=True).click()
            page.get_by_text("Folder created", exact=True).wait_for()
            page.locator("#file-upload").set_input_files(
                {"name": name + ".txt", "mimeType": "text/plain", "buffer": b"Browser matrix"}
            )
            page.get_by_text("Upload queue finished. Review each file status.", exact=True).wait_for()
            page.get_by_role("button", name="Close uploads", exact=True).click()
            page.get_by_role("button", name="Actions for " + name + ".txt", exact=True).click()
            page.get_by_role("menuitem", name="Preview", exact=True).click()
            page.get_by_role("dialog").wait_for()
            audit(page, name + " preview dialog")
            page.get_by_role("button", name="Close dialog", exact=True).click()
            assert not errors, f"{name} JavaScript errors: {errors}"
            print(name + ": sign-in, signup, live connection, responsive widths and drive flows passed")
            browser.close()
finally:
    server.shutdown()
    server.server_close()

import os, sys, tempfile, base64, json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright
import struct, zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["UNICLOUD_DATA"] = tempfile.mkdtemp()
os.environ["DB_MODE"] = "sqlite"
os.environ["STORAGE_MODE"] = "local"
from backend import core

core.initialize()
core.seed_accounts("Admin-Unique-12345", "Customer-Unique-12345")
SCREENSHOTS = Path(os.environ.get("UNICLOUD_SCREENSHOTS", str(ROOT / "docs")))
SCREENSHOTS.mkdir(parents=True, exist_ok=True)
token = ""


def bridge(method, url, body=None, encoded=False):
    global token
    u = urlsplit(url)
    r = core.handle(
        method,
        u.path,
        {k: v[0] for k, v in parse_qs(u.query).items()},
        token,
        base64.b64decode(body) if encoded else (body or "").encode(),
    )
    if hasattr(r[1], "read"):
        with r[1] as stream:
            r = (r[0], stream.read(), r[2])
    if "Set-Cookie" in r[2]:
        token = r[2]["Set-Cookie"].split(";")[0].split("=", 1)[1]
    return {
        "status": r[0],
        "body": base64.b64encode(r[1]).decode(),
        "type": r[2].get("Content-Type", "application/octet-stream"),
    }


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM_PATH") or None,
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_default_timeout(5000)
    page.expose_function("backendBridge", bridge)
    page.set_content(
        '<html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>'
        + (ROOT / "frontend/style.css").read_text()
        + (ROOT / "frontend/utilities.css").read_text()
        + '</style></head><body><div id="root"></div></body></html>'
    )
    for f in ["react.js", "react-dom.js"]:
        page.add_script_tag(content=(ROOT / "frontend/vendor" / f).read_text())
    page.add_script_tag(
        content="""window.fetch=async (url,o={})=>{let body=o.body||'',binary=body instanceof Blob;if(binary){let text='';for(const c of new Uint8Array(await body.arrayBuffer()))text+=String.fromCharCode(c);body=btoa(text);}const r=await backendBridge(o.method||'GET',url,body,binary);return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(r.body),c=>c.charCodeAt(0))))}};window.XMLHttpRequest=class{constructor(){this.upload={}}open(m,u){this.m=m;this.u=u}async send(file){try{const a=new Uint8Array(await file.arrayBuffer());let s='';for(let i=0;i<a.length;i++)s+=String.fromCharCode(a[i]);const r=await backendBridge(this.m,this.u,btoa(s),true);this.status=r.status;this.responseText=new TextDecoder().decode(Uint8Array.from(atob(r.body),c=>c.charCodeAt(0)));this.upload.onprogress&&this.upload.onprogress({lengthComputable:true,loaded:a.length,total:a.length});this.onload()}catch(e){this.onerror()}}abort(){this.onabort&&this.onabort()}};new MutationObserver(()=>{document.querySelectorAll('img[src^="/api/"]').forEach(async im=>{let u=im.getAttribute('src');if(im.dataset.testsrc===u)return;im.dataset.testsrc=u;const r=await backendBridge('GET',u,'');if(r.status===200)im.src='data:'+r.type+';base64,'+r.body;})}).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['src']});"""
    )
    page.add_script_tag(
        content="Object.defineProperty(window,'localStorage',{value:{getItem:k=>window.__uploadCache?.[k]||null,setItem:(k,v)=>{(window.__uploadCache||={})[k]=v;},removeItem:k=>{delete(window.__uploadCache||{})[k];}}});"
    )
    src = (ROOT / "frontend/app.js").read_text()
    for name in ["logo.svg", "cloud-illustration.svg"]:
        src = src.replace(
            "/assets/" + name,
            "data:image/svg+xml;base64,"
            + base64.b64encode((ROOT / "frontend/assets" / name).read_bytes()).decode(),
        )
    page.add_script_tag(content=src)
    page.get_by_text("Welcome back", exact=True).wait_for()
    page.screenshot(path=str(SCREENSHOTS / "login.png"), animations="disabled")
    print("Login rendered", flush=True)
    page.locator("input[name=email]").fill("customer@unicloud.local")
    page.locator("input[name=password]").fill("Customer-Unique-12345")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_role("heading", name="Welcome back, Customer").wait_for()
    page.screenshot(path=str(SCREENSHOTS / "customer-empty.png"), animations="disabled")
    print("Customer login", flush=True)
    page.get_by_role("button", name="New Folder", exact=True).click()
    page.locator("input[name=name]").fill("Projects")
    page.get_by_role("button", name="Create folder").click()
    page.get_by_role("button", name="Projects Folder").wait_for()
    print("Folder UI", flush=True)
    # Customer settings remain separate from the profile editor.
    page.get_by_role("button", name="Open profile menu").click()
    page.get_by_role("menuitem", name="Manage profile", exact=True).click()
    page.get_by_role("heading", name="Manage profile", exact=True).wait_for()
    assert page.get_by_role("heading", name="Change password").count() == 0
    page.locator("input[name=name]").fill("Customer Updated")
    page.get_by_role("button", name="Save changes", exact=True).click()
    page.get_by_text("Profile saved", exact=True).wait_for()
    page.locator("input[name=name]").fill("Customer")
    page.get_by_role("button", name="Save changes", exact=True).click()
    page.get_by_text("Profile saved", exact=True).wait_for()
    page.get_by_role("button", name="Open profile menu").click()
    page.get_by_role("menuitem", name="Settings", exact=True).click()
    page.get_by_role("navigation", name="Settings sections").wait_for()
    page.get_by_role("heading", name="Backup", exact=True).wait_for()
    page.get_by_role("navigation", name="Settings sections").get_by_role(
        "button", name="Storage", exact=True
    ).click()
    page.get_by_role("heading", name="Largest files").wait_for()
    page.get_by_role("navigation", name="Settings sections").get_by_role(
        "button", name="Activity tracking", exact=True
    ).click()
    page.get_by_role("heading", name="Activity", exact=True).wait_for()
    page.get_by_role("navigation", name="Settings sections").get_by_role(
        "button", name="Backup", exact=True
    ).click()
    page.get_by_role("button", name="Download backup", exact=True).wait_for()
    page.get_by_role("navigation", name="Settings sections").get_by_role(
        "button", name="Security", exact=True
    ).click()
    page.get_by_role("heading", name="Signed-in sessions").wait_for()
    page.locator(".session-list").get_by_text("This browser", exact=False).wait_for()
    page.get_by_role("button", name="Open profile menu").click()
    page.keyboard.press("Escape")
    assert page.get_by_role("menu", name="Profile menu").count() == 0
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1440, "height": 900})
    print(
        "Customer dropdown, profile save, settings sections, sessions and mobile layout passed",
        flush=True,
    )
    page.get_by_role("button", name="Home", exact=True).click()
    tmp = Path(os.environ["UNICLOUD_DATA"])
    for i in range(4):

        def chunk(kind, data):
            return (
                struct.pack(">I", len(data))
                + kind
                + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            )

        colors = [(240, 247, 253), (232, 246, 228), (36, 100, 123), (247, 243, 230)]
        rgb = bytes(colors[i])
        rows = b"".join(b"\x00" + rgb * 600 for _ in range(770))
        (tmp / f"Document {i+1}.png").write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 600, 770, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows))
            + chunk(b"IEND", b"")
        )
    page.locator("#file-upload").set_input_files(
        [str(tmp / f"Document {i+1}.png") for i in range(4)]
    )
    page.get_by_text("Upload queue finished. Review each file status.").wait_for(
        timeout=15000
    )
    page.get_by_role("button", name="Close uploads").click()
    page.wait_for_timeout(4500)
    page.screenshot(
        path=str(SCREENSHOTS / "customer-with-test-files.png"), animations="disabled"
    )
    print("Four uploads through UI to real local service", flush=True)
    page.get_by_role("button", name="My Drive", exact=True).click()
    page.get_by_role("heading", name="My Drive").wait_for()
    print(
        "Page animation",
        page.locator(".page-enter").evaluate("(e)=>getComputedStyle(e).animationName"),
        flush=True,
    )
    page.get_by_role("button", name="Actions for Document 1.png").click()
    page.get_by_role("menuitem", name="Rename").click()
    page.locator("input[name=name]").fill("Final document.png")
    page.get_by_role("button", name="Save", exact=True).click()
    page.get_by_role("button", name="Final document.png Image").wait_for()
    print("Rename UI", flush=True)
    page.get_by_role("button", name="Actions for Final document.png").click()
    page.get_by_role("menuitem", name="Share link").click()
    page.get_by_role("button", name="Create link").click()
    page.get_by_label("Share URL").wait_for()
    page.get_by_role("button", name="Done").click()
    print("Share UI", flush=True)
    page.get_by_role("button", name="Shared Files", exact=True).click()
    page.get_by_role("button", name="Revoke", exact=True).click()
    page.get_by_text("Inactive", exact=True).wait_for()
    print("Revoke UI", flush=True)
    page.get_by_role("button", name="My Drive", exact=True).click()
    page.get_by_role("button", name="Actions for Final document.png").click()
    page.get_by_role("menuitem", name="Move to trash").click()
    page.get_by_role("button", name="Move to trash", exact=True).click()
    page.get_by_role("button", name="Trash", exact=True).click()
    page.get_by_role("button", name="Actions for Final document.png").click()
    page.get_by_role("menuitem", name="Restore").click()
    page.get_by_text("No files to display").wait_for()
    print("Trash restore UI", flush=True)
    page.get_by_role("button", name="Sign out").click()
    page.get_by_role("button", name="Administrator", exact=True).click()
    page.locator("input[name=email]").fill("admin@unicloud.local")
    page.locator("input[name=password]").fill("Admin-Unique-12345")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_role("heading", name="Administrator overview").wait_for()
    page.screenshot(path=str(SCREENSHOTS / "admin.png"), animations="disabled")
    print("Admin login", flush=True)
    page.get_by_role("button", name="Manage users", exact=True).click()
    page.get_by_role("button", name="Manage", exact=True).click()
    page.locator("input[name=quota]").fill("2")
    page.get_by_role("button", name="Save account").click()
    page.get_by_text("Customer updated").wait_for()
    print("Admin quota UI", flush=True)
    page.get_by_role("button", name="Manage", exact=True).click()
    page.get_by_label("Status").select_option("suspended")
    page.get_by_role("button", name="Save account").click()
    page.get_by_text("Customer updated", exact=True).wait_for()
    assert (
        next(
            u
            for u in json.loads(
                base64.b64decode(bridge("GET", "http://localhost/api/state")["body"])
            )["users"]
            if u["role"] == "customer"
        )["status"]
        == "suspended"
    )
    page.get_by_role("button", name="Manage", exact=True).click()
    page.get_by_label("Status").select_option("active")
    page.get_by_role("button", name="Save account").click()
    page.get_by_text("Customer updated", exact=True).wait_for()
    assert (
        next(
            u
            for u in json.loads(
                base64.b64decode(bridge("GET", "http://localhost/api/state")["body"])
            )["users"]
            if u["role"] == "customer"
        )["status"]
        == "active"
    )
    page.get_by_role("button", name="File metadata", exact=True).click()
    page.get_by_role("heading", name="File metadata", exact=True).wait_for()
    for label in ("File name", "Owner", "Date uploaded", "Last modified", "File size"):
        page.get_by_role("button", name=label, exact=True).click()
    page.locator(".files-table button.file-name").filter(
        has_text="Final document.png"
    ).click()
    page.get_by_role("dialog").get_by_text("Owner:", exact=False).wait_for()
    page.get_by_role("button", name="Close dialog", exact=True).click()
    page.get_by_role("button", name="Storage", exact=True).click()
    page.get_by_role("heading", name="Storage", exact=True).wait_for()
    page.get_by_role("heading", name="Account storage", exact=True).wait_for()
    page.get_by_role("button", name="Manage account quotas", exact=True).wait_for()
    page.get_by_role("button", name="View file metadata", exact=True).wait_for()
    page.get_by_role("button", name="Manage quota", exact=True).click()
    page.get_by_role("dialog").get_by_label("Quota (GB)").wait_for()
    page.get_by_role("button", name="Close dialog", exact=True).click()
    page.get_by_role("button", name="Manage account quotas", exact=True).click()
    page.get_by_role("heading", name="User management", exact=True).wait_for()
    page.get_by_role("button", name="Storage", exact=True).click()
    page.get_by_role("heading", name="Storage", exact=True).wait_for()
    page.get_by_role("button", name="View file metadata", exact=True).click()
    page.get_by_role("heading", name="File metadata", exact=True).wait_for()
    assert page.locator(".files-table input[type=checkbox]").count() == 0
    assert page.locator(".files-table .menu-cell").count() == 0
    page.get_by_role("button", name="Storage", exact=True).click()
    page.get_by_role("heading", name="Storage", exact=True).wait_for()
    page.get_by_role("button", name="Sharing", exact=True).click()
    page.get_by_role("heading", name="Shared files", exact=True).wait_for()
    page.get_by_role("button", name="Activity logs", exact=True).click()
    page.get_by_role("heading", name="Activity", exact=True).wait_for()
    page.get_by_role("button", name="Settings", exact=True).click()
    page.get_by_role("heading", name="Settings", exact=True).wait_for()
    print(
        "Admin account suspend/reactivate, table sorting/details and navigation passed",
        flush=True,
    )
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="Open navigation").click()
    page.get_by_role("button", name="Overview", exact=True).click()
    page.wait_for_timeout(400)
    print(
        "Mobile width",
        page.evaluate("({w:document.documentElement.scrollWidth,v:innerWidth})"),
        flush=True,
    )
    page.screenshot(path=str(SCREENSHOTS / "mobile.png"), animations="disabled")
    print("JS errors", errs, flush=True)
    assert not errs
    browser.close()

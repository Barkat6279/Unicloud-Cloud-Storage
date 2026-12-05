import os
import shutil
from pathlib import Path

# Office conversion is opt-in; production conversion uses the isolated worker.
from backend import core
core.initialize()
with core.tx() as c:
    admin=core.one(c,"SELECT id FROM users WHERE role='admin' AND status='active'")
if not admin:raise SystemExit('Run python setup_accounts.py first to provision an administrator.')
if os.environ.get('UNICLOUD_ENV')=='production':
    raise SystemExit('Use the configured Django WSGI server in production; start.py is local development only.')
from backend.local_server import run
run()

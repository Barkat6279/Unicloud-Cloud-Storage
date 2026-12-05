"""Run locally as the application computer owner to recover an existing account."""
import getpass
from backend import core
from backend.features import issue_recovery
core.initialize()
email = input('Account email: ').strip().lower()
with core.tx() as c:
    user = core.one(c, 'SELECT * FROM users WHERE email=?', (email,))
    if not user:
        raise SystemExit('Account not found.')
    print('Single-use recovery code (keep private):', issue_recovery(c, user))
print('Open Forgot password in Unicloud and use this code. The previous code is invalid.')

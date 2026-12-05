from backend import core
import secrets,getpass
core.initialize()
with core.tx() as c: existing=core.allrows(c,'SELECT email,role FROM users')
if any(row['role']=='admin' for row in existing) and any(row['role']=='customer' for row in existing):
    print('The administrator and customer accounts already exist. No passwords were changed.')
else:
    print('Create your two real local accounts. Use generated passwords or enter your own (12+ characters).')
    a=getpass.getpass('Administrator password (Enter to generate): ') or secrets.token_urlsafe(18)
    b=getpass.getpass('Customer password (Enter to generate): ') or secrets.token_urlsafe(18)
    if a==b:raise SystemExit('Use different passwords for each account.')
    core.seed_accounts(a,b)
    print('New account credentials — save privately. Do not share the passwords:')
    for email,p in [('admin@unicloud.local',a),('customer@unicloud.local',b)]:
        if email not in [x['email'] for x in existing]:print(email, '|',p)

import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.django_settings')
from backend.wsgi import application
from backend.operations import config_issues
issues = config_issues()
if issues:
    raise SystemExit('Production configuration incomplete: ' + '; '.join(issues))
from waitress import serve
serve(application, host=os.environ.get('BIND_HOST', '127.0.0.1'), port=int(os.environ.get('PORT', '8000')), threads=int(os.environ.get('WEB_THREADS', '8')), max_request_body_size=20 * 1024 * 1024, channel_timeout=60, clear_untrusted_proxy_headers=False)

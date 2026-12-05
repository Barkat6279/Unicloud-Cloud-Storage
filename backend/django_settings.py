import os, secrets
from django.core.exceptions import ImproperlyConfigured
from .core import ROOT, DATA
PRODUCTION = os.environ.get('UNICLOUD_ENV') == 'production'
jwt_secret = os.environ.get('JWT_SECRET', '')
if PRODUCTION and (len(jwt_secret) < 32 or len(os.environ.get('DJANGO_SECRET_KEY', '')) < 32):
    raise ImproperlyConfigured('Production requires independent JWT_SECRET and DJANGO_SECRET_KEY (32+ characters).')
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    key_path = DATA / 'django.key'
    try:
        descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 384)
        with os.fdopen(descriptor, 'w') as file:
            file.write(secrets.token_hex(48))
    except FileExistsError:
        pass
    SECRET_KEY = key_path.read_text().strip()
if SECRET_KEY == jwt_secret:
    raise ImproperlyConfigured('Django and JWT signing secrets must be different.')
DEBUG = False
ALLOWED_HOSTS = [x.strip() for x in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if x.strip()]
if PRODUCTION and (not os.environ.get('DJANGO_ALLOWED_HOSTS') or '*' in ALLOWED_HOSTS):
    raise ImproperlyConfigured('Set explicit production hosts.')
ROOT_URLCONF = 'backend.django_urls'
WSGI_APPLICATION = 'backend.wsgi.application'
MIDDLEWARE = ['backend.middleware.TrustedProxyMiddleware', 'backend.middleware.RequestLoggingMiddleware', 'django.middleware.security.SecurityMiddleware', 'django.middleware.csrf.CsrfViewMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware']
INSTALLED_APPS = []
DATABASES = {'default': {'ENGINE': 'django.db.backends.dummy'}}
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
X_FRAME_OPTIONS = 'SAMEORIGIN'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'no-referrer'
SECURE_SSL_REDIRECT = PRODUCTION
SECURE_REDIRECT_EXEMPT = ['^api/health$', '^api/ready$']
SECURE_HSTS_SECONDS = int(os.environ.get('SECURE_HSTS_SECONDS', '3600' if PRODUCTION else '0'))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
CSRF_COOKIE_SECURE = PRODUCTION
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Strict'
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if x.strip()]
CSRF_FAILURE_VIEW = 'backend.django_urls.csrf_failure'
if os.environ.get('TRUST_PROXY_HEADERS') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    if not os.environ.get('TRUSTED_PROXY_CIDRS'):
        raise ImproperlyConfigured('Explicit trusted proxy CIDRs are required.')
    import ipaddress
    try:
        for cidr in os.environ['TRUSTED_PROXY_CIDRS'].split(','):
            ipaddress.ip_network(cidr.strip())
    except ValueError as error:
        raise ImproperlyConfigured('Invalid trusted proxy network.') from error
if PRODUCTION:
    os.environ['SECURE_COOKIE'] = '1'
LOGGING = {'version': 1, 'disable_existing_loggers': False, 'handlers': {'console': {'class': 'logging.StreamHandler', 'formatter': 'message'}}, 'formatters': {'message': {'format': '{message}', 'style': '{'}}, 'loggers': {'unicloud.requests': {'handlers': ['console'], 'level': 'INFO' if PRODUCTION else 'WARNING', 'propagate': False}}}

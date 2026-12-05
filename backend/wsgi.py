import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.django_settings')
from django.core.wsgi import get_wsgi_application
from .core import initialize
application = get_wsgi_application()
initialize()

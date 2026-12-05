import mimetypes, json
from django.urls import re_path
from django.http import HttpResponse, FileResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.exceptions import RequestDataTooBig
from django.middleware.csrf import rotate_token
from . import core
from .http_utils import allowed_origin, session, static_path, client_ip

def csrf_failure(request, reason=''):
    return HttpResponse(b'{"error":"Security token missing or expired. Refresh the page and retry."}', status=403, content_type='application/json')

@ensure_csrf_cookie
def dispatch(request, path=''):
    if path.startswith('api/'):
        try:
            length = int(request.META.get('CONTENT_LENGTH') or 0)
            if length < 0:
                raise ValueError()
        except (ValueError, TypeError):
            r = core.jsonresp({'error': 'Invalid Content-Length.'}, 400)
        else:
            if request.method not in ('GET', 'POST'):
                r = core.jsonresp({'error': 'Method not allowed.'}, 405, {'Allow': 'GET, POST'})
            elif length > core.MAX_FILE:
                r = core.jsonresp({'error': 'Maximum upload size: 20 MB.'}, 413)
            elif request.method == 'POST' and (not allowed_origin(request.headers.get('Origin'), request.get_host(), request.headers.get('Sec-Fetch-Site', ''))):
                r = core.jsonresp({'error': 'Cross-origin request blocked.'}, 403)
            elif path == 'api/live':
                r = core.jsonresp({'error': 'This WSGI deployment uses polling for live updates.'}, 426)
            else:
                try:
                    r = core.handle(request.method, '/' + path, request.GET, session(request.headers.get('Cookie', '')), request.body, client_ip(request.META.get('REMOTE_ADDR', ''), request.headers.get('X-Forwarded-For', '')))
                except RequestDataTooBig:
                    r = core.jsonresp({'error': 'Maximum upload size: 20 MB.'}, 413)
    else:
        f = static_path(path)
        r = (200, f.read_bytes(), {'Content-Type': mimetypes.guess_type(f.name)[0] or 'application/octet-stream'}) if f and request.method == 'GET' else (404, b'Not found', {'Content-Type': 'text/plain'})
    status, body, headers = r
    if status == 200 and path in ('api/login', 'api/logout', 'api/password', 'api/password-reset/confirm', 'api/recover'):
        rotate_token(request)
    if path == 'api/state' and status == 200:
        state = json.loads(body)
        state['live_transport'] = 'polling'
        body = json.dumps(state).encode()
    response = FileResponse(body, status=status) if hasattr(body, 'read') else HttpResponse(body, status=status)
    for key, value in headers.items():
        response[key] = value
    response['Cache-Control'] = 'no-store'
    return response
urlpatterns = [re_path('^(?P<path>.*)$', dispatch)]

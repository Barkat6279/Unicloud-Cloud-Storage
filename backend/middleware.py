import os, ipaddress

class TrustedProxyMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        trusted = False
        if os.environ.get('TRUST_PROXY_HEADERS') == '1':
            try:
                peer = ipaddress.ip_address(request.META.get('REMOTE_ADDR', ''))
                trusted = any((peer in ipaddress.ip_network(value.strip()) for value in os.environ.get('TRUSTED_PROXY_CIDRS', '').split(',') if value.strip()))
            except ValueError:
                trusted = False
        if not trusted:
            for key in ('HTTP_X_FORWARDED_PROTO', 'HTTP_X_FORWARDED_FOR', 'HTTP_X_FORWARDED_HOST'):
                request.META.pop(key, None)
        return self.get_response(request)
import time
from . import operations

class RequestLoggingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.monotonic()
        correlation = operations.request_id(request.headers.get('X-Request-ID', ''))
        response = self.get_response(request)
        response['X-Request-ID'] = correlation
        operations.record_http(request.method, request.path, response.status_code, (time.monotonic() - started) * 1000, correlation)
        return response

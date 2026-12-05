from urllib.parse import urlsplit
from http.cookies import SimpleCookie
from pathlib import Path
from .core import ROOT

def allowed_origin(origin,host,fetch_site=''):
    if fetch_site=='cross-site':return False
    if not origin:return True
    p=urlsplit(origin);return p.scheme in ('http','https') and p.netloc==host

def session(cookie):
    try:
        c=SimpleCookie(cookie);return c['unicloud_session'].value if 'unicloud_session' in c else ''
    except Exception:return ''

def static_path(path):
    base=ROOT/'frontend';candidate=(base/(path.lstrip('/') or 'index.html')).resolve()
    if base.resolve() not in candidate.parents:return None
    if candidate.is_file() and (candidate.suffix in ('.html','.css','.js','.svg','.png','.webp','.woff2') or candidate.name=='LICENSE'):return candidate
    return None


def client_ip(peer,forwarded=''):
    import os,ipaddress
    if os.environ.get('TRUST_PROXY_HEADERS')!='1':return peer
    networks=[ipaddress.ip_network(x.strip()) for x in os.environ.get('TRUSTED_PROXY_CIDRS','').split(',') if x.strip()]
    def trusted(value):
        try:return any(ipaddress.ip_address(value) in network for network in networks)
        except ValueError:return False
    if not trusted(peer):return peer
    chain=[x.strip() for x in forwarded.split(',') if x.strip()]+[peer]
    for value in reversed(chain):
        try:ipaddress.ip_address(value)
        except ValueError:return peer
        if not trusted(value):return value
    return peer

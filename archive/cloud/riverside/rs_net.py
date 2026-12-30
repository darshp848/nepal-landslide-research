"""All web access goes through here. EarthScope's own servers are blocked by name, redirects included; every request is logged."""
import requests, threading, time, os, json
from urllib.parse import urlsplit
BLOCK = ('service.earthscope.org','service.iris.edu','ds.iris.edu')
LOG = os.environ['CS_WORKDIR'] + '/.cache/requests.log'
_l = threading.local(); _k = threading.Lock(); STOPPED = {}
class Guard(requests.adapters.HTTPAdapter):
    def send(s, req, **k):
        h = urlsplit(req.url).hostname or ''
        if h in BLOCK or h.endswith('.iris.edu') or h.endswith('.iris.washington.edu') or (h.endswith('earthscope.org')):
            raise RuntimeError('blocked by our own rule: ' + h)
        if h in STOPPED: raise RuntimeError('centre refused earlier, stopped: ' + h)
        r = super().send(req, **k)
        with _k: open(LOG, 'a').write(json.dumps([time.strftime('%FT%TZ', time.gmtime()), h, r.status_code, req.url[:300]]) + '\n')
        if r.status_code in (429,) : STOPPED[h] = r.status_code
        return r
def ses():
    if not hasattr(_l, 's'):
        _l.s = requests.Session(); _l.s.mount('https://', Guard()); _l.s.mount('http://', Guard())
        _l.s.headers['User-Agent'] = 'research-script (riverside; open data only)'
    return _l.s
def get(u, timeout=60, **k): return ses().get(u, timeout=timeout, **k)
def post(u, data, timeout=120, **k): return ses().post(u, data=data, timeout=timeout, **k)

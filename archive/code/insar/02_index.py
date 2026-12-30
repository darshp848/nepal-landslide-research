"""List all pairs for the 3 frames that contain the source, resolve the tif URLs (GWS or CEDA), summarise."""
import re, json, urllib.request, collections, datetime as dt
from concurrent.futures import ThreadPoolExecutor
B = 'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'
FR = ['121D_06267_131313', '019D_06217_131313', '085A_06253_131313']
OUT = './data/insar'


def get(u, n=3):
    for i in range(n):
        try: return urllib.request.urlopen(u, timeout=40).read().decode('utf8', 'ignore')
        except Exception as e: err = str(e)
    return 'ERR '+err


days = lambda p: (dt.datetime.strptime(p[9:], '%Y%m%d')-dt.datetime.strptime(p[:8], '%Y%m%d')).days
idx = {}
for f in FR:
    root = f'{B}/{int(f[:3])}/{f}/interferograms/'
    pairs = sorted(set(re.findall(r'href="(\d{8}_\d{8})/?"', get(root))))
    # short pairs, plus about-1-year pairs
    want = [p for p in pairs if days(p) <= 60 or 300 <= days(p) <= 430]
    def one(p):
        t = get(root+p)
        if t.startswith('ERR'): t = get(root+p+'/')
        L = re.findall(r"href='([^']+\.tif)'", t)
        L = [x.replace('data.ceda.ac.uk', 'dap.ceda.ac.uk') for x in L]
        return p, {k: next((x for x in L if x.endswith(f'geo.{k}.tif')), None) for k in ['unw', 'cc', 'diff_unfiltered_pha', 'diff_pha']}
    with ThreadPoolExecutor(12) as ex: idx[f] = dict(ex.map(one, want))
    ok = {p for p, v in idx[f].items() if v['unw']}
    host = collections.Counter((v['unw'] or 'none').split('/')[2 if v['unw'] else 0] for v in idx[f].values())
    eps = sorted({e for p in pairs for e in p.split('_')})
    print(f, 'pairs', len(pairs), 'epochs', len(eps), eps[0], eps[-1], 'wanted', len(want), 'with tif', len(ok), dict(host))
    print('  bt hist', sorted(collections.Counter(days(p) for p in pairs).items(), key=lambda x: -x[1])[:16])
    print('  epochs/yr', dict(collections.Counter(e[:4] for e in eps)))
    print('  short usable pairs per year', dict(collections.Counter(p[:4] for p in ok if days(p) <= 48)))
    print('  1-yr pairs', sum(300 <= days(p) <= 430 for p in ok))
json.dump(idx, open(f'{OUT}/index.json', 'w'))

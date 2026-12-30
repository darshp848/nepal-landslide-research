"""riverside: fetch and convert lists of station-days, a few at a time. usage: rs_get.py jobs.json workers"""
import sys, json, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
import rs_data as D
def one(j):
    t = time.time()
    try: o = D.day(*j); return j, 'none' if o is None else f"{o['cha']} {o['sr']} {float(o['healthy']):.2f}", round(time.time() - t, 1)
    except D.Refused as e: return j, 'REFUSED ' + str(e), 0
    except Exception as e: return j, 'ERR ' + type(e).__name__ + str(e)[:80], 0
if __name__ == '__main__':
    J = json.load(open(sys.argv[1])); log = open(sys.argv[1] + '.log', 'a')
    with ProcessPoolExecutor(int(sys.argv[2])) as ex:
        for j, s, t in ex.map(one, J, chunksize=1):
            log.write(f'{j[1]}.{j[2]} {j[3]} {s} {t}\n'); log.flush()
            if s.startswith('REFUSED'): log.write('STOP: a centre refused\n'); log.flush(); ex.shutdown(cancel_futures=True); break
    log.write('DONE\n')

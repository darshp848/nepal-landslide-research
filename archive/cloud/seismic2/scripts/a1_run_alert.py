"""seismic2 A1: the unchanged two-station rule on every KKN+EVN day not used before. Days are redone if their files change. Usage: a1_run_alert.py (loops until stop file)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
import e1_two_station as E1, multiprocessing as mp, pickle
OUT = CACHE + "/s2_a1.pkl"
def size(n, s, c, d):
    p = f"{CACHE}/{n}.{s}/{n}.{s}.--.{c}.{d}T000000.86400.mseed"
    return os.path.getsize(p) if os.path.exists(p) and time.time() - os.path.getmtime(p) > 30 else -1
def key(d): return size("NK", "KKN", "BHZ", d), size("IO", "EVN", "HHZ", d)
def job(a):
    d, k = a
    try: return d, k, E1.one(d)
    except Exception as e: return d, k, repr(e)
def seen(d): return "20240701" <= d <= "20241015" or "20260701" <= d <= "20261015"
if __name__ == "__main__":
    D = [(T("2020-06-01") + 86400 * i).strftime("%Y%m%d") for i in range(2396)]; D = [d for d in D if not seen(d)]
    R = pickle.load(open(OUT, "rb")) if os.path.exists(OUT) else {}
    while True:
        last = os.path.exists(CACHE + "/s2_downloads_done"); J = [(d, key(d)) for d in D]; J = [(d, k) for d, k in J if min(k) > 1000 and (d not in R or R[d][0] != k)]
        print(len(R), "done", len(J), "to do", flush=True)
        if J:
            with mp.Pool(2) as p:
                for i, (d, k, r) in enumerate(p.imap_unordered(job, J[:200], chunksize=2)): R[d] = (k, r)
            pickle.dump(R, open(OUT + ".tmp", "wb")); os.replace(OUT + ".tmp", OUT)
        elif last: break
        else: time.sleep(60)
    print("ERRORS", [(d, r[1]) for d, r in R.items() if isinstance(r[1], str)][:20]); print("DONE", flush=True)

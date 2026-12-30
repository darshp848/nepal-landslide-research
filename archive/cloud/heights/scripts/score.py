"""Blind scoring. Input rows carry a random code only; the scar and its like slopes are told apart later by a separate key."""
import numpy as np
ALPHA=0.05; MIN_LIKE=50; MIN_LIKE_SHIFT=20
def hscore(up,low):
    """strength of loss above with gain below: the smaller of the two, both as measured and after taking off what all slopes of the pair share"""
    up,low=np.asarray(up,float),np.asarray(low,float); u,l=up-np.median(up),low-np.median(low)
    return np.minimum(np.minimum(-up,low),np.minimum(-u,l))
def loo(s):
    """for every footprint: share of the OTHER footprints that score at least as high (with the +1 rule), so each is judged as if it were the failure"""
    s=np.asarray(s,float); n=len(s); o=np.sort(s); return (n-np.searchsorted(o,s,side='left'))/n   # counts itself once: (1+others>=s)/n
def judge(rows,which):
    """rows: list of dicts with 'code', 'h' (heights) and 'd' (slide). Returns code -> dict(state, score, p)"""
    k='h' if which=='height' else 'd'; ok=[r for r in rows if r[k] and r[k].get('ok')]; out={r['code']:dict(state='not measurable',score=None,p=None) for r in rows}
    if len(ok)<2: return out,len(ok)
    s=hscore([r['h']['up'] for r in ok],[r['h']['low'] for r in ok]) if which=='height' else np.array([r['d']['down'] for r in ok])
    p=loo(s)
    for r,a,b in zip(ok,s,p): out[r['code']]=dict(state='seen and moving' if (b<=ALPHA and a>0) else 'seen and quiet',score=float(a),p=float(b))
    return out,len(ok)

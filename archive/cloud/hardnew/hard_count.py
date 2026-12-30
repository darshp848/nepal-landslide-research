"""Counts the hard cases from the raw json, by hardnew_rules.txt. Uses the software only to rebuild zones and the knock hour."""
import json, os, sys
import numpy as np
sys.dont_write_bytecode = True
S = "./work/camrun/camjob/new/slopecam"; H = "./work/camrun/hard/"
sys.path[:0] = [S + "/scripts", S]
from trials import Scene, Weather, layout_for
R = {}
for c in "creep1 creep5 jump gap knock snowstart".split():
    if not os.path.exists(H + f"hard_{c}.json"): continue
    o = json.load(open(H + f"hard_{c}.json")); L = o["log"]; truly = set(o["truly"])
    sc = Scene(o["seed"], 3000.0); lay = layout_for(sc, o["seed"])
    partly = {z for z in range(lay.nz) if sc.mask(*lay.xy[lay.zone == z].T).max() > 0}
    assert truly == {z for z in range(lay.nz) if sc.mask(*lay.xy[lay.zone == z].T).mean() > .9}
    D = {}
    for l in L: D.setdefault(int(l["t"] // 24), []).append(l)
    us = lambda g: sum(l["hidden"] <= .5 for l in g)
    right = lambda l: l["state"] == "MOVED" and bool(set(l["moved"]) & truly)
    days = lambda sel, m=3: [(d, us(g), sum(map(right, g))) for d, g in ((d, [l for l in g if sel(l)]) for d, g in D.items()) if us(g) >= m]
    r = dict(seed=o["seed"], pictures=len(L), usable=us(L), zones_on_block=sorted(truly), zones_partly=sorted(partly - truly))
    if c.startswith("creep") :
        for m in (3, 1):
            x = days(lambda l: l["true"] >= 6, m); r[f"days_ge{m}_usable"] = dict(clear=len(x), moved=sum(k > 0 for *_, k in x), list=x)
        q = [l for l in L if l["true"] >= 6]; r["pictures_ge6"] = {s: sum(l["state"] == s for l in q) for s in ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")}
        e = [l["measured"] - l["true"] for l in q if l["measured"] is not None]; r["error_cm"] = dict(n=len(e), median=float(np.median(e)), worst=float(max(e, key=abs)))
        f = next((l for l in L if l["true"] > 0 and right(l)), None); r["first_moved"] = f and dict(t=f["t"], true=f["true"], measured=f["measured"])
        last = [l for l in q if l["measured"] is not None][-1]; r["last"] = dict(t=last["t"], true=last["true"], measured=last["measured"])
    if c in ("jump", "gap"):
        a = [l for l in L if l["true"] > 0]; m = [l["measured"] for l in a if l["measured"] is not None]; mm = [l["measured"] for l in a if right(l) and l["measured"] is not None]
        r["measured_after"] = dict(n=len(m), median=float(np.median(m)), min=min(m), max=max(m), median_when_moved=float(np.median(mm)) if mm else None)
        r["states_after"] = {s: sum(l["state"] == s for l in a) for s in ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")}
        r["clear_days_after"] = days(lambda l: l["true"] > 0 and (c == "jump" or l["t"] >= 18 * 24)); f = next((l for l in a if right(l)), None); r["first_moved"] = f and dict(t=f["t"], measured=f["measured"])
        r["usable_before_first"] = f and sum(l["hidden"] <= .5 for l in a if l["t"] < f["t"])
    if c in ("knock", "snowstart"):
        t0 = 48.0
        if c == "knock":
            w = Weather(o["seed"], 14, knock_px=(110, 70)).rows; p = [np.array(x["pan"]) for x in w]
            i = int(np.argmax([np.hypot(*(b - a)) for a, b in zip(p, p[1:])])) + 1; t0 = w[i]["t"]; r["step_px"] = float(np.hypot(*(p[i] - p[i - 1])))
        r["start_t"] = t0
        for n, S_ in (("verdict", ("STILL", "MOVED")), ("still", ("STILL",))):
            f = next((l["t"] for l in L if l["t"] >= t0 and l["state"] in S_), None); r["first_" + n] = f; r["hours_to_" + n] = None if f is None else f - t0
        r["before_start"] = {s: sum(l["state"] == s for l in L if l["t"] < t0) for s in ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")}
        r["after_start"] = {s: sum(l["state"] == s for l in L if l["t"] >= t0) for s in ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")}
    F, P_ = [], []
    for l in L:
        if l["state"] == "MOVED" and (l["true"] == 0 or l["zone"] not in truly):
            e = dict(day=int(l["t"] // 24), hour=l["t"] % 24, zone=l["zone"], cm=round(float(np.hypot(*l["move"][l["zone"]])), 1), true=l["true"], t=l["t"], moved=l["moved"])
            (F if l["true"] == 0 or l["zone"] not in partly else P_).append(e)
    last, ep = -99, 0
    for e in F: ep += e["t"] - last >= 24; last = e["t"]; e["episode"] = ep
    r["false_moved"], r["false_episodes"], r["partly_reported"] = F, ep, P_
    r["zones_off_block_in_moved_list_after_move"] = [dict(day=int(l["t"] // 24), hour=l["t"] % 24, zones=sorted(set(l["moved"]) - partly)) for l in L if l["true"] > 0 and l["state"] == "MOVED" and set(l["moved"]) - partly]
    r["restarted"] = [dict(day=int(l["t"] // 24), hour=l["t"] % 24) for l in L if l["notes"]]
    R[c] = r
json.dump(R, open(H + "hardnew_result.json", "w"), indent=1)
for c, r in R.items():
    print("==", c)
    for k, v in r.items(): print("  ", k, v)

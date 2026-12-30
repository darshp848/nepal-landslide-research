"""recheck, item 1b: my own re-implementation of the last-mile model (written from lastmile_model.py's equations, own code and random numbers), then the changes a hostile
reviewer would ask for. usage: python lastmile_mine.py OUTDIR"""
import sys, os, json, numpy as np, pandas as pd
from scipy.stats import spearmanr
PKT = os.environ.get("PKT", "./work/pkt"); OUT = sys.argv[1]
I = {k: (v["low"], v["high"]) for k, v in json.load(open(PKT + "/lastmile/lastmile_inputs.json")).items()}
UNU = {"T4": (110, 130), "T5": (115, 150), "T6": (150, 250)}
# my own extra inputs, all ASSUMED unless said; used only in the variants that name them
MORE = dict(call_reach=(.5, .85), call_delay=(.5, 3), siren_act_known=(.4, .8), act_high=(.4, .75), follow=(0., .5))
odds = lambda p, r: p * r / (1 - p + p * r)
def deaths(x):
    up = 673; D = np.zeros((6, 3)); loc = 666 + 136
    D[0, 0] = up * x["gos_ama_Z1"]; D[1, 0] = up * (1 - x["gos_ama_Z1"]); z4 = 666 * x["utt_Z4"] + 136 * x["kal_Z4"]; D[2, 0] = loc - z4
    n = x["nuw_res"]; D[3, 0] = z4 + n * x["nuw_Z4"]; D[5, 0] = n * x["nuw_Z6"]; D[4, 0] = n * (1 - x["nuw_Z4"] - x["nuw_Z6"])
    D[0, 2] = 623 * x["for_Z1"]; D[1, 2] = 623 * x["for_Z2"]; D[2, 2] = 623 - D[0, 2] - D[1, 2]
    rest = 4027 - 1538 - 623 - n; h = min(x["hydro_n"], rest); o = rest - h
    D[2, 1] = h * x["hydro_Z3"]; D[0, 1] = h * (1 - x["hydro_Z3"]) + o * x["other_Z1"]; D[1:5, 1] += o * (1 - x["other_Z1"]) / 4
    return D
G = lambda *f: np.array(f)[None, :, None]
def escape(x, T, u, alarm=False, text="sms", siren=None, tree=None, call=False, drills=False, lang=False, act_sms=None, follow=0.):
    """share that gets away, by zone and group"""
    ready = x["ready_median"] * np.exp(x["ready_sigma"] * u["z1"]) * (x["drill_ready_factor"] if drills else 1)
    walk = x["walk_median"] * np.exp(x["walk_sigma"] * u["z2"]) * np.where(u["im"] < x["immobile"], 4, 1)
    dr = G(x["drill_or"], x["drill_or"] ** x["drill_visitor_share"], 1.) if drills else 1.; la = G(x["lang_or"], x["lang_or"], x["lang_or_foreign"]) if lang else 1.
    works = (u["auto"] < x["p_auto_works"]) if alarm else np.zeros_like(u["auto"], bool)
    t0 = np.where(works, x["t_fast"], x["t_official"]); tk = np.where(works, x["t_fast"], x["t_known"]); a = x["act_sms"] if act_sms is None else act_sms; H = []
    def ch(r, reach, act, t): H.append(np.where((u[r] < reach) & (u["act"] < act), t, np.inf))
    if text == "sms": ch("r1", x["sms_reach"] * G(1, 1, x["sms_foreign_factor"]), odds(a, dr * la), t0 + x["sms_delay_mean"] * u["d1"])
    if text == "cb": ch("r1", x["cb_reach"], odds(a, x["cb_or"] * dr * la), t0 + x["cb_delay_min"])
    v = np.array([x["voice_reach_123"]] * 3 + [x["voice_reach_4"], x["voice_reach_5"], x["voice_reach_6"]])[:, None, None]
    ch("r2", v, odds(x["act_voice"], dr), tk + x["voice_delay_mean"] * u["d2"])
    if siren: ch("r3", x["siren_cover"], odds(x[siren], dr), t0)
    if call: ch("r3", x["call_reach"], odds(x["act_voice"], dr), t0 + x["call_delay"] * u["d3"])
    if tree:                                            # "border": starts when the border is hit, as in the original; "alarm": the 1-minute alarm starts it
        s = x["T1"] + x["tree_first_call"]; s = np.where(works, np.minimum(s, x["t_fast"] + x["tree_first_call"]), s) if tree == "alarm" else s
        ch("r4", np.where(u["tw"] < x["tree_works"], 1, 0) * x["tree_reach"] * G(1, x["tree_visitor_factor"], x["tree_foreign_factor"]), odds(x["act_voice"], dr), s + x["tree_delay_mean"] * u["d3"])
    heard = np.minimum.reduce(np.broadcast_arrays(*H)); 
    if follow:                                          # people who did not act go along with a neighbour who did (same zone), 3 minutes later
        i = np.roll(heard, 1, axis=2) + 3; heard = np.minimum(heard, np.where(u["fo"] < follow, i, np.inf))
    return (heard + ready + walk < T[:, None, None]).mean(2)
V = {  # name: (settings, compared with the real day)
 "alarm at 1 min, text (the report's 8 %)": dict(alarm=True), "all six changes (the report's 39 %)": dict(alarm=True, text="cb", siren="act_siren", tree="border", drills=True, lang=True),
 "phone tree alone": dict(tree="border"), "sirens alone": dict(siren="act_siren"), "cell broadcast alone": dict(text="cb"), "drills alone": dict(drills=True), "language alone": dict(lang=True),
 "alarm + cell broadcast": dict(alarm=True, text="cb"),
 "alarm by siren instead of text": dict(alarm=True, text=None, siren="act_siren"), "alarm by siren people know, instead of text": dict(alarm=True, text=None, siren="siren_act_known"),
 "alarm by automatic phone call instead of text": dict(alarm=True, text=None, call=True), "alarm + phone tree, tree waits for the border (original)": dict(alarm=True, tree="border"),
 "alarm + phone tree, alarm starts the tree": dict(alarm=True, tree="alarm"), "alarm by text, high share act (40-75 %)": dict(alarm=True, act_sms="act_high"),
 "alarm by text, neighbours follow": dict(alarm=True, follow="follow"), "all six, alarm starts the tree": dict(alarm=True, text="cb", siren="act_siren", tree="alarm", drills=True, lang=True)}
def run(n, people, seed, over={}):
    rng = np.random.default_rng(seed); J = {**I, **MORE, **over}; X, S, ST, P0m = [], [], [], []
    for _ in range(n):
        x = {k: rng.uniform(*v) for k, v in J.items()}; T = np.maximum.accumulate([x[f"T{j}"] for j in range(1, 7)]); D = deaths(x); sh = (6, 3, people)
        u = {k: rng.random(sh, np.float32) for k in ("r1", "r2", "r3", "r4", "act", "im", "fo")}; u.update({k: rng.exponential(1, sh) for k in ("d1", "d2", "d3")}); u.update({k: rng.standard_normal(sh) for k in ("z1", "z2")}); u["auto"], u["tw"] = rng.random((1, 1, people)), rng.random((1, 1, people))
        P0 = escape(x, T, u); row = []
        for s in V.values():
            s = {k: (x[v] if k in ("act_sms", "follow") else v) for k, v in s.items()}
            b = escape(x, T, u, follow=s["follow"]) if s.get("follow") else P0         # neighbours follow on the real day too
            row.append(1 - (D * (1 - escape(x, T, u, **s)) / np.maximum(1 - b, 1e-6)).sum() / D.sum())
        need = x["ready_median"] * np.exp(x["ready_sigma"] * u["z1"]) + x["walk_median"] * np.exp(x["walk_sigma"] * u["z2"]) * np.where(u["im"] < x["immobile"], 4, 1)
        a = x["t_fast"] + need >= T[:, None, None]; late = x["t_official"] + need >= T[:, None, None]
        ST.append([(D * a.mean(2)).sum() / 4027, (D * (late & ~a).mean(2)).sum() / 4027]); X.append([x[k] for k in J]); S.append(row)
    return pd.DataFrame(X, columns=list(J)), pd.DataFrame(S, columns=list(V)) * 100, np.array(ST) * 100
q = lambda v: (np.percentile(v, 5), np.median(v), np.percentile(v, 95))
if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000; R = []
    CATCH = {"p_auto_works": (.14, .62)}                    # netalarm: 6 of 17 caught, 95 % interval, instead of the assumed 0.7-1.0
    B = {t: run(n, 1000, 1, o) for t, o in (("gauge timing, 36-48 min", {}), ("UNU timing, about 2 h", UNU), ("gauge timing, alarm fires as often as measured in netalarm", CATCH))}
    for t, (X, S, ST) in B.items():
        for c in S: l, m, h = q(S[c]); R.append(dict(timing=t, change=c, median=m, p05=l, p95=h, p025=np.percentile(S[c], 2.5), p975=np.percentile(S[c], 97.5)))
        l, m, h = q(ST.sum(1)); print(t, "| (a)+(b) %.0f-%.0f median %.0f | (a) %.0f-%.0f (b) %.0f-%.0f" % (l, h, m, *np.percentile(ST[:, 0], [5, 95]), *np.percentile(ST[:, 1], [5, 95])))
        six = S[list(V)[:1] + ["cell broadcast alone", "language alone", "sirens alone", "drills alone", "phone tree alone"]].values; print("   alarm ranks first in %.1f %%" % (100 * (six.argmax(1) == 0).mean()))
    R = pd.DataFrame(R).round(1); R.to_csv(OUT + "/lastmile_variants.csv", index=False); print(R.to_string())
    X, S, _ = B["gauge timing, 36-48 min"]; W = []
    for c in list(V)[:2]:
        for k in I:
            lo, hi = X[k] <= X[k].quantile(1/3), X[k] >= X[k].quantile(2/3); W.append(dict(change=c, input=k, rank_corr=spearmanr(X[k], S[c])[0], median_low_third=S[c][lo].median(), median_high_third=S[c][hi].median()))
    W = pd.DataFrame(W); W["swing"] = W.median_high_third - W.median_low_third; W = W.reindex(W.swing.abs().sort_values(ascending=False).index).round(2); W.to_csv(OUT + "/lastmile_which_input.csv", index=False)
    for c in list(V)[:2]: print(W[W.change == c].head(7).to_string())
    x = {k: np.mean(v) for k, v in I.items()}; print("ceiling of the text alarm with unlimited time, middle values: reach x act x works = %.1f %%" % (100 * x["sms_reach"] * x["act_sms"] * x["p_auto_works"]))

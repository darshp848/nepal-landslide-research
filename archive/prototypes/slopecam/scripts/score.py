"""Adds up campaigns against the pass marks of docs/PASS_MARKS.md:  score.py work/a.json work/b.json ... [--name main]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trials import summary
from statistics import median

a = argparse.ArgumentParser(); a.add_argument("files", nargs="+"); a.add_argument("--name"); a = a.parse_args()
R = [json.load(open(f)) for f in a.files]
print("| method | distance | scatter of still zones, cm: middle, worst | 5 cm shifts found | with blind days | false MOVED episodes, each run | hidden pictures called blind | clear pictures called blind |")
print("|---|---|---|---|---|---|---|---|")
for k in ([a.name] if a.name else list(R[0]["logs"])):
    for d in sorted({r["dist"] for r in R}):
        s = [summary(r, k) for r in R if r["dist"] == d]
        t = lambda q: sum(x[q] for x in s)
        pc = lambda x, y: f"{x} of {y}" + (f" ({100 * x / y:.1f} %)" if y else "")
        print(f"| {k} | {d / 1000:.0f} km | {median(x['scatter_med'] for x in s):.2f}, {max(x['scatter_max'] for x in s):.2f} | {pc(t('found'), t('trials'))} | "
              f"{pc(t('all_found'), t('all_trials'))} | {', '.join(str(x['false']) for x in s)} | {pc(t('hidden_said'), t('hidden'))} | {pc(t('clear_wrong'), t('clear'))} |")

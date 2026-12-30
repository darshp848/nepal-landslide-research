"""recheck, item 1: the published days that rang falsely and were not in my random third (chosen BECAUSE they rang, so they say nothing about the rate, only whether each alarm is real).
usage: python va_alarm_days.py OUT.jsonl"""
import sys, multiprocessing as mp
from va_glue import *
from va_quiet import day, sample
if __name__ == "__main__":
    N = {n["case"]: n for n in json.load(open(PKT + "/netalarm/networks.json"))}; F = pd.read_csv(PKT + "/netalarm/false_level1.csv"); F = F[F.all_stations]; S = sample(); mine = set(zip(S.case, S.day))
    J = [(N[c], d) for c, d in sorted(set(zip(F.case, F.day)) - mine)]; print(len(J), "days"); R = []
    with mp.get_context("fork").Pool(4, maxtasksperchild=5) as p, open(sys.argv[1], "w") as out:
        for o in p.imap_unordered(day, J): out.write(json.dumps(o) + "\n"); R.append(o)
    a = sorted((o["case"], str(U(l["now"]))[:19]) for o in R for l in o.get("level1", [])); b = sorted((c, t[:19]) for c, d, t in zip(F.case, F.day, F.issued_utc) if (c, d) not in mine)
    print("published alarms", len(b), "mine", len(a), "identical to the second", len(set(a) & set(b))); print("only published", set(b) - set(a), "only mine", set(a) - set(b)); print([ (o["case"], o["day"], o["fail"], o.get("error")) for o in R if o["fail"] or o.get("error")])

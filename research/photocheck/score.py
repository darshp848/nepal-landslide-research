"""Scores the blind photo check. The rules below were written before anybody looked at a picture.

Usage: python score.py answers.csv key.csv

RULES
- Main number: share of places answered "Clear signs", flagged minus quiet, over the pairs in which both places could be seen.
- 95 % range: 10,000 draws of whole pairs with replacement.
- FITS: the difference is at least 20 points and its range lies above zero.
- NO DIFFERENCE SEEN: the difference is below 10 points. Everything else: UNDECIDED.
- Fewer than 60 usable pairs: too few, no verdict.
- "Clear signs" and "Possible signs" together are reported beside it, never as the verdict.
- The check says what kind of ground the finds sit on. It never takes a slope off the list, because nobody can see 2 cm a year in a picture.
"""
import csv
import random
import sys

ans = {r["Place"].strip().zfill(3): r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))}
key = list(csv.DictReader(open(sys.argv[2], encoding="utf-8-sig")))
pairs = {}
for k in key:
    a = ans.get(k["number"], {}).get("Signs of a moving slope", "").strip().lower()
    pairs.setdefault(k["pair"], {})[k["kind"]] = a
done = [p for p in pairs.values() if all(p.get(k, "").startswith(("clear", "possible", "no ")) for k in ("flagged", "quiet"))]
print("pairs in which both places were seen:", len(done), "of", len(pairs))
if len(done) < 60:
    sys.exit("too few pairs, no verdict")


def diff(ps, words):
    return 100 * (sum(p["flagged"].startswith(words) for p in ps) - sum(p["quiet"].startswith(words) for p in ps)) / len(ps)


rng = random.Random(1)
for name, words in (("Clear signs", ("clear",)), ("Clear or possible signs", ("clear", "possible"))):
    f, q = (100 * sum(p[k].startswith(words) for p in done) / len(done) for k in ("flagged", "quiet"))
    d = sorted(diff([rng.choice(done) for _ in done], words) for _ in range(10000))
    lo, hi = d[249], d[9749]
    print(f"{name}: flagged {f:.0f} %, quiet {q:.0f} %, difference {f - q:.0f} points ({lo:.0f} to {hi:.0f})")
    if words == ("clear",):
        verdict = "FITS" if f - q >= 20 and lo > 0 else "NO DIFFERENCE SEEN" if f - q < 10 else "UNDECIDED"
print("verdict:", verdict, "(it says nothing about whether a single slope is still)")

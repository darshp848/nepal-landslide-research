#!/usr/bin/env python3
"""Adds up the lines that sim/judge prints and compares them with the pass marks in docs/PASS_MARKS.md."""
import collections
import math
import sys

SETS = ["mobile", "mobile+nano", "mobile+iridium", "mobile+nano+iridium", "all four"]
LINKS = ["mobile", "nano", "iridium", "starlink"]


def fields(words):
    return {k: float(v) for k, v in (w.split("=") for w in words if "=" in w)}


def share(good, n):
    """Share in % and its 95 % interval (Wilson)."""
    if n == 0:
        return "no cases"
    p, z = good / n, 1.96
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    d = 1 + z * z / n
    return f"{good}/{n} = {100 * p:.2f} % (95 % interval {100 * (mid - half) / d:.2f} to {100 * (mid + half) / d:.2f})"


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))] if v else float("nan")


def main():
    rows = collections.defaultdict(list)
    fails = []
    for path in sys.argv[1:]:
        for line in open(path):
            w = line.split()
            if not w:
                continue
            if w[0] == "C" and w[1] == "fail":
                fails.append(line.strip())
            rows[w[0] + (w[1] if w[0] == "C" else "")].append(fields(w[1:]))
    ok = True

    def mark(name, passed, text):
        nonlocal ok
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {text}")

    total = collections.Counter()
    for r in rows["W"]:
        for k, v in r.items():
            total[k] = max(total[k], v) if k in ("wear", "on_worst") else total[k] + v
    if rows["A"]:
        a = rows["A"]
        counted = [r for r in a if r["powered"] and r["up"] >= 1]
        good = [r for r in counted if 0 <= r["delay"] <= 60]
        mark("1 within 60 s with a link up", len(good) >= 0.99 * len(counted), share(len(good), len(counted)))
        unheard = sum(r["delay"] < 0 and not r["heard"] for r in a)
        never = sum(r["delay"] < 0 for r in a) - unheard
        mark("2a nothing lost, random cuts", never == 0 and total["lost"] == 0,
             f"{len(a)} alarms, {never} heard by the box but never arrived; {unheard} NEVER HEARD: no alarm frame got through while the box had power; {total['stored']:.0f} stored items, {total['lost']:.0f} lost; {total['cuts']:.0f} power cuts")
        print("\nDelay of counted alarms, s: " + ", ".join(f"{n} {pct([r['delay'] if r['delay'] >= 0 else 1e9 for r in counted], q):.1f}"
              for n, q in (("median", .5), ("95 %", .95), ("99 %", .99), ("worst", 1))))
        print("\n| Links | Counted | Within 60 s | Median s | 99 % s |\n|---|---|---|---|---|")
        for s, name in enumerate(SETS):
            c = [r for r in counted if r["set"] == s]
            g = sum(0 <= r["delay"] <= 60 for r in c)
            if c:
                print(f"| {name} | {len(c)} | {100 * g / len(c):.2f} % | {pct([r['delay'] for r in c], .5):.1f} | {pct([r['delay'] for r in c], .99):.1f} |")
        print("\n| Only this network up | Counted | Within 60 s |\n|---|---|---|")
        for i, name in enumerate(LINKS):
            c = [r for r in counted if r["mask"] == 1 << i]
            if c:
                print(f"| {name} | {len(c)} | {100 * sum(0 <= r['delay'] <= 60 for r in c) / len(c):.2f} % |")
        cut = [r for r in a if not r["powered"]]
        none = [r for r in a if r["powered"] and r["up"] == 0]
        print(f"\nNot counted: {len(cut)} with the power away within 60 s (of these {sum(0 <= r['delay'] <= 60 for r in cut)} arrived within 60 s all the same, "
              f"slowest {max([r['delay'] for r in cut], default=0) / 3600:.1f} h), {len(none)} without any network (slowest {max([r['delay'] for r in none], default=0) / 3600:.1f} h).")
    if rows["W"]:
        mark("\n3 no wrong siren", total["siren_wrong"] == 0,
             f"{total['siren_wrong']:.0f} wrong of {total['siren_starts']:.0f} starts; {total['replayed']:.0f} replayed, {total['forged']:.0f} forged, {total['damaged']:.0f} damaged frames sent")
        mark("6 siren within 2 s", total["siren_late"] == 0, f"{total['siren_late']:.0f} late or missing of {total['siren_due']:.0f} frames that called for it; {total['resumed']:.0f} went on after a cut")
        mark("  the siren stops", total["too_long"] == 0, f"{total['too_long']:.0f} s of ringing beyond the siren time after the last true reason")
        if total["calls"]:
            print(f"      siren on within 2 s of the FIRST frame that met the rule: {share(int(total['quick']), int(total['calls'] + total['never']))}; "
                  f"later than 11 s: {total['slow10']:.0f}; worst {total['on_worst']:.0f} s; not at all before a power cut: {total['never']:.0f}")
        months = total["hours"] / 720 * 5
        print(f"      living units called dead: {total['false_silent']:.0f} in {months:.1f} unit-months, {total['false_silent'] / months:.2f} per unit and month")
        if rows["D"]:
            mark("7 living units called dead", total["false_silent"] <= months, "at most 1 per unit and month")
        print(f"      doubles at the receiver {total['doubles']:.0f}, two numbers for one line {total['renamed']:.0f}, bad lines {total['bad_lines']:.0f}, "
              f"damaged packets refused {total['bad_packets']:.0f}, most erases of one sector {total['wear']:.0f}")
        for i, n in enumerate(LINKS):
            if total[f"packets{i + 1}"]:
                print(f"      {n}: {total[f'bytes{i + 1}'] / total['hours'] * 24 / 1000:.0f} kB a day averaged over all worlds")
        ok = ok and total["renamed"] == 0 and total["bad_lines"] == 0
    if rows["Crun"]:
        mark("2b power cut at every byte", not fails, f"{len(rows['Crun'])} runs, {sum(r['cuts'] > 1 for r in rows['Crun'])} of them with a second cut, {len(fails)} failed")
        for f in fails[:10]:
            print("     ", f)
    if rows["D"]:
        first, last = {}, {}
        for r in rows["D"]:
            first.setdefault(r["seed"], r["rss_kb"])
            last[r["seed"]] = r["rss_kb"]
        grow = max(last[s] - first[s] for s in first)
        mark("4 memory after the last day", grow <= 64, f"largest growth {grow:.0f} kB in {len(first)} runs of {max(r['day'] for r in rows['D']):.0f} days")
    if rows["X"]:
        x = rows["X"]
        c = [r for r in x if r["powered"] and r["up"] >= 1]
        good = [r for r in c if 0 <= r["delay"] <= 1500]
        mark("5 dead unit within 25 min", len(good) == len(c), share(len(good), len(c)) + f", slowest {max(r['delay'] for r in c) / 60:.1f} min; "
             f"not counted: {len(x) - len(c)}, never reported {sum(r['delay'] < 0 for r in x)}")
    print("\nall marks in this summary passed" if ok else "\nNOT ALL PASSED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

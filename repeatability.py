"""Descriptive sensitivity checks on a frozen tabular export. Python 3.10+, no packages."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent / "results"


def load(name):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def eligible(r):
    # Original definition of the two-period comparison population.
    return all(r[k] == "1" for k in (
        "ice_free", "early_quality", "late_quality", "early_limit", "late_limit", "early"
    ))


def rate(rows):
    return sum(r["late"] == "1" for r in rows) / len(rows)


def describe(rows):
    return f'{sum(r["late"] == "1" for r in rows)}/{len(rows)} ({rate(rows):.1%})'


def split(rows):
    return [[r for r in rows if r["decision"] == d] for d in ("fail", "pass")]


def difference(rows):
    fail, passed = split(rows)
    return 100 * (rate(fail) - rate(passed))


def report(label, rows):
    fail, passed = split(rows)
    print(f"{label}: fail {describe(fail)}, pass {describe(passed)}, "
          f"gap {difference(rows):+.1f} percentage points")


def standardize(rows, key):
    # Apply the same stratum weights to both groups. Exclude strata missing a group.
    cells = defaultdict(list)
    for r in rows:
        cells[key(r)].append(r)
    common = [v for v in cells.values() if all(split(v))]
    total = sum(map(len, common))
    check(total > 0, "No shared strata")
    return total, sum(len(v) * difference(v) for v in common) / total


def main():
    rows = load("radar_screen.csv")
    screen = [r for r in rows if r["screen"] == "1"]
    sites = {r["site"]: r for r in rows if r["site"]}
    check(len(rows) == 11401 and len(screen) == 811, "Unexpected screen size")
    check(sum(r["prior_search_absent"] == "1" for r in rows) == 9073, "Catalog count")
    check(len(sites) == sum(bool(r["site"]) for r in rows) == 195, "Site IDs")
    check(all(r["basis"] == "72-96" and r["decision"] == "pass" and r["screen"] == "1"
              for r in sites.values()), "Invalid 195-site subset")
    check(all(r["repeat"] == "" or
              (r["early"] == "1" and (r["repeat"], r["late"]) in
               {("yes", "1"), ("no", "0")}) for r in screen), "Inconsistent repeat flag")
    pop = load("population.csv")
    check(len(pop) == 195 and {r["site"] for r in pop} == set(sites), "Population join")
    check(all(float(r["cm_yr"]) == float(sites[r["site"]]["long_cm_y"]) for r in pop),
          "Radar estimate mismatch")
    print("Screen decisions:", sorted(Counter((r["basis"], r["decision"])
                                               for r in screen).items()))
    print("195 patch centers in Nepal:", sum(r["center_in_nepal"] == "1" for r in sites.values()))
    print("Seven optical centers in Nepal:", sum(sites[r["site"]]["center_in_nepal"] == "1"
                                                 for r in pop if r["selected"] == "True"))
    first = [r for r in rows if eligible(r)]
    print("All eligible early flags repeated:", describe(first))
    for flag in ("1", "0"):
        print(f"  all_years={flag}:", describe([r for r in first if r["all_years"] == flag]))
    decided = [r for r in screen if r["decision"] in ("pass", "fail")]
    report("Recorded repeat, pooled", [r for r in decided if r["repeat"]])
    strict = [r for r in decided if eligible(r)]
    report("Eligible, pooled", strict)
    report("Eligible, 36-60 days", [r for r in strict if r["basis"] == "36-60"])
    long = [r for r in strict if r["basis"] == "72-96"]
    report("Eligible, 72-96 days", long)
    for group in split(long):
        values = [float(r["closure_cm_y"]) for r in group if r["closure_cm_y"]]
        print(f'  {group[0]["decision"]}: median signed closure {median(values):.2f} '
              f'cm/yr ({len(values)}/{len(group)} observed)')
    omit = [difference([r for r in long if r["block"] != b])
            for b in sorted({r["block"] for r in long})]
    print(f"Omitting one of {len(omit)} blocks: {min(omit):+.1f} to {max(omit):+.1f} points")
    # Exploratory diagnostics, not independent validation or causal adjustments.
    for name, key in [
        ("block", lambda r: r["block"]),
        ("track", lambda r: r["track"]),
        ("short rate in 1 cm/yr bins", lambda r: int(float(r["short_cm_y"]) // 1)),
        ("block and track", lambda r: (r["block"], r["track"])),
    ]:
        n, diff = standardize(long, key)
        print(f"Shared {name} strata: {n}/{len(long)}, gap {diff:+.1f} points")


if __name__ == "__main__":
    main()

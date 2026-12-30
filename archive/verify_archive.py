"""Recount historical measurements using only Python 3.10+ and the published tables."""
from pathlib import Path
import csv
from collections import Counter
from statistics import mean

BASE = Path(__file__).resolve().parent


def rows(name):
    with (BASE / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: got {actual!r}, expected {expected!r}")
    print(f"{label}: {expected}")


def candidate_table():
    states = rows("data/results/fillcat/states.csv")
    check(len(states), 11401, "Terrain units")
    new = [r for r in states if r["old_was_unsearched"] == "True"]
    check(len(new), 9073, "No earlier search in catalog")
    check(dict(Counter(r["search_state"] for r in new)),
          {"moving": 811, "no motion above X": 4559, "searched, not measurable": 3379,
           "not observable": 314, "not yet examined": 10}, "Recorded search states")
    flags = {r["unit_id"] for r in new if r["in_811"] == "True"}
    check(len(flags), 811, "Regional flags")
    patches = rows("cloud/patches/patches.csv")
    flagged = [r for r in patches if r["kind"] == "flagged"]
    check(len(flagged), 233, "Long-interval flags")
    check(all(r["unit_id"] in flags for r in flagged), True, "Flagged units linked")
    quiet = [r for r in patches if r["kind"] == "quiet"]
    check((len(quiet), sum(r["too_close"] == "yes" for r in quiet)),
          (465, 134), "Comparison patches and those too close to flags")
    sites = {r["patch_id"]:r for r in flagged if r["survives_any_year_left_out"] == "yes"}
    check(len(sites), 195, "Candidates")
    pop = {r["site"]:r for r in rows("../results/population.csv")}
    audit = {r["patch_id"]:r for r in rows("review/patch-audit.csv")}
    check(sites.keys() == pop.keys() == audit.keys(), True, "Same IDs in all three tables")
    check(sum(r["in_nepal"] == "True" for r in audit.values()), 36, "Centers in Nepal")
    result = []
    for site, r in sorted(sites.items()):
        s, u = pop[site], audit[site]
        result.append(dict(site=site, unit_id=r["unit_id"], latitude=r["centre_lat"],
                           longitude=r["centre_lon"], center_region="Nepal" if u["in_nepal"]=="True" else "Southern Tibet",
                           terrain_label=s["ground"], model_cm_per_year=s["cm_yr"],
                           seven_site_study=s["selected"], ten_site_study=u["audit_priority"],
                           interpretation="unconfirmed"))
    return result


def other_studies():
    check(len(rows("data/results/episodes/slopes.csv")), 122, "Slope and glacier records")
    special = [r for r in rows("data/results/episodes/episodes.csv")
               if r["category"] == "exceptional" and r["include"] == "yes"]
    check(len(special), 76, "Exceptional speed-ups")
    check(dict(Counter(r["outcome"] for r in special)),
          {"slowed down":46, "fell":6, "part fell":3, "still fast":2, "cannot tell":19},
          "Outcomes in the assembled sample")
    cases = [r for r in rows("data/results/sixfold/cases.csv")
             if r["variant"] == "primary" and r["level"] == "6"]
    events = [r for r in cases if r["panel"]=="new" and r["judged"]=="True"]
    controls = [r for r in cases if r["panel"]=="control"]
    for group, expected in [(events,(9,17)),([r for r in events if r["place"] not in {"Vajont","Stampa"}], (7,15))]:
        check((sum(int(r["warn7"]) for r in group), len(group)), expected, "Warnings 7–90 days ahead")
    check((len(controls),round(mean(float(r["per_year"]) for r in controls),2)),
          (8,3.94), "Comparison slopes and mean false starts per slope-year")
    check(sum(int(r["false_starts"]) for r in controls),386,"Total false starts")
    sim = {r["system"]:round(float(r["warned_7d"]),2)
           for r in rows("data/results/calmgrid/grid_result.csv") if r["scenario"]=="base"}
    check((sim["sat"],sim["two"],sim["ground"]),(10.83,38.33,64.73),
          "Simulated seven-day warning percentages under base assumptions")
    net = [r for r in rows("cloud/netalarm/netalarm_cases.csv") if r["main_result"]=="True"]
    delays = [float(r["a_delay_s"]) for r in net if r["a_caught"]=="True"]
    check((len(net),sum(t<=60 for t in delays),sum(t<=300 for t in delays)),
          (17,3,6), "Seismic cases, within one minute, within five minutes")
    check(dict(Counter(r["what"] for r in rows("prototypes/collapsedb/out/collapses.csv"))),
          {"collapse":1172,"false_warning":3}, "Database record types")


if __name__ == "__main__":
    check(candidate_table() == rows("candidates.csv"),True,"Public candidate crosswalk")
    other_studies()
    print("Table checks passed. No raw sensor measurements or field outcomes were revalidated.")

"""Pass marks W1 to W4 against the live public list. Definitions: PASSMARKS.md. Writes results/watch_marks.json and results/passes.csv."""
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from slopewatch import config, watch
from slopewatch.sources import nisar

OUT = Path(__file__).parent / "results"


def main():
    c = config.load()
    files, unread = nisar.list_files(c.corridor("central_nepal").box, datetime.fromisoformat(c.watch["since"]).replace(tzinfo=timezone.utc))
    now = datetime.now(timezone.utc)
    ps = watch.passes(files)
    urgent = [f for f in files if f.urgent and f.image_start.strftime("%Y-%m-%d") <= "2026-12-21"]
    first = next((p.day for p in ps if p.urgent), None)
    pause = [p for p in ps if "2026-09-28" <= p.day <= "2026-10-25"]
    since = [p for p in ps if "2026-10-30" <= p.day <= "2026-12-21"]
    med = watch.median_delay_h(urgent)
    n = sum(p.urgent for p in since)
    r = dict(counted_at=now.isoformat(timespec="seconds"), files=len(files), names_not_read=unread,
             W1=dict(value=first, passed=first == "2026-08-28"),
             W2=dict(value=[p.day for p in pause if p.urgent], passes_in_that_time=len(pause), passed=bool(pause) and not any(p.urgent for p in pause)),
             W3=dict(value=round(med, 2) if med else None, files=len(urgent), passed=bool(med) and 9.3 <= med <= 10.3),
             W4=dict(value=f"{n} of {len(since)}", not_urgent=[f"{p.day} track {p.track}" for p in since if not p.urgent], passed=(n, len(since)) == (20, 22)),
             variants=dict(
                 urgent_delay_by_level={f"level {k}": dict(files=len(d), median_h=round(watch.median_delay_h(d), 2), quickest_h=round(min(f.delay_h for f in d), 2), slowest_h=round(max(f.delay_h for f in d), 2))
                                        for k in (0, 1, 2) if (d := [f for f in urgent if f.level == k])},
                 urgent_files_published_since_the_count=[f.name for f in files if f.urgent and f.published.strftime("%Y-%m-%d") >= "2026-12-24"],
                 urgent_files_with_images_after_21_december=sum(f.urgent and f.image_start.strftime("%Y-%m-%d") > "2026-12-21" for f in files),
                 urgent_files_by_day=dict(sorted(Counter(f.image_start.strftime("%Y-%m-%d") for f in files if f.urgent).items()))))
    OUT.mkdir(exist_ok=True)
    (OUT / "watch_marks.json").write_text(json.dumps(r, indent=1) + "\n")
    with open(OUT / "passes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "track", "direction", "urgent", "urgent_files", "normal_files", "median_delay_urgent_h", "median_delay_normal_level2_h"])
        for p in ps:
            u, m = [x for x in p.files if x.urgent], [x for x in p.files if not x.urgent and x.level == 2]
            fmt = lambda d: "" if not d else round(watch.median_delay_h(d), 1)  # noqa: E731
            w.writerow([p.day, p.track, p.direction, p.urgent, len(u), sum(not x.urgent for x in p.files), fmt(u), fmt(m)])
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()

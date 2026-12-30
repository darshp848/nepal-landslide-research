"""Turns a list of files into passes, delays and what is late. Knows nothing about any one satellite."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import median

SAME_FLIGHT = timedelta(minutes=30)
WANTED = ("GSLC", "GCOV", "GOFF", "GUNW")  # level 2 products a complete pass has; the last two compare two images and come later


@dataclass(frozen=True)
class FileRecord:
    name: str
    satellite: str
    level: int
    urgent: bool
    product: str
    track: str
    direction: str       # A: flying north, D: flying south
    frame: str
    image_start: datetime  # newest image in the file
    image_end: datetime
    older_image: datetime | None  # first image of a pair
    published: datetime
    url: str

    @property
    def delay_h(self):
        return (self.published - self.image_end).total_seconds() / 3600


@dataclass
class Pass:
    track: str
    direction: str
    start: datetime
    files: list = field(default_factory=list)

    @property
    def day(self):
        return self.start.strftime("%Y-%m-%d")

    @property
    def urgent(self):
        return any(f.urgent for f in self.files)

    @property
    def normal(self):
        return any(not f.urgent for f in self.files)


@dataclass
class TrackStatus:
    track: str
    direction: str
    last: Pass
    next_due: datetime
    state: str           # "not yet due", "waiting", "urgent file late" (a normal one may still come) or "overdue"
    limit_h: float
    skipped: list        # days on which a repeat should have come and none is public
    missing: dict        # day -> normal level 2 files still not public, as "GOFF (frame 016)"


def passes(files):
    """One flight over one track. Raw (level 0) files are left out: they cover more ground than the images."""
    out = []
    for f in sorted((f for f in files if f.level in (1, 2)), key=lambda f: (f.track, f.image_start)):
        if out and out[-1].track == f.track and f.image_start - out[-1].start < SAME_FLIGHT:
            out[-1].files.append(f)
        else:
            out.append(Pass(f.track, f.direction, f.image_start, [f]))
    return sorted(out, key=lambda p: (p.start.date(), p.track))


def median_delay_h(files):
    d = [f.delay_h for f in files]
    return median(d) if d else None


def track_status(files, w, now):
    step, out = timedelta(days=w["repeat_days"]), {}
    by = {}
    for p in passes(files):
        by.setdefault(p.track, []).append(p)
    for tr, ps in sorted(by.items()):
        ps.sort(key=lambda p: p.start)
        full, n = [p for p in ps if any(f.level == 2 for f in p.files)], w["urgent_expected_after"]
        last, limit = (full or ps)[-1], w["normal_late_hours"]
        due = last.start + step
        late = (now - due).total_seconds() / 3600
        urgent_usual = len(full) >= n and all(p.urgent for p in full[-n:])
        state = "not yet due" if late < 0 else "overdue" if late > limit else "urgent file late" if urgent_usual and late > w["urgent_late_hours"] else "waiting"
        skipped = []
        for a, b in zip(ps, ps[1:]):
            skipped += [(a.start + k * step).strftime("%Y-%m-%d") for k in range(1, round((b.start - a.start) / step))]
        # asked only for what this track has delivered before, so a file never made here is not called missing
        missing, usual = {}, set()
        for p in ps:
            usual |= {(f.product, f.frame) for f in p.files if f.product in WANTED}
            have, age = {(f.product, f.frame) for f in p.files if not f.urgent}, (now - p.start).total_seconds() / 3600
            m = [f"{k} (frame {fr})" for k in WANTED for fr in sorted(fr for q, fr in usual if q == k)
                 if (k, fr) not in have and age > w["pair_late_hours" if k in ("GOFF", "GUNW") else "normal_late_hours"]]
            if m:
                missing[p.day] = m
        out[tr] = TrackStatus(tr, last.direction, last, due, state, limit, skipped, missing)
    return out

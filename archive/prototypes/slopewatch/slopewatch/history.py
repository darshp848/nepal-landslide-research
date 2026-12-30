"""Small local memory: every file ever seen for a corridor. Needed because NASA keeps urgent files for 30 days only."""
import csv
import os
from collections import namedtuple
from dataclasses import fields
from datetime import datetime
from pathlib import Path

from .watch import FileRecord

Change = namedtuple("Change", "new gone")
COLS = [f.name for f in fields(FileRecord)] + ["first_seen", "gone_since"]
TIMES = ("image_start", "image_end", "older_image", "published")


class History:
    def __init__(self, path):
        self.path, self.rows = Path(path), {}
        if self.path.exists():
            with open(self.path, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    for k in TIMES:
                        r[k] = datetime.fromisoformat(r[k]) if r[k] else None
                    r["level"], r["urgent"] = int(r["level"]), r["urgent"] == "True"
                    self.rows[r["name"]] = r

    def update(self, files, now):
        stamp = now.isoformat(timespec="seconds")
        new, listed = [], {f.name for f in files}
        for f in files:
            old = self.rows.get(f.name)
            if old is None:
                new.append(f.name)
            self.rows[f.name] = {k: getattr(f, k) for k in COLS[:-2]} | dict(first_seen=old["first_seen"] if old else stamp, gone_since="")
        gone = [n for n, r in self.rows.items() if n not in listed and not r["gone_since"]]
        for n in gone:
            self.rows[n]["gone_since"] = stamp
        return Change(new, gone)

    def files(self):
        return [FileRecord(**{k: r[k] for k in COLS[:-2]}) for r in self.rows.values()]

    def gone(self):
        return {n for n, r in self.rows.items() if r["gone_since"]}

    def save(self):
        """Call this last: a file counts as told only once its report is written."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_suffix(".part")
        with open(part, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            for r in self.rows.values():
                w.writerow({k: (v.isoformat() if isinstance(v, datetime) else "" if v is None else v) for k, v in r.items()})
        os.replace(part, self.path)

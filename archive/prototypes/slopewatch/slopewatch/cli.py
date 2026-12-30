"""Command line. See README.md."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config, fetch, goff, history, madeup, measure, report
from .sources import get_source


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        """The usual message repeats what was typed; somebody may have typed a token."""
        self.exit(2, f"{self.format_usage()}slopewatch: these arguments do not fit; see --help\n")


def parser():
    p = _Parser(prog="slopewatch", description="Says when a new radar satellite image of a corridor is public and what moved. Not a warning system.")
    p.add_argument("--settings", default=str(config.DEFAULT))
    p.add_argument("--data", default="slopewatch_data", help="folder for history, downloads and reports")
    s = p.add_subparsers(dest="command", required=True)
    q = s.add_parser("check", help="read the public list (no login) and write the reports")
    q.add_argument("--corridor", action="append", help="id from the settings; default: all")
    q = s.add_parser("measure", help="read downloaded GOFF files and measure the listed areas")
    q.add_argument("--corridor", required=True)
    q.add_argument("files", nargs="+")
    q = s.add_parser("fetch", help="download a file with your own token (from EARTHDATA_TOKEN or EARTHDATA_TOKEN_FILE)")
    q.add_argument("file", help="file name from a report, or its https address")
    q = s.add_parser("madeup", help="write a made-up GOFF file to try the movement step")
    q.add_argument("path")
    q.add_argument("--shift-cm", type=float, default=50)
    return p


def _results(data, cid):
    f = data / "measured" / f"{cid}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else dict(readings=[], failed=[])


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def _load(data, c):
    """History and state of a corridor. If its box was redrawn, the old memory is set aside, not mixed in."""
    h, f = data / "history" / f"{c.id}.csv", data / "history" / f"{c.id}.state.json"
    st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if st and st["box"] != c.box:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        for p in (h, f):
            if p.exists():
                p.rename(p.with_name(f"earlier-box-{stamp}-{p.name}.old"))
        st = {}
    return history.History(h), st, f


def _page(data, c, cfg, h, st):
    m = _results(data, c.id)
    _write(data / "reports" / f"{c.id}.md", report.page(c, h.files(), cfg.watch, datetime.fromisoformat(st["checked_at"]) if st else None, st.get("new", []),
                                                         m["readings"], st.get("unread", []), h.gone(), m["failed"], st.get("first", False)))


def check(a, cfg, data):
    src = get_source(cfg.watch["satellite"])
    since = datetime.fromisoformat(cfg.watch["since"]).replace(tzinfo=timezone.utc)
    for c in [cfg.corridor(i) for i in a.corridor] if a.corridor else cfg.corridors:
        files, unread = src.list_files(c.box, since)
        now = datetime.now(timezone.utc)
        h, _, f = _load(data, c)
        first = not h.rows
        st = dict(first=first, checked_at=now.isoformat(timespec="seconds"), box=c.box, new=h.update(files, now).new, unread=unread)
        _page(data, c, cfg, h, st)
        _write(f, json.dumps(st))
        h.save()  # last, so that news are told again if anything above failed
        print(f"{c.name}: {len(st['new'])} new files, report in {data / 'reports' / (c.id + '.md')}")
    return 0


def measure_files(a, cfg, data):
    c, code = cfg.corridor(a.corridor), 0
    if not c.areas:
        print("No area is listed for this corridor.")
        return 1
    m = _results(data, c.id)
    key = lambda r: (r["area"], str(r["outline"]), r["granule"], r["direction"], r["first"], r["second"])  # noqa: E731
    for path in a.files:
        name = Path(path).name
        for area in c.areas:
            m["failed"] = [f for f in m["failed"] if (f["file"], f["area"]) != (name, area.id)]
            try:
                r = measure.to_dict(measure.measure_file(path, area, cfg.measure, c.areas))
            except goff.NotUsable as e:
                m["failed"].append(dict(file=name, area=area.id, why=str(e)))
                print(f"{name}, {area.name}: not measured, {e}")
                code = 1
            else:
                m["readings"] = [q for q in m["readings"] if key(q) != key(r)] + [r]
                print("\n".join([f"{name}, {area.name}:"] + report._reading(r)))
            _write(data / "measured" / f"{c.id}.json", json.dumps(m, indent=1))
    h, st, _ = _load(data, c)
    _page(data, c, cfg, h, st)
    return code


def fetch_file(a, data):
    url = a.file
    if "://" not in url:
        name = url.removesuffix(".h5")
        found = {r["url"] for f in (data / "history").glob("*.csv") for r in history.History(f).rows.values() if r["name"] == name and r["url"] and not r["gone_since"]}
        if not found:
            raise fetch.FetchError("this name is not in the local history, or NASA has removed it; run 'check' first")
        url = found.pop()
    print(f"Stored {fetch.download(url, data / 'files')}")
    return 0


def main(argv=None):
    a = parser().parse_args(argv)
    data = Path(a.data)
    try:
        if a.command == "madeup":
            madeup.write(a.path, madeup.scene(3, shift_range_cm=a.shift_cm, outline=config.load(a.settings).corridor("bhotekoshi_trishuli").areas[0].outline))
            print(f"Wrote {a.path}. Its contents are invented.")
            return 0
        if a.command == "fetch":
            return fetch_file(a, data)
        cfg = config.load(a.settings)
        return check(a, cfg, data) if a.command == "check" else measure_files(a, cfg, data)
    except (KeyError, ValueError, NotImplementedError) as e:
        print(f"slopewatch: {e.args[0] if e.args else e}", file=sys.stderr)
        return 2
    except (OSError, fetch.FetchError) as e:
        print(f"slopewatch: {e}", file=sys.stderr)
        return 3

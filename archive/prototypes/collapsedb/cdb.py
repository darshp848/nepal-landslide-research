#!/usr/bin/env python3
"""Collapse list: one command per job. Needs Python 3.9 or newer and nothing else.

  python3 cdb.py again              how many collapses per year at places that failed before
  python3 cdb.py station            which had an open seismic station within 20 km
  python3 cdb.py images             which were found only in images
  python3 cdb.py summary            what is in the list

  python3 cdb.py check [FILE.csv]   checks the list, or a file you filled in
  python3 cdb.py add FILE.csv       checks your collapse, looks for doubles, puts it into the list
  python3 cdb.py doubles            pairs of different lists that a person should judge

  python3 cdb.py build              makes the list again from sources/ (about 5 seconds)
  python3 cdb.py export             writes out/: CSV, GeoJSON, web page, additions for the other lists
  python3 cdb.py roundtrip          writes the list out, reads it in again and compares
"""
import shutil
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import ask, build, doubles, files, model  # noqa: E402

LIST = model.ROOT / "data" / "records.jsonl"


def show(problems):
    for rid, texts in problems.items():
        print(f"\n{rid}: REFUSED")
        for t in texts:
            print("  - " + t)


def load(path):
    """A filled-in CSV; fields not given become not_known."""
    try:
        raw = files.from_csv(Path(path).read_text(encoding="utf-8-sig"))
    except OSError:
        sys.exit(f"There is no file {path} that can be read.")
    except UnicodeDecodeError:
        sys.exit("The file is not saved as UTF-8 text. Save it from the spreadsheet as 'CSV UTF-8'.")
    except files.Unreadable as e:
        sys.exit(str(e))
    return [model.record(r["id"], r["fields"]) for r in raw]


def check(args):
    recs = load(args[0]) if args else files.read(LIST)
    bad = model.check_all(recs)
    show(bad)
    values = [g for r in recs for f in r["fields"].values() for g in [f] + f.get("others", []) if f["status"] in ("known", "looked_none")]
    print(f"\n{len(recs)} records, {len(values)} values. Refused: {len(bad)}. Values without a source: {sum(not g.get('source') for g in values)}.")
    return 1 if bad else 0


def add(args):
    if not args:
        print("Name the file you filled in, for example: python3 cdb.py add examples/one_collapse.csv")
        return 1
    new, old = load(args[0]), files.read(LIST)
    bad = model.check_all(new)
    taken = {r["id"] for r in old}
    for r in new:
        if r["id"] in taken:
            bad.setdefault(r["id"], []).append("This id is already in the list. Choose another one, or correct the old record instead.")
    if bad:
        show(bad)
        print("\nNothing was added.")
        return 1
    ks = [doubles.key(r) for r in old]
    found = False
    for i, r in enumerate(new):
        k = doubles.key(r)
        for q in ks + [doubles.key(x) for x in new[:i]]:
            c = doubles.compare(k, q, doubles.SETTINGS["add"])
            if c is not None:
                found = True
                o = next(x for x in old + new if x["id"] == q["id"])
                print(f"{r['id']} may be the same as {q['id']}: {model.val(o, 'name')}, {model.val(o, 'date_latest')}")
    if found and "--really-new" not in args:
        print("\nPlease compare. If it is the same collapse, do not add it. If it is another one, run the command again with --really-new.\nNothing was added.")
        return 1
    folder = model.ROOT / "data" / "added"
    folder.mkdir(exist_ok=True)
    shutil.copy(args[0], folder / (new[0]["id"] + ".csv"))
    print("Accepted: " + ", ".join(r["id"] for r in new))
    return make([])


def make(args):
    r = build.build()
    show(r["refused"])
    print(f"{r['rows']} source rows, {r['joined']} joined with another list, {sum(r['left'].values())} left out, {len(r['refused'])} refused -> {r['records'] - len(r['refused'])} records")
    if r["to_judge"]:
        print(f"{r['to_judge']} pairs wait for a person: python3 cdb.py doubles")
    return 1 if r["refused"] else 0


def judge(args):
    print((model.ROOT / "data" / "ask.csv").read_text())
    print("Write same or different with a reason into sources/decisions.csv, then build again.")


def roundtrip(args):
    recs = files.read(LIST)
    a = files.dumps(recs)
    b = files.dumps(files.from_csv(files.to_csv(recs)))
    c = files.dumps(files.from_geojson(files.to_geojson(recs)))
    raw = LIST.read_text(encoding="utf-8")
    ok = raw == a == b == c
    print(f"file as stored = read and written: {raw == a}\nthrough CSV unchanged: {a == b}\nthrough GeoJSON unchanged: {a == c}")
    return 0 if ok else 1


def export(args):
    from core import giveback, web
    recs, out = files.read(LIST), model.ROOT / "out"
    out.mkdir(exist_ok=True)
    files.write(out / "values.csv", files.to_csv(recs))
    files.write(out / "collapses.csv", files.to_table(recs))
    files.write(out / "collapses.geojson", files.to_geojson(recs))
    web.write(recs, out)
    giveback.write(recs, out / "giveback")
    print("Written to out/: " + ", ".join(sorted(p.name for p in out.iterdir())))


JOBS = {"again": lambda a: ask.again(files.read(LIST)) and 0, "station": lambda a: ask.station(files.read(LIST)) and 0,
        "images": lambda a: ask.images(files.read(LIST)) and 0, "summary": lambda a: ask.summary(files.read(LIST)),
        "check": check, "add": add, "doubles": judge, "build": make, "export": export, "roundtrip": roundtrip}

if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # so that "| head" ends quietly
    if len(sys.argv) < 2 or sys.argv[1] not in JOBS:
        print(__doc__)
        sys.exit(2 if len(sys.argv) > 1 else 0)
    sys.exit(JOBS[sys.argv[1]](sys.argv[2:]) or 0)

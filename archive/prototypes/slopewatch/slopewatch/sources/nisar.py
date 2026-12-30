"""NISAR file lists from NASA's public catalogue (CMR, provider ASF). No login is used or sent."""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..watch import FileRecord

CMR = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
# Pattern, so that later releases (V2 ...) are found too. Level 3 and auxiliary files are not image files and are left out.
COLLECTIONS = ("NISAR_L0B_RRSD*", "NISAR_L1_*", "NISAR_L2_*", "NISAR_UR_*")
STAMP = re.compile(r"\d{8}T\d{6}$")
PAGE = 500


def _time(s):
    return datetime.strptime(s, "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)


def parse_name(name):
    """Fields from a file name (JPL D-102255 Rev C), or None if the name does not follow it."""
    p = name.split("_")
    if len(p) < 9 or p[0] != "NISAR" or not re.match(r"L\d$", p[1]) or p[2] not in ("PR", "UR"):
        return None
    t = [_time(q) for q in p if STAMP.match(q)]
    if len(t) not in (2, 4) or not p[5].isdigit() or p[6] not in ("A", "D"):
        return None
    return dict(level=int(p[1][1]), urgent=p[2] == "UR", product=p[3], track=p[5], direction=p[6], frame=p[7] if p[7].isdigit() else "",
                image_start=t[-2], image_end=t[-1], older_image=t[0] if len(t) == 4 else None)


def _get(params, after):
    """One page: (parsed answer, key of the next page or None)."""
    q = urllib.request.Request(CMR + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "slopewatch", **({"CMR-Search-After": after} if after else {})})
    for k in range(4):
        try:
            with urllib.request.urlopen(q, timeout=120) as r:
                return json.load(r), r.headers.get("CMR-Search-After")
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise
            err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            err = e
        time.sleep(2 ** (k + 1))
    raise ConnectionError(f"NASA's catalogue did not answer: {err}")


def list_files(box, since, get=_get):
    params = [("provider", "ASF"), ("options[short_name][pattern]", "true"), ("page_size", str(PAGE)), ("sort_key", "start_date"),
              ("bounding_box", ",".join(f"{v:g}" for v in box)), ("temporal", since.strftime("%Y-%m-%dT%H:%M:%SZ") + ",")]
    params += [("short_name[]", c) for c in COLLECTIONS]
    files, unread, after, read = {}, [], None, 0
    while True:
        page, after = get(params, after)
        read += len(page["items"])
        for g in page["items"]:
            u = g["umm"]
            name = u["GranuleUR"]
            p = parse_name(name)
            ins = next((d["Date"] for d in u.get("ProviderDates", []) if d["Type"] == "Insert"), None)
            if p is None or ins is None:
                unread.append(name)
                continue
            url = next((x["URL"] for x in u.get("RelatedUrls", []) if x.get("Type") == "GET DATA" and x["URL"].startswith("https://") and x["URL"].endswith(".h5")), "")
            files[name] = FileRecord(name=name, satellite="nisar", published=datetime.fromisoformat(ins).astimezone(timezone.utc), url=url, **p)
        if not after or not page["items"]:
            if read < page.get("hits", 0):  # a short list would look like files that vanished
                raise ConnectionError(f"NASA's catalogue stopped early: {read} of {page['hits']} files")
            return sorted(files.values(), key=lambda f: (f.image_start, f.name)), unread

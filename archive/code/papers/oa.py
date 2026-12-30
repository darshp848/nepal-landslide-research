"""List open-access copies of each DOI from OpenAlex (single-work lookups). usage: oa.py doi1 doi2 ..."""
import sys, json, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
def go(d):
    u = f"https://api.openalex.org/works/doi:{d}?select=display_name,publication_year,open_access,locations"
    for k in range(3):
        try: return d, json.load(urllib.request.urlopen(u, timeout=30))
        except Exception as e: err = e; time.sleep(2)
    return d, err
with ThreadPoolExecutor(3) as ex:
    for d, r in ex.map(go, sys.argv[1:]):
        if isinstance(r, Exception): print("\n#", d, "ERR", r); continue
        print("\n#", d, r["publication_year"], r["open_access"]["oa_status"], "|", r["display_name"][:100])
        for l in r["locations"]:
            if l["is_oa"]: print("   ", l["version"], l["license"], l["pdf_url"] or l["landing_page_url"])

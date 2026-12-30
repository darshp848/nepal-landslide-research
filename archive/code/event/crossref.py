"""List every Crossref record on the 26 Aug 2026 event."""
import json, re, time, urllib.parse, urllib.request
Q = ["Langtang Lirung", "Tsangbu Ri", "Nepal rock-ice avalanche 2026", "Bhote Koshi flood August 2026",
     "Lhende Khola avalanche", "Gyirong flood 2026", "Trishuli flood 2026", "Budhi Gandaki rock-ice avalanche",
     "Rasuwagadhi 2026 flood", "glacier collapse Nepal 26 August 2026", "seismic precursor Nepal collapse 2026"]
seen = {}
for q in Q:
    u = ("https://api.crossref.org/works?query.bibliographic=" + urllib.parse.quote(q) +
         "&filter=from-created-date:2026-08-26&rows=60&select=DOI,title,author,publisher,container-title,created,type,abstract")
    for k in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-script"}), timeout=40))
            break
        except Exception as e:
            r = None; time.sleep(3 * (k + 1))
    if not r:
        print("FAIL", q); continue
    for it in r["message"]["items"]:
        seen[it["DOI"]] = it
    time.sleep(1)
key = re.compile(r"langtang|lirung|tsangbu|bhote|lhende|lende|gyirong|trishuli|budhi|rasuwa|kyirong|jilong|nepal", re.I)
out = []
for d, it in seen.items():
    t = " ".join(it.get("title") or [""])
    if key.search(t):
        a = ", ".join(x.get("family", x.get("name", "")) for x in it.get("author", [])[:4])
        out.append((it["created"]["date-time"][:10], d, it.get("type"), (it.get("container-title") or [it.get("publisher", "")])[0], a, t))
json.dump(list(seen.values()), open("./data/event/crossref_all.json", "w"))
for o in sorted(out):
    print(" | ".join(str(x) for x in o))

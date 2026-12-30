"""Pull the CLaSH StoryMap JSON and print its text nodes."""
import json, re, html, urllib.request
U = "https://www.arcgis.com/sharing/rest/content/items/f2b2425eac544929a7d18f4c90b41d66/data?f=json"
P = "./data/event/pages/clash_storymap"
raw = urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
open(P + ".json", "wb").write(raw)
d = json.loads(raw)
out = []
def walk(n):
    if isinstance(n, dict):
        for k, v in n.items():
            if k in ("text", "caption", "title", "summary", "alt", "subtitle") and isinstance(v, str) and len(v) > 2:
                out.append(html.unescape(re.sub(r"<[^>]+>", " ", v)))
            else:
                walk(v)
    elif isinstance(n, list):
        for v in n: walk(v)
walk(d)
t = "\n".join(re.sub(r"\s+", " ", x).strip() for x in out)
open(P + ".txt", "w", encoding="utf8").write(t)
print(len(raw), len(t))

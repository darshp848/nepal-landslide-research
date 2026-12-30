import json, sys, collections
d = json.load(open(sys.argv[1])); skip = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set()
c = collections.Counter()
for k in ("violations", "unconnected_items", "schematic_parity"):
    for v in d.get(k, []):
        c[k, v["severity"], v["type"]] += 1
        if v["type"] not in skip:
            print(v["severity"], v["type"], v["description"][:90], [(i["description"][:60], round(i["pos"]["x"] - 50, 2), round(i["pos"]["y"] - 40, 2)) for i in v["items"]])
for k, n in c.items():
    print(n, k)

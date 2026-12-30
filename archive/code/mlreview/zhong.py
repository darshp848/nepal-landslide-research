"""Open the Zhong 2024 HMA rock/ice avalanche inventory in memory and count dated, large events."""
import io, sys
import pandas as pd
from check_urls import requests, UA

h = requests.get("https://zenodo.org/api/records/10458200", timeout=45, headers=UA).json()
b = requests.get(h["files"][0]["links"]["self"], timeout=60, headers=UA).content
x = pd.read_excel(io.BytesIO(b), sheet_name=None, header=None)
for k, d in x.items():
    print("SHEET", k, d.shape)
    print(d.head(int(sys.argv[1]) if len(sys.argv) > 1 else 6).to_string(max_colwidth=22)[:3500])

"""H01 without the two Alaska windows, whose masks and slope signs were wrong (H01d). Links the other results into a folder and runs the registered rates.py there; no download."""
import glob
import os
import runpy

import win

F = f"{win.W}/no_alaska"
os.makedirs(f"{F}/res", exist_ok=True)
for f in glob.glob(f"{win.W}/res/*"):
    b = os.path.basename(f)
    if not b.startswith("Alaska") and not os.path.exists(f"{F}/res/{b}"):
        os.link(f, f"{F}/res/{b}")
win.W = F
runpy.run_path(f"{win.ROOT}/code/nisar/rates.py", run_name="__main__")

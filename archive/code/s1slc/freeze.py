"""Write the SHA-256 of the rule files with the current clock time to data/s1slc/hashes.txt (append only)."""
import datetime as dt
import hashlib
import pathlib
import sys

H = pathlib.Path("./code/s1slc")
F = ["rule.py", "controls.py", "07_offsets.py", "13_offmap.py", "15_offset_scan.py", "14_scan.py", "10_tune.py", "s1.py", "05_geometry.py", "08_hyp3.py"]
with open("./data/s1slc/hashes.txt", "a") as f:
    f.write(f"# {' '.join(sys.argv[1:])} {dt.datetime.now().astimezone().isoformat(timespec='seconds')}\n")
    for n in F:
        s = f"{hashlib.sha256((H / n).read_bytes()).hexdigest()} {n}"
        f.write(s + "\n")
        print(s)

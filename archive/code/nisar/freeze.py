"""Register a rule before its test runs: hash the files, read the clock, append one line to data/nisar/rules/REGISTRY.md.

    python code/nisar/freeze.py R01 rulefile [more files...]"""
import datetime
import hashlib
import os
import sys

ROOT = "."
reg = f"{ROOT}/data/nisar/rules/REGISTRY.md"
os.makedirs(os.path.dirname(reg), exist_ok=True)
now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
line = f"- {sys.argv[1]} | frozen {now} | " + "; ".join(
    f"{os.path.basename(f)} sha256 {hashlib.sha256(open(f, 'rb').read()).hexdigest()}" for f in sys.argv[2:]) + "\n"
if not os.path.exists(reg):
    open(reg, "w", encoding="utf8").write("# Test registry: rule files hashed before each run (clock: system time)\n")
open(reg, "a", encoding="utf8").write(line)
print(line)

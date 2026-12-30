"""Exercise the 3 m matcher in scratch space with a synthetic displacement."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    src = Path(__file__).resolve().parent / "optical"
    with tempfile.TemporaryDirectory() as temp:
        for name in ("seven_trial.py", "seven_match.py"):
            shutil.copyfile(src / name, Path(temp) / name)
        subprocess.run([sys.executable, "seven_trial.py"], cwd=temp, check=True)

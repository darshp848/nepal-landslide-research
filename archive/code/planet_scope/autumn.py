"""Run the shared archive logic for autumn."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("archive.py")),init_globals={"mode":"autumn"})

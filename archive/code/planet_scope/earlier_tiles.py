"""Run the shared tiles logic for earlier."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("tiles.py")),init_globals={"mode":"earlier"})

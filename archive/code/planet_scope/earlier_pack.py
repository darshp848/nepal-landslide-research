"""Run the shared pack_region logic for earlier."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("pack_region.py")),init_globals={"mode":"earlier"})

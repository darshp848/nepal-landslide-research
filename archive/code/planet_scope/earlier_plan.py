"""Run the shared pair_plan logic for earlier."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("pair_plan.py")),init_globals={"mode":"earlier"})

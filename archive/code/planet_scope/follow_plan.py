"""Run the shared pair_plan logic for follow."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("pair_plan.py")),init_globals={"mode":"follow"})

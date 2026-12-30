"""Run the shared select_pairs logic for secondary."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("select_pairs.py")),init_globals={"mode":"secondary"})

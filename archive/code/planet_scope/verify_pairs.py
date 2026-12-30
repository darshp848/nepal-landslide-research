from pathlib import Path
import runpy,sys
c=Path(__file__).parent
for step in sys.argv[1:]:
    assert step in ('select_pairs','pair_plan','tiles','pack_region')
    runpy.run_path(str(c/(step+'.py')),init_globals={'mode':'verify'})

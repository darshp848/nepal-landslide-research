"""No network. Use invented dates and numbers in a temporary ledger only."""
from pathlib import Path
import csv
import tempfile
import monitor

row = dict(zip(monitor.FIELDS,[
    '048','2027-01-07','2027-01-19',
    'NISAR_L2_PR_GUNW_000_048_D_074_000_2000_SH_20270107T000000_20270107T000010_20270119T000000_20270119T000010_P00000_N_F_J_001',
    '10','12','2300','0.96','0.87','ok','18.1'
]))
assert len(row)==len(monitor.FIELDS)
with tempfile.TemporaryDirectory() as d:
    path = Path(d)/'fixture.csv'
    def run(rows, today='2027-02-01'):
        with path.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=monitor.FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return monitor.check_records(path,today)
    assert len(run([row]))==1
    assert len(run([dict(row,n='0',status='point_support',mm='')]))==1
    for bad in [[row,row],[dict(row,n='0')],[dict(row,mm='nan')],[dict(row,rr='0.48')],
                [dict(row,granule='https://example.org')],[dict(row,track='098')],[dict(row,status='ring_support')]]:
        try:
            run(bad)
        except ValueError:
            continue
        raise AssertionError('bad observation accepted')
    try:
        run([row],'2026-12-30')
    except ValueError:
        pass
    else:
        raise AssertionError('premature measurement')
print('Public ledger validation passed')


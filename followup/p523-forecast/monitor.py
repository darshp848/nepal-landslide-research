"""Update the public P523 tables from a local measurement ledger, never from raw images.
Without arguments, rebuild the public report using the current public ledger.
"""
import argparse
import csv
import datetime as dt
from html import escape
import math
from pathlib import Path
import re
import score

ROOT = Path(__file__).resolve().parent
FIELDS = 'track start_utc end_utc granule n all nref rt rr status mm'.split()
TRACKS = {'048': ('D','074'), '098': ('A','016'), '149': ('D','074')}


def check_records(path, today):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError('Unexpected measurement columns')
        records = list(reader)
    index = {}
    expected = {score.key(r) for r in score.read('predictions.csv')}
    for r in records:
        k = score.key(r)
        t, start, end = k
        if k not in expected or k in index or end > today or None in r:
            raise ValueError('Unexpected, duplicate or future interval')
        g = r['granule']
        fields = g.split('_')
        direction, frame = TRACKS[t]
        if (not re.fullmatch(r'NISAR_L2_[A-Z0-9]+_GUNW_[A-Z0-9_]{50,160}', g)
            or len(fields) < 17 or fields[5:8] != [t,direction,frame]
            or not fields[10].endswith('H') or not re.fullmatch(r'P\d{5}',fields[15])
            or fields[11][:8] != start.replace('-','') or fields[13][:8] != end.replace('-','')):
            raise ValueError('Unexpected granule identifier')
        for col in ('n','all','nref','rt','rr','mm'):
            if col == 'mm' and not r[col]:
                continue
            if not re.fullmatch(r'-?\d{1,6}(\.\d{1,8})?', r[col]) or not math.isfinite(float(r[col])):
                raise ValueError('Unexpected numeric field')
        n, total, ref = [int(r[k]) for k in ('n','all','nref')]
        rt, rr = [float(r[k]) for k in ('rt','rr')]
        if not (0 <= n <= total and total >= 8 and ref >= 0 and 0 <= rt <= 1 and 0 <= rr <= 1):
            raise ValueError('Invalid aperture or concentration')
        if r['status'] not in ('ok','point_support','ring_support','concentration'):
            raise ValueError('Unknown quality flag')
        if r['status'] == 'ok':
            if (n < max(4, .4*total) or ref < 100 or min(rt,rr) < .5
                or not r['mm'] or abs(float(r['mm'])) > 65):
                raise ValueError('Accepted result outside measurement bounds')
        elif r['mm']:
            raise ValueError('Rejected observation must have no measurement')
        index[k] = r
    return index


def table(head, rows):
    def tr(cells, tag):
        return '<tr>'+''.join(f'<{tag}>{escape(str(v))}</{tag}>' for v in cells)+'</tr>'
    return ('<div class="scroll"><table><thead>'+tr(head.split('|'),'th')+
            '</thead><tbody>'+''.join(tr(row,'td') for row in rows)+'</tbody></table></div>')


def mm(v):
    return '—' if v == '' else f'{float(v):.2f}'


def render(rows, quarters):
    counts = {state:sum(r['status']==state for r in rows) for state in ['pending','not_available','ok']}
    rejected = len(rows)-sum(counts.values())
    labels = dict(pending='Upcoming',not_available='Product pending',ok='Usable',
                  point_support='Insufficient target coverage',ring_support='Insufficient reference coverage',
                  concentration='Low phase concentration')
    verdicts = dict(pending='Pending',insufficient='Insufficient data',pattern_supported='Pattern supported',
                    pattern_not_supported='Pattern not supported')
    metrics = [(counts['ok'],'Usable'),(rejected,'Rejected'),(counts['not_available'],'Awaiting data'),(counts['pending'],'Upcoming')]
    cards = ''.join(f'<div><strong>{val}</strong>{name}</div>' for val,name in metrics)
    summary = table('Quarter end|048 links|098 links|149 links|Motion error|Snow error|Median error|Zero error|Outcome',
       [[q['quarter_end'],q['n048'],q['n098'],q['n149'],*[mm(q[k+'_mae']) for k in ('motion','snow','median','zero')],
         verdicts[q['status']]] for q in quarters])
    data = table('Start UTC|End UTC|Track|Motion mm|Snow mm|Observed mm|Quality|Scored',
        [[r['start_utc'],r['end_utc'],r['track'],mm(r['motion_mm']),mm(r['snow_mm']),mm(r['mm']),
          labels[r['status']], 'Yes' if r['both_future']=='1' and r['status']=='ok' else 'No'] for r in rows])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>P523 · Observation register</title><style>
body{{margin:0 auto;padding:4%;max-width:1100px;background:#f5f6f2;color:#173748;font:17px/1.5 system-ui}}
h1,h2{{font:normal 2.4em Georgia,serif}}h2{{font-size:1.65em}}p{{max-width:820px}}a{{color:#09675c}}
.cards{{display:grid;gap:10px;grid-template-columns:repeat(4,1fr)}}.cards div{{background:#124957;padding:18px;color:#d2ebe3}}
strong{{display:block;font:2.1em Georgia,serif;color:white}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font:14px system-ui;font-variant-numeric:tabular-nums}}
td,th{{padding:10px;text-align:right;white-space:nowrap}}th{{background:#205361;color:white}}tr{{background:white}}tr:nth-child(even){{background:#e4eee9}}
@media(max-width:620px){{.cards{{grid-template-columns:1fr 1fr}}}}@media print{{td,th{{padding:4px;font-size:8pt}}}}
</style><main><small>P523 · SOUTHERN TIBET · 2027</small><h1>Observation register</h1>
<p>These 68 forecasts test a radar pattern at 28.700648° N, 85.061201° E. Ground movement remains unconfirmed. This record cannot forecast a landslide.</p>
<div class="cards">{cards}</div>
<p>This snapshot updates when results, availability or quarterly scores change. Upcoming and awaiting data reflect the last saved check. A blank measurement is never counted as zero.</p>
<h2>Quarterly comparison</h2>{summary}
<p>Errors are mean absolute errors in millimeters, equally weighted across tracks. Values are provisional until quarter close. Scoring requires four usable pairs per track and excludes intervals starting in 2026. A supported pattern alone does not establish its cause.</p>
<h2>All planned intervals</h2><p>Each value is a relative change in radar range over 12 days. Positive means farther from the sensor. Motion and snow are competing hypotheses.</p>{data}</main></html>"""


def update(source=None):
    score.verify()
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    ledger = ROOT/'observations.csv'
    old = check_records(ledger,today) if ledger.exists() else {}
    new = check_records(source,today) if source else old
    if any(new.get(k) != r for k,r in old.items()):
        raise ValueError('An existing observation changed or disappeared')
    records = sorted(new.values(),key=lambda r:r['end_utc'])
    rows, quarters = score.score(records,today)
    report = render(rows,quarters)
    if records:
        score.write('observations.csv',records)
    elif not ledger.exists():
        ledger.write_text(','.join(FIELDS)+'\n',encoding='utf8')
    score.write('status.csv',rows)
    score.write('scores.csv',quarters)
    (ROOT/'monitor.html').write_text(report,encoding='utf8',newline='\n')
    print(len(records),'records;',len(records)-len(old),'added;', [q['status'] for q in quarters])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger',type=Path)
    update(parser.parse_args().ledger)


"""Turns answers.csv into an .xlsx with drop-down answers, a guide and a progress count (no extra packages needed).

Usage: python make_xlsx.py DIR   (reads DIR/answers.csv, writes DIR/photo_check.xlsx)
"""
import csv
import pathlib
import re
import sys
import zipfile
from xml.sax.saxutils import escape

D = pathlib.Path(sys.argv[1])
rows = list(csv.reader(open(D / "answers.csv", encoding="utf-8")))
last = len(rows)
LISTS = {"C": "Clear signs,Possible signs,No signs,Cannot see",
         "D": "Landslide,Rock glacier,Loose rock (scree),Solid rock,Grass or fields,Snow or glacier,Other",
         "E": "Yes,No,Cannot tell"}
GUIDE = [
    ("Photo check: what kind of ground are the radar finds on?", 1),
    ("The 200 places are a mix. At 100 of them radar saw slow movement, at 100 it saw none. You do not know which is which, and that is the point.", 0),
    ("", 0),
    ("Set up once", 1),
    ("1. Open earth.google.com and choose File, Import file, Google Drive.", 0),
    ("2. Pick places.kml from the folder this sheet is in. 200 numbered circles appear.", 0),
    ("", 0),
    ("For each place, about 5 minutes", 1),
    ("1. Click the number in the Google Earth list. The Open links on the Answers tab go to the same spot, but without the circle: the place is in the middle of the screen.", 0),
    ("2. Look inside the circle and just around it. The clock button at the top shows older pictures. Compare two dates in the same season if you can.", 0),
    ("3. Fill in the three drop-downs on the Answers tab. Go in number order, so that you can stop at any time.", 0),
    ("", 0),
    ("Signs of a moving slope", 1),
    ("Cracks or steps that run across the slope. A bulge at the bottom. Tongues of rubble with curved ridges, which is a rock glacier. A path or stream that is pushed aside. A fresh bare scar.", 0),
    ("These are not signs: straight gullies, plain fans of loose rock, patches of snow.", 0),
    ("Choose Cannot see if snow, shadow or a blurred picture hides the ground.", 0),
    ("", 0),
    ("Two rules", 1),
    ("Do not open the folder key_do_not_open on the laptop until you are done.", 0),
    ("No signs never means that a slope is safe. Nobody can see 2 cm a year in a picture. Nothing comes off the list because of this check.", 0),
    ("", 0),
    ("Progress", 1),
]


def cell(ref, v, style=0):
    if v.startswith("="):
        label = re.search(r',"([^"]*)"\)$', v)
        return f'<c r="{ref}" s="{style}" t="str"><f>{escape(v[1:])}</f><v>{label.group(1) if label else ""}</v></c>'
    if v == "":
        return f'<c r="{ref}" s="{style}"/>'
    if v.isdigit():
        return f'<c r="{ref}" s="{style}"><v>{v}</v></c>'
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>'


NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
body = "".join(f'<row r="{i}">' + "".join(cell("ABCDEF"[j] + str(i), v, 1 if i == 1 else 2 if j == 1 else 3 if j in (0, 5) else 4) for j, v in enumerate(r)) + "</row>"
               for i, r in enumerate(rows, 1))
valid = "".join(f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" sqref="{c}2:{c}{last}"><formula1>"{escape(v)}"</formula1></dataValidation>' for c, v in LISTS.items())
answers = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet {NS}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>
<cols><col min="1" max="1" width="8" customWidth="1"/><col min="2" max="2" width="22" customWidth="1"/><col min="3" max="3" width="26" customWidth="1"/><col min="4" max="4" width="24" customWidth="1"/><col min="5" max="5" width="27" customWidth="1"/><col min="6" max="6" width="50" customWidth="1"/></cols>
<sheetData>{body}</sheetData><dataValidations count="{len(LISTS)}">{valid}</dataValidations></worksheet>"""

g = "".join(f'<row r="{i}">{cell(f"A{i}", v, 6 if h else 5)}</row>' for i, (v, h) in enumerate(GUIDE, 1))
n = len(GUIDE) + 1
g += (f'<row r="{n}">{cell(f"A{n}", "Places answered", 5)}<c r="B{n}" s="3"><f>COUNTA(Answers!C2:C{last})</f><v>0</v></c></row>'
      f'<row r="{n + 1}">{cell(f"A{n + 1}", "Places left", 5)}<c r="B{n + 1}" s="3"><f>COUNTA(Answers!A2:A{last})-B{n}</f><v>{last - 1}</v></c></row>')
guide = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet {NS}><sheetViews><sheetView showGridLines="0" workbookViewId="0"/></sheetViews><cols><col min="1" max="1" width="110" customWidth="1"/><col min="2" max="2" width="10" customWidth="1"/></cols><sheetData>{g}</sheetData></worksheet>"""

styles = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet {NS}><fonts count="4"><font><sz val="10"/><name val="Arial"/></font><font><b/><sz val="10"/><name val="Arial"/></font><font><u/><sz val="10"/><color rgb="FF1155CC"/><name val="Arial"/></font><font><b/><sz val="12"/><name val="Arial"/></font></fonts>
<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFE8EEF2"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFFBE6"/></patternFill></fill></fills>
<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="7"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/><xf fontId="2" applyFont="1"/><xf fontId="0" applyFont="1" applyAlignment="1"><alignment horizontal="left"/></xf><xf fontId="0" fillId="3" applyFont="1" applyFill="1"/><xf fontId="0" applyFont="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf fontId="3" applyFont="1"/></cellXfs></styleSheet>"""

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/package/2006"
files = {
    "[Content_Types].xml": f'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="{P}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
    "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
    "xl/workbook.xml": f'<?xml version="1.0" encoding="UTF-8"?><workbook {NS} xmlns:r="{R}"><sheets><sheet name="How to" sheetId="1" r:id="rId1"/><sheet name="Answers" sheetId="2" r:id="rId2"/></sheets></workbook>',
    "xl/_rels/workbook.xml.rels": f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{R}/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="{R}/styles" Target="styles.xml"/></Relationships>',
    "xl/worksheets/sheet1.xml": guide, "xl/worksheets/sheet2.xml": answers, "xl/styles.xml": styles,
}
with zipfile.ZipFile(D / "photo_check.xlsx", "w", zipfile.ZIP_DEFLATED) as z:
    for k, v in files.items():
        z.writestr(k, v)
print("rows", last - 1, (D / "photo_check.xlsx").stat().st_size, "bytes")

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Movement episodes

Start with [episodes.md](episodes.md). Use [methods.md](methods.md) for the register definitions, exclusions, measurement rules and all comparisons. See data_access.md *(original reference outside this export)* before reusing the extracts, especially the Swiss noncommercial data.

The CSVs are UTF-8, comma-separated, with headers. Import dates as text to preserve week, year and interval precision. Join on slope_id. For the main table select include = yes and category = exceptional. The programme and survey subset uses entry in {programme, survey}. Keep only nonblank rate_frame for the screened rates. Year fractions and ratios were rounded for display.

## Repeat the analysis offline

Use Python 3.11 or newer with SciPy. From the unpacked directory run

```
python code/build.py
python code/check.py
```

The build includes the manual extraction and coding decisions. It reads sources.csv, catalogue_audit.csv and the observation extracts under evidence. It writes the register, rate, sensitivity and regional tables, two numerical screens, the candidate ledger and the alert history. A rebuild reproduces the decisions. It does not independently verify human readings.

## Optional extraction from original local files

No script downloads anything. Use the source keys and SHA-256 fingerprints in sources.csv for the original file versions. Keep a copy of the included extracts before regenerating. Substitute local paths in the following commands.

```
python code/derive_pre.py /path/to/cracks.xlsx
python code/stakes.py /path/to/PANGAEA.zip
python code/trace.py /path/to/Troilo.pdf
```

The keys are prec, panraw and mb. Additional dependencies are openpyxl and pandas for cracks, PyMuPDF and NumPy for tracing. Plot extraction can vary with the renderer. The annual ZIP is a living data series. Use the version through 2024/25.

For optional weekly review, use the report URLs in evidence/weeks.csv. Convert the 105 PDFs with Poppler pdftotext -layout to work/wYYWW.txt, where YYWW is the two-digit ISO year and week. For example, 2024-W01 becomes work/w2401.txt. From the unpacked directory run

```
python code/weeks.py
python code/nve.py > nv
python code/compact.py
```

The first script checks dates and headings and rebuilds weeks.csv. The others are aids for reading the Norwegian narratives. Use the unabridged reports for adjudication, since the quick filter can suppress relevant context. Final decisions are recorded explicitly in build.py.

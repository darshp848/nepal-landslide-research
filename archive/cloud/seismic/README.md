> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# seismic_all.zip

- `seismic.md`: the report. `crossfield_seismic.md` and `.csv`: methods from other fields.
- `preregistration.md`: frozen rules and tests, written before 26 August was looked at. `exploratory_plan.md`, `crossfield_plan.md`: later tests, each written before it was run.
- `scripts/`: run in the order s1 to s14, then `e1_two_station.py` (add `e2` for the unseen days) and `t1_time_slides.py`. They need Python 3 with obspy, numpy, scipy, pandas and requests. Set `CS_WORKDIR` to a folder with about 10 GB free; downloads are cached there. `s1` expects the station list made in the notebook's second cell, and `s3` and `s5` expect a USGS earthquake CSV (`quakes.csv`) in the cache.
- `notebook.ipynb`: every cell as run, including the detector tuning and the code that drew the figures. Its helper for figure style loads only on claude.ai.
- Raw waveforms (about 9 GB with derived files) are not included; the scripts download them again.

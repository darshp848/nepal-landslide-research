> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# mlscan: files and how to run

Scan a new 0.4 x 0.4 degree area with one command (about 2-4 minutes; no login):

    pip install -r requirements.txt
    python code/score_area.py --frame 019D_06217_131313 --lon 85.0 --lat 28.2 --start 20180101 --end 20191231 --out out/my_area

Frame names are listed at https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/ . The window must lie inside the frame. Use about two years with at least 100 pairs.
Outputs: `_finds.csv`, `_map.tif` (class, score, chance of seeing), `.png`. **It finds moving slopes; it does not predict collapse.**

Rebuild the study, in order (WORK is any scratch folder):

    python code/download.py code/regions.json WORK/lic            # about 20 min; then land cover per window as in score_area.worldcover -> WORK/lic/REGION/wc.npz
    python code/movers.py WORK WORK/movers_dev.pkl PAMR,TIBE,HENG,TIEN,NEPA,KUNL,NZSA,CAUC      # needs the inventories unpacked in WORK/inv/<zenodo id>/x
    python code/make_feats.py WORK/lic WORK/feat PAMR,TIBE,HENG,TIEN,NEPA,KUNL,NZSA,CAUC dev
    python code/dev_trees.py WORK ; python code/final_model.py WORK model
    python code/movers.py WORK WORK/movers_locked.pkl ALPF,ANDE,TURK,CALI,ALPF_A,TURK_A ; python code/make_feats.py WORK/lic WORK/feat ALPF,ANDE,TURK,CALI,ALPF_A,TURK_A locked
    python code/locked.py WORK model WORK/locked.pkl ; python code/stress.py WORK ; python code/sens_unwrap.py WORK ALPF,ANDE,TURK,CALI 100,101,102,103,104,105 WORK/sens_locked.pkl

`PROTOCOL.md` is the plan with its checksum and later decisions. `code/mlscan_scoring.ipynb` holds the cells that scored the simple methods, checked the gate, and made the tables and figures.

runup_all: files behind runup.md
tables/  data table, results per case and control year, false alerts, tuning, planted run-ups, sweep (after looking)
frozen/  protocol, frozen rule, hashes and times
code/    fetch.py (download) -> tune.py (settings) -> score.py (frozen replay) -> sweep.py (planted test; after-looking sweep)
         det.c + lib.py: the detector; fast.c + fastlib.py: faster loops, same results, used only after the freeze
         notebook.ipynb: every analysis cell in order (data check, placebo, causes, templates, figures)
Paths point to ./work/runup; change them to run elsewhere. Compile:
  gcc -O3 -march=native -ffast-math -shared -fPIC det.c -o libdet.so -lm ; gcc -O3 -march=native -shared -fPIC fast.c -o libfast.so
Waveforms (about 25 GB) are not included; fetch.py downloads them again.

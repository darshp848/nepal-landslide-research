> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../../../README.md) records later changes and limitations.

# forecast step 3: early-warning observation simulation (cluster package)

Not submitted. The coordinator submits it through Relay.

## Files
- `sim.py`: the whole simulation, command-line arguments, fixed seed (default 20261223). numpy only.
- `prior.json`: population prior, 12 prior scenarios, sensor parameters, sensor configurations, thresholds.
- `requirements.txt`: `numpy>=1.24`. Python 3.9 or later.
- `smoke_test.py`: analytic self-test plus a 60 + 60 slope run. Exit code 0 means pass.

## Run
```
python smoke_test.py                                   # about 4 s on the laptop
python sim.py --prior prior.json --out out --n-fail 10000 --n-creep 10000 --seed 20261223
python sim.py --prior prior.json --out out --scenarios base,T_short     # subset; scenarios are independent
```
Scenarios are independent and restartable: a finished scenario writes `out/curves_<scenario>.csv` and is skipped on
re-run. To spread over nodes, start one job per scenario with the same `--out` on shared storage, or separate `--out`
directories and concatenate the `curves_*.csv`. Each scenario gets seed + 1000 * (its index in the --scenarios list),
so for reproducible parallel runs pass the full list order or record the seed used.

## Resources (ESTIMATES, extrapolated from the 60-slope smoke run; not measured at full size)
- Cores: 1 per job (single thread; set OMP_NUM_THREADS=1). 12 scenarios -> up to 12 parallel jobs.
- RAM: under 2 GB per job at the default `--chunk 500` (largest array 500 x 5320 float64, a few dozen copies).
- Time: roughly 15 to 40 minutes per scenario at 10,000 + 10,000 slopes on one core; 3 to 8 hours for all 12 in
  series. Run `--scenarios base --n-fail 2000 --n-creep 2000` first (a few minutes) to calibrate, then scale linearly.
- Disk: under 5 MB of output.

## Output
- `out/curves_<scenario>.csv`: for each sensor configuration and alarm threshold K (and watch threshold Kw for the
  two-tier configurations): false alarms per creeping-slope-year, ground deployments per slope-year, and the
  probability of a warning at least 1, 3, 7, 14 days before failure.
- `out/summary.csv`: per scenario and configuration, the best warning probability at false-alarm rates of at most
  1, 0.1 and 0.01 per slope-year.
- `out/run_info.json`: arguments, runtime, numpy version.

## What the numbers do not include
Slopes that fail with no tertiary creep are not simulated: multiply warning probabilities by (1 - f_sudden); the
catalogue gives f_sudden of at least 0.07 (3 of 42 examined failures) and that is a floor. See `notes/forecast.md`.

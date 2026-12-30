#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="packet:code:${PYTHONPATH:-}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-$PWD/.mpl}"
export NUMBA_NUM_THREADS="${NUMBA_NUM_THREADS:-4}"
python code/freeze.py
python code/tests.py -v
python code/run_real.py
python code/sim_run.py
python code/sim_extra.py
python code/audit.py
python code/extra.py
python code/figures.py

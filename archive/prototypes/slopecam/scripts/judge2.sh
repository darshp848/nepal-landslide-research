#!/bin/bash
# Judging of version 2. Seeds come from the hash of its freeze commit: judge2.sh COMMIT FOLDER_WITH_2018_PICTURES
cd "$(dirname "$0")/.."; mkdir -p work
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
s() { python3 -c "import hashlib;print(1000+int(hashlib.sha256('$1:$2'.encode()).hexdigest()[:8],16)%900000000)"; }
{ echo "daily18 scripts/real_daily.py $2 --view 2017"
  for i in 0 1 2 3 4 5 6 7; do echo "j2_$i scripts/trials.py --seed $(s $1 $i) --dist $([ $((i % 2)) = 0 ] && echo 2000 || echo 3000) --days 30 --frames 8 --branch 8,12,16,20,24"; done
  i=10; for c in creep1 creep5 jump gap knock snowstart; do echo "hard_$c scripts/scenarios.py $c $(s $1 $i)"; i=$((i + 1)); done
  echo "air_0.05 scripts/trials.py --seed $(s $1 20) --dist 3000 --days 20 --frames 5 --branch 7,10,13,16,18 --hetero 0.05"
  echo "air_0.2 scripts/trials.py --seed $(s $1 20) --dist 3000 --days 20 --frames 5 --branch 7,10,13,16,18 --hetero 0.2"
  echo "air_0.4 scripts/trials.py --seed $(s $1 20) --dist 3000 --days 20 --frames 5 --branch 7,10,13,16,18 --hetero 0.4"
} | xargs -P 4 -L 1 bash -c 'n=$0; python "$@" --out work/$n.json > work/$n.log 2>&1'

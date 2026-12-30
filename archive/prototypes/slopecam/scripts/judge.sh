#!/bin/bash
# Judging runs. Seeds come from the hash of the commit that froze the settings: judge.sh COMMIT
cd "$(dirname "$0")/.."; mkdir -p work
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for i in 0 1 2 3 4 5 6 7; do
  seed=$(python3 -c "import hashlib;print(1000+int(hashlib.sha256('$1:$i'.encode()).hexdigest()[:8],16)%900000000)")
  dist=$([ $((i % 2)) = 0 ] && echo 2000 || echo 3000)
  echo "$i $seed $dist"
done | xargs -P 4 -L 1 bash -c 'python scripts/trials.py --seed $1 --dist $2 --days 30 --frames 8 --branch 8,12,16,20,24 --variants scripts/judge.json --out work/judge_$0.json > work/judge_$0.log 2>&1'

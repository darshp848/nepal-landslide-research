#!/bin/sh
# The judged runs, on seeds that were not looked at before. About 4 min on 4 cores.
#   judge.sh [FIRST_SEED]
S=${1:-10001}
R=results
W=build/raw
mkdir -p $R $W
rm -f $W/*
for p in 0 1 2 3; do ./build/judge alarms $((S + p * 50)) 50 > $W/alarms$p.txt & done; wait
for p in 0 1 2 3; do ./build/judge cuts $p 4 > $W/cuts$p.txt & done; wait
for p in 0 1 2 3; do ./build/judge dead $((S + p * 250)) 250 > $W/dead$p.txt & done; wait
for p in 0 1 2 3; do ./build/judge_safe days $((S + p * 2)) 2 30 > $W/safe$p.txt 2> $W/safe$p.err || echo "DIED" >> $W/safe$p.err & done; wait
./build/judge days $((S + 9)) 1 30 > $W/days.txt
for p in 0 1 2 3; do ./build/judge paced $((S + 1000 + p * 25)) 25 > $W/paced$p.txt & done; wait
./build/judge alarms $((S + 3)) 1 $W/packets.log > /dev/null
{
    echo "First seed $S"
    echo "== 10,000 alarms (marks 1, 2a, 3, 6)"; python3 tools/summary.py $W/alarms?.txt
    echo; echo "== power cut at every byte (mark 2b)"; python3 tools/summary.py $W/cuts?.txt
    echo; echo "== dead units (mark 5)"; python3 tools/summary.py $W/dead?.txt
    echo; echo "== 30 days in 8 worlds, memory and overflow checks on (marks 4, 7)"
    python3 tools/summary.py $W/safe?.txt | grep -v "4 memory"; echo "errors found by the checker: $(cat $W/safe?.err | wc -l)"
    echo; echo "== 30 days, normal process (mark 4)"; python3 tools/summary.py $W/days.txt
    echo; echo "== the program killed (mark 9)"; python3 tools/kill_test.py ./build/gateway 40
    echo; echo "== the Python receiver reads what one world sent"; python3 tools/receiver.py --read $W/packets.log
    echo; echo "== NO MARK: a stranger who plays two recorded votes with the right pause after each restart"
    python3 tools/summary.py $W/paced?.txt | grep "wrong siren"
} > $R/judged.txt 2>&1
cat $R/judged.txt

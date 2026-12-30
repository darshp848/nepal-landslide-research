#!/bin/sh
# netlist -> board: place, hand tracks, router, copper areas, check. Run from board/kicad after build_sch.sh
set -e
P=/usr/bin/python3; T=$(mktemp -d)
$P gen/make_pcb.py; $P gen/route_pre.py $T/in
g++ -O2 -std=c++17 -o $T/router gen/router.cpp; $T/router $T/in $T/out | tail -1
$P gen/route_post.py $T/out
kicad-cli pcb drc --schematic-parity --severity-all --format json -o ../out/drc.json valley-board.kicad_pcb | tail -3
python3 gen/show_drc.py ../out/drc.json > ../out/drc.txt; cat ../out/drc.txt | cut -c1-240
$P ../check/straight_edges.py || true
rm -rf $T

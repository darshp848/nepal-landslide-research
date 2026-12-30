#!/bin/sh
# schematic -> checks -> netlist, pictures. Run from board/kicad
set -e
python3 gen/make_sch.py
for x in valley-board power processor geophone cable outside radarhalf; do kicad-cli sch upgrade $x.kicad_sch >/dev/null 2>&1; done
mkdir -p ../out
kicad-cli sch erc --severity-all --format json -o ../out/erc.json valley-board.kicad_sch | tail -2
kicad-cli sch export netlist --format kicadsexpr -o ../out/valley-board.net valley-board.kicad_sch | tail -1
kicad-cli sch export pdf -o ../out/schematic.pdf valley-board.kicad_sch | tail -1
sed -i 's#(source "[^"]*/#(source "#' ../out/valley-board.net

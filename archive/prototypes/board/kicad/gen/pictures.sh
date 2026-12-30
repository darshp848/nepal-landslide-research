#!/bin/sh
# pictures for people without KiCad, into ../pictures
set -e
T=$(mktemp -d); O=../pictures; mkdir -p $O
kicad-cli sch export pdf -o $T/s.pdf valley-board.kicad_sch >/dev/null; pdftoppm -r 130 -png $T/s.pdf $T/s
i=1; for n in overview power processor geophone radar_cable antenna_siren_earth radar_half; do mv $T/s-$i.png $O/schematic_${i}_$n.png; i=$((i+1)); done
kicad-cli pcb render --side top --quality basic -w 1800 --height 1800 --zoom 1 -o $O/board_top.png valley-board.kicad_pcb >/dev/null
kicad-cli pcb render --side bottom --quality basic -w 1800 --height 1800 --zoom 1 -o $O/board_bottom.png valley-board.kicad_pcb >/dev/null
kicad-cli pcb render --perspective --rotate "-45,0,30" --quality basic -w 1800 --height 1400 --zoom 0.9 -o $O/board_3d.png valley-board.kicad_pcb >/dev/null
pic() { kicad-cli pcb export pdf --mode-single -l $2 --exclude-value $3 -o $T/$1.pdf valley-board.kicad_pcb >/dev/null; pdftoppm -r 330 -x 580 -y 450 -W 1450 -H 1450 -png -singlefile $T/$1.pdf $O/$1; }
pic copper_1_top F.Cu,Edge.Cuts,F.Mask; pic copper_2_ground In1.Cu,Edge.Cuts; pic copper_3_supply In2.Cu,Edge.Cuts; pic copper_4_bottom B.Cu,Edge.Cuts,B.Mask
pic assembly_top F.Fab,F.Silkscreen,F.Courtyard,Edge.Cuts,F.Mask
rm -rf $T; ls $O

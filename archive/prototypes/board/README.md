> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# One circuit board for the valley units

**Drawn and checked by computer. Never built, never measured, nothing ordered. A research prototype, not a warning system.**

![Board from above](pictures/board_top.png)

The board does three jobs, depending on what is connected to it:

| Job | What it does | What is connected |
|---|---|---|
| River unit | feels the ground shake, measures the water level, tells the other units by radio | geophone, radar box on a cable, cells, solar panel |
| Head station | feels a collapse near the head of the valley | the same without radar |
| Radio end of the gateway | hears the units and hands their messages to the gateway computer | cells, panel, gateway computer on J9 |

It measures 100 x 100 mm, has four copper layers, and is cut in two along a groove: the large part goes into the main box, the small part into the radar box above the water.

## Why a new board

No open board fits. The nearest legal one (HydroNodeStation) lacks the geophone input, the cable link, the memory and the siren contact, so nearly all of its layout would have to be redrawn. The nearest in function shows no licence. SAPI is a whole flood warning system, not a board; Cryologger has no local radio. Ideas were reused, no drawing was copied. More: [docs/PRIOR_ART.md](docs/PRIOR_ART.md).

## What to read

| For | Read |
|---|---|
| Judging without KiCad | [pictures/](pictures): seven sheets of the schematic, four copper layers, both sides |
| What is proven and what is not | [STATUS.md](STATUS.md) |
| Results of all pass marks | [PASS_MARKS.md](PASS_MARKS.md) |
| Faults found in the earlier plan | [docs/FAULTS.md](docs/FAULTS.md): two of them would have made the units useless |
| Every connection and its reason | [docs/DESIGN.md](docs/DESIGN.md) |
| Noise, surges, heat, supply | [docs/CALCULATIONS.md](docs/CALCULATIONS.md) |
| Parts, stress, prices | [hardware/PARTS.md](hardware/PARTS.md): US$41.77 for one board without geophone, radar, cells, panel, boxes and assembly |
| First power-up | [docs/BRINGUP.md](docs/BRINGUP.md) |
| Program for the processor | [firmware/README.md](firmware/README.md) |

## Open it or check it again

KiCad 10: open `kicad/valley-board.kicad_pro`. The schematic and the board are made by scripts in `kicad/gen`; both can also be edited by hand from here on, but then do not run the scripts again.

```
cd board/kicad
gen/build_sch.sh                      schematic, electrical check, netlist
gen/build_pcb.sh                      layout, layout check, straight-edge check (about 1 minute)
python3 ../check/compare_pins.py      netlist against the independent pin table
python3 ../check/parts_check.py       parts list
make -C ../firmware test              program in the emulator
```

The copper areas have straight edges, cut back in steps. If KiCad fills them again, they stay so: the outlines themselves are cut.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Hardware of the head station

**Designed on paper. Nothing ordered, built or measured.** It is the river unit of `sensornode/hardware` without radar, radar cable, solar panel and charger, with another geophone and another battery. The same circuit board can serve both (`BUILD_board.md`).

```
4.5 Hz geophone --- 5 m shielded cable --- gas tube, 1 kohm, clamp --- ADS1220 --- STM32WLE5 (RAK3172-T) --- antenna
in a steel cup,                                                                      |        |
glued and bolted to rock                                              4 lithium D cells     16 MB flash
```

## What differs from the river unit

| Part | River unit | Head station | Why |
|---|---|---|---|
| Geophone | SM-24, 10 Hz, with 1 kohm across it | **4.5 Hz, SM-6 type with B coil, nothing across it** | A collapse a few km away shakes mostly at 1 to 10 Hz. At 2 Hz the 4.5 Hz type gives about 7 times the signal. Damping without a resistor is 0.56 by data sheet; 1 kohm would make it about 1.5 (calculated) |
| Range | 12.2 mm/s | 8.9 mm/s | No resistor, more volts for the same shaking (28.8 instead of 20.95 V/(m/s)) |
| Battery | 3 LiFePO4 cells, solar | **4 lithium thionyl chloride D cells, not rechargeable, no panel** | See below |
| Radar, RS-485, charger | fitted | not fitted | Not needed |

Coil test: 375 ohm, and about 69 mV of swing (calculated from 28.8 V/(m/s), 11 g and 50 uA). The firmware calls the mass stuck below 30 mV.

## Life at 4,000 to 5,000 m

| Danger | Answer | State |
|---|---|---|
| Cells that may not be charged below 0 C | **Nothing is charged.** The station uses about 1 mA. Four D cells last about 3 years at -20 C by calculation, 14 days were asked for ([POWER.md](POWER.md)) | Solved on paper |
| Snow on the panel, weeks of cloud | No panel | Solved on paper |
| Cold electronics | All chips are rated to -40 C, SM-6 to -40 C, these cells to -60 C | Data sheets |
| Snow over the antenna | 2 m mast. Dry snow hardly weakens 868 MHz, wet snow and ice on the antenna do. **How much is not known here** | Open: choose a place that the wind keeps clear |
| Rime ice on the mast in storms | Short, stiff mast; radio loss shows in the signs of life | Open |
| Frost lifting stones | Geophone on solid rock only, not on boulders or scree | Rule for the site |
| Sun on the box | White box, in the shade of the mast plate; cells must stay below 100 C and are happiest below 30 C | Easy |
| Dead cells left on the mountain | One person takes the old ones down again. They are toxic waste | Rule for the visit |

**Transport of the cells.** They contain lithium metal. Shipped alone they are barred from passenger aircraft as normal cargo (IATA guidance document 2026); fitted in the device, up to 5 kg net per package is allowed there. Ask the airline first. They must never be charged, opened or short-circuited: one fuse for each cell, and an ideal-diode chip so that a fresh cell cannot charge a weak one. **No ordinary diode:** its 0.3 V would matter in the cold.

## Fixing the geophone to rock

1. Solid rock, no loose slab: it rings under a hammer. Brush off lichen and dirt, dry it with a flame or cloth.
2. Steel or aluminium cup with a flat foot. One M8 anchor bolt, 60 mm deep, plus a thin bed of cold-curing epoxy or quick cement. Practice guidance for blasting vibration names bolt, epoxy or rigid cement for rock ([OSMRE report](https://www.osmre.gov/sites/default/files/asp-files/FINAL-REPORT.pdf), search excerpt only). **Check the lowest curing temperature of the glue**: many need +5 C. The bolt alone must hold.
3. **Level to 2 degrees** with a bubble level. The data sheet of the 4.5 Hz SM-6 promises its frequency at 0 degrees of tilt only: this type forgives less than the river unit's.
4. Lid, then a flat stone or a small cairn on top against wind, sun and animals. No contact between cairn and cup.
5. Cable flat on the rock, clamped every 50 cm: a cable that slaps in the wind is a false signal.
6. **At least 5 m, better 10 m, from the mast.** A mast shakes the rock in the wind. Our filter begins at 1 Hz, so it would be heard.

## Mast, lightning, earth

**A direct strike destroys the station. Nothing one person can carry changes that.** The aim is to survive strikes nearby, and to be cheap to replace.

- Not on the ridge line or a summit: some 20 to 50 m below, on the side that sees the next radio. That costs reach but is the best protection.
- Mast: aluminium tube, 2 m, 40 mm, on a foot plate with four M8 anchors, three thin steel guys. Antenna at the top; a bare rod 40 cm above it, on the far side.
- **Everything metal is joined at one point:** mast, box plate, shield of the geophone cable, gas tubes, antenna arrestor. Bonding matters more than the earth itself; an ITU case study of a radio station on a mountain says the same ([case study 2.8](https://www.itu.int/ITU-T/mitigation/docs/Case%20study%202.8-E.pdf), search excerpt only).
- On bare rock there is no good earth. Two copper wires of 10 m, 6 mm2, laid in opposite directions along cracks with soil or moss, clamped. The lightning standard asks for more copper (from memory 16 mm2 and up); that is weight, and a compromise.
- Geophone cable short (5 to 10 m), shield joined at the box end, gas tube and 1 kohm in each wire as in the river unit.
- **Nobody works on the mast when clouds build up.** Plan visits for the morning.

## What one person carries

Weights are guesses unless marked. Tools go down again.

| Item | kg |
|---|---|
| Box with board and glands | 0.7 |
| 4 D cells (data sheet: 90 g each) | 0.4 |
| Geophone in its cup, 10 m cable | 1.2 |
| Mast 2 m in two parts, foot, guys, rod | 3.0 |
| Antenna and lead | 0.5 |
| Copper wire 20 m of 6 mm2 (calculated: 53 g/m), clamps | 1.3 |
| Anchors, glue, small parts | 0.9 |
| **Stays there** | **8.0** |
| Battery drill, bits, hammer, spanners, level, brush | 4.5 |
| Handheld radio tester, spare cells | 1.0 |
| **Whole load** | **13.5** |

One fit person, or two at 5,000 m, where nobody should go alone anyway.

## Parts and prices

Prices of the river unit's parts are those checked on 24 December 2026 in [`sensornode/hardware/PARTS.md`](../../sensornode/hardware/PARTS.md). US$ for one piece, no freight or duty.

| Part | Qty | US$ | Source |
|---|---|---|---|
| RAK3172-T, ADS1220, flash, TPS63900, TPS7A02, gas tube, antenna lead | 1 each | 14.4 | PARTS.md, checked |
| Geophone 4.5 Hz, 375 ohm, vertical | 1 | 30 | PARTS.md, unverified. The checked second source costs 92 |
| Lithium D cells, Saft LS 33600 | 4 | about 58 | EUR 12.36 each without tax, [nkon.nl](https://www.nkon.nl/en/saft-ls-33600-lithium-battery-3-6v.html), 24 December 2026; exchange rate 1.17 is a guess |
| Antenna 5.8 dBi | 1 | 30 | PARTS.md, checked |
| Antenna arrestor | 1 | 32 | PARTS.md, checked |
| Box, two glands | 1 | 14 | PARTS.md, checked |
| Board, share of five | 1 | 11.5 | PARTS.md, worked out |
| Cell holder, fuses, diodes, small parts | - | 15 | guess |
| Mast, anchors, guys, copper, cup, glue | - | 70 | guess |
| **Sum** | | **about 275** | about 130 of it guessed or unverified |

## Radio

Same settings as the river unit: 865 to 868 MHz, SF9, 14 dBm. By its calculation more than 10 km in free view, 2.4 km around bends, 0.35 to 0.8 km in a winding gorge without view. **A valley head often has no view of the river units.** The place must see either one of them, the gateway or a relay; a second head station can be the relay, as every unit passes frames on, at most twice. This decides the site as much as the rock does, and only a walk with a tester answers it. Permission for the radio in Nepal is open, as for the river units.

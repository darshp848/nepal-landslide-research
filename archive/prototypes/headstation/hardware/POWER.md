> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Power

Written by `python3 headstation/hardware/calc/power.py > headstation/hardware/POWER.md`. **Calculated, nothing measured.**

| Use at 3.3 V | Quiet day, mAh | Day with one false alarm, mAh |
|---|---|---|
| Converter for the geophone, always on | 12.4 | 12.4 |
| Processor, 2 % awake | 1.7 | 1.7 |
| Receiver, 20 ms every second | 2.5 | 2.5 |
| Sleep currents | 0.6 | 0.6 |
| Transmitter, signs of life | 4.8 | 4.8 |
| Transmitter, alarms | 0.0 | 1.3 |
| Receiver during alarms | 0.0 | 1.2 |
| **Sum** | **22** | **24** |

Battery: 4 lithium thionyl chloride D cells in parallel, not rechargeable, 360 g. Of the data-sheet capacity 80% is counted (guess).

| Temperature all the time | Quiet | One false alarm a day | One a day, relaying two other units |
|---|---|---|---|
| 20 C | 2046 days | 1848 days | 1353 days |
| -20 C | 1727 days | 1560 days | 1141 days |
| -40 C | 1233 days | 1114 days | 815 days |

**Pass mark M5, fourteen days without sun at -20 C: 1560 days, passed.** One cell alone would last 409 days.

So the station needs **no solar panel**: snow on a panel, weeks of cloud and cells that may not be charged below freezing no longer matter. The price is a visit with new cells: plan it **every 12 months**.

| While sending (92 mA from the 3.3 V side) | |
|---|---|
| Current from each cell at 20 C | 26 mA, cell voltage about 3.45 V; data sheet limit 250 mA at +20 C |
| Current from each cell at -20 C | 29 mA, cell voltage about 3.05 V; data sheet limit 250 mA at +20 C |
| Current from each cell at -40 C | 33 mA, cell voltage about 2.7 V; data sheet limit 250 mA at +20 C |

The 3.3 V converter works down to 1.8 V. The first pulse after weeks of rest can sag lower (passivation); a sign of life every 10 min should keep the cells awake. A frame lasts 1.3 s, too long for any handy capacitor to bridge. **Test it cold on the bench.**

**Weak point:** the voltage of these cells stays flat and then falls quickly. The warning "battery low" at 3.00 V (goodbye at 2.60 V, other than in the river unit) may come only days before the end, so the calendar decides, not the voltage.

## If the river unit's rechargeable battery were kept

Three 6 Ah LiFePO4 cells give 9.07 Ah at -20 C, enough for 190 days without charge. That also passes the mark, but in a winter below freezing the cells may not be charged for months, and nobody sees whether the panel is under snow.

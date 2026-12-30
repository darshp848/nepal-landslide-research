> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status, 24 December 2026

## Run here

- **C and Python decide alike** on 53 event recordings and 10 background months: 451 alarms, at most 1 s apart. Both were written by the same author from the same rule, so this shows that the arithmetic agrees, not that the rule is right.
- **Ten months of real noise from 7 stations** through the whole firmware in a simulator: no crash, no stuck state, no sign of life later than 604.7 s (limit 605, a narrow pass). One of the months ran with memory and overflow checks.
- **1,000 made-up collapses on a busy radio channel**: message out at most 4.4 s after the decision.
- 164 checks with made-up signals and faults, among them an **unchanged** river unit and gateway of pull request 1 as listeners.
- The detector on an **emulated** Cortex-M4: same alarm as on the PC, 136 instructions a sample. No floating point.
- Replay of 16 collapses, 27 earthquakes and 10 pairs of stations: [RESULTS.md](RESULTS.md).

## Calculated

- Life on battery, clipping level, damping, coil test: [POWER.md](../hardware/POWER.md), [hardware](../hardware/README.md). Program size and memory of the linked code.

## Reported by others

- Data-sheet values: Saft LS 33600LM (curves read by eye), SM-6 (search excerpt for temperature and tilt), river unit's parts. Collapse times, places and volumes: table of the study `notquake`. Earthquakes: USGS list. Cell price: shop page, 24 December 2026.

## Guessed

- 47 kB of program and memory for the hardware layer that nobody has written. 80 % of the cells' capacity. Most weights, and prices marked so. Causes of the daytime alarms. **All thresholds:** chosen by reasoning, not fitted.

## Not done

- No station built, no hardware layer, no circuit drawing, no part ordered, nobody asked for anything.
- Not measured: radio reach, cold, wind on the mast, lightning, ice on the antenna.
- Three background stations on the old road into Tibet were planned and had no open data; 5 collapses and 22 earthquakes had no usable record.
- The detector got one day of noise before each event, not 30.

## Weak points

1. **False alarms.** About 29 a year at the empty place, hundreds to thousands near people. `valleyhead` drops a rule above 52 a year. The site must be chosen by listening first, for weeks.
2. **Misses.** 5 of 16. Oso (18 km) and Taan Fjord (17 km, 76 million m3) were too faint at 1 to 12 Hz for the limit of 0.5 um/s. "Within 20 km" is too hopeful for this rule.
3. **Two stations agreed in 4 of 10 collapses**, mostly because one of the two did not hear it, once because the starts were 28 s apart. The window was left at 15 s: widening it after seeing this would be tuning on the test.
4. **Slow decisions at Iliamna,** up to 63 s after the first loud second: long small shaking before the main slide.
5. **Faint alarms depend on where a second begins:** shifting it by a quarter second changes single alarms in most background months, none of the 16 collapses.
6. **Overloaded recorders** (flat tops) look like a long shaking. The planned station overloads at 8.9 mm/s. It marks such records, but the rule does not use the mark.
7. A partner destroyed by the collapse still counts as alive for up to 35 min, so the survivor says `WATCH`, not `FLOW`.
8. A geophone of 4.5 Hz must stand level within about 2 degrees.
9. Battery end comes with little warning; change the cells every 12 months.

## Snow, cloud and cold: solved?

**On paper, yes:** no panel and no charging. The river unit still counts frost days as days without sun; it could take the same cells only if its radar used less power.

## Needed from others

See the end of [MESSAGE.md](MESSAGE.md): gateway, flash access in `sn_hal.h`, `sn_link`, alarm software. For the board: geophone input without the 1 kohm resistor, an ideal-diode input for four lithium D cells, charger left out.

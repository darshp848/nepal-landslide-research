> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What is proven, what is only designed

Three levels. Nothing here is proven in the field.

## Shown by running it on a PC, with made-up signals

| Claim | Evidence |
|---|---|
| The firmware raises an alarm for flows of the published size and depth, also with one sensor, one unit or the radio link broken | 25 judged scenarios, all passed: [HOST_TEST_RESULTS.md](HOST_TEST_RESULTS.md) |
| 0 false alarms in 1300 made-up disturbances | The same. True rate up to 0.23 % for this mixture |
| Direction right and speed within 25 % in 200 of 200 made-up flows (3-48 m/s) | The same |
| The code runs on the processor type of the module, without floating point, 11.9 kB of code, 10.8 kB of memory for a unit | Unit tests on an **emulated** Cortex-M4 |
| The alarm software can read the messages | Its own reader took all sample lines |

## Calculated from data sheets and papers, not measured

- Signal against noise, power budget, radio reach, radar supply through the cable, coil test: [NUMBERS.md](../hardware/NUMBERS.md)
- Block diagram, pin map, protection: [hardware/README.md](../hardware/README.md)
- Prices: most were seen on the shop's page on 2026-12-24, some are guesses: [PARTS.md](../hardware/PARTS.md)

## Not done

- **No circuit drawing and no board layout.** Block diagram, pin map and connections are there.
- **The hardware layer for the real processor is not written.** `firmware/include/sn_hal.h` lists the functions; only the PC version exists.
- **The gateway is a library, not a program.** It judges silence and writes the signed lines. Modem, clock and battery handling are missing, and its power budget too.
- No tool yet to read the recordings out of the flash memory.
- No part ordered, no test on a table, no field test, no permission asked from anybody.

## Weak points found

1. **Geophones alone miss most flows:** none of the weak ones (up to 50 um/s at 15 m), half of the strong ones (500 um/s). The design needs the radar above the water.
2. **Herds at all units at once** gave 28 false alarms in 200. Trucks in a row with all radars broken: 32 in 200.
3. **Beside a busy road the battery lasts about 8 days without sun, not 30.** Limit: about 17 loud trucks a day.
4. Days below freezing count as days without sun, because the cells may not be charged.
5. A very fast flow (30-50 m/s) reaches the second unit about when the alarm goes out. Only places further down gain time.
6. The flow strengths come from a few streams in the Alps and Taiwan. S04 to S06 are strengths at a single frequency, so the true shaking may be larger. For Himalayan floods near the river, no value was found.
7. Working out the circuit revealed four faults that all host tests had passed. More of this kind must be expected on the first real board.

## Open questions for other people

- Regulator (NTA): do relays count as "backhaul"? Power limit? Type approval for prototypes? Iridium?
- Alarm session: sign of life every 10 min or 60 s, and the other points at the end of [message.md](message.md#to-settle-between-the-two-sessions).
- Site session: real distances along the river, height above the water, distance from the road, a bridge for each radar.

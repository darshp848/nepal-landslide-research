> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Sensor unit for valleys below unstable slopes

Three cheap units along a river notice a debris flow or flood wave, agree by radio, and warn places further down, whichever slope has failed.

**Status: a design and firmware tested on a PC with made-up signals. No hardware exists. This is not a warning system.**

| Read | For |
|---|---|
| [docs/ONE_PAGE.md](docs/ONE_PAGE.md) | everybody |
| [docs/STATUS.md](docs/STATUS.md) | what is proven, what is only designed, weak points |
| [hardware/README.md](hardware/README.md) | block diagram, pin map, protection |
| [hardware/PARTS.md](hardware/PARTS.md), [NUMBERS.md](hardware/NUMBERS.md) | parts with prices; signal against noise, power, radio, cost |
| [docs/DECISIONS.md](docs/DECISIONS.md) | the reason for every choice |
| [docs/message.md](docs/message.md) | message formats |
| [docs/HOST_TEST_MARKS.md](docs/HOST_TEST_MARKS.md), [HOST_TEST_RESULTS.md](docs/HOST_TEST_RESULTS.md) | pass marks, written first, and results |
| [docs/TEST_PLAN.md](docs/TEST_PLAN.md) | table, road, creek: what to do next |
| [docs/COMPARISON.md](docs/COMPARISON.md) | other systems |
| [docs/SIGNALS.csv](docs/SIGNALS.csv), [SYSTEMS.csv](docs/SYSTEMS.csv) | sources with quotes |

## In short

| | |
|---|---|
| Sensors | Geophone in the ground, radar level gauge above the water |
| Decision | On the units: two must agree. Shaking must move down the valley; a rise of the water seen by two units counts in any order |
| Parts for one unit | **US$217, not 150** (196 of it from checked prices); about US$130 with a cheaper geophone, panel and antenna whose prices are partly unverified |
| Three units with posts and a mobile gateway | about US$915 |
| Without sun at -20 C | 105 quiet days, 43 days with ten loud trucks a day (calculated) |
| Radio between units | 0.35 to 2.4 km (calculated), units 1 km apart |

## Run the tests

```bash
make -C sensornode/firmware test
```

Needs `gcc`, `make` and Python 3. With `arm-none-eabi-gcc`, `qemu-system-arm` and `cppcheck` it also runs the checks for the real processor type; without them it says "skipped". Takes about half a minute. `make judge` repeats the full judged runs.

Calculations:

```bash
python3 sensornode/hardware/calc/run_all.py
```

## Firmware folders

- `src/`, `include/`: detection, voting, radio, recorder. No floating point, no operating system. `sn_gate`, `sn_json` and `sn_site` belong to the gateway.
- `sim/`: a valley with river, flows, trucks, earthquakes, radio and three units, in place of the hardware layer.
- `test/`, `tools/`: tests, and readers that share no code with the firmware.

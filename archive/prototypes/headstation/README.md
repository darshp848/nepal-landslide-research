> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Head station: a ground-shake sensor near the top of a valley

A box on firm rock listens to the ground. If the shaking looks like a large collapse, it says so by radio within seconds. It is meant as the first alarm; the units at the river confirm it.

**This is a design and tested software. No station has been built. It is not a warning system and nobody may rely on it.**

## How it decides

It rings when the ground shakes at least ten times more than usual, for 15 of 20 seconds, and keeps shaking instead of fading. A start with one or two sharp jolts looks like an earthquake and is held back, unless the strong shaking lasts half a minute.

## What came out

| Question | Answer |
|---|---|
| Does the software do what it should? | All five pass marks met, two of them by calculation or with a guessed part ([RESULTS.md](docs/RESULTS.md)) |
| Real collapses within 20 km | 11 of 16 recognised at the nearest usable station. **Half of them are from one volcano, and this checks the code, not the idea** |
| Near earthquakes | 9 of 27 rang falsely, 8 of those on old recorders that were overloaded |
| **False alarms, quiet place at 4,200 m in Nepal** | **About 29 a year** (12 to 61), from three months |
| **False alarms, two places 2,000 to 3,200 m high** | **About 900 and 2,800 a year**, mostly in daytime: probably people and vehicles |
| How soon? | The rule is met 15 to 63 s after the shaking gets loud (middle value 36 s). The message is out at most 4.4 s later |
| Power | About three to four years on four non-rechargeable cells at -20 C, by calculation. No solar panel, so snow and cloud do not matter |
| Weight | About 8 kg stays there, 13.5 kg to carry with tools (mostly guessed) |

**What that means.** The place decides more than the software. Beside a path, road or village this rule is useless. In an empty valley head it would still cry wolf about every two weeks, so one station alone must never start a siren. Two stations that agree are built in, but agreed in only 4 of 10 collapses.

## Where to look

| | |
|---|---|
| [docs/STATUS.md](docs/STATUS.md) | What was run, calculated, reported and guessed; what is missing |
| [docs/PASS_MARKS.md](docs/PASS_MARKS.md), [docs/RESULTS.md](docs/RESULTS.md) | Marks set before the first result, and every result |
| [docs/DETECTOR.md](docs/DETECTOR.md), [settings.json](settings.json) | The rule; every threshold in one file |
| [docs/MESSAGE.md](docs/MESSAGE.md) | Radio messages, two stations, what happens when one is silent |
| [hardware/README.md](hardware/README.md), [hardware/POWER.md](hardware/POWER.md) | Parts, cold, rock, mast, lightning, weight, power |
| [docs/TEST_PLAN.md](docs/TEST_PLAN.md) | Table, building, railway or quarry |

```bash
make -C headstation/firmware test     # 15 seconds; needs gcc and Python 3, better also arm-none-eabi-gcc and qemu
```

To repeat the replay (Python with obspy and scipy, about 6 GB of open data, no login): `make -C firmware replay_bin`, then in `replay/` run `run_events.py`, `run_background.py 0` to `12` and `report.py`.

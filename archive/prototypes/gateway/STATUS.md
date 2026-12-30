> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status, 24 December 2026

**A program, tested in a simulator. No box, no modem, no permission.**

## Pass marks

Second judged run, seeds from 10001, output in [results/judged.txt](results/judged.txt). How each mark is counted, and every change to it: [PASS_MARKS.md](docs/PASS_MARKS.md).

| No | Mark | First run (seeds from 1001) | Second run |
|---|---|---|---|
| 1 | At least 99 % within 60 s with a network up | passed, 99.75 % | **passed**, 7,789 of 7,801 = 99.85 % (95 % interval 99.73 to 99.91) |
| 2a | None lost, random power cuts | passed | **passed**, 0 of 72,749 stored items lost. 1 alarm in 10,000 was never heard: no frame got through while the box had power |
| 2b | None lost, cut at every byte written | passed | **passed**, 0 failures in 27,431 runs |
| 3 | No siren from repeated, broken or wrongly signed messages | **failed**, 2 of 11,094 | **passed**, 0 of 10,966. **Not claimed against a stranger who knows the box:** he got 9 false starts in 100 worlds |
| 4 | 30 days without a crash or growing memory | **failed**, grew 96 kB on day 2, then stopped | **passed**, 4 kB; memory checker found no error in 8 x 30 days |
| 5 | A dead unit reported within 25 min | **failed**, 904 of 906 | **passed**, 899 of 899, slowest 17.2 min |
| 6 | Siren within 2 s (own mark, weakened: see its page) | passed | **passed**. Within 2 s of the very first true frame: 90.3 %; the rest mostly 5 to 11 s, worst 247 s |
| 6b | Siren stops in time (own mark, added after the review) | **failed**, 140 s too long | **failed once**: 4 s too long in 240 simulated days, after a restart while the clock was being put right. 0 in the 10,000 alarms. Left as it is |
| 7 | At most 1 living unit called dead per unit and month (own) | passed | **passed**, 0.15 |
| 8 | Fits the river unit's processor (own) | passed | **passed**: 12 % of program memory, 41 % of working memory, without stack; 1,664 checks pass on an emulated Cortex-M4 |
| 9 | The real program, killed 76 times (own) | passed | **passed**, 40 of 40 alarms arrived |

**Not counted in mark 1:** 1,145 alarms with a power cut within a minute (966 of them were in time all the same, the slowest took 12.8 h), and 1,054 with no network at all (up to 18.5 h).
**Weakest case:** only Starlink up: 3 of 4 in time, because it must be switched on first.

## Run here

- Everything in the table, on a PC and an emulated processor.
- The real firmware of three simulated river units (pull request 1) fed the box: first alarm out 4 s after the front reached the first unit, siren before it reached the third, all three destroyed units reported.
- The alarm software's own reader (pull request 2) took all lines; the only ones it refused had been overtaken by newer ones.
- A skeptical review by a second agent, before the first judged run: 13 faults in the program and 8 in the judge. All serious ones were mended, most with a test of their own.

## Calculated

- Power, mass and cost ([POWER.md](docs/POWER.md)). Seven days without sun at -20 C: 0.45 W with mobile only, 0.75 W with Iridium, 1.5 W with the fixed satellite, 40 W with Starlink always on.
- Air time by satellite while mobile is away: about 7 kB, some US$ 7, a day.

## Reported by others, not checked by us

- Makers' figures for the links and parts: [data/links.csv](data/links.csv), [data/power_parts.csv](data/power_parts.csv). Collected by helper agents. Looked up a second time in the originals: the ban on "backhaul" (policy 7.4.3), current, delay and lowest angle of the ST 2100, power and temperature of the Starlink Mini, charge per message of the Iridium 9603, two Victron prices. All agreed. The rest was not checked again.
- Rules in Nepal: [NEPAL_RULES.md](docs/NEPAL_RULES.md). Not legal advice.

## Guessed

- **How often links, power and radio fail** (`sim/settings.h`). Marks 1 and 5 depend on it.
- The time windows of the siren rules (120 s, 1 h), battery limits, mast, mass of small parts, the sun behind the mountains.

## Only designed or missing

- **No drivers** for any real modem, clock, flash or siren; each link is a simulator. No code for the real processor: that is the job of `board/`.
- **Serial ports:** the module brings out only two, one of them for loading firmware. Three modems need an expander. Not drawn.
- No commands from outside to the box (drill, watch, silence).
- Recordings: the way out is there and tested with made-up bytes; nobody hands the box any yet.
- The box cannot tell that its siren is broken or its wire is cut.
- Contents are not secret, only signed. A stolen box gives away its keys.
- If a unit restarts its count (new unit, cleared memory) it is refused until the box is told to forget it.
- If the box is off for more than about 227 days, a unit that never restarted looks old and is refused. Found by the reviewer; not mended.

## Needed from other folders

1. **`sensornode/`: a question with a random number, and an answer that contains it.** The `ping` command has free bytes for it. Without this, played-back messages cannot be ruled out.
2. **`sensornode/`: during an event the library calls a unit silent after 30 s, also when it has just changed to one vote a minute.** One lost vote then looks like a destroyed unit. Worked around here.
3. **`sensornode/`: its replay memory is lost at a restart, and it takes missed messages up to 32 numbers late.** Closed here from outside; every other user of the library still has it.
4. **`headstation/`:** this box assumes that a station speaks with the same VOTE message as a river unit, and that FLOW means "my own rule is met". If not, the siren rules need another look.
5. **`valleyalarm/`:** a place in the network file for `n1-gw`, which must not count as a second sensor, and a reader for "unit silent".
6. **`board/`:** two or more extra serial ports, a relay for the siren, a button, switched supplies for each modem, a clock chip with its own cell.

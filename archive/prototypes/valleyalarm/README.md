> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# valleyalarm

**This is research software, not a life-safety system.** It must not be used to decide whether people are safe. It writes files to
disk and never sends anything to anyone.

It answers one question: *when a mountain slope collapses, can ground shaking alone start an alarm for the valley below within three minutes?*
A large collapse pushes the Earth slowly (long waves, 17 to 67 s) and shakes it little for its size. An earthquake of the same push shakes much more.
The software watches several seismic stations for "strong push, little shaking", then looks for the flow at sensors beside the river.

## What was found

| Evidence | Result |
|---|---|
| **Real recording, the collapse of 26 August 2026** | Replayed as if live, from the two open stations KKN and EVN, level 1 comes **50 s** after the published start, 5 to 8 minutes before the flow reached the first place in the table (22 km). Position 81 km off, 90 % circle 360 km: enough to say "somewhere here, look now", not enough to name the valley. |
| **Real recordings, false alarms** | Two real eight-station networks in Nepal and Tibet (2003-04, 2015): **2 false level 1 in 32 station-months**, 0.06 per station-month (95 % interval 0.01 to 0.23). The two open stations of 2026: **8 false in 7.2 station-months**, 1.1 per station-month. Seven of those eight came at the time of the first waves of a large earthquake 5,200 to 7,700 km away. |
| **Real recordings, other events** | 5 of 8 landslides found within 300 s, 0 of 60 earthquakes (magnitude 3.8 to 6.6) mistaken for one. |
| **Simulated collapses in real background** | 100 million m3: 87 % and 67 % found with eight stations, 32 % with two. 10 million m3: 62 %, 33 % and 8 %. Median delay 53 s with eight stations. |
| **Everything simulated** | Invented eight-station network: 80 % of 100 million m3 collapses found, median delay 60 s; no false level 1 in 15.6 station-months. This tests the software, not nature. |

9 of 15 pass marks written beforehand were met; every one is listed in [RESULTS.md](RESULTS.md), the failed ones too.
The two open stations are **not** enough for a usable alarm: only one of their nine alarms was a collapse.

![Missed collapses by size](results/planted/miss_by_size.png)

![Misses against false alarms](results/planted/trade_off.png)

## Start here

Python 3.10 or newer.

```bash
cd valleyalarm
pip install -e ".[test,data,plots]"
```

Run all tests (one to two minutes, no internet needed):

```bash
python -m pytest
```

Watch one simulated collapse, from the first shaking to the flow at a sensor:

```bash
valleyalarm demo --out /tmp/demo
```

You get two lines on the screen, a record of every decision (`decisions.jsonl`) and draft warnings (`cap/*.xml`).

## How it works

1. **Listen** (`features.py`). Each station's signal is split into a slow band (0.015 to 0.06 Hz, the push) and a fast band (3 to 8 Hz, the shaking).
   Only the past is ever used; tests prove it.
2. **Locate and size** (`locate.py`, `magnitude.py`). Start times and strengths of both bands are compared with every point of a grid. Out come a position,
   its 90 % circle, the peak force, and an index: local magnitude from the shaking minus magnitude from the push. Below -1.5 it looks like a collapse.
   Waves arriving steeply from a distant earthquake are tried as an alternative explanation.
3. **Decide** (`engine.py`). At least three stations must agree (two in a two-station network, never one) for 10 s.
   **Level 1: collapse detected, check. Level 2: flow confirmed.**
4. **Look at the river** (`valley.py`). Level 2 needs a second key:
   *measured* (a sensor rises when the flow could be there) or
   *silence* (a site that reported regularly stops when the flow could be there, while sites it cannot have reached go on). One silent site alone never does anything.
   Without any level 1, two sensors that rise one after the other down the same valley also count.
5. **Tell** (`messages.py`, `cap.py`). Arrival ranges come from a table of past events. Drafts are CAP 1.2 files with status `Test`; the code refuses to write `Actual`.
   Nepali text is an empty slot (`data/templates_ne.json`) that stays off until a native speaker has reviewed it and signed.
6. **Record** (`record.py`). Every decision is one line, chained by hashes, so a later change shows (`valleyalarm verify FILE`).

Every number that can change a decision is in `data/rule.json`. Its SHA-256 goes into each record. For a two-station network the rule is relaxed automatically
(`rule_for` in `config.py`), so the hash differs there.

## Use it on real data

Download a day from the open archive, then replay it exactly as if live:

```bash
python scripts/fetch_archive.py archive 2026-08-26 2026-08-27 NK.KKN.--.BHZ IO.EVN.--.BHZ
```

```bash
valleyalarm replay archive --network nepal_open --from 2026-08-26T01:30:00 --to 2026-08-26T06:20:00 --out runs/aug26
```

`--fast` gives the same decisions for months of data. For another network, copy a `data/network_*.json` file and give its path.

Live sources are plug-ins in `sources/`: anything that yields packets works. `seedlink.py` and `fdsn.py` use ObsPy.

```bash
valleyalarm live --source seedlink --server HOST:PORT --network nepal_open --minutes 60 --out runs/live
```

Both were tested with stand-in servers only. **No live feed was ever connected**, and whether KKN and EVN stream openly in real time was not checked.
Valley sensors send the small messages described in [docs/sensor_message.md](docs/sensor_message.md).

## Which action is worth it?

```bash
valleyalarm actions --caught1 0.77 --false1 6 --caught2 0.7 --false2 0.06
```

An action pays as long as false alarms per year stay below `events per year x share caught x (benefit / cost - 1)`.
**All costs, benefits and the event rate in `data/actions.json` are invented placeholders.** Only local authorities, with the people who live there, can set real ones.
With the placeholders, 77 % caught (100 million m3, both eight-station networks) and 6 false alarms a year (the measured rate for eight stations):

| Level | Action | Stops being worth it above | Accepted by people (placeholder) | At 6 a year (level 2: 0.06 a year and 70 % caught, both assumed) |
|---|---|---|---|---|
| 1 | Wake duty staff, call valley contacts | 77 a year | 24 | worth it |
| 1 | Close the river road and border post | 3.8 a year | 2 | **too many false alarms** |
| 1 | Stop the hydropower intake | 3.8 a year | 2 | **too many false alarms** |
| 2 | Evacuate the river bank | 8.7 a year | 0.5 | worth it |

The pattern matters more than the numbers: a level 1 at this false-alarm rate can wake staff, and should not close a road by itself.

## Limits

- **One real Nepal collapse.** The 26 August case is a single success with two stations that also give many false alarms. Its place and size were known before the software was written,
  though its recordings were not opened until the rule was frozen. The 10 October collapse could not be tested (EVN has no data that day), and the smaller slide of 26 August 06:00 UTC was missed.
- **Delay is computed, not observed.** Replay assumes that data arrive in 5 s packets, 5 s late. Real links in the mountains can be slower.
- **Simulated collapses are kinder than real ones.** They use the same wave model as the locator, one force pulse, and size-to-force scaling from published landslides. Of the real held-out landslides 5 in 8 were found.
- **Small collapses are missed.** Below about 10 million m3 most are, and those can kill as well.
- **Many big ones are missed too**, 13 to 33 % at 100 million m3 in real background, mostly because the position step rejects them ("grew too slowly", "outside the region"), not because they are too weak. This is the first thing to improve.
- **The 90 % circle is too small** on the NAMASTE network: it held the true place in 116 of 139 cases (83 %).
- **A second collapse within a few minutes is hidden by the first alarm** (in simulation, collapses up to two minutes apart never got an alarm each; five minutes apart, 61 of 100 pairs did).
- **An earthquake just after the collapse can withdraw a true alarm.** With a nearby magnitude 4.5 earthquake one or two minutes later, 43 of 71 and 51 of 80 correct simulated alarms were withdrawn. If it strikes at the same moment, 97 % are missed.
  Found after the freeze, so it is reported and not repaired. Until it is, a person should decide about withdrawals.
- **Data gaps hurt.** In simulation, 5 % of the data missing in short gaps raises the misses at 100 million m3 from 15 to 38 %; 20 % missing hides nearly all. After each gap a station needs three minutes before it counts again.
- **Arrival times come from one past event per valley.** The ranges given at level 1 are right only if the next flow is as fast as the last one (see the figure below). Once a sensor has timed the flow they are rescaled and hold much better.
- **The silence key can be fooled by an earthquake.** With random outages (0.1 per site and day, assumed) 0.6 % of false level 1 reach level 2 by chance. If an earthquake also cuts sites one after the other, up to 28 % do when every fifth site fails and up to 56 % when every second one does (assumed damage). So the level 2 text for silence says "likely but not measured".
- **Valley sensors, their positions, outages and noise are invented.** No real sensor beside a river was used anywhere.
- Only three months of one real eight-station network and one month of the other were held out. The interval on the false-alarm rate is wide, and other seasons can differ.

![Wrong flow speed](results/simulated/flow_speed.png)

![What breaks it](results/simulated/stress.png)

![Second key by chance](results/simulated/silence_by_chance.png)

## What to do next

1. Repair the withdrawal by a following earthquake, and let short data gaps pass without restarting a station. Then freeze a new version and test it on **new** held-out months; those used here are spent.
2. Let the position step accept more of the big collapses that it now turns down.
3. Add a third open station near the valleys, or a check against distant earthquakes: that is what set off seven of eight false alarms of the two-station network.
4. Measure the real delay and outage rate of the data links, and replace the invented valley sensors by a real one.

## Choices made without asking

- Stations: the two open broadband stations near the event (KKN, EVN), plus two past networks whose data are open, to measure false alarms with eight stations. The eight stations of each were chosen by spacing alone, before any waveform was seen.
- "In time" is 180 s, as in the task; "found" allows 300 s. Watched region: 200 km around the two valleys.
- Three stations with a push and two with shaking are needed for level 1; two stations in the smallest network.
- A level 1 is withdrawn only if later data look like an earthquake for a minute, never because the position moved. On development data that had wrongly withdrawn a true alarm (Bingham Canyon 2013).
- Level 1 names every valley near the position, because the position is too rough to choose.
- An expired message says "not an all-clear".
- Outage rates, valley sensor noise, simulated earthquake rates, costs and benefits are assumptions. Each is marked ASSUMED or PLACEHOLDER where it is used.

## What is new here, and what is not

Detecting landslides from long waves is **not** new, and neither is comparing push with shaking. Chao et al. (2017) ran such a system for Taiwan in near real time, and Karasözen & West (2024) built one for Alaska
that reports in about three minutes; it is the closest relative of this package. Debris-flow alarms with sensors beside the channel are older still (Badoux et al. 2009; Schimmel et al. 2018).
What we did not find published is one open package that joins the two, upgrades the alarm with a valley sensor or a silent site, writes CAP drafts, and reports misses and false alarms per station-month with marks fixed beforehand.
We may have overlooked something. See [Credits](#credits).

## Credits

Code and data reused:
- ObsPy (Krischer et al. 2015, [doi:10.1088/1749-4699/8/1/014003](https://doi.org/10.1088/1749-4699/8/1/014003)) reads files and live streams. It is only needed for real data.
- Syngine (Krischer et al. 2017, [doi:10.1785/0220160210](https://doi.org/10.1785/0220160210)) computed the Earth responses in `data/greens.npz`.
- Waveforms: EarthScope archive. Networks NK ([doi:10.7914/SN/NK](https://doi.org/10.7914/SN/NK)), IO ([doi:10.7914/SN/IO](https://doi.org/10.7914/SN/IO)), Hi-CLIMB ([doi:10.7914/SN/XF_2002](https://doi.org/10.7914/SN/XF_2002)),
  NAMASTE (network XQ, 2015; Karplus et al. 2020, [doi:10.1785/0220190394](https://doi.org/10.1785/0220190394)) and the networks around the landslides listed in `scripts/fetch_events.py`. Earthquake lists: USGS.

Ideas and numbers reused:
- Landslide mass from peak force: Ekström & Stark 2013, [doi:10.1126/science.1232887](https://doi.org/10.1126/science.1232887). Upper limit for the force: Kanamori & Given 1982, [doi:10.1029/JB087iB07p05422](https://doi.org/10.1029/JB087iB07p05422).
- Local magnitude: Hutton & Boore 1987, [doi:10.1785/BSSA0770062074](https://doi.org/10.1785/BSSA0770062074). Background noise model: Peterson 1993, [doi:10.3133/ofr93322](https://doi.org/10.3133/ofr93322).
- Near real-time landslide detection: Chao et al. 2017, [doi:10.1038/srep43510](https://doi.org/10.1038/srep43510); Karasözen & West 2024, [doi:10.1785/0320230044](https://doi.org/10.1785/0320230044).
- Debris-flow alarms: Badoux et al. 2009, [doi:10.1007/s11069-008-9303-x](https://doi.org/10.1007/s11069-008-9303-x); Schimmel et al. 2018, [doi:10.3390/s18051658](https://doi.org/10.3390/s18051658), 7 false alarms in 77,300 hours.
- SeisComP ([doi:10.5880/GFZ.2.4.2020.003](https://doi.org/10.5880/GFZ.2.4.2020.003)) was checked: it writes CAP files for earthquakes. No code of it is used.
- Travel times of the flows: `docs/notes/event_timeline.csv` in this repository, with its sources.

## Files

| Path | Content |
|---|---|
| `valleyalarm/` | the package; `simulate/` is the test bench and is never used by the alarm |
| `tests/` | all tests |
| `PREREGISTRATION.md`, `RESULTS.md` | pass marks, written first; what came out |
| `results/real`, `results/planted`, `results/simulated` | tables and figures, one folder per kind of evidence; the first line of each table says which |
| `scripts/` | downloads and the runs on real data |

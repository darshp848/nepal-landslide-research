> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Notes behind droneplace.md

## Choices made without asking
- "Half lost" = 2 or 3 of 5 units, equal chance, all in the first month. After that, losses go on at the rate of the real drone-placed units, and the slope starts to move on a random day from 31 to 365. This is the deciding case. All other readings are in `tables/sim_results.csv`; with half the units lost and the other settings unchanged, none is above 35 %.
- "One holding method on two surfaces" is read strictly: the same method on both. Read loosely (any method per surface) the mark passes, with glue on rock and a screw in ice. The verdict is the same, because finding the slope fails by itself.
- A camera, a ground-shake sensor, Iridium and the fixed satellite are judged by published figures, not by new simulation.

## What the simulation does
`scripts/cluster_sim.c`, 3-hour steps. A unit counts as moving if it is more than 30 mm ahead of its own path of the last week, or 40 mm from where it was 7 days before. "Slope is moving" needs two units that agree in direction and roughly in size. Units that tilted or look snow-covered are set aside. The 30 mm was chosen by the frozen rule on separate runs (`tables/sim_tuning.csv`).

- Hand check: from the loss rate alone, two or more units are alive 35.6 % of the time. So no better sensor could lift the deciding case over 60 %.
- Runs added after the frozen test, not used for the verdict (`tables/sim_extra.csv`): every guess at its best but real later losses 33 %; also no later losses 86 %, or 99.9 % with a finer 20 mm threshold that was not allowed by the frozen rule.
- Within 2 days instead of 24 hours, 10 units refilled every month find 97 %.
- Speed, with no unit lost: 1 cm a day is found within 10 days in 87 % of runs, 10 cm a day within 24 h in 83 %.
- Single slider alone: called "slope" in 1 % of runs. Snow creep under all units: 2 %. A glacier speeding up: 24 %, so the cluster cannot tell a glacier from a slope without a map. The glacier figures (24 %, and 7 false calls a year) were run with the weekly 40 mm test off, because steady ice flow trips it by itself. With it on there are 2.9 separate false calls a year; a call that goes on without a break counts once.
- Refill sum: 10 units, about 16 later losses a year plus 5 in the first month, 0.67 of drops hold, gives about 40 units a year.
- Real-data check, added later (`tables/real_data_check.csv`): the same rule on daily positions of 18 still Swiss stations gave no false call in 27 group-years, and 19 calls in 12 years on six stations that really move. These stations are bolted down on masts by people, so this is the kind side.

## Weakest inputs
1. Loss rate 1.95 per unit and year: 3 losses in about 1.54 unit-years (90 % range about 0.5 to 5). Iceland: end dates of the two drone-placed units are read from the text and figure captions, not from data. The paper blames weak legs for both.
2. Snow push on a unit (236 N at 35 degrees) follows an avalanche-engineering rule that I recalled and did not look up.
3. Glue and screw strengths are cut-down standard values. No pull test in cold, wet or dusty rock exists in the sources. A light unit cannot press a screw into ice by itself; the drone or claws must push. Nobody was found to have done this.
4. The weather model gives a median wind of 1 m/s at 10 m height with gusts of 11 m/s, which is too calm for a mountain face. The truth lies between "41 of 61 days" and "about 1". Only a wind mast can settle it.
5. The air speed under a rotor is a jet formula, not a measurement. It says what could move snow; it does not show that a slope would release.

## Flying days in ten years, 2016 to 2025 (`tables/flying_days.csv`)
At least 2 daylight hours in a row, no rain or snow, low cloud under 30 %, above -20 C, mean wind at most 10 knots, gusts at most 12 m/s.

| Season | Days a year | Worst year | Longest wait |
|---|---|---|---|
| October-November | 41 of 61 | 32 | 8 days |
| December-February | 41 of 90 | 29 | 24 days |
| March-May | 64 of 92 | 54 | 12 days |
| June-September | 40 of 122 | 29 | 25 days |

Mornings are best (6 to 9 o'clock in October and November). The maker's limit and the 10-knot law give the same days, because gusts, not mean wind, decide. If gusts too must stay under 10 knots, about 10 days a year remain. In free air at 6,000 m, wind is under 10 knots only 47 % of the time in winter. A permit of three months covers one season, so monthly refills need four permits or renewals a year.

## The law, checked in the scan
Home Ministry drone procedure 2075, 12 scanned pages in Nepali, read by eye: [ministry page](https://moha.gov.np/post/drone-related-procedure-2019).
- Section 10: daylight only; 5 km visibility; cloud base at least 450 m; surface wind not over 10 knots; no rain, hail, snow or lightning.
- Section 11(kha): permission is "normally not given" within 5 km of the border. 11(nga): nor in protected nature areas; Langtang is a national park.
- Section 12: a permit lasts at most three months. Section 13: it can be extended by at most three.
- Section 16(cha): self-flying drones are banned. 16(chha): no flight over a disaster area without permission.
- Section 16(jha): 15 minutes, 300 m from the user, 100 m high. **Not in the fact-checker's list.** At Langtang 83 % of scar points have ground flatter than 25 degrees outside the scar within 300 m on the map; whether a pilot can safely stand there is not known.
- Section 16(nya): within 5 km of the border no drone of any kind may fly. **Stricter than section 11.**
- Section 16(da): after a disaster, specialists may fly at a set place and time with approval and a security officer present.
- The aviation authority's [requirements](https://caanepal.gov.np/storage/app/media/drone/UAS%20Requirement%20final.pdf) (2020/2021) add: do not drop an object if that endangers others; line of sight; same 300 m and 100 m.
- Later amendments: a light search found none, and 2025-2026 guides still quote the 2075 text. That is not proof.
- Everest flights were halted for five days from 30 April 2026 (trade press). Heavy flights there did go ahead with permission.

**Works without a flight permit:** relay, ground-shake sensor and camera carried in on foot, river stations, satellite radar, and all tests outside Nepal. **Does not:** slope units, or a relay set down by drone. Of 21 relay spots found on the map, 13 lie more than 5 km from the border; the nearest is 2.0 km from the scar centre at 4,275 m. Access on foot was not checked. Border: geoBoundaries map, scar centre 3.7 km.

## Links
Full comparison: `tables/link_comparison.csv`; power: `tables/link_power.csv`; sky view: `tables/sky_view.csv`.
- The "24 Starlink satellites from all 56 river sites" is the commissioner's figure. The river sites were not in the packet and the satellite list server refused the Starlink file, so I could not repeat it. With nominal orbits I get about 19 to 20 in view from the relay spots and 14 from the slope, never none.
- Starlink start-up is reported as 2 to 5 minutes; 10 were taken for the cold. Snow melting is not in the sums: at 60 W it costs 60 Wh an hour, more than twice the relay's daily use with the dish on once a day.
- Full waveforms from the slope units cannot reach the relay: 3.6 kbit/s each, all day, is more than their batteries and slow radio allow. Waveforms come from the ground-shake sensor at the relay.
- The radio misses the 20 dB reserve beyond about 2 km (18 dB at 2.5 km, 14 dB at 4 km). A directional antenna at the relay is therefore in the parts list.
- Licence for Starlink: none on [22 December 2026](https://asiadaily.org/news/23520/), and [July 2026](https://kathmandupost.com/science-technology/2026/07/10/starlink-eyes-nepal-entry-via-bangladesh-but-domestic-regulatory-policy-hurdles-persist). The mobile firm Ncell used OneWeb satellites with the regulator's permission in [September 2026](https://www.nepalitelecom.com/2026/09/ncell-starts-satellite-powered-connectivity-in-flood-affected-region.html).

## Is the drone-placed unit worth it beside a ground-shake sensor?
They do different jobs. The Sedongpu sensor tells people downstream that a collapse has started. It says nothing before. A slope unit might show days of movement before, but only on the slope that was chosen, and only while two units survive. For warning people, the ground-shake sensor is the better first purchase. The slope unit is a research tool for one known slope. Sedongpu also shows the risk to equipment near the valley mouth: one of its towers was destroyed in 2021.

## Block diagram
Slope unit: antenna -> position receiver -> small computer <- tilt and vibration chips; battery -> all; computer -> 868 MHz radio.
Relay: 868 MHz radio, two reference receivers, ground-shake sensor -> computer -> mobile modem (first), Iridium or fixed satellite (reserve), Starlink (only once licensed, once a day); panel -> charger -> battery.

## Who did it before
| Work | What | DOI |
|---|---|---|
| Gili 2026 | Tilt sensors glued by drone, Montserrat; February to November 2024, then knocked loose | 10.3390/drones10110843 |
| Martinez 2026 | Two of four position units set on Icelandic glaciers by drone, 2 kg each | 10.1029/2025EA004549 |
| Zhang 2024 | Six drops, three held, on fairly flat loess in China. The 3 of 6 is confirmed in the paper's own words, seen in a search extract; the full text would not open | 10.1080/19475705.2024.2366374 |
| Jouvet 2020 | The drone itself landed on a Greenland glacier and measured for over 4 hours | 10.5194/gi-9-1-2020 |
| Dini 2021 | 23 boulders tagged by hand in Nepal, 9 moved | 10.5194/esurf-9-295-2021 |
| Yang 2023 | Sedongpu warning station | 10.5194/nhess-23-3015-2023 |
| Weber 2019, Cicoira 2022 | Swiss mountain stations used for noise | 10.5194/essd-11-1203-2019, 10.5194/essd-14-5061-2022 |
| Hamza 2023 | Cheap receivers in the open and in cities | 10.3390/s23052861 |

All DOIs were looked up on 24 December 2026 and lead to these papers. No retraction notice was found for the nine checked for that (Dini 2021 was not). I found no drone-placed unit on a steep Himalayan rock or ice face.

## Running it again
`python scripts/run_sim.py`, `holding.py`, `unit_budget.py`, `make_link_tables.py` need only the zip. `flight.py`, `links.py`, `derive_inputs.py CACHE` download open data; put `scripts` on PYTHONPATH and set DP_CACHE to a folder. `frozen.txt` holds the hashes and times: freeze 1 (marks, scoring) and freeze 2 (settings, scripts), both before any result. `run_extra.py`, `real_data_check.py`, the figures and tables came later. Weather data: Open-Meteo. Terrain: Copernicus DEM. Position data: PermaSense.

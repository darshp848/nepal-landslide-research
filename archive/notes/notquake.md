> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Does the "not an earthquake" alarm work on collapses it has never seen?

**No. Drop it.** Frozen and run on past collapses, the second rule caught 7 of 32 large ones close by (22 %), under the drop line of 30 %. After the earthquake-list check it still gave 13 false alarms a year per station pair; the mark was 5. **I would hand none of the four rules, Rule C included, to a duty officer.**

| Rule | Caught within 3 min* | 95 % (98.75 %) interval | Left after list check | False alarms a year, raw | After list check (95 %) | Marks |
|---|---|---|---|---|---|---|
| Second rule, frozen | 7 of 32 = 22 % | 9–40 (7–45) | 7 | 46 | 13 (8–20) | drop; fail |
| Lower limit, −0.2 | 9 of 32 = 28 % | 14–47 (11–52) | 8 | 61 | 20 (14–28) | drop; fail |
| Rival: slow waves only | 26 of 32 = 81 % | 64–93 (59–95) | 24 | 561 | 222 (200–247) | pass; fail |
| Rule C with its filter | 5 of 32 = 16 % | 5–33 (4–38) | 4 | 46 | 36 (27–47) | drop; fail |

*10 million m³ or more, station within 150 km. The 98.75 % intervals allow for four rules tested. Even then the rival passes on catches, the second rule and Rule C cannot reach 50 %, and every false-alarm rate fails. The drops rest on the counted share: their intervals still reach past 30 %.

![Caught and missed](../cloud/notquake/fig1_caught_missed.png)

One point per collapse. Shaded: the marked group.

![Rules against both marks](../cloud/notquake/fig2_marks.png)

Thick bars: 95 % intervals; thin: 98.75 %. A useful alarm sits in the green corner.

## How it was done (measured here)

- **Order.** Rules, code and protocol were hashed at 03:16 UTC on 24 December 2026, the case list at 03:28, before any collapse record was fetched. The code gives back the known Nepal results: 35 s for August; October only with the lower limit.
- **Cases.** 97 collapses listed, mostly from the [USGS landslide database](https://doi.org/10.5066/P90VGCSK) and [Ekström & Stark 2013](https://doi.org/10.1126/science.1232887) (table read, paper not read in full). 55 met the rule; 49 had an open usable record within 300 km. Reasons for the rest: cases.csv.
- **Quiet days.** 582 random station-days on 43 station pairs, 2000–2026, all seasons; 359 earthquakes of M4.5–7 at all distances.
- **Two repairs after the freeze,** both to station choice. The second came after a first scoring, for a station full of gaps (Sikkim); before it the count was 7 of 33.

## Where it works

All sizes and distances: 8 of 49 (16 %, 7–30). Alarms came 12 to 101 s after the start, median 52 s.

- By volume: 1 of 12 below 10 million m³; 4 of 28 from 10 to 60; 3 of 9 above 60.
- By distance: 0 of 10 within 20 km; 2 of 10 at 20–50 km; 4 of 13 at 50–100; 2 of 9 at 100–150; 0 of 7 beyond.
- Counting each place once: 5 of 24 in the marked group (21 %).

It was tuned at 59 km and works best near there.

## What a miss is made of

![Why collapses were missed](../cloud/notquake/fig3_why_missed.png)

Left: causes, by tests fixed beforehand. Right: the rule's ratio against distance.

- **The idea itself, 17 of 41.** The rule wants little fast shaking. Close stations record plenty, so the collapse looks like an earthquake.
- **Weak slow waves, 12** (small size, slow start or noise; not separable here). **Weak fast shaking, 4.**
- **A distant earthquake at the same time, 8.**
- **Clipped records: none. Late alarms: none.** Side-on stations: no clear pattern in the 33 cases with a mapped direction.

## False alarms

The second rule flagged 97 of the 359 earthquakes, and 20 of the 188 below M5.5, which the check lets through. Of 21 false alarms left on the quiet days, 16 fit a listed earthquake of M4.6–5.4.

**Minutes the check costs:** an M5.5+ earthquake first appears on the USGS list after 17 min (median of 150); nine in ten are there within 28 min. So a real collapse stays unconfirmed for up to half an hour. The check also cancels real ones: 5 of the rival's 35 catches fell within an hour of a distant earthquake (two probably were that earthquake, as they came before the collapse). Checking down to M4.5 would cut the second rule to 3 a year (1–7), but would blank out 52 % of all time.

## The simple rival

It catches far more, so the fast-shaking test hurts. But 222 false alarms a year rule it out as an alarm. It is only a first step: many stations must then agree on a place. That is already published: [Karasözen & West 2024](https://doi.org/10.1785/0320230044) locate Alaskan landslides from three-minute windows of slow waves, and report seven found live in summer 2023. Taiwan has run [a similar system](https://doi.org/10.64862/ajeg.2025.2sp.96.233) since 2015 (not read in full). I tested neither.

## Rule C

The other chat's files were hashed at 04:11 UTC, then run unchanged on the nearest usable station. (For slow-sampling stations I had to cap one filter that the rule itself does not use.) It reproduces both Nepal collapses (39 s and 69 s). I already knew my own rules' catches.

- **Misses, 27 of 32:** 9 because the five minutes before were not quiet, 8 with slow waves below 20 times background, 6 on the ratio, 3 removed by its filter (Mount Steller, Mount Steele, Lamplugh), 1 without a jump in fast shaking.
- **Best at ignoring earthquakes:** 24 of 359 flagged.
- **False alarms:** 3.8 per 30 days before the check, 3.0 after, against 0.6–0.9 reported at Kakani.
- **Its filter needs 5–10 Hz,** which 13 of the 49 case stations do not record; there its alarms stand, by its own text.

**Station noise above five times normal:** 5.3 % of hours overall, 4.7 % at the middle station, from 0.3 to 14.3 %; 3 of 40 stations were above 10 %. Of Rule C's 57 leftover alarms, 15 fell in such hours, and 19 came from one station in an Icelandic caldera. On mostly normal days it still gave 29 a year, so bad stations are not the whole reason.

## For a duty officer

If someone ran the second rule anyway: this alarm means the ground moved slowly and strongly, as in a big collapse. It does not say where. It is nearly always wrong: about 46 times a year at one pair of stations, and still 13 after you check the earthquake list. It also stays silent for about four in five big collapses, so silence does not mean safe. If it rings, look at the earthquake list now and again after 30 minutes. Call the earthquake centre on duty and ask what they see. If they cannot explain it, call the flood office, then the emergency office downstream. Do not order people to move on this alarm alone.

## Limits

- Many cases are known because seismometers saw them, so true catch rates are probably lower (inferred).
- 20 of 49 cases are in Alaska or Yukon; one is in the Himalaya, one in the Karakoram.
- Volumes are published values, some uncertain by half; two come from mass.
- False alarms cluster. Counting days with alarms, the second rule gives 9.5 a year (5.3–15.6), a narrower fail.

Coverage: I read Karasözen & West in full; other papers gave only times and volumes, from abstracts, tables or excerpts. Five untested cases rest on general knowledge, marked so.

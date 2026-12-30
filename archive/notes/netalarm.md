> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# netalarm: does agreement between several stations work where one or two failed?

**Undecided, and close to "drop".** The unchanged software caught 6 of 17 new large collapses (35 %) and rang falsely 25 times per network and year. A pass needs 50 % and at most 12. One catch fewer would have meant drop. Last week's frozen rules caught 3 of the same 17, slow waves alone 11. Agreement is not ready to warn anyone.

Numbers are measured here unless marked [reported] or [inferred]. Brackets hold 95 % intervals.

| | Caught within 300 s | False per network and year | Mark |
|---|---|---|---|
| **Up to eight stations** | **6 of 17 = 35 % (14–62)** | **25 (18–35)** | **undecided** |
| Each place once | 5 of 14 = 36 % (13–65) | same | |
| After the earthquake list | 6 of 17 | 8 (4–14) | |
| Nearest three stations | 2 of 17 = 12 % (1–36) | 4 (1–10) | drop |
| Development events, 10 million m³ or more | 8 of 9 | | |
| Events seen before, same size | 5 of 6 | | |

![Caught and missed](../cloud/netalarm/netalarm_fig1.png)

Shaded: 10 million m³ or more. The software does far better on events its makers had used (13 of 15), so only new ones count.

All six catches lay within 50 km of the true place (median 5 km). Median delay: 67 s (31–137). The list check struck out none, but it takes 17 to 28 minutes.

![Against the marks](../cloud/netalarm/netalarm_fig2.png)

## How it was done

- **Frozen first:** software, rule and recipe hashed at 05:11 UTC, 24 December 2026. The software's own tests pass here, and its published landslide table came out identical.
- **Cases:** the sealed 55. 43 had three or more usable stations: 27 new, of which 17 large; 10 development; 6 seen. No cases had to be added. Station counts: case table.
- **Quiet days:** 550 random days on 30 networks, all seasons: 16.7 network-months. 35 false alarms.
- **Earthquakes:** 301 of the 359 records had such a network. (These are 341 different earthquakes; my last report did not say so.)

## What rings falsely

Of 35 false alarms, 24 came with a listed earthquake of M5.5 or more (21 of them over 1,000 km away, one 81 km), 9 more with one of M4.5 or more; 2 have no listed cause. Checking down to M4.5 leaves 1.4 a year and strikes out no catch, but such checks cover about half of all time.

| Earthquake distance | Raised level 1 |
|---|---|
| under 300 km | 5 of 62 (8 %) |
| 300–1,000 km | 14 of 80 (18 %) |
| 1,000–3,000 km | 6 of 74 (8 %) |
| over 3,000 km | 2 of 85 (2 %) |

Together 27 of 301 = 9 % (6–13), against 0 of 60 [reported by its makers, Alaska only].

## What a miss is made of (11)

- **Too few stations hear it: 7.** Four fell in one typhoon in Taiwan: slow waves showed on three to seven stations, fast shaking on one or none. Storm noise probably hid it [inferred].
- **Position step: 2** (Hunza, Mount Steele).
- **Taken for a distant earthquake: 1** (West Salt Creek; the case table files it under position step).
- **Agreed, but not for the required 10 s: 1** (Xinmo).
- Gaps, or taken for a near earthquake: none.

## Smallest network, largest spacing

![Number of stations](../cloud/netalarm/netalarm_fig3.png)

- **Six stations.** With three to five it caught 2 or 3 of 17.
- **Third-nearest station within about 100 km** (chosen after seeing the results): 5 of 6 caught, against 1 of 11 beyond. Used events worked out to 161 km; beyond 200 km nothing did (0 of 7).
- **But dense networks also ring more:** 40 a year (27–58), and 15 (7–27) after the list. So no layout tested meets both marks.

## Langtang [inferred]

No. NK.KKN is 60 km away and live; IO.EVN is 131 km away and not live [reported]; IN.SHL, at 696 km, is far too distant. The software needs three stations to start and about six to work.

At least five more live stations are needed, two or more of them within 100 km, on different sides: west, east and, if possible, north in Tibet. Today everything lies south or south-east.

One lead: seven open broadband stations (network 21, a university array) stand 25 to 48 km south. I found data from December 2022 to March 2026, none on four later dates; their listing ends on 31 December 2026. Kept and streamed live, they would give six usable stations with KKN and EVN, though all on one side.

## For someone deciding whether to buy stations

This is not a warning system. In our test it missed about two of three large collapses, and it rang falsely about twice a month. It cannot say whether a flood follows. Stations help only in number: with three to five it caught little. Networks of eight, the third within 100 km, found most collapses but rang even more often. So do not buy stations for this software alone. Buy them if they also serve earthquake and flood work, if someone will maintain them for years, and if a person checks every alarm. First ask whether the seven existing stations can stay and send data live. Then test for a year before anyone relies on it.

## Limits

- 17 cases are few; the interval covers both drop and pass.
- All six catches were in Alaska, western Canada, Iceland or New Zealand.
- Many cases are known only because seismometers saw them, so true catch rates are probably lower [inferred].
- False alarms bunch by network: resampling whole networks gives 12 to 39 a year.
- Only stored records were used, with an assumed 5 s delay.

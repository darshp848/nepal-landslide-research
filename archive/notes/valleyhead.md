> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# valleyhead: can one or two sensors near the slope raise a trustworthy alarm?

**No, not with these rules: drop them.** On sealed collapses of 1 million m³ or more, the chosen rule (loudness plus shape) caught **0 of 17**, with 12.5 false alarms per station and year. Loudness alone caught 3 of 17, with 169. The shaking shows on 16 of 17 records, but no rule told it apart in time. An automatic alarm near the valley head should not be the first recommendation.

Measured here unless marked.

| Rule | Caught (95 %) | Places with a catch | False per station and year (95 %) | Verdict |
|---|---|---|---|---|
| a: 40 times usual noise for 60 s | 3 of 17 = 18 % (4–43) | 2 of 7 (4–71 %) | 169 (86–276) | drop |
| **b: loud plus shape (chosen)** | **0 of 17 (0–20)** | **0 of 7 (0–41 %)** | **12.5 (6–20)** | **drop** |
| c: either, on two stations | 0 of 12 | 0 of 3 | a: 37, b: 2 | undecided, too few places |

![Alarm times](../cloud/valleyhead/fig1_large_collapses.png)

† Dead radio links, counted missed.

**Beforehand** I guessed: undecided 56 %, drop 35 %, supported 9 %.

## Why it fails

- **Too late.** Rule a rang 96 to 186 s after the first shaking in six cases; three hit my search limit, so are minimums. Allowing 150 s gives at most 8 of 17. By the catalogue's start times it caught 9.
- **Overfitted.** Rule b caught 2 of 3 tuning collapses, after about 179,000 combinations tried.
- **No setting helps.** The best loudness setting in hindsight caught 12 of 17, ringing falsely 800 times a year.

![Trade-off](../cloud/valleyhead/fig2_tradeoff.png)

## Collapses found only on satellite images

21 collapses in one Alaskan region (sizes guessed from area); 98 % of window days scanned. Rule a had an unexplained alarm in 6 windows; chance alone gives about 5. With one listed "ice quake", at most 7 of 21 (33 %) were caught.

## False alarms

![False alarms](../cloud/valleyhead/fig3_false_alarms.png)

- 1,026 healthy days at 17 sealed stations (49 to 64 each); 24 dead-sensor days apart.
- Rule b: nearly all distant earthquakes. Rule a: mostly weather and rivers.
- Near earthquakes, M3.5 or more, sampled (163 of 2,813, at most 12 per station): rule a rang for 94, rule b for 2.
- Noise window shifted a month: a 415, b 11 a year; catches unchanged.
- **Worst month** of four unbroken summers: 89 (rule a, Redoubt, July 2010, one of them volcanic tremor); rule b's worst was 2.

## Other questions

- **Distance.** Rule a rang in time on 11 of 23 records under 5 km, 5 of 25 at 5–10 km, 4 of 18 at 10–20 km. Too few places.
- **Size.** The estimate is typically wrong by a factor of 6 and called none of the 17 large.
- **Small falls, real but harmless.** Of 40 smaller sealed ones, rule a rang for 4, rule b for 1.
- **Cheap 4.5 Hz geophone beside a real glacier stream.** No size up to 100 million m³ was caught reliably at 5, 10 or 20 km. Best: half, from 10 million m³ at 5 km. One of four templates is late even undisturbed. Loudness scaling and sensor noise are guesses.

## How far to trust this

- Eight of the 17 are from one volcano, Iliamna.
- **Two repairs after opening:** a rounding fault, and overlooked Swiss sensors. Before: a 2 of 15, b 0 of 15.
- **Data access.** EarthScope's daily limit blocked us. Afterwards 8 waveform requests (speed tests, 5 delivered, unused) and about 530 station lookups still reached its servers, possibly from other addresses. That has stopped. Waveforms used come from its open AWS copy and European centres. Missing: Mount Steller, Askja, Mount Haast. See `data_access.md`.

## Done before [reported]

[Sedongpu](https://doi.org/10.5194/nhess-23-3015-2023): people judged alerts. [Illgraben](https://doi.org/10.1007/s11069-008-9303-x): channel sensors. [Learned](https://doi.org/10.5194/nhess-21-339-2021) [classifiers](https://doi.org/10.1029/2020GL090874). [Iliamna](https://doi.org/10.3189/172756507781833866): small quakes up to two hours before collapses. Cases: [catalogue](https://doi.org/10.5066/P90VGCSK), [images](https://doi.org/10.3389/feart.2020.00293). DOIs checked; mostly abstracts read.

## Instead [my view]

Use a near sensor as one input that a person checks, beside a camera or channel sensor.

> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Better ways to get data: sensors, satellites, software (Fable, 24 Dec 2026)

Research advice, not a hazard assessment. **K** known from our notes, **C** computed or checked today, **G** my guess. My list came before I opened files; `corrections.md` then added prices and delays, no ranking changed.

## Answer
1. **Nothing here warns of a collapse hours ahead.** The best buys close WHERE (a dated list of old scars) and WHEN at the scale of days (watching the few listed slopes).
2. **Small team:** a camera on the opposite valley side that measures movement itself and sends a short satellite message.
3. **Agency only:** daily-return radar on the short list, delivered within hours.
4. **Today's test** (rule hashed 09:59 UTC, then run): Sentinel-2 saw the Langtang slope clear in 31 % of 405 monsoon looks; the longest blind stretch per season was typically 25 days (22 to 52). Marks: 20 % and 21 days to pass, 10 % or 45 days to kill. **Undecided** (C): a camera needs a partner that sees through cloud.

## 1. Ranked options

| | Option | Gap | Limit, with a number | Cost | Exists | Likeliest failure |
|---|---|---|---|---|---|---|
| 1 | Dated national survey of old scars, shared openly | WHERE | In Alaska 2.4 % of ground held 33 % of later collapses; not shown for the largest (K) | Person-months (G) | USGS, Alaska (K) | First-time giants lie off the list |
| 2 | Valley-side camera, satellite-linked | WHEN, days | 9 cm per pixel at 3 km (C); clear 31 % of monsoon looks (C); blind at night | $400-700, $15-35 a month (G, K) | Sold as "deformation cameras" (G); Tibet station keeps video on site (K) | Weeks of cloud |
| 3 | River unit with a satellite link | TELLING | Message 340 bytes in 10-30 s (K); nobody within about 10 km of the source gains (K) | $217 plus about $300 modem (K) | Channel sensors: 1 false in 20 alarms at Illgraben (K) | Washed away; licence in Nepal unclear (K) |
| 4 | Daily-return radar on the short list | WHEN, days | One satellite returns daily and sees 58 % of the failed slope (K); 3 cm waves lose snow and ice within days (G) | $675+ a scene: about $250,000 a year per footprint (C) | Commercial (K) | Slope fails while reading "still", as Chamar did (K) |
| 5 | Urgent handling of free radar for listed tiles | WHEN | Urgent mode 6 h; we measured a median of 99 h (K); the +60 cm was public 36 h before (K) | Near zero; agencies must ask (K) | Earthquakes and volcanoes only (K) | 12-day repeat; 5-18 % of the scar seen |
| 6 | Software where phase fails (offsets, fast-mover detection) | WHERE | Phase hides blocks moving over 0.42 m a year (K) | Free | Ours: 66 % of planted, 1 of 7 real (K) | False finds |
| 7 | Low-cost radar beam across the valley | WHEN, hours, through cloud | 200 m to 3 km costs 47 dB (C); air adds 3 mm per millionth of refractivity (C) | $1,000-3,000 parts (G); commercial over $100,000 (G) | Weissmies ice face, since 2014 (K) | Too little echo; weather noise |
| 8 | Reflectors, transponders, GNSS on the slope | WHEN at one point | 1 m reflector: 31 dBsm, 0.4 mm (C), but ambiguous beyond 1.4 cm per pass (C); wet snow blanks it (K) | Not found (K) | Widely (K) | Placement: air at 5,000 m is 60 % as dense (C); 3 of 6 drone drops stuck (K) |

## 2. Was "dead" right?
- **Sensors on every slope:** right for a whole country (4,775 slopes). **Not right for a short list.** With an old-scar list, about 100 slopes would hold perhaps a third of later collapses (Alaska figure). A pilot, not protection against a Langtang-size event.
- **Faster revisit:** still dead as an alarm; the run-up was hours. **Wrong as a blanket verdict:** on a listed slope a daily look can show decimetres in days.

## 3. The two picks
**Small team: slope camera.**
- How: 12-megapixel sensor, 50 mm lens, a burst each daylight hour. It tracks patches on the slope against fixed rock in the same frame and sends about 50 bytes: shift, scatter, share of frame clear.
- Why: on 12 and 24 August 2026 the slope was clear, but 10 m satellite pixels could not tell 0.65 m from noise (K). Pixels of 9 cm could (G).
- Hardest problem: telling movement from camera drift, heat shimmer, shadows and new snow.
- Bench: target on a slide at 100 m; recover 3 mm steps.
- Field, safe and local: a board moved by hand 2, 5 and 10 cm on a quarry wall or building 2 to 3 km away; 30 days unattended.
- Pass: 5 cm found within 24 h in 9 of 10 trials; at most one false "moved" in 30 days; 95 % of messages within 10 minutes; under 0.5 W.
- Stop: scatter of an unmoved target above 5 cm at 2 km after correction.

**Agency: daily radar on the short list**; urgent delivery of the free satellites (row 5) is the cheap first step.

## 4. Today's test (`data/hardware/FROZEN_CLEARVIEW.md`, `code/hardware/clearview.py`)
- 802 scene reads, one failed. Both known clear days scored clear.
- By season: 24 to 47 % clear, median gap 3 to 13 days. October: 68 % clear.
- 2026 before the collapse: 8 of 38 looks clear, longest gap 38 days.
- **Reading:** an optical watch works in most weeks and fails for three to four weeks at least once a monsoon.
- **Limit:** Sentinel-2 looks from above at 10:30. A camera looks sideways all day: more chances, but valley fog. Only a real camera settles that.

## Not checked
Prices marked G; radar coherence on these slopes at one day; licences for unattended satellite sensors in Nepal.

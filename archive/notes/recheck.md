> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Recheck of the numbers the final report rests on

24 December 2026. Not a warning system. Brackets: 95 % intervals.

| Number | Verdict | My value | Why it differs |
|---|---|---|---|
| 1. New large collapses caught, 6 of 17 | **holds** | 6 of 17 = 35 % (14–62) | same six |
| 1. False alarms, 25 per network and year | **holds** | 27 (15–47) on 180 new days; 26 (19–34) with theirs | – |
| 1. After the earthquake list, 8 | **holds** | 7.5 (4–13), pooled | – |
| 1b. Alarm at 1 minute avoids 8 % | **holds with a change** | 7.7 % (4–14), text plus earlier loudspeakers; 3.9 % (1–10) text alone; 3.3 % (1–8) at item 1's measured reliability | 70–100 % was assumed |
| 1b. All six changes, 39 % | **holds with a change** | 39 % (25–57); 24 % (13–39) likewise | same |
| 1b. No alarm possible or too late, 79–96 % | **holds** | 90 % (77–97) | 61–68 with UNU's timing, which looks wrong |
| 2. HEAT01 mean rank, 0.51 | **holds** | 0.51 (0.44–0.58), p = 0.40 | – |
| 3. Rules caught 7, 9, 5 of 32 | **holds** | 7 (9–40 %), 9 (14–47 %), 5 (5–33 %) | – |
| 3. Slow waves alone, 26 of 32 | **holds with a change** | 24 = 75 % (57–89) | two alarms came before the collapse |
| 4. Unseen steep ground, 20.6 % | **holds with a change** | 18.0 % (14.5–21.3) | 19.2 with one angle per box, not per cell |
| 4. One more tilted-orbit group, 1–2 % left | **holds with a change** | 0.5–1.7 %; 0.3–0.8 % with makers' angles | typed too narrow |
| 5. Simulation, 11 against 39 % | numbers **hold**, meaning **fails** | 10.9 (10.3–11.5), 38.5 (37.5–39.4) | satellites add nothing to the 39 % |

## 1. Alarm software
- Same stations, catches and misses in all 43 events; moving the region centre changed no main result.
- **Quiet days:** a random third (184, seed first) agreed on every day: 6 alarms, 13 a year (5–29), a lucky draw. Added: the other alarm days (28 of 29 alarms returned; the last hangs on 1–2 % in station gain) and 180 unused days (13 alarms).
- **Choices that hurt it:** four of the 17 fell in one typhoon (counted once: 6 of 14); five had the third station beyond 200 km (without them: 6 of 12).
- **Choices that help it:** four lie where its makers had tuned or tested (without them: 4 of 13). In Asia: 0 of 7.
- **New to its makers?** Events yes, places not all.

## 1b. Lives and minutes
- **Why 8 % is low:** a text can reach and move only about 12 % of people (reach × acting × reliability).
- **Input that moves it most:** the share acting on a text (6.4 to 8.9 %); outside the stated ranges, reliability.

| Alarm at 1 minute, loudspeakers earlier too | Gauge timing | UNU timing | Gauge timing, measured reliability |
|---|---|---|---|
| Text | 8 (4–14) | 4 (1–8) | 3 (1–8) |
| Text alone, loudspeakers as on the day | 4 (1–10) | 2 (1–5) | 2 (0–5) |
| Siren | 10 (5–18) | 5 (−2–14) | 4 (1–10) |
| Siren people know | 18 (10–31) | 14 (5–28) | 9 (3–18) |
| Automatic phone call | 20 (11–37) | 18 (8–35) | 10 (4–22) |

- Assumed by me: calls' reach and speed, response to a known siren.
- **Range I would defend:** with earlier loudspeakers, 1–14 % by text, 4–37 % by phone call; alone, 0–10 and 3–35.
- **UNU's two hours to Betrawati:** [Nepal's hydrology centre](https://giwmscdnone.gov.np/media/pdf_upload/1_Situation_Report_Bhotekoshi%20Flood_2026_CHWRR_hnmns6o.pdf) and [ICIMOD](https://www.icimod.org/kyirong-rasuwa-flood-2026-nepal-china-border/) give 09:20, 43 minutes in.

## 2. HEAT01
- Same 53 cases; 7 in the hottest tenth (13 %; 30 needed).
- **Each place once** (37; Iliamna has eight cases): 0.50 (0.42–0.57).
- **Weak spot:** NASA POWER shows Langtang's heat (second warmest of 46 years), but the rule scores it only 0.53; with ERA5, 0.90. All cases with ERA5: 0.51 (0.43–0.59).

## 3. One- and two-station rules
Rewritten, all 49 cases: every alarm of the four rules falls on the same second.

## 4. Orbits
- Makers' angles as incidence: [Capella](https://support.capellaspace.com/what-sar-imagery-products-are-available-with-capella) 16–56° (typed 25–50), [StriX](https://synspective.com/wp-content/uploads/2026/08/SAR-Data-Product-Guide_EN_v19.0_general_users.pdf) 16–50 (15–45), [iQPS](https://i-qps.net/en/product) 16–56 (15–45), Umbra 20–70 (15–60; [second-hand](https://www.eoportal.org/satellite-missions/umbra-sar)).

## 5. Simulation
- The 39 % uses the loosest watch: sensors stand on 65 % of slopes, installed 0.69 times per slope and year. As many placed blindly would give about 41 %.
- With few sensors satellites help: 8 against 1 %.
- With false starts as at monitored sites and short run-ups, 39 and 11 % become 8 and 2 %.

## Not checked
301 earthquakes; item 3 false alarms; views of the failed slope (no outline); last-mile freeze (no hash file).

## Claims in FINDINGS.md I trust least
1. **"Two stations with a 3-minute alarm give about 90 % of the minutes."** It assumes detection. See item 3: 5 to 9 of 32, or 24 with 222 reported false alarms a year.
2. **"Satellites and then a sensor, 39 %."** See item 5.
3. **"About 2 hours to Betrawati."** See item 1b.

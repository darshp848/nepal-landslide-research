> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Riverside shake sensors: do not make this the first recommendation

**Answer: drop, in the form tested.** The frozen alarm caught 8 of 29 sealed flows in time (28 %; range 13–47 %). The pass mark was 80 %, the drop mark 50 %. Averaged by channel it caught 35 % (8–67 %, eight channels). False alarms averaged 36 per station and year in the wet season (7–76); the limit was 12. Without Ischia, whose quiet time is incomplete, 41.

Unless marked, numbers were measured here.

## What was tested
An alarm rings when fast ground shaking (5–15 Hz) stays eight times above its usual level for two minutes, fades slowly and lacks an earthquake's sharp start. Channels were split, and rules frozen and hashed, before any sealed record was opened. Tuning used five other channels.

![Sealed flows](../cloud/riverside/fig1_sealed_flows.png)

- **Five of the eight catches were luck.** At Drift River (Alaska, 2009) the alarm rang on the volcano's explosions, before the mudflows. Without them: 3 of 29.
- **Eleven misses were slow lake floods** (Kennicott, Alaska), rising over many hours. Without them: 8 of 18 (44 %; 22–69 %), still under 50 %.
- **One miss is arguable:** at South Fork Toutle the alarm came three minutes after the listed start, but the frozen timing put the front earlier. Counting it: 9 of 29.
- The loudness-only rule caught 6 of 29. Two stations together caught 3 or 4 of 14.
- Seven further flows, known only from shaking, were all missed.

No threshold passes, even chosen afterwards.

![Trade-off](../cloud/riverside/fig2_tradeoff.png)

## False alarms
Of 28 wet-season false alarms, 7 came with rain or high water, 1 with a distant earthquake, none with near earthquakes or wind; 20 have no known cause. White River's 15 all fell in daytime at a ski area, so machines are likely (guess). 0 of 129 measurable near earthquakes rang it. Short of quiet days: Ischia (33 of 60, slow server; near earthquakes untested), Illgraben (36). Montecito has 21 wet days.

![False alarms](../cloud/riverside/fig3_false_alarms.png)

## Time gained
Three catches rang on a flow. At a cautious 20 m/s front (assumed) they gave 4–5 minutes at 5 km, 8–10 at 10 km, 16–18 at 20 km; slower fronts give more. Drift River's gains count from explosions: left out. The alarm rings roughly as the front passes, so distance buys the time.

## Size
Small flows ring it too: at Illgraben (tuning), 3 of 4 under 10,000 m³ did. Larger flows shake harder, but a flow above 50,000 m³ outranked a smaller one only 82 % of the time. Shaking cannot say "this is the big one".

## Loss of signal
No measured flow silenced its station in the window. At South Coldwater (2023) five stations went silent about nine hours later: too late. Ordinary five-minute gaps would ring a silence alarm 0–166 times a year per station. In August 2026 four river gauges were destroyed (reported), so silence may matter then.

## Does it carry over to August 2026?
Barely. The only sealed Himalayan flow (Bhotekoshi 2016, about 110,000 m³ of water, reported) was caught, 0.1 km from the river. The August flood was far larger, and no open record within 2 km was found. It ran at about 23 m/s (from reported times), leaving about 7 minutes per 10 km. A larger flood should shake harder; that is a guess.

## What might survive
Sensors within 0.5 km caught 2 of 3 sudden sealed flows and 18 of 20 in tuning; farther ones 6 of 15 and 2 of 5. I saw this only afterwards. It needs a new blind test.

## Data limits
The Swiss centre refused requests (403), so 27 Illgraben flows are missing. A job already running sent 11 more before I stopped it. Open-Meteo and Crossref also limited me; I stopped there. Nothing was sent to EarthScope's own servers. Chamoli and the Italian channels: no open riverside record found (`leads.csv`).

## Done before
Illgraben alarms worked after local tuning: [Badoux 2008](https://doi.org/10.1007/s11069-008-9303-x), [Walter 2017](https://doi.org/10.5194/nhess-17-939-2017), [Chmiel 2021](https://doi.org/10.1029/2020GL090874). Also: [Schimmel 2018](https://doi.org/10.3390/s18051658), [Bhotekoshi](https://doi.org/10.1126/science.aat4981), [Montecito](https://doi.org/10.1029/2018GL077683), [Ruapehu](https://doi.org/10.5194/nhess-23-1029-2023). DOIs checked.

## Tables
`flows.csv` 105 rows, `quiet_stations.csv` 14, `quiet_days.csv` 996, `false_alarms.csv` 88, `near_quakes.csv` 144, `leads.csv` 29.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# bends: design and pass marks, written before any matching was run

Research notes, not a hazard assessment. Nothing here says that a named slope is about to fail.

## What had been looked at before writing this
- Published papers, including two preprints on the 2026 slides that give force histories (EarthArXiv 10.31223/X5C53P and X5Q52D). They were used for the range of friction and drag and for the crust. They were not used to tune any match.
- Sizes of the station files in the event hours (bytes only), and the noise of the stations on 85 ordinary hours, 1 August to 9 October 2026, without 25-27 August. No waveform of the three slides has been opened.
- Findings from the noise: KKN's east channel is flat in every hour sampled from 1 August to 27 September and works from 1 October. EVN has no data on 10 October. The two strong-motion stations are far too noisy at long periods (40-400 micrometres/s against 0.05-0.3 at KKN), so they are left out of the matching. They stay in the arrival-time method.

## Step 2, the paper test
**Two valleys.** Trishuli and Budhi Gandaki, as in the placement study (same grid, same start areas: ground steeper than 35 degrees above 4,000 m). Chance is 50 %.
**Library.** 120 routes per valley (240), start points spread evenly over the start area by farthest-point picking. Each route in 9 versions: three frictions x three sizes. All made from the terrain model before any event.
**Test slides.** 300 per valley (600), started at other random points, so the true route itself is usually not in the library but a neighbour is.
**Motion.** The mass follows the steepest way down on the 30 m terrain model, smoothed over 1.5 x V^(1/3) (at least 300 m). Speed from gravity, sliding friction and Voellmy drag. Slope friction angle 9-17 degrees for the first 2.5 km, then 2-6. Drag coefficient 10^3 to 10^4.5 m/s2, flow depth 0.08 x V^(1/3). Volume 5-200 million m3 (even in the logarithm), 2,200 kg/m3. The mass lets go over 10-45 s. Force on the ground = minus mass x acceleration, including turning.
**Shaking.** Point push at the place reached after 1 km, layered crust (50 km thick) for the library. Each test slide uses one of four other crusts (42, 58, 35 km thick, or a slow top layer), so the library's crust is always wrong. Each component also gets a random 15 % size error. Instrument responses applied. Checked against the independent Syngine service: agreement 0.90-0.97 at 60 km.
**Noise.** A random real hour of the same station, same hour for all stations. Earthquakes and disturbances in it are kept.
**Stations.** Main test = those really recording on 26 August: KKN up and north (east dead), EVN and SHL three components.
**Band** 12-80 s, one-way (real-time) filter. The rule sees only samples up to the time T after the slide starts, so wave travel is counted. The start time is known only to +-10 s and is searched over +-20 s.
**Match.** For each library version and start time: best single size factor (not negative) and the misfit summed over components. Component weight = 1/(noise before the event^2 + (0.3 x signal)^2). The smallest misfit wins; its valley is the answer. No tuning after the first full run; any change is listed at the end.

**Marks**
- M1, stop rule from the task: right valley first in at least 70 % of the 600 slides at 180 s with the main stations. Below that, the real events are not opened.
- Reported at 60, 90, 120, 180, 300 s with 95 % intervals.
- Code checks: K1, no noise, same crust, true route in the library: at least 95 % right at 300 s, else the code is wrong. K2, noise only: 40-60 % (no built-in lean to one valley).
- Reported, not judged: KKN alone; KKN with a working east channel; without EVN (as on 10 October); right side valley; distance from the true start; by volume; two-stage slides; and a three-way version in which slides may also start in neighbouring river basins and the library holds 120 of those routes.

## Step 3, only if M1 passes
Code and library frozen (hash) and then each event tried once. Pass: right valley first within 180 s in at least 2 of 3. Three events prove little.

## If M1 fails
Add stations at 40 candidate places in the hills round the two valleys, one at a time, each the one that helps most, until 70 % and 90 % are reached at 180 s. Noise for a new station: real KKN noise from other hours.

## Step 4, the simple method
Arrival times only. A station hears the slide if it lies within 100 km x sqrt(V / 27 million m3) (placement study). Stations KKN, KTNP2, KNSET, EVN, SHL. Pick error: 1.5 s random plus a lateness averaging 2 s (slides start gradually). Wave speed 5.8 km/s, true value off by 3 %. Place = every start point whose misfit is within the 90 % limit. Warn every valley with a start point inside. Fewer than three stations: warn both.
People: a valley's warning zone = people below the 95th-percentile flood height on every reach flooded in at least 1 % of that valley's simulated collapses. Needless = warned but not flooded. Missed = flooded but not warned.
- M4: matching is worth having only if, at 180 s, it cuts needlessly warned people per slide by at least 20 % against the simple method and misses at most 5 percentage points more of the flooded people. Otherwise recommend the simple method.

## Step 5
Placement score again with KKN 20 s behind, sensitive rule fires 32 s after a slide and once per 13 days falsely, EVN absent. Reported, no pass mark: value of KKN alone, of naming a valley at 180 s against warning both at once, how the best new-station places change, false alarms per real one.

Written 2026-12-24 02:53 UTC.

## Addendum 1, 2026-12-24 03:06 UTC, before any real event was opened
M1 result: 78.3 % right at 180 s (95 % interval 74.9-81.4), so step 3 is allowed. K1 100 %. K2 48.8, 46.7 % at 120, 180 s, inside 40-60 %. A second, unplanned set of 600 fresh slides gave 76.8 %. The station set of 10 October (KKN with east, SHL, no EVN) gave 68.7 %, below the mark: a warning for the October event, not a stop.
**Frozen** (sha256, first 12): be_core 2bd0dc314d82, be_paper c91a8029a7fc, library 64b02dc9bf64, push response 2308c1e62fba. The event script checks the full hashes and stops if one differs.
**Rule for each event.** Start times as given in the task. Every component of KKN, EVN, SHL that has data and is not flat is used. Noise from the 5 minutes before. Start time searched over +-20 s. The answer is read at 180 s. Right = Trishuli for both August events, Budhi Gandaki for October. Pass = at least 2 of 3. A coin would pass this half the time.

## Addendum 2, 2026-12-24 03:34 UTC, after the results: what was added or done differently
- Step 3 result: 2 of 3 right at 180 s, so its mark is met. M4 result: needless warnings cut by 37 % (mark 20 %), but 6.8 points more flooded people missed (limit 5; first counted as 7.5), so M4 fails and the simple method is recommended.
- Added after seeing results, so weaker evidence: a second set of 600 slides; reliability by misfit gap; the look at why real shaking fits badly (KKN alone, start 45 s later); the "first valley station to hear it" rule; stations added to KKN (east dead) and SHL (the design planned this only if M1 failed). That last test used 16 candidate places, not 40, with 200 slides to choose and 200 to test.
- The first-station rule warns both valleys if no valley station hears the slide but KKN does, and nobody if nothing hears it.
- "Implied volume" uses 2,200 kg/m3. Start cells within 30 km of the grid's outlet were left out because one had no downhill path.
- The frozen files were not changed after the freeze. The two-valley answer at 180 s was read once per event.
- Found after the events: the event script drops a channel with any gap in the 25 minutes before the slide. That left EVN out of the 02:52 slide because of gaps 23 minutes before and 6 minutes after the start. With EVN back in, the 180 s answer is Trishuli (7.1 against 6.4 % explained). The frozen result, 2 of 3, stands; the rerun is in bends_events_with_evn.csv.

## Addendum 3, 2026-12-24 03:40 UTC, corrections after a review
- Step 4 first assumed that every slide is heard. Now a slide counts only if a station in range works (90 % each); unheard slides count as missed, for the simple and the matching rows alike. Missed people: warn both 9.3 % (was 1.0), matching 16.1 % (was 8.5). M4 still fails.
- The made-up slides set beside each real slide now use exactly that slide's channels (be_sets.py). October had used KKN alone.

# From the Langtang collapse to an early warning experiment

[Project home](../README.md) · [Edited December report](notes/REPORT_V2.md) · [All study folders](cloud/) · [Engineering projects](prototypes/) · [Files by study](inventory.csv)

**What was the original goal?** After the 26 August 2026 collapse in Nepal, the project asked whether satellites could find an unstable slope before anyone knew where to look, whether a speed-up could distinguish failure from ordinary creep, and whether instruments could detect a collapse quickly enough to warn people downstream. The [original research questions](notes/REPORT_V2.md#what-the-two-researchers-asked-for) came from a discussion of gaps in mountain monitoring.

**What survived testing?** The work produced a regional search method, candidate locations, a register of speed-ups, a database combining several inventories and research prototypes. None of the experiments demonstrated a dependable warning for Langtang. AI agents conducted the research and reviews. These records have no independent field validation and must not be used for safety decisions.

The sections below separate observed measurements, retrospective tests on known events and simulations. Earlier notes preserve ideas the project later rejected. Start with this guide when documents disagree.

## 1. Could a satellite have found Langtang in time?

**Why.** Finding a change at a known scar is easier than identifying a dangerous slope among thousands before it falls. The distinction changes what counts as a successful test. The analysis also checked when files became available to a user, which can be days after the satellite pass.

**Test and result.** The fixed Sentinel-1 scan did not flag the source in 14 pairs. A later exploratory calculation at the known source found an apparent change of roughly 0.64 m during 12–24 August. The separate NISAR search flagged the scar in one of 24 pre-collapse pairs. Only seven pairs were publicly available before failure. The flag was in poor-quality terrain, and the same rule produced about 39 alerts per 1,000 visible square kilometers per month elsewhere. Looking directly at the known scar also revealed a large offset. That is evidence worth examining and a poor way to estimate how many warnings would have been useful.

**What changed the interpretation.** A second failure at Chamar followed a quiet radar reading. The [regional search](notes/fillcat.md) could not measure either failure site with its own method. A targeted image comparison and a regional screen use different pixels and quality rules, so those results can coexist. Later PlanetScope checks found that the inferred east–west shift changed sign with the choice of reference terrain.

[Event timeline](notes/event_timeline.csv) · [Source evidence](notes/event.md) · [NISAR and publication timing](notes/nisar.md) · [Sentinel-1 and method changes](notes/s1slc.md) · [Independent critique](notes/codex_04_s1.md) · [Other failures](notes/s1coh.md) · [Optical controls](../results/langtang_terrain.csv)

## 2. Can a regional search distinguish real movement from radar error?

**Why.** A map of known landslides leaves out places never searched and places where satellites cannot measure the surface. Treating those places as stable would bias any model trained on the map.

**Test and result.** In a catalog of 11,401 terrain units, 9,073 lacked a recorded earlier search. The new search flagged 811. It found no signal above the local detection limit in 4,559. Another 3,379 could not be measured reliably, 314 were outside useful viewing geometry and 10 were too small. A radar label of `moving` in the original file means a flag. Even a quiet patch could hide movement below the sensor’s sensitivity.

| Check | What happened | Why it matters |
| --- | --- | --- |
| [Longer intervals](notes/pairtest.md) | Relative to simulated motion added to the data, estimated speed fell by about half when images were farther apart. Of 811 flags, 233 passed on 72–96 day pairs. | A short-interval estimate can exaggerate the apparent speed. |
| [Height and year sensitivity](notes/airtest.md) | 195 patches survived the additional checks. | This reduces dependence on one year or a simple elevation effect. It cannot rule out snow or all processing errors. |
| [Reversing direction](notes/truthtest.md) | Two apparent uphill detections survived the extra checks. The comparison with surveyed Alpine slopes stopped at an archive access error before any pair was measured. | The uphill check tests only certain errors. It cannot establish a 1% false-positive rate or the fraction of real movers recovered. |
| [Viewing direction](notes/signtest.md) | Too little terrain faced the satellite to exclude a systematic error with a fixed sign. | A directional bias remains possible. |
| [Repetition over time](../methods/) | In a separate 249-unit comparison, 84 of 94 failed signals and 118 of 155 passing signals repeated. | The selection already used later dates. Repetition cannot validate the 195 candidates. |

**Start with the [195-row location table](candidates.csv).** Each row joins the original terrain unit, center coordinates, terrain label, modeled rate and selections for the seven- and ten-site studies. Centers are approximate and can fall outside a multi-part outline. The 36 Nepal and 159 southern Tibet centers correct the geographic description in some historical notes. For mapping use [all 698 outlines](cloud/patches/patches.csv) with [the spatial caveats](notes/patches.md). The outlines include 233 long-interval flags and 465 comparison patches. Of those comparison patches, 134 are marked too close to flagged pixels. The [blind photo procedure](code/photocheck/) can test whether the landform looks plausible. A photograph alone cannot verify centimeter-scale motion.

[11,401-unit table](data/results/fillcat/states.csv) · [Earlier regional coverage](cloud/catalogue/) · [External inventory comparison](data/results/fillcheck/fillcheck.md) · [Literature and spatial review, download HTML](review/publication-review.html) · [Review table](review/patch-audit.csv)

## 3. Did machine learning or terrain history improve selection?

**Why.** A model trained on artificial movement can learn the signature of the simulation. The project tested a tree-based model on both artificial signals and previously mapped moving slopes in regions kept out of training.

**Test and result.** At the chosen false-detection allowance, the model recovered 45.7% of the planted signals versus 32.5% for the development-selected comparison method. On real mapped movers, recovery was 34.1% versus 32.0% for a simpler method. The estimated advantage on real sites ranged from −6.4 to +9.9 percentage points. The improvement was inconclusive. The development rule stopped the neural-network stage before training.

[Machine learning study](notes/mlscan.md) · [Regional scores](cloud/mlscan/tables/table2_recall.csv) · [Uncertainty](cloud/mlscan/tables/table3_differences.csv) · [Model and code](cloud/mlscan/) · [Review of published approaches](notes/mlreview.md)

**Other approaches.** The Alaska comparison tested earlier failures and terrain against 161 later collapses. Proximity to past failures helped prioritize areas. Broader tests did not establish a reliable general rule. In separate retrospective comparisons, 8 of 39 usable failures showed unusually rapid prior motion and 3 of 39 showed the proposed pattern of loss at the top and gain near the foot. Each test used its own controls.

[Location history](notes/whichslope.md) · [Past failures](notes/pastplaces.md) · [Historical images](notes/oldphotos2.md) · [Height change](notes/heights.md) · [Landform](notes/landform.md) · [Glacier retreat](notes/icefoot.md) · [Prior shedding](notes/slopehistory.md) · [Visible cracks](notes/crackbase.md) · [Rapid movement](notes/fastmovers.md)

## 4. Does speeding up mean a slope will collapse?

**Why.** A collection of spectacular failures misses the many slopes that accelerated and then slowed. The project assembled examples with different outcomes.

**Test and result.** The [register](data/results/episodes/slopes.csv) covers 122 slopes and glaciers. The [episode table](data/results/episodes/episodes.csv) has 147 rows. Filter to `category = exceptional` and `include = yes` to reproduce the 76 speed-ups in the report.

| Outcome | Episodes |
| --- | ---: |
| Slowed down | 46 |
| More than half the watched mass fell | 6 |
| A smaller part fell | 3 |
| Still fast at the end of the record | 2 |
| Outcome unclear | 19 |

Several episodes can come from one site, and records were assembled from uneven sources. The ratio of six to 76 describes this collection alone. It cannot establish a collapse probability for a new slope. The larger [merged database](prototypes/collapsedb/out/collapses.csv) is a separate resource with 1,172 collapse records and three false-warning records. Its source inventories overlap and have different entry criteria.

[Register methods](data/results/episodes/methods.md) · [Original forecast catalog](data/forecast/catalogue.csv) · [Recorded speed histories](notes/forecast.md) · [Failure and creep comparison](notes/failvscreep.md) · [Merged database sources](prototypes/collapsedb/SOURCES.md)

## 5. Was a speed threshold useful in time?

**Why.** A speed six times the usual value looked promising in two early examples. A useful rule would also have to catch other failures with enough lead time and avoid frequent alarms on slopes that stayed intact.

**Test and result.** The primary retrospective test required a new alarm 7–90 days before collapse. It caught **9 of 17** judged cases. Two had appeared in earlier exploratory tests. Removing both leaves **7 of 15**. On eight other landslides the rule produced 386 false starts, averaging **3.94 per slope-year** when each slope has equal weight. This exceeded the preset rejection threshold of two. A false start here means no known major collapse within the scoring window. Smaller failures could still occur.

A rule based on exceeding the slope’s own earlier speed record reduced false starts but gave neither of the two testable major falls a week’s notice. Sparse records, reconstructed curves and missing seasonal baselines limit both experiments.

[Sixfold rule](data/results/sixfold/sixfold.md) · [Case rows](data/results/sixfold/cases.csv) · [All thresholds](data/results/sixfold/summary.csv) · [Personal-record rule](data/results/ownrecord/ownrecord.md)

**Simulation, separate from the case records.** Under one set of assumptions the simulated fraction warned a week ahead was 10.83% for satellites, 38.33% for a two-stage system and 64.73% with ground sensors on every slope. The two-stage simulation used substantial ground coverage. Its advantage over allocating comparable coverage without satellite targeting was not established. A separate 12-day satellite replay with 5 mm error gave 14.6% at observation dates versus 30.6% when gaps were filled using later information. The higher value is unsuitable for a live forecast.

[Simulation assumptions](notes/forecastsim.md) · [Sensitivity grid](data/results/calmgrid/grid_result.csv) · [Satellite replay](data/results/sixfold/satellite_summary.csv) · [Review of optimistic assumptions](notes/codex_16_final.md)

## 6. Could instruments detect the event after it started?

**Why.** A collapse might be detectable from vibration or river changes even when there is no reliable precursor. This is a different task from forecasting the collapse. Each study used its own set of events. In particular, the 17 events in the network study differ from the 17 in the speed test above.

| Retrospective test | Result |
| --- | --- |
| [Hours before failure](notes/runup.md) | A seismic rule caught 1 of 4 collapses at least an hour ahead. |
| [One station near the source](notes/valleyhead.md) | The selected rule recognized 0 of 17 large events within 90 seconds. Shaking was visible in many records, but the rule could not distinguish it reliably. |
| [Separate earthquake rejection test](data/results/notquake/summary.csv) | The frozen rule caught 7 of 32. Filtering known earthquakes still left about 13 false alarms per station pair per year. |
| [Multiple stations](cloud/netalarm/netalarm_cases.csv) | Of 17 scored events, 6 were detected within five minutes and only 3 within one minute by catalog time. The [estimated false alarm rate](notes/netalarm.md) was about 25 per network-year. |
| [Riverside shaking](notes/riverside.md) | The rule picked up 8 of 29 flows in time. Five of those detections followed volcanic explosions. |
| [Missing river data](notes/silence.md) | Telemetry also failed on ordinary days. Only one flood silenced two neighboring gauges in the sample. |

**Why the recommendation changed.** The original project considered automatic river alarms. The recorded misses, routine outages, false alarms and uncertain timing undermined that proposal. Models of downstream travel and message delivery assume working sensors and successful communication. They cannot establish lives saved. No trigger in this archive is approved for use.

[Initial seismic work](notes/seismic.md) · [Follow-up](notes/seismic2.md) · [Independent recount](notes/recount.md) · [Travel model](notes/flownet.md) · [Valley geometry](notes/bends.md) · [Long flows](notes/farflow2_v2.md) · [Communication delays](notes/lastmile.md) · [Route assumptions](notes/escape.md) · [Hardware and software tests](prototypes/)

## 7. What came later?

The December 24 report predates the [PlanetScope study](../report.html), [regional repeatability analysis](../methods/) and [ten-site follow-up](../followup/ten-sites/). Further tests narrowed the investigation to P179 and P523. At P523 the radar viewing pattern fits one downhill model better than a simple snow model, but other sensors have not confirmed physical movement. Its [2027 predictions](../followup/p523-forecast/) concern satellite readings only.

## Reuse and limits

Run `python archive/verify_archive.py` from the repository root with Python 3.10 or later to check the regional counts, location joins, episode outcomes, warning scores, simulated percentages, timing and database composition. This uses only the standard library and reads published tables. It does not rerun imagery processing, hardware tests or station downloads.

- [Study index](cloud/) groups 47 recovered experiment folders. [Research notes](notes/) include historical working hypotheses, critical reviews and the [edited December report](notes/REPORT_V2.md). [Derived data](data/) and [analysis code](code/) preserve more detail. The [file manifest](inventory.csv) lists paths, byte sizes and hashes.
- These are research snapshots. Some contain overlapping copies, old labels, local dependencies, scripts that write files at import, historical filenames or results revised later. Inspect code before use in an isolated copy. Original preregistration hashes describe the earlier environment. The release manifest identifies the exported versions.
- This release excludes chat histories, correspondence, credentials, private services, order records, raw scenes and sensor waveforms, some externally licensed inputs, downloads, temporary jobs, detailed alarm fault reproduction material and the blind photo answer key. Some builds and analyses therefore need additional inputs. [Coverage and exclusions](coverage.md)
- The [repository license](../LICENSE) applies to original software. Preserve third-party credits and data terms, including [database sources](prototypes/collapsedb/SOURCES.md), [record-level source registry](prototypes/collapsedb/sources/registry.json), [camera dependencies](prototypes/slopecam/THIRD_PARTY.md), [forecast sources](data/results/sixfold/sources.md) and [satellite attribution](../methods/#data-and-attribution).

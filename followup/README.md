# Following up the Himalayan radar candidates

[Project overview](../README.md) · [Technical guide](../methods/) · [Current P523 observations](p523-forecast/status.csv)

The regional search identified 195 patches of terrain. The studies below ask whether other measurements support the interpretation that the ground moved. AI agents performed the analysis. **No candidate has independent confirmation from this project.** P523 is in southern Tibet, separate from the August 2026 Langtang collapse in Nepal.

## Read the studies in order

| Question | Why the next step mattered | Result |
| --- | --- | --- |
| [1. Do ten candidates hold up with other sensors?](ten-sites/) | Repetition in the original satellite record can preserve the same errors. | All ten remained unresolved. Two had large signals worth examining. |
| [2. Why focus on P523 over P179?](two-slopes/) | Cloud, snow and changing pixel coverage can make a comparison misleading. | P523 retained a localized signal when the same pixels were used. P179 lacked consistent coverage. |
| [3. Could snow explain P523?](p523-snow/) | Snow affects the radar echo. True downhill movement should also depend on viewing direction. | The direction pattern fit a downhill model better than a simple dry-snow model. More complex snow effects remain possible. |
| [4. Will the pattern recur in 2027?](p523-forecast/) | The point was selected after viewing earlier data. Testing new dates limits that selection bias. | Predictions and scoring rules are fixed. See the [quarterly scores](p523-forecast/scores.csv) for the current result. |

The seven-site PlanetScope study in the [original analysis](../results/two_rounds.csv) used a separate selection. The studies ask different questions. Adding the sample sizes together would misrepresent the number of independent tests.

## Further development

**Scheduled.** Check the [68 planned P523 intervals](p523-forecast/predictions.csv) as products become available. The primary test covers January–March 2027, with a second check in April–June and a replication in July–September. The process depends on the project computer, NASA access and data releases. Each [quarterly result](p523-forecast/scores.csv) is provisional until the quarter closes and enough observations pass quality checks.

**Proposed, in order of scientific value.** These are opportunities for independent work. The project has no committed field campaign.

| Priority | What to do | What the result would clarify |
| --- | --- | --- |
| 1. Verify movement at P523 | Repeatedly survey markers on exposed rock within the [fixed circle](p523-forecast/P523.kml) and on stable ground nearby. Use satellite positioning (GNSS) or repeat stereo imagery with measured errors smaller than the expected change. | Test whether the same surface moves downhill, and whether that motion predicts the radar changes from all three directions. |
| 2. Measure snow separately | Record snow depth, wetness and melt at the target and reference terrain on radar dates. Identify snow-free dates independently of the radar signal. | Test whether the contrast persists without snow. Report this separately from the frozen 2027 score. |
| 3. Check terrain and image alignment | Map bedrock, debris-covered ice and rock glaciers. Repeat optical matching with stable controls of similar elevation, slope and lighting. At P179, seek autumn observations of the same pixels. | Distinguish surface type, shadows and alignment errors from a change in position. |
| 4. Test the regional method independently | Select candidates using earlier years only. Set aside entire basins and later dates before tuning the screen. Include surveyed moving and stable slopes and report missing coverage. | Estimate how often the method misses movement or raises false alarms on sites with known outcomes. The present 195 cannot supply those labels. |
| 5. Rebuild the measurements | Reprocess a sample of raw radar pairs using an independent workflow. Compare short and long intervals without shared dates and record each input version and exclusion. | Determine which discrepancies follow the processing choices, observation dates or size of the measurement area. |

For the original measurements, open each study folder and download its illustrated HTML report. Source scripts and derived tables accompany the reports. The licensed satellite scenes are excluded.

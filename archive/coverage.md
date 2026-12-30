# Coverage of the research archive

[Project overview](../) · [Study guide](README.md) · [Cloud experiment index](cloud/) · [Prototype index](prototypes/) · [File inventory](inventory.csv)

## How the project fits together

The project began with a Nepal collapse and a broader question about monitoring moving rock and ice. Earlier releases emphasized the later regional radar analysis and P523. This archive restores the original wider scope. Dates refer to the research record, not independent verification of an event.

| Research stage | Where to find the evidence | What remains outside this release |
| --- | --- | --- |
| December 23–24, 2026. Event reconstruction, prior research and original experiments | [Edited report](notes/REPORT_V2.md), [timeline](notes/event_timeline.csv), [references](notes/references.csv), [cross-disciplinary methods](notes/CROSSFIELD.md), [analysis code](code/), [47 study folders](cloud/) | Full-text articles, video transcripts, third-party imagery, raw waveforms, original cloud environments and service logs |
| Critical reviews and revisions | [Sentinel-1 review](notes/codex_04_s1.md), [numerical recount](notes/recount.md), [report review](notes/codex_15_report.md), [final corrections](notes/codex_16_final.md) and [other notes](notes/) | Private conversations, operational details and detailed alarm fault reproduction tools |
| Catalogs, historical forecasts, and simulations | [Study outputs](data/results/), [speed-up register](data/results/episodes/), [database](prototypes/collapsedb/), [satellite replay](data/results/sixfold/satellite_summary.csv) | Some external event histories, time series, generated bundles, duplicates and temporary inputs |
| Hardware and software | [Eight prototype areas](prototypes/) drawn from the ten development branches, camera comparison files and test summaries | The original repository history, deployment material, credentials, selected test inputs and obsolete copies. No field qualification is claimed. |
| Later regional work and optical checks | [Candidate locations](candidates.csv), [radar screen](../results/radar_screen.csv), [PlanetScope measurements](data/planet/), [literature review](review/publication-review.html) and [current methods](../methods/) | Licensed pixels, masks, image orders, private galleries and the blinded answer key |
| Follow-up monitoring | [Ten sites](../followup/ten-sites/), [two slopes](../followup/two-slopes/), [snow study](../followup/p523-snow/), [fixed 2027 test](../followup/p523-forecast/) | Local data retrieval configuration and unpublished future observations |

## How to read an older result

- The 2026 regional search crosses the Nepal–China border. Early notes used “Nepal” as shorthand. The corrected site table places 36 of the 195 centers in Nepal and 159 in southern Tibet.
- The fields `moving`, `quiet` and `ice_free` are outputs of screening rules. None gives a surveyed ground condition. The 195 IDs were matched across the archived spatial data, later optical population and geographic review.
- Some notes use “new” for a test panel that included two previously explored events. The [case analysis](data/results/sixfold/sixfold.md) gives the sensitivity to excluding them.
- A five-minute detection rate cannot be used to estimate a one-minute response. The [critical review](notes/codex_16_final.md) identifies this and other timing assumptions. Impact estimates are scenarios. No number of lives saved was observed.
- The original [camera status](prototypes/slopecam/STATUS.md) and [slope watcher status](prototypes/slopewatch/STATUS.md) predate subsequent outside tests. See the [prototype guide](prototypes/) for the later results.
- Some historical notes are preliminary, use wording from the original AI agents or include superseded operational ideas. They are retained for research provenance only. The [study guide](README.md) explains the current interpretation.

## Data credits

This export preserves [database sources and licenses](prototypes/collapsedb/SOURCES.md), [software acknowledgements](prototypes/slopecam/THIRD_PARTY.md), [study references](notes/references.csv) and [satellite credits](../methods/#data-and-attribution). The original software license does not relicense third-party data. Local scripts and reports were adapted for publication.

## What was checked for this release

The audit compared locally available project session records, study notes, saved outputs, the separate development repository and its ten pull-request heads with the public project. The available record is incomplete. A cloud experiment folder can preserve a program and its results without a full conversation or its original inputs.

The export uses selected file snapshots. Directory names and some machine paths were normalized. The narrative report was edited to remove private coordination and superseded operational suggestions. Some scripts retained from experiments are incomplete outside their original environment. The inventory records the exported files rather than the original working directories. Run `python archive/verify_archive.py` from the repository root to check published numerical summaries. This does not validate the original inputs or replicate a field test.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Reading and reproducing fillcheck

Start with **fillcheck.md** and **coverage.png**. Use **errors.md** for the competing explanations, **recount.csv** for the numeric audit and **sources.md** for attribution and access limitations. This is a test of a catalogue, with no forecast or hazard ranking.

## Result files

| Files | How to read them |
|---|---|
| rules.md, maps.csv, frozen.sha256, seal.txt | The protocol, input URLs and hashes, and local pre-comparison record. This records sequence within this run. It has no external timestamp authority. The pair file and trace script are included in the freeze. |
| pairs.csv, balance.csv, unmatched.csv | Main and sensitivity matches, attribute gaps and 10 main exclusions. The 385 main pairs use 287 distinct controls across 57 case cells. Mean absolute gaps are 104 m elevation, 2.0° steepness and 11.7° direction. Mean log area difference in absolute terms is 0.236. The control ground rule leaves real imbalance, especially in rock-glacier share. See symmetric and allquiet designs. |
| overlaps.csv, all_hits.csv | Both sides of main pairs at one radius, including non-hits. Each repeated control appears once per match. Filter on role and inventory before counting. A false hit field means no geometry found, often outside coverage. The last rows give the separate internal comparison. The source column holds accession links where no DOI was established. all_hits covers every hit in the full input, including unmatched and older units. |
| counts.csv, ratios.csv | Counts by cumulative or separate groups, and paired fractions. Use design main, radius 1r, bootstrap paired. Methods 0r, 0.5r and 1.5r change only the unit radius. A paired control hit counts once per pair. NA means undefined. inf reflects division by zero, including for individual resamples. A result with only undefined and infinite resamples carries no usable finite interval. The covered design has zero eligible pairs. |
| objects.csv, reverse.csv, reverse_links.csv | One row per mapped object per sample and radius, the summaries, and qualifying links. The links file intentionally has only headers. Distances are nearest unit centre to geometry. X is a planted steady-speed detection threshold. An object with no usable speed cannot provide a speed comparison. |
| filters.csv, review.csv | The illustrative 50 and a separate 49-unit ice-free review set. Both_half and first_review are later refinements within 49. They leave seven then four. The last two rows in filters.csv instead apply ice exclusions directly after the positive-speed check. All 49 best views project downhill away from the sensor. A second flag can cover only a patch. Neither the repeat field nor the two flags guarantees two period-specific measurement limits. |
| screens.csv, view.csv, error_counts.txt, models.csv, terrain.csv | Descriptive screens, 45° sectors, group means, fitted odds ratios and proxy attributes. The 90° north screen is wider than the N sector. A and D describe an ascending or descending look covering at least half the unit. Flags with no such look are possible. The group with neither view is inherently all flags in this comparison. Odds ratios refer to a one-unit increase in the listed predictor, conditional on other terms. |
| shift.csv | Extra location check after the freeze. Moving the circle centres 100 m does not simulate reprocessing the radar. The four maps were also checked by polygon intersection independently of nearest distances. |

The three study groups must be kept distinct. New flags are the 811 out of 9,073. Repeat_main spans old and new units that passed the two periods' tests. The 461 speed comparisons use repeat flags with two speed estimates and uncertainty. The inspection of reported repetition is based on fc_states.py and the notebook export logic. No original scripts were run or serialized code loaded.

## Reproduction

Unpack this archive into a directory named out and run commands from its parent. Python 3.12 was used. For the packaged checks alone pandas and numpy suffice.

```
(cd out && sha256sum -c SHA256SUMS)
python out/check.py
```

The supplied packet zip has SHA-256 aef830307940a08beff1a6b1763bf44862ba84981c15eae5d30087c6d93f998e. To rebuild the recount, terrain-adjusted models and pairs, unpack the supplied packet into packet so that packet/fillcat/states.csv exists. Keep the archived terrain.csv unless rebuilding it. Run in a working copy.

```
python -m pip install -r out/requirements.txt
python out/recount.py
python out/errors.py >out/error_counts.txt
python out/pairs.py
```

For the full geographic replay, maps.csv lists each public file under its exact web/ destination. Use copies whose hashes match. No online service is contacted by the analyses. terrain_fetch.py records the public AWS paths for the six DEM tiles and cover.tif under raw/. It needs curl and an existing raw directory. Use only where current terms permit. Code does not grant access rights. The terrain step is optional if the supplied feature table is used, but compare.py expects original inputs to verify the complete freeze. Raster processing can vary by GDAL release. For exact replays retain the archived CSV after comparing any rebuild.

```
python out/terrain.py
sha256sum -c out/frozen.sha256
python out/compare.py
python out/verify_space.py
python out/plot.py
python out/check.py
```

The included freeze.py documents the original one-time manifest creation from an access log before overlays. It is not a replay step and will not overwrite the record. published.py embeds the optical trace and parses the published radar table. No downloaded code or external map files are needed to check the pair counts, review filters and confidence intervals in check.py. That independent simulation uses 20,000 draws and a different seed as a tolerance test. SHA256SUMS covers the delivered files except itself.

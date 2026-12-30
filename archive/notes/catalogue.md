> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# What we know, and cannot see, about high slopes: a working prototype

**A research prototype, not a hazard map or a warning. No unit is described as about to fail.**

## Plain summary

I divided the steep high ground in your 200 x 100 km window into 11,401 slope units (7,422 km²). Each has a fixed ID and one of four states (the last is split here).

| State | Units | Share of ground |
|---|---|---|
| Moving | 90 | 1 % |
| No motion above a stated limit | 930 | 8 % |
| Not observable | 986 | 9 % |
| Not yet examined: no search on record | 9,073 | 80 % |
| Not yet examined: searched, not measurable | 322 | 2 % |

- **The main gap is not blindness.** Most of this ground (80 %) is visible to open radar but has no motion search on record.
- **286 units that no pass sees well lie above mapped settlement** (within 10 km down the flow path). A gap in observation, not danger.
- **The catalogue would not have singled out the slope that failed on 26 August 2026.** See below.
- **"Moving" mostly means glacier:** 13 of 20 random moving units look like glacier, one like a rock slope.

Known and unknown *(original reference outside this export)*

Unseen units above people *(original reference outside this export)*

## How it was built

**Units.** Water is routed over the 30 m elevation model. Each stream (1 km² or more) gets left, right and head slopes. Ground over 20° and above 3,500 m is kept, but only in units holding at least 0.05 km² steeper than 30° above 4,000 m. That covers 90 % of the first and 99 % of the second. The ID is the 10 m map-grid square of the pixel deepest inside the unit. I chose the size to suit the failed slope (0.75 km²) before computing any state.

**Observability.** Ten passes, five Sentinel-1 and five NISAR. "Seen well" means at least half the unit is in view and at least 30 % of downslope motion points along the line of sight. Each row gives the last image, the delay until public (typically 0.7 days) and, where possible, the smallest motion detectable.

**State rule, in order.**
1. Moving: at least one measurement passes its source's own rule.
2. No motion above a limit: a search could measure at least half the unit and found nothing.
3. Not observable: no pass sees half of it well.
4. Otherwise: not yet examined, or searched with InSAR but not measurable.

The NISAR screen's silence never counts as "no motion", because where it had valid data is unpublished.

**Observations.** 12,815 rows, one per measurement or look. Conflicting sources stay side by side: for the failed slope, one reports up to 40 cm in seven weeks and another about 1 cm, from the same satellite.

## The slope that failed on 26 August

It covers five units. Their rows for 25 August are in `lookup_26aug.csv`.

- **With results published by then:** four units "not yet examined", one "not observable". Nothing would have drawn attention. Settlement starts about 20 km down the flow path, so the 10 km list misses it too.
- **With the same methods run on data already public:** the InSAR search finds nothing above its rule (a near miss). My rerun of the NISAR screen on the four public pairs flags three of the five units, one already by 16 August. The published five-pair zones mark two. The screen would also have flagged 30 to 77 units across the window. The slope's zone lies on mapped glacier ice and ranks 43rd of 106 by size of motion.

So it would have been one of dozens of moving ice areas. Two of its units read "no motion above 5 cm/yr" even today: **that state is not reassurance.**

## Other tests

| Test | Result |
|---|---|
| Validator | Passes on every row; refuses all 10 deliberate errors |
| Rebuild from saved downloads | Same IDs; all five CSVs identical byte for byte |
| Add a pass (made-up example) | Old rows untouched; one state changes, one disagreement is flagged |

**Other boundaries** (three other stream sizes, and 700 m squares):

| | Used | Range |
|---|---|---|
| Units | 11,401 | 5,229–18,004 |
| Not yet examined, % of ground | 82 | 79–83 |
| Not observable, % of ground | 9 | 7–12 |
| Moving, km² | 77 | 34–206 |
| Unseen above people, units | 286 | 114–583 |
| Unseen above people, km² | 214 | 199–262 |

Shares of ground hold up. Unit counts and the moving area do not, because one small zone marks its whole unit. An ID holds only for this set of boundaries (4–49 % survive a change).

**Optical check.** Twenty random moving units, one Sentinel-2 image each, read without the glacier inventory: 13 glacier, 3 debris, 1 rock slope, 3 nothing clear. None of the 15 flagged by NISAR looked like a rock slope. One reader (me), 10 m detail.

Optical check *(original reference outside this export)*

## Combining looks that found nothing (exploratory)

Each look multiplies a "still unseen" weight by one minus its chance of detection, capped at 0.9. In the InSAR area, the median weight left for steady 5 cm/yr motion is 0.30 if the three tracks are independent and 0.46 if they are not. Elsewhere it is 1. This assumes the tested 89 % detection rate everywhere. **It is not a probability of collapse.**

## Limits

- "Not observable" depends on the cut. The 986 units become 701 if views from different passes are added together, and 194 if a quarter of the unit is enough.
- The visibility map agreed only fairly with real scenes (kappa 0.22–0.28).
- Where the InSAR search could measure is my estimate from open coherence maps, scaled to its reported coverage. Its outline is inferred too.
- About a quarter of the 27 InSAR clusters may be noise. They mark 24 of the 90 moving units.
- Surface is "uncertain" for 72 % of units. Glacier outlines date from about 2000.
- Buildings are mapped less completely in China. Travel times assume 48, 20 or 10 m/s.
- Check the Szabó and Weltsch values before reuse: they came from an automatic summary.

## Choices

- People come from Overture Maps (mostly OpenStreetMap), not WorldPop. Rivers come from the elevation model, not HydroRIVERS.
- **Adopted:** a STAC collection and item (both pass the official schemas), JSON Schema, open formats, field names from your event schema, and a source and licence on every unit and measurement row. The visibility and check tables have no such columns.
- **Left out:** a DOI, formal vocabularies, STAC items per pass.
- Exposure fields fall under the ODbL share-alike licence.

## Next step

Search the 9,073 unsearched units, starting with the 3,509 above people.

*Contains modified Copernicus Sentinel data 2014–2026. Copernicus DEM © DLR, © Airbus. © OpenStreetMap contributors, Overture Maps Foundation. RGI 7.0. ESA WorldCover 2021. NISAR zones: Meena 2026, CC BY 4.0. Coherence: COMET LiCSAR. 2015 landslides: Roback et al., USGS.*

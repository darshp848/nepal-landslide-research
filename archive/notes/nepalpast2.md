> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# nepalpast2: a dated record of past collapses in Nepal, second search

**Answer first.** The method failed its test on known events, so Nepal was not searched. Below are the test and a short list from published work. That list is **not complete** and cannot show whether past collapses mark later ones.

## The test (measured here)
| Mark, fixed in advance | Needed | Got | |
|---|---|---|---|
| Saint Elias events of 0.5 km² or more found | 60 % | 33 of 59, 56 % (interval 43 to 68 %) | failed |
| Kept candidates that are in the survey | two of three | 56 of 100 | failed |
| Known Nepal events found, of those visible | 3 of 4 | 1 of 4 | failed |

Saint Elias events of 0.1 to 0.5 km²: 30 of 85 found (35 %). With only the 42 large events sized in your packet, 23 were found: also a fail.

In Nepal it found Langtang Lirung 2026 and missed Langtang 2015, Seti 2012 and Chamar 2026. All four had clear images before and after.

## The method
Every Landsat image from 1 April to 5 October with up to 60 % cloud, covering over 3 % of the area, was used: 834 at Saint Elias, 502 at Glacier Bay. For each pixel the program looks for the moment when clean ice turns dark and stays dark, or bare ground changes colour. A small model trained only on Glacier Bay ranks the patches. Two AI readers then judged hidden, shuffled sheets; the second never saw the first's answers. The method was hashed before scoring (`frozen.txt`).

The Saint Elias readings agreed on 87 % of places. None of 30 blank decoys was kept; 14 of 20 known Glacier Bay patches were. The first reader had met those 20 while tuning.

## Why it fell short
- **Ranking and reading lost events equally.** The change step marked 58 of the 59 large events; ranking passed 46; the readers kept 33.
- **Unlisted patches.** 44 kept candidates are not in the survey. Both readers were sure of 19 of them, one of 3.9 km². Some may be real (inferred), but they count against the method.
- **Nepal differs.** Deposits there lie on rubble, shadow and valley floors, unlike Glacier Bay (inferred).
- **Misplaced images.** Some lower-grade Landsat 5 scenes sit kilometres off. Found after scoring, not repaired.

## The published list
`nepalpast2_events.csv` has 28 rows within 3 km of ice (reported by others; image dates from here).

- **22 slides of the April 2015 earthquake**, 0.1 to 1.7 km², including Langtang. The map gives no kind of slide, so 21 are "unsure". Eleven lie on the China side of a coarse border line.
- **5 others in Nepal:** Seti 2012, Saldim Peak 2017, Nupchu 2022, Langtang Lirung 2026, Chamar 2026. Only Nupchu has a published area, 0.6 km².
- **1 in Sikkim**, outside Nepal.

What each source covers:
- Marc 2019: 41 slides of 0.1 km² or more, none within 3 km of ice (nearest 3.3 km).
- Zhong 2024: two events in Nepal.
- Liu 2021: stops at 79.5° E, west of Nepal.
- Roback 2018: the 2015 earthquake only.

## Does history help in Nepal?
**Too few to say.** There are 5 later events without the earthquake and none before 2008 to make a list from. The adviser's extra checks are in the frozen rule but need the search, so they were not run. No ground or years were judged.

## The two 2026 slopes
**Could not be judged, for any year.** The published lists hold nothing of known size within 500 m or 2 km of either point. The nearest are 2015 earthquake slides: 2.3 km from Langtang Lirung (0.11 km²) and 13.7 km from Chamar. One report mentions smaller, undated falls at Chamar (reported). This does not show that the slopes were quiet.

## Comparing with the other search
With no Nepal list, this run cannot help estimate what both searches missed there. Compare Saint Elias event by event instead: `nepalpast2_saint_elias.csv`.

## Who did this before
Bessette-Kirton and Coe (Saint Elias), Smith 2023 (Glacier Bay), and the four above. Each DOI was checked against its title.

Landsat images courtesy of the U.S. Geological Survey. Elevation: Copernicus GLO-30. Glaciers: RGI 6.2. No Sentinel-2 images were used.

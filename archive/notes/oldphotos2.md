> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Old photos 2: does slow motion in satellite images pick out slopes that will fall?

**Undecided, and only just above "drop".** 8 of 39 usable new failures (20.5 %, 95 % interval 9 to 36 %) moved faster in their last ten years than 95 % of slopes like them. "Useful" needed 40 %; "drop" was under 20 %. One fewer would have meant drop.

The sign is real but weak: luck alone would give about 2 of 39. Four failures in five showed nothing.

Numbers are *measured here* unless marked *reported* or *guessed*.

## In practice
Take 1,000 like slopes, one of which falls within ten years. The watch list holds about 50. The slope that falls is on it about one time in five. That is **about 245 watched slopes for each true one** (138 to 538).

![New failures](../cloud/oldphotos2/fig1_new_failures.png)

## The counts

| Count | Above | Share (95 % interval) |
|---|---|---|
| **New failures, main score** | 8 of 39 | 20.5 % (9–36) |
| Stricter: also faster than the smallest visible creep | 5 of 39 | 13 % (4–27) |
| Both runs together | 11 of 48 | 23 % (12–37) |
| Rock / soil and debris | 4 of 25 / 4 of 14 | 16 % / 29 % |
| 5 million m³ or more / under | 6 of 23 / 2 of 16 | 26 % / 13 % |
| Bare rock / vegetation / debris ground | 1 of 9 / 3 of 25 / 4 of 5 | 11 % / 12 % / 80 % |

Matched odds ratio: 4.6 (2.0 to 9.5); both runs 5.3 (2.6 to 10.0). Debris looks best, but five cases prove little.

![Scores](../cloud/oldphotos2/fig2_scores.png)

## Which ones showed it
- **Clear:** Taan Fiord 2.7 m a year, Brienz 1.5, Chaos Canyon 1.3, South Lhonak moraine 1.1, Butangbunasi 0.7.
- **Weak, below the smallest visible creep:** Bureya, Assapaat, Jure.

Of the clear ones, Taan Fiord and Brienz were known movers (*reported*) and Butangbunasi was already a growing bare scar. South Lhonak's motion is published, but only in papers I found from after its fall. Without known movers and old slides: 4 of 27 (15 %), or 5 of 28 with South Lhonak put back.

**How long before?** Nineteen failures could be judged in both decades. Six stood out in the last ten years, none of them in the ten years before. Mount Meager and Chunchi did the opposite. Older images see less, so an earlier start could be missed.

![How long before](../cloud/oldphotos2/fig3_how_long_before.png)

**Set off by earthquakes, not in the score:** 1 of 5 (Hapuku).

## Not usable: 13 of 52 tried
This never means "did not move".
- **Creep under 1 m a year would be invisible:** Chamar, Wrangell, Cengalo, Todagin, Shaziba, Alausi, Hubbard, Los Chorros, Young River.
- **Slope could not be tracked:** Siachen, Guinsaugon.
- **Too few image pairs:** East Crillon.
- **No open height data:** Tbilisi.

## What was done
- The first run's rules, scripts and pass marks were kept. Cases, outlines, like slopes, images and the scoring script were hashed before any motion was measured.
- **One repair:** the first run silently lost Sentinel-2 south of the equator. Two of its cases, rerun after the repair, gave the same numbers.
- I drew 35 of the 57 outlines from before and after pictures. On the published ones and yours alone: 3 of 16 (19 %).

## Limits
- Listed failures are the large, noticed ones, some listed because someone saw them move; `cases.csv` says which, as far as I found.
- Speeds average the whole outline; a small moving part can hide.
- Failures before 2013 rest on Landsat 7 alone.
- For the oldest failures the height data postdate the fall, so steepness is less certain.
- Five Japanese failures came from one storm. Counted once: 8 of 35 (23 %).
- Size class is *guessed* from scar area where no volume was found; ground type is my reading of the images.

## Sources
DOIs checked against their titles; all in `doi_check.csv`.
- USGS landslide list: 10.5066/P90VGCSK
- High Mountain Asia list: 10.5281/zenodo.10458200
- Taan Fiord, moving for decades before: 10.1038/s41598-018-30475-w
- Brienz: 10.1007/s10346-024-02380-z; South Lhonak: 10.5194/egusphere-egu25-11100

Not a hazard map: no standing slope is called about to fall.

Landsat images courtesy of the U.S. Geological Survey. Contains modified Copernicus Sentinel data.

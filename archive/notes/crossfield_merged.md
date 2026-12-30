> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Ideas borrowed from other fields: merged and ranked

Nine research tracks each looked for papers outside landslide science whose methods fit a problem they had met. Merged on 23 December 2026: **53 different papers**.
Every DOI was looked up at doi.org and leads to the paper named. That shows the papers exist, not that they are right. Many were read only in part; the full table,
with what was read, is `crossfield_merged.csv`. "Not used on landslides before" always means "not found in a short search".

## The one idea most tracks found by themselves
**Count impossible results to learn how often you fool yourself.** Look for something that cannot be real, with exactly the same method. Whatever you find is your false-alarm rate.
- Gravitational waves: shift one detector's clock by an impossible delay ([Wąs 2009](https://doi.org/10.1088/0264-9381/27/1/015005), [Liang 2025](https://doi.org/10.48550/arXiv.2512.17372)).
- Protein identification: search a false database beside the real one ([Elias 2007](https://doi.org/10.1038/nmeth1019), [Luo 2023](https://doi.org/10.1111/biom.13830)).
- Radio astronomy: count sources of negative brightness ([Serra 2012](https://doi.org/10.1071/AS11065)). Planet searches: turn the data upside down ([Thompson 2018](https://doi.org/10.3847/1538-4365/aab4f9)).
- Brain imaging: flip the sign of whole maps ([Winkler 2014](https://doi.org/10.1016/j.neuroimage.2014.01.060)); skipping such checks gave far too many false finds ([Eklund 2016](https://doi.org/10.1073/pnas.1602413113)).

**It did real work here:**

| Where | Impossible result | What it showed |
|---|---|---|
| NISAR on 15 mountain windows | slopes moving uphill | 2,724 uphill against 2,661 downhill: the alerts are mostly noise |
| Last-hours tremor alert | signal order reversed | 5.7 reversed against 4.6 real alerts per 30 days: the timing rule removed nothing |
| Learned scanner | whole record with its sign reversed | gave every method the same honest threshold |

**Its limit, learned the hard way:** the clock-shift test on one summer supported the tremor signal. 977 other days then sank it. Impossible results measure noise in the data you have, not in the years you have not seen.

## Ranked: what to use next

| | Idea and field | Papers | Status here |
|---|---|---|---|
| 1 | **Impossible results as a false-alarm meter** (six fields) | above | used in three tracks; should be standard for any slope scan |
| 2 | **Plant known signals, count how many come back** (planet searches) | [Christiansen 2020](https://doi.org/10.3847/1538-3881/abab0b) | used in two tracks. Warning: planted slopes made the learned scanner look better (46 against 33 %) than real ones did (34 against 32 %) |
| 3 | **Net benefit: is acting on this alarm better than doing nothing?** (medicine) | [Vickers 2008](https://doi.org/10.1186/1472-6947-8-53) | used: negative for the NISAR scan, 18 wasted watches per 1,000 km2 a month |
| 4 | **Agree beforehand how often acting in vain is acceptable** (flood aid) | [Coughlan de Perez 2016](https://doi.org/10.5194/hess-20-3549-2016), [Guimarães Nobre 2024](https://doi.org/10.5194/nhess-24-4661-2024) | arithmetic tried on one valley's record (3 of 12 alarms false); needs local authorities, not more code |
| 5 | **A map of "looked, and saw nothing"** (search for lost aircraft) | [Stone 2014](https://doi.org/10.1214/13-STS420), [Barnes 2021](https://doi.org/10.1111/2041-210X.13697) | not tried, about 6 h. Would join the empty results of all satellites into one figure per slope |
| 6 | **Compare a slope with a blend of its neighbours, then shuffle in time** (economics) | [Chernozhukov 2021](https://doi.org/10.1080/01621459.2021.1920957) | not tried, about 6 h; chosen by two tracks separately |
| 7 | **An alarm limit that stays honest when checked every day** (statistics) | [Shin 2023](https://doi.org/10.51387/23-NEJSDS51), [Dandapanthula 2025](https://doi.org/10.48550/arXiv.2501.04130) | not tried, about 10 h; the right tool for a daily watch |
| 8 | **Error bars from the images themselves** (fluid flow) | [Wieneke 2015](https://doi.org/10.1088/0957-0233/26/7/074002) | not tried, about 6 h; chosen by two tracks; would settle how sure the half-metre motions are |

## Warnings from other fields that changed how results are stated
- **Picking only the cases that collapsed makes warning signs look better than they are** (ecology, [Boettiger 2012](https://doi.org/10.1098/rspb.2012.2085)). Every "it was moving before it failed" list has this fault, ours too.
- **Chance has several forms** (epilepsy, [Andrzejak 2026](https://doi.org/10.1002/epi.70158)). A forecast must beat more than one kind of random guess.
- **A handful of cases gives wide error bars** (rare diseases, [Friede 2016](https://doi.org/10.1002/jrsm.1217)). Used in the simulation: allowing for only four failed slopes widened "satellites then sensors" from 39 % to 21-58 %.

## Tried and failed
- **"Alarm only if it repeats"** (factory alarms, [Lin 2018](https://doi.org/10.1080/21642583.2018.1554838)): a four-in-five rule on the 101 published moving zones kept 64 and dropped the slope that failed. In the NISAR scan it did not help either.
- **Relighting an image to find false motion** (solar physics, [Löptien 2016](https://doi.org/10.1051/0004-6361/201628112)): both copies share the same texture, so the tracker found none by design.

## Looked, nothing kept
Nuclear-test monitoring, fraud detection, medical screening, disk-drive failure, computer security and machine health: either no open paper fitted, or the methods learn from many recorded failures. We have a few.

> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Can a model trained on past collapses pick the right slopes somewhere else?

**Not well enough to use, and climate information did not clearly help.** All three pass marks failed. Research, not a hazard map.

*[M] measured here, [R] reported by others, [I] inferred.*

| Pass mark | Result |
|---|---|
| Top 5 % of steep ground holds at least 30 % of collapses in every unseen region | **Failed.** 0, 22 and 0 % [M] |
| Climate adds at least 0.03 AUC, 95 % interval above zero | **Failed** for the logistic model fixed beforehand: -0.07 (-0.13 to +0.03) [M] |
| 3-year warmth linked to yearly counts, p < 0.01 in two regions | **Failed.** Lowest p of four regions: 0.25 [M] |

## Places
Three complete surveys publish source locations, all in southern Alaska: Saint Elias (220 events), Glacier Bay (69) and Chugach (118), from 1984 on, 0.1 km² and larger. Cases, controls (50 per case), features and split were frozen and hashed at 08:04 UTC, before any fit.

Logistic model, tested where it had never been trained [M]:

| Unseen region | AUC, terrain | AUC, plus climate and ice | In top 1 % | In top 5 % | Top 5 %: km² watched / with no collapse |
|---|---|---|---|---|---|
| Saint Elias | 0.55 | 0.53 | 0 % | 0 % | 56 / 56 |
| Glacier Bay | 0.68 | 0.77 | 7 % | 22 % | 50 / 47 |
| Chugach | 0.82 | 0.54 | 0 % | 0 % | 49 / 49 |

- **The tree model did gain** 0.05 AUC (0.02 to 0.11 with training data redrawn). But plain height above sea level gave the same gain, so this is not evidence for climate (checked afterwards).
- **Why it fails [I]:** collapses sat higher than average steep ground in two regions but lower in Saint Elias, so a rule learned in one place misleads in another. Models trained inside the same region reached AUC 0.59 to 0.88, yet at most 31 % in the top 5 %.
- **Far check:** on 37 reported Asian collapses, the top 5 % held 14 % (tree model 16 %).
- **Events from 2015 on**, with only data known beforehand: same verdicts.

Places *(original reference outside this export)*

## Times
Raw counts rise 23 to 72 % per decade, but so do usable images. Allowing for them [M]:

| Survey | Change per decade | Smallest rise likely to be seen |
|---|---|---|
| Saint Elias | +10 % (-0.4 to 22) | 25 % |
| Glacier Bay | +32 % (-6 to 85) | 75 % |
| Chugach | +2 % (-20 to 31) | 50 % |
| High Mountain Asia (Liu 2021) | +72 % (-10 to 231) | 200 % |

No clear rise remains, but only a large one would have shown. **One lead:** Chugach had 46 % more events per degree in the *same* summer (p = 0.0001, trend removed or not). The other three do not show it, and hot summers also bare debris, making it easier to spot [I].

![Times](../cloud/pastplaces/fig2_times.png)

## Does the heat link fade with size? (exploratory)
Not shown. In open lists from the Italian Alps and Yosemite, small falls did not follow warm months; small Italian ones followed cooler ones (figure 3). This does not overturn the Mont Blanc findings [R], whose dated lists are not open.

**Norway:** the open list has 125 classified sites, 30 with measured movement, and 551 more not yet classified. It can supply slopes that move without falling. Veslemannen belonged to a high-risk site; the part of Stampa that fell in 2023 was monitored but not ranked high-risk [R]. Two failures cannot test a ranking.

## What this says about Langtang
- **"Warming loosens slopes in general":** supported by published work on small falls [R]; my tests neither confirm nor refute it.
- **"There are more collapses now":** not shown once images are counted.
- **"Warming caused this one":** cannot be concluded. My results agree with both scientists in the video.

From the [attribution report](https://doi.org/10.25560/136420) itself (corrected 28 September):

| Its claim | Strength and data | My results |
|---|---|---|
| July-August about 1.5 °C warmer through human influence | Clear direction, wide range (0.25 to 2.8 °C); four weather datasets, climate models | No bearing |
| 0 °C line rising 50-100 m a decade in the warm seasons | "100 m" is the top end; ERA5-Land gives 14 to 31 | No bearing |
| Warming helped weaken this slope | "Physically plausible", size not established | Neither support nor refute |
| Warming raises such risks | General reasoning, no likelihood figure | Weak: no clear rise found |

It says it did **not** assess whether this collapse would have happened without warming.

**HEAT01 check [M]:** the week before was the warmest of 46 years in ERA5, second in MERRA-2. "Mostly through steady warming" does not hold: 1.8 °C above average, still 1.3 °C above the trend (ERA5).

## How many slopes for one collapse a year?
Unranked, about 740 to 2,150 steep slopes of 0.25 km². With the best model for each region, picked afterwards, 365 to 1,350 [M]. Most were far smaller than Langtang; one that size would need far more [I].

## Limits
The three test regions are neighbours. Elevation data date from 2011-2015, so older scars may show. Surveys see only debris on ice or snow. A short search found no earlier test of this kind. Surveys, DOI checks and details: `appendix.md`.

> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Can the shaking tell which valley to warn?

Research notes, not a hazard assessment. 24 December 2026.

## Answer
**Not well enough to use now. Keep the simple rule: warn both valleys, or put stations in the valleys.**

- **On paper it passed.** With the stations that recorded on 26 August, matching named the right valley (Trishuli or Budhi Gandaki) for 78% of 600 made-up slides at 180 s. The mark was 70%; a coin gives 50%.
- **On real slides it met the mark, 2 of 3, but this means little.** A coin does that half the time. It got the main 26 August collapse wrong, and its best matches explained only 13-17% of the shaking.
- **It depends on EVN, which is not live.** With KKN and SHL only, 69-70%; with KKN's east channel dead, 64%.
- **The simple method wins on safety.** Matching warns 37% fewer people needlessly but misses 16% of flooded people instead of 9%. Most of that 9% is slides that no present station hears.
- **Better idea, added afterwards:** two stations in each valley, and warn the valley whose station hears the slide first. In the model this names the right valley 87% of the time, misses 5% and needs no matching.

## 1. Has it been done?
Most parts exist:

- Force histories and run-out paths from long waves: Ekström & Stark 2013 [1]*.
- Simulated slides on real terrain, compared with records to choose between scenarios: Favreau et al. 2010 [2]*.
- Terrain plus force histories to trace paths: Zhao et al. 2020 [3]*.
- Near-real-time location and push direction by grid search: Chao et al. 2017, Taiwan [4]*. Location and volume from three minutes of data: Karasözen & West 2024, Alaska [5]*.
- Force histories of the 2026 slides: two preprints [6, 7]. One says the October pulses "record the bends of the path".

I found no paper that uses terrain-made templates to name the route in real time. The search was not exhaustive, so say "not found", not "new". One recent study calls automated force inversion still a challenge [8]*.

\* Abstract or excerpts only.

## 2. Paper test
The library has 240 routes, 120 per valley, each in nine versions of friction and size. The 600 test slides started elsewhere and had 5-200 million m³, other frictions, a deliberately wrong crust and real station noise. The strong-motion stations were too noisy to use.

Right valley named (%):

| Stations | 60 s | 90 s | 120 s | 180 s | 300 s |
|---|---|---|---|---|---|
| KKN (east dead), EVN, SHL: **main test** | 69 | 77 | 78 | **78** (75-81) | 74 |
| Same, 600 new slides | 67 | 77 | 76 | 77 | 71 |
| KKN with east, SHL (10 October) | 60 | 67 | 67 | 69 | 70 |
| KKN (east dead), SHL | 54 | 58 | 62 | 64 | 66 |
| KKN alone (east dead) | 54 | 59 | 62 | 59 | 63 |

Times start with the slide and include wave travel. The feed adds about 20 s.

Right valley against time *(original reference outside this export)*

Weak points at 180 s:

- The right **side valley** came first in only 18%. The typical answer was 20 km off.
- If slides may also start in neighbouring basins, the right one of three areas is named in 61%.
- Two-stage slides: 74%.
- When both valleys fit almost equally well (gap under 0.02), 58% are right. With a gap above 0.1, 96%.

**Stations needed without EVN** (added check, 200 slides, coarse grid of places): one near 28.35 N, 84.95 E gives 86%. A second near 28.55 N, 85.30 E gives 92%. Two at random places average 90%.

## 3. The three real slides
Code and library were frozen, then each slide was tried once.

| Slide (UTC) | Fell in | Answer at 180 s | Gap | Shaking explained | Answer off by |
|---|---|---|---|---|---|
| 26 Aug 02:52:10 | Trishuli | **Budhi Gandaki, wrong** | 0.02 | 14% | 92 km |
| 26 Aug 05:59:10 | Trishuli | Trishuli, right | 0.11 | 17% | 35 km |
| 10 Oct 22:37:40 | Budhi Gandaki | Budhi Gandaki, right | 0.03 | 13% | 25 km |

Real records and best matches *(original reference outside this export)*

**These answers are fragile:**

- **My code left EVN out of the first slide** because of short gaps, 23 minutes before and 6 minutes after the start. Put back afterwards, it makes the 180 s answer right, but only just (7.1% explained against 6.4%), and still wrong at 90 and 120 s. The official result stays 2 of 3.
- On paper, the sets actually used on the first and third slides score only 64% and 69-70%.
- Strong made-up slides on the same channels are explained 35-41%, so real motion is richer than my sliding block.
- In October the main mass probably fell 40-50 s after a first, smaller one [6], outside my ±20 s start search. Moving the start by 45 s flipped some answers.

## 4. Against the simple method
Arrival times locate poorly here: KKN and the two Kathmandu stations sit close together, and for 45% of slides fewer than three stations hear anything. The error circle covers both valleys 98% of the time, so "simple" means "warn both". Present stations hear 64% of these slides at all, on the assumed range; unheard slides count as missed.

| Method | Ready at | Right valley warned | Needlessly warned per slide | Flooded people missed |
|---|---|---|---|---|
| Warn both | 32 s | 64% | 26,900 | 9.3% |
| Arrival times + circle | about 60 s | 64% | 26,600 | 9.3% |
| Matching, main set | 180 s | 50% | 16,800 | 16.1% |
| Matching, no EVN, east dead | 180 s | 42% | 17,100 | 19.1% |
| First of two stations per valley (added) | not timed | 87% | 27,100 | 5.4% |
| Valley known, all slides heard | - | 100% | 27,000 | 1.3% |

![Needless and missed](../cloud/bends/bends_people.png)

My mark allowed at most 5 points more missed; matching had 6.8. **So I recommend simple.** Even knowing the valley perfectly leaves 27,000 needless warnings per slide, partly because 39% of these slides flood nobody. Naming the valley cannot fix that; stream sensors could.

## 5. Placement score with the measured facts
Share of a perfect alarm's minutes, for people reached within 60 minutes:

| Option | Trishuli | Budhi Gandaki |
|---|---|---|
| KKN alone, 3 min (old assumption) | 63% | 57% |
| KKN alone, 32 s + 20 s feed, warn both | 68% | 61% |
| KKN alone, wait for matching, no EVN | 43% | 39% |
| One valley station + KKN | 93% | 90% |
| Two valley stations | 91% | 89% |
| Two valley stations + KKN | 96% | 95% |

- **Speed helps a little. Waiting for a name costs a lot.**
- **KKN can stand in for one of the two valley stations,** if its assumed range is right. The best first site then moves about 10 km, but keeping the old sites costs at most 2 points.
- **False alarms are the real problem.** One in 13 days is 28 a year, or at least 70 per large collapse. If each reached all 46,000 people in both zones, that is 1.3 million needless warnings a year. I infer that KKN should alert operators, not sirens, until a valley station agrees.

## Limits
- Hearing range, floods and people counts come from the placement study: assumed or modelled.
- Main-test noise came from only 20 hours shared by all three stations.
- I did not check whether SHL is live.

## Next step
Put one temporary station in each valley. Small slides and blasts would then test the first-station rule without waiting for a disaster.

## Sources
[1] doi.org/10.1126/science.1232887 · [2] 10.1029/2010GL043512 · [3] 10.1093/gji/ggaa269 · [4] 10.1038/srep43510 · [5] 10.1785/0320230044 · [6] 10.31223/X5C53P (preprint) · [7] 10.31223/X5Q52D (preprint) · [8] Toney et al. 2026, 10.1029/2025JF008577 (excerpts). Data: EarthScope, Copernicus DEM. Marks and changes: `bends_design.md`.

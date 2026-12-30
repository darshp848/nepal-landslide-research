> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# landform: rules fixed before any landform measure was computed

Known when written: number and dates of events, share of missing heights near events and on the searched ground, slope at patch centres (needed for matching). No excess rock, fall line, ice-change or list score had been computed for any real slope.

**The map** is the 90 m equal-area grid of the packet. Slope, height and facing for matching are recomputed from the heights measured before the collapse, not taken from `ground.parquet`, whose slopes come from later heights. From that file only position and rock class are used.

## Heights
- Glacier Bay and Asia: SRTM version 2.1 (February 2000), with the voids of the original release left as voids. 1 arc-second in Alaska where released, else 3 arc-second (Canada, Asia). NASADEM's source layer needs a login, so it is not used.
- Saint Elias and Chugach: Copernicus 30 m with its filling mask. TanDEM-X flew 12 Dec 2010 to 16 Jan 2015. Fills kept: ASTER, SRTM, AW3D30, all measured before 2015. Fills treated as missing: GMTED (too coarse), radargrammetric (undated), void. Because ASTER fills are common on steep ground, the count of cases left with TanDEM-X cells alone is also reported.
- A 90 m cell is missing if more than half its weight is void. A slope is measurable if at least 50 % of the cells within 500 m of its point and at least 80 % of its patch have heights and the centre has a slope. Applied alike to cases and like slopes. Not measurable = missing.

## Cases
- Date window must open after the heights: `first` on or after 2000-02-23 (Glacier Bay), on or after 2015-01-17 (north of 60 N). Asia has years only: 2001 or later.
- Repeats: in date order, an event within 1 km of a case already kept is dropped.
- Earthquake collapses apart: a magnitude 5 or larger shock inside the date window (Asia: the calendar year) with estimated rock acceleration of 0.05 g or more (Sadigh 1997, distance to the hypocentre).
- Order of reasons: date, not measurable, repeat, earthquake, too few like slopes. An unmeasurable event does not use up a slope.
- Not used at all: mapped outlines. The published source area sets only the patch radius.

## Patch
Circle of the source area (0.1 km2 where not given) round the steepest 90 m cell whose centre lies within 500 m of the point.

## Like slopes
- Pool: every cell of `ground.parquet` of the same survey, moved to its own steepest cell by the same rule, duplicates removed; centre 1 to 40 km from the case centre; measurable with the case's radius. Later collapses are not removed. In Asia the pool is 20,000 random cells of 30 degrees or more within 1 km of ice and 40 km of the case, and rock class is not matched (no open file at hand).
- Matched at the patch centre: slope 2 deg, height 400 m, facing 60 deg, rock class exact, ice share within 250 m 0.3, distance to ice factor 3 (+90 m), distance to nearest earlier collapse factor 1.35 (+250 m). Windows widen together by 1.25, 1.5, 2, 2.5, 3, 4 until 50 fit; the 50 nearest (sum of squared scaled differences) are taken, no two centres closer than 300 m. Fewer than 30 at the widest: case left out.
- Earlier collapse: any event of the same survey (all years, all kinds) whose window closed on or before the case's window opened (Asia: earlier year).
- Second set: rock class exact, ice share 0.1, distance to ice factor 1.5, nothing else; 50 at random (seed 20261224), same spacing, same widening.
- A first set of windows (4 deg, 300 m, 45 deg, factor 1.5) left cases 1.2 deg steeper than their like slopes; the windows above replaced it before any landform measure existed.
- First failure = no earlier collapse within 1 km of the centre; else repeat failure.

## Scores
- Primary: rock surface = heights minus published ice thickness (Farinotti 2019; subtracted, not masked). Stable surface = highest surface nowhere steeper than 40 degrees that lies on or under the rock surface, computed on the whole region. Score = volume of the largest 8-connected body above it inside the patch / patch area, in metres.
- Secondary 1: yearly lowering 2000-2010 of the glacier at the foot (Hugonnet 2021, whole-glacier mean; the foot must lie within 500 m of the glacier); only collapses whose window opens in 2010 or later.
- Secondary 2: along the fall line through the centre, the mean gradient of the upper two thirds is carried on to the foot; cut = its height there minus the real foot, over the slope's height; minus the median of the 20 nearest walls 1 to 5 km away.
- Fall line: steps of up to 270 m to the steepest way down (up), ending where the best step is under 10 degrees or after 5 km. Slopes under 200 m high have no value.

## Test A
- Stands out = at least 95 % of its like slopes lie strictly below. With 50 like slopes pure luck gives 3 in 51 = 5.9 %, a little over 5 %.
- Pooled over the three surveys, earthquake cases apart. Interval: 10,000 redraws of 10 km blocks within survey, 2.5 to 97.5 %. An exact binomial interval is shown beside it.
- Direction: median rank of cases among their like slopes, and share in the lowest 5 %.
- Marks as in TASK.md: at least 25 cases, 25 % or more, lower end above 10 % = useful; upper end below 25 % = drop; else undecided.
- Decoys: 200 different like slopes drawn at random from the cases' like slopes, each run as a case with its parent's date and area. More than 8 % standing out voids test A.
- Secondary scores: one-sided binomial test against 3/51, Holm-corrected for two. A like set needs 20 values.

## Test B
- Train on two surveys, judge on the third. Same cases as test A. Patch of 0.1 km2 everywhere (area is not known beforehand).
- (1) nearest to an earlier collapse, no fitting. (2) logistic on ln(distance + 100 m) and ln(1 + primary score). (3) old model: logistic on slope, slope within 250 m, relief and position within 1 km, curvature, north, east, height z-score, rock class, distance to ice, ice share, all from the earlier heights. The old model's permafrost and thinning layers are not in the packet for the ground; left out and said.
- Training: cases against 50 random ground cells each with that case's date; surveys weigh the same, cases and ground weigh the same, C = 1, standardised.
- A collapse is inside if its centre scores at or above the value that 5 % of the searched ground of that survey exceeds on its date. Unmeasurable ground is left out.
- Gain (2)-(1): mean over the three surveys; interval from 1,000 redraws of 10 km blocks in training and test.

## Asia, Langtang Lirung, Chamar
Asia apart, never in the marks. Langtang Lirung (28.277 N, 85.519 E, about 0.2 km2) and Chamar (28.5336 N, 84.9345 E, about 500 by 850 m, 0.4 km2 taken) after everything else, positions from published reports. The shuttle map has gaps there (both slopes fail the 50 % and 80 % rule), so for these two alone the Copernicus heights are used, which also predate their collapses.

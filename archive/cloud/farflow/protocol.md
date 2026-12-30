> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# farflow protocol, written before any case was given an outcome and before any height model was opened
(Written after reading TASK.md, the packet tables and the published lists. So it is "set in advance", not "blind".)

## Which collapses
P1. Lists allowed: Zhong 2024 (inventory on Zenodo 14209995); Aaron and McDougall 2019 (the 45 named cases); Schneider 2011 (table not open; the overlapping 64-event inventory in Christen's Zurich master's thesis is used in its place and named as such); Kharismalatri 2025 (188 landslides; Table S1 only if it can be opened); Wang 2024 (Chamoli); the three USGS Alaskan surveys; collapses.csv (its details looked up in the USGS seismogenic landslide database it came from).
P2. Kind: rock, or rock with ice. If any one of these lists calls the case rock or rock-ice it is in, and a dispute is flagged. Pure ice avalanches, soil, moraine and loess failures are out. This favours a HIGHER count, so it works against a "too few" verdict.
P3. Size: source volume >= 0.5 million m3, or area >= 0.1 km2 (source area, or total area where only that is published). Unknown size = left out, with reason.
P4. Time: dated within the historical record. Prehistoric cases are "cannot tell": a flood from them leaves no trace that anyone checked.
P5. The same collapse in several lists is one case. Repeated collapses from the same slope are separate cases, but the number of separate places is also given.
P6. Langtang Lirung and Chamar 2026 are out of everything and reported last.

## Outcome
O1. YES (long): a publication or image study says that debris or flood water ran >= 10 km along a river beyond the main deposit of the collapse. Where the whole mass went on as a flow and left no separate main deposit, the 10 km are counted from the point where the mass reached the valley floor, as the publication describes it.
O2. Main count: the flow must belong to the collapse, that is, start within one day of it (directly, by throwing water out of a lake, or by a dam that fails within a day). Reason: the task asks which collapses TURN INTO a long flow.
O3. Wide count, always shown beside it: also floods from landslide dams that broke later. The literal words "flood water ran at least 10 km" can be read that way.
O4. NO (short): a publication gives the end of the run, or mapped the whole trace on images, and that end is less than 10 km beyond the main deposit; or the whole mapped trace from the source is itself under 10 km. "Checked to" = distance from source to the mapped or stated end. A mapped trace that ends in a river the case is said to have blocked is NOT enough: "cannot tell", unless a publication says what happened below.
O5. No statement about the end = "cannot tell". Never "no" because nobody reported a flood.
O6. Grade: A = a study of that single event; B = mapped by a survey or inventory from images; C = weaker (blog, press, thesis table only).

## Eligible
E1. Predicted path = steepest descent on a pit-filled 30 m height model from the published source point. It must reach a river: a cell with >= 10 km2 upstream that is not on a glacier (Randolph Glacier Inventory 6.2) and not sea. No limit on distance in the main count; <= 10 km and <= 20 km from the source are also shown.
E2. Heights: from before the event where possible. SRTM (February 2000) for events after that date and south of 60 N; Copernicus (2011-2015) for events from 2016 and for all others, marked "not from before".

## Gate (from TASK.md, unchanged)
Fewer than 15 long from 4 regions, or fewer than 25 short: no model.
The main count decides. If only the wide count passes, no model is fitted either, and this is said openly.

## Path measures (only after cases and outcomes are hashed)
M1. Entry = first cell on the path with >= 10 km2 upstream (ice or not).
M2. Entry angle = angle in plan between the line from the path point 500 m before the entry to the entry, and the line from the entry to the point 500 m below it. Repeated with 1000 m.
M3. Channel slope = drop / path length over the first 5 km below the entry, in degrees.
M4. Published thresholds as they stand (Kharismalatri): angle < 60 and slope > 10 -> flow (long); angle > 60 and slope < 10 -> dam (short); mixed -> no verdict. Mixed cases are shown both ways.
M5. Regions: mountain regions as in the table (Himalaya; SE Tibet/Hengduan; Karakoram/Pamir/Tien Shan; Caucasus; Alps; Alaska/Yukon; W Canada/Cascades; Andes; New Zealand; other).

## Share of collapses that become long flows
S1. Only complete surveys: the three USGS Alaskan surveys, collapses >= 0.1 km2 whose path reaches a river. Exact (Clopper-Pearson) 95 % intervals.

## Addendum, written after the case search and still before any height model was opened
A1. Known when writing this: 16 long cases in the main count, 2 of them weak (Huascaran 1962: distance rests on press; Villa Santa Lucia: about 10 km). Both are counted as the rules above say. The verdict is also given without them.
A2. Start of the predicted path: the published source point. In the St Elias and Chugach surveys that point lies on the crest line, so it is moved 90 m in the published direction of the slope face (a property of the source, not of the deposit).
A3. Sea = connected cells at or below 1 m covering > 1 km2. Lakes count as part of the river.
A4. Size = log10 volume. If only source area is known: V = 0.186 A^1.35 (bedrock, Larsen 2010); if only total area: log A = 1.9 + 0.57 log V (Li 1983). Both are guesses.
A5. Fall height = height of start minus height of entry. Ice share = share of the path from start to entry on a mapped glacier. Narrowness = median width of the valley 100 m above the channel at 0.5 km steps over the first 5 km below the entry, capped at 6 km (log10). Water = log10 area upstream of the entry. Season = 1 for the warm half-year (May-October north, November-April south).
A6. Model: logistic, standardised inputs, ridge penalty C = 1, the two outcomes given equal total weight. Up to four of: entry angle, channel slope, width, ice share, water, season, size, fall height. Chosen by forward steps on training regions only (inner leave-one-region-out, mean log loss; stop if no gain).
A7. Baseline 1: same logistic on size and fall height. Baseline 2: long share of the source list in the training regions; a list not seen there gets the overall training share.
A8. Threshold: the score above which 40 % of the training short cases fall. Primary comparison: catch at exactly 40 % false alarms over all unseen regions pooled, after turning scores into their rank among the training short cases; ties are shared out evenly. Also shown: the rates actually got with the training threshold.
A9. Interval of the gain: 4000 bootstrap draws of places (not events), long and short drawn separately. A draw of whole regions is shown as a check.
A10. All results again without Alaska's surveys (trap 1), without the 2 weak long cases, and for paths that reach a river within 20 km.
A11. Copernicus is also used where SRTM is missing.

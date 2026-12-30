> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# escape: design, written and hashed before any path, route or bridge measurement
Written 24 December 2026. Already known when this was written: the packet; press reports that 41 of 63 bridges between Rasuwagadhi and
Mugling and about 40 km of road were lost on 26 August; that open damage maps exist (Copernicus EMSR927, HOT, Vantor images), seen as file
lists only. No path network, building set, route or damage layer had been opened. The three upstream arrival times were known.
The values are in `escape_config.json`; this file explains them. The pass marks are copied unchanged from TASK.md.

## Settlements
Every place in flownet_places.csv with people_below_30m / 4.18 >= 30 buildings (4.18 people per building is the packet's own factor):
Rasuwagadhi, Timure, Syabrubesi, Betrawati, Trishuli Bazar/Bidur, Devighat, Galchhi, Malekhu, Mugling, Jagat, Machha Khola, Arughat = 12.
Left out: Samagaun (16), Namrung (0), Philim/Salleri (27), Soti Khola (0), Benighat (20).
A settlement = buildings within 1.5 km of its map point (OSM/GeoNames point), each building given to the nearest of ALL 17 packet places.
Buildings: Overture 2026-11-18 plus OSM buildings as of 25 August 2026 that do not overlap one; >= 15 m2; people = buildings x 4.18.
Routes may leave the circle: the working window is 3 km each way.

## Ground
Copernicus GLO-30, bilinear to a 10 m grid (the true detail stays 30 m; it is a surface model and cannot show a wall or a cut bank).
River level: main river line from pre-flood OSM, lowest DEM value within 45 m, median over 5 points, never rising downstream.
Height above river = cell height minus the level at the nearest main-river point. Flood zone at 10, 20, 30 m = cells lower than that and
connected to the river. Middle height 20 m. Safe ground = at least flood height + 2 m, in one patch of at least 1 hectare.

## Speeds
0.7, 1.0, 1.4 m/s on the flat; Tobler 1993 shape v = v0 exp(-3.5|s+0.05|)/exp(-0.175); off a path x 0.6 (Tobler). Floor for steep ground:
540 m of climb or descent per hour at v0 = 1.4, scaled with v0 (as in flownet, there climb only). Middle speed 1.0.

## Three ways out (time to nearest safe ground, least-time)
(a) straight over the ground, no path needed, slopes up to 45 degrees, mapped rivers (waterway=river or river water area) not crossable.
(b) mapped paths, roads, steps, bridges (every OSM highway=* a person can walk; not proposed, construction, abandoned, destroyed), plus
    off-path stretches of at most 100 m each, slope under 35 degrees, no river crossed off a path.
(c) as (b), with every path link removed that crosses a mapped river, or is a bridge over one, or lies below the flood height.
Extra, not used for the marks: (c1) only the crossings removed; off-path limit 50 and 200 m.

## Time available
Arrival minus alarm received minus 3 min to react. Alarm received: 38.5 min (the SMS of 26 August, packet) or 3 + 2 min delivery = 5 min.
Arrival: reported minutes in flownet_test_2026_arrivals.csv, linear in river km between reported places. Budhi Gandaki: 12 min at Salleri
(packet) and 150 min at Arughat (reported: collapse about 04:00, first flood about 06:30), linear in river km between. In time = walk <= available.
Extra: no reaction time; Budhi Gandaki at the Trishuli pace.

## Map quality
Share of the settlement's buildings below 30 m whose centre is within 50 m of a mapped path or road: OSM on 25 August 2026 and OSM now.
Below 60 % on the pre-flood map = "map too poor". Such a place is never called safe and cannot count toward "worth acting on".
All route results use the pre-flood map.

## Marks (from TASK.md, unchanged)
Share = buildings in the flood zone in time by (a) but not by (c), divided by buildings in the flood zone, 3-minute alarm
(the task's question is whether a faster alarm would be enough). The same share with the 38-minute alarm is reported beside it.
Worth acting on: >= 3 settlements with >= 20 % at 1.0 m/s and 20 m, and >= 10 % at all nine speed-height pairs.
Drop: under 5 % over all buildings at the middle setting. Between: undecided. More than half too poor: "cannot tell from open maps".

## What would help (middle setting, people = buildings x 4.18)
alarm gain = in time by (c) with 3-min alarm minus with 38-min alarm; path gain = in time by (a) but not (c), at the 3-min alarm.
The larger gain wins if it is >= 5 % of the people in the flood zone; "both" if the smaller is also >= 5 %; otherwise "neither".
Wrong way: the quickest route (b) crosses a river, or runs 200 m or more on paths below the flood height.
A place sends people the wrong way if that holds for >= 20 % of its flood-zone buildings.

## Check against 2026
Bridges: every reported lost, damaged or surviving bridge inside a settlement window, against the crossings removed. Two rules:
R1 all crossings (that is what (c) does); R2 only crossings with an end lower than the flood height. Hit = removed and lost;
false alarm = removed and stood; miss = lost and not removed (missing from the map counts as a miss).
Roads: length below the flood height against length graded destroyed in open damage maps, inside the mapped area only.
Dates: TASK.md says 10 October, the packet and press say 11 October 2026 for the Budhi Gandaki flood; 11 October is used.

## Changes after this point
1. The floor for steep ground is applied wherever Tobler would be slower, as in flownet; times with pure Tobler are reported beside it.
2. A building whose own cell cannot be walked (too steep in the 30 m heights, or river) starts from the best cell or path point within 30 m.
3. Tobler's small gain on gentle downhill is kept. The solver was made faster (dominated states dropped); medians were identical.
4. "Not walkable" also covers access=no without a foot tag. River names were matched by a word list in `geo.py`.
After the marks were scored (none of these changes a mark):
5. X1: the ground really covered on 26 August (Copernicus EMSR927 outline) reached far above 30 m at Timure and Syabrubesi, so the three ways
   out were rerun with that outline as the flood, safe ground = outside it by 20 m, in a patch of 1 ha.
6. X2: the ways out were rerun with people keeping within 20 m of mapped paths.

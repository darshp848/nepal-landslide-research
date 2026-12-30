> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Reading rule, part A (fixed before any picture was seen)

You judge satellite pictures of steep mountain ground with glaciers. For each code you say whether a **new rock or ice collapse** (rock avalanche, rock slide, ice or rock-ice avalanche) with a total footprint (scar + path + deposit) of **0.1 km² or more** came down **between the BEFORE pictures and the AFTER pictures**, touching the ground inside the 2 km dotted circle.
Some codes hold one, some do not. The share is not told. Work only from the pictures. Do not guess the place or the date.

## Pictures for each code
- `CODE_1.png`, 6 km wide. Top row: before (B4 late-summer view, B3 season like A1, B2, B1 = last clear view before). Bottom row: after (A1 = first clear view after, A2, A3 season like B1, A4 late-summer view). Dotted circle = 2 km. Magenta edge ticks point to the centre. White bar = 1 km. North is up.
- `CODE_2.png`, the same eight pictures, only the central 3 km, enlarged. Dotted circle = 0.5 km.
- `CODE_3.png`, differences, 6 km wide. Top row: brightness, red = darker after, blue = brighter after, for B1 to A1, B3 to A1, B4 to A4; then hill shading lit from the north-west with contour lines every 200 m. Bottom row: snow-and-ice index, red = snow or ice became rock, rubble (or cloud), for the same pairs; then height, green low to white high.
- `CODE_4.png`, only for some codes: a sharper camera, central 3 km: before, after, brightness difference, snow-and-ice difference.
- Colours: snow and ice are cyan to white-blue, rock and rubble brown, grey or dark, plants bright green, cloud white to pinkish, shadow black, mid-grey = no data. Regular grey diagonal stripes are a camera fault. A label "none" means no picture was available.

## An event needs
(a) a **fresh scar** (a sharply bounded new bare or differently coloured patch on steep ground), or
(b) a **coherent new deposit running downhill**: a tongue, fan or lobe, darker or different in colour from the ground under it, that starts below steep ground and follows the slope (check hill shading and height), sharp-edged, and seen in at least one after picture but in no before picture.
- A patch lying on old rubble is **not** refused for that alone. Repeats at the same place count, if something new is visible.
- One clear after picture is enough when the shape is right; snow may bury the deposit in later ones. Staying visible in two or more raises the certainty.

## Not an event
Seasonal snow melting back (many patches at once, following height); the snow line on glaciers rising; cloud and cloud shadow (soft edges, off the terrain, in one picture only); terrain shadow changing with season; slow moving debris bands along a glacier; lakes and rivers; camera stripes; plant growth.

## Your answer for each code
- `verdict`: `event`, `none` or `cannot`. Use `cannot` when cloud, shadow, snow cover, missing pictures or stripes hide so much of the ground in the circle that a 0.1 km² collapse could have been missed and you see none. Never write `none` for ground you could not see.
- `p`: 0 to 100, how likely an event of 0.1 km² or more is. `event` means p of 50 or more; `none` means p under 50. For `cannot` leave p empty.
- `dist_km`, `dir`: distance and compass direction (N, NE, ...) of the **top** of the event from the centre (0 if at the centre). Empty if none.
- `size_km2`: rough size of the footprint. Empty if none.
- `why`: at most 15 words.

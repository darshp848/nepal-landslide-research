> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Reading rule, parts B and C (fixed before any of these pictures was seen)

You read the history of steep mountain slopes in satellite pictures. For each code: did one or more **new rock or ice collapses** (rock avalanche, rock slide, ice or rock-ice avalanche, glacier detachment) with a footprint (scar + path + deposit) of **0.1 km² or more** happen **during the years shown**, with the **top within 2 km of the centre** (outer dotted circle)? Some codes hold some, others none; the share is not told. Work only from the pictures. Do not guess the place or the true years.

## Pictures for each code
- `CODE_00.png`: hill shading (light from north-west, lines every 200 m), height, last autumn picture.
- `CODE_01.png`, `_02.png`, ... the years in order (Y01, Y02, ...). Window 4.8 km, north up, white bar 1 km, dotted circles 0.5 km and 2 km, magenta ticks point to the centre.
  - Six years to a sheet, one year to a column. Rows:
    1. **barest look**: put together from ALL usable pictures of the year; each spot shows its barest clear moment. Rubble that lay on snow or ice even for a few weeks shows here, though the single pictures below may miss it. It is a patchwork: speckle, stripes, blotches of cloud edge or shadow are artefacts.
    2. **newly bare**: red = barer than in the year before (snow or ice became rock or rubble at some time of the year), blue = the other way. Broad red along snow lines and rock edges is a year with little snow; one compact red tongue or fan running downhill is what to look for.
    3. to 6. the clearest single picture of Mar-May, Jun-Aug, Sep-Oct, Nov-Dec.
  - Start with rows 1 and 2, then check the shape in the single pictures of that year and the next. An event may show in rows 1 and 2 only; then judge by shape: sharp, compact, starting under steep ground, running downhill, not there in row 1 of the years before.
- `CODE_S1.png`, `_S2.png` (only for some codes): a sharper camera for the last ten years, one year to a column: spring, autumn, brightness change of the autumn pictures (red = darker), snow-and-ice change (red = snow or ice became rock, rubble or cloud).
- `part` = partly cloudy picture; `none` = no picture. Mid-grey = no data; regular diagonal grey stripes = camera fault.
- Colours: snow and ice cyan to white-blue; rock and rubble brown, grey or dark; plants green; cloud white to pinkish; shadow black.

## An event needs
(a) a **fresh scar** (sharply bounded new bare or differently coloured patch on steep ground) or (b) a **coherent new deposit running downhill** (tongue, fan or lobe that starts below steep ground and follows the slope), present in at least one picture and absent in the clear pictures before it.
- A patch on old rubble or on a debris-covered glacier is **not** refused for that alone; repeats at the same place count, each one, if something new is visible.
- What already lies there in the first pictures is not an event (mention it in `why`).

## Not an event
Seasonal snow; snow avalanches (white or cyan cones); snow lines rising; cloud and its shadow; terrain shadow (long and black in autumn and winter, the same place each year); slow debris bands, glacier surges, bare ice coming out as a glacier thins; lakes; river changes on flat ground; stripes; plants; a colour jump of the whole picture.

## Your answer
**File 1, one row for each code:** `code,verdict,p2km,p500m,bad_years,why`
- `p2km`: 0-100, how likely at least one such event with its top within 2 km is. `p500m`: the same within 0.5 km.
- `verdict`: `event` (p2km 50 or more), `none` (under 50), `cannot` (cloud, shadow, snow, missing pictures hide so much that you could have missed one in more than half of the years, and you see none; leave p empty).
- `bad_years`: labels of years in which you could not judge the ground in the 2 km circle, separated by spaces (years without a picture included). Never treat them as quiet.
- `why`: at most 25 words, in double quotes.

**File 2, one row for each event you see with p of 30 or more:** `code,last_without,first_with,dist_km,dir,size_km2,p,what`
- `last_without`, `first_with`: labels of the last clear year without it and the first with it (may be the same year). `dist_km`, `dir`: distance and compass direction of its top from the centre. `size_km2`: rough footprint. `what`: at most 15 words, in double quotes.

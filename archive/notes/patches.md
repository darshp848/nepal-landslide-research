> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# patches.csv

698 patches: 233 flagged (one per unit that passes on 72–96 day pairs; 195 survive any year left out) and 465 matched quiet ones. One unit has only one quiet patch, because the earlier matched list held only one for it. Rows and `patch_id` are in random order, so the number gives nothing away.

## The two checks

- **Every patch centre lies inside or within 150 m of its own unit:** yes, all 698. 692 are inside; the farthest is 38 m outside.
- **No quiet patch lies within 300 m of a flagged pixel:** no. 134 of 465 do (114 near a pixel flagged over all years, 20 more near one flagged in only one period). They are kept and marked `yes` in `too_close`. Without them, 124 units keep two quiet patches, 83 keep one and 26 keep none.

The gap is measured edge to edge, to any pixel flagged downhill by any detector in any radar look, also in neighbouring units.

## Position error

**Usually within about 70 m, at worst about 150 m** (my estimate). One pixel is about 98 m east–west by 111 m north–south.

- The one-pixel frame shifts and each frame's own part-of-a-pixel offset are included. Offsets measured between the frames' height grids agree with their labels to about 0.1 pixel.
- Whole-pixel alignment of the radar pairs leaves up to half a pixel, about 50 m.
- For frame 121D_06267 (138 patches) the evidence for the last one-pixel shift was weak, so an east–west error of one pixel is possible there.

## Before you show them to someone

- Draw `outline_wkt`, not only the centre. 110 patches have several parts (`MULTIPOLYGON`), and 45 centres fall outside their own outline.
- Hide `kind`, `matched_to_unit_id`, `survives_any_year_left_out` and `too_close`: all four give the answer away.
- Shape can also hint: quiet patches were built compact, flagged ones follow the find. The same circle around every centre avoids that.
- Some quiet patches share ground, because one quiet unit can serve several flagged ones (134 overlap another quiet patch).

`facing_deg` is the downhill direction, clockwise from north. Slope and facing come from the smoothed 100 m heights. `ice_free` describes the whole unit. "Flagged" never means about to fall.

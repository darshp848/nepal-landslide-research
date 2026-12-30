> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# hardnew: the changed version on the six hard cases

**Five of the six came out as expected. The jump did not: it was called MOVED at once, but measured 69 cm instead of 75, 6 cm short where 5 is allowed.** False MOVED: 4 pictures in 2 cases (gap 1, snowstart 3), all on day 4, before anything had moved.

| Case | Expected | What happened | Met? |
|---|---|---|---|
| creep1 (1 cm a day) | MOVED on most clear days after 6 cm in total | 8 of 9 clear days; first call at 6.3 cm | yes |
| creep5 (5 cm a day) | same | 10 of 10 clear days; first call at 6.7 cm | yes |
| jump (75 cm) | MOVED, and measured within 5 cm | MOVED on 5 of 5 clear days, from the 2nd usable picture; **measured 69.0 cm** (67.1 to 71.8), 8 of 22 readings within 5 cm | MOVED yes, **size NO** |
| gap (20 cm in 12 blind days) | MOVED within two clear days | on the 1st clear day (day 19; day 18 had 1 usable picture); measured 20.5 cm | yes |
| knock (130 px) | works again within 5 days | STILL in the first picture after the knock (day 6), 54 STILL, no MOVED after it | yes |
| snowstart (2 snowy days) | works again within 5 days | first correct STILL 65 hours (2.7 days) after the snow | yes |

**Every false MOVED** (days from 0)

| Case | Day, hour | Zone reported | Shift claimed |
|---|---|---|---|
| gap | 4, 15:00 | 27 | 3.2 cm |
| snowstart | 4, 14:00 | 12 | 2.8 cm |
| snowstart | 4, 15:00 | 4 (12 also listed) | 3.7 cm |
| snowstart | 4, 16:00 | 27 | 2.9 cm |

In three more pictures the message itself was right, but the list also held one zone off the moving block: creep1 day 13, 08:00, zone 11; creep5 day 6, 10:00, zone 2; jump day 11, 11:00, zone 23.

**How counted** (`hardnew_rules.txt`, written before any result): usable = at most half hidden; clear day = at least 3 usable pictures of 11; MOVED counts if a zone truly on the block is listed; zones only partly on the block are not counted as false. If one usable picture is enough for a clear day, creep5 is 10 of 13 and creep1 stays 8 of 9: still most.

**Limits:** one scene per case, so luck plays a large part. All four zones on the block read about 69 cm in the jump, so it is not one bad zone; the cause was not looked for. These are simulated scenes from the simulator the program was tuned on. No single hard case is a pass mark.

**Run:** commit 64e44fd4…, i = 10 to 15; seeds of creep1 and snowstart as you gave them. Code, settings and marks unchanged (checksums agree).

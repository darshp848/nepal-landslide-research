> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Original version, six hard cases

**Five of the six came out as expected. The 75 cm jump was called MOVED, but measured as 69.0 cm, 6.0 cm short; 5 cm was allowed.** One scene each at 3 km, run unchanged. None of these is a pass mark.

| Case | Expected | What happened | Met? |
|---|---|---|---|
| creep1 | MOVED on most clear days after 6 cm | right zone MOVED on 8 of 9 clear days; 15.2 cm measured on the last day, 14.5 true | **yes** |
| creep5 | the same | right zone MOVED on 10 of 10 clear days; 72.1 cm measured on the last day, 72.5 true | **yes** |
| jump | MOVED, and 75 cm measured within 5 cm | MOVED in 19 pictures, first on day 9 at 13:00; middle of 22 measurements 69.0 cm (67.1 to 71.8) | MOVED **yes**, size **no** |
| gap | 20 cm MOVED within two clear days | MOVED in 8 pictures on day 19, the first clear day; 19.6 cm measured that day | **yes** |
| knock | works again within 5 days | knocked day 6, 13:00; verdicts the next day in 10 of 11 pictures | **yes** |
| snowstart | works again within 5 days | snow on days 0 and 1; first verdict day 4, but false MOVED came with it | **yes** |

## Every false MOVED (7 pictures)
| Case | When | False zones | Why false |
|---|---|---|---|
| creep1 | day 13, 8:00 | 11 (2.9 cm) | block had moved; this zone is off the block |
| creep5 | day 6, 10:00 | 2 (3.5 cm) | block had moved; this zone is off the block |
| jump | day 11, 11:00 | 23 (3.0 cm) | block had moved; this zone is off the block |
| gap | day 4, 15:00 | 27 (3.2 cm) | nothing had moved yet |
| snowstart | day 4, 14:00 | 12 (2.8 cm) | nothing had moved yet |
| snowstart | day 4, 15:00 | 4 (3.7 cm), 12 (2.8 cm) | nothing had moved yet |
| snowstart | day 4, 16:00 | 4 (3.7 cm), 27 (2.9 cm) | nothing had moved yet |

## How it was counted
- Days and zones count from 0. A clear day has at least 3 of 11 pictures not more than half hidden. This is my reading, since `PASS_MARKS.md` does not define it here. "Works again" means a STILL or MOVED verdict.
- **The jump's size:** a likely cause is the distance map. It gives the block 8.6 to 8.8 cm a pixel, while the test moved it at 9.3. In pixels the shift was measured as 7.95 against 8.06 true. The result is still "no" as written.
- **Creep 1, day 16:** MOVED was said, but for no zone that lies mostly on the block, so it does not count as right.
- Seeds matched for creep1 (496139174) and snowstart (291794630). `scenarios.py` is the same in both versions, so the results can be compared.

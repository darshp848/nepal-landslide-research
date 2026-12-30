> Update. A [later real-file test](../../notes/slopewatch_real.md) changes the original status below.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status, 24 December 2026

Research prototype. **The movement step has never read a real NISAR file.** It must not be used for safety.

## Pass marks
Written down and committed before the first result ([PASSMARKS.md](PASSMARKS.md), changes listed there).

| No. | Mark | Result | |
|---|---|---|---|
| W1 | First urgent pass 28 August 2026 | 28 August 2026 | passed |
| W2 | No urgent pass 28 September to 25 October | none in 13 passes | passed |
| W3 | Median urgent delay 9.8 h, within 0.5 h | 9.86 h over 352 files | passed |
| W4 | 30 October to 21 December: 20 of 22 passes urgent | 20 of 22 (not: 12 December track 026, 14 December track 048) | passed |
| M1 | Planted 50 cm, range direction: at least 90 % found | 456 of 500 = 91.2 % (95 % range 88.4 to 93.4) | passed, narrowly |
| M2 | Planted 50 cm, along track: at least 90 % found | 454 of 500 = 90.8 % (87.9 to 93.0) | passed, narrowly |
| M3 | Nothing moved: at most 5 % flagged | 7 of 1,000 = 0.7 % (0.3 to 1.4) | passed |
| T1 | Fake token nowhere, and sent to NASA and ASF only | 15 tests, including hostile servers | passed |

- **M1 and M2 are close calls.** The first version failed both on development files (79 % and 68 %). It was then improved on development files; the final 500 were new and run once. The true rate could lie just under 90 %.
- **Files:** the earlier note counted 176 urgent files. That is level 2 alone, whose median is 9.80 h. This tool counts levels 0 to 2, which gives 352. The list itself had not changed.
- NASA's guide says urgent files are removed after 30 days. On 24 December those from August were still listed.

## Without a mark (made-up files, 300 trials each)
| Case | Result |
|---|---|
| 30 cm shift | 76 % found |
| 20 cm shift | 28 % found |
| 50 cm, noise twice as strong | 54 % found; most of the rest refused or too uncertain to flag |
| 50 cm, listed area three times noisier than its surroundings | 21 % found, 70 % refused |
| Nothing moved, the same two noisy cases | 0.3 % and 2.0 % flagged |
| **50 cm, matching window 400 m wide** | **85 % found, below the 90 % of the mark** |
| 50 cm, window 400 m but the file wrongly says 240 m | 84 % found, reading about 6 cm too low |

The 240 m window in the marks was my choice. From the specification I calculate about 310 m across the track for 40 MHz images, so real files probably lie between the two.

## What rests on what
**Run here**
- Counting over the real public list: 1,972 files, no unread name. Both corridors' reports were written from it.
- 67 automatic tests, and the trials above. Results: `results/watch_marks.json`, `results/passes.csv`, `results/measure_marks.json`.
- One skeptical review by a second agent. It found ten faults, among them zeros read as movement, a way for a hostile server's text to print the token, and false "overdue" notes. All ten were fixed and have tests; the review was not repeated.

**Calculated:** due dates (last image plus 12 days, not NASA's plan); how much of a downhill motion each viewing direction sees.

**Reported by a source**
- File layout: JPL D-105010 Rev C, 8 November 2024. ASF names a Revision D, but its page links Rev C, so I could not compare them.
- Delivery times and 30-day removal: NISAR Data User Guide (ASF). Offset delays, "plus means away from the satellite", 0 of 5,574 alerts: `docs/notes/nisar.md`.

**Guessed**
- Noise in the made-up files. Real errors have more wild values: ordinary slopes read 40 cm or more in about 0.9 % of real pairs (`docs/notes/nisar.md`). **The 0.7 % false flags here say nothing about real ground.**
- The limits for "late" (96 h, 240 h, 24 h) and for flags (20 cm, 1.25 times the error).

## Designed, not proven
- Reading a real GOFF file, and downloading one with a real token. Tried only on made-up files and a fake server.
- The sign of motion along the flight line. The page gives its size only.

## Missing
- A first real file: compare its layout, window sizes and gaps with the made-up one, and repeat the scar reading of `docs/notes/nisar.md` (about +60 cm, 26 July to 19 August).
- A terrain model. Without `slope` and `downhill_azimuth` from the user, the tool cannot say whether a slope is hidden from the satellite.
- Glacier and snow masks, Sentinel-1, and any sending of messages: a person must open the page.
- The outline of the example area is a rough box around ground that has already fallen, not a survey.
- One area is one reading. If only part of it moves, the reading is too small.

## Reuse
Written for this folder. It uses numpy, h5py (both BSD) and pyproj (MIT). No satellite image and no paper is stored.

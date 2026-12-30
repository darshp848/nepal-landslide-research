> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks, written before the first result

Committed on 24 December 2026 before any count over the box and before any trial on a made-up file.
Known beforehand: the expected answers (they are in the task), the file name rules, and the metadata of one single file read to learn the format.
Settings that decide the outcome are in `settings.toml`, committed together with this page. Any later change is listed at the bottom.

## Definitions used for the counts
- **Box:** 84 to 86.5 E, 27.5 to 29 N. A file counts if NASA's catalogue says it touches the box.
- **Image of a file:** the newest image in it. For products made from two images that is the second one.
- **Pass:** one track on one UTC day, taken from the level 1 and level 2 files, urgent and normal together.
- **Urgent pass:** a pass with at least one level 1 or 2 file marked `_UR_` whose newest image is from that pass.
- **Delay:** catalogue insert time minus the end of the newest image. The median is over all urgent files, levels 0 to 2.
- "To 21 December" includes images of 21 December. Files published later than the count of 24 December are listed apart.

## Marks
| No. | Mark | Pass if |
|---|---|---|
| W1 | First urgent pass | 28 August 2026 |
| W2 | Urgent passes from 28 September to 25 October 2026 | none |
| W3 | Median urgent delay, images to 21 December | 9.8 h, within 0.5 h (9.3 to 10.3) |
| W4 | Passes 30 October to 21 December that are also urgent | 20 of 22, both numbers exact |
| M1 | Made-up files, 50 cm shift planted in the range direction | at least 90 % of 500 trials found |
| M2 | The same, planted in the along-track direction | at least 90 % of 500 trials found |
| M3 | Made-up files, nothing moved | at most 5 % of 1,000 trials flagged, in either direction |
| T1 | Fake token | in no output, log or written file; never sent to a host outside NASA and ASF, nor over plain http |

**Found** means both: the flag "moved" is raised, and the true 50 cm lies within the stated error of the reading.
A trial in which the tool refuses to measure counts as not found. In M3 a file is flagged if either direction is.

## Made-up files
Layout after the public specification JPL D-105010 Rev C (8 November 2024). Grid of 80 m cells. Every trial draws anew:
area of 0.15 to 1.0 km2 with random shape and place; noise per cell 12 cm plus noise that is alike over about 500 m, 8 cm, both times a factor drawn from 0.5 to 1.5;
a slow tilt of up to 1 m over the scene; 3 % wild values of up to 10 m; 10 % of cells empty, in patches; the shift smeared over 3 x 3 cells as a matching window does.
These noise sizes are my choice, guided by the 13 cm scatter seen on the August scar (`docs/notes/nisar.md`). They are not fitted to real files.
Seeds: development 0 to 99,999; the final run uses seeds from 1,000,000 and is run once with the settings then committed.

## Also reported, without a mark
Noise twice as strong; noise three times stronger inside the listed area than around it (breaks the method's assumption); shifts of 20 and 30 cm.

## Changes after this page was first committed
All made on 24 December 2026, on development seeds only, before the final run. No mark was changed.

First development run: 79 of 100 (M1) and 68 of 100 (M2) found, so both would have failed. Causes and changes:
1. Smearing at the edge made 50 cm read as 43 cm, and the error ignored it. The tool now reads the half of the area least touched, corrects for the rest and counts half of that correction as error.
2. An area rougher than its surroundings got too small an error. The error now grows with the area's own roughness.
3. `flag_times_error` from 1.5 to 1.25: more real shifts flagged, more false flags possible.
4. `min_valid_fraction` from 0.5 to 0.3: fewer refusals; the report says how much of the area was readable.

After the skeptical review, still before the final run:

5. The width of the matching window is read from the file; `smear_m = 240` is only the fallback. The made-up files state their width. They smear 240 m in layer 2 (as the 3 cells above), half of it in layer 1 and twice in layer 3.
   **M1 and M2 therefore hold only if real files state the width truly and smear like a plain box.** Two unmarked runs with a 400 m window, stated rightly and wrongly, show what happens otherwise.
6. Exact zeros count as gaps. No flag is raised if the coarsest window size contradicts the reading.
7. New setting `pair_late_hours = 240`; a missing urgent file alone is no longer called overdue. This does not touch W1 to W4.

Development used seeds 0 to 100,059, sixty more than planned. In the last development rounds 82 to 94 % of single batches of 100 to 500 trials were found, about 92 to 93 % taken together, so M1 and M2 were expected to pass narrowly.

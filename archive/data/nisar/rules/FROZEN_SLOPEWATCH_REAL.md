> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# slopewatch on real files: marks fixed before the first run (24 December 2026)

Question: does the `slopewatch` tool (branch `build/slopewatch`, commit 2e94bb8), which has only ever read made-up files, read real NISAR displacement files, and does it agree with our earlier measurement?

Files: the five displacement files (GOFF) of track 098 used before, normal processing, X05026: 8-20 June, 20 June-2 July, 2-14 July, 14-26 July, 26 July-19 August 2026. A crop of about 30 x 30 km around the scar is saved with the same layout, names, units and attributes; nothing is changed in the numbers.

Settings and outline: exactly as committed (`settings.toml`, area `scar_2026`, a rough box). No change after seeing a result.

Known beforehand: the earlier readings of the same files with another outline and other code (+53, +64, +69 cm in the three window sizes; +60.6 +- 11.8 cm after the baseline fit; earlier pairs within about 7 cm). So this tests the tool, not the slope.

Marks
- R1 layout: all five files are read without an "expected layout" message.
- R2 the last pair: range direction flagged as moved, sign positive, and 60.6 cm inside the stated reading and error.
- R3 the four earlier pairs: none flagged in the range direction.

A refusal in the last pair fails R2; a refusal in an earlier pair is reported and counts neither way in R3. The along-track direction is reported without a mark. The crop can change nothing in the result, because the tool looks no further than 11.5 km from the area.

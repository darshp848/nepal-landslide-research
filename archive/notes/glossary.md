> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Glossary (most used first)

1. **Collapse**: a big piece of mountain suddenly breaks off and falls.
2. **Rock-ice avalanche**: broken rock and ice racing downhill. This happened at Langtang.
3. **Rock avalanche**: a huge, fast fall of rock that travels far.
4. **Rockfall**: single stones or small blocks dropping.
5. **Ice avalanche**: mostly glacier ice breaking off.
6. **Landslide**: any rock or soil moving downhill, fast or slow.
7. **Debris flow**: water, mud and boulders rushing down a channel, like wet concrete.
8. **GLOF**: a mountain lake bursts and floods the valley. Langtang was **not** this.
9. **Precursor**: a sign before the event. Useful only if safe slopes rarely show it.
10. **Detection**: noticing it has happened, like a smoke alarm.
11. **Forecast**: saying it will happen before it does.
12. **Lead time**: minutes between the warning and the danger arriving.
13. **False alarm**: the alarm rings but nothing happens.
14. **False-alarm rate**: how often that happens. Ask "per year? per sensor?"
15. **Susceptibility**: which places are prone. Says nothing about when.
16. **Hazard**: how likely a damaging event is, at a place, over a period.
17. **Risk**: hazard plus who and what is in the way.
18. **Seismometer (station)**: an instrument that records ground shaking.
19. **Geophone**: a small, cheap shaking sensor, often put beside a river.
20. **Infrasound**: sound too deep to hear. Big collapses make it.
21. **InSAR**: compares two satellite radar pictures to see how far the ground moved.
22. **NISAR**: a US-Indian radar satellite. Its longer waves cope better with fast change.
23. **Sentinel-1**: a European radar satellite with free data.
24. **Coherence**: how alike two radar pictures are (0 to 1). Low means they cannot be compared.
25. **Line of sight**: radar sees only movement towards or away from the satellite.
26. **Unwrapping**: radar measures movement like a clock hand. Unwrapping counts the full turns.
27. **Pixel offsets**: how far features shifted between two pictures. Rough, but handles big moves.
28. **Scar**: the bare patch where the mass broke off.
29. **Mm3**: million cubic metres. 100 Mm3 is a cube about 460 m on each side.
30. **Permafrost**: ground frozen all year. Its ice can glue rock together.
31. **Attribution study**: asks how much human-caused warming changed a weather event.
32. **Simulation (model)**: a computer's pretend version of events. Its results depend on its assumptions.
33. **Preprint**: a paper not yet checked by other experts. **Peer reviewed**: checked.
34. **95% interval, "14 to 62"**: the likely range of the true value. Wide means few cases.
35. **Control slope**: a similar slope that did not fall, for comparison.
36. **Cell broadcast**: an alert sent to every phone near a mast at once.
37. **GNSS**: GPS and similar systems. A fixed receiver can track millimetres of slow ground movement.
38. **Iridium**: satellites that pass short messages from almost anywhere.
39. **Latency**: the delay between sending and arriving.
40. **Corner reflector**: a metal corner that bounces radar straight back, making a clear dot in the picture.
41. **Transponder**: a powered box that answers the radar. Smaller than a corner reflector.
42. **Tasking**: ordering a satellite to take a particular picture.
43. **On-board processing**: the satellite analyses its own data before sending.
44. **Direct-to-device**: an ordinary phone or sensor talking straight to a satellite.
45. **Geostationary satellite**: one that circles at Earth's speed of rotation, so it stays at one spot in the sky, like a lamp fixed on a far wall.
46. **Elevation (sky angle)**: how high above level ground you must look to see something; 0° is the horizon, 90° is straight up.
47. **Urgent response (NISAR)**: a fast lane that sends and processes radar data sooner than usual.
48. **Massif**: a block of mountain with several peaks.
49. **UTC**: the world's reference clock. Nepal is 5 hours 45 minutes ahead.
50. **Rule frozen first**: the pass mark was written down before looking at results, so it could not be bent to fit.
51. **Blind scan**: searching a whole area without being told where the answer is.
52. **LiCSAR**: a free, automatic service that turns Sentinel-1 pictures into ready-made movement maps.
53. **Catch rate**: the share of real events an alarm notices.
54. **Mean rank 0.51**: each case placed between 0 (lowest) and 1 (highest) among ordinary times; 0.50 means nothing unusual.
55. **Stack**: adding many radar movement pictures together so noise cancels and steady motion shows.
56. **Learned scanner**: a program that learns from examples what a moving slope looks like.
57. **Planted signal**: a fake movement added to real data, to see whether the method finds it.
58. **Tremor**: a small shaking of the ground.
59. **Listing end date**: the closing date written in a station's public record; not proof the instrument stops then.
60. **Creep**: very slow downhill movement of a slope or ice, often centimetres a year.
61. **Debris flow**: a fast slurry of water, mud and boulders running down a channel, like wet concrete.
62. **Channel sensor**: an instrument in or beside a stream bed that notices the flood itself, by water height or shaking.
63. **Threshold**: the level that, once passed, sets off an alarm.
64. **False alarm rate**: how often the alarm rings when nothing dangerous is happening, for example per year.
65. **Median**: the middle value; half are above it and half below.
66. **Plus or minus**: how far the true value could reasonably be from the stated one; "60 plus or minus 12" means about 48 to 72.
67. **Radar image pair**: two radar pictures of the same ground on different dates, compared to see what moved.
68. **Matched slopes**: other slopes picked to resemble the one studied, used as a fair comparison.
69. **Boosted trees**: a learning program that adds up many small yes-or-no rules, each fixing earlier mistakes.
70. **Tilted orbit**: a satellite path at an angle to the equator that does not pass over the poles.
71. **Crevasse**: a deep crack in a glacier.
72. **Excess topography**: the rock that sticks up above an imagined slope of a chosen steepness, like the part of a sandpile too steep to stay.
73. **Inner gorge**: the steep narrow lower part of a valley, cut by the river.
74. **Base rate**: how often something happens at all, before any test; it decides how many watched slopes are false calls.
75. **Pooled**: results from several areas added into one number, which can hide that one area did most of the work.
76. **Process chain (cascade)**: one hazard setting off the next, such as a rockfall becoming a debris flow and then a flood.
77. **Run-out**: how far the moving material travels.
78. **Open access**: an article anyone may read without paying.
79. **Supplementary table**: extra data published alongside an article.
80. **Speed-up**: a stretch of time when a slope moves clearly faster than it usually does.
81. **Site-year**: one place watched for one year; ten slopes watched for two years make 20.
82. **Record (of a slope)**: the measurements of how one slope moved over time.
83. **Usual speed (baseline)**: the normal pace a slope is compared with; if it is nearly zero, a tiny change can look large.
84. **Outline smoothing**: averaging glacier edges over many years, so one year's line is partly coloured by later years.
85. **Phase bias (fading signal)**: a small false movement that appears when many short-interval radar pictures are chained, partly from changing moisture and plants.
86. **Slope unit**: one hillside piece, bounded by ridges and gullies, treated as a single item.
87. **Tangent angle**: a way of writing "how many times faster than steady creep"; 45 degrees is the steady speed, 80 degrees about 6 times it.
88. **Check dam**: a low wall built across a torrent to slow it.
89. **Trip wire**: a wire across a channel; the alarm sounds when the flow breaks it.
90. **Tuning**: adjusting an alarm's settings on past events at one place.
91. **Pull request, merged**: a proposed change to the program code; merged means it has been accepted.

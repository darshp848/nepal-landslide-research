> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# FREEZE 1 - requirements, scoring, and how inputs will be derived
Written before any holding, flight, link or cluster result was computed. (Sources had been read; the
open Swiss GNSS files had been downloaded but no noise statistic had been looked at.)

## A. Pass marks, copied from TASK.md, not changed
Worth building (ALL of):
 W1 5 units dropped, half of them lost in the first month: slope moving 5 cm/day found within 24 h in >= 90 % of runs
 W2 at most 1 false "slope is moving" per cluster and year
 W3 at least one holding method has a safety factor of 2 at 35 degrees on two of the four surfaces, within the mass limit
Drop (ANY of): under 60 % found; more than 5 false calls a year; no holding method at 35 degrees.
Otherwise: undecided.

## B. Readings of the pass marks (choices made here, before results)
 B1 "Half lost" with 5 units: 2 or 3 units lost, equal chance (mean 2.5), chosen at random, all by day 30. "Lost" = no usable
    position (did not stick, smashed, silent). PRIMARY.
    Sensitivity (reported, not used for the verdict): each unit lost independently with chance 0.5.
 B2 After day 30 the justified failure rates go on. The slope starts to move at a random time from day 31 to day 365. PRIMARY.
    Sensitivity: the slope starts within days 31 to 60.
 B3 "Found" = the cluster says "slope is moving" within 24.0 h after onset. A call standing within 24 h before the onset
    does not count as found.
 B4 False calls are counted over the whole first year, on a slope that does not move, with single sliders, snow creep,
    storms and reference faults present. Calls less than 7 days apart count once.
 B5 The mass limit for W3 is the 2.0 kg aim for the whole slope unit, holding device included; the holding device may take <= 0.9 kg.
 B6 "One holding method on two surfaces": strictly the SAME method on two surfaces. A unit made in two versions
    (a different foot per surface) is reported too, but as the looser reading. The strict reading decides W3.
 B7 Glacier ice as a surface under the units is reported as a separate scenario, not in W2.

## C. Holding score
 Design load = component of unit weight along the slope + gust 40 m/s on the unit + push of a creeping 1.0 m snowpack
 of 300 kg/m3 (rock, loose rock, ice). In snow the unit sits in the pack; load = weight + gust only, and the movement of the pack is judged separately.
 Safety factor (SF) = LOW estimate of holding force / design load. Also reported: SF without the snowpack.
 Pass: SF >= 2. A pass resting on a guess is labelled so. "No good answer" = no method with SF >= 2 on that surface,
 or the method holds but the ground it holds to moves by itself (snow).

## D. Unit and relay requirements
 Slope unit: aim <= 2.0 kg, <= 400 US dollars (parts, one-off). Runs 180 days from October without sun at -25 C mean battery temperature.
 One position every 3 h; tilt every 10 min; vibration by trigger only. Position noise judged from open data.
 Radio to a relay 1 to 4 km away with >= 20 dB margin.
 Relay: runs 7 days without sun at -20 C, then refills in <= 5 clear winter days. Carries two reference GNSS antennas.
 Links compared: Starlink Mini, satellite standing still near 83-90 E, Iridium from high ground, mobile network
 (OneWeb noted since it was approved in Nepal in September 2026).
 Loads: L1 a few bytes = 5 units x 8 x 50 B a day; L2 = L1 + one 200 kB photo an hour; L3 = L1 + 5 units x 3 channels x 100 Hz x 24 bit, packed 2:1.

## E. How inputs are derived (before the cluster simulation)
 E1 GNSS noise by day: daily solutions of PermaSense stations on the Matterhorn ridge (steep rock) and Dirruhorn, 2012-2022,
    data.permasense.ch. Residual = position minus the median of the 15 days around it (day itself left out). Noise = 1.4826 x MAD;
    outliers = residual over 5 x noise; common part = correlation of residuals between stations.
 E2 Shorter sessions: scaled with the published open-sky ratio of detectable shift against session length
    (Akpinar 2024: 22.8 mm at 3 h, 11.7 at 6 h, 4.8 at 12 h), then with the ratio of satellite geometry (HDOP) behind the real Langtang
    terrain to flat ground.
 E3 Single jumps: days on which one station moves > 5 cm more than its own recent speed and no other station near does, per station and year.
    A unit that is only set down gets 3 x that rate (guess).
 E4 All other rates carry a tag: measured / reported / guess.
 E5 Threshold tuning: only on tuning seeds; rule: the lowest shift threshold from {15,20,25,30,35,40,50} mm with <= 0.5 false calls
    per cluster-year at 5 units. Then one run on fresh test seeds decides.

## F. Report also if it hurts
 If W1 depends on the readings B1 or B2, say so in the first paragraph. Report the number of units, or the re-drops, that would reach 90 %.

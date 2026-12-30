> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# valleyhead protocol, fixed before the sealed part was opened

**Pass marks** are those of TASK.md, unchanged: supported = at least 80 % of sealed collapses of 1 million m3 or more caught, alarm within 90 s of the first shaking, at most 12 false alarms per station and year, at least 10 events from at least 6 places. Drop = under 50 % caught or more than 52 false alarms. Else undecided.

**Usual noise:** median loudness (1-5 Hz, vertical) over the 30 days before, sampled as four half-hours on days 4, 12, 20, 28 back. Rerun with days 34, 42, 50, 58 back.
**Rule a** (as at Sedongpu): at least 40 times the usual noise for 90 % of 60 s. The loudest setting on the grid that still reached all three large tuning collapses somewhere.
**Rule b** (chosen; carries the verdict): 30 times for 60 s, plus: no jump sharper than 6; 30 times louder than the last half hour; still at least 0.3 of the peak at the end; loudest at least 10 s after it became loud; middle loudness at least 50; 5-15 Hz over 1-5 Hz between 10^-0.9 and 10^-0.4.
**Rule c:** a+a, or b+b, on two stations 1 to 10 km apart within 30 s.
**Learned model** (penalised logistic regression, left-out places): at the same false-alarm rate it caught at most 2 of the 3 large tuning collapses, rule b 3 (b was tuned on those three, so the comparison favours b). Not used.
Settings for b were searched over about 8,000 combinations on three large collapses: expect it to do worse on new places.

**Which station counts:** the nearest within 20 km with a healthy record; velocity sensors before strong-motion ones.
**Healthy:** noise and day median above 10^-9.4 m/s (below that a real vertical sensor cannot be; the channel is dead), at least 80 % of the 13 minutes around the event present. Missing, gappy and dead records are counted apart. Files of the Washington network before 2002 hold triggered pieces only: apart.
**First shaking:** from the loudest second within -60..+240 s of the listed time walk back to the last 3 s below twice the local noise.
**Caught:** first alarm between 10 min before the first shaking and 90 s after it. A good record with no visible shaking counts as missed.
**Quiet time:** 60 or more days per station, 20 dates drawn by hash, five per season, three days each. Alarms counted against healthy hours. Known collapses in these days are left in and named if found.
**Causes:** order and tests in evaluate.py. Volcanic tremor is its own cause.
**Unbroken months:** AK.PIN, AV.ILW June to August 2016, AV.RED June to August 2010 (sealed), UW.RCM June to August 2012 (tuning). The worst month is reported.
**Image-dated collapses** (Saint Elias, 1984-2019 inventory): every day of each date window at the nearest station within 20 km with files. An alarm counts as a candidate if no listed earthquake fits. Compared with what chance gives from the same station's quiet days. Volume = area x 2.5 m (guess). Reported apart, never mixed into the verdict.
**Size:** log10 V = 2.681 + 0.043 log10(peak) + 0.447 log10(km) + 1.193 log10(duration), fitted on the tuning part; scatter there a factor of 9.
**Odds beforehand (guess, from a simulation with weak assumptions):** supported 9 %, drop 35 %, undecided 56 %; too few events or places 7 %.
**Two-station verdict and rule a verdict** are reported beside, not instead of, rule b.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R06. Does a check on internal scatter remove the false "yes" readings of R05?

Found after R05's main result had been read, so it needs other slopes. In the 17 drawn windows, dropping readings whose cells scatter by more than 30 cm (1.48 x median absolute
deviation of the counted cells) kept 95.6 % of readings and cut the 40 cm readings from 0.52 to 0.03 % downslope and from 0.37 to 0.03 % upslope. The scar's last reading passes
(scatter 13 cm); four of its earlier readings of 20 cm or more would mostly fail (scatter 16, 40, 61, 37 cm).

**Test on slopes not used for that finding:** the 240 random neighbours in each event window with offset products (Chamar tracks 048, 098, 149; Lete tracks 026, 149). Seen so far for them: only the
counts of 20 cm readings printed by `watch_rates.py`, without the check. Langtang's neighbours are shown apart, because the reading was designed there.
Rule: a reading counts only if its scatter is at most 30 cm. No other value is tried.
**The check is confirmed if** it keeps at least 90 % of the measured readings and the share reading 40 cm or more downslope is at most 0.1 % and at most a fifth of the share without it.
If fewer than 10 readings of 40 cm (either sign) exist without the check, the test is too weak and that is said.
Limits known now: same region (Nepal), overlapping seasons, Chamar and Lete tracks 149 cover the same frame.

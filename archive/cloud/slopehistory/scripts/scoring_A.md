> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Scoring, part A (fixed before any picture was seen)

1. Two readers, each blind to the other. Every reader answers `event` / `none` / `cannot` and a probability p.
2. **Joint call.** Both judged: `event` if the mean of the two p is 50 or more, else `none`. One judged, one `cannot`: `event` if the judging reader's p is 70 or more, else `cannot`. Both `cannot`: `cannot`.
3. **Found** = joint call `event` on a code that holds a listed event. The denominator is all 40 drawn events; events that could not be judged count as **not found**. The share among judged ones is given as a side result.
4. **False** = joint call `event` on an empty interval. The denominator is the empty intervals that were **judged** (cannot-judge intervals are not counted as quiet). The share of all 40 is given as a side result. The mark is applied to the judged denominator.
5. Large = listed footprint of 0.5 km² or more.
6. Marks from TASK.md, unchanged. Pass: found >= 60 %, large found >= 70 %, false <= 10 %. Fail: found < 45 % or false > 20 %. Else in between: go on, part B is called exploratory.
7. Side results: each reader alone; agreement (share of codes with the same verdict, and Cohen's kappa); size classes 0.1-0.25, 0.25-0.5, 0.5+; gap between last picture without and first with the event (<= 60 days or more); Wilson 95 % intervals. Reported distance of the top from the centre, for found events (the listed point lies at the centre).
8. The survey may miss events, so a "false" call may be real. It counts as false all the same.

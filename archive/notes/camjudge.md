> Update. The original version was subsequently tested too. See [the comparison](camorig.md).

> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# camjudge: the changed slope camera on 8 unseen made-up scenes

## Answer

**The changed version fails one mark.** At 3 km it found 16 of 19 shifts of 5 cm (84 %), and 90 % is needed. It passes everything else.

**The original version was not run, so I cannot say what the fixes made better or worse.** One run takes 17 minutes and two fit side by side; the changed version was ready at 17:22. The original needs another 68 minutes and 48 were left, so I dropped it, as you had said.

| Mark | Changed, 2 km | Changed, 3 km | Passed? | Original |
|---|---|---|---|---|
| M1: 5 cm shifts found within 24 h, at least 90 % | 17 of 18 (94 %) | **16 of 19 (84 %)** | 2 km yes, **3 km NO** | not run |
| M2: false MOVED episodes, at most 1 in each run | 0, 0, 0, 0 | 0, 1, 1, 1 | yes | not run |
| M3: more than half hidden, called CANNOT SEE, at least 95 % | 554 of 554 | 581 of 581 | yes | not run |
| M4: scatter of still zones at 2 km, at most 5 cm | 0.67 cm, worst zone 0.95 | (1.42, worst 1.68) | yes | not run |

No mark, but worth knowing: with blind days counted as misses, 18 of 20 shifts are found at 2 km and 16 of 20 at 3 km. Clear pictures wrongly called blind: 67 of 648 (10.3 %) at 2 km and 23 of 581 (4.0 %) at 3 km.

## Every false episode

| Scene | Distance | Day (first = 0) | Zone | Pictures | Largest shift claimed |
|---|---|---|---|---|---|
| j2_3 | 3 km | 10 | 15 | 1 | 3.3 cm |
| j2_5 | 3 km | 12 | 1 | 2 | 3.9 cm |
| j2_7 | 3 km | 20 | 23 | 3 | 3.1 cm |

## Every missed shift that counts

| Scene | Distance | Day | Usable pictures after the shift | What it said |
|---|---|---|---|---|
| j2_2 | 2 km | 12 | 3 | STILL twice, then blind |
| j2_3 | 3 km | 12 | 4 | STILL four times, then blind |
| j2_5 | 3 km | 16 | 3 | STILL three times, otherwise blind |
| j2_7 | 3 km | 16 | 3 | STILL three times, then blind |

All four had only 3 or 4 usable pictures in the 24 hours; 3 is the least that counts. A likely reason, not tested: the program takes the middle value of the last 24 hours, so a few pictures after the shift are outvoted by those from before it.

## What the fixes changed

This cannot be judged without the original on the same scenes. The software's own folder holds an earlier judging on **other** scenes, counted in an older way: 18 of 18 shifts found at 3 km, false episodes 0, 2, 1, 2 there (a fail), and 28 of 1,103 clear pictures called blind. Set beside that, the changed version finds fewer shifts at 3 km and calls more clear pictures blind (90 of 1,229), but has fewer false alarms. Different scenes alone could explain some or all of this: 59 of the 90 come from two scenes, j2_0 and j2_2.

**Warning:** these are simulated scenes from the same simulator the program was tuned on. They say nothing certain about a real slope.

## How it was run

- Recipe of `scripts/judge2.sh`, commit 64e44fd4…, without `daily18`. Seeds of scenes 0 and 1 are 231425060 and 169661653, as you gave them.
- 30 days, 8 pictures a burst, one thread per run. Scored with the changed version's `scripts/score.py`.
- No code, setting or mark was changed; checksums before and after agree.
- Dropped for lack of time: the original version, the six hard cases, the three air cases.

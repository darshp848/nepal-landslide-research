> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Can "the river gauges went quiet" be used as a flood alarm?

**Answer: not as a siren. As a message to a person on duty: undecided.** Silence is common on ordinary days, and only one flood silenced two neighbouring gauges. The pass marks need ten.

Numbers are **measured** here unless marked *reported*, *calculated* or *guessed*.

## Ordinary days

40 judged US river stretches (two gauges each, 6 to 59 km apart), October 2023 to October 2026, 105 river-years.

| Rule | False alarms per river and year | 95 % by river | 95 % by week |
|---|---|---|---|
| a: one gauge silent | 53 | 37 to 73 | 43 to 64 |
| b: two, in downstream order | 10.2 | 6.0 to 15.8 | 6.9 to 13.7 |
| c: as b, others still reporting | 7.2 | 2.9 to 13.3 | 4.8 to 9.9 |
| d: as c, river was rising | 0.27 | 0.03 to 0.70 | 0.09 to 0.50 |

- **Marks:** b and c miss the siren mark (2). They are under the duty mark (12), but the river intervals cross it.
- **Uneven:** the middle river has 2.3 rule-c alarms a year, the worst 90. Two rivers give 428 of the 757.
- **Season (rule c):** highest in spring (9.1), lowest in winter (4.7).
- **Cause (rule c):** network 44 %, storm 10 %, possible maintenance 17 %, unknown 30 %, frost none. Power cuts cannot be told.
- **The gauge was seldom dead.** In 163 of 175 lookups the "lost" reading reached a second archive within hours. Delivery had failed or was late.

![False alarms](../cloud/silence/fig1_false_alarms.png)

## Real floods

20 storms chosen beforehand, 17 with data.

- About 1,880 gauges rose 1 m or more; 38 then fell silent for six hours or longer.
- **One river lost two neighbours:** the Blanco, Texas, 2015. All four rules would have rung: rule a 45 minutes before the second gauge went, b to d 165 minutes before the crest at the next gauge. Arrival times there are reconstructed. One of one means 3 to 100 %.
- 275 other flooded stretches lost fewer than two neighbours: not misses.

![Floods](../cloud/silence/fig2_floods.png)

**The Bhotekoshi itself** (*calculated from reported times*): rule b rings at 09:10 if the border gauge last reported at 08:30. That is after the telephone call, ten minutes before the third station went. If it last reported at 08:40, rule b never rings: the front was faster than 15 m/s. Rule d would probably have stayed quiet, since no rise was *reported* at the border.

## Reporting interval (*calculated*)

| Report every | Rule c, per river and year | Water to alarm, mean | Left for a town 20 km on, at 5 / 15 m/s |
|---|---|---|---|
| 1 min | 14 to 115 | 12 min | 55 / 11 min |
| 5 min | 12 to 40 | 18 min | 49 / 5 min |
| 10 min | 10 to 27 | 25 min | 42 / −3 min |
| 60 min | 7 to 9 | 100 min | −33 / −78 min |

![Interval](../cloud/silence/fig3_interval.png)

## Who should be told?

Only a person on duty, by rule c, told to call upstream at once. First send each reading by a second route. The ground-shake sensor still comes first.

## Does it carry to Nepal?

Not far. These gauges are well kept and mostly report hourly by satellite. Nepal's report every ten minutes, with probably worse links and power (*guessed*): expect more false alarms. A debris front kills gauges more often than rain floods do, so silence may mean more. Only Nepal's own arrival log can settle it.

## Earlier work

- Trip wires: a broken wire is the alarm (10.3390/s8042436; review 10.1016/j.earscirev.2019.102981).
- Bhutan, 2023: the wave destroyed the lake sensors and no siren sounded (10.1016/j.ijdrr.2026.106211).
- A public monitor for this valley flags gauges silent for six hours, with no false-alarm rate (github.com/groxburgh/nepal-flood-gauge-monitor).
- I found no earlier false-alarm count. All DOIs resolve.

## Limits

- **Source:** NOAA MADIS stamps each report's arrival and is not filled in later. Holes of about 130 days mean each river was watched 2.6 years, not 3.
- **Refusals:** the Iowa archive (too many requests) and Open-Meteo (daily limit) limited me; I stopped there. Maria, Florence and Llano are missing.
- **Frozen twice:** the archive halved its gauges in mid-2024, so I redrew the list before counting any judged river. Rules and marks did not change.

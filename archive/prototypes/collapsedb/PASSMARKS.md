> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks, written before the first result

Written 24 December 2026, before any record was built or any finder was run. What had been seen by then: the
source tables themselves (their columns, sizes and some rows). Changes after this commit are listed at the bottom.

| # | Mark | How it is counted |
|---|---|---|
| 1 | Every record passes the checks and every value has a source | `python3 cdb.py check` on the published file: 0 refused, 0 values without a source. The checker itself must refuse each of a set of deliberately broken records, for the right reason |
| 2a | Of 50 planted doubles at least 95 % are found (48 of 50) | see below |
| 2b | At most 2 % of true pairs of different events are wrongly joined | see below, counted on the *hard* pairs |
| 3 | Reading out and in again changes nothing | records -> CSV -> records and records -> GeoJSON -> records are byte for byte the same file |
| 4 | Of 30 random records compared by hand with their source, at most 1 has a mistake | drawn with seed 20261224 from the published file; compared with the *downloaded original*, not with our extract. Every record is reported. A mistake is any value that the source does not support. A fault in the source itself is reported but is not our mistake |
| 5 | Three questions, one command each | how many collapses per year at places that failed before; which had a station within 20 km; which were found only in images. The command must print the number and what the number leaves out |

## The test of the doubles finder (marks 2a and 2b)

- **Two halves.** Records are split by place (0.5 degree squares, by hash) into a tuning half and a test half. Limits in
  `settings.json` may be changed while looking at the tuning half only. The test half is run once, with the limits frozen.
- **Planted doubles (2a).** 50 records are drawn from the test half (seed 20261224). Each copy gets: both dates moved by the
  same whole number of days, uniform from -10 to +10; the place moved by 0 to 5 km (uniform) in a random direction; volume and
  area multiplied by a factor between 1/1.5 and 1.5; the name removed; another source name. Found means: the finder
  joins the copy with its own original. A copy joined with something else only is not found.
- **True pairs of different events (2b).** Pairs inside one source list, where the makers of that list entered two events.
  The easy ones (another continent, another decade) would make any finder look good, so the mark is counted on the **hard
  pairs**: at most 25 km and at most 365 days apart. The share for all pairs is reported beside it and does not count.
  The finder may not use the fact that both come from the same list.
- Two collapses at one place within a few days cannot be told from one collapse with a wrong date. Such pairs stay in the count.

## What is a collapse here

Rock, ice, snow with ice, or debris that broke off a slope and fell. Left out and counted: lahars, outburst floods without a
collapse in the list, iceberg calving, mine and dam failures, flume experiments, submarine slides, snow-only avalanches,
prehistoric events. A slope that moves but has not fallen is never entered.

## Changes after the first commit
- Before the test half was run: the finder got a clock rule (two times known to the second must agree on the clock within
  2 minutes, whatever the day) and tighter size limits, both chosen on the tuning half. The test keeps the clock time of a planted
  double, because it moves dates by whole days as written above; so this rule helps the finder in mark 2b and costs nothing in 2a.
- Known before the test half was run: on the tuning half no setting met both 2a and 2b. With 50 of 50 planted doubles found, 3.2 % of
  the hard pairs were wrongly joined; at 2.6 % only 37 to 47 of 50 were found. The marks were not changed.
- After the first look at the answer to question 1: "same place" was one flat kilometre and lumped neighbouring slopes together
  (Saint Elias: 160 events at places with more than one; the survey's authors, who judged by hand, say 122). It is now the position
  errors of the two records, at least 150 m each, which is the accuracy those authors used; that gives 118. No pass mark depends on it.

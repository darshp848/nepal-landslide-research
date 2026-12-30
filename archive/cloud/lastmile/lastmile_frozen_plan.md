> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Frozen plan, written before the options were compared

**Question.** Between the alarm and people reaching safety, which step lost the most lives, and which single change would have saved most?
Research, not a warning system.

**Pass marks (from TASK.md, unchanged).** *Useful:* at least 60 % of the deaths can be placed in steps (a) to (d) with a source, and one change ranks first in at least 80 % of model draws. *Not decided:* anything less.

**Denominator.** 4,027 (official, 3 Dec 2026). Recovered bodies are never added. The later official total of 4,627 (20 Dec, includes about 600 still being processed) is only mentioned.

**How deaths are placed (mark 1).** The strictest useful reading decides:
- A death counts as placed if a source gives the place *and* the arrival time there is known against the first public message (09:15), so that it falls in one step or in the pair (a)/(b): the water came before a message could be used.
- Counted: Rasuwa residents by municipality (district office, 6 Dec) except Naukunda; foreigners recorded missing in Rasuwa (NDRRMA via BBC, 27 Aug).
- Not counted in the deciding figure: people from other districts (their place is not published for the final toll) and Nuwakot residents (steps b, c and d cannot be told apart without survivor records). Two looser figures that add them are reported, but do not decide.
- Home municipality is not always where a person was swept away. This is a stated weakness, not corrected.

**What (a) means.** Even an alarm at 1 minute leaves less time than getting ready plus walking. (b) enough time at 1 minute, not at 38. (c) time left after the real message, but not reached or not understood. (d) reached, but did not or could not move in time. (e) no place known.

**Model.** `lastmile_model.py`, 4,000 draws, 1,500 simulated people per zone and group, seed 20261224, same people for every option. Each option is one change to the real day; everything else stays as it was. So cell broadcast, sirens and better wording still go out at 38 minutes. Pairs with the 1-minute alarm are a second table and do not enter the ranking.

**Mark 2.** Share of draws in which the best option ranks first. Ties within 0.1 percentage point count for neither.

**Deciding input.** The input with the largest rank correlation with (best option minus runner-up), and the share of first ranks in its lowest and highest thirds.

**Side checks, not deciding.** (S1) Arrival at Betrawati and Trishuli about two hours, as the UNU brief says. (S2) Survivors warned: the model is compared with the 54.2 % in the government survey, without tuning.

**Known before freezing.** I had read the press, official reports and studies listed in the CSV files, and expected the early alarm to do well because most deaths appear to be upstream of Betrawati. No option had been computed.

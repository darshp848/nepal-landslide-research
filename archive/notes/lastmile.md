> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Which step between the alarm and safety lost the most lives?

*Research, not a warning system. Rasuwa flood, 26 August 2026. [M] measured by others, [P] official or press report, [C] computed here, [A] assumed.*

## Answer

**The largest loss is most likely at the alarm step: most people who died were probably hit before, or within minutes of, the first official message. But a faster alarm alone would have saved few of them.** In the model, an alarm at 1 minute instead of 38 avoids about 8 % of the deaths (90 % range 4–13 %) if police loudspeakers and calls also start early, and about 4 % (2–9 %) if only the text does [C]. The rest depends on reaching people, being believed and time to move. All six changes together avoid 39 % (27–53 %) [C].

So the project worked on a step that is needed but far from enough.

**Verdict by the unchanged pass marks: not decided.**

| Mark | Needed | Found |
|---|---|---|
| Deaths placed in a step, with a source | 60 % | 48 % (1,941 of 4,027) [C] |
| One change ranks first | 80 % of draws | 79.0 %, alarm at 1 minute [C] |

The second is a near miss: 80.1 % without my frozen tie rule, 78–81 % with other random seeds. The first would reach 63–66 % with people from other districts shared out like the September list, and 82–84 % with Nuwakot residents too, but no source fixes their step.

## Where people died

Water against warning *(original reference outside this export)*

- 938 of the 1,451 bodies were found in Gorkha and below, carried by the river [P].
- The September missing list names 3,513 people in Rasuwa, 1,708 in Nuwakot and 636 foreigners, and nobody under Dhading or below [P].

**This contradicts part of the starting idea.** Places with hours to spare appear to have lost few people. Heavy losses were where the water took 6 to about 45 minutes.

## The loss by step

| Step | Model, 90 % range [C] |
|---|---|
| (a) No alarm could have come in time | 9–45 % |
| (b) Sent too late | 47–78 % |
| (c) Did not arrive | 1–12 % |
| (d) Arrived, people did not or could not move | 1–8 % |
| (e) Place unknown | 2 % |

(a) and (b) together are 80–96 %. "Not understood" sits in (d), because the model cannot separate it. The record itself leaves 52 % unplaced.

One dispute matters. The UNU brief puts the flood at Betrawati after about two hours; I used the gauge there, silent after 09:20, 43 minutes in [P]. With two hours, (a) and (b) fall to 61–69 % and the phone tree leads, first in only 48 % of draws [C].

## Which change saves most

![Deaths avoided by option](../cloud/lastmile/fig2_options.png)

- **Alarm at 1 minute, text and voice:** 7.5 % (4–13). **Text only:** 3.8 % (2–9); then the phone tree ranks first in 61 % of draws and the alarm in 33 %. (Checked after the comparison.)
- **School-and-village phone tree:** 4.9 % (2–10); first in 19 % of draws.
- **Drills** 2.2 %, **cell broadcast** 1.2 %, **sirens** 0.6 %, **local language with a place** 0.2 %. All still start at 38 minutes.
- **Best pair:** early alarm with cell broadcast, 17 % (10–29).

**The input that decides the ranking** is the share of people who act on a text: the alarm ranks first in 68 % of draws in its lowest third, 90 % in its highest. In Nepal, 21 % said they would very likely act on such a text, and 46 % very unlikely ([Budimir 2020](https://doi.org/10.5194/gc-3-49-2020)) [M].

As a check, the model says 60 % (47–72) got some warning, early or late [C]; the government survey found 54.2 % [M]. Of warned Rasuwa households, 79 % had under 15 minutes [M].

## Evidence against

- **Warned, yet lost.** At Dhunge and Betrawati police used loudspeakers; survivors say they heard but did not expect such a flood [P]. In Germany in 2021, of those warned, 85 % did not expect severe flooding and 46 % did not know what to do ([Thieken 2023](https://doi.org/10.5194/nhess-23-973-2023)) [M].
- **Late, yet saved.** After phone calls, a Trishuli school moved 900 or more pupils in about ten minutes [P].
- **Little warning, few lost.** The Budhi Gandaki flood of 11 October swept away about 45 houses; five people were reported missing [P].

## What would settle it

1. **Where each person was last seen**, for the 3,915 declared dead. The public list gives only home ward. Held by the disaster authority (NDRRMA) and the two district offices.
2. **Household survey records:** warning time, route and response. National Planning Commission.
3. **Text delivery times by mast.** Nepal Telecom and Ncell.
4. **Staff lists by shift.** Hydropower companies.
5. **The Betrawati gauge record.** Hydrology department.

## Limits

- Home is not always where someone was swept away; Khalde's arrival time is assumed [A].
- Many inputs are assumed, as marked.
- Only the UNU brief was read in full. All 24 DOIs lead to the named work.
- The model was hashed at 06:55:42 UTC on 24 December 2026, before any option was compared.
- The official total is now 4,627 [P].

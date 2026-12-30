> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Cross-field search, track `papers`: when is an alarm worth raising?

23 Dec 2026. Details: `notes/crossfield_papers.csv`. All DOIs verified in Scite.

## Bottlenecks
- **B1.** Events are so rare that nearly every flag is false. When is a flag still worth acting on?
- **B2.** How many false alarms do people accept before they stop responding?
- **B3.** How should a cheap first alert and a costly second one be set and tested together?

## Ranked finds

| # | Field | Paper | What we would take |
|---|---|---|---|
| 1 | Medicine | Vickers 2008, decision curves | Score a detector by net benefit against watching everything and nothing |
| 2 | Humanitarian finance | Coughlan de Perez 2016 | Agree for each action how often acting in vain is acceptable; state the chance of exceeding it |
| 3 | Drought programmes | Guimarães Nobre 2024 | Two alerts in a row, both thresholds searched together |
| 4 | Control rooms | Manzey 2014 | Send evidence that can be checked fast; few alarms were then ignored, even when most were false |
| 5 | Process plants | Lin 2018 | Formulas for the false alarms saved and time lost by "m of the last n" rules |
| 6 | Tornado warnings | Simmons & Sutter 2009 (abstract only) | False alarms cost lives: 12-29 % more deaths per standard deviation |

**Evidence on "crying wolf" is mixed.** A 2019 survey of 4162 people found that real local false-alarm ratios did not predict sheltering. Nurses
answered more slowly after many useless alarms in a 2015 study (10.1002/jhm.2331), but not in a larger 2017 one (10.1001/jamapediatrics.2016.5123).

## Tried: number 1, with parts of 2 and 5
Exploratory, not a registered test; uses only counts printed in papers. Script: `code/papers/xfield.py`.

- **Net benefit.** Meena's scan leaves 101 moving zones, one the true source: a flag is right 1 % of the time. Watching all 101 pays only if a missed
  collapse is at least 100 times worse than a wasted watch. That suits pointing a sensor, not moving a village.
- **Second stage.** Being right half the time takes evidence 100 times likelier at a failing slope than elsewhere.
- **Persistence fails here.** Motion in at least 3 of 5 image pairs keeps 97 zones. Requiring 4 of 5 keeps 64 **and drops the true source**.
- **A real alarm record.** Sedongpu 2022: 3 of 12 threshold crossings were false (25 %, 95 % interval 5-57 %). The chance that the true share exceeds
  50 % is about 5 %. That system detects flows already moving; it does not predict.

**Limits.** One event, in a frame chosen because it failed, so real odds are worse than 1 in 101. The 50 % tolerance came from Uganda Red Cross
staff for cheap actions; they dropped evacuation because about a quarter would not accept doing it in vain. Nepal's tolerance is unknown.

## Already used on landslides, so not new
- Two-phase alarms with false-alarm costs at Preonzo (Sättele 2015, 10.1007/s10346-015-0605-2).
- A model of residents who learn to ignore warnings, with assumed costs (Uchida 2012, 10.1016/j.ejor.2011.10.050).
- Two scripted stages in the `forecast` track's package.
- Net benefit curves and in-vain tolerances: no landslide or radar use found in three short searches, which proves little.

## Methods Shugar and Jacquemart borrowed
- Image matching, with roots in fluid mechanics, through glacier-velocity tools (Van Wyk de Vries 2022).
- Waveform clustering and template matching (Tracy Arm 2026).
- Self-supervised clustering, code on GitLab (Kang 2026).
- A vegetation index as a ratio to the surrounding slope (Mud Creek 2021): a control worth copying.

## Fields with nothing to adopt
- **Intensive care:** a 2015 review (10.1002/jhm.2520) calls the fixes unproven.
- **Computer security:** no open, useful paper found.
- **Sepsis alerts, two-stage genetic screens:** relevant but closed.

## Next
1. `forecast`: report net benefit beside warning probability; search both thresholds together with whole sites held out.
2. `nisar`: do not rank zones by persistence alone.
3. For people: ask Nepal's disaster and hydrology offices what share of false watches and evacuations they would accept.

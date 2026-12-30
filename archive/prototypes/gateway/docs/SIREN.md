> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# The siren contact

The box closes a contact. The siren has its own battery and is not part of this design. **No link to the outside is needed.**

## The owner's rule (`siren_rule` in the settings)

| Rule | Closes when | Good | Bad |
|---|---|---|---|
| `one_station` | any one head station says FLOW | earliest | every false alarm of one station rings. The best record found, Sedongpu, had 2 false alarms and 1 earthquake beside 9 confirmed collapses |
| `two_stations` (default) | two different head stations say FLOW within 120 s | still seconds to minutes | useless if one station is broken |
| `station_and_river` | a head station and a river unit say FLOW within 1 h, in any order | fewest false alarms | waits for the flood to reach the first river unit |
| `off` | never by this rule | | |

Separate switch `siren_river_group` (default yes): the river units' own group alarm closes it as well.
Both time windows are **guesses** until the distances are known. A rule that could never ring with the units listed is refused at the start.

## What cannot ring it

- A frame with a wrong signature, a broken frame, a drill.
- A frame heard before, also after a power cut: the box notes each frame in flash **before** it rings.
- A frame that the box missed and that is played back later. **After a pause with missed messages the box waits for a second vote of the same unit** that says it lasts exactly as much longer as time has passed. That costs about 5 s, only then. The message to the outside goes out at once in any case.
- To make such pauses short, the box asks a unit in doubt "are you there?". Its answer carries a number of now, so every earlier recording is old. This takes some seconds after a restart.

**Still open:** somebody who records two votes in a row while the box cannot hear them, and plays them back with the right pause before the unit has answered, can ring it. In the simulator this worked now and then (see STATUS.md). Only a question with a random number, answered by the unit, would stop that. This needs a change in the radio format of the units.

## It stops

- 10 minutes after the last alarm message.
- With the button on the box. It holds for the units that were speaking when it was pressed, while they go on, for one hour at most, also over a power cut. **A unit that joins later rings again:** that is news.
- After a power cut a siren that was ringing goes on, unless its time is over. **If the clock was lost as well it stays quiet**, because the alarm may be days old; a unit that still votes starts it again within seconds. If the flood has destroyed all units by then, it does not ring again.
- After a restart with a lost clock, votes from before no longer count for a rule that needs two.

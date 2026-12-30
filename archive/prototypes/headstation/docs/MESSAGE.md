> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Messages of the head station

The radio frame is version 1 of [`sensornode/docs/message.md`](../../sensornode/docs/message.md), 28 bytes, written and signed by the river unit's own functions. **Nothing in the frame was moved.** One free bit got a meaning:

| Where | Bit | Meaning | What an old reader does |
|---|---|---|---|
| VOTE, byte 9, evidence | 20 (hexadecimal) | The head station's collapse rule is met | Skips it and still reads "shaking" |

The station has no radar: flag 4 ("radar good") is never set, and distance and rise say "none". Gateways therefore show "sensor B missing" all the time, which is true.

## Place in the group

Same network number and key as the river units, **unit 7 for the first head station, 8 for the second**. River units count votes only from units 1 to 3, so a head station can never push their river vote; but they relay its frames and wake up on them.

| Moment | Frame | River unit (unchanged) | Gateway (unchanged) |
|---|---|---|---|
| Every 10 min | HEALTH | relays | sign of life |
| Collapse rule met | VOTE "flow", evidence shake + 20, at once, every 5 s for 10 min, then once a minute until 10 min after it was last met | wakes: radar and receiver on, 20 min of watch. **No siren** | see below |
| With it | STATE "watch" | nothing | `FLOW` if no second station is alive (`single_alone`), otherwise `WATCH` |
| Two stations agree | STATE "alarm" | **takes the alarm over: siren contact closes** | `FLOW` |
| Over | VOTE "none", three times | - | `OK` |

All of these were run against the unchanged code of pull request 1 in `firmware/test/test_hs.c`.

**One head station alone closes no siren contact.** It tells the gateway, and the owner's rule there decides (see `BUILD_gateway.md`, point 4).

## Two stations

Settings in `pair`; 1 to 10 km apart.

1. The station whose rule is met votes at once. It never waits for the other.
2. The other, if it was shaken for 15 of 20 s in the past 2 min but did not call it a collapse, answers "suspect" with its own onset.
3. **They agree** if one says collapse, the other says collapse or suspect, and the two onsets are at most 15 s apart. Shaking crosses 10 km in about 3 to 5 s; the rest is for a slow, unequal start.
4. The first to know sends STATE "alarm" and closes its own contact.

| The other one | Result |
|---|---|
| is well and felt nothing | "watch, single": the site line says `WATCH`, so a person or the river units must confirm |
| has been silent for 35 min | "watch, single_alone": the site line says `FLOW`, because nobody is left to agree |
| talks, but its geophone is broken or it is still learning | as if it were silent: "single_alone", `FLOW` |
| falls silent during the event | For up to 35 min it still counts as alive, so the first stays at `WATCH`. **Weak point:** a station destroyed by the collapse itself looks like this |

If the first alarm was a small fall, the next episode starts a new vote with a new onset, so the pair can still agree on the real one.

**What a second station helps against:** a fault, a herd, a machine or a small rockfall beside one of them. **What it does not help against:** earthquakes, which shake both.

## Needed from others, not changed here

- **Gateway:** show the new bit by name; treat silence of unit 7 or 8 right after its own VOTE as serious; allow the rule "one head station" for the local siren only if the owner wants it.
- **Gateway:** a WATCH from a river unit can replace "single_alone" in `sn_gate`, and the site line of the head station then falls from `FLOW` to `WATCH`. The gateway should keep a reason for each unit.
- **`sn_hal.h`:** a place to read and write 336-byte blocks in flash (`hs_store_t` in `hs_node.h`).
- **`sn_link`:** steps back up to a second each time the channel is busy. The head station works around it for the first message of an alarm; a "first in line" mark in the queue would be cleaner.
- **Alarm software:** entries for `n1-u7` and `n1-u8`, as head stations with their distance to the slopes, not as river points.

## Trial mode

`trial.listen_only` in `settings.json`: votes and states carry the drill flag, no siren contact closes anywhere, and two head stations in the same mode still agree with each other. For the building and railway tests.

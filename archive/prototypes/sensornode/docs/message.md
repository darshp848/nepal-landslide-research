> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Messages

Three formats, from the inside out:

1. **Radio frame**: between units and gateway. 28 bytes.
2. **Site line**: from the gateway to the alarm software, in the format that the alarm session defined ([`valleyalarm/docs/sensor_message.md`](../../valleyalarm/docs/sensor_message.md), version 1, read at commit `ac5671f`).
3. **Detailed line**: from the gateway to a log or an engineer, with everything the unit knows.

Real output of the simulated gateway: [`sample_sites.jsonl`](sample_sites.jsonl) and [`sample_messages.jsonl`](sample_messages.jsonl). Key of both files: `EXAMPLE-LINE-KEY`.

## What the requested fields are called

| Asked for | Site line | Detailed line |
|---|---|---|
| Site id | `site`, such as `n1-u2` (network 1, unit 2) | `site` |
| Time | `t` | `time` |
| State | `state` | `state` (whole group), `unit_state`, `vote` |
| Signal level | `level`: shaking divided by background | `signal_um_s` in um/s, `rise_m` |
| Battery | `batt` in V | `battery_mv` |
| Health | `health`, bits | `health` in words, `faults` |
| Signature | `sig` | `sig` |

## No shared clock

No unit knows the time of day. Every radio frame says **"this began x tenths of a second ago"**, counted back from the end of the frame. A unit that passes the frame on adds the time it held it.

| Needed for speed | |
|---|---|
| Delay at 48 m/s over 1000 m | 20.8 s |
| Error allowed for a speed within 25 % | 4.2 s too short, 6.9 s too long |

| Error of this method | |
|---|---|
| Clock crystal, 100 ppm assumed, over 10 min | 0.06 s |
| Steps of 0.1 s, in each unit and relay | up to about 0.15 s |
| Finding the start of the shaking or of the rise | 1 to 2 s, the largest part |

So the clock is not the limit, and **losing satellite time changes nothing for direction and speed**. The gateway's own clock only labels the lines. If it has not been set for a day, `time_ok` turns false and health bit 8 is set.
The clock chip planned for the gateway (DS3231, 3.5 ppm from -40 to +85 C: from memory, unverified) then drifts by at most 0.3 s a day, 9 s in 30 days. That matters when the alarm software compares two gateways, or `t` with the time of an earthquake record.

## When a unit talks

| Message | When |
|---|---|
| HEALTH, the sign of life | At power-up, then **every 10 min**. Every 30 s during a watch. It says when the next one comes |
| VOTE | At once when a sensor reacts, every 5 s for 10 min, then once a minute, and at the end |
| STATE | When the unit's conclusion for the group changes, and repeated while it lasts |
| TEST | After the command "self test", twice |

A watch starts by itself after any vote and lasts 20 min, or by command for 60 min. What the sign of life costs is in [NUMBERS.md](../hardware/NUMBERS.md): own messages take 2 % of the usable charge in 30 days, and all messages of the middle unit, with relaying, 4 %.

## Why is a unit silent?

The gateway reports a unit as silent after three missed signs of life (30 min in quiet times, 100 s during a watch, 30 s during fast votes, 60 s if it is relayed) and gives a reason in `why`:

| `why` | Meaning | How it knows |
|---|---|---|
| `battery` | Switched itself off | It sent "switching off, battery empty" three times, at 3.10 V, before the charger cuts the power at 3.0 V |
| `after_shaking` | **Perhaps swept away** | It or a neighbour felt shaking less than 5 min before |
| `battery_low` | Probably the battery | It had reported less than 3.20 V |
| `sudden` | Unknown | None of these |

**These cannot be told apart from "swept away":** a cable torn by a rockfall, a lightning strike during a storm that shakes the ground, a broken antenna, theft during an event. A silent unit alone never raises an alarm.

## 1. Radio frame

LoRa, 865-868 MHz, SF9, 125 kHz, 28 bytes, 226 ms on air, or 1295 ms with the long preamble that wakes sleeping units. Little endian. "Ago" values are in 0.1 s, `FFFF` means none.

| Byte | Content |
|---|---|
| 0 | version (high half, 1), type (low half): 1 HEALTH, 2 VOTE, 3 STATE, 4 TEST, 5 COMMAND |
| 1, 2 | network, sender (1-8, gateway F0) |
| 3 | hops done (high half), hops left (low half) |
| 4-5, 6-7 | start count of the sender, message number since that start |
| 8 | flags: 1 drill, 2 geophone good, 4 radar good, 8 learning, 10 battery low, 20 geophone at its limit, 40 switching off (hexadecimal) |
| 9-23 | by type, below |
| 24-27 | first 4 bytes of SipHash-2-4 over bytes 0-23 with the network key |

| Byte | HEALTH | VOTE | STATE | TEST | COMMAND |
|---|---|---|---|---|---|
| 9 | faults | vote (top 2 bits: 0 none, 1 suspect, 2 flow), evidence (1 shake, 2 strong, 4 long, 8 rise, 10 echo lost) | state (high half: 0 normal, 1 watch, 2 alarm), reason (low half) | 1 passed | 1 ping, 2 self test, 3 drill, 4 cancel, 5 watch |
| 10 | battery, mV (10-11) | shaking began, ago (10-11) | units that say flow, bits | faults | for unit, FF all |
| 11 | | | units that suspect, bits | | |
| 12 | temperature, C | shaking, 0.1 um/s (12-13) | units alive, bits | coil, ohm (12-13) | |
| 13 | units heard, bits | | direction: 1 down, 2 up, 3 together | | |
| 14-15 | background, 0.1 um/s | background, 0.1 um/s | began, ago | swing of the coil test, 0.1 mV | |
| 16-17 | distance, cm | rise, cm, signed | front speed, 0.1 m/s | distance, cm | |
| 18-19 | hours since start | distance, cm | largest rise, cm | battery, mV | |
| 20-21 | next HEALTH within, s | lasting for, s | strongest shaking, 0.1 um/s | | |
| 22-23 | firmware version | rise began, ago | | | |

Fault bits: 1 converter, 2 geophone open, 4 shorted, 8 stuck, 10 noisy, 20 radar silent, 40 radar without good echo, 80 flash.

Example with the key `EXAMPLE-KEY-0000`: `1201020207002c010641b900d2041f00f9ff5f021200ffff`, then the signature `228f2b98`.
Unit 2 of network 1 suspects a flow: shaking for 18.5 s, 123.4 um/s against 3.1 um/s background, surface 7 cm lower than usual at 6.07 m.

**Security.** All units of a group share one key. A frame is refused if its signature is wrong or its number is not newer than the last one from that sender. The signature is only 4 bytes: somebody guessing at LoRa speed needs years on average, but a stolen unit gives away the key of its group.

## 2. Site line for the alarm software

One line for each message that arrives from a unit. Choices made here, inside their format:

| Field | Value |
|---|---|
| `state` | `FLOW` **only if the group agrees**, or if one unit is sure and no neighbour is alive. One unit alone gives `WATCH`. `FAULT` if both sensors are bad |
| `t` | Time of arrival. In the first `FLOW` line of a unit: the time at which the shaking (or else the rise) began there |
| `level`, `unit` | shaking / background, `ratio`; `null` while nothing happens |
| `interval` | a third of the silence that is normal right now: 604 s in quiet times, 10 s during fast votes |
| `health` 128 | learning after a start, or switching off |
| `health` 16 | never set: the unit has no tilt sensor |

The gateway writes no site line for a silent unit: silence is for the alarm software to judge.

**Tested:** the alarm software's own reader took all 102 lines of `sample_sites.jsonl`, and its own rule for two sites in order gave 11.9 m/s for a simulated flow of 12 m/s (`firmware/tools/check_with_valleyalarm.py`).

### To settle between the two sessions

1. **Sign of life every 60 s is suggested there, 10 min is used here.** With waking and relaying, 60 s would take about 19 % of the 30-day battery for own messages, and about the same again for each neighbour relayed. Proposal: the alarm software sends WATCH to the gateway when it raises Level 1; from then on it hears every unit every 30 s.
2. **A unit that has just changed from 604 s to 10 s and dies at once** may not count as "regular" in the alarm software (it wants five reports in a row). This is exactly the case of a very fast flow.
3. Direction, front speed and rise are only in the detailed line. A version 2 of the site line could carry them.
4. The alarm software needs a place in its network file for `n1-u1` and so on.

## 3. Detailed line

JSON, one object a line, signed with HMAC-SHA256 over all bytes before `,"sig"`. `line` counts up, a reader refuses a number it has seen. Every line has `v`, `site`, `time`, `time_ok`, `line`, `state`, `signal_um_s`, `battery_mv`, `health` (`ok`, `degraded`, `failed`, `silent`, `none`), `type`, `test`, `net`, `unit`, `sig`.
By `type` it adds the content of the radio frame in words. The type `link` is written by the gateway itself when a unit falls silent (`silent`, `silent_s`, `why`) or comes back.

`firmware/tools/read_messages.py` reads and checks both formats. It shares no code with the firmware.

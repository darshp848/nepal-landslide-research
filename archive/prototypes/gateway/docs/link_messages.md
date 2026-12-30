> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Messages between the gateway and the receiver

The same small packets go over every link. Radio frames and site lines are **unchanged**: they follow `sensornode/docs/message.md` (pull request 1) and `valleyalarm/docs/sensor_message.md` (pull request 2). Only the wrapping is new. Two programs read it: `src/gw_wire.c` and, written separately, `tools/receiver.py`.

## Packet

All numbers little endian.

| Byte | Content |
|---|---|
| 0 | `47` hexadecimal ("G") |
| 1 | version (high half, 1), kind (low half): 1 items, 2 items, please acknowledge, 3 acknowledgement, 4 part of a recording, 5 acknowledgement of a part |
| 2-3 | number of the gateway |
| 4-7 | journal: a random number given to an empty flash memory |
| 8- | content |
| last 8 | first 8 bytes of HMAC-SHA256 over everything before, with the packet key |

**Acknowledgement:** the numbers of the items that have arrived, 4 bytes each. Without numbers it only says "this link works".

## Item

| Byte | Content |
|---|---|
| 0-3 | number, unique together with gateway and journal. **0: not stored, never repeated** |
| 4 | content (high half), class (low half): 1 alarm, 2 watch, 3 notice, 4 update, 5 sign of life |
| 5 | length of the rest. An unknown content is skipped by its length |

| Content | Bytes |
|---|---|
| 1 site line, short | 36: network, unit (0 = the gateway), number (4), time (4, s since 1970), state (0 OK, 1 WATCH, 2 FLOW, 3 FAULT, 4 TEST), level in tenths (4, `FFFFFFFF` none), interval (2), battery mV (2, 0 none), health, signature (16) |
| 2 site line and radio frame | the 36 bytes, then bytes 0-23 of the radio frame. Direction, speed and rise are in there |
| 3 silence | 12: network, unit, 1 silent or 0 back, reason (0 no, 1 battery, 2 battery low, 3 after shaking, 4 sudden), silent for s (4), time (4) |
| 4 the box | 16: battery mV (2), temperature, health, hours on (2), items waiting (2), links on, links working (bits), frames refused because of an old start (2), starts (2), items given up (2) |

**The site line is not signed again.** The receiver writes the JSON from the 36 bytes; the signature inside was made over the JSON, so any mistake shows. 230 bytes become 36, which matters where a satellite costs up to a dollar per kilobyte.

## Doubles, order, loss

- An alarm goes over every link and is repeated, so **the receiver must expect doubles**. It keeps every number it has seen, on disk, before it acknowledges.
- Items may arrive out of order. The reader of the alarm software refuses a number lower than the last one of the same site; for a late item that is right, because newer news is already there.
- A number is never used for two different items. After each start the box leaves a gap of 1000.

## New for the alarm software

1. **A site called `n1-gw`:** the box itself. `FLOW` means "the owner's siren rule is met", so this site must not count as a second sensor.
2. `interval` grows to 3600 s when only a satellite is left. When the box changes to a slower link it sends every site's line again with the new interval, so that the longer pause is not taken for a dead unit.
3. Silence of a unit comes as content 3, not as a site line. The alarm software has no reader for it yet.

## Security

- Three keys: radio, lines, packets. A stolen box gives away all three of its network.
- Contents are signed, not secret.
- **The radio format has no time of day.** A frame that the box never heard can be recorded and played back. What the box does about it, and what stays open, is in [SIREN.md](SIREN.md).

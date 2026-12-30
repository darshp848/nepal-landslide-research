> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Valley sensor message, version 1

One small message from a site beside the river to the alarm computer. Research format; not a standard.
The reference reader and writer is `valleyalarm/sensor_message.py`; its tests are `tests/test_sensor_message.py`.

## When a site sends
1. **Heartbeat:** one message every `interval` seconds, always, even when nothing happens (suggested: 60 s). The heartbeat matters as
   much as the alarm: a site that stops talking just after a collapse may have been destroyed by the flow.
2. **At once** when `state` changes, then every 10 s while `state` is `FLOW`.

## Fields
UTF-8 JSON, one object, no line breaks, at most 240 bytes (fits one LoRa frame at the faster data rates; a site that must use a
slow data rate can send the same fields in a shorter coding to its gateway, and the gateway writes this JSON).

| Field | Type | Meaning |
|---|---|---|
| `v` | integer | Format version. This page is `1`. A reader must refuse versions it does not know. |
| `site` | text, 1-16 of `A-Z a-z 0-9 _ -` | Site id, the same as `code` in the network file |
| `seq` | integer 0 to 4294967295 | Goes up by 1 with each message, so lost and repeated messages show |
| `t` | text | UTC time of the measurement, `YYYY-MM-DDTHH:MM:SSZ` |
| `state` | text | `OK` nothing unusual; `WATCH` above normal, not held long enough; `FLOW` the unit's own rule says flow; `FAULT` do not trust `level`; `TEST` a drill, never counts as a flow |
| `level` | number or null | Signal level: shaking divided by the quiet level (geophone, infrasound), or metres (water level) |
| `unit` | text | `ratio` or `m` |
| `interval` | integer 1-3600 | Seconds until the next heartbeat. The alarm computer uses it to judge silence |
| `batt` | number or null | Battery, volts |
| `health` | integer 0-255 | 0 = good. Bits: 1 low battery, 2 sensor A bad, 4 sensor B bad, 8 clock not set, 16 enclosure opened or tilted, 32 storage bad, 64 restarted since last message, 128 other |
| `sig` | text | Signature: first 16 bytes of HMAC-SHA256 over the message without `sig`, as 32 hex digits. Empty text if the site has no key |

Example:

```json
{"v":1,"site":"VT1","seq":4711,"t":"2026-08-26T02:55:40Z","state":"FLOW","level":18.2,"unit":"ratio","interval":60,"batt":3.71,"health":0,"sig":""}
```

## Signature
Signed bytes: the object without `sig`, keys sorted, no spaces, UTF-8 (in Python
`json.dumps(d, sort_keys=True, separators=(",", ":"))`). One secret key per site. An unsigned or wrongly signed message must
not raise a level when the site has a key on file. Keys are never stored in this repository.

## What the reader does
- Refuses: unknown `v`, missing or extra fields, wrong types, a bad signature, `seq` that does not go up (repeat or replayed old message;
  a restart to a lower number is accepted only with health bit 64 and a newer `t`), and a time more than 120 s in the future.
- `FAULT`, or any of the bits 2, 4 (both sensors bad) or 8, means the site is alive but its level is not used.
- `TEST` counts as a heartbeat only.
- Silence: no message for 3 x `interval`. **One silent site alone never raises an alarm.** Silence counts only after a seismic
  level 1, only at a time the flow could have reached the site, and not when sites the flow cannot have reached fall silent too.

## Changing this format
Additions or changes get a new `v`. The old version stays readable for at least one release.

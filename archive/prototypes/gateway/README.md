> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Relay box

**A research prototype that exists only as a program. Nothing is built, bought or tried outside. It is not a warning system, and nobody may rely on it.**

Small units in the valley feel a collapse or see a flood and say so by radio. Radio does not leave the valley. This box stands on safe ground, hears the units, rings a siren and passes the news on.

## What it does

1. **Rings the siren without any help from outside.** The owner chooses the rule: one station, two stations (default), or a station and a river unit.
2. **Writes every alarm down before it does anything else,** so a power cut does not lose it.
3. **Sends alarms over every link at once** (mobile network, a satellite standing still in the sky, Iridium, Starlink) and repeats until somebody confirms. Signs of life take the cheapest link; recordings wait for a fast one.
4. **Notices when a unit falls silent,** asks it, and reports it.

## How well it did, in a simulated valley

| | Result |
|---|---|
| Alarms at the other end within 60 s while at least one network was up | **99.85 %** of 7,801 |
| Stored alarms lost in 1,774 power cuts, and in 27,431 runs with a cut at every single byte written | **0** |
| Sirens rung by repeated, broken or forged messages (about 600,000 sent) | **0** |
| Dead units reported within 25 minutes | **899 of 899**, slowest 17 min |

These figures come from a second run on fresh random numbers. **The first run failed three marks**; the causes were mended ([PASS_MARKS.md](docs/PASS_MARKS.md)).
How often links fail is **our assumption**, not a measurement in Nepal. So the figures show that the program does what it should when things break, not how good it would be in the valley.

## What you should know

- **Someone who knows how the box works can still ring the siren falsely** by recording two messages and playing them back at the right moment. Only a change in the units' radio format stops that.
- **An alarm that begins and ends while the box has no power is never heard.**
- **Starlink cannot run there all the time:** for a week without sun it needs about 400 kg of lead batteries. An hour a day is possible by calculation. It had no licence in Nepal when last reported (October 2026).
- With mobile and Iridium the whole box weighs about 40 kg and the parts cost about US$ 950 (calculated; partly guesses).
- **Ask the regulator first** whether a relay is allowed in this radio band at all.

## Read on

[STATUS.md](STATUS.md): what is proven and what is not · [SETUP.md](docs/SETUP.md): what to ask before switching on · [SIREN.md](docs/SIREN.md) · [LINKS.md](docs/LINKS.md) · [POWER.md](docs/POWER.md) · [link_messages.md](docs/link_messages.md)

## Try it

```
make test                                              # about a minute; needs gcc, python3, and for the last part arm-none-eabi-gcc and qemu
make judge                                             # the judged run, about 6 minutes on 4 cores
./build/gateway port/gateway.conf /tmp/flash.bin 5000  # the box as a program, and in a second window:
python3 tools/receiver.py --port 5011                  # the other end
```

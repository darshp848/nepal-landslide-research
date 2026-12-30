> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Links: what the makers publish

Read on 2026-12-24. Every value with its source and status is in [`data/links.csv`](../data/links.csv) (187 lines). **Here each link is a simulator; no modem was bought or tried and no driver is written.**

| | Mobile | Fixed satellite: Viasat IoT Nano | Iridium | Starlink Mini |
|---|---|---|---|---|
| Device looked at | Quectel EG915U-EU or SIMCom A7670E | ST 2100 | RockBLOCK 9603 (SBD) | Mini |
| Largest message | internet data | 6.4 kB out, 10 kB in; 1 MB with the newer OGx service | 340 bytes out, 270 in | internet data |
| Delivery | not found | under 15 s for 100 bytes; the service says 15-60 s | 10-30 s; minutes with a poor view | not found |
| From switching on | 8 s to answer, then registration | "a few minutes" | about 20 s | about 90 s, one user's test |
| Ready to receive | 12.5 mA at 3.8 V | 85 mA at 12 V | 40-50 mA at 5 V | 15 W idle, 25-40 W mean |
| Sending | 520-600 mA | 798 mA at 12 V | 2.8 A s a message | the same |
| Works at | -40 C (extended) | -40 C | -40 C | **-30 C** |
| Price of one | A7670E board US$ 30 (pull request 1) | not found; the similar ST 6100 US$ 585 | US$ 302 | US$ 249 |
| Air time | not found | US$ 18 a month with 10 kB, then US$ 1 a kB | US$ 17 a month, then US$ 0.08-0.20 per 50 bytes | US$ 55 a month and up |

## What follows

1. **A machine-only mobile modem (NB-IoT, LTE-M) is no use:** a Nepali news site says neither is running. Take a plain LTE modem with bands 3, 8 and 20; 2G still runs but is to end.
2. **The fixed satellite is now I-6 F1 at 83.8 E,** by a satellite database: from the valley 57 degrees up, nearly due south (own geometry). `sky.md` found such a satellite in view from all 56 sites. **That IoT Nano runs over it in Nepal was not proven: ask.** The next one, at 143.5 E, is too low.
3. **Iridium 9704, the newer model, has a cold problem:** a reseller warns that some fail near or below 0 C. So the 9603 is used here.
4. **Iridium from the river bank is hidden too often** (`sky.md`). The box must stand high. The simulator assumes a good place: 24 min in view, 3 min away, on average.
5. **Starlink:** no licence in Nepal when last reported. See [POWER.md](POWER.md).

## How the box uses them (settings can change all of it)

| | Mobile | Fixed satellite | Iridium | Starlink |
|---|---|---|---|---|
| Order of price | 1 | 3 | 4 | 2 |
| Always on | yes | yes | yes | only when needed |
| Signs of life | every 2 min | every hour | every hour | every 2 min |
| During an event | every 10 s | every minute | every minute | every 10 s |

- **Alarms:** all links at once. Repeated after 10-12 s, three times fast, then more slowly, until any link brings back an acknowledgement.
- **Watch:** the cheapest link that works; the others after 20 s. **Notices** (silent unit, low battery, drill): the same, after 60 s.
- **Signs of life:** the cheapest link that works.
- **Recordings:** only mobile or Starlink, never while an alarm waits.
- **A modem that says "ready" and delivers nothing** is found by missing acknowledgements and switched off and on.
- An hour of signs of life by satellite is about 290 bytes: some 7 kB a day, **about US$ 7 a day** on the fixed satellite plan while mobile is away.

## Smallest processor

**The same module as the river unit, RAK3172-T (STM32WLE5CC).** The core takes 12 % of its program memory and 41 % of its working memory. It already contains the LoRa radio, works at -40 C and draws 5.55 mA awake. No Linux computer: that would need 50 to 100 times the power (guess), a start of many seconds after each power cut and a file system that dislikes them.
Two drawbacks: it brings out only two serial ports, one of them for loading firmware. Three modems need a **serial expander** (for example SC16IS752, from memory), and Starlink an Ethernet chip such as the W5500 with its supply switched off when unused (130 mA).
Beside it: 1 MB or more of the 16 MB flash, and a clock chip DS3231 (3.5 ppm from -40 to 85 C, checked).

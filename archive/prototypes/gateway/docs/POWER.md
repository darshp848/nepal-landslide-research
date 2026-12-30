> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Power, mass and cost

Written by `power/power.py`. **Calculated, not measured.** Seven days without any sun at -20 C. Sources: [links.csv](../data/links.csv), [power_parts.csv](../data/power_parts.csv), read on 2026-12-24; what is a guess is marked in the script.

**The week is a bad one on purpose:** the mobile network is away all the time, its modem searches without a break, and a satellite carries the signs of life.

| Links | Mean power | Seven days | Battery (AGM lead) | Panel | Mass with box and mast | Parts |
|---|---|---|---|---|---|---|
| mobile | 0.45 W | 0.08 kWh | 1 x 22 Ah, 6 kg (needs 14 Ah) | 1 x 20 W (needs 8 W) | 37 kg | US$ 620 |
| mobile + fixed satellite | 1.51 W | 0.25 kWh | 1 x 60 Ah, 18 kg (needs 48 Ah) | 1 x 55 W (needs 28 W) | 52 kg | US$ 1370 |
| mobile + Iridium | 0.75 W | 0.13 kWh | 2 x 14 Ah, 9 kg (needs 24 Ah) | 1 x 20 W (needs 14 W) | 40 kg | US$ 950 |
| mobile + both satellites | 1.81 W | 0.30 kWh | 1 x 60 Ah, 18 kg (needs 58 Ah) | 1 x 55 W (needs 34 W) | 52 kg | US$ 1670 |
| all four, Starlink 1 h a day | 3.47 W | 0.58 kWh | 2 x 60 Ah, 36 kg (needs 112 Ah) | 1 x 95 W (needs 64 W) | 73 kg | US$ 2170 |
| mobile + Starlink always on | 40.45 W | 6.80 kWh | 22 x 60 Ah, 396 kg (needs 1302 Ah) | 4 x 190 W (needs 751 W) | 471 kg | US$ 6020 |

Prices without freight, duty, air time and work. Mast and small parts are guesses.

## Can Starlink live there?

**Not switched on all the time.** It would need about 1302 Ah of lead batteries, 396 kg, and 760 W of panels for the same bad week. That is a small power station, not a box that people carry up a slope.
**For one hour a day, yes, by calculation:** it adds 40 Wh a day. The box switches it on only when an alarm is not acknowledged within 20 s, or when no other link has worked for 90 s.
But then it is a slow reserve. It needs about 90 s to start (one user's test, not the maker's figure), so an alarm that finds only Starlink takes minutes. Its lowest rated temperature is -30 C.
And **it had no licence in Nepal** when last reported (October 2026). Plan without it.

## What eats the power

| Part | W |
|---|---|
| Radio receiver, always on | 0.020 |
| Processor, never sleeping | 0.022 |
| Solar charger's own use | 0.128 |
| Mobile modem, searching | 0.268 |
| Fixed satellite terminal ST 2100, always listening | 1.059 |
| Iridium 9603, always listening | 0.300 |
| Starlink Mini while on | 40 |

The fixed satellite terminal costs four times as much power as Iridium, because it must stay registered. Switching it off would save that, but "a few minutes" to register again breaks the 60 s mark.

## Why lead and not lithium

- Common LiFePO4 batteries may **not be charged below 0 C**. Self-heating ones need up to 65 W for the heater first; a small winter panel does not give that. The two data sheets found with a -20 C figure give 50 % and 70 % of the charge.
- One LiFePO4 maker cuts the battery off at -20 C, with 3 C tolerance: no margin.
- AGM lead gives about 65 % at -20 C (read from the maker's graph) and has no stated lower limit for charging. **It is heavy, and nearly empty it can freeze.** So 44 % of the rated charge is counted here: 0.65 cold x 0.8 old x 0.85 never emptied.
- Lithium titanate can be charged at -40 C by a seller's page and weighs less; no price was found on a page that opened. Worth asking for.
- Heights: one heated battery is rated only below 3000 m. Check every part.

## The place matters more than the panel

At the river near Syabrubesi there is no direct sun at all around 21 December by our own terrain estimate; on an open south slope a panel gives twice what is assumed here. Snow on the panel is not counted: mount it steeply.

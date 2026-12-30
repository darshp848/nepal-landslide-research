#!/usr/bin/env python3
"""Seven days without sun at -20 C for each set of links: battery, panel, mass, cost.

    python3 power/power.py > docs/POWER.md

[C] checked: in data/links.csv or data/power_parts.csv with its source, read on 2026-12-24.
[G] guess or own estimate. Everything here is CALCULATED; nothing was measured."""

DAYS = 7
V = 12.0
EUR = 1.15        # [G] US$ for one euro
CONV = 0.85       # [G] converters from 12 V to 3.3-5 V

# Always on, W at the battery
RADIO = 5.22e-3 * 3.3 / CONV      # LoRa receiver of the RAK3172, always listening [C]
CPU = 5.55e-3 * 3.3 / CONV        # STM32WLE5 awake all the time at 48 MHz, worst case [C]; sleeping would need less
SMALL = 0.010                     # flash, clock chip, serial expander, dividers [G]
CHARGER = 0.010 * 12.8            # Victron 75/10, 10 mA [C]
BASE = RADIO + CPU + SMALL + CHARGER

# The bad week: the mobile network is away the whole time, its modem searches, and a satellite carries the
# signs of life: one packet of about 290 bytes an hour.
MOBILE = 0.060 * 3.8 / CONV                                     # searching: 60 mA mean [G]; idle would be 12.5 mA [C]
NANO = 0.085 * 12 + 24 * 290 / 100 * 5 * 0.798 * 12 / 86400     # ST 2100: 85 mA receive, 798 mA transmit [C], 5 s per 100 bytes [G]
IRIDIUM = (0.050 * 5 + 24 * 3.8 * 5 / 86400) / CONV             # RockBLOCK 9603: 50 mA idle, 3.8 A s a message [C]
DISH = 40.0                                                     # Starlink Mini, upper end of 25-40 W mean [C]
DISH_H = 1.0                                                    # hours a day when only switched on for alarms [G]

SETS = [("mobile", MOBILE, "m"), ("mobile + fixed satellite", MOBILE + NANO, "mn"),
        ("mobile + Iridium", MOBILE + IRIDIUM, "mi"), ("mobile + both satellites", MOBILE + NANO + IRIDIUM, "mni"),
        ("all four, Starlink 1 h a day", MOBILE + NANO + IRIDIUM + DISH * DISH_H / 24, "mnis"),
        ("mobile + Starlink always on", MOBILE + DISH, "ms")]

# Batteries that may be charged in the cold: Victron AGM deep cycle: Ah, kg, EUR [C]
AGM = [(14, 4.4, 47.47), (22, 5.8, 67.81), (60, 18, 183), (110, 32, 339)]
COLD = 0.65       # of the rated charge at -20 C and a 20 h discharge, read from the maker's graph [C]
AGED = 0.80       # end of life [G]
KEEP = 0.85       # stop early: a nearly empty lead battery freezes at -20 C [G]
USABLE = COLD * AGED * KEEP
BLEED = 0.03 / 30 # self-discharge a day [G]
# The same with LiFePO4, for comparison
LFP_COLD = 0.50   # Victron LFP Smart at -20 C [C]

# Panels: W, kg, EUR [C]
PANEL = [(20, 1.3, 32), (55, 3.4, 62), (95, 5.4, 94), (190, 11, 139)]
SUN = 2.4         # Wh a day for each W of panel, December, valley side with 3.7 h of sun, own terrain estimate [G]; open slope: 4.8 [C]
FILL = 0.75       # charger, lead battery in the cold, dirt [G]
REFILL_DAYS = 21  # full again after so many normal days, while it goes on working [G]

COST = {"m": 30, "n": 585, "i": 302, "s": 249}  # US$: modem board [C], ST 6100 because no price of the ST 2100 was found [C], 9603 [C], Mini [C]
KG = {"m": 0.1, "n": 0.5, "i": 0.2, "s": 1.6}   # [G] except Starlink with stand and cable [C]
BOARD = 60        # US$ processor board of the river unit, clock, flash, second serial chip, relay [G]
BOX = 119 * EUR + 68.80 * EUR + 80              # steel box [C], charger [C], antennas, fuses, cable, arrestor [G]
BOX_KG = 12 + 0.5 + 2                           # box [C], charger, rest [G]
MAST, MAST_KG = 120, 15                         # US$, kg: mast, clamps, earth rod [G]


def pick(need, sizes):
    """Cheapest count of one size that is enough."""
    best = None
    for size, kg, eur in sizes:
        n = int(-(-need // size))
        if best is None or n * eur < best[0]:
            best = (n * eur, n, size, n * kg)
    return best


def main():
    print("# Power, mass and cost\n\nWritten by `power/power.py`. **Calculated, not measured.** Seven days without any sun at -20 C. "
          "Sources: [links.csv](../data/links.csv), [power_parts.csv](../data/power_parts.csv), read on 2026-12-24; what is a guess is marked in the script.\n")
    print("**The week is a bad one on purpose:** the mobile network is away all the time, its modem searches without a break, and a satellite carries the signs of life.\n")
    print("| Links | Mean power | Seven days | Battery (AGM lead) | Panel | Mass with box and mast | Parts |\n|---|---|---|---|---|---|---|")
    rows = []
    for name, extra, parts in SETS:
        w = BASE + extra
        wh = w * 24 * DAYS
        ah = wh / V / (USABLE - BLEED * DAYS)
        beur, bn, bsize, bkg = pick(ah, AGM)
        day = w * 24
        pw = (day + wh / REFILL_DAYS / 0.85) / (SUN * FILL)
        peur, pn, psize, pkg = pick(pw, PANEL)
        kg = BOX_KG + MAST_KG + bkg + pkg + sum(KG[p] for p in parts)
        usd = BOARD + BOX + MAST + (beur + peur) * EUR + sum(COST[p] for p in parts)
        rows.append((name, w, wh, ah, bn, bsize, bkg, pn, psize, kg, usd))
        print(f"| {name} | {w:.2f} W | {wh / 1000:.2f} kWh | {bn} x {bsize} Ah, {bkg:.0f} kg (needs {ah:.0f} Ah) | {pn} x {psize} W (needs {pw:.0f} W) | {kg:.0f} kg | US$ {round(usd, -1):.0f} |")
    s = rows[-1]
    print(f"""
Prices without freight, duty, air time and work. Mast and small parts are guesses.

## Can Starlink live there?

**Not switched on all the time.** It would need about {s[3]:.0f} Ah of lead batteries, {s[6]:.0f} kg, and {s[7] * s[8]} W of panels for the same bad week. That is a small power station, not a box that people carry up a slope.
**For one hour a day, yes, by calculation:** it adds {DISH * DISH_H:.0f} Wh a day. The box switches it on only when an alarm is not acknowledged within 20 s, or when no other link has worked for 90 s.
But then it is a slow reserve. It needs about 90 s to start (one user's test, not the maker's figure), so an alarm that finds only Starlink takes minutes. Its lowest rated temperature is -30 C.
And **it had no licence in Nepal** when last reported (October 2026). Plan without it.

## What eats the power

| Part | W |
|---|---|
| Radio receiver, always on | {RADIO:.3f} |
| Processor, never sleeping | {CPU:.3f} |
| Solar charger's own use | {CHARGER:.3f} |
| Mobile modem, searching | {MOBILE:.3f} |
| Fixed satellite terminal ST 2100, always listening | {NANO:.3f} |
| Iridium 9603, always listening | {IRIDIUM:.3f} |
| Starlink Mini while on | {DISH:.0f} |

The fixed satellite terminal costs four times as much power as Iridium, because it must stay registered. Switching it off would save that, but "a few minutes" to register again breaks the 60 s mark.

## Why lead and not lithium

- Common LiFePO4 batteries may **not be charged below 0 C**. Self-heating ones need up to 65 W for the heater first; a small winter panel does not give that. The two data sheets found with a -20 C figure give 50 % and 70 % of the charge.
- One LiFePO4 maker cuts the battery off at -20 C, with 3 C tolerance: no margin.
- AGM lead gives about 65 % at -20 C (read from the maker's graph) and has no stated lower limit for charging. **It is heavy, and nearly empty it can freeze.** So {100 * USABLE:.0f} % of the rated charge is counted here: {COLD} cold x {AGED} old x {KEEP} never emptied.
- Lithium titanate can be charged at -40 C by a seller's page and weighs less; no price was found on a page that opened. Worth asking for.
- Heights: one heated battery is rated only below 3000 m. Check every part.

## The place matters more than the panel

At the river near Syabrubesi there is no direct sun at all around 21 December by our own terrain estimate; on an open south slope a panel gives twice what is assumed here. Snow on the panel is not counted: mount it steeply.
""")


if __name__ == "__main__":
    main()

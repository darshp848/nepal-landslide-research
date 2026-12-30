#!/usr/bin/env python3
"""How long the head station lives without sun at -20 C. Prints hardware/POWER.md. All of it is calculated.

Currents: data sheets as collected in sensornode/hardware/calc/power.py, unless marked GUESS.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sensornode/hardware/calc"))
from airtime import airtime_ms  # noqa: E402
from power import ADC, CPU, RX, SLEEP, SNIFF, TX  # noqa: E402  (mA at 3.3 V)

EFF, V_LOGIC = 0.85, 3.3            # converter efficiency: GUESS of the river unit, data sheet shows about 90 %
LONG, SHORT = airtime_ms(28, True) / 1000, airtime_ms(28, False) / 1000

# Saft LS 33600LM data sheet (doc. 31039-2-0904), curves "restored capacity" and "voltage plateau", read by eye:
CELL_AH = {20: 16.5, -20: 14.5, -40: 10.5}     # at about 2 to 5 mA a cell, down to 2.0 V
CELL_V = {20: 3.55, -20: 3.4, -40: 3.35}       # at about 1 mA a cell
CELL_V_TX = {20: 3.45, -20: 3.05, -40: 2.7}    # at about 30 mA a cell, while sending
CELLS, CELL_G, CELL_EUR = 4, 90, 12.36
MARGIN = 0.8                                    # GUESS: age, uneven sharing, passivation, reading error
SELF = 0.01 / 365                               # data sheet: under 1 % in the first year at +20 C


def day(alarms, relayed_units=0):
    """mAh a day at 3.3 V. An alarm that turns out false costs votes, answers and 12 min of listening."""
    # A sign of life every 598 s; relaying the same from each unit further up or down the valley.
    tx = 86400 / 598 * LONG * (1 + relayed_units)
    # One alarm: votes every 5 s for 10 min after the end of the shaking (say 12 min), every 12th long, plus states.
    per_alarm = 144 * (11 * SHORT + LONG) / 12 + 25 * SHORT
    return {
        "Converter for the geophone, always on": ADC * 24,
        "Processor, 2 % awake": CPU * 24,
        "Receiver, 20 ms every second": SNIFF * 24,
        "Sleep currents": SLEEP * 24,
        "Transmitter, signs of life": TX * tx / 3600,
        "Transmitter, alarms": TX * per_alarm * alarms / 3600,
        "Receiver during alarms": RX * alarms * 14 / 60,
    }


def life(use, temp, cells=CELLS, margin=MARGIN):
    per_day = sum(use.values()) * V_LOGIC / EFF / CELL_V[temp]          # mAh from the cells
    own = cells * CELL_AH[temp] * 1000 * margin
    return own / (per_day + cells * CELL_AH[20] * 1000 * SELF), per_day


def main():
    quiet, one = day(0), day(1)
    print("# Power\n\nWritten by `python3 headstation/hardware/calc/power.py > headstation/hardware/POWER.md`. "
          "**Calculated, nothing measured.**\n")
    print("| Use at 3.3 V | Quiet day, mAh | Day with one false alarm, mAh |\n|---|---|---|")
    for k in quiet:
        print(f"| {k} | {quiet[k]:.1f} | {one[k]:.1f} |")
    print(f"| **Sum** | **{sum(quiet.values()):.0f}** | **{sum(one.values()):.0f}** |")
    print(f"\nBattery: {CELLS} lithium thionyl chloride D cells in parallel, not rechargeable, {CELLS * CELL_G} g. "
          f"Of the data-sheet capacity {MARGIN:.0%} is counted (guess).\n")
    print("| Temperature all the time | Quiet | One false alarm a day | One a day, relaying two other units |\n|---|---|---|---|")
    for t in (20, -20, -40):
        print(f"| {t} C | {life(quiet, t)[0]:.0f} days | {life(one, t)[0]:.0f} days | {life(day(1, 2), t)[0]:.0f} days |")
    d = life(one, -20)[0]
    print(f"\n**Pass mark M5, fourteen days without sun at -20 C: {d:.0f} days, {'passed' if d >= 14 else 'FAILED'}.** "
          f"One cell alone would last {life(one, -20, 1)[0]:.0f} days.\n")
    print("So the station needs **no solar panel**: snow on a panel, weeks of cloud and cells that may not be charged "
          "below freezing no longer matter. The price is a visit with new cells: plan it **every 12 months**.\n")
    print("| While sending (92 mA from the 3.3 V side) | |\n|---|---|")
    for t in (20, -20, -40):
        i = TX * V_LOGIC / EFF / CELL_V_TX[t] / CELLS
        print(f"| Current from each cell at {t} C | {i:.0f} mA, cell voltage about {CELL_V_TX[t]} V; data sheet limit 250 mA at +20 C |")
    print("\nThe 3.3 V converter works down to 1.8 V. The first pulse after weeks of rest can sag lower (passivation); "
          "a sign of life every 10 min should keep the cells awake. A frame lasts 1.3 s, too long for any handy capacitor to bridge. **Test it cold on the bench.**\n")
    print("**Weak point:** the voltage of these cells stays flat and then falls quickly. The warning \"battery low\" at 3.00 V (goodbye at 2.60 V, other than in the river unit) may come "
          "only days before the end, so the calendar decides, not the voltage.")
    print("\n## If the river unit's rechargeable battery were kept\n")
    use = life(one, -20)[1] * CELL_V[-20] / 3.2
    li = 3 * 6000 * 0.7 * 0.8 * 0.9
    print(f"Three 6 Ah LiFePO4 cells give 9.07 Ah at -20 C, enough for {li / (use + 18):.0f} days without charge. That also passes the mark, "
          "but in a winter below freezing the cells may not be charged for months, and nobody sees whether the panel is under snow.")


if __name__ == "__main__":
    main()

"""Power budget: 30 days without sun at -20 C. Currents are from data sheets unless marked ESTIMATE.

The seconds per day come from the simulated unit in the middle, which relays for both others:
`make radio` in firmware/, a quiet day and a day with ten trucks. Run it again after any change
to the firmware and copy the numbers here.
"""
from airtime import airtime_ms

# from `make radio`: seconds a day
QUIET = dict(tx=406, radar=4139, listen=0)
BUSY = dict(tx=1147, radar=13294, listen=15620)
TRUCKS = 10

V_CELL, V_LOGIC = 3.2, 3.3
EFF = 0.85          # both converters, ESTIMATE; data sheets show about 90 % at these loads
CELL_AH, CELLS = 6.0, 3  # 32700 LiFePO4 in parallel
COLD = 0.70         # at least this share at -20 C, from a generic 32700 sheet: UNVERIFIED for the shop's cell
AGED = 0.80         # end of life, usual definition
CUT = 0.90          # the unit stops at 3.10 V, before the charger cuts off at 3.0 V: ESTIMATE of the share used by then
SELF_DISCHARGE = 0.03  # a month, ESTIMATE

ADC = 0.340 + 0.075 + 0.1  # mA, ADS1220 normal mode: analogue, digital; divider 2 x 15 kohm at 3.0 V
CPU = 3.45 * 0.02       # 48 MHz run current for 2 % of the time: twice the ESTIMATE from 181 instructions a sample
SNIFF = 5.22 * 0.020    # receiver on for 20 ms once a second, ESTIMATE of the time
SLEEP = 0.0017 + 0.005 + 0.020  # module, charger, flash (maximum)
RX, TX = 5.22, 92.0     # receiver; transmitter at +14 dBm through the 22 dBm output, worst case of ST's table
RADAR, LINK = 23.0, 2.0  # LD2413 at its normal cycle of 160 ms; two RS-485 drivers. Start-up current not published


def day(use, tx_ma=TX):
    """mAh a day drawn from the cell, item by item."""
    h = 1 / 3600
    logic = V_LOGIC / V_CELL / EFF
    listen = use["listen"]
    return {
        "Converter for the geophone, always on": ADC * 24 * logic,
        "Processor, 2 % awake": CPU * 24 * logic,
        "Receiver: 20 ms every second": SNIFF * (86400 - listen) * h * logic,
        "Receiver: all the time during an alert": RX * listen * h * logic,
        "Transmitter": tx_ma * use["tx"] * h * logic,
        "Radar and its cable": (RADAR + LINK) * use["radar"] * h * logic,
        "Sleep currents": SLEEP * 24 * logic,
        "Self-discharge of the cells": CELLS * CELL_AH * 1000 * SELF_DISCHARGE / 30,
    }


USABLE = CELLS * CELL_AH * 1000 * COLD * AGED * CUT


def main():
    q, b = day(QUIET), day(BUSY)
    print("| Use | Quiet day, mAh | Day with ten trucks, mAh |\n|---|---|---|")
    for k in q:
        print(f"| {k} | {q[k]:.1f} | {b[k]:.1f} |")
    sq, sb = sum(q.values()), sum(b.values())
    print(f"| **Sum** | **{sq:.0f}** | **{sb:.0f}** |")
    print(f"| Mean current from the cell | {sq / 24:.1f} mA | {sb / 24:.1f} mA |")
    print(f"| 30 days | {sq * 30 / 1000:.1f} Ah | {sb * 30 / 1000:.1f} Ah |")
    print(f"\n{CELLS} cells give {CELLS} x {CELL_AH:.0f} Ah x {COLD} (cold) x {AGED} (old) x {CUT} (stops early) = {USABLE / 1000:.2f} Ah. Without any sun:\n")
    each = (sb - sq) / TRUCKS
    print(f"- quiet days only: **{USABLE / sq:.0f} days**")
    print(f"- ten trucks every day: **{USABLE / sb:.0f} days**")
    print(f"- each truck loud enough to start the alert mode costs {each:.0f} mAh, so 30 days allow {(USABLE / 30 - sq) / each:.0f} a day")
    every = sum(day(dict(tx=6 * BUSY["tx"], radar=86400, listen=86400)).values())
    print(f"- in the alert mode day and night, as beside a busy road: about {every:.0f} mAh a day, **{USABLE / every:.0f} days** (radio time ESTIMATE)")
    worst = sum(day(QUIET).values()) + 17.0 * QUIET["radar"] / 3600 * V_LOGIC / V_CELL / EFF
    print(f"- if the radar draws 40 mA (its fastest cycle) instead of 23 mA: {USABLE / worst:.0f} quiet days")
    print("\n### What the sign of life costs\n")
    long, short = airtime_ms(28, True) / 1000, airtime_ms(28, False) / 1000
    logic = V_LOGIC / V_CELL / EFF
    print("| Sign of life | Own radio time a day | Share of the day | mAh a day | Of the usable charge in 30 days |\n|---|---|---|---|---|")
    for name, every, t, listen in (("every 10 min, with wake-up (chosen for quiet times)", 600, long, 0),
                                   ("every 60 s, with wake-up", 60, long, 0),
                                   ("every 60 s, short: only the gateway hears it", 60, short, 0),
                                   ("every 30 s, short, all receivers on (chosen while on watch)", 30, short, 1)):
        tx = 86400 / every * t
        mah = (TX * tx / 3600 + listen * RX * 24) * logic
        print(f"| {name} | {tx:.0f} s | {tx / 864:.2f} % | {mah:.1f} | {mah * 30 / USABLE:.0%} |")
    print("\nIn the first two rows neighbours also relay each message, which costs them the same again for each neighbour.")
    print(f"One hour of watch costs {(TX * 3600 / 30 * short / 3600 + RX) * logic:.1f} mAh.")

    print("\n### Sun\n")
    for name, s in (("quiet day", sq), ("ten trucks", sb)):
        print(f"- {name}: the 2 W panel (330 mA in full sun) needs {s / 330:.1f} h of full sun a day")
    print(f"- refilling the empty cells takes {USABLE / 330:.0f} h of full sun, and at least {USABLE / (330 * 6):.0f} days: the charger stops after 6 h until the next morning.")
    print("- the charger refuses to charge a cell colder than about +2 C (the cell allows 0 C). **A day that stays below freezing counts as a day without sun**, "
          "except that the panel then still runs the unit itself while it is light.")


if __name__ == "__main__":
    main()

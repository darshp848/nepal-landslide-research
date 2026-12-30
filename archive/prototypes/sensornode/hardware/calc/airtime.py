"""LoRa time on air, link budget and reach. Air time formula: Semtech AN1200.13."""
import math

SF, BW, CR = 9, 125e3, 1      # coding rate 4/5
TSYM = 2 ** SF / BW
F_MHZ = 866.5
TX_DBM, ANT_DBI, LOSS_DB = 14.0, 5.8, 1.5   # at each end: antenna, cable and connectors
SENS = -125 - 13 * (SF - 7) / 5             # ST: SF7 -125, SF12 -138 dBm; in between: straight line


def airtime_ms(n, wake=False):
    pre = math.ceil(1.1 / TSYM) if wake else 8
    sym = math.ceil((8 * n - 4 * SF + 28 + 16) / (4 * SF)) * (CR + 4)
    return (pre + 4.25 + 8 + max(sym, 0)) * TSYM * 1000


def free_space_db(d_m):
    return 20 * math.log10(d_m) + 20 * math.log10(F_MHZ) - 27.55


def main():
    a, w = airtime_ms(28), airtime_ms(28, True)
    print("| Quantity | Value |\n|---|---|")
    print(f"| Settings | SF{SF}, {BW / 1000:.0f} kHz, 865-868 MHz |")
    print(f"| Short message, 28 bytes | {a:.0f} ms on air |")
    print(f"| Message that wakes sleeping units | {w:.0f} ms on air |")
    budget = TX_DBM + 2 * ANT_DBI - 2 * LOSS_DB - SENS
    print(f"| Sensitivity (between ST's figures for SF7 and SF12) | {SENS:.0f} dBm |")
    print(f"| Largest path loss that still works | {TX_DBM:.0f} + 2 x {ANT_DBI} - 2 x {LOSS_DB} - ({SENS:.0f}) = {budget:.0f} dB |")
    for d in (1000, 5000):
        print(f"| Loss at {d / 1000:.0f} km in free view | {free_space_db(d):.0f} dB, so {budget - free_space_db(d):.0f} dB to spare |")
    print(f"| Free space needed around the line of sight at 1 km (60 % of the first Fresnel zone) | "
          f"{0.6 * 0.5 * math.sqrt(299.8 / F_MHZ * 1000):.1f} m radius at mid-way |")
    print("\nReach with 20 dB kept back for rain, wet leaves and poor aiming, by how fast the signal falls with distance:\n")
    print("| Terrain | Path loss exponent | Reach |\n|---|---|---|")
    keep = budget - 20 - free_space_db(1)
    for name, n in (("free view", 2.0), ("bends, some view", 3.0), ("winding gorge", 3.5), ("no view, trees", 4.0)):
        d = 10 ** (keep / 10 / n)
        print(f"| {name} | {n} | {'more than 10 km' if d > 10000 else f'{d / 1000:.1f} km' if d > 1000 else f'{d:.0f} m'} |")


if __name__ == "__main__":
    main()

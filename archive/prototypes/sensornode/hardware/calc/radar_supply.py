"""Can the radar's current peaks pass through 20 m of cable?

The manual gives mean currents for three cycle times and a peak. They fit a steady current plus one
burst for each report. The burst comes from a capacitor in the radar box; the cable refills it.
"""
MEAN = {0.05: 40.0, 0.16: 23.0, 1.0: 16.0}   # cycle s: mA (LD2413 manual)
PEAK_A = 0.74                                # manual, largest value
LENGTH, OHM_PER_M = 20.0, 0.070              # one wire of 0.25 mm2 copper
V_MIN_BATTERY, V_RADAR, EFF = 3.0, 3.3, 0.85  # EFF: ESTIMATE
V_MIN_CONVERTER = 1.3                        # TPS63802


def burst():
    """Steady current in mA and charge of one burst in mC, from the 0.16 s and 1 s cycles."""
    q = (MEAN[0.16] - MEAN[1.0]) / (1 / 0.16 - 1)
    return MEAN[1.0] - q, q


def lowest_voltage(farad, battery=V_MIN_BATTERY):
    base, q = burst()
    ohm = 2 * LENGTH * OHM_PER_M
    v, dt, t, low = battery, 1e-6, 0.0, battery
    long = q / 1000 / (PEAK_A - base / 1000)
    while t < 3 * long:
        amp = (PEAK_A if t < long else base / 1000) * V_RADAR / EFF / v
        v += ((battery - v) / ohm - amp) / farad * dt
        t += dt
        low = min(low, v)
        if v < V_MIN_CONVERTER:
            return None
    return low


def main():
    base, q = burst()
    print(f"Steady {base:.1f} mA plus {q:.2f} mC for each report. Check with the third value: at a 50 ms cycle this gives "
          f"{base + q / 0.05:.0f} mA, the manual says {MEAN[0.05]:.0f} mA.")
    print(f"At {PEAK_A * 1000:.0f} mA a burst lasts {q / (PEAK_A * 1000 - base) * 1000:.1f} ms. "
          f"Cable: {LENGTH:.0f} m of 2 x 0.25 mm2 = {2 * LENGTH * OHM_PER_M:.1f} ohm. Battery at its lowest, {V_MIN_BATTERY} V.\n")
    print("| Capacitor in the radar box | Lowest voltage there | Converter needs | |\n|---|---|---|---|")
    for uf in (470, 1000, 2200, 4700):
        for share, name in ((1.0, ""), (0.6, " with 40 % lost to cold and age")):
            if share < 1 and uf != 2200:
                continue
            v = lowest_voltage(uf * 1e-6 * share)
            print(f"| {uf} uF{name} | {'collapses' if v is None else f'{v:.2f} V'} | {V_MIN_CONVERTER} V | "
                  f"{'too small' if v is None else 'chosen' if uf == 2200 and share == 1 else 'works'} |")


if __name__ == "__main__":
    main()

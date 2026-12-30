"""Signal against noise for each sensor choice. Letters like S05 are rows of docs/SIGNALS.csv."""
import math

from filters import band

BANDWIDTH = (5.0, 40.0)
# SM-24 data sheet, with the 1 kohm damping resistor R3 across the coil
COIL, SHUNT, SENS, MASS, F0, DAMP = 375.0, 1000.0, 28.8, 0.011, 10.0, 0.69
SENS_LOADED = SENS * SHUNT / (SHUNT + COIL)
R_SOURCE = COIL * SHUNT / (COIL + SHUNT)
# ADS1220 data sheet, table 7-1, gain 8, 175 samples/s
GAIN, ADC_NOISE, VREF = 8, 1.82e-6, 2.048
IDAC = 50e-6
Q, WAVE = 20.0, 1300.0  # S68
MICRO = 1e6


def integrate(f, lo, hi, n=2000):
    h = (hi - lo) / n
    return h * sum(f(lo + (i + 0.5) * h) for i in range(n))


def accel_as_velocity(density_ug):
    """Noise of an accelerometer (ug per root hertz) as ground velocity RMS in our band, m/s."""
    a = density_ug * 1e-6 * 9.81
    return math.sqrt(integrate(lambda f: (a * band(f) / (2 * math.pi * f)) ** 2, 1, 87))


def spread(r, r0=15.0, f=15.0):
    """Strength at r relative to r0: surface wave spreading and loss in the ground."""
    return math.sqrt(r0 / r) * math.exp(-math.pi * f * (r - r0) / (Q * WAVE))


def front_end():
    lsb = VREF / GAIN / 2 ** 23
    thermal = math.sqrt(4 * 1.380649e-23 * 293 * R_SOURCE * (BANDWIDTH[1] - BANDWIDTH[0]))
    adc = ADC_NOISE / SENS_LOADED
    clip = VREF / GAIN / SENS_LOADED
    return dict(lsb_nv=lsb * 1e9, lsb_nm=lsb / SENS_LOADED * 1e9, thermal_nm=thermal / SENS_LOADED * 1e9,
                adc_nm=adc * 1e9, clip_mm=clip * 1e3, dyn_db=20 * math.log10(clip / math.sqrt(2) / adc))


def ring_mv():
    """Coil test: the current source pushes the mass aside, then lets go. Peak voltage of the swing."""
    w0 = 2 * math.pi * F0
    current = IDAC * SHUNT / (SHUNT + COIL)
    x0 = SENS * current / (MASS * w0 * w0)
    v = x0 * w0 * math.exp(-DAMP * math.acos(DAMP) / math.sqrt(1 - DAMP ** 2))
    return x0, v * SENS_LOADED * 1e3


def main():
    fe = front_end()
    print("### Geophone front end\n\n| Quantity | Value |\n|---|---|")
    print(f"| Sensitivity with the 1 kohm resistor | {SENS_LOADED:.2f} V/(m/s) |")
    print(f"| One converter step at gain {GAIN} | {fe['lsb_nv']:.2f} nV = {fe['lsb_nm']:.2f} nm/s |")
    print(f"| Converter noise, 1.82 uV RMS | {fe['adc_nm']:.0f} nm/s RMS |")
    print(f"| Thermal noise of {R_SOURCE:.0f} ohm, 5-40 Hz | {fe['thermal_nm']:.1f} nm/s RMS |")
    print(f"| Largest signal before clipping | {fe['clip_mm']:.1f} mm/s peak |")
    print(f"| Range between them | {fe['dyn_db']:.0f} dB |")
    x0, mv = ring_mv()
    print(f"| Coil test: mass moves {x0 * MICRO:.0f} um, then swings back | {mv:.1f} mV peak |")

    noise = {"Geophone SM-24 + ADS1220": fe["adc_nm"] * 1e-9,
             "MEMS ADXL355, 25 ug/rtHz": accel_as_velocity(25),
             "MEMS LIS2DW12, 90 ug/rtHz": accel_as_velocity(90)}
    print("\n### Shaking: own noise of the sensor, and a small flow at a stated distance\n")
    print("Flow: 100 um/s at 15 m (middle of S04-S06), 15 Hz, loss in the ground from S68. River at the bank: 3-10 um/s (S38).\n")
    dist = (15, 30, 100, 300)
    print("| Sensor | Own noise, um/s RMS | " + " | ".join(f"Flow at {d} m" for d in dist) + " |")
    print("|---|---|" + "---|" * len(dist))
    print("| Flow strength, um/s | | " + " | ".join(f"{100 * spread(d):.0f}" for d in dist) + " |")
    for name, n in noise.items():
        cells = [f"{100 * spread(d) / (n * MICRO):.0f} times" if 100 * spread(d) / (n * MICRO) >= 10
                 else f"{100 * spread(d) / (n * MICRO):.1f} times" for d in dist]
        print(f"| {name} | {n * MICRO:.2f} | " + " | ".join(cells) + " |")
    print("\nWith the loud river (10 um/s at 15 m, weaker further away just like the flow) the ratio is 10 at every")
    print("distance until the sensor's own noise takes over. The river, not the geophone, sets the limit.")

    print("\n### Every sensor choice\n")
    print("| Sensor | Signal | Noise | Ratio | Mean current | What fools or kills it |\n|---|---|---|---|---|---|")
    n355 = noise["MEMS ADXL355, 25 ug/rtHz"] * MICRO
    rows = [
        ("**Geophone**, 30 m", f"{100 * spread(30):.0f} um/s, small flow", "3-10 um/s river (S38); 0.09 own",
         f"{100 * spread(30) / (10 * spread(30)):.0f}-{100 * spread(30) / (3 * spread(30)):.0f}", "0.4 mA (converter)",
         "trucks, earthquakes, cable damage"),
        ("MEMS accelerometer, 30 m", f"{100 * spread(30):.0f} um/s", f"{n355:.0f} um/s own (ADXL355)",
         f"{100 * spread(30) / n355:.0f}", "0.2 mA", "the same as the geophone, and less sensitive"),
        ("Infrasound, 10-20 m", "0.57-0.78 Pa (S58-S60)", "0.05 Pa quiet site (S63); wind not found in Pa",
         f"{0.57 / 0.05:.0f}-{0.78 / 0.05:.0f} without wind", "3.8 mA (SDP810)", "wind, thunder; the smallest flows were not heard"),
        ("**Radar level**, above the water", "1-2 m front (S81, S82)", "0.02 m waves (assumed), 0.003 m own",
         "50-100", "1.1 mA (on for 3 s a minute)", "bridge or bank torn away, animal in the beam, foam"),
        ("Ultrasonic level, up to 4.5 m", "1-2 m front", "0.02 m waves (assumed), 0.01 m own", "45-89", "8 mA while on",
         "A02YYUW is rated only to -15 C and 4.5 m; wind and air temperature"),
        ("Trip wire or tilt switch", "one break", "none", "yes or no", "almost 0",
         "works once, animals and rockfall break it, cannot show that it still works"),
    ]
    for r in rows:
        print("| " + " | ".join(r) + " |")


if __name__ == "__main__":
    main()

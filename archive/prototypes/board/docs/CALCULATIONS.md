> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Calculations for the board

Written by `python3 board/calc/board_calc.py`. Do not edit by hand. **Calculated, not measured.** ESTIMATE marks a number without a source.

## 1. Noise at the geophone input

| Source | Volts RMS at the input | As ground speed, nm/s RMS | From |
|---|---|---|---|
| Converter ADS1220, gain 8, 175 samples a second | 1820.0 nV | 86.89 | data sheet, noise table for AVDD 3.3 V, internal reference |
| Heat noise of coil and damping resistor, 273 ohm | 19.6 nV | 0.94 | 4kTR over 87 Hz |
| Heat noise of R23, R24, R27, R28, 2200 ohm (left out of the first calculation) | 55.7 nV | 2.66 | 4kTR over 87 Hz |
| Common voltage: noise of U9 (130 uV RMS over 10 Hz to 100 kHz, half of it at VMID), 95 dB rejection | 1.2 nV | 0.06 | U9 and U2 data sheets, worst rejection |
| Ripple of U7 at light load, 20 mV RMS (ESTIMATE), through U9 (40 dB, ESTIMATE for the worst frequency) and the converter (80 dB, minimum) | 20.0 nV | 0.95 | U2 data sheet for the last step |
| Voltage along the ground copper while the radio sends: 100 mA x 1 mohm (ESTIMATE), 95 dB rejection | 1.8 nV | 0.08 |  |
| **Root of the sum of squares** | **1821 nV** | **87** | divided by 20.95 V/(m/s) |

- River unit: trigger floor 20 um/s. Noise is 0.087 um/s, 230 times less. Mark (2 um/s): **passed**.
- Head station: 1 um/s taken as the smallest useful signal. Noise is 12 times less. Mark (0.33 um/s): **passed**.
- The converter makes nearly all of it. At gain 32 the data sheet gives 0.57 uV (0.027 um/s), at gain 128 0.26 uV (0.012 um/s), but clipping then starts at 3.1 and 0.76 mm/s. The board allows it, the firmware uses gain 8.
- **Not in the sum:** hum and radio signals picked up by the geophone cable, and rectified radio signals in the diodes. Nobody can calculate them well: bring-up step 8 measures them.

## 2. Coil test: where the 50 uA flow

| | Resistance the firmware sees | Limits in the firmware | Verdict | Middle voltage | Pin AIN2, limit 2.1 V |
|---|---|---|---|---|---|
| Plan of pull request 1: bias at AIN1, 2 x 15 kohm | 1273 ohm | 137 to 546 ohm | **every good geophone reported as cable open** | 1.91 V | 1.99 V |
| This board: return through R26 and R44, 2 x 12 kohm | 273 ohm | 137 to 546 ohm | good | 1.86 V | 1.92 V |

Worst case (supply +1.5 %, current +6 %): AIN2 at 1.97 V against 2.15 V allowed. With the supply 1.5 % low: 1.93 V against 2.06 V.
The quiet middle voltage is 1.5 V, inside the 1.22 to 1.78 V that the converter needs at gain 8 and full signal.

## 3. Surges

- **Geophone line.** GDT2 may let 550 V through before it fires (1000 V per microsecond). R23 then carries 550 mA for well under a microsecond, later about 10 mA while the tube burns at 10 V. The diode BAV199 stands 2 A for 1 us (maker's sheet, see parts.csv). Behind it R27 keeps the pin current near 6 mA (limit 10 mA).
- The clamped charge goes into the quiet 3.0 V: 10 mA for 1 ms into C9 and C16 (about 15 uF working) lifts it by 0.7 V; U2 stands 7 V.
- **RADAR_V at the main half.** 1 kV, 1.2/50 us behind 42 ohm: the clamp D3 lets 7.8 V through. U4 conducts backwards for some milliseconds, so without D14 the supply line SYS would rise to 6.3 V in the sun; U6 stands 5.5 V there. With D14: SYS 4.5 V, U4 4.5 V. Simulated with ngspice, clamp as 6.7 V plus 45 mohm (from 9.2 V at 65 A less the breakdown voltage). The review of this board found this.
- **VCAB_R in the radar half.** The same surge: C24, C30 (25 mohm together, ESTIMATE) and C31 behind R54 hold it at 4.6 V; U8 stands 6 V. **At -40 C** C24 and C30 may have 0.2 ohm together (ESTIMATE): then 4.9 V, still inside. The radar half is the cheap one that may be lost.
- **Data lines.** The tube fires near 90 V because R16 and R17 let the voltage rise: at 7 A they hold 70 V while D4 holds 15 to 20 V. U5 stands 70 V.
- **None of this survives a direct strike.**

## 4. Radar supply through 20 m of cable, with the current limit

| C24 and C30 | Lowest voltage at the converter | It needs | |
|---|---|---|---|
| 2 x 2200 uF, fitted | 2.04 V | 1.3 V running | works |
| the same with 40 % lost to cold and age | 1.65 V | 1.3 V running | works |
| one alone, new | 1.42 V | 1.3 V running | works |
| one alone with 40 % lost | collapses | 1.3 V running | too small |

Start: filling them takes about 28 ms at the current limit (U4 reports a fault meanwhile, the firmware ignores it for the first 100 ms). Battery at 3.0 V, radar cycle 160 ms, six cycles.
**Shorted cable:** 0.52 A at 3.2 V make 1.7 W in U4; it heats up, switches itself off and tries again. The cells and the 3.3 V stay up. With the plain switch of the first plan the current would have been limited only by the cable: at a short near the box more than the 3.1 A at which the charger chip cuts off the cells, and after a few tries it stays off until the sun shines.

## 5. Charger

Thermistor TDK B57861S0103F040 (table 8016, B = 3988 K) on the TS pin. with R55 = 560 ohm in series. The cells may be charged from 0 to 60 C.

| Border | Typical | Worst case of the chip |
|---|---|---|
| Too cold, stops | 4.6 C | 2.8 to 6.4 C |
| Warm enough again | 8.9 C | 7.0 to 10.8 C |
| Too hot, stops | 60 C | 56 to 65 C |

The chip takes less than 90 mV on this pin for 10 s, with the sun on, as the order to switch everything off when the sun goes. That happens at 69 C at the cells (without R55 at 61 C), or with a shorted sensor wire.

The type planned before (NCP15XH103, B = 3380 K) would in the worst case have allowed charging down to -0.6 C.
- Heat: the panel at 7.3 V and 330 mA into a 3.3 V cell puts 1.2 W into U6; at 68 C/W (maker's test board) that is 81 C above the air in the box. Above about 19 C air the chip slows down by itself. The firmware also stops charging above 50 C.
- Panel reversed: D2 blocks, D1 conducts the 0.33 A. Panel at its highest, open and at -40 C: 8.51 V x 1.2 = 10.2 V, D1 starts at 15.6 V and holds 23.2 V, U6 stands 25 V.
- **Cells reversed**, even with the sun out: when the cells are swapped, C2 discharges through Q1 until Q1 closes; the lowest voltage at U6 is 0.92 V (limit -0.3 V), and it settles at 0.92 V with the 7 mA that the charger gives an empty cell. Simulated with ngspice and a simple transistor model.

## 6. Antenna line

Track 0.35 mm wide, 0.2104 mm above the ground layer (a common 4-layer build with 7628 cloth, Er 4.4, to be confirmed with the maker of the boards), copper 0.5 mm away at the sides: 51 ohm, about 12 mm long, a small part of the wavelength (190 mm).
L2 (82 nH, 446 ohm at 866 MHz) and C23 (47 pF, 3.9 ohm): return loss 35 dB, loss 0.00 dB with perfect parts.

## 7. What the changes cost in battery

Middle voltage 2 x 12 instead of 2 x 15 kohm, battery divider 1.6 uA, U4 asleep 1 uA and 0.12 mA while the radar is on: 0.9 mAh a day on top of 86. Quiet days without sun: 104 instead of 105. As a head station without radar: 173 (same radio traffic, -20 C, from the power model of pull request 1).

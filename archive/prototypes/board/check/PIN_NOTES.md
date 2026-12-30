> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Where DESIGN.md and the data sheets disagree

Made from the data sheets only, without looking at the schematic. No swapped pin and no reversed polarity was found in DESIGN.md. Pin numbers are in `pin_table.csv`.

## Should be changed

1. **U6 charge timer.** The charger stops after 6 hours (BQ25185, tMAXCHG = 360 min, p.8, section 5.5, and 6.3.7.7). 18 Ah at 0.5 A needs about 36 hours. The fault clears only when CE is toggled or the input power goes away and returns. The processor must pulse CHG_OFF; with a dead processor, charging is limited to 6 hours per period of sun.
2. **R4, 4.7 kohm on CE.** CE must be below 0.4 V to charge (BQ25185, VIL). During reset PB4 has a pull-up of 25 to 55 kohm (STM32WLE5, RPU). At 25 kohm the pin sits at 3.3 x 4.7 / 29.7 = 0.52 V: too high. At the typical 40 kohm it is 0.35 V. With 2.2 kohm the worst case is 0.27 V.
3. **D3 and D13, SMBJ5.0A, do not protect the chips behind them.** Breakdown starts at 6.4 V and the clamp voltage is 9.2 V at 65 A. U8 VIN and EN stand 6 V at most (TPS63802, 8.1); nothing but C24 and C25 holds the surge below that. U4 OUT stands 7 V (TPS2553, 6.1); R10 helps only there.
4. **D4 and D11, SM712.** They clamp at up to 26 V (21 A) and -19 V (38 A); at 5 A it is 20 V and -10 V. The bus pins of the SP3485 stand +/-15 V. The 10 ohm resistors limit the current but do not bring the voltage into the limit.
5. **R40, 390 ohm.** The TLP241A asks for at least 5 mA (section 9). With VF = 1.4 V (maximum) and 3.3 V the current is 4.9 mA before the loss in the processor pin. It is above the 3 mA trigger limit, so it works at 25 C, but without the recommended margin. 330 ohm gives 5.8 mA.
6. **U12 temperature.** Recommended operating range starts at -20 C (absolute rating -40 C). Check against the coldest site.
7. **U12 order code.** Plain "TLP241A" is the through-hole part. Surface mount needs a lead form: TLP241A(LF1,TP1) or (LF5,TP5).

## Must be known by the firmware or the parts list

8. **CHG_STAT1 has no pull-up in DESIGN.md.** STAT1 is open drain; the sheet asks for 1 to 20 kohm. The pull-up inside PB5 (25 to 55 kohm) must be switched on, or a resistor added. CHG_STAT2 has only a test point; floating is allowed.
9. **RADAR_FAULT at every start.** Charging C24 (2200 uF) at 0.5 A takes about 20 ms. U4 reports overcurrent after 3 to 11 ms. FAULT will go low at each switch-on; ignore it at first. It can also go low (reverse voltage, 135 mV for 4 ms) when SYS falls faster than C24 discharges.
10. **U3 WP and HOLD on +3V3.** In the "IQ" version QE is fixed at 1, so these pins are IO2 and IO3 (W25Q128JV, 7.1.4) and HOLD does not exist. Tied directly to the supply they are safe only if no quad command is ever sent. A 10 kohm resistor on each removes the risk.
11. **Factory boot loader (BOOT0 high).** PA9 becomes a serial output (AN2606, Table 215), idle high: RADAR_ON switches the radar supply on. PA4 gets a pull-down, stronger than R32 (100 kohm): ADC_CS falls to about 0.9 V, so U2 may drive SPI_MISO against PA6. R32 = 10 kohm avoids the second.
12. **Cell thermistor.** The BQ25185 expects 10 kohm with beta 3435 K (6.3.9.1). DESIGN.md gives no type. Another beta (for example 3988 K) moves the hot and cold limits and may need extra resistors.
13. **PV_IN range.** The BQ25185 sheet disagrees with itself: 5.4 gives 5.5 V as the highest recommended input; the front page, 5.5 (VIN_OP) and the application section give 18 V. Ask the maker if the panel can exceed 5.5 V.

## Checked and correct

- D5 to D8 BAV199: 1 is the anode (GND), 2 the cathode (+3V0A), 3 the common pin.
- SM712 pin 3 is ground. TLP241A pins 3 and 4 are both drains, no polarity.
- TPS2553 enable is active high; TPS2552 has the same pin order with active-low enable, so it must not be substituted.
- TPS22918: CT may float; QOD tied to VOUT is allowed. ON has R11.
- TPS63900: SEL, CFG1, CFG2 at GND and 16.2 kohm on CFG3 give 3.3 V, no input limit. TPS63802: 511k/91k gives 3.3 V.
- BQ25185: 3.6 kohm gives 500 mA and 3.6 V; 604 ohm gives 0.5 A.
- ADS1220: AIN3, REFP0, REFN0 may float; CLK to ground is required.
- PB12 has 10 kohm to supply inside the module; the button needs no resistor.

## Limits of this check

- AO3401A and the Bourns gas tube sheets show no pin numbers; the usual numbering was used.
- Q2 was read from the 2N7002P and onsemi 2N7002 sheets, BAV199 from the 2001 edition (now Nexperia). 2N7002P, BAV199, TLP241A and SM712 are distributor copies of the maker sheets.
- No data sheet was read for D9, D10, C24, the connectors or the Arm debug header. J5 (SMA) is not in the table.

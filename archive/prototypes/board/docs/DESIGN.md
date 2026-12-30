> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What is connected to what, and why

This page describes the circuit by **pin names**, not pin numbers. The schematic and the independent pin table are both made from it.
Numbers U1 to U11 keep the meaning they have in `sensornode/hardware`. Faults found there are in [FAULTS.md](FAULTS.md).

## One board, two halves, three uses

The board is 100 mm wide and is cut in two along a straight V-groove:

- **Main half**: processor, radio, geophone input, recorder, charger, siren contact.
- **Radar half** (nets end in `_R`): sits in the radar box above the water with its own supply converter. No copper crosses the groove.

| Use | Main half | Radar half |
|---|---|---|
| River unit | all parts | used, 20 m of cable |
| Head station | without U4, U5, U10 and their parts (or simply unused) | not used |
| Radio end of the gateway | without U2 and geophone parts (or unused); gateway computer on J9 | not used |

## Nets

| Net | Meaning |
|---|---|
| GND, EARTH | Circuit ground; surge ground at the earth lug. Joined only by R41 |
| PV_IN, PV_D | Panel terminal; after the reverse diode |
| BAT_IN, BAT_F, VBAT | Cell terminal; after the fuse; after the reversal switch |
| SYS | Charger output, 3.0 to 4.6 V |
| +3V3 | Always on. +3V3_485: switched, for U5 only |
| +3V0A | Quiet supply of the converter. VMID: half of it |

## Main half: chips, pin by pin

**U1 RAK3172-T-8-SM-NI** (radio signal on the RF pad)

| Pin | Net | | Pin | Net |
|---|---|---|---|---|
| PA3 | SVC_RX | | PA9 | RADAR_ON |
| PA2 | SVC_TX | | PH3-BOOT0 | BOOT0 |
| PA15 | RADAR_FAULT | | NRST | NRST |
| PB6 | RS485_TX | | VDD | +3V3 |
| PB7 | RS485_RX | | PA10 | LED_N |
| PA1 | FLASH_CS | | PB2 | SIREN_ON |
| PA13 | SWDIO | | PB12 | BUTTON |
| PA14 | SWCLK | | PA0 | ADC_DRDY |
| PA12 | I2C_SCL | | PB5 | CHG_STAT1 |
| PA11 | I2C_SDA | | PB4 | CHG_OFF |
| RF | RF_MOD | | PB3 | VBAT_SENSE |
| PA7 | SPI_MOSI | | PA8 | RS485_DE |
| PA6 | SPI_MISO | | all GND pads | GND |
| PA5 | SPI_SCK_M | | PA4 | ADC_CS |

**U2 ADS1220IPWR** (TSSOP-16): AIN0 = AIN0; AIN1 = AIN1; AIN2 = AIN2; AIN3/REFN1, REFP0, REFN0 not connected; AVDD = +3V0A; AVSS = GND; DVDD = +3V3; DGND = GND; CLK = GND; CS = ADC_CS; SCLK = SPI_SCK; DIN = SPI_MOSI; DOUT = SPI_MISO; DRDY = ADC_DRDY.

**U3 W25Q128JVSIQ** (SOIC-8): CS = FLASH_CS; DO = SPI_MISO; DI = SPI_MOSI; CLK = SPI_SCK; WP and HOLD/RESET = +3V3; VCC = +3V3; GND = GND.

**U4 TPS2553DBVR** (SOT-23-6), current-limited radar supply: IN = SYS; OUT = RADAR_SW; EN = RADAR_ON; FAULT = RADAR_FAULT; ILIM = RADAR_ILIM; GND = GND.

**U5 THVD2450DR** (SOIC-8, bus pins stand 70 V): RO = RS485_RO; RE and DE = RS485_DIR; DI = RS485_DI; A = RS485_A; B = RS485_B; VCC = +3V3_485; GND = GND.

**U6 BQ25185DLHR** (WSON-10): IN = PV_D; BAT = VBAT; SYS = SYS; GND and thermal pad = GND; ILIM/VSET = CHG_VSET; ISET = CHG_ISET; STAT1 = CHG_STAT1; STAT2 = CHG_STAT2; TS/MR = CHG_TS; CE = CHG_OFF.

**U7 TPS63900DSKR** (WSON-10): VIN and EN = SYS; SEL, CFG1, CFG2, GND and thermal pad = GND; CFG3 = V33_CFG; LX1 = V33_LX1; LX2 = V33_LX2; VOUT = +3V3.

**U9 TPS7A0230PDBVR** (SOT-23-5): IN and EN = LDO_IN; OUT = +3V0A; GND = GND; NC not connected.

**U10 TPS22918DBVR** (SOT-23-6): VIN = +3V3; ON = RADAR_ON; VOUT and QOD = +3V3_485; CT not connected; GND = GND.

**U12 TLP241A** (DIP-4, surface mount): anode = SIREN_LED; cathode = GND; drain (pin 4) = SIREN_1F; drain (pin 3) = SIREN_2.

**Q1 AO3401A**: drain = BAT_F; source = VBAT; gate = BAT_G.

**D4 SM712**: IO1 = RS485_A; IO2 = RS485_B; GND pin = GND.

**D5, D6, D7, D8 BAV199** (clamps): lower anode = GND; upper cathode = +3V0A; middle pin = GEO_P1, GEO_N1, GEO_T1, GEO_B1 in that order.

**GDT1** (three electrodes): CAB_A, EARTH in the middle, CAB_B. **GDT2**: GEO_P, EARTH in the middle, GEO_N.

## Main half: connectors

J1 panel: 1 PV_IN, 2 GND. J2 cells: 1 BAT_IN, 2 GND. J3 cell thermistor: 1 CHG_NTC, 2 GND. The sensor is TDK B57861S0103F040 (10 kohm, B = 3988 K), taped to the cells.
J4 geophone: 1 GEO_P, 2 GEO_N, 3 EARTH (shield). J5 antenna SMA: centre RF_ANT, shell GND.
J6 radar cable: 1 RADAR_V, 2 GND, 3 CAB_A, 4 CAB_B, 5 EARTH (shield). J7 siren: 1 SIREN_1, 2 SIREN_2. J8 earth lug: EARTH.
J9 service and gateway: 1 GND, 2 +3V3, 3 SVC_RX_J9, 4 SVC_TX_J9, 5 BOOT0, 6 NRST.
J10 debugger, 10-pin Cortex: 1 +3V3, 2 SWDIO, 3 GND, 4 SWCLK, 5 GND, 6 not connected, 7 not connected, 8 not connected, 9 GND, 10 NRST.
J11 clock and later sensors: 1 GND, 2 +3V3, 3 I2C_SCL, 4 I2C_SDA. SW1 button: BUTTON to GND.

## Main half: small parts

| Parts | Between | Value | Why |
|---|---|---|---|
| D1 | PV_IN, GND | SMBJ14A | surge on the panel cable |
| D2 | PV_IN to PV_D | SS34 | panel reversed; the charger input stands only -0.3 V |
| C1 | PV_D, GND | 4.7 uF 50 V | |
| R1 | CHG_VSET, GND | 3.6 kohm | 3.6 V, input limit 500 mA |
| R2 | CHG_ISET, GND | 604 ohm | 0.5 A, 0.03 C for 18 Ah |
| R55 | CHG_TS, CHG_NTC | 560 ohm | below 90 mV for 10 s the chip takes the sensor for its off button and switches the unit off when the sun goes; with R55 that needs cells at 69 C instead of 61 C, or a shorted sensor wire |
| R4 | CHG_OFF, GND | 2.2 kohm | charging on while the processor is dead; stronger than the reset pull-up of PB4 |
| F1 | BAT_IN, BAT_F | 3 A in a holder | 18 Ah of cells can melt a track |
| R3 | BAT_G, GND | 10 kohm | |
| C2 | VBAT, GND | 10 uF | |
| C3, C4 | SYS, GND | 22 uF | C4 at U7 |
| R5, R6, C5 | VBAT, VBAT_SENSE, GND | 1 Mohm, 1 Mohm, 100 nF | |
| L1 | V33_LX1, V33_LX2 | 2.2 uH | |
| R7 | V33_CFG, GND | 16.2 kohm | 3.3 V |
| C6, C7 | +3V3, GND | 22 uF | |
| R8 | +3V3, LDO_IN | 10 ohm | filter with C8 |
| C8 | LDO_IN, GND | 10 uF | |
| C9 | +3V0A, GND | 10 uF | also swallows clamp current |
| C29 | SYS, GND | 100 nF | at U4 |
| R9 | RADAR_ILIM, GND | 49.9 kohm | 475 to 565 mA |
| R11 | RADAR_ON, GND | 100 kohm | off after reset |
| R12 | RADAR_FAULT, +3V3 | 100 kohm | |
| C10 | RADAR_SW, GND | 220 uF 6.3 V, polymer tantalum | 1 ohm x 220 uF = 0.2 ms, longer than a surge |
| D14 | RADAR_SW to RADAR_D | SS34 | U4 conducts backwards for some milliseconds; without D14 a surge on the cable lifts SYS above what U6 and U7 stand |
| R10 | RADAR_D, RADAR_V | 1 ohm, pulse type | with C10: keeps a surge that D3 lets through (7 to 9 V) below the 7 V that U4 stands |
| D3 | RADAR_V, GND | SMBJ5.0A | |
| C11, C12 | +3V3, GND; +3V3_485, GND | 100 nF | |
| R18, R19, R20 | RS485_TX to RS485_DI; RS485_RO to RS485_RX; RS485_DE to RS485_DIR | 1 kohm | no feeding of U5 through its pins |
| R21 | RS485_DIR, GND | 100 kohm | |
| R13, R14 | RS485_A to +3V3_485; RS485_B to GND | 10 kohm | quiet line reads as idle |
| R15 | RS485_A, RS485_B | 120 ohm, not fitted | |
| R16, R17 | RS485_A to CAB_A; RS485_B to CAB_B | 10 ohm, pulse type | between gas tube and SM712, so that the tube can fire |
| R22 | GEO_P, GEO_N | 1.00 kohm 0.1 % | damping |
| R23, R24, R25, R26 | GEO_P to GEO_P1; GEO_N to GEO_N1; GEO_P to GEO_T1; GEO_N to GEO_B1 | 1 kohm, pulse type | measure plus, measure minus, test current in, test current back |
| R27, R28, R29 | GEO_P1 to AIN0; GEO_N1 to AIN1; GEO_T1 to AIN2 | 100 ohm | limits the current into U2 |
| R44 | GEO_B1 to VMID | 100 ohm | the test current returns here, **not** through the measuring wire |
| C13 | AIN0, AIN1 | 100 nF C0G | |
| C14, C15 | AIN0, GND; AIN1, GND | 1 nF C0G | radio signals |
| R30, R31, C16 | +3V0A, VMID, GND | 12 kohm, 12 kohm, 10 uF | |
| C17, C18 | +3V0A, GND; +3V3, GND | 100 nF | at U2 |
| R32 | ADC_CS to +3V3 | 10 kohm | stronger than the pull-down of the maker's loader |
| R39 | FLASH_CS to +3V3 | 100 kohm | |
| R33 | SPI_SCK_M, SPI_SCK | 47 ohm | slower edges |
| C19, C20 | +3V3, GND | 10 uF, 100 nF | at U1 |
| R34, C21 | NRST to +3V3; NRST to GND | 10 kohm, 100 nF | module maker's circuit |
| R56, R57 | SVC_RX_J9 to SVC_RX; SVC_TX_J9 to SVC_TX | 1 kohm | a running gateway computer must not feed a dead board; pin 2 of J9 stays free there |
| R35, JP1 | BOOT0 to GND; BOOT0 to +3V3 | 10 kohm; two-pin header | |
| R36, D9 | +3V3, LED_A, LED_N | 2.2 kohm, red | lights when PA10 is low |
| R37, R38 | I2C_SCL, I2C_SDA to +3V3 | 10 kohm | |
| C22 | +3V3, GND | 100 nF | at U3 |
| C23 | RF_MOD, RF_ANT | 47 pF C0G | |
| L2 | RF_ANT, GND | 82 nH | leads static and most of a surge away |
| D10 | RF_ANT, GND | PGB1010603 | |
| R40 | SIREN_ON, SIREN_LED | 330 ohm | about 6 mA |
| R45 | SIREN_ON, GND | 100 kohm | off after reset |
| F2 | SIREN_1, SIREN_1F | 0.5 A, resets itself | |
| D12 | SIREN_1F, SIREN_2 | SMBJ24CA | surge, and the coil of a relay; behind the fuse. **12 V circuits only** |
| R41 | GND, EARTH | copper bridge, can be cut | the one joint |

## Radar half

**U8 TPS63802DLAR** (VSON-10): VIN and EN = VCAB_R; MODE, AGND, GND = GND_R; FB = FB_R; PG not connected; L1 = LX1_R; L2 = LX2_R; VOUT = +3V3_R.
**U11 THVD2450DR**: RO = RO_R; RE and DE = DE_R; DI = TX_R; A = A_R; B = B_R; VCC = +3V3_R; GND = GND_R.
**D11 SM712**: IO1 = A_R; IO2 = B_R; GND pin = GND_R. **GDT3**: CAB_A_R, EARTH_R in the middle, CAB_B_R.
**Q2 2N7002**: gate = TX_R; source = GND_R; drain = DEINV_R.
**JP2** (three pads, solder): 1 = +3V3_R, 2 = DE_R, 3 = DEINV_R. Delivered with 1-2 joined.
**J12** cable: 1 VCAB_IN_R, 2 GND_R, 3 CAB_A_R, 4 CAB_B_R, 5 EARTH_R. **J13** radar: 1 +3V3_R, 2 GND_R, 3 TX_R (radar's TX), 4 RX_R (radar's RX). **J14** earth: EARTH_R.

The LD2413 talks by itself, so its driver stays on (JP2 1-2). A radar that must be asked needs JP2 2-3: the driver then pulls only the zeros, and R46, R47 make the ones.

| Parts | Between | Value |
|---|---|---|
| D13 | VCAB_IN_R, GND_R | SMBJ5.0A |
| R54 | VCAB_IN_R to VCAB_R | 1 ohm, pulse type: with C24, C30, C31 it keeps a surge below the 6 V that U8 stands |
| C24, C30 | VCAB_R, GND_R | 2200 uF 10 V each; one alone fails when cold and old |
| C31 | VCAB_R, GND_R | 220 uF 6.3 V, polymer tantalum: keeps its low resistance in the cold |
| C25 | VCAB_R, GND_R | 22 uF, at U8 |
| L3 | LX1_R, LX2_R | 0.47 uH |
| C26, C27 | +3V3_R, GND_R | 22 uF |
| R42, R43 | +3V3_R to FB_R; FB_R to GND_R | 511 kohm, 91 kohm |
| C28 | +3V3_R, GND_R | 100 nF, at U11 |
| R46, R47 | A_R to +3V3_R; B_R to GND_R | 560 ohm, not fitted (only for JP2 2-3) |
| R48, R49 | A_R to CAB_A_R; B_R to CAB_B_R | 10 ohm, pulse type |
| R50 | DEINV_R to +3V3_R | 10 kohm |
| R51 | RO_R to RX_R | 1 kohm |
| R52 | RX_R to +3V3_R | 10 kohm |
| R53 | EARTH_R, GND_R | 0 ohm, large |

## Rules for use that follow from the circuit

- **Always cut the board**, for head station and gateway too: the capacitors of the radar half stand in front of the wire holes of J1, J2 and J7. Cut before soldering J1, J2, J7, J12, C24 and C30.
- **One earth rod only**, at J8. J14 gets none while R53 is fitted: two rods 20 m apart would drive a current through the cable ground.
- **Without a thermistor on J3 nothing is charged.** A unit whose cells must not be watched (bench, gateway indoors) needs 10 kohm there.
- **First start:** cells alone switch the unit on only above 3.09 to 3.21 V. Charge them first, or give J1 light once.
- **Siren circuits of 12 V only.**
- Pin 2 of J9 stays free when a computer with its own supply is connected.

## Test points

TP1 VBAT, TP2 SYS, TP3 +3V3, TP4 +3V0A, TP5 VMID, TP6 AIN0, TP7 AIN1, TP8 ADC_DRDY, TP9 RADAR_V, TP10 +3V3_485, TP11 CHG_STAT2, TP12 CHG_ISET, TP13 to TP15 GND, TP16 VCAB_R, TP17 +3V3_R, TP18 GND_R.

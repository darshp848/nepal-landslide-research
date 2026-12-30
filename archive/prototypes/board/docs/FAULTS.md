> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Faults found in the plan of pull request 1

`sensornode/hardware` was checked again against the makers' data sheets before drawing. "Ends the function" means that a board built to the plan would not have done its job. Nothing in `sensornode/` was changed; the corrections are in this board.

| No. | Fault in the plan | Consequence | On this board | Shown by |
|---|---|---|---|---|
| 1 | The middle voltage (2 x 15 kohm) was fixed to the measuring input AIN1. The coil test current of 50 uA then flows back through the 1 kohm in that wire | **Ends the function.** The firmware reads 1273 instead of 273 ohm and reports every good geophone as "cable open", every 6 hours | The current returns through its own pair R26, R44; the measuring wires carry none | CALCULATIONS 2 |
| 2 | A plain switch (TPS22918) fed the 20 m radar cable | **Ends the function when it is needed.** If the flood shorts the cable near the box, the charger chip cuts the cells off at 3.1 A and, after 4 to 7 tries, keeps them off until the sun shines (BQ25185, 6.3.7.3) | TPS2553 limits to 0.52 A and tells the processor | data sheets |
| 3 | No fuse between 18 Ah of cells and the board | Fire risk after any short | F1, 3 A, replaceable | - |
| 4 | No protection against reversed cells or a reversed panel. The charger stands only -0.3 V | Dead charger after one wrong connection | Q1 and D2 | CALCULATIONS 5 |
| 5 | The siren transistor sat on PA10. In the maker's loader that pin pulls up weakly | The siren could sound while new firmware is loaded | Siren on PB2, lamp on PA10, 100 kohm to ground | STM32 AN2606, table 215 |
| 6 | Siren cable without any protection and joined to the circuit ground | Relay coil or surge kills the transistor and more | Contact separated by light, resetting fuse, clamp | - |
| 7 | Gas tubes and SM712 on the same wires with nothing between them | The tube never fires: the SM712 clamps far below 90 V and takes the whole surge. It clamps at up to 26 V, the SP3485 stands 15 V | Tube, 10 ohm, SM712; driver that stands 70 V | data sheets |
| 8 | The third wire of the geophone (test current, AIN2) had no clamp | A way for surges into the converter | D7, D8 | - |
| 9 | Panel clamp SMBJ12A begins below the 13 V of the alternative panel | Clamp warms up and eats power in the cold | SMBJ14A | data sheet |
| 10 | Cell thermistor NCP15XH103: with the tolerances of the chip charging may go on down to -0.6 C | Lithium plating, cells age | 10 kohm with B = 3988 K: stops between +2.4 and +6 C, and at 51 to 58 C | CALCULATIONS 5 |
| 11 | The charger stops for good after 6 h of charging, taken as given | Refilling takes many days longer | The processor can restart the timer (CHG_OFF) | data sheet 6.3.7.7 |
| 12 | 2200 uF in the radar box, checked without any resistance but the cable | With current limit and surge resistors a cold, old capacitor alone would be too small | 2 x 2200 uF and one polymer type | CALCULATIONS 4 |
| 13 | How the driver in the radar box is switched was not said | A radar that must be asked (SEN0676) could never answer or hear | JP2 and Q2 | - |
| 14 | Heat noise counted for 273 ohm only; the protection resistors add 2.2 kohm | None: 2.7 instead of 0.9 nm/s, the converter makes 87 | counted | CALCULATIONS 1 |

## Faults in the first drawings of this board

Found by the independent pin check, the parts search and one skeptical review, and corrected before this pull request:

| Fault | Correction |
|---|---|
| A surge on the radar cable would have run backwards through U4 and lifted the common supply to 6.3 V; the charger stands 5.5 V | D14 |
| Holes of 1.3 mm for screw terminals that need 1.6 mm | own footprint |
| Pad distance of the siren relay not the maker's | own footprint |
| 100 kohm too weak against pull-downs of the maker's loader (R32), 4.7 kohm too weak for the charger's enable pin (R4) | 10 and 2.2 kohm |
| A supply capacitor of each switching converter reached only through vias or from under the chip | placed straight at the pins |
| Siren clamp too low for 24 V systems and in front of the fuse | behind the fuse, "12 V only" printed on the board |
| Screw terminals 0.4 mm from the groove | 2.9 mm |
| A gateway computer could feed a dead board through its data wires | R56, R57 |
| One ground via 0.35 mm from the geophone's surge wire | removed; a layout rule now guards this |
| The charger takes a hot or shorted cell sensor for its off button and switches the unit off at sunset | R55 for heat; a shorted sensor wire needs the program (see `firmware/`) |

## Checked and found right

Pads of the module and their functions; SPI modes; noise figure of the converter (1.82 uV, table for gain 8 and 175 samples); clipping at 12.2 mm/s; range of the middle voltage; 3.6 V and 0.5 A settings of the charger; goodbye at 3.10 V before the cut-off at 3.0 V; 740 mA cannot come from a 0.4 A converter; second 3.3 V switch for the RS-485 driver.

## Contradictions in the sources that stay open

- The BQ25185 data sheet gives 18 V as the working limit of the input in four places, but 5.5 V in the table of recommended conditions (5.4). The panel gives up to 10 V. The 18 V are taken as right; ask the maker.
- The TLP241A works to -40 C by its absolute limits but is recommended only from -20 C.
- **LD2413:** no open data sheet with its pin order was found. The board has four plain holes; check before soldering.

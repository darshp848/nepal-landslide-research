> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Parts list

Written by `hardware/calc/run_all.py` from `parts.csv`. Do not edit by hand. Nothing has been ordered.

**checked**: seen on the linked page on 2026-12-24, price for one piece unless the note says otherwise, without freight and duty. **unverified**: from memory, a search result or an estimate.


## One unit

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| BM1 | 1 | Geophone, vertical, 10 Hz | SM-24 (SEN-11744) | 69.95 | [checked, SparkFun](https://www.sparkfun.com/geophone-sm-24-with-insulating-disc.html) | 10 Hz ±2.5%; 28.8 V/(m/s) ±2.5%; coil 375 ohm; open damping 0.25, 0.6 with 1339 ohm shunt, 0.69 with 1000 ohm; moving mass 11 g; coil excursion 2 mm p-p; spurious >240 Hz; max tilt 10°; -40..+100 °C | checked | page stock state ambiguous (template text shows several states); Core Electronics AU lists it in stock |
| A2 | 1 | Level radar 24 GHz, in its own box above the water | HLK-LD2413 | 11.68 | [checked, hlktech.net](https://www.hlktech.net/index.php?id=1304) | 3.0-3.6 V; avg 40 mA @50 ms cycle, 23 mA @160 ms, 16 mA @1 s; PEAK 705-740 mA; 0.15-10 m; ±3 mm; beam ±12°; UART 115200; -40..+85 °C; bare 44x36 mm board, no IP rating | checked | default window 250-7500 mm, must be set for 10 m; needs threshold calibration with no target or reports 0; needs own radar-transparent cover |
| U1 | 1 | Processor with LoRa radio, temperature-compensated crystal | RAK3172-T, 8xx MHz, ±2.5 ppm TCXO, with MHF1 connector (same price without) | 6.49 | [checked, RAK store](https://store.rakwireless.com/products/wisduo-lpwan-module-rak3172) | STM32WLE5CC; 2.0-3.6 V; TX 87 mA @20 dBm 868 MHz; RX 5.22 mA; sleep 1.69 µA; EU868/IN865/RU864; -40..+85 °C | checked | plain RAK3172 (no -T, $5.99) is only rated -20..+85 °C. Pins in module_pins.md |
| U2 | 1 | 24-bit converter with amplifier | ADS1220IPWR | 2.30 | [checked, LCSC](https://www.lcsc.com/product-detail/C48263.html) | PGA to 128; input noise at gain 128: 0.09 µVrms at 20 SPS, 0.26 at 175 SPS, 0.34 at 330 SPS, 0.70 at 1000 SPS; SPI | checked | LCSC C48263, stock 9012; TI store $4.511, out of stock there |
| U3 | 1 | 16 MB memory for recordings | W25Q128JVSIQ | 2.10 | [checked, LCSC](https://www.lcsc.com/product-detail/C97521.html) | standby 10 typ/60 max µA; power-down 1 typ/20 max µA; read 8-15 mA @50 MHz; -40..+85 °C | checked | LCSC C97521, stock 0 (OUT OF STOCK); any pin-compatible 128 Mbit flash will do |
| U4 U10 | 2 | Switches: battery to the radar cable (slow start), 3.3 V to U5 | TPS22918 | 0.40 | [unverified, TI.com](https://www.ti.com/product/TPS22918) | 1.0-5.5 V; 2 A (from memory) | unverified | the page shows US$0.166 and 0.396 without a clear quantity |
| U5 U11 | 2 | RS-485 drivers: main box and radar box | SP3485EN-L/TR | 0.23 | [checked, LCSC](https://www.lcsc.com/product-detail/C8963.html) | 3.3 V; half duplex; 0.8-1 mA typical without load | checked | smallest order 2; no shutdown mode, so its supply is switched |
| D1 D11 | 2 | Surge protection for the RS-485 line | SM712-02HTG | 0.31 | [checked, LCSC](https://www.lcsc.com/product-detail/C172881.html) | -40..125 °C | checked | price is for 5 or more |
| U6 | 1 | Solar charger for LiFePO4 with power path | BQ25185DLHR | 1.69 | [checked, LCSC](https://www.lcsc.com/product-detail/C19725033.html) | LiFePO4 3.6/3.65 V by resistor; VIN 3.6-18 V; up to 1 A; battery Iq 4 typ/5 max µA; TJ -40..125 °C; TS hot/cold cut-off only | checked | LCSC C19725033, stock 11233; with a 10k B3435 NTC my calculation gives charge stop near +2 °C and resume near +6 °C, so it protects the cell but wastes sun on cold days |
| U7 | 1 | 3.3 V converter, always on | TPS63900DSKR | 1.00 | [checked, LCSC](https://www.lcsc.com/product-detail/C1518762.html) | 1.8-5.5 V in; 75 nA Iq; >400 mA out; TJ -40..125 °C operating | checked | LCSC C1518762, stock 7200; cannot supply the LD2413 740 mA peak without a large capacitor |
| U8 | 1 | 3.3 V converter in the radar box | TPS63802DLAR | 1.39 | [checked, TI.com](https://www.ti.com/product/TPS63802) | 1.3-5.5 V in; 1.8-5.2 V out; 2 A; 11 uA when idle | checked | OUT OF STOCK at TI |
| U9 | 1 | Quiet 3.0 V supply for the converter | TPS7A02 | 0.35 | [checked, TI.com](https://www.ti.com/product/TPS7A02) | 25 nA Iq; 200 mA | checked | - |
| C1 | 1 | Capacitor in the radar box, 2200 uF 10 V, rated to -40 C | - | 0.60 | unverified | - | - | ESTIMATE; size from calc/radar_supply.py |
| Q1 | 1 | Switch for the siren relay | AO3400A | 0.08 | [checked, LCSC](https://www.lcsc.com/product-detail/C20917.html) | 30 V N-channel transistor (from memory) | unverified | price is for 5 or more |
| F1 F2 | 2 | Gas discharge tubes: geophone cable, radar cable | 2036-09-SM-RPLF | 1.08 | [checked, LCSC](https://www.lcsc.com/product-detail/C720652.html) | 90 V; <2 pF; -55..+105 °C | checked | LCSC C720652, stock 9691 |
| D2 | 1 | Surge protection for the solar input | SMBJ12A | 0.15 | unverified | 12 V stand-off | unverified | the 6 V type whose price was checked is too low for the 8.5 V panel; price guessed from it (US$0.14) |
| BT1 | 3 | LiFePO4 cells, 6 Ah each, in parallel | 32700 6000 mAh 3.2 V | 5.41 | [checked, Little Red General Store](https://littleredgeneralstore.com/products/lifepo4-cylindrical-32700-cells-6000-mah-3-2-v-lfp) | 3.2 V 6.0 Ah; charge 0..60 °C ONLY; discharge -20..60 °C; ≥70% capacity at -20 °C; 1C curve at -20 °C sags to about 2.7-2.8 V, about 4400 mAh; 2000 cycles; 140 g | unverified | ratings are from a generic 32700-6.0Ah spec, not proven to be this seller's cell. -20 °C curve values read by eye from the chart |
| PV1 | 1 | Solar panel 6 V, 2 W | P126 (Adafruit 5366) | 20.95 | [checked, Adafruit](https://www.adafruit.com/product/5366) | Voc 8.51 V; Vp 7.28 V; 330 mA; ETFE; IP67 | checked | 5 W version 5367 $34.95 |
| ANT1 | 1 | Antenna 5.8 dBi with N connector | WRL-19274 | 29.95 | [checked, SparkFun](https://www.sparkfun.com/lora-fiberglass-antenna-type-n-5-8dbi-863-870mhz.html) | 5.8 dBi; 863-870 MHz; N male; 90 cm; VSWR ≤2.0 | checked | transmit power must be cut so ERP stays inside the local limit |
| W1 | 1 | Antenna lead inside the box | IPEX TO SMA | 1.06 | [checked, LCSC](https://www.lcsc.com/product-detail/C403729.html) | - | unverified | LCSC C403729, stock 200 |
| BOX1 BOX2 | 2 | Boxes: main and radar | FIT0723 | 9.90 | [checked, DFRobot](https://www.dfrobot.com/product-2154.html) | 168x120x55 mm; ABS -45..85 °C; IP65 in page title, IP68 in body text | checked | page contradicts itself on IP65/IP68: do a water test. Clear lid; UV resistance not stated |
| G1-G4 | 4 | Cable glands | 762 | 1.95 | [checked, Adafruit](https://www.adafruit.com/product/762) | - | unverified | PG-9 is product 761, same price |
| PCB | 1 | Board and assembly, share of an order of 5 | 100 x 80 mm, 2 layers | 11.50 | [unverified, JLCPCB](https://jlcpcb.com/help/article/pcb-assembly-price) | - | - | worked out from checked fees: (2.00 + 9.71 + 15 x 3.07) / 5; no quote obtained |
| misc | 1 | Resistors, capacitors, inductors, connectors, cell holder | - | 8.00 | unverified | - | - | ESTIMATE |

## Mounting, for each unit

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| mount | 1 | Post, brackets, 20 m cable, conduit, earth rod | - | 30.00 | unverified | - | - | ESTIMATE; buy locally |

## Cheaper choices, each instead of the part named

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| BM1 cheap | 1 | Geophone 4.5 Hz instead of BM1 | EG-4.5-II (SM-6 B-coil type) | 30.00 | [unverified, Alibaba / eBay](https://www.alibaba.com/product-detail/Vertical-Geophone-4-5Hz-sensor-seismic_1600427021608.html) | 28.8 V/(m/s); 375 ohm | unverified | middle of US$27.50-35 seen only in a search result. Needs new constants in sn_config.c and sn_seis.c |
| PV1 cheap | 1 | Panel 9 V 5.4 W instead of PV1 | FIT0330 | 5.50 | [checked, DFRobot](https://www.dfrobot.com/product-1005.html) | 9 V 0.6 A; Voc 10.8 V; storage temperature -20..60 °C; 265x175 mm | checked | low cold rating and no frame or weather rating beyond the word waterproof |
| ANT1 cheap | 1 | Quarter-wave antenna made from wire and an SMA socket | - | 2.00 | unverified | - | - | ESTIMATE; 4 dB less at each end |

## Options and second sources

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| A2 long | 1 | Level radar 80 GHz for bridges over 7 m, instead of A2 | SEN0676 | 59.00 | [checked, DFRobot](https://www.dfrobot.com/product-2959.html) | 3.5-5 V; 30 mA; 0.15-40 m; ±5 mm; beam ±3° with lens; UART Modbus RTU 115200; -45..+85 °C; no IP rating seen | checked | needs 3.5 V minimum, so a boost rail from one LiFePO4 cell; UART logic level not confirmed; peak current not stated |
| F3 | 1 | Antenna arrestor, for exposed ridges | Lightning arrestor N-M/N-F | 32.00 | [checked, RAK store](https://store.rakwireless.com/products/lightning-arrestor) | 0-2700 MHz; IP67 | checked | large against $150; L-com AL-NMNFB-9 $48.79; L-com LCSP1039 $16.59 search only |
| BM1 b | 1 | Second source for the geophone (4.5 Hz) | RTC 4.5HZ 375OHM vertical, "Elements Only" option | 92.00 | [checked, R.T. Clark](https://rtclark.com/product/rtc-4-5hz-375ohm-vertical-geophone/) | 4.5 Hz; 375 ohm (from product name); sensitivity, damping, mass, excursion and tilt NOT on page | checked | page shows only the range US$92-154 over 8 options; that the low end is the bare element is an inference. Page says in stock. 395 ohm version US$92-146 at https://rtclark.com/product/rtc-4-5hz-395ohm-vertical-geophone-2/ |
| U1 b | 1 | Second source for the radio module | Wio-E5 (317990687) | 6.89 | [checked, Seeed Studio](https://www.seeedstudio.com/LoRa-E5-Wireless-Module-p-4745.html) | STM32WLE5JC; 1.8-3.6 V; sleep 2.1 µA; RX 6.7 mA; TX 26 mA @14 dBm, 118 mA @22 dBm; -40..+85 °C | checked | US warehouse $7.99; page does not say clearly whether LE (14 dBm) or HF (22 dBm) |

## Gateway, one for each group

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| GW1 | 1 | Mobile modem LTE and 2G | A7670E Cat-1 HAT | 29.99 | [checked, Waveshare](https://www.waveshare.com/a7670e-cat-1-hat.htm) | LTE Cat-1 + 2G | checked | - |
| GW2 | 1 | Board of a unit without geophone and radar: radio, clock, charger | same board | 35.00 | unverified | - | - | sum of U1, U3, U6, U7, PCB, small parts |
| GW3 | 1 | Box, antenna, panel 5 W, 4 cells, clock DS3231 | - | 110.00 | unverified | - | - | ESTIMATE from the checked prices above |

## Gateway options

| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |
|---|---|---|---|---|---|---|---|---|
| GW4 | 1 | Satellite modem | RockBLOCK 9704 SMA | 279.95 | [checked, SparkFun](https://www.sparkfun.com/rockblock-9704-sma.html) | - | unverified | permission to run an Iridium terminal in Nepal: no information found |
| GW5 | 1 | Satellite air time, 64 KB prepaid, plus US$15 a month | IMT prepaid 64 KB | 29.00 | [checked, Ground Control](https://groundcontrol.com/products/iridium-messaging-transport-imt-pricing/) | plus $15.00 monthly access fee; minimum 25 bytes per session; valid 12 months | checked | postpaid from $17.00/month (0 KB), $25.00 (50 KB) |

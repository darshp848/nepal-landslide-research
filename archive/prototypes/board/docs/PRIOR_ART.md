> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Prior art: open boards that might be adapted for the valley alarm unit

Checked 2026-12-24. Public web only; no logins, nobody contacted.

**Marks**
- **[R]** = read on page (README, licence file, BOM, file listing or commit page of the project itself).
- **[S]** = search result only (GitHub search listing or web-search snippet; page not opened).
- **[J]** = our judgement, not a sourced fact.

**Limits of this check**
- No KiCad, Altium or EasyEDA project was opened in its editor. "Files are public" means the files are listed, not that they were test-opened or design-reviewed.
- GitHub file listings and commit pages were read through a page-summarising tool, and may be incomplete. READMEs, licence files and BOMs marked [R] were mostly read as raw text.
- "Lacks" means "not mentioned in the README, BOM or listing we read".
- Where a web address would show a private person's name, only the project name is given.

**Our list:** STM32WLE5 LoRa module (RAK3172-T, -40 C) / ADS1220 24-bit ADC for SM-24 geophone / RS-485 over 20 m / switched radar supply / LiFePO4 solar charger (BQ25185) / 16 MB SPI flash / siren output / one board for three roles.

## Overview

| # | Project | WLE5 | 24-bit geophone input | RS-485 | Switched sensor supply | Solar + LiFePO4 | SPI flash | Siren | Editable files public | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HydroNodeStation PCB 1.1 | yes (bare chip) | no | no | yes (3.3 V, 5 V) | BQ25185, but LiPo | no | no | yes, EasyEDA Pro | **reuse ideas; nearest usable base** |
| 2 | Solar-Powered-LoRaWAN-RS485-Gateway | yes (RAK3172) | no | yes | yes (boost) | solar, Li-ion | yes, 8 MB | no | yes, Altium | **no: no licence found.** Nearest block diagram |
| 3 | PicoLoRaHarvester | yes (RAK3172) | no | no | no | yes, but 100 mW max input | no (FRAM) | no | yes, KiCad | reuse an idea |
| 4 | SAPI | no | no | no | yes (3.3 V, 5 V) | solar, not LiFePO4 | no | no | yes, KiCad 9 | no as a board |
| 5 | Cryologger | no | no | not seen | not checked | no | not checked | no | yes, KiCad | no as a board |
| 6 | AnyShake Explorer | no | better: 32-bit, 3 channels | yes | no | no | no | no | yes, KiCad 9 | reuse an idea |
| 7 | ArduLora / RAK3172_CANOPUS | yes (RAK3172) | no | yes | yes | not on current README | not seen | no | schematic pictures only | no |
| 8 | LORA_Sensor (river level) | no (SAMD21) | no | yes | partly (magnet) | charger "in development" | not seen | no | folders listed, format not checked | no |
| 9 | Riverlabs loggers | no | no | not seen | not checked | not checked | not checked | no | none found (firmware only) | no |
| 10 | Raspberry Shake | no | yes, closed | not checked | no | no | not checked | no | **no, closed source** | no |

**No board found covers more than about half of the list, and none joins a geophone ADC to an STM32WLE5.**

---

## 1. HydroNodeStation, PCB 1.1 (closest legally usable board)

- **URLs opened:** https://github.com/TexhFexLabs/HydroNodeStation , `/tree/main/hardware/pcb-1.1`, `/commits/main`; raw README, BOM, LICENSE, doc/RELIABILITY.md
- **What it is [R]:** solar LoRaWAN weather and air-quality station.
- **Has [R]:** STM32WLE5CCU6 bare chip with 868 MHz balun and RF switch; **BQ25185 solar charger, the same part we chose**; MAX17048 fuel gauge; INA226 solar measurement; three TPS63900 buck-boost supplies, of which 5 V and one 3.3 V rail are switchable; 4 layers, 70 x 50 mm, 117 parts on one side; BOM with LCSC numbers. README says revision 2 has run in the field since October 2026.
- **Lacks [R, from BOM]:** 24-bit ADC, RS-485 transceiver, SPI flash, siren driver. Uses a 1S LiPo cell, not LiFePO4. Bare WLE5 chip, not the RAK module.
- **Files [R]:** public. EasyEDA Pro project (`.epro2`), schematic PDF, Gerber, BOM, pick-and-place. No KiCad version listed.
- **Licence [R]:** README: "Hardware: schematic, PCB, CAD | CERN-OHL-S v2, strongly reciprocal", and "Modified hardware designs have to be shared back under the same licence." The LICENSE file is the CERN-OHL-S v2 text. Firmware: MIT for own code.
- **Last update [R]:** 2026-12-14.
- **Verdict: reuse ideas.** If adapting were compulsory, start here.

**Two lessons for our own drawing, both from their documents [R]:**
1. **Charger CE pin must go to a GPIO.** "It has to be driven by a GPIO so the firmware can reset the charger's 6 hour safety timer. Without that, charging stops silently after six hours, which is fatal on a solar node." Their revision 1 had this fault.
2. **Fit a real battery thermistor.** Their TS/MR pin has a fixed 10 kOhm resistor, "so the charger does not measure battery temperature"; they say outdoor winter operation needs a battery NTC and a verified undervoltage path. This matters more to us in the cold [J].

TI's product page [R] (https://www.ti.com/product/BQ25185) confirms LiFePO4 support, with 3.6 V and 3.65 V among the settings chosen at the ILIM/VSET pin.

## 2. Solar-Powered-LoRaWAN-RS485-Gateway (closest block diagram, not usable)

- **URL opened:** GitHub repository Solar-Powered-LoRaWAN-RS485-Gateway (find it by name)
- **Has [R]:** RAK3172; S25FL064L SPI flash, 64 Mbit (8 MB); BQ24074 solar power-path charger; boost converter switched on only to power remote RS-485 sensors (12 V); THVD2419 RS-485 transceiver, described as +/-70 V fault protected; SM712 surge diodes; 120 ohm termination and bias resistors.
- **Lacks [R]:** geophone ADC, siren output, LiFePO4 (uses 3.7 V Li-ion). No test or field result in the README.
- **Files [R]:** Altium (`.SchDoc`, `.PcbDoc`, `.PrjPcb`).
- **Licence:** **none found** in the README or visible file list [R]; GitHub's search listing also shows none [S]. With no licence there is no permission to copy or modify.
- **Last update:** 2026-05-10 [S]. 5 commits [R].
- **Verdict: no.** Its part choices are a useful cross-check of our RS-485 section. Choose from the makers' datasheets and do not copy the drawing.

## 3. PicoLoRaHarvester

- **URLs opened:** https://github.com/h0lad/PicoLoRaHarvester , `/tree/master/pcb`
- **Has [R]:** RAK3172; NEH7100 harvester that accepts LiPo, LiFePO4 and LTO by solder bridge; optional FRAM; switched battery-voltage divider; SPI, I2C, UART connectors; about 50 x 45 mm. README reports that charging and the 3.0 V supply were verified on hardware.
- **Lacks [R]:** RS-485, 24-bit ADC, siren, SPI flash. Harvester input is "15 uW to 100 mW", too small for a unit with a radar and a siren [J].
- **Files [R]:** KiCad (`.kicad_sch`, `.kicad_pcb`, `.kicad_pro`).
- **Licence [R]:** README: "CERN-OHL-S-2.0"; LICENSE file is that text.
- **Last update:** 2026-08-31 [S].
- **Verdict: reuse an idea.** Useful KiCad example of a RAK3172 with its antenna connection. Copying its layout would bring the CERN-OHL-S duty with it.

## 4. SAPI (what it really is)

- **URLs opened:** GitHub repository SAPI_an_open_source_FEWS (find it by name) , `/tree/main/hardware/morpho-shield-v1.2`; raw README-en, hardware/README, docs/system-overview, CHANGELOG
- **What it is [R]:** *Sistema de Alerta Previo de Inundacoes*, a complete **flood early-warning system** from a master's project at the Federal Institute of Santa Catarina, Brazil: stations, gateway, web server, forecasts, e-mail and Telegram alerts. **It is not one LoRa gateway/sensor board**, which corrects what we were told. We assume this is the "SAPI" meant [J]; name and subject fit.
- **Hardware [R]:** two plug-on shields. (a) Morpho shield V1.2 for ST Nucleo boards: rain-gauge pulses, ultrasonic sensors, I2C, battery and panel voltage, switched 3.3 V and 5 V. (b) Arduino-size radio shield. Stations use STM32 BluePill or Nucleo boards. **The gateway is a bought LILYGO T-SIM7000G**, not an own board.
- **Lacks [R]:** STM32WLE5, 24-bit ADC, RS-485, on-board LiFePO4 charger, siren. Solar stations use lead-acid or Li-ion batteries. No low-temperature claim seen; the site is an urban stream in Florianopolis.
- **Files [R]:** KiCad 9, with Gerbers and BOM.
- **Licence [R]:** "Software: AGPL-3.0-or-later. Hardware (`hardware/`): CERN-OHL-S-2.0". Caution: third-party 3D models, symbols and footprints in the projects are excluded, and "Their licences were not individually verified."
- **Last update:** repository 2026-10-27 [S]; newest changelog entry seen 2026-09-25 [R].
- **Verdict: no as a board. Worth reading as a system:** signed radio packets (HMAC-SHA256), Wi-Fi with cellular failover, two alert layers, stations in operation since December 2024 [R].

## 5. Cryologger (cold regions)

- **URLs opened:** https://github.com/cryologger ; READMEs of `ice-tracking-beacon`, `glacier-velocity-tracker`, `automatic-weather-station`
- **Has [R]:** the beacon uses an Adafruit Feather M0 (SAMD21), RockBLOCK 9603 **Iridium satellite** modem, GNSS, and a 7.2 V 38 Ah **non-rechargeable** Li-SoCl2 battery. Very strong cold record: "temperatures below -45 C"; longest record 1,098 days on one battery. The glacier tracker uses a 12 V 48 Ah battery and 20 W panel.
- **Lacks [R]:** LoRa, geophone ADC, solar LiFePO4 charging (beacon has no solar), siren. RS-485 not seen.
- **Files [R]:** README: "KiCad PCB design files, Gerber files, and 3D-printable parts"; KiCad and Gerber folders are listed.
- **Licence [R], differs by repository:**
  - Beacon and glacier tracker: firmware "GNU General Public License v3.0", "hardware and documentation under Creative Commons Attribution-ShareAlike 4.0".
  - Weather station: hardware "CC BY-NC-SA 4.0", so **non-commercial only**.
- **Last update [R]:** beacon 2026-12-23; glacier tracker 2026-12-20; weather station 2024-05-03.
- **Verdict: no as a board.** Reuse the cold-field practice from its assembly, installation and deployment guides (listed, not read).

## 6. AnyShake Explorer (closest geophone front end)

- **URLs opened:** https://github.com/anyshake/explorer , `/tree/master/hardware`, `/commits/master`; raw README, LICENSE, BOM
- **Has [R]:** three 4.5 Hz geophone channels, ADS1262 32-bit ADC, six ADA4528-2 low-noise amplifiers, separate analogue +/-2.5 V supplies, MAX3485 RS-485, accelerometer, GNSS time.
- **Lacks [R]:** any radio, solar, battery charging, siren. MCU is STM32F103. Needs "9-12V DC @ ~50 mA", about 0.6 W continuous, heavy for a small solar unit [J].
- **Files [R]:** KiCad 9 (`.kicad_sch`, `.kicad_pcb`), Gerber, BOM.
- **Licence [R]:** "This software and its associated hardware designs are dual-licensed": AGPLv3 (commercial use allowed, source must be shared) or a paid commercial licence.
- **Last update [R]:** 2026-12-11.
- **Verdict: reuse an idea.** Study its input protection, filtering and analogue/digital ground split before drawing our ADS1220 section. Copying the circuit drawing could bring AGPLv3 duties.

## 7. ArduLora / RAK3172_CANOPUS

- **URL opened:** https://github.com/NamNamIoT/RAK3172_CANOPUS ; raw README, LICENSE, docs/Source_hardware.md
- **Has [R]:** RAK3172, RS-485, 5-24 V input, GPIO-switched sensor power, two 0-10 V inputs. Sold ready-made. A solar charger (LT4054, a Li-ion part) appears in search results for the earlier Canopus board [S].
- **Lacks [R]:** 24-bit ADC, LiFePO4 charging, siren. SPI flash not seen.
- **Files [R]:** schematics as **pictures only**. No editable schematic, PCB or Gerber seen in the visible listing.
- **Licence [R]:** MIT licence file. The repository is an Arduino library; whether MIT is meant to cover the board is not stated in what we read.
- **Last update:** 2026-09-19 [S].
- **Verdict: no** for adapting. **Useful as a bench board** to start RS-485 and LoRa firmware before our PCB exists [J].

## 8. LORA_Sensor (river water level)

- **URLs opened:** https://github.com/Alphatronique/LORA_Sensor , `/tree/main/transmitter`
- **Has [R]:** made for river level; SAMD21; LoRa module; RS-485 "for add custom sensor"; ultrasonic sensor; 18650 cell; 51.68 x 19.94 mm.
- **Lacks [R]:** STM32WLE5, 24-bit ADC, siren. Solar charger "in development".
- **Files [R]:** PCB, Schematic and Gerber folders listed; **format not checked**.
- **Licence [R]:** GPL-3.0 (LICENSE file).
- **Last update:** 2023-03-26 [S].
- **Verdict: no.** Different processor, tiny board, apparently dormant.

## 9. Riverlabs and FreeStation (river and weather loggers)

- **Riverlabs, opened:** https://github.com/ICHydro/riverlabs . The repository is **firmware** for ultrasonic and lidar loggers, some with LoRa or cellular [R]. **No PCB files seen** [R]; the technical-specification page gave error 404. Licence: "MIT License" file [R], in a firmware repository. Last update 2026-11-30 [R].
- **FreeStation, opened:** https://sites.google.com/site/freestationdot0rg/building . ESP32/Particle/Arduino loggers, including a water-level meter [R]. **No named licence on that page** [R]; its terms require keeping the FreeStation name and state "Any third party modifications to our open source designs must also be open sourced" [R]. PCB format not checked; boards said to be on OSHPark [S]. Last update not established.
- **Verdict: no** for both. Neither offers a matching board.

## 10. Raspberry Shake

- **URL opened:** https://raspberryshake.org/license/
- **Openness [R]:** "With the exception of rsudp, all Raspberry Shake hardware and software products are closed source." Reverse engineering "is strictly prohibited"; integration into products for resale needs written authorisation.
- **Files:** none public. Last update: not applicable.
- **Verdict: no.** Could serve as a bought reference instrument beside our geophone [J].

---

## Also seen, not contenders

| Project | Why not |
|---|---|
| soil-sensor-node (Innovotype) [R] | Solar + LiFePO4 + LoRa, but "The schematic, KiCad project and manufacturing files are not public" and "No licence is granted" |
| lora-ble-sensor-node [R] | KiCad 10, LiFePO4 + BQ25570, CERN-OHL-P v2 (permissive). But nRF52840, no RS-485, no geophone ADC, and "has not been fabricated yet" |
| ground-seismic-perimeter-mesh [R] | SM-24 geophone and LoRa, MIT, but built from bought modules; no PCB mentioned; geophone channel still on its to-do list |
| Geophysical Open Seismic Hardware [R] | 3-channel 24-bit ADC, KiCad, "TAPR Open Hardware License". Wired borehole array on a Teensy 4.0; no LoRa mentioned |
| Teapot BWLR1E [R] | RAK3172-class solar node, KiCad, MIT. LiPo; no RS-485 or geophone ADC found |
| rockfall-geophone-alarm [R] | Software only, MIT, synthetic data. Alarm logic (sensor health, DEGRADED state, trigger rules) is worth reading for the firmware |

## Why adapting is worse here [J]

Taking HydroNodeStation, the best legal base:

- **Kept:** charger, its measuring parts, some supplies.
- **To add:** geophone ADC with quiet analogue area, RS-485 with surge protection, radar supply, flash, siren driver, LiFePO4 setting, battery thermistor.
- **To replace:** bare radio chip and its antenna matching by the RAK module; environmental connectors; EasyEDA Pro source if we work in KiCad.
- **Effect:** the geophone input is the part most sensitive to layout, so placement and routing must be redone anyway. Little of the proven layout survives, so its field record would not carry over to our board.
- **Licence:** the adapted board would have to be shared under CERN-OHL-S v2. That is fine if we publish openly, but it removes the choice. Get proper advice before relying on this reading.

**What to do instead:** draw new around the module, taking circuits from the RAK and TI datasheets and reference designs. Use the projects above as a checklist, especially the two BQ25185 lessons in section 1.

## Answer in three lines

1. **Could one be adapted?** Technically yes: HydroNodeStation PCB 1.1 (STM32WLE5 + BQ25185, CERN-OHL-S v2); the closer block diagram, Solar-Powered-LoRaWAN-RS485-Gateway, shows no licence, so it cannot be used.
2. **Is adapting worse than drawing new?** Yes, in our judgement: geophone ADC, RS-485, flash, siren and LiFePO4 must all be added and the radio replaced, so almost the whole layout is redone while the share-alike duty stays.
3. **Recommendation:** draw new, reuse ideas (HydroNodeStation charger lessons, AnyShake geophone input, SAPI alert system, Cryologger cold practice), and note that this search covered about 30 minutes, so a closer board could still exist.

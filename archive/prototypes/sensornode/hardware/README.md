> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Hardware of one sensor unit

**Designed on paper. Nothing has been ordered, soldered or measured.** The numbers are in [NUMBERS.md](NUMBERS.md), every part with price and link in [PARTS.md](PARTS.md), the reasons in [DECISIONS.md](../docs/DECISIONS.md).

One unit has two parts:

- **Main box**, high on the bank, about 30 m from the channel: processor, radio, battery, geophone in the ground next to it.
- **Radar box**, above the water on a bridge, cable or rock ledge, on up to 20 m of cable. It is cheap (about US$30 with box and converter) and may be lost in a flood. The main box then still shakes, talks and reports "echo lost".

## Block diagram

```mermaid
flowchart LR
  subgraph RB["Radar box, above the water"]
    A2["A2 level radar 24 GHz<br/>LD2413, 0.15-10 m"]
    U8["U8 3.3 V converter<br/>+ C1 2200 uF"]
    U11["U11 RS-485 driver"]
    U8 --> A2
    U8 --> U11
    A2 -- "serial" --> U11
  end
  subgraph MB["Main box, on the bank"]
    U4["U4 switch"]
    U10["U10 switch"]
    U5["U5 RS-485 driver"]
    U2["U2 24-bit converter<br/>ADS1220, gain 8"]
    U1["U1 processor + LoRa radio<br/>RAK3172-T"]
    U3["U3 flash memory<br/>16 MB recordings"]
    U6["U6 solar charger<br/>BQ25185"]
    BT["BT1 3 LiFePO4 cells<br/>18 Ah"]
    U7["U7 3.3 V, always on"]
    U9["U9 quiet 3.0 V"]
    Q1["Q1 siren output"]
  end
  BM["BM1 geophone SM-24<br/>buried, 10 Hz"] -- "2 wires, F1" --> U2
  PV["PV1 solar panel 2 W"] --> U6
  BT <--> U6
  U6 --> U7
  U6 --> U4
  U7 --> U1
  U7 --> U3
  U7 --> U10 --> U5
  U7 --> U9 --> U2
  U4 -- "power, 20 m cable" --> U8
  U11 -- "data, same cable, F2" --> U5
  U5 --> U1
  U2 --> U1
  U1 --> U3
  U1 --> Q1
  U1 --> ANT["ANT1 antenna<br/>866 MHz"]
  Q1 -.-> SIR["siren with its own battery<br/>(not part of this design)"]
  ANT -. "other units, gateway" .-> GW["Gateway: same board<br/>+ mobile or satellite modem"]
```

## Pin map of U1 (RAK3172-T)

Pad numbers and functions are checked against the RAK data sheet and table 20 of the STM32WLE5 data sheet.

| Pad | Pin | Used for | Goes to | Remarks |
|---|---|---|---|---|
| 13 | PA7 | SPI data out | U2 DIN, U3 DI | **U2 needs SPI mode 1, U3 mode 0 or 3:** change the mode between them |
| 14 | PA6 | SPI data in | U2 DOUT, U3 DO | |
| 15 | PA5 | SPI clock | U2 SCLK, U3 CLK | 4 MHz or less for U2 |
| 16 | PA4 | select U2 | U2 CS | 100 kohm to 3.3 V |
| 29 | PA0 | "sample ready", interrupt | U2 DRDY | 173 times a second, can wake the processor |
| 6 | PA1 | select U3 | U3 CS | 100 kohm to 3.3 V |
| 4 | PB6 | serial out | U5 DI | 115200 baud. **Set low while the radar is off**, or it feeds U5 through its input |
| 5 | PB7 | serial in | U5 RO | internal pull-up only while the radar is on |
| 19 | PA8 | direction | U5 DE and RE | low = listen. The LD2413 talks by itself; the SEN0676 must be asked |
| 20 | PA9 | radar on | U4 ON and U10 ON | 100 kohm to ground: off after a reset |
| 25 | PA10 | siren | gate of Q1 | 100 kohm to ground: off after a reset |
| 32 | PB3 | battery voltage | divider 1 Mohm / 1 Mohm, 100 nF | from the cell itself, before U6. Measure while the radio is quiet |
| 30 | PB5 | charger state | U6 STAT1 | open drain, pull-up inside U1 |
| 27 | PB12 | test button | to ground | has 10 kohm to 3.3 V inside the module |
| 26 | PB2 | lamp | LED, 2.2 kohm | only while the button is pressed |
| 1, 2 | PA3, PA2 | service port | header | also loads new firmware |
| 7, 8, 22 | PA13, PA14, NRST | debugger | header | |
| 21 | PH3 | start mode | jumper | open in use |
| 3, 9, 10, 31 | PA15, PA12, PA11, PB4 | free | header | I2C on 9 and 10 for later sensors |

## Circuits that need care

**Geophone input.**
Geophone, then F1 (gas tube), then 1 kohm in each wire, then clamp diodes with low leakage, then U2 inputs AIN0 and AIN1. The 1 kohm damping resistor sits directly across the geophone wires.
AIN1 is held at 1.5 V by two 15 kohm resistors from the 3.0 V supply with 10 uF to ground. A 100 nF capacitor between the inputs keeps radio signals out.
**The test current (50 uA) comes out of AIN2 through its own 1 kohm to the geophone wire, not out of AIN0.** Otherwise the protection resistor is measured as part of the coil.

| Check | Value | Limit |
|---|---|---|
| Middle voltage of the inputs | 1.5 V | 1.22 to 1.78 V at gain 8 and full signal (data sheet, equations 12 and 13, 3.0 V supply) |
| Same during the coil test | 1.88 V | 2.74 V at most for the 14 mV of the test |
| Pin AIN2 during the coil test | about 1.94 V | 2.1 V (3.0 V minus 0.9 V) |

**Radar supply.** U4 passes the battery voltage to the cable. U8 makes 3.3 V **inside the radar box**, next to C1, because the radar draws up to 740 mA for about 2 ms in each cycle. See "Radar supply through the cable" in NUMBERS.md.
U4 must start slowly (about 10 ms), or C1 pulls more than 1 A at every start.
**U5 gets its supply from U7 through its own switch U10, not from U4:** in the sun U6 raises the battery line to 4.5 V, too much for U5 and for the processor behind it.

**Radar settings.** As sold the LD2413 looks only up to 7.5 m and reports 0 until it has been calibrated. Set 10 m, a cycle of 160 ms and the threshold once with the maker's program, at the bench.

**Battery.** U6 cuts the cells off at 3.0 V, within 60 microseconds. So the firmware warns at 3.20 V and says goodbye at 3.10 V. The cells may not be charged below 0 C; U6 stops near +2 C with a 10 kohm sensor (NCP15XH103) taped to them. Cells in parallel must have the same voltage when they are joined.
U6 turns the spare voltage of the panel into heat, up to about 1.3 W in full sun, and slows down by itself when it gets hot. Give it copper on the board and shade the box.

**Bridges over 7 m.** Use the 80 GHz radar SEN0676 (0.15-40 m). It needs 3.5 to 5 V: set U8 to 4.2 V. Its serial voltage level is not confirmed: measure it first.

## Water, cold and lightning

| Danger | Protection | What stays open |
|---|---|---|
| Rain, spray | Box with seal, glands facing down, drip loop in each cable, lacquer on the board, bag of drying salt | The maker's page says both IP65 and IP68 for the same box: test it in water (bench test B8) |
| Radar window | The box itself is ABS plastic, which 24 GHz radar can pass | Loss not measured (B4). Snow or ice on the lid: not solved |
| Cold | All chips and the radar: -40 C. Geophone: -40 C | Cells: rated for use down to -20 C only |
| Tilt | Geophone works up to 10 degrees off vertical. The coil test every 6 h finds a stuck mass | A tilted radar box is only seen as a wrong or lost distance |
| Lightning nearby | F1 and F2, D1 and D11 on the data wires, D2 at the panel, one short earth connection for all, rod in the ground | **A direct strike destroys the unit.** The 20 m cable joins two earth points and has no isolation |
| Antenna | On exposed ridges the option F3 (US$32) | Left out of the basic price |
| Flood | Main box above the highest level expected; the radar box may be lost | Height comes from the site study, not from this design |

## Gateway

One for each group, where mobile signal exists and the flow cannot reach: the same board without geophone and radar, more battery, a clock chip (DS3231), and a mobile modem.
The modem is the largest user, so the 30 days without sun **have not been worked out for the gateway**.

- Mobile only: about US$175. On 26 August 2026 the flood damaged 83 Nepal Telecom towers and 27 Ncell sites ([Kathmandu Post](https://kathmandupost.com/national/2026/09/03/bhotekoshi-floods-expose-gaps-in-nepal-s-emergency-communications)).
- With satellite as second way: about US$280 more, plus US$15 a month and air time. **Whether an Iridium terminal may be used in Nepal is unverified.**
- **The siren output works without the gateway.** Each unit decides from the votes it hears by radio.

## Radio rules

865-868 MHz needs no licence of its own in Nepal, is shared, and may not be used as a "backhaul" link ([NTA policy 2080](https://www.nta.gov.np/uploads/contents/Radio-Frequency-Policy-2080-English.pdf), schedule 4 and clause 7.4.3).
Whether passing messages from unit to unit counts as backhaul must be asked. Radio equipment needs type approval. No power limit was found in the text, so ask for that too; the firmware should start at +14 dBm.

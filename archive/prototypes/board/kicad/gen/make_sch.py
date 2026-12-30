"""Draws the schematic. Run: python3 gen/make_sch.py   (from board/kicad)"""
import os, json
from sch import Sheet, ROOT, PRJ, f, fx, uid
from symlib import library
from parts_data import M

OUT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))

# ================================================================ 1 power
s = Sheet("power", "Power: panel, cells, charger, 3.3 V, quiet 3.0 V", 2, "A3w", M)
s.frame(12, 22, 192, 112, "Panel, charger and cells")
s.part("U6", "BQ25185", 120, 50)
s.part("J1", "CONN_SOLAR", 24, 41)
yi = s.p("U6", "IN")[1]                                       # 40
s.w(s.p("J1", 1), (59, yi)); s.w(s.p("J1", 2), (33, 42)); s.power("GND", 33, 42)
s.shunt("D1", "TVS", 46, yi); s.part("D2", "D", 62, yi, 180); s.w((65, yi), s.p("U6", "IN")); s.loc("PV_IN", 50, yi); s.loc("PV_D", 72, yi)
s.shunt("C1", "C", 85, yi); s.flag(94, yi)
s.part("J3", "CONN_NTC", 24, 53); yt = s.p("U6", "TS/MR")[1]
s.w(s.p("J3", 1), (55, yt)); s.part("R55", "R", 58, yt); s.w((61, yt), s.p("U6", "TS/MR")); s.loc("CHG_NTC", 38, yt); s.w(s.p("J3", 2), (33, 54)); s.power("GND", 33, 54); s.loc("CHG_TS", 64, yt)
y = s.p("U6", "ILIM/VSET")[1]; s.w((78, y), s.p("U6", "ILIM/VSET")); s.shunt("R1", "R", 78, y); s.loc("CHG_VSET", 80, y)
y = s.p("U6", "ISET")[1]; s.w((98, y), s.p("U6", "ISET")); s.shunt("R2", "R", 98, y); s.w((92, y), (98, y)); s.part("TP12", "TP", 92, y, 180); s.loc("CHG_ISET", 98, y)
y = s.p("U6", "SYS")[1]; s.w(s.p("U6", "SYS"), (186, y)); s.shunt("C3", "C", 172, y); s.part("TP2", "TP", 179, y); s.power("SYS", 186, y)
x, y = s.p("U6", "STAT1"); s.w((x, y), (135, y)); s.lab("CHG_STAT1", 135, y)
x, y = s.p("U6", "STAT2"); s.w((x, y), (137, y)); s.part("TP11", "TP", 137, y, 270, tx=(3.5, -0.4)); s.loc("CHG_STAT2", 131, y)
x, y = s.p("U6", "CE"); s.w((x, y), (163, y)); s.shunt("R4", "R", 160, y); s.lab("CHG_OFF", 163, y)
x, y = s.p("U6", "BAT"); s.w((x, y), (139, y), (139, 80)); 
x, y = s.p("U6", "GND"); s.w((x, y), (134, y), (134, y + 2), s.p("U6", "EP")); s.power("GND", 134, y + 2)
s.part("J2", "CONN_CELLS", 24, 81)
s.w(s.p("J2", 1), (45, 80)); s.w(s.p("J2", 2), (33, 82)); s.power("GND", 33, 82); s.loc("BAT_IN", 34, 80)
s.part("F1", "FUSE", 48, 80); s.w((51, 80), (67, 80)); s.loc("BAT_F", 54, 80)
s.part("Q1", "PMOS", 71, 80, tx=(4, 3)); s.shunt("R3", "R", 71, 84); s.loc("BAT_G", 71, 84)
s.w((75, 80), (150, 80)); s.part("TP1", "TP", 84, 80); s.shunt("C2", "C", 95, 80); s.power("VBAT", 105, 80); s.flag(115, 80)
s.part("R5", "R", 150, 83, 270); s.part("R6", "R", 150, 89, 270); s.power("GND", 150, 92)
s.w((150, 86), (165, 86)); s.shunt("C5", "C", 160, 86); s.lab("VBAT_SENSE", 165, 86)
s.note("A linear charger for one LiFePO4 cell, 3.6 V, 0.5 A.\nJ3: 10 kohm sensor taped to the cells. Without it nothing is charged. R55: below 90 mV for 10 s the chip\nwould take the sensor for its off button and switch the unit off at sunset; that now needs 69 C.\nCE: the processor pulses it high once a day to restart the 6 h timer,\nand holds it high when the box is above 50 C.", 90, 97)
s.note("Reversed panel: D2 blocks, D1 conducts.\nReversed cells: Q1 stays open.\nF1: 18 Ah of cells can melt a track.", 12, 97)
s.frame(198, 22, 320, 72, "3.3 V, always on (75 nA idle)")
s.part("U7", "TPS63900", 246, 50)
x, y = s.p("U7", "VIN"); s.power("SYS", 208, y); s.w((208, y), (x, y)); s.shunt("C4", "C", 217, y)
s.w((233, y), (233, y + 2), s.p("U7", "EN"))
x, y = s.p("U7", "SEL"); s.w((x, y), (232, y), (232, y + 4), s.p("U7", "CFG2")); s.w(s.p("U7", "CFG1"), (232, y + 2)); s.power("GND", 232, y + 4)
x, y = s.p("U7", "CFG3"); s.w((x, y), (224, y)); s.shunt("R7", "R", 224, y); s.loc("V33_CFG", 224, y)
x, y = s.p("U7", "VOUT"); s.w((x, y), (314, y)); s.shunt("C6", "C", 279, y); s.shunt("C7", "C", 292, y); s.part("TP3", "TP", 304, y); s.power("+3V3", 314, y)
x, y = s.p("U7", "LX1"); s.w((x, y), (267, y)); s.part("L1", "L", 267, y + 3, 270); s.w((267, y + 6), s.p("U7", "LX2")); s.loc("V33_LX1", 257, y); s.loc("V33_LX2", 257, y + 6)
x, y = s.p("U7", "GND"); s.w((x, y), (259, y), (259, y + 2), s.p("U7", "EP")); s.power("GND", 259, y + 2)
s.frame(198, 78, 320, 112, "Quiet 3.0 V for the geophone converter")
s.part("U9", "TPS7A0230", 250, 90)
x, y = s.p("U9", "IN"); s.power("+3V3", 206, y); s.w((206, y), (211, y)); s.part("R8", "R", 214, y); s.w((217, y), (x, y)); s.shunt("C8", "C", 226, y); s.flag(233, y); s.loc("LDO_IN", 219, y)
s.w((239, y), (239, y + 4), s.p("U9", "EN"))
x, y = s.p("U9", "OUT"); s.w((x, y), (300, y)); s.shunt("C9", "C", 275, y); s.part("TP4", "TP", 288, y); s.power("+3V0A", 300, y)
s.nc(s.p("U9", "NC")); x, y = s.p("U9", "GND"); s.w((x, y), (261, y)); s.power("GND", 261, y)
s.frame(12, 118, 192, 152, "Ground signs")
s.power("GND", 30, 136); s.flag(30, 136); s.w((30, 136), (42, 136)); s.part("TP13", "TP", 42, 136); s.w((42, 136), (52, 136)); s.part("TP14", "TP", 52, 136); s.w((52, 136), (62, 136)); s.part("TP15", "TP", 62, 136)
s.note("The four flags on this drawing only tell the checking program\\nthat a net is fed through a diode, a resistor or a connector.", 80, 132)
power = s

# ================================================================ 2 processor
s = Sheet("processor", "Processor with radio, recorder memory, service", 3, "A3w", M)
s.frame(12, 22, 100, 118, "Service, debugger, clock")
s.part("J9", "CONN_SERVICE", 26, 42)
for k, n in enumerate(["GND", "+3V3", "SVC_RX", "SVC_TX", "BOOT0", "NRST"]):
    x, y = s.p("J9", k + 1)
    if n == "GND":
        s.w((x, y), (x + 3, y)); s.power("GND", x + 3, y, 90)
    elif n == "+3V3":
        s.w((x, y), (x + 9, y)); s.power("+3V3", x + 9, y, 270)
    elif n.startswith("SVC"):
        s.w((x, y), (x + 14, y)); s.loc(n + "_J9", x + 1, y); q = {"SVC_RX": "R56", "SVC_TX": "R57"}[n]; s.part(q, "R", x + 17 + (12 if q == "R57" else 0), y)
        s.w((x + 14, y), (x + 26, y)) if q == "R57" else s.w((x + 20, y), (x + 32, y))
        s.lab(n, x + 32, y)
    else:
        s.lab(n, x, y)
s.part("J10", "CONN_SWD", 40, 68)
x, y = s.p("J10", "VTref"); s.w((x, y), (x - 6, y)); s.power("+3V3", x - 6, y)
s.w(s.p("J10", 3), (27, s.p("J10", 3)[1]), (27, s.p("J10", 9)[1]), s.p("J10", 9)); s.w(s.p("J10", 5), (27, s.p("J10", 5)[1])); s.power("GND", 27, s.p("J10", 9)[1])
s.lab("SWDIO", *s.p("J10", "SWDIO")); s.lab("SWCLK", *s.p("J10", "SWCLK")); s.lab("NRST", *s.p("J10", "RESET"))
s.nc(s.p("J10", "KEY"), s.p("J10", "SWO"), s.p("J10", "NC"))
s.part("J11", "CONN_I2C", 26, 98)
x, y = s.p("J11", 1); s.w((x, y), (x + 3, y)); s.power("GND", x + 3, y, 90)
x, y = s.p("J11", 2); s.w((x, y), (x + 9, y)); s.power("+3V3", x + 9, y, 270)
x, y = s.p("J11", 3); s.w((x, y), (66, y)); s.lab("I2C_SCL", 66, y); s.pull("R37", "R", 52, y, "+3V3")
x, y = s.p("J11", 4); s.w((x, y), (66, y)); s.lab("I2C_SDA", 66, y); s.pull("R38", "R", 60, y, "+3V3") if False else None
s.part("R38", "R", 60, y + 3, 270); s.power("+3V3", 60, y + 6, 180)
s.note("J9 loads new firmware (JP1 closed at reset) and joins the\ngateway computer: 3.3 V signals, pin 2 not joined to it. R56, R57: no feeding of a dead board.\nJ11: clock chip DS3231 of the gateway, later sensors.", 14, 112, 1.1)
s.frame(104, 22, 224, 118, "RAK3172-T: STM32WLE5 and LoRa radio in one module, -40 C")
s.part("U1", "RAK3172-T", 166, 66)
x, y = s.p("U1", "VDD"); s.w((114, y), (x, y)); s.power("+3V3", 114, y); s.shunt("C19", "C", 122, y); s.shunt("C20", "C", 134, y)
x, y = s.p("U1", "NRST"); y1 = y
s.lab("NRST", x, y, 180); s.lab("BOOT0", *s.p("U1", "BOOT0"), 180)
for pn, net in (("PA13 SWDIO", "SWDIO"), ("PA14 SWCLK", "SWCLK"), ("PA2", "SVC_TX"), ("PA3", "SVC_RX"), ("PA12", "I2C_SCL"), ("PA11", "I2C_SDA"), ("PB12", "BUTTON"), ("PA10", "LED_N")):
    s.lab(net, *s.p("U1", pn), 180)
for pn, net in (("RF", "RF_MOD"), ("PA5", "SPI_SCK_M"), ("PA7", "SPI_MOSI"), ("PA6", "SPI_MISO"), ("PA4", "ADC_CS"), ("PA0", "ADC_DRDY"), ("PA1", "FLASH_CS"), ("PB6", "RS485_TX"), ("PB7", "RS485_RX"),
                ("PA8", "RS485_DE"), ("PA9", "RADAR_ON"), ("PA15", "RADAR_FAULT"), ("PB3", "VBAT_SENSE"), ("PB5", "CHG_STAT1"), ("PB4", "CHG_OFF"), ("PB2", "SIREN_ON")):
    s.lab(net, *s.p("U1", pn))
g = [s.p("U1", n) for n in (11, 17, 18, 23, 28)]
for a, b in zip(g, g[1:]):
    s.w((g[0][0] - 3, a[1]), (g[0][0] - 3, b[1]))
for q in g:
    s.w(q, (g[0][0] - 3, q[1]))
s.power("GND", g[0][0] - 3, g[-1][1])
s.note("After a reset PA15 and PB4 pull up weakly and PA9, PA10 are used by the\nmaker's loader: so the siren sits on PB2, which stays off in every case.", 112, 105, 1.1)
s.frame(228, 22, 320, 62, "Recorder memory 16 MB")
s.part("U3", "W25Q128JVS", 268, 44)
s.w((240, s.p("U3", 1)[1]), s.p("U3", 1)); s.pull("R39", "R", 247, s.p("U3", 1)[1], "+3V3"); s.lab("FLASH_CS", 240, s.p("U3", 1)[1], 180)
s.lab("SPI_SCK", *s.p("U3", 6), 180); s.lab("SPI_MOSI", *s.p("U3", 5), 180); s.lab("SPI_MISO", *s.p("U3", 2), 180)
x, y = s.p("U3", 8); s.w((x, y), (300, y)); s.shunt("C22", "C", 294, y); s.power("+3V3", 300, y)
s.w(s.p("U3", 3), (281, y + 2), (281, y)); s.w(s.p("U3", 7), (281, y + 4), (281, y + 2)); x, y = s.p("U3", 4); s.w((x, y), (x + 2, y)); s.power("GND", x + 2, y)
s.frame(228, 66, 320, 118, "Start, button, lamp, clock line")
s.w((238, 84), (252, 84)); s.pull("R34", "R", 238, 84, "+3V3"); s.shunt("C21", "C", 238, 84); s.lab("NRST", 252, 84)
s.part("JP1", "CONN_BOOT", 276, 83); x, y = s.p("JP1", 1); s.w((x, y), (302, y)); s.shunt("R35", "R", 296, y); s.lab("BOOT0", 302, y)
x, y = s.p("JP1", 2); s.w((x, y), (x + 3, y)); s.power("+3V3", x + 3, y, 180)
s.w((238, 100), (242, 100)); s.power("+3V3", 238, 100); s.part("R36", "R", 245, 100); s.w((248, 100), (253, 100)); s.part("D9", "LED", 256, 100, 180); s.w((259, 100), (262, 100)); s.lab("LED_N", 262, 100); s.loc("LED_A", 248, 100)
s.power("GND", 280, 100); s.w((280, 100), (285, 100)); s.part("SW1", "SW", 288, 100); s.w((291, 100), (296, 100)); s.lab("BUTTON", 296, 100)
s.lab("SPI_SCK_M", 246, 112, 180); s.part("R33", "R", 249, 112); s.lab("SPI_SCK", 252, 112)
proc = s

# ================================================================ 3 geophone
s = Sheet("geophone", "Geophone input: protection, damping, test current, 24-bit converter", 4, "A3w", M)
s.frame(12, 22, 320, 152, "Four wires to the coil: two measure, two carry the test current")
Lt, Lp, Ln, Lb = 46, 70, 94, 118
s.part("J4", "CONN_GEO", 22, 82)
x, y = s.p("J4", 1); s.w((x, y), (36, y), (36, Lp)); s.w((36, Lp), (109, Lp))
x, y = s.p("J4", 2); s.w((x, y), (44, y), (44, Ln)); s.w((44, Ln), (109, Ln))
x, y = s.p("J4", 3); s.w((x, y), (33, y)); s.power("EARTH", 33, y)
s.part("GDT2", "GDT3", 54, 82, 270, tx=(-8.5, -6)); s.w((54, Lp), (54, 77)); s.w((54, 87), (54, Ln)); s.w((50, 82), (48, 82)); s.power("EARTH", 48, 82)
s.w((70, Lp), (70, 79)); s.part("R22", "R", 70, 82, 270); s.w((70, 85), (70, Ln))
s.loc("GEO_P", 58, Lp); s.loc("GEO_N", 58, Ln)
s.w((86, Lp), (86, Lt), (109, Lt)); s.w((86, Ln), (86, Lb), (109, Lb))
for lane, r, d, r2, n1, in ((Lt, "R25", "D7", "R29", "GEO_T1"), (Lp, "R23", "D5", "R27", "GEO_P1"), (Ln, "R24", "D6", "R28", "GEO_N1"), (Lb, "R26", "D8", "R44", "GEO_B1")):
    s.part(r, "R", 112, lane); s.w((115, lane), (149, lane)); s.loc(n1, 117, lane)
    s.part(d, "BAV199", 132, lane, tx=(2, 2)); s.power("+3V0A", 132, lane - 6); s.power("GND", 132, lane + 6)
    s.part(r2, "R", 152, lane)
s.part("U2", "ADS1220PW", 240, 76)
xa, ya = s.p("U2", "AIN2"); s.w((155, Lt), (206, Lt), (206, ya), (xa, ya)); s.loc("AIN2", 158, Lt)
xa, ya = s.p("U2", "AIN0"); s.w((155, Lp), (200, Lp), (200, ya), (xa, ya)) if ya != Lp else s.w((155, Lp), (xa, ya)); s.loc("AIN0", 158, Lp)
xb, yb = s.p("U2", "AIN1"); s.w((155, Ln), (206, Ln), (206, yb), (xb, yb)); s.loc("AIN1", 158, Ln)
s.w((166, Lp), (166, 79)); s.part("C13", "C", 166, 82, 270); s.w((166, 85), (166, Ln))
s.shunt("C14", "C", 180, Lp); s.shunt("C15", "C", 180, Ln)
s.part("TP6", "TP", 192, Lp); s.part("TP7", "TP", 192, Ln)
s.w((155, Lb), (186, Lb)); s.shunt("R31", "R", 170, Lb); s.pull("R30", "R", 170, Lb, "+3V0A"); s.shunt("C16", "C", 181, Lb); s.part("TP5", "TP", 186, Lb); s.loc("VMID", 158, Lb)
s.nc(s.p("U2", "AIN3"), s.p("U2", "REFP0"), s.p("U2", "REFN0"))
x, y = s.p("U2", "AVSS"); s.w((x, y), (x - 3, y)); s.power("GND", x - 3, y)
x, y = s.p("U2", "AVDD"); s.w((x, y), (256, y), (256, 52), (290, 52)); s.shunt("C17", "C", 272, 52); s.power("+3V0A", 290, 52)
x, y = s.p("U2", "DVDD"); s.w((x, y), (306, y)); s.shunt("C18", "C", 296, y); s.power("+3V3", 306, y)
x, y = s.p("U2", "~{CS}"); s.w((x, y), (264, y)); s.lab("ADC_CS", 264, y)
s.lab("ADC_CS", 262, 112, 180); s.w((262, 112), (270, 112)); s.pull("R32", "R", 270, 112, "+3V3")
for n, l in (("SCLK", "SPI_SCK"), ("DIN", "SPI_MOSI"), ("DOUT", "SPI_MISO")):
    x, y = s.p("U2", n); s.w((x, y), (264, y)); s.lab(l, 264, y)
x, y = s.p("U2", "~{DRDY}"); s.w((x, y), (288, y)); s.lab("ADC_DRDY", 288, y); s.part("TP8", "TP", 284, y, 180)
x, y = s.p("U2", "CLK"); s.w((x, y), (255, y), (255, y + 2), s.p("U2", "DGND")); s.power("GND", 255, y + 2)
s.note("GDT2 fires at about 90 V, the 1 kohm resistors carry the rest for some microseconds, the diodes clamp to the quiet supply.\n"
       "Geophone SM-24: 375 ohm coil. R22 = 1 kohm gives damping 0.69. For a 4.5 Hz type choose R22 again.\n"
       "Coil test: 50 uA leaves at AIN2, crosses R29, R25 and the coil and returns through R26, R44 into VMID. No test current flows in R23, R24, R27, R28,\n"
       "so the converter sees the coil alone. Returning it at AIN1 instead, as first planned, would have added 1 kohm and called every geophone broken.", 14, 134)
geo = s

# ================================================================ 4 cable to the radar
s = Sheet("cable", "Cable to the radar box: limited supply and RS-485", 5, "A3w", M)
s.frame(12, 22, 320, 66, "Radar supply: a torn, shorted cable must not stop the unit")
s.part("U4", "TPS2553", 80, 44)
x, y = s.p("U4", "IN"); s.power("SYS", 48, y); s.w((48, y), (x, y)); s.power("SYS", 28, 34); s.shunt("C29", "C", 28, 34)
x, y = s.p("U4", "EN"); s.w((44, y), (x, y)); s.lab("RADAR_ON", 44, y, 180); s.shunt("R11", "R", 52, y)
x, y = s.p("U4", "FAULT"); s.lab("RADAR_FAULT", x, y, 180)
s.w((30, 58), (36, 58)); s.lab("RADAR_FAULT", 30, 58, 180); s.pull("R12", "R", 36, 58, "+3V3")
x, y = s.p("U4", "OUT"); s.w((x, y), (125, y)); s.shunt("C10", "CP", 112, y); s.loc("RADAR_SW", 92, y); s.part("D14", "D", 128, y, 180); s.w((131, y), (134, y)); s.loc("RADAR_D", 131, y); s.part("R10", "R", 137, y); s.w((140, y), (174, y)); s.shunt("D3", "TVS", 150, y); s.part("TP9", "TP", 162, y); s.lab("RADAR_V", 174, y)
x, y = s.p("U4", "ILIM"); s.w((x, y), (97, y)); s.shunt("R9", "R", 97, y); s.loc("RADAR_ILIM", 91, y)
x, y = s.p("U4", "GND"); s.w((x, y), (91, y)); s.power("GND", 91, y)
s.note("U4 holds the current at 475 to 565 mA. The first plan had a plain switch: a short would have drawn over 3 A,\n"
       "the charger chip would have cut off the cells after a few tries and stayed off until the sun shone.\n"
       "The limit also charges the 4400 uF in the radar box gently. FAULT tells the processor that the cable is shorted.\nD14: U4 conducts backwards for some ms; a surge on the cable would lift SYS above the 5.5 V that U6 stands.", 190, 34)
s.frame(12, 70, 320, 140, "Data on the same cable")
s.part("U10", "TPS22918", 60, 90)
x, y = s.p("U10", "VIN"); s.power("+3V3", 38, y); s.w((38, y), (x, y)); s.shunt("C11", "C", 44, y) if False else None
s.lab("RADAR_ON", *s.p("U10", "ON"), 180)
x, y = s.p("U10", "VOUT"); s.w((x, y), (106, y)); s.w(s.p("U10", "QOD"), (71, y + 2), (71, y)); s.nc(s.p("U10", "CT")); s.shunt("C12", "C", 82, y); s.part("TP10", "TP", 90, y); s.power("+3V3_485", 106, y)
x, y = s.p("U10", "GND"); s.w((x, y), (71, y)); s.power("GND", 71, y)
s.power("+3V3", 24, 87); s.shunt("C11", "C", 24, 87)
s.part("U5", "THVD2450", 130, 116)
x, y = s.p("U5", "RO"); s.w((100, y), (x, y)); s.part("R19", "R", 97, y); s.w((94, y), (60, y)); s.lab("RS485_RX", 60, y, 180); s.loc("RS485_RO", 105, y)
y2 = s.p("U5", "~{RE}")[1]; s.w(s.p("U5", "~{RE}"), (116, y2), (116, y2 + 2), s.p("U5", "DE")); s.w((116, y2 + 2), (90, y2 + 2)) ; s.part("R20", "R", 87, y2 + 2); s.w((84, y2 + 2), (60, y2 + 2)); s.lab("RS485_DE", 60, y2 + 2, 180); s.loc("RS485_DIR", 105, y2 + 2)
x, y = s.p("U5", "DI"); s.w((x, y), (116, y), (116, y + 5), (90, y + 5)); s.part("R18", "R", 87, y + 5); s.w((84, y + 5), (60, y + 5)); s.lab("RS485_TX", 60, y + 5, 180); s.loc("RS485_DI", 91, y + 5)
s.lab("RS485_DE", 24, 128, 180) if False else None
s.w((104, y2 + 2), (104, y2 + 8)); s.w((104, y2 + 8), (104, y2 + 12)); s.shunt("R21", "R", 104, y2 + 12)
x, y = s.p("U5", "VCC"); s.w((x, y), (142, y)); s.power("+3V3_485", 142, y)
x, y = s.p("U5", "GND"); s.w((x, y), (141, y)); s.power("GND", 141, y)
xa, ya = s.p("U5", "A"); xb, yb = s.p("U5", "B")
La, Lb = 108, 124
s.w((xa, ya), (148, ya), (148, La), (187, La)); s.w((xb, yb), (148, yb), (148, Lb), (187, Lb))
s.pull("R13", "R", 156, La, "+3V3_485"); s.shunt("R14", "R", 156, Lb)
s.w((168, La), (168, 113)); s.part("R15", "R", 168, 116, 270); s.w((168, 119), (168, Lb)); s.loc("RS485_A", 172, La); s.loc("RS485_B", 172, Lb)
s.part("R16", "R", 190, La); s.part("R17", "R", 190, Lb)
s.w((193, La), (262, La)); s.w((193, Lb), (262, Lb)); s.loc("CAB_A", 197, La); s.loc("CAB_B", 197, Lb)
s.part("D4", "SM712", 180, 132, tx=(4, 0)); s.w((178, 128), (178, La)); s.w((182, 128), (182, Lb)); s.power("GND", 180, 136)
s.part("GDT1", "GDT3", 240, 116, 270, tx=(2.5, 0)); s.w((240, La), (240, 111)); s.w((240, 121), (240, Lb)); s.w((236, 116), (232, 116)); s.power("EARTH", 232, 116)
s.part("J6", "CONN_CABLE_L", 296, 112)
x, y = s.p("J6", "A"); s.w((262, La), (270, La), (270, y), (x, y)); x, y = s.p("J6", "B"); s.w((262, Lb), (274, Lb), (274, y), (x, y))
x, y = s.p("J6", "V+"); s.w((x, y), (284, y)); s.lab("RADAR_V", 284, y, 180)
x, y = s.p("J6", "GND"); s.w((x, y), (287, y)); s.power("GND", 287, y, 270)
x, y = s.p("J6", "SHIELD"); s.w((x, y), (284, y), (284, y + 4)); s.power("EARTH", 284, y + 4)
s.note("Order from the cable inwards: gas tube, 10 ohm, D4, U5. The resistors let the\ntube fire before D4 takes everything. U5 stands 70 V on its bus pins.\nR18 to R20 keep the processor from feeding U5 through its\npins while its supply is off.", 14, 126, 1.1)
cab = s

# ================================================================ 5 antenna, siren, earth
s = Sheet("outside", "Antenna, siren contact, earth", 6, "A4", M)
s.frame(12, 22, 224, 62, "Antenna, 865 to 868 MHz, 50 ohm")
s.lab("RF_MOD", 34, 40, 180); s.w((34, 40), (47, 40)); s.part("C23", "C", 50, 40); s.w((53, 40), (108, 40)); s.shunt("L2", "L", 66, 40); s.shunt("D10", "TVS_BI", 84, 40); s.part("J5", "SMA", 112, 40, tx=(3, -0.5)); s.power("GND", 112, 44); s.loc("RF_ANT", 90, 40)
s.note("Module maker's circuit: RF pad straight to the connector.\nAdded: C23 and L2 pass 866 MHz and lead everything slow\n(static, most of a surge) to ground. D10 takes the fast rest.\nExposed ridge: add an arrestor outside (option F3).", 140, 32, 1.1)
s.frame(12, 66, 136, 112, "Siren contact, separated from the board by light")
s.part("U12", "OPTOMOS", 64, 86)
s.lab("SIREN_ON", 24, 84, 180); s.w((24, 84), (41, 84)); s.shunt("R45", "R", 32, 84); s.part("R40", "R", 44, 84); s.w((47, 84), s.p("U12", 1)); s.loc("SIREN_LED", 47, 84)
x, y = s.p("U12", 2); s.w((x, y), (x - 2, y)); s.power("GND", x - 2, y)
x, y = s.p("U12", 4); s.w((x, y), (81, y)); s.loc("SIREN_1F", 73, y); s.part("F2", "FUSE", 84, y); s.w((87, y), (110, y))
s.part("J7", "CONN_SIREN", 120, 85); x7, y7 = s.p("J7", 1)
s.w((110, y), (110, y7), (x7, y7)); s.loc("SIREN_1", 98, y)
x, y = s.p("U12", 3); s.w((x, y), (x, 92), (106, 92), (106, s.p("J7", 2)[1]), s.p("J7", 2)); s.loc("SIREN_2", 76, 92)
s.w((78, 84), (78, 85)); s.part("D12", "TVS_BI", 78, 88, 270); s.w((78, 91), (78, 92))
s.note("A contact for a 12 V siren circuit with its own battery, 0.5 A, any polarity.\nNot for 24 V: D12 begins to conduct at 26.7 V.", 14, 103, 1.1)
s.frame(140, 66, 224, 112, "Earth")
s.part("J8", "LUG", 156, 86); s.power("EARTH", 156, 86); s.w((156, 86), (172, 86)); s.flag(164, 86); s.part("R41", "R", 175, 86); s.w((178, 86), (188, 86)); s.power("GND", 188, 86)
s.note("Surges go from the gas tubes along their own wide copper to\nthe lug, not through the circuit ground. R41 is the only joint.\nIt is a copper bridge: cut it to look for ground currents.", 146, 97, 1.1)
outs = s

# ================================================================ 6 radar half
s = Sheet("radarhalf", "Radar half: cut off along the groove, goes into the radar box", 7, "A3w", M)
s.frame(12, 22, 320, 72, "3.3 V made beside the radar")
s.part("J12", "CONN_CABLE", 22, 46)
x, y = s.p("J12", "V+"); s.w((x, y), (34, y), (34, 36), (55, 36)); s.loc("VCAB_IN_R", 36, 36); s.part("R54", "R", 58, 36); s.w((61, 36), (140, 36)); s.power("VCAB_R", 63, 36)
x, y = s.p("J12", "GND"); s.w((x, y), (38, y), (38, 48)); s.power("GND_R", 38, 48)
s.lab("CAB_A_R", *s.p("J12", "A")); s.lab("CAB_B_R", *s.p("J12", "B")); x, y = s.p("J12", "SHIELD"); s.w((x, y), (31, y)); s.power("EARTH_R", 31, y)
s.shunt("D13", "TVS", 47, 36, "GND_R"); s.shunt("C24", "CP", 70, 36, "GND_R"); s.shunt("C30", "CP", 82, 36, "GND_R"); s.shunt("C31", "CP", 120, 36, "GND_R"); s.part("TP16", "TP", 94, 36); s.flag(100, 36); s.shunt("C25", "C", 106, 36, "GND_R")
s.part("U8", "TPS63802", 160, 44)
x, y = s.p("U8", "VIN"); s.w((140, 36), (x, y)) if y == 36 else s.w((140, 36), (140, y), (x, y))
s.w((146, y), (146, y + 2), s.p("U8", "EN"))
x, y = s.p("U8", "MODE"); s.w((x, y), (144, y)); s.power("GND_R", 144, y); s.nc(s.p("U8", "PG"))
x, y = s.p("U8", "AGND"); s.w((x, y), (147, y)); s.power("GND_R", 147, y)
x, y = s.p("U8", "VOUT"); s.w((x, y), (276, y)); yv = y
x, y = s.p("U8", "L1"); s.w((x, y), (182, y)); s.part("L3", "L", 182, y + 3, 270); s.w((182, y + 6), s.p("U8", "L2")); s.loc("LX1_R", 171, y); s.loc("LX2_R", 171, y + 6)
x, y = s.p("U8", "GND"); s.w((x, y), (172, y)); s.power("GND_R", 172, y)
x, y = s.p("U8", "FB"); s.w((x, y), (200, y)); s.loc("FB_R", 190, y); s.shunt("R43", "R", 200, y, "GND_R"); s.w((200, y), (200, y - 5)); s.part("R42", "R", 200, y - 8, 270); s.w((200, y - 11), (200, yv))
s.shunt("C26", "C", 222, yv, "GND_R"); s.shunt("C27", "C", 240, yv, "GND_R"); s.part("TP17", "TP", 258, yv); s.power("+3V3_R", 276, yv)
s.note("R54 with C24, C30 and C31 holds a surge on the cable below the 6 V that U8 stands.\n C24 and C30 feed the radar's bursts of up to 740 mA; the cable only tops them up.\nFor the 80 GHz radar SEN0676: R43 = 69.8 kohm gives 4.2 V. U11 stands 5.5 V;\nthe serial level of that radar must be measured first.", 214, 56, 1.1)
s.frame(12, 76, 320, 152, "Data to the main box")
s.part("U11", "THVD2450", 150, 112)
s.part("J13", "CONN_RADAR", 44, 108, 180) if False else None
s.part("J13", "CONN_RADAR", 40, 100)
x, y = s.p("J13", 1); s.w((x, y), (x - 6, y)); s.power("+3V3_R", x - 6, y); x, y = s.p("J13", 2); s.w((x, y), (x - 6, y)); s.power("GND_R", x - 6, y, 270)
s.lab("TX_R", *s.p("J13", 3), 180); s.lab("RX_R", *s.p("J13", 4), 180)
x, y = s.p("U11", "RO"); s.w((x, y), (121, y)); s.loc("RO_R", 126, y); s.part("R51", "R", 118, y); s.w((115, y), (92, y)); s.pull("R52", "R", 102, y, "+3V3_R"); s.lab("RX_R", 92, y, 180)
y2 = s.p("U11", "~{RE}")[1]; s.w(s.p("U11", "~{RE}"), (136, y2), (136, y2 + 2), s.p("U11", "DE"))
x, y = s.p("U11", "DI"); s.w((x, y), (139, 140), (92, 140)) if x == 139 else s.w((x, y), (x - 1, y), (x - 1, 140), (92, 140)); s.lab("TX_R", 92, 140, 180)
# driver on: JP2
s.part("JP2", "JP3", 124, 118, 0, tx=(-3, -4)); s.w((136, y2 + 2), (136, 121), (124, 121))
s.w((119, 118), (114, 118)); s.power("+3V3_R", 114, 118)
s.w((129, 118), (131, 118), (131, 132)); s.loc("DEINV_R", 131, 126); s.lab("DE_R", 136, 121) if False else s.loc("DE_R", 126, 121)
s.part("Q2", "NMOS", 118, 132, 180, tx=(-1.5, 3.5)); 
x, y = s.p("Q2", "D"); s.w((x, y), (131, y)); s.w((131, 132), (146, 132)); s.pull("R50", "R", 146, 132, "+3V3_R")
x, y = s.p("Q2", "S"); s.w((x, y), (110, y)); s.power("GND_R", 110, y)
x, y = s.p("Q2", "G"); s.w((x, y), (x, 125), (100, 125), (100, 140))
x, y = s.p("U11", "VCC"); s.w((x, y), (168, y)); s.power("+3V3_R", 168, y); s.power("+3V3_R", 164, 90); s.shunt("C28", "C", 164, 90, "GND_R")
x, y = s.p("U11", "GND"); s.w((x, y), (160, y)); s.power("GND_R", 160, y)
La, Lb = 104, 126
xa, ya = s.p("U11", "A"); xb, yb = s.p("U11", "B")
s.w((xa, ya), (184, ya), (184, La), (209, La)); s.w((xb, yb), (184, yb), (184, Lb), (209, Lb)); s.loc("A_R", 186, La); s.loc("B_R", 186, Lb)
s.pull("R46", "R", 196, La, "+3V3_R"); s.shunt("R47", "R", 196, Lb, "GND_R")
s.part("R48", "R", 212, La); s.part("R49", "R", 212, Lb); s.w((215, La), (270, La)); s.w((215, Lb), (270, Lb)); s.lab("CAB_A_R", 270, La); s.lab("CAB_B_R", 270, Lb)
s.part("D11", "SM712", 204, 134, tx=(4, 0)); s.w((202, 130), (202, La)); s.w((206, 130), (206, Lb)); s.power("GND_R", 204, 138)
s.part("GDT3", "GDT3", 258, 115, 270, tx=(2.5, 0)); s.w((258, La), (258, 110)); s.w((258, 120), (258, Lb)); s.w((254, 115), (248, 115)); s.power("EARTH_R", 248, 115)
s.part("J14", "LUG", 288, 100); s.power("EARTH_R", 288, 100); s.w((288, 100), (299, 100)); s.flag(293, 100); s.part("R53", "R", 302, 100); s.w((305, 100), (312, 100)); s.power("GND_R", 312, 100); 
s.power("GND_R", 290, 120); s.flag(290, 120); s.w((290, 120), (300, 120)); s.part("TP18", "TP", 300, 120)
s.note("The LD2413 talks by itself: JP2 joins 1-2, the driver is always on and nobody else may talk.\nA radar that must be asked: cut 1-2, join 2-3, fit R46 and R47.\nThe radar's own pin order was not found in an open data sheet:\ncheck it before soldering the four wires.", 14, 113, 1.1)
rad = s

SHEETS = [power, proc, geo, cab, outs, rad]


def write(name, lines):
    with open(os.path.join(OUT, name), "w") as h:
        h.write("\n".join(lines) + "\n")


root = Sheet("root", "Valley unit: one board, two halves, three uses", 1, "A4", M)
root.note("VALLEY UNIT", 14, 16, 4, True)
root.note("River unit, head station and radio end of the gateway on one board.\nDrawn, checked by program, never built. Research prototype, not a warning system.", 14, 24, 1.6)
extra = []
info = {"power": "Panel, cells, charger, 3.3 V, quiet 3.0 V", "processor": "Processor with radio, 16 MB recorder, service", "geophone": "Geophone input and 24-bit converter",
        "cable": "Limited supply and RS-485 to the radar box", "outside": "Antenna, siren contact, earth", "radarhalf": "The half that is cut off and hangs above the water"}
for i, sh in enumerate(SHEETS):
    x, y = 14 + (i % 2) * 108, 40 + (i // 2) * 32
    extra.append(f'(sheet (at {f(x)} {f(y)}) (size {f(92)} {f(20)}) (fields_autoplaced yes) (stroke (width 0.2) (type solid)) (fill (color 245 245 235 1)) (uuid "{sh.uuid}") '
                 f'(property "Sheetname" "{sh.name}" (at {f(x)} {f(y - 1)} 0) {fx(1.8, just="left bottom", bold=True)}) (property "Sheetfile" "{sh.name}.kicad_sch" (at {f(x)} {f(y + 21)} 0) {fx(1.0, just="left top")}) '
                 f'(instances (project "{PRJ}" (path "/{ROOT}" (page "{sh.page}")))))')
    root.note(info[sh.name], x + 3, y + 8, 1.7)
o = root.out() + extra + ['(sheet_instances (path "/" (page "1")))', ")"]
write(PRJ + ".kicad_sch", o)
for sh in SHEETS:
    write(sh.name + ".kicad_sch", sh.out() + [")"])
os.makedirs(os.path.join(OUT, "lib"), exist_ok=True)
write("lib/valley.kicad_sym", [library()])
write("sym-lib-table", ['(sym_lib_table (version 7) (lib (name "valley")(type "KiCad")(uri "${KIPRJMOD}/lib/valley.kicad_sym")(options "")(descr "Own symbols of this board")))'])
write("fp-lib-table", ['(fp_lib_table (version 7) (lib (name "valley")(type "KiCad")(uri "${KIPRJMOD}/lib/valley.pretty")(options "")(descr "Own footprints of this board")))'])

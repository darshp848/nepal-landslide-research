"""Values and footprints. Makers' numbers come from board/hardware/parts.csv when it is there."""
import csv, os, re
R, C = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
R12, C12 = "Resistor_SMD:R_1206_3216Metric", "Capacitor_SMD:C_1206_3216Metric"
SOT, SOT5, SOT6 = "Package_TO_SOT_SMD:SOT-23", "Package_TO_SOT_SMD:SOT-23-5", "Package_TO_SOT_SMD:SOT-23-6"
SMB, SO8 = "Diode_SMD:D_SMB", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
TB = "valley:Dorabo_DB128V-5.08_%dP"
PH = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"
TPF = "TestPoint:TestPoint_Pad_D1.5mm"
M = {}


def a(refs, value, fp, dnp=False):
    for r in refs.split():
        M[r] = dict(value=value, fp=fp, dnp=dnp)


a("U1", "RAK3172-T-8-SM-NI", "RF_Module:RAK3172")
a("U2", "ADS1220IPWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm")
a("U3", "W25Q128JVSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm")
a("U4", "TPS2553DBVR", SOT6)
a("U5 U11", "THVD2450DR", SO8)
a("U6", "BQ25185DLHR", "Package_DFN_QFN:Texas_DLH0010A_WSON-10-1EP_2.2x2mm_P0.4mm_EP0.9x1.5mm")
a("U7", "TPS63900DSKR", "Package_SON:WSON-10-1EP_2.5x2.5mm_P0.5mm_EP1.2x2mm")
a("U8", "TPS63802DLAR", "valley:Texas_DLA0010A_VSON-HR-10_2x3mm_P0.5mm")
a("U9", "TPS7A0230PDBVR", SOT5)
a("U10", "TPS22918DBVR", SOT6)
a("U12", "TLP241A(TP1)", "valley:Toshiba_LF1_SMD-4_P2.54mm")
a("Q1", "AO3401A", SOT); a("Q2", "2N7002", SOT)
a("D1", "SMBJ14A", SMB); a("D2 D14", "SS34", "Diode_SMD:D_SMA"); a("D3 D13", "SMBJ5.0A", SMB); a("D12", "SMBJ24CA", SMB)
a("D4 D11", "SM712", SOT); a("D5 D6 D7 D8", "BAV199", SOT); a("D9", "red", "LED_SMD:LED_0603_1608Metric")
a("D10", "PGB1010603", "Diode_SMD:D_0603_1608Metric")
a("GDT1 GDT2 GDT3", "2036-09-SM", "valley:GDT_Bourns_2036-xx-SM")
a("F1", "3 A", "Fuse:Fuseholder_Littelfuse_Nano2_154x"); a("F2", "0.5 A resets", "Fuse:Fuse_1812_4532Metric")
a("L1", "2.2uH", "Inductor_SMD:L_1008_2520Metric"); a("L2", "82nH", "Inductor_SMD:L_0603_1608Metric"); a("L3", "0.47uH", "Inductor_SMD:L_Murata_DFE201610P")
for refs, v in {"R1": "3.6k", "R2": "604", "R3": "10k", "R4": "2.2k", "R5 R6": "1M", "R7": "16.2k", "R8": "10", "R9": "49.9k",
                "R11 R12 R21 R39 R45": "100k", "R13 R14 R32 R34 R35 R37 R38 R50 R52": "10k", "R18 R19 R20 R51 R56 R57": "1k", "R27 R28 R29 R44": "100",
                "R30 R31": "12k", "R33": "47", "R55": "560", "R36": "2.2k", "R40": "330", "R42": "511k", "R43": "91k"}.items():
    a(refs, v, R)
a("R46 R47", "560", R, True); a("R15", "120", R, True)
a("R16 R17 R48 R49", "10 pulse", R12); a("R23 R24 R25 R26", "1k pulse", R12); a("R22", "1.00k 0.1%", R12)
a("R10 R54", "1 pulse", R12); a("R53", "0", "Resistor_SMD:R_2512_6332Metric"); a("R41", "copper bridge", "NetTie:NetTie-2_SMD_Pad2.0mm")
a("C1", "4.7uF 50V", C12); a("C3 C4 C6 C7 C25 C26 C27", "22uF 25V", C12); a("C2 C8 C9 C16 C19", "10uF 25V", C12)
a("C5 C11 C12 C17 C18 C20 C21 C22 C28 C29", "100nF", C); a("C13", "100nF C0G", C12); a("C14 C15", "1nF C0G", C); a("C23", "47pF C0G", C)
a("C10 C31", "220uF 6.3V", "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B")
a("C24 C30", "2200uF 10V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm")
a("J1", "PANEL", TB % 2); a("J2", "CELLS", TB % 2); a("J3", "CELL NTC", PH % 2)
a("J4", "GEOPHONE", TB % 3); a("J5", "ANTENNA", "Connector_Coaxial:SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount")
a("J6 J12", "RADAR CABLE", TB % 5); a("J7", "SIREN 12 V", TB % 2); a("J8 J14", "EARTH M4", "MountingHole:MountingHole_4.3mm_M4_Pad")
a("J9", "SERVICE", PH % 6); a("J10", "DEBUG", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD"); a("J11", "I2C", PH % 4); a("J13", "RADAR", PH % 4)
a("JP1", "BOOT", PH % 2); a("JP2", "DRIVER", "Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm"); a("SW1", "TEST", "Button_Switch_SMD:SW_SPST_EVQQ2")
for i in range(1, 19):
    a(f"TP{i}", {1: "VBAT", 2: "SYS", 3: "3V3", 4: "3V0A", 5: "VMID", 6: "AIN0", 7: "AIN1", 8: "DRDY", 9: "RADAR_V", 10: "3V3_485", 11: "STAT2", 12: "ISET", 13: "GND", 14: "GND", 15: "GND", 16: "VCAB_R", 17: "3V3_R", 18: "GND_R"}[i], TPF)

_csv = os.path.join(os.path.dirname(__file__), "../../hardware/parts.csv")
if os.path.exists(_csv):
    for row in csv.DictReader(open(_csv, encoding="utf-8")):
        for r in re.split(r"[\s,;]+", row["refs"].strip()):
            if r in M:
                M[r].update(mpn=row["mpn"].replace('"', ""), maker=row["maker"], ds=row["datasheet_url"])

#!/usr/bin/env python3
"""Compares include/wle5.h with the register description (SVD) that ST publishes for the chip.

regcheck.py include/wle5.h STM32WLE5_CM4.svd

Every register address, and every bit whose name can be matched. The SVD file is a second
source, made by other people: it is not stored here (see README.md for the one used).
"""
import re
import sys
import xml.etree.ElementTree as ET

ALIAS = {"ADC_CHSELR": "CHSELR0", "SPI1_DR8": "DR", "SUBGHZSPI_DR8": "DR"}  # DR8: the same, as a byte


def main():
    text = open(sys.argv[1], encoding="utf-8").read()
    num = lambda s: int(re.sub(r"u\b", "", s), 0)
    base = {m[1]: num(m[2]) for m in re.finditer(r"#define (\w+)_BASE (0x[0-9A-Fa-f]+u)", text)}
    here = {}
    for m in re.finditer(r"#define (\w+) REG\((\w+)_BASE \+ (0x[0-9A-F]+)\)", text):
        here[m[1]] = base[m[2]] + num(m[3])
    for m in re.finditer(r"#define (GPIO|SPI|USART)_(\w+)\(p\) REG8?\(\(p\) \+ (0x[0-9A-F]+)\)", text):
        for b in base:
            if b.startswith(m[1]) or (m[1] == "SPI" and b == "SUBGHZSPI"):
                here[f"{b}_{m[2]}"] = base[b] + num(m[3])
    root = ET.parse(sys.argv[2]).getroot()
    per = {p.findtext("name"): p for p in root.iter("peripheral")}
    svd = {}
    for name, p in per.items():
        regs = per[p.get("derivedFrom")] if p.get("derivedFrom") else p
        for r in regs.iter("register"):
            fields = {f.findtext("name"): (int(f.findtext("bitOffset")), int(f.findtext("bitWidth"))) for f in r.iter("field")}
            svd.setdefault(int(p.findtext("baseAddress"), 0) + int(r.findtext("addressOffset"), 0), []).append(
                (name, r.findtext("name"), fields))
    bad = n = bits = 0
    fields_at = {}
    for reg, at in sorted(here.items()):
        n += 1
        short = ALIAS.get(reg, reg.split("_", 1)[1])
        found = [f for _, r, f in svd.get(at, []) if r.split("_")[-1] == short.split("_")[-1]]
        if not found:
            bad += 1
            print(f"{reg} at {at:08x}: the description has {[r for _, r, _ in svd.get(at, [])] or 'nothing'} there")
        else:
            fields_at[re.sub(r"^(SPI1|USART1|LPTIM1)_", lambda m: m[1].rstrip("1") + "_", reg)] = found[0]
    for m in re.finditer(r"#define (\w+?)_([A-Z0-9]+) BIT\((\d+)\)", text):
        f = fields_at.get(m[1])
        if f is None and "_" not in m[1]:  # LPTIM_CMPM and the like
            f = fields_at.get(m[1] + "_ISR")
        if not f:
            continue
        want = m[2]
        hit = f.get(want) or f.get(want + "EN") or f.get(want + "RST") or f.get(want.rstrip("0123456789"))
        if hit is None:
            continue
        bits += 1
        if hit[0] != int(m[3]):
            bad += 1
            print(f"{m[1]}.{want}: bit {m[3]} here, {hit[0]} in the description")
    print(f"registers: {n} addresses and {bits} bits compared, {bad} differ")
    return bad != 0


sys.exit(main())

"""python3 run_all.py  writes ../NUMBERS.md and ../PARTS.md: every calculation behind the hardware."""
import contextlib
import io
from pathlib import Path

import airtime
import bom
import filters
import power
import radar_supply
import signal_noise

PARTS = [("Signal against noise", signal_noise), ("Digital filters", filters), ("Power", power),
         ("Radar supply through the cable", radar_supply),
         ("Radio", airtime), ("Cost", bom)]


def text():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        print("# Numbers behind the hardware\n\nWritten by `python3 hardware/calc/run_all.py`. Do not edit by hand.")
        print("Words in capitals such as ESTIMATE and UNVERIFIED in the scripts mark what is not from a source.")
        for title, module in PARTS:
            print(f"\n## {title}\n")
            module.main()
    return out.getvalue()


if __name__ == "__main__":
    here = Path(__file__).parents[1]
    here.joinpath("NUMBERS.md").write_text(text(), encoding="utf-8")
    here.joinpath("PARTS.md").write_text(bom.parts_page(), encoding="utf-8")

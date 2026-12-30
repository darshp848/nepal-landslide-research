"""One-off corrections to notes/papers_nisar_priority.md; fails loudly if a target line is missing."""
import pathlib, sys
p = pathlib.Path("./notes/papers_nisar_priority.md"); t = p.read_text(encoding="utf-8")
R = [
("Written 23 Dec 2026, 19:15 CST.", f"Written {sys.argv[1]} (clock)."),
("\"Ours\" means `notes/nisar.md` as saved at about 19:05 CST.", f"\"Ours\" means `notes/nisar.md` as saved {sys.argv[2]}."),
("| Kutoğlu +0.04 cm (toward) against the ring | **Disagree by a factor above 1000.** Likely phase ambiguity; needs one direct check |",
 "| Kutoğlu +0.04 cm (toward) against the ring | **Disagree: 54 cm against about zero.** Likely phase ambiguity (inferred); needs one direct check |"),
("| Change between July and August | Scar offsets +7 to +13, then +59 to +71 cm (3.5 to 6 cm, then 30 to 36 cm per 12 days for the last pair) |",
 "| Change between July and August | Scar offsets +7 to +13 cm in 12 days, then +59 to +71 cm in 24 days (30 to 36 cm per 12 days), about 3 to 5 times faster; an unexplained 10-15 cm bias is still open |"),
("""Correction for the row above: "3.5 to 6 cm" applies to 12-day July pairs as measured, +7 to +13 cm; the August pair spans 24 days, so
+59 to +71 cm is 30 to 36 cm per 12 days. The rise is therefore about 3 to 5 times, with an unexplained 10-15 cm bias still open.

""", ""),
("- Safe: independent processing confirms Meena's direction and size of motion in the last pair.",
 "- Safe: our offset and two-band numbers agree with Meena's direction and size in the last pair. Same radar passes, so this checks the\n  processing, not the ground."),
("(PDF p. 16), work by Quinn Brencher (p. 21).",
 "(PDF p. 16),\n  credited to Quinn Brencher (LinkedIn). It also lists an unpublished 2026 talk by a group including Brencher and Shugar arguing for a\n  bedrock failure that carried the glacier with it (p. 34). That is the only 2026 Langtang output with Shugar's data work I found so far."),
]
for a, b in R:
    assert t.count(a) == 1, (t.count(a), a[:70]); t = t.replace(a, b)
p.write_text(t, encoding="utf-8", newline="\n"); print("ok", len(t.split()))

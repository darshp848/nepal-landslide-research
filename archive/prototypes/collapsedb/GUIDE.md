> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# How to add one collapse

You need Python 3.9 or newer and a text editor or a spreadsheet. No account, no installation.

**1. Is it one?** Something fell: rock, ice, or both. Small and harmless ones are welcome, they are what everybody lacks. A slope that
only moves does not belong here, and nobody may write that a slope is going to fall.

**2. Copy the example.** `examples/one_collapse.csv` is the slide of Veslemannen in Norway, 2019. One line per value:

| record | field | status | value | source | ref | note |
|---|---|---|---|---|---|---|
| veslemannen-2019 | volume_m3 | known | 54000 | kristensen-2021 | abstract | |
| veslemannen-2019 | harm | not_known | | | | the paper does not say whether anything was damaged |

Choose a new id for `record`: small letters, digits, dashes. Leave out lines you know nothing about.

**3. Say how sure you are.** This matters most:

- `known`: there is a value.
- `not_known`: nobody told you.
- `looked_none`: somebody looked and there was none, for example nobody hurt, no warning. This needs a source too.
- `not_applicable`: the question makes no sense here.

**4. Dates and places with their error.** `date_earliest` and `date_latest` are the first and last possible day. If one image is clear and the next
shows the deposit, those are the two days. Times are UTC: `2026-08-26T02:52:10`. `place_error_km` is how far off the point may be.

**5. Name the source of each value.** If it is not in `sources/registry.json`, add it there with title, link and licence. Without a clear
open licence, leave the value out. Never write names of victims or private persons; the program cannot notice that, you must.

**6. Check, then add.**

    python3 cdb.py check my_collapse.csv
    python3 cdb.py add my_collapse.csv

The first command says in plain words what is wrong. The second also looks for collapses that may be the same one. Compare them; if
yours really is another one, repeat with `--really-new`. Stations, repeats at the same place and all counts are worked out for you.
Then `python3 cdb.py export` renews the web page and the files. (The example itself is already in the list, so adding it again is refused.)

**The fields:** name, country, lat, lon, place_error_km · date_earliest, date_latest · kind (rock, ice, mixed, earth), kind_in_source ·
volume_m3, volume_low_m3, volume_high_m3, volume_how, area_m2 · seen_by (seismometer, satellite_image, photo, people, report,
slope_instrument; several with `;`), found_first_by · image_before, image_after · trigger · harm (damage, injuries, deaths), deaths ·
warning (given, partly, missed), warning_lead_days, earlier_false_warnings · heard_to_km · doubt · what (collapse, or false_warning for an
alarm that rang without one). Meanings: `core/model.py`.

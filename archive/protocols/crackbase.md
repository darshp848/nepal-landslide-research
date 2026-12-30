> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# crackbase: how often do slopes with visible cracks NOT fall?

Research, not a hazard assessment. Never describe a named, unfailed slope as about to fail; use codes for them in the report.

## Why
Sharp satellite photos showed open cracks and structural lines on the Langtang slope on 11 September 2024, almost two years before it fell (Carla and others 2026, doi 10.1007/s10346-026-02886-8).
That was noticed afterwards. Nobody we found has counted the other side: of slopes with the same signs, how many are still standing? Without that number, a crack survey cannot be turned into a watch list.

## Data (open, no login)
- **Switzerland:** SWISSIMAGE orthophotos (10 and 25 cm, several years) and swissALTI3D heights from swisstopo's open STAC service (`data.geo.admin.ch`). Check the licence text and quote it.
- **Failures there with photos before them**, to be checked by you: Blatten / Kleines Nesthorn 2025, Piz Scerscen 2024, Brienz 2023, Piz Cengalo 2017, Pizzo Cengalo 2011, Weissmies 2017, Preonzo 2012 and others you find in published lists.
- Add other countries only where sharp photos are equally open (for example Norway, Austria, Italy's provinces, USA NAIP). Do not use Google, Bing or Esri tiles.
- `data/forecast/catalogue.csv` holds 73 checked cases.

## Do this
1. Look at availability first: list failures of 100,000 m3 or more with an open photo of 50 cm or better from the 10 years before. **Fewer than 8 usable: stop, report that, and say what data would fix it.**
2. **Freeze, hash and commit before opening any photo of a case:** the case list, a control rule (at least 10 standing slopes per failure, matched on steepness, height, aspect, rock type and photo year, drawn at random) and a scoring sheet of at most
   six yes/no signs (open crack behind the edge, trench or double ridge, fresh rockfall scars, bulged foot, fresh colour change, offset along lines).
3. **Score blind.** Cut equal image tiles with random names, no coordinates and no captions, shuffled. Score every tile twice in separate passes and report how often the passes agree. Whoever scores must not see which tiles failed.
4. Report, with 95 % intervals: share of failed and of standing slopes with each sign, the odds ratio, and then the useful number: **of 1,000 steep slopes, how many would be flagged and how many of those fall within 10 years**, using a published failure rate.
5. Where two photo dates exist, test whether *growth* of a crack separates better than its presence.

## Pass marks, not to be changed
- **Useful for a watch list:** the best rule flags at least 60 % of failures and at most 10 % of controls, and the two scoring passes agree with kappa of 0.6 or more.
- **Drop:** more than 30 % of controls flagged, or under 40 % of failures. Between: undecided.

## Deliver
`docs/notes/crackbase.md` (at most 900 words, answer first, plain words), the tables, the frozen files with hashes, scripts, and up to two figures. Commit no photos beyond small example tiles that the licence allows.
Check whether this has been published before calling anything new.

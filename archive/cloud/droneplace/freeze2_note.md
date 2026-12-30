> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# FREEZE 2 - settings and scripts, before any holding, flight, link or cluster result
Everything numeric is in settings.json. Scripts hashed with it.
Changes against FREEZE 1, all made before results:
- E1: the open Swiss positions are rounded to 1 mm, so the median-deviation measure gives 0. Used instead: width of the middle 95 % of residuals / 3.92, and share of days off by more than 10, 20, 50 mm. Result: 1.3 and 1.0 mm (east, north) for daily solutions.
- E2: 15-minute sessions use the published open-sky value (5 mm) directly instead of scaling from daily values.
- E3: counted on 30 stations slower than 1 mm a day (150.6 station-years); 4 separate events.
- CelesTrak refused the GPS, BeiDou, GLONASS and Starlink lists, so nominal orbits stand in for these; Galileo, Iridium and OneWeb lists are real.
- Added at the commissioner's request during the work: loss numbers of the real drone-placed units, the 10-knot legal wind limit, flying days, Starlink switched on only at times, and the geophone comparison. Pass marks unchanged.
- The simulator was only tried on made-up cases with known answers (clean slope found, quiet slope silent, lone unit never enough) before this freeze.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# clearview: could an optical watch of one slope work in the monsoon? Rule fixed before any scene was read

Why: one hardware pick is a camera on the opposite valley side that measures slope movement and sends numbers by satellite. Both 2026 collapses came in or just after the monsoon. If the slope is hidden for weeks then, the camera is no better than the free radar satellites and the pick should change to radar.

Known when written: the catalogue `data/optical/s2_catalogue.json` (scene list with whole-tile cloud shares, not opened for this purpose), and that the optical track found the slope clear on 12 and 24 August 2026. Not known: any per-scene result at the slope.

## Data
Sentinel-2 L2A scene classification (SCL, 20 m), tile 45RUM, public Amazon storage, links from the catalogue. Window: 2 km square centred on 28.288 N, 85.527 E.

## Definitions
- Look: one acquisition day, 1 June to 30 September, 2017 to 2025, with at least half the window holding data (SCL not 0).
- Cloudy pixel: SCL 8 or 9 (medium or high cloud probability). Thin cirrus (10) and cloud shadow (3) count as visible, because a camera looks sideways from below.
- Clear look: at least 60 % of the data pixels are not cloudy. Two scenes on one day: clear if either is.
- Gap: days between one clear look and the next within a season, counting 1 June to the first and the last to 30 September.

## Measures
p = clear looks / looks. Longest gap in each season, and its median over seasons. Median gap. October given beside it, descriptive. 2026 (1 June to 25 August) descriptive.

## Marks
- **Worth building:** p >= 0.20 and median longest seasonal gap <= 21 days.
- **Kill the camera for this use:** p < 0.10 or median longest seasonal gap > 45 days.
- Otherwise undecided.
- **Validity check:** 12 and 24 August 2026 must score clear. If either does not, the cloud flags cannot be trusted over this snow and the test is void.

## What the result can and cannot say
Sentinel-2 looks once, near 10:30 local time, every 2 to 5 days. A camera looks all day, every day, so its gaps should be no longer **if** the air between camera and slope is no cloudier than the view from above. That is an assumption (valley fog, rain). A pass is therefore a floor under that assumption; a kill is firm only for looks from above. Snow and cloud are easily confused in these flags.

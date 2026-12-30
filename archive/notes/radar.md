> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Radar track: what radar satellites could see, and whether backscatter warned of the collapse

## Answer
- **Backscatter gave no warning (measured here).** None of the six registered tests alarmed for 1 July to 25 August 2026. The darkening seen on the slope, 0.4 to 1.1 dB, was matched or beaten by 8 to 16 % of similar slopes.
- **The test could only have caught a large change:** at least 0.7 to 0.8 dB on orbit 19D, and 2.0 to 2.6 dB on 121D and 85A.
- **Pixel tracking cannot settle the reported 40 cm of motion.** Its noise floor is about 0.4 to 0.5 m on the best orbit, and a move counts only above three times that.
- **Expectation not supported.** East- and west-facing slopes are the worst seen, not north- and south-facing ones.
- **NISAR fills part of the gap.** Slopes seen well by no satellite fall from 28 % with Sentinel-1 alone to 20 % with both.
- **On the failed slope only 19D gave a useful Sentinel-1 view,** and it saw 53 % of it well.

## Method
The tests in `preregistered_tests.md` were kept exactly as written. Later checks are labelled.

**Visibility.** I computed layover, shadow and sensitivity to downslope motion from the 30 m Copernicus elevation model. The area is 200 x 100 km, limited to slopes steeper than 30° above 4000 m (4,556 km² in map view). "Well seen" means imaged, not badly squeezed, and at least 0.3 of any downslope motion points along the line of sight. The stricter bar is 0.5; its full results are in the CSV. NASA describes NISAR as [left-looking on a 12-day repeat](https://science.nasa.gov/mission/nisar/mission-overview); WMO lists [incidence of 33 to 47°](https://space.oscar.wmo.int/instruments/view/sar_l_nisar). Footprints came from the ASF catalogue.

**Backscatter.** I read 1,140 Sentinel-1 scenes from 2016 to December 2026: 937 covering the slope and 203 neighbouring frames for controls. Each patch had the same-date median of its controls removed, then its own seasonal normal. Usable controls, matched on slope, aspect, elevation and ice, numbered 249 (85A), 248 (19D) and 231 (121D). The alarm bar is p < 0.0083. Scenes after 26 August 2026 02:52 UTC were left out of the warning test.

**Scar.** One Umbra X-band image from 1 September 2026, terrain-corrected with the pre-collapse elevation model.

## Results

### Blind spots
![Figure 1, blind spots](../cloud/radar/fig1_blind_spots.png)

| Share of steep, high ground (%) | Seen well by 0 | by 1 | by 2 or more |
|---|---|---|---|
| Sentinel-1 | 28.5 | 48.1 | 23.4 |
| NISAR | 30.5 | 42.1 | 27.4 |
| Both | 20.3 | 15.9 | 63.8 |

Share seen well by none (%), by the direction the slope faces:

| | N | NE | E | SE | S | SW | W | NW |
|---|---|---|---|---|---|---|---|---|
| Sentinel-1 | 2 | 36 | 58 | 23 | 3 | 21 | 59 | 40 |
| NISAR | 10 | 18 | 63 | 42 | 2 | 37 | 59 | 21 |
| Both | 1 | 16 | 47 | 21 | 0 | 18 | 46 | 21 |

Most of these east and west faces are imaged, but at a poor angle. Layover or shadow hides only 12 % of them from every pass. The expectation holds only partly, at the stricter bar: Sentinel-1 alone then misses 53 % of south faces and NISAR alone misses 71 % of north faces. Each covers the other's gap, leaving 1 to 2 %.

On the failed slope:

Figure 2, slope views *(original reference outside this export)*

| Pass | Hidden (%) | Imaged poorly (%) | Seen well (%) |
|---|---|---|---|
| Sentinel-1 85A | 98, layover | 1 | 0.2 |
| Sentinel-1 12A | outside swath | - | 0 |
| Sentinel-1 19D | 21, shadow | 26 | 53 |
| Sentinel-1 121D | 47, shadow | 36 | 18 |
| NISAR ascending (98A) | 22, shadow | 39 | 39 |
| NISAR descending (48D) | 100, layover | 0 | 0 |

With both satellites, 44 % of it is still seen well by none. The refined outline shifts these by at most 7 points.

![Figure 3, geometry check](../cloud/radar/fig3_geometry_check.png)

**Check against real scenes.** Agreement is only fair. AUC (0.5 is chance) was 0.83 to 0.88 for shadow against dark ground and 0.76 to 0.81 for layover against smeared ground. For three classes, balanced accuracy was 0.66 to 0.71 (chance 0.33) and kappa 0.22 to 0.28. Shadow lined up best 60 m to the east.

### Backscatter
Figure 4, backscatter *(original reference outside this export)*

| Series | Change (dB) | p | Controls at least as large (%) | Smallest detectable (dB) |
|---|---|---|---|---|
| 85A VV | -0.91 | 0.16 | 16 | 2.4 |
| 85A VH | -1.07 | 0.08 | 8 | 2.0 |
| 19D VV | -0.41 | 0.14 | 14 | 0.8 |
| 19D VH | -0.42 | 0.11 | 11 | 0.7 |
| 121D VV | -1.08 | 0.09 | 9 | 2.6 |
| 121D VH | -0.77 | 0.10 | 10 | 2.0 |

"Smallest detectable" is the alarm bar. A change of exactly that size is caught only about half the time. Catching 95 % needs 1.2 to 1.3 dB on 19D and 2.8 to 4.0 dB on 121D and 85A.

- **Other years:** none of 54 tests on 2017 to 2025 alarmed.
- **Does the method work?** Partly. The first pass after the collapse alarmed in 3 of 6 series, with drops of 1.6 to 5.7 dB. 121D VH just missed (p = 0.0086). 85A failed because it sees the slope in layover, using only 6 pixels.
- **Secondary tests:** only an 85A VH trend reached the bar (p = 0.008). I discount it for the same reason.
- **A hint, but weak (added afterwards).** All six series lean dark, and 19D and 121D combined give p = 0.03. Summer 2021 was as dark with no collapse, and on 19D VV the change shrank from -0.99 dB on 7 July to -0.08 dB on 24 August.
- **June to August, refined outline, non-overlapping controls (added):** the smallest of 48 p values was 0.0066, again 85A VH, on 4 pixels. Unremarkable for 48 looks.

### Pixel offset tracking
| Orbit | Typical noise floor, east / north (m) |
|---|---|
| 19D | 0.5 / 0.5 |
| 85A | 0.9 / 0.9 |
| 121D | 2.8 / 0.9 |

From 7 July to 24 August on 19D the slope's offset was -0.10 m east and +1.05 m north, below the three-times-floor rule (1.2 and 1.5 m). One of 23 summer pairs passed (121D, 7 to 19 August), but so did 13 % of controls, so this is noise. Added shifts of 0.5 to 30 m were at least 82 % recovered.

ICIMOD reports up to 40 cm along the line of sight. That is too small for this method, so I neither confirm nor refute it. A. K. Sah's preprints report nothing detectable in backscatter, which agrees with my result.

### Scar and cracked ground
![Figure 5, scar](../cloud/radar/fig5_umbra_scar.png)

- **Headwall (measured):** its top lies a median 42 m east of the optical outline (5 to 95 % range 16 to 55 m). Position error is about 20 m (inferred).
- **Ground to watch:** nine crack-like lines, 558 m in total, run roughly parallel to the headwall in about 2.1 ha of glacier ice. They lie within about 270 m behind it, at 5143 to 5164 m.
- **Unknown:** one image cannot show whether these are new cracks or ordinary crevasses. It is no evidence of a further collapse.

## Exploratory test X1 (not registered)
This economics method predicts the slope from a weighted mix of controls. Its rule was written before any X1 number, but after the registered result. It gave no alarm (smallest p 0.017). It cut the change needed for 95 % detection by 50 to 68 % on 121D, but by only 10 % on 19D VV and not at all on 19D VH. The rule required 20 % in every series, so it **failed**.

## Limits
- Interferometric phase, far more sensitive to slow motion, was not used.
- NISAR results are geometry only; its images need a login.
- The elevation model smooths cliffs.
- Some control discs overlap; using only separate ones (127 to 150) changed no conclusion.
- The registered target, the first outline, includes some travel path.

## Next step
Measure phase and its error on orbit 19D from 7 July to 24 August 2026, using these same controls, and add NISAR ascending track 98 where data exist. That is the best free Sentinel-1 view for testing the 40 cm claim.

## Credits
Contains modified Copernicus Sentinel data 2016-2026. Elevation: Copernicus DEM GLO-30. Land cover: ESA WorldCover 2021. SAR-derived data © 2026 Umbra Lab, Inc., [CC BY 4.0](https://registry.opendata.aws/umbra-open-data/), modified.

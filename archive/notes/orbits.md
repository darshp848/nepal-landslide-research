> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

# Which radar satellites are in useful orbits for these mountains?

24 December 2026. Calculated here from today's public orbits (CelesTrak), 16 days ahead, on the 30 m terrain. Code: `code/orbits/`. Tables: `data/orbits/`.

## Answer
- **The two free satellites look at the wrong angle.** Sentinel-1 and NISAR together leave 21 % of the steep, high ground without a good view. Their best single views show only 47 % and 40 % of the slope that failed.
- **That slope faces west and is steep (41 degrees).** It is seen best from above and from the east: 16 to 30 degrees off vertical, looking west or north-west. Most satellites pass there too low.
- **Satellites in tilted orbits (42 to 53 degrees) help most**, because they look diagonally. The four groups that fly them (Capella, StriX, iQPS, ICEYE) would cut the unseen ground from 21 % to about 1 to 2 %.
- **To measure movement, the same satellite must come back to the same view.** ICEYE-X53 does so **every day** at 32 to 33 degrees, looking west, and sees 58 % of the failed slope: the best mix found.

| Group | Unseen ground left, with Sentinel-1 and NISAR | Best view of the failed slope | Best satellite that returns to a good view |
|---|---|---|---|
| ICEYE | 1 % | 81 % | X53: 1 day, 58 % |
| Capella | 2 % | 77 % | Capella-13: 3 days, 70 % |
| Synspective StriX | 1 % | 87 % | StriX-6: 5 days, 62 % |
| iQPS | 1 % | 86 % | none returns within 14 days |
| LuTan-1 (China) | 11 % | 68 % | 8 days, 68 % |
| RADARSAT Constellation (Canada) | 9 % | 75 % | RCM-1: 12 days, 75 % |
| Umbra | 4 % | 81 % | Umbra-10: 13 days, 77 % |
| ALOS-2 and ALOS-4 (Japan) | 4 to 6 % | 87 % | ALOS-4: 14 days, not at a good angle |
| COSMO-SkyMed (Italy) | 8 % | 68 % | none at a good angle within 14 days |
| SAOCOM (Argentina) | 10 % | 68 % | none within 14 days |
| TerraSAR-X, TanDEM-X, PAZ | 12 % | 58 % | none at a good angle |
| **Now: Sentinel-1 and NISAR** | **21 %** | **47 % and 40 %** | 12 days |

## Checks
- **Return times come out right:** Sentinel-1 and NISAR 12 days, Capella 3, TerraSAR-X 11, LuTan-1 8, ALOS-4 14, one ICEYE satellite 1 day.
- **Unseen ground agrees with the earlier full study** (`radar.md`): Sentinel-1 26.9 against 28.5 %, NISAR 32.0 against 30.5 %, both 20.6 against 20.3 %; failed slope unseen by both 49 against 44 %.
- A first version used average slopes and said almost nothing was hidden. It failed this check and was replaced.

## Limits
- **Being able to look is not the same as having looked.** These satellites take pictures only where asked. Whether any did before 26 August is unknown.
- Orbits are today's. In summer 2026 some satellites flew elsewhere, and some may not have been in orbit.
- Angle ranges and look sides are the makers' nominal values, typed by hand; only ICEYE's (20 to 40 degrees) was checked against its documentation. All ICEYE satellites in the public list were counted, working or not.
- ICEYE, Capella, Umbra, StriX and iQPS use short waves, which lose track of snow, ice and loose ground sooner than NISAR's long waves. Daily return makes up for part of that.

## What can be had
- **Free before the collapse:** only Sentinel-1 and NISAR. Checked and empty for this slope: ICEYE's open catalogue (728 images), Vantor's disaster collection (33 scenes; four cover the slope, all in September), Umbra's Nepal folder (all after 28 August).
- **Free after the collapse:** Vantor, 18 September 2026, 6 to 7 % cloud, over the slope. Could show new cracks beside the scar.
- **Also free after the collapse:** Capella's open catalogue (2,286 terrain-corrected images searched) holds two spotlight images over the slope, 28 August 04:38 UTC (Capella-13) and 31 August
  09:02 UTC (Capella-20), and a strip nearby from 26 August 21:41 UTC. None from before. The two over the slope come from different satellites, so they cannot be paired to measure movement.
- **ALOS-2:** 242 free scenes, 2014 to March 2025, about 60 GB each. History only.
- **JAXA** may have free disaster images of this event. Its ALOS pages have been shut since 9 December or earlier because of "unauthorized access" to its data distribution system
  ([notice](https://earth.jaxa.jp/service-status/en.html), updated 22 December). Its other portal, G-Portal, is stated to work as usual but needs an account.

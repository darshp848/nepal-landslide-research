> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# sky: can a river sensor reach a satellite from the bottom of the valley?

24 December 2026. Rule `data/gaps/SKY01.md`, hashed with the script before the run (`code/gaps/sky01.py`). Table `data/gaps/sky01.csv`. Idea: outside adviser (`codex_06_hardware.md`), and the kill mark is the adviser s.

**Not with Iridium, at river level. With a satellite that stands still, it depends on where it stands.** All 56 planned river sites in Nepal, both valleys:

| Antenna | Iridium: sites where at most 5 % of messages wait over 2 minutes |
|---|---|
| At the river bank | **1 of 56** |
| Best spot within 500 m (median climb 339 m) | 3 of 56 |
| Best spot within 1 km (median climb 721 m) | 23 of 56 |
| Flat ground, as a check | no wait at all |

- The valley walls hide the sky up to 31 degrees on average. At the typical site 41 % of messages would wait more than 2 minutes, at some more than an hour.
- **A satellite standing still over 83.5 degrees east is in view from 56 of 56**, high in the south. Seeing it is not the same as being served by it: a provider may use another satellite for Nepal. Sites in view by position (added after the frozen run): 44 E 37 of 56, 64 E 54, 70 to 76 E 55, 83.5 and 90 E 56, 98 E 54, 105 E 53, 110 E 47, 125 E 30, 143.5 E 7. Ask the provider which satellite serves the valley, and whether Nepal allows the unit. Other moving-satellite services (Kineis, Myriota) were not computed. That valley walls block low satellites is well known; only the count for these sites is ours.
- So: a relay high on the valley side, or a service on a fixed satellite, or mobile and radio first with the satellite as reserve.

**Checks.** By hand: at a 33 degree horizon the 66 working satellites give about one third of the time in view, which fits. All 80 listed satellites were counted, spares too, so the real result is slightly worse.
**Not covered:** trees, buildings, storms, time to register and send. The terrain model has 30 m cells and can miss a gorge wall. Two valleys only.

## Starlink (added after the frozen run, on the user s suggestion)
- 9,484 satellites from the same list, 25 degrees minimum height, 2 degrees above the terrain, 3 hours in 10-second steps. **From the river bank at all 56 sites one was always in view, about 24 at once at the median site.** No gap at all.
- This is geometry only: not a test of the dish, its power, snow or service.
- **Not licensed in Nepal** as far as found: a report of 22 December 2026 (Asia Daily, written with AI) says no licence has been announced and the dispute is over full foreign ownership; Nepal s telecom authority warned against unlicensed satellite internet at Everest base camp in May 2025.
- The small dish averages 25 to 40 W by its own specification, 0.6 to 1 kWh a day: too much for the unit on the slope. Whether a solar relay can carry it through a cloudy week is not tested.

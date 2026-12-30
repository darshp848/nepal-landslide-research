> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Can drones put movement sensors on a dangerous slope?

**Drop this version.** With 5 units, half lost in the first month, the cluster found a slope moving 5 cm a day within 24 hours in 8 % of simulated runs [M]. Under 60 % means drop. Drones can carry the units, but too few survive, and at Langtang the law forbids the flight.

*[M] measured or calculated here, [R] reported by others, [G] guessed. Research, not a warning system.*

## Against the pass marks
| Mark | Needed | Result [M] |
|---|---|---|
| Found within 24 h | 90 % | **8 %: drop** |
| False "slope is moving" calls a year | at most 1 | 0.2: pass |
| One holding method: safety factor 2, 35 degrees, two surfaces | yes | no: glue holds only rock, a screw only ice |

Two units must agree: one sliding unit looks like a moving slope. Real drone-placed units were lost at about two per unit and year (only 3 losses: very uncertain) [R]. Then two are alive only 36 % of the time [M].

With no losses after the first month it is 28 %; with every guess at its best as well, 86 %. Ten units refilled monthly reach 84 %, using about 40 units a year [M].

![Finds and false calls](../cloud/droneplace/figures/fig2_slope_or_sensor.png)

## The flight
- Heavy drones carried 15 kg to 6,000 m (2024) and 47 kg above 6,300 m (2026) [R]. The small Iceland type manages 0.9 kg at 5,000 m [R]; the next size up about 2 kg [M].
- Lower it on a line; do not land. Air under a heavy drone hits the ground at 11 m/s from 20 m up, 6 from 40 m [M]; fresh snow drifts from about 7 [G].
- **Law, read in the original (Home Ministry, 2019):** no drone of any kind within 5 km of a border. The whole Langtang scar lies 3.2 to 4.3 km from it [M]. Elsewhere: hand flying only, daylight, wind up to 10 knots, no rain or snow, within 300 m of the pilot, 100 m high, 15 minutes, three-month permits. Disaster flights need approval. No later change found.
- Weather allows about 41 of 61 days in October and November, almost none if gusts count [M]. Winter refills can wait 24 days.

## The unit
It weighs 1.6 to 1.8 kg [G]: 2 kg is realistic. Parts cost 570 to 680 dollars: 400 is not (most prices unchecked). It measures position every 3 hours, tilt and shaking. Batteries last about 220 days at -25 C, or 125 at the Iceland unit's power [M].

![The unit and how it is placed](../cloud/droneplace/figures/fig1_unit_and_placing.png)

No good answer for loose rock (a cord round a boulder fails under deep snow) or snow (it slides). Weights, feet and spikes fail everywhere. On a glacier, weekly test off, 7 false calls a year [M].

## Getting data out
| | Battery for a sunless week, -20 C [M] | Allowed in Nepal? | Place |
|---|---|---|---|
| Mobile network | 2 kg | yes; signal unchecked | relay, first choice |
| Iridium, or fixed satellite | 1.4 kg, few bytes | rule for unattended units not found | relay, reserve |
| Starlink, always on | 70 to 110 kg, 410 to 660 W panel | **no licence** (22 December) [R] | nowhere |
| Starlink, 15 min a day (or only on alarm) | 3 kg, 17 W (2 kg, 12 W) | no licence | relay, once licensed |

The slope unit gets only short-range radio. Starlink carries photos and full waveforms but needs minutes to start: never the only alarm path.

![Holding and links](../cloud/droneplace/figures/fig3_holding_and_links.png)

## Watching from outside
| Tool | Job |
|---|---|
| Ground-shake sensor on firm ground | Warns **after** a collapse starts. Tibet 2022: 12 triggers, 9 real, 2 false, 1 earthquake [R] |
| Camera across the valley | Movement over days; too often clouded for live warning [R] |
| Small radar | Movement through cloud; over 100,000 dollars [G] |
| Units on the slope | Might show movement **days before**; no Himalayan example found |

Build the ground-shake station first. It, the relay and a camera go in on foot without a flight permit; park and radio permission still apply. Slope units are worth it only on a known slope outside the border strip, with refills.

## Done before
At Montserrat one unit glued on rock worked nine months ([2026](https://doi.org/10.3390/drones10110843)). In Iceland light legs failed; a crevasse took one unit ([2026](https://doi.org/10.1029/2025EA004549)). In China 3 of 6 drops held ([2024](https://doi.org/10.1080/19475705.2024.2366374)). Tibet station: [2023](https://doi.org/10.5194/nhess-23-3015-2023). DOIs checked.

**Next:** `test_plan.md`, bench then quarry. Stop if more than 5 of 10 units are lost in 90 days.

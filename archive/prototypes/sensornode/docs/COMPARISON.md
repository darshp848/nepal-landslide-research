> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Comparison with existing systems

Sources were opened on 2026-12-24. All 61 rows with quotes and links: [SYSTEMS.csv](SYSTEMS.csv). For many sources only the abstract or the maker's page could be read; the column `read_level` says which.

**The idea is not new.** Geophones beside a channel, two-of-three voting, downstream order, LoRa alarm links and cheap nodes have all been published. We found no published unit that joins a geophone and a radar level gauge, votes between separate units over LoRa, and was tested in Nepal on a real flow. That is a gap in our search, not proof that nobody has done it. Ours has not been tested on a real flow either.

## Results of others against ours

| System | Decides by | Result | Warning time | This design |
|---|---|---|---|---|
| [Illgraben](https://doi.org/10.1007/s11069-008-9303-x), Switzerland | Geophones, radar level | 20 alerts, 1 false | 5-15 min | Same two kinds of sensor. **Theirs is proven in the field, ours in a simulator** |
| [Illgraben with machine learning](https://doi.org/10.1029/2020GL090874) | Seismometers | 13 of 13 flows in 2020, 0 false | "tens of minutes to hours" gained | Better than our geophone channel: ours alone misses most flows |
| [Bondo](https://www.geopraevent.ch/project/rockfall-and-debris-flow-monitoring-bondoval-bondasca/?lang=en), Switzerland | Radar, trip lines, seismometers | Worked in 2017, one station damaged | 2-4 min | Closest in danger: a rock collapse that turns into a flow |
| [Gadria 2014](https://doi.org/10.5194/nhess-15-1545-2015), Italy | Two of three geophones | 1 flow found, 2 false in 51 days | about 3 min | Why we do not vote with geophones alone |
| [Gadria, later rule](https://doi.org/10.1029/2018JF004683) | Two geophones, in downstream order | All flows in 3 seasons, 0 false | not in the abstract | Source of our order rule |
| [Infrasound and geophone](https://doi.org/10.3390/s18051658), 9 Alpine sites | Both on one unit | 7 false in 77,300 h | seconds to 10 min | More sensitive to weak flows, years of field data |
| [Sedongpu](https://doi.org/10.5194/nhess-23-3015-2023), Tibet | Geophone level, then two experts | 12 crossings in 2022: 2 false, 1 earthquake | not given | Same kind of valley. Needs people awake; ours decides by itself |
| [ERLAWS](https://doi.org/10.1007/11157_2016_38), New Zealand | Geophones at three sites | Worked in 2007, about 1 false activation a month | up to 2 h | $300,000 in 2002, presumably New Zealand dollars |
| Taiwan, [Shenmu](https://doi.org/10.5194/nhess-2022-270) | Geophones, wires, rain | False alarms called inevitable, no number | | |
| [Raspberry Shake](https://shop.raspberryshake.org/product/turnkey-iot-home-earth-monitor-rs-1d/) | Records only | No flow alarm | | US$295-835; similar noise (0.08 um/s); needs a Raspberry Pi, 5 V 2.5 A and a network |
| Nepal river gauges | Water level every 10 min | On 26 August 2026 the 08:40 reading [came, 08:50 did not](https://english.onlinekhabar.com/rasuwa-flood-early-warning-system.html); five stations lost | none: public alert after [38 min](https://kathmandupost.com/national/2026/09/02/nepal-sent-its-disaster-alert-38-minutes-after-the-glacier-collapse-it-wasn-t-enough) | Ours reports within seconds, and a lost unit counts as a hint |
| [Upper Bhotekoshi](https://www.aljazeera.com/amp/features/2013/5/22/saving-nepalese-villagers-from-flashfloods), Nepal | Water level, sirens | No count found | 5-8 min, by the operator | |
| [Community flood system](https://dialogue.earth/en/regional-cooperation/community-cooperation-across-nepal-india-border-saves-lives-during-floods/), Nepal | Water level, people | No count found | | US$3,500 in 2021 |

## Closest to this design

1. [MAMODIS](https://doi.org/10.1051/e3sconf/202341503025) (2023): geophone, infrasound, an input for a radar level gauge, LoRa alarm link, 12 Alpine sites. No price given. **If it can be bought or borrowed, that may beat building.**
2. [Nadi-Prahari](https://github.com/Lakshya44444/nadi-prahari) (2026): geophone, LoRa, village siren. Software only, tested on one recorded flow.
3. [Ye et al.](https://doi.org/10.3390/rs11131512) (2019): 20 radio nodes under US$100 each. All three flows found, with the computer elsewhere.
4. [Dini et al.](https://doi.org/10.5194/esurf-9-295-2021) (2021): radio tags in boulders in the Upper Bhote Koshi, Nepal. Many mobile network failures.

## What is better, what is worse

| Better, if it works as designed | Worse |
|---|---|
| About US$250 a unit with mounting, about US$900 a group in parts | **No field record at all.** The Alpine systems have years |
| Each unit decides and can switch a siren without internet, power line or phone network | Nobody is yet responsible for repairs. In Nepal, systems have failed from [lack of upkeep](https://tools.wri.org/node/33419), not lack of technology |
| Two different sensors, and a vote between places | Needs a bridge or cable above the water, at most 10 m high (40 m with the dearer radar) |
| Rises, order and speed are checked, so an earthquake alone gives no alarm | Weak flows are heard only by the radar |
| Low battery, broken sensor and "lost after shaking" have different messages | Radio reach in a winding gorge is a guess until tested |
| Everything open: drawings, code, tests, bad results | Radio approval in Nepal is not settled |

## Why would anyone use it?

- **For places that will not get a professional system soon**, as a second line beside official gauges, when somebody nearby will look after it.
- **To collect data.** No near-river shaking record of a Himalayan flood was found in our search. Even without an alarm, three units that record one would be worth their price.
- **To learn.** A student team can build it, test it beside a road, and see where it fails.

**Not a reason:** replacing an official warning system, or telling people that they are safe.

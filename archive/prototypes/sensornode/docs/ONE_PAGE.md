> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# A sensor that notices a flood wave and warns the next village

*One page for everybody. Status: a design and a computer test. Nothing has been built.*

**The problem.** On 26 August 2026 a mountainside fell in Rasuwa, Nepal. Nobody can say well which slope will fall next. But the wave of mud and water needed about 8 minutes to reach the border 22 km away, and about 1 hour 45 minutes to reach Galchhi, roughly 90 km down. The first public warning came after 38 minutes.

**The idea.** Put three small boxes along the river, about one kilometre apart. They do not try to guess which slope will fall. They notice the wave when it passes.

![Three units along a river: the wave passes the first two, the village further down is warned](idea.svg)

**How it works.** Each box has an "ear" in the ground that feels shaking, and an "eye" above the river that measures the water level. The boxes talk by radio, without phone network or internet.

- One box alone never gives an alarm. **Two must agree**, and what they see must move down the valley.
- An earthquake shakes all boxes at the same moment. A truck shakes the ground but does not lift the river. Neither gives an alarm.
- Every box says "I am alive" every ten minutes. If it stops, the message says whether its battery was empty or whether the ground had just been shaking.

**How much time would it give?** From the moment the second box sees the wave:

| Distance to the village | Fast river flood (10 m/s) | Wave as fast as in August 2026 (48 m/s) |
|---|---|---|
| 5 km | 8 minutes | less than 2 minutes |
| 10 km | 17 minutes | 3 to 4 minutes |
| 20 km | 33 minutes | 7 minutes |

Somebody must then sound the siren, and people must know where to run. That part is not in the box.

**What we know, and what we do not.**

| Tested in a computer | Not tested at all |
|---|---|
| In 900 made-up floods with healthy boxes, all gave the alarm in time | Real floods, real rivers, real trucks |
| In 1300 made-up disturbances (trucks, rain, animals, earthquakes), no false alarm | A built box: cold, water, lightning |
| Broken parts were noticed | Radio in a real gorge |

- **Weak spot:** the eye does most of the work. If all eyes are broken, the ears alone miss most floods. So each box needs a bridge or cable to hang the eye above the river.
- **Another weak spot:** large animals at all boxes at the same moment did fool it.

**Cost.** About US$220 a box in parts, not the US$150 we hoped for. About US$900 for three boxes, posts and one phone link, without shipping, customs and work.

**What next?** Build one box and test it on a table, then beside a road, then beside a creek. After that, beside a stream in the Alps where such flows come every year. Nepal comes last, and only together with the people who live there and the authorities.

**This is not a warning system. Nobody should feel safer because of it.**

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks, written before the first result

Written 24 December 2026, before any picture was tracked. Later changes are listed at the bottom with their reason.

## The marks

| | Mark | How it is counted here |
|---|---|---|
| M1 | A 5 cm shift at 2 to 3 km is found within 24 h in at least 9 of 10 trials | Judged separately at 2 km and at 3 km; both must reach 90 %. At least 10 trials that count at each distance. **Found** = the program says MOVED for at least one zone that really moved, in a message sent within 24 h after the shift. A trial counts if at least 3 hourly pictures in those 24 h are not more than half hidden (by the truth, not by the program). The share over all trials, blind days included, is reported next to it |
| M2 | At most one false "moved" in 30 days of made-up weather | Every 30-day run is judged alone; each must have at most one false episode. An episode = MOVED in any zone while nothing moved; messages less than 24 h apart are one episode |
| M3 | "Cannot see" in at least 95 % of pictures that are more than half hidden | Hidden point = less than 30 % of the light contrast of the slope gets through the cloud. All pictures of all runs together. The share of clear pictures (under 20 % hidden, no snow) wrongly called "cannot see" is reported next to it |
| M4 | **Stop** if the scatter of an unmoved target stays above 5 cm at 2 km after correction | Standard deviation over all usable hourly pictures of the shift of a zone, worst of the two axes, median over zones. The value of the worst zone is reported too |

Extra, not pass marks: smaller shifts, slow creep, real pictures, run time, power (aim: under 0.5 W on average).

## Order of work
1. Commit this page and the first `settings.json`.
2. Tune on made-up scenes with seeds 1 to 99.
3. Commit the final settings ("freeze").
4. The seeds of the judging scenes are taken from the hash of the freeze commit, so nobody could have looked at them. Run once. Report whatever comes out.
5. If a mark fails, that stays the result. A repaired version may be judged on new scenes, but the first result stays in the table.

## The made-up camera and its troubles
12 megapixels (4056 x 3040), 50 mm lens at f/4, 1.55 um pixels: 6.2 cm a pixel at 2 km, 9.3 cm at 3 km. So 5 cm is 0.81 and 0.54 pixel. A burst of 8 pictures each daylight hour (11 a day).

| Trouble | Size | Basis |
|---|---|---|
| Sun moving, cast shadows, flat light under cloud | from sun position at 28 N | calculated |
| Camera turning | 6 px daily swing, random walk 0.5 px an hour, one knock of about 25 px in 30 days, roll 0.1 mrad, wind 0.3 px | guess |
| Zoom from heat | 15 ppm a degree | guess, typical of lenses |
| Fast shimmer | 0.42 px a picture at noon at 3 km, blur to match | calculated from refractive turbulence 1e-14 (guess) |
| Slow bending of light by warm and cold air | 0.34 px for each 0.01 C/m at 3 km; the gradient swings by about 0.03 C/m a day plus 0.02 at random | formula; size of gradient is a guess |
| Part of that bending that differs across the picture | 10 % of it, patches of about 1000 px | **guess, and the one that matters most**; it is varied from half to four times |
| Fog, cloud, rain, haze | hourly weather, often bad, as in a monsoon | guess, compared with 31 % clear satellite looks |
| New snow | about twice in 30 days, melts in patches | guess |
| Sensor noise, exposure changes, JPEG steps of 8 bits | from the light reaching each pixel | calculated |

## Real pictures
- **Suldenferner, Italy** (Zenodo 1039841, CC BY 4.0): a fixed camera, a picture every 15 min for 24 days in 2015, rock faces that stand still and a glacier under rubble that moves, in the same view. Used hourly. (a) Scatter of still rock in pixels and microradians. (b) The glacier must be seen to move while rock does not. (c) A known shift of 0.54 and 0.81 px is added to some rock patches by computer and must be found within 24 h.
- **Grabengufer, Switzerland** (Zenodo 14260180, CC BY 4.0): weekly pictures of a fast landslide, a second look.
- No settings may be chosen from the judging part of the real series: the first 8 days are for tuning, the rest for judging.

## Changes after this page was first committed
Made before the freeze, no mark changed:
- Watched area cut into 30 zones instead of 12, because a moving block seldom fills a large zone.
- The movement is the middle value of the patches in a zone. Adding the correlations of the patches first was tried and was worse at 3 km.
- Tuning runs lasted 20 days with 6 pictures a burst to save time. Judging runs last 30 days with 8 pictures, as written above.
- Judging: 4 scenes at 2 km and 4 at 3 km. Shifts of 5 cm at noon of days 8, 12, 16, 20 and 24, each in a side branch, so the 30-day run itself holds no movement. Seeds: `scripts/judge.sh`.
- The simple method (one fixed reference picture, plain correlation) is judged beside it for comparison; the marks apply to `main` only.
- Real series, judging part: 29 August to 13 September 2015, planted shifts from the sixth day on, every second day, on 4 patches of still rock.

## Version 2, written before its judging
Version 1 was judged on the real series first and called still rock MOVED after new snow. A skeptical review then showed, by experiment, that version 1 also forgot steady creep, lost jumps larger than its search range, forgot movement during long cloud, and stayed blind after a big knock. These are repaired. The marks M1 to M4 are the same. The results of version 1 stay in the README.

Made harder than for version 1:
- The uneven bending of light now also has a part that lasts a whole day, as strong as the hourly part (a guess).
- Rock contrast differs from scene to scene.
- A zone that the undisturbed run also calls MOVED in the same hour does not count as found.

Judged on data not used before:
- 8 new made-up scenes, seeds from the hash of the version 2 freeze commit (`scripts/judge2.sh`), 30 days, 8 pictures a burst.
- Air error half, double and four times as strong, one 20-day scene each at 3 km. Not a pass mark.
- Hard cases, one new scene each at 3 km. Expected: creep of 1 and 5 cm a day is called MOVED on most clear days after 6 cm in total; a jump of 75 cm is called MOVED and measured within 5 cm; 20 cm during 12 blind days is called MOVED within two clear days; after a knock of 130 px and after two snowy first days the program works again within 5 days. No single one is a pass mark.
- Real pictures of another year: Suldenferner, 15 June to 15 October 2016, one a day (Zenodo 2424684, CC BY 4.0), `scripts/real_daily.py`. Nobody has looked at them yet. Asked: false MOVED on still rock, planted shifts of 0.54 and 0.81 px found.

### Version 2 was frozen three times
The first freeze (results/freeze2_commit.txt, first line) was judged on the real pictures of 2016 only. It failed: a zone that was under snow at the start stayed blind all summer, because references were not renewed when part of the view had changed. Its made-up judging runs were stopped after a few minutes, before any result was looked at. The fault was repaired, and 2016 became a tuning year. The second freeze is judged with new seeds, and on real pictures of 2017 (13 July to 15 October, one a day, camera turned in between). Of 2017 only the picture of 13 July had been looked at, to draw the outlines.

The second freeze failed on 2017: after weeks of snow, two still zones were reported 3 and 13 pixels away, because a trial position of the wide search was counted as movement (`results/real_daily_2017_judging.txt`). Its made-up runs were again stopped before any result was looked at. Repaired; 2017 became a tuning year. One 2017 picture was taken an hour later than the others and the test script did not tell the program so; it now passes the true hour, as `station.py` always did.

The third freeze is the last one. It is judged on new made-up scenes and on real pictures of 20 May to 28 July 2018, one a day, which nobody has looked at. Whatever comes out stays.

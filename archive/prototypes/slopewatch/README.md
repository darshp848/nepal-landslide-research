> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# slopewatch

**Research prototype. Not a warning system. Nobody may rely on it for safety.**

New images from the radar satellite NISAR are public within hours, but nobody has the duty to look. This tool looks. For each mountain corridor you choose, it writes one page: which images are new, which are overdue, how long publication took, and how far the ground you listed has moved.

The page says "look here", never "it will fall". In our blind scan none of 5,574 movement alerts was followed by a known collapse.

## Use
Python 3.11 or newer. In this folder:

```
pip install -r requirements.txt
python -m slopewatch check                                  # reads NASA's public list, no login, writes the reports
python -m slopewatch madeup trial.h5                        # an invented file to try the next step
python -m slopewatch measure --corridor bhotekoshi_trishuli trial.h5
```

Reports, history and downloads go to `slopewatch_data/`. Run `check` once or twice a day, for example from cron; NASA says it keeps urgent files for only 30 days, so the local history remembers them.

**Choose your own ground** in `settings.toml`: a corridor is a box, an area is an outline in degrees. Add `slope` and `downhill_azimuth` if you know them, and the page tells you whether each viewing direction can see that slope. All rules and limits are in the same file.

**Downloading** real displacement files (type GOFF) needs your own free NASA login. Fetch them in the browser, or set `EARTHDATA_TOKEN` (or `EARTHDATA_TOKEN_FILE`) and run `python -m slopewatch fetch <file name>`. The token goes only to NASA and ASF, and is never printed or stored.

## How movement is measured
The middle value inside your area minus the middle value of a ring 500 to 1,500 m around it. To learn the error, the tool lays the same outline on up to 200 places nearby and sees how far those readings stray from zero. A reading is flagged only above 20 cm and above 1.25 times its error. Images taken flying north and flying south are shown apart, never mixed.

## What it cannot see
Slopes that face the wrong way, ground under wet snow, and anything that happens in the 12 days between two images. Less than about 20 cm is never flagged. "No clear movement" is not "safe".

## State
The list step ran on the real public list. **The movement step has only ever read made-up files.** See [STATUS.md](STATUS.md) for results and gaps, [PASSMARKS.md](PASSMARKS.md) for the marks set beforehand.

## What exists already
Earthdata Search can [mail you about new files](https://nsidc.org/ru/node/417896), and `asf_search`, `earthaccess` and `podaac-data-subscriber` can list or fetch them. In Tuscany a [regional service](https://link.springer.com/article/10.1007/s10346-019-01249-w) has watched slopes with the Sentinel-1 satellites since 2016. New here is only the small combination: your list of slopes, delays, gaps, and a reading with its error. Sentinel-1 has a place in the code (`sources/`) but is not built.

Tests: `pip install pytest`, then `python -m pytest tests`. The marks: `python marks_watch.py`, `python marks_measure.py dev`.

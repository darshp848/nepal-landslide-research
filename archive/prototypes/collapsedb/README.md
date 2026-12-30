> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# collapsedb: a shared list of collapses

**Two good lists already exist and can simply be extended: the glacier break-off database and the USGS list of landslides that shook the
ground.** This folder joins them with five others, adds what they lack, and has the additions ready to give back.

**What it is for.** Every warning idea in this project was short of one thing: a dated list of rock and ice collapses that also holds the
small, harmless and missed ones and says how each was found.

**What is in it.** 1,172 collapses from 1890 to December 2026, and 3 alarms that rang for nothing. 165 are known to have been harmless, 68
killed people; for 840 nobody says. Each value carries its own source and licence. "Not known" and "looked, and there was none" are two
different things.

**Look at it.** Open `out/index.html` in a browser: a map with filters. It needs no internet. For a spreadsheet, open
`out/collapses.csv`; every value with its source is in `out/values.csv` and `out/collapses.geojson`.

**Ask it** (Python 3.9 or newer, nothing to install):

| Question | Command | Answer today |
|---|---|---|
| How many collapses per year at places that failed before? | `python3 cdb.py again` | 480 in all, about 12 a year since 2000. Where every image was checked: 2.3 a year in Saint Elias, 0.9 in Chugach, 0.1 in Glacier Bay |
| Which had a seismic station within 20 km? | `python3 cdb.py station` | 394 |
| Which were found only in images? | `python3 cdb.py images` | 349, all in Alaska; 83 of them had an open station within 20 km |

**Add to it.** `GUIDE.md` shows how on one page. The program refuses faulty records and says why in plain words.

**What it does not tell you.**
- An empty area on the map means that nobody looked, not that nothing fell. Counts grow with watching.
- Nothing here says that a slope is going to fall. Nobody may rely on it for safety.
- Only 23 collapses say anything about a warning. For 504 we do not know how they were found.
- The program that looks for double entries is not good enough to work alone: it wrongly joined 5.8 % of the difficult pairs, and the
  mark was 2 %. So a decision is written down for every pair, made here by an AI session, not by an expert.

More: `STATUS.md` (what was run, what failed), `SOURCES.md` (lists and licences), `PASSMARKS.md`, `HANDCHECK.md`.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Sources, licences, and what was left out

Source credits are in the [registry](sources/registry.json). The repository license applies to original software. The data retain their individual source terms.


| Source | What it holds | What it lacks | Licence | Rows used |
|---|---|---|---|---|
| [USGS seismogenic landslides 4.0](https://doi.org/10.5066/P90VGCSK) (the data behind the ESEC list) | 338 events that shook the ground, times to the second, volumes, how far they were heard | Harm, warnings, events nobody heard | CC0 | 250 |
| [Glacier break-off database 1.0](https://doi.org/10.5281/zenodo.19477908) (Bashkova and Rupper; preprint essd-2026-481, 502 events in the text, 500 in the file) | Ice falls and glacier detachments since 1900, many of them harmless | How each was found, stations, warnings, pure rock falls | CC BY 4.0 | 490 |
| [Saint Elias](https://doi.org/10.5066/P97JTGDH), [Chugach](https://doi.org/10.5066/P14MQPGO), [Glacier Bay](https://doi.org/10.5066/F7C827F8) | Every rock avalanche of 0.1 km2 or more seen in Landsat images | Volume, harm, whether it was heard | CC0 | 362 |
| [Rock and ice avalanches in High Mountain Asia](https://doi.org/10.5281/zenodo.10458200) | 60 rows with severe consequences | Exact days | CC BY 4.0 | 48 rows, 72 events |
| [USGS earthquake catalogue](https://earthquake.usgs.gov/fdsnws/event/1/), types landslide, rockslide, avalanche | Mostly small, recent, Alaska and California | What fell, how much | US public domain | 66 |
| [Sedongpu alarm 2022](https://doi.org/10.5194/nhess-23-3015-2023) | 9 collapses an alarm caught, 3 false rings | Misses | CC BY 4.0 | 12 |
| [Veslemannen](https://doi.org/10.1007/s10346-020-01609-x), place from [Kartverket](https://ws.geonorge.no/stedsnavn/v1/) | 16 evacuations, 1 collapse | | CC BY 4.0 | 1 |
| This repository: `data/forecast`, `data/results/notquake`, `docs/notes/event.md` | Warnings, deaths, alarm rules tried afterwards, Nepal 2026 | | own | 32 cases, 41 tests |
| Open station lists of 19 data centres (FDSN) | 51,197 stations with their dates | Closed networks, many old ones, the Romanian centre (did not answer) | facts, open to all | |
| Coastline: Natural Earth 1:50m | | | public domain | |

## Extend, do not copy

**The glacier database and the USGS list can both simply be extended; neither needs a rival.** What we can add for each is ready in
`out/giveback/`, by their own row numbers: matching events, stations, alarms, faults we met, events they do not hold. Nothing has been
sent to anybody. The makers of the glacier list say it is meant to be updated; the USGS/EarthScope list has a
[page for contributions](https://www.iris.edu/ds/products/esec-contribution-guide/).

## Left out because of the licence or because it is unclear

| What | Why |
|---|---|
| [UGLC landslide collection](https://doi.org/10.5281/zenodo.18643456), over a million entries | The data are CC BY-**NC**; only the later releases of the program code are CC BY. It also leaves avalanches out |
| Ekström and Stark 2013, table S1 (14 of our earlier test cases, among them Seti 2012 and six on the Siachen) | Table of a journal supplement, no open licence found |
| Cases of our earlier test marked "general knowledge", Wikipedia or news | No source to name |
| Liu 2021, High Mountain Asia; the Mont Blanc lists | No open table found |
| ICIMOD | No open list of rock and ice avalanches found; its glacier-lake flood database (CC BY 4.0) is about floods |

## Left out for other reasons
`data/left_out.csv` holds every row with its reason: debris flows, floods, mine collapses, snow avalanches, undated and prehistoric
events, events entered twice, and 9 cases of our own whose coordinates had been written from memory (Vajont, Randa, Val Pola, Jure and
others). Those are worth adding: see GUIDE.md. Slopes that have not fallen are left out without naming them.

## Making the tables again
Download the files behind the links into one folder (`gf/gf.xlsx`, `hma/p1.xlsx`, `db/lsseis.db`, `ls/Events.csv`, `se/`, `ch/` unpacked
shapefiles, `gb/gb.xlsx`, `cc/*.csv`), then `python3 -m core.extract FOLDER`; for stations, FDSN text answers at channel level for
BHZ, HHZ, EHZ, SHZ, then `python3 -m core.stations FOLDER`. Free comments were not copied, because some name private persons.

> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status, 24 December 2026

## Pass marks

| # | Mark (set before the first result) | Result |
|---|---|---|
| 1 | Every record passes the checks, every value has a source | **Met.** 1,175 records, 20,925 values, 0 refused, 0 without a source. 24 kinds of broken record are refused for the right reason |
| 2a | At least 95 % of 50 planted doubles found | **Met.** 50 of 50 |
| 2b | At most 2 % of true pairs of different events wrongly joined | **Missed.** 25 of 434 hard pairs (5.8 %). Over all 30,743 pairs of the test half it is 0.08 %, which does not count |
| 3 | Out and in again changes nothing | **Met,** byte for byte, through CSV and through GeoJSON |
| 4 | At most 1 mistake in 30 records compared with their source | **Missed.** 2 mistakes. After a repair, a second draw of 30 had 1; that does not undo the first |
| 5 | Three questions, one command each | **Met:** `again`, `station`, `images` |

**On 2b.** Four of the 25 look like one event that the source had entered twice. That is our own judgement, the weakest case being the ice
falls of 18 March 1905 on two neighbouring glaciers with different volumes. Without them the share is 4.9 %, still a miss.
Most others are falls at one glacier in the same month or year, or two deposits between the same two images; with dates and places alone
they cannot be told apart. The finder therefore never joins anything itself: it makes a list, and `sources/decisions.csv` holds the
decision and reason for each pair. The settings of the finder were chosen on the other half of the data and the test half was run once,
with the program as of the second commit in this folder (`core/finder_test.py`, then named `cdb/`).

## What was run here
- Seven lists (1,333 rows) and three smaller sources read. That gave 1,260 events; 78 were joined with another list. 147 rows and cases were
  left out, each with a reason in `data/left_out.csv`.
- The finder test, 50 tests, both hand comparisons, the web page in Chromium (light, dark, narrow; no errors, no internet access).
- Two faults of the glacier database decoded: years stored as Excel day numbers, day and month swapped. Where both readings stay possible the
  wider range is kept.

## What was calculated
- Stations within 20 and 100 km, from open station lists and the distance on a sphere. A station counts if it was listed as open on at least
  one of the possible days; a station listed under two networks counts once. Whether it recorded that minute was not checked.
- "Same place": as far apart as the errors of the two positions, at least 150 m each. This gives 36 repeat places with 118 events in Saint
  Elias; the survey's authors say 34 with 122. With 1 km for all lists, the 480 repeats become 574.

## What is only reported by others
Everything else: dates, volumes, harm, triggers, warnings. The deaths of August 2026 in Nepal (4,027) are the figure in `docs/FINDINGS.md`.

For three warnings (Bingham Canyon 2013, Preonzo 2012, Brienz 2023) our own table names the paper only for the evacuation, not for the word "warning".

## What was guessed
- The place error at Sedongpu (6 km), Tsangbu Ri (0.5 km) and Veslemannen (1.5 km). Each is marked "our estimate".
- That the volumes of the glacier database are millions of cubic metres, although its read-me says cubic metres. The size of known events leaves
  no other reading.
- That a USGS place error of 0 means "mapped, error not stated". It is entered as not known.
- Some joins, for example two entries of April 2009 in Hunza, 2.3 km apart, one calling it ice and the other rock.

## Missing
- A human check. All decisions and comparisons were made by an AI session.
- Misses of real alarms: one record says "missed" (Nepal, August 2026). For 41 collapses it is noted what four alarm rules would have done.
- How 504 collapses were found, and harm for 840. The glacier database does not say the first, the Alaskan surveys not the second.
- Asia, the Andes and the Caucasus are thin; Africa is empty.
- Images before and after exist as dates for the Alaskan surveys only, not as scene names.
- Contact with the makers of the other lists. `out/giveback/` is ready; sending it is for the owner to decide.
- A licence for this repository. Until there is one, others cannot safely reuse our own additions.

## What this folder needs from others
`data/forecast/catalogue.csv` gives most coordinates as "recalled"; with sources, nine more collapses could come in,
among them Vajont, Randa and Val Pola.

## The skeptical review
A second AI session reviewed the finished folder and tried to refute it. It reproduced the counts, both finder results and all source tables, and found
12 faults, among them: one warning that was none (Sedongpu 2021), four records that said "no warning" where the paper is only silent, sums of two
collapses on one record, a sentence pointing to a slope that still stands, stations counted twice, and doubles that `add` let through. All
were repaired except one: the two hand-check draws cannot be repeated by the seed alone, because the list has changed since; the drawn ids are in
`HANDCHECK.md`. Its live check of station lists agreed for all 6 records within 20 km and for 4 of 6 within 100 km; the two others differ by
stations whose channels were not open that day.

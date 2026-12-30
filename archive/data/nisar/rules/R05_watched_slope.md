> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R05. If somebody already watches one slope, how often does NISAR say "it moved, decimetres" on an ordinary one?

Asked for by the coordinator after the holdout (H01) had been read. Written before any outline was read in a holdout or event window other than Langtang.

## Known when this was written
- H01 and all its results, among them 56 offset alerts per 1,000 km2-months, as often uphill as downhill. The windows are the same 17, so they are not fresh for offsets.
- Design runs on Langtang only (`watch_pilot.py`, `watch_pilot2.py`, smoke test of `watch_run.py`, 22:24 to 22:30): the scar reads +60 cm downslope in offsets and +61 cm in
  two-band on 26 Jul-19 Aug; of about 87 measurable ordinary outlines there none reads 20 cm or more in five summer pairs. In 18 earlier pairs the scar reads
  -7 to +28 cm. A signal-to-noise cut of 5 was tried and dropped because it makes the scar itself unmeasurable (ring cover 0.24).
- On the scar the pair before (14-26 Jul) reads +8 cm. So the "two pairs in a row" version would have missed the scar; that is known now.

## Slope unit
The refined scar outline (0.75 km2, 117 cells of 80 m), turned so that it faces the local downslope direction (10 degree steps), centred on a random cell.
240 separate outlines per window (at least 100, else the window is reported and left out), seed 20261224 + window number. Centre cell and outline median between 25 and
60 degrees; no RGI 7 cell inside. Visibility is not asked for: slopes the radar cannot see belong to the sample. All 17 drawn windows, first 12 pairs each. In the two low-ice windows
that share ground with a glaciated one (Alps, Andes) the shared part is left out.

## Main measure: pixel offsets (GOFF)
Slant range offset, mean of layers 2 and 3. A cell counts if both layers are finite, not zero, below 30 m, visible (layover + shadow < 0.5) and off glaciers.
Reading = median of the counted cells in the outline minus median of the counted cells 500 to 1500 m outside it, in cm for the whole pair, not scaled to 12 days.
**Measured** means: counted cells cover at least 11 % of the outline (the share of the scar taken by its moving patch), at least 25 % of the ring, and the slope direction can
be seen (|range change per unit of downslope motion| >= 0.2). Downslope reading = reading with the sign of that factor. It stays along the line of sight, like the scar's +54 cm.

## Second measure: two-band phase
Procedure M2 of R03: the connected 0.083 km2 piece with the highest coherence in that pair, two-band range change against the same ring. Coherence of the piece at least 0.30, of the ring at
least 0.10. One 41 km quarter per window (the one holding most outlines) and the three pairs that start nearest to 26 July. Stops when all downloads reach 9.5 GB.

## Counts
For 40 cm and for 20 cm: share of measured slope-pairs reading that much downslope, and the same uphill as a noise control; the share of all slope-pairs that could not be
measured, with reasons. Then with agreement: (a) offsets at the threshold and two-band within 20 cm of them, out of slope-pairs measured by both; (b) two
consecutive pairs both at the threshold with the same sign, out of consecutive pairs both measured. By region, pair length, season, ice.
Intervals: 95 %, cluster-robust as in H01 (window, region, region and month), the widest is quoted. With no reading at all: 3 / number of outlines.

## Marks, set by the coordinator, not to be changed
On the main measure alone, pooled share of measured slope-pairs reading 40 cm or more downslope: **at most 1 %: useful for checking a watched slope. Above 5 %: not useful.
Between: said so.** Uphill as common as downhill (the 95 % interval of downhill minus uphill includes zero or lies below it) means these readings are noise, whatever the rate.
If the interval of the share crosses a mark, that is said too.

## Slopes that failed
The same outline, centred on the published point: Chamar (three tracks), Wanlixi, Lete (position doubtful), and Langtang for all pairs before the collapse. No other failure
with NISAR data before it and a published position is known to me. They are kept out of the rate; 240 neighbours of each are read for comparison.

## Delay
Hours from the second image to the first public offset product, all pairs touched: median and 90th percentile; also for images taken after 12 Aug 2026, when the first products came out.

## Look vectors in Alaska
Found while preparing this test: the product gives look vectors in true east and north, and H01 used them as map x and y. On the UTM windows the difference is under 2 degrees, on
the polar grid of Alaska about 100. Here they are turned first (`terrain2.py`). H01's two Alaska windows are rescored the same way under H01d, and both results are reported.

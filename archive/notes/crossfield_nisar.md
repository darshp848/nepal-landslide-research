> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Methods from other fields, NISAR track

Search made 23 Dec 2026, 19:24-19:35 CST, before any holdout product was opened. DOIs were checked against Scite.

## What held me up, as general problems
- **A. Few weak blobs, many places.** A detector scans a million correlated pixels and returns 2 to 40 blobs per image. Which are real, and how many
  would noise alone give? No labels exist.
- **B. One wrapped measurement.** A value is known only up to a whole number of cycles over a small island cut off from its surroundings, and
  whatever is chosen looks self-consistent.
- **C. No score for "how sure" per blob.** My ranking (mean size times root area) has no link to a chance of being real.

## Ranked finds
1. **Radio astronomy: negative detections.** Serra, Jurek and Floer 2012, 10.1071/AS11065. Read in full.
   Real sources can only be positive, noise is symmetric, so negative blobs count the false positives. Comparing the densities of
   positive and negative blobs by size and strength gives every blob a reliability. Problems A and C.
   *Why it carries over:* slopes creep downhill, not uphill. Blobs whose range change means uphill motion play the negative sources.
   *What could break:* wet snow and delay push range one way, and most visible slopes face away from the radar, so noise may favour one sign. I
   therefore also test blob sign against slope facing.
   Code: SoFiA (github.com/SoFiA-Admin/SoFiA; licence not checked). **Adopted** as a secondary statistic in rule H01b, before the holdout.
2. **Proteomics: decoy searches.** Elias and Gygi 2007, 10.1038/nmeth1019. Abstract only. Search a deliberately false
   database beside the real one; hits there measure the error rate. Problem A. Same logic as 1, with a longer record of failure tests: Jeong and
   others 2012, 10.1186/1471-2105-13-S16-S2 (abstract), found true error rates more than ten times the reported one in some searches.
   Lesson used here: decoys must be as easy to hit as targets, so slopes with weak downhill sensitivity (|c| < 0.2) are left out.
3. **Brain imaging: cluster inference.** Eklund, Nichols and Knutsson 2016, 10.1073/pnas.1602413113. Read as a summary of the arXiv version (1511.01863),
   not in full. Blob-size tests that assume a smooth Gaussian noise shape gave false positives in up to about 60 % of null studies; the cause
   was long-tailed correlation and low blob-forming thresholds. Sign-flip tests held only when errors were symmetric. Problem A.
   Lesson: no formula-based p-value for my blob areas.
4. **Brain imaging: threshold-free cluster enhancement.** Smith and Nichols 2009, 10.1016/j.neuroimage.2008.03.061. Abstract only. Sums blob extent over
   all thresholds, so no single cut decides. Problem C. It needs a null by permutation, which one image
   pair does not have; uphill blobs could supply it. Code: FSL, MNE-Python (BSD).
5. **Particle physics: look-elsewhere effect.** Gross and Vitells 2010, 10.1140/epjc/s10052-010-1470-8 (method section read), and 2011,
   10.1016/j.astropartphys.2011.08.005 (summary of the arXiv text). Count upcrossings, or the Euler characteristic, at a low level in a few background
   runs and extrapolate to high levels. Problem A. Breaks here: it needs a known null distribution at each place, and unwrapping errors come in jumps.
6. **MRI: ROMEO phase unwrapping.** Dymerska and others 2021, 10.1002/mrm.28563. Abstract and repository page only (full text refused automated access). Follows
   the most trustworthy path first, using phase agreement in space and between echoes. Problem B: my two radar bands would act as two echoes.
   Breaks here: my patch is an island, and no path rule can fix a cycle across a gap.
   Code: github.com/korbinian90/ROMEO, MIT.

## Little or nothing useful
- **Astronomy, transient vetting** (Duev and others 2019, 10.1093/mnras/stz2357, abstract): needs tens of thousands of labels.
- **Optical metrology** (Zuo and others 2016, 10.1016/j.optlaseng.2016.04.022, abstract): same idea as my two-band test.

## Already used on landslides or radar?
Two searches found no landslide or InSAR paper that counts opposite-sign blobs (weak evidence). Related: Staniewicz and Chen,
10.1002/essoar.10509995.1 (preprint, search summary only), estimate false-alarm chance for InSAR blobs from the noise spectrum.

## Tried
Number 1 only, on 5,989 holdout alerts: 2,512 downhill, 2,593 uphill, so no measurable creep; no blob reached a reliability of 0.8. It works as a
label-free false-alarm meter. Details: `notes/nisar.md`, sections 6 and 7.

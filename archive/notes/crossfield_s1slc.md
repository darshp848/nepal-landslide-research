> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Cross-field methods for the s1slc track (23 Dec 2026)

Bottlenecks, stated without landslide words:
1. Measure a very small shift between two noisy speckle images that only partly match.
2. A fine ruler that repeats every 2.8 cm: the fraction is precise, the whole-number count is unknown.
3. Each single match gives a number but no error bar of its own.

Searched: medical ultrasound, cryo-electron microscopy, fluid mechanics (particle image velocimetry), MRI, optical coherence tomography and
laser speckle, astronomy and multi-image alignment. DOIs of the six entries and the astronomy paper below were checked with Scite.
Table: `notes/crossfield_s1slc.csv`.

## Ranked
1. **Cryo-EM: keep the whole match surface** (Zivanov et al. 2019, doi 10.1107/s205225251801463x; methods read in the bioRxiv version;
   code in RELION, GPL-2.0). They show that picking the best match in each noisy patch and then averaging is worse than averaging the match
   surfaces and picking once. Fits bottleneck 1 directly, because our frozen offset rule picks first and takes a median after.
   Could break where one outline contains parts moving at different speeds. Not new for radar in its simple form: Li, Leinss and Hajnsek 2021
   (doi 10.1109/jstars.2021.3072240) average surfaces through time on a glacier. Test: `code/s1slc/18_sumcorr.py`, reported as exploratory test O2.
2. **MRI: several wrapped readings, one answer, and the chance of a wrong count** (Zhao, Ahmad, Potter 2022, doi 10.1109/tmi.2022.3193132;
   methods read, arXiv 2109.12481; code github.com/Zhao-Shen/PRoM, licence not checked). Joins wrapped phases of different sensitivity by
   likelihood and returns the probability that the whole-cycle count is wrong. For us: offsets (coarse, never wrap), L band (12 cm per half
   wavelength) and C band (2.8 cm). Needs the same motion over the same days and some coherence on the scar. About 3 hours with NISAR data.
3. **Fluid mechanics: error from the summed surface** (Ahmadzadegan et al. 2021, doi 10.18409/ispiv.v1i1.143; abstract only). Would put an
   error bar on test 1. Assumes the image's own pattern is a small spot; ridges and layover edges are not.
4. **Fluid mechanics: error from leftover differences** (Wieneke 2015, doi 10.1088/0957-0233/26/7/074002; abstract only). Would replace our
   fixed SNR cut with an error per chip.
5. **Ultrasound: neighbour prior** (Dumont and Byram 2016, doi 10.1109/tuffc.2015.2495111; abstract only). Lowers error but pulls small
   motions towards the neighbours, so it is unsafe for claiming that something did not move.
6. **Optical coherence tomography: phase through a chain of images** (Spahr et al. 2019, doi 10.1038/s41598-019-47979-8; abstract only).
   Same idea as phase linking in radar, so nothing new for us, and one step longer than half a wavelength breaks it.

Little use: astronomy. Joint registration of many faint frames (Gratadour et al. 2005, doi 10.1051/0004-6361:20042188) gains most with about
100 frames of an unchanging scene; we have eight, and the scene changes.

## Result of trying the top one (exploratory, run after the frozen test; scripts 18, 22, 24, 25)
Adding the match surfaces gave an answer where picking peaks one by one had almost run out of points (8 left of 54 on the rock, 12 to 24 Aug).
- Quiet pairs agree with the frozen rule: rock -0.04 against 0.00 m (19 to 31 Jul), +0.11 against +0.11 m (31 Jul to 12 Aug).
- Last pair: +0.60 m against +0.17 m. The frozen median keeps only points that still match, which are the slower ones.
- A second track with other images gives +0.64 m on the same rock patch, 7 to 19 Aug.
- Cost: seconds per pair. **Warning:** the scatter on matched control slopes (2 to 3 cm) is much too small an error where the ground has lost
  coherence. Equally incoherent slopes elsewhere scatter by about 0.2 m. Use those for the error bar.

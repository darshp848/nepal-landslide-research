> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Ideas from other fields for the optical track

**Outcome:** five papers kept. I tried the first idea and it failed. I would try number 2 next.

## The bottlenecks, in general terms
- **A. False motion.** A surface that has not moved seems to move by a small part of a pixel when the light changes, or when a fast neighbour shares the matching window.
- **B. Bad frames.** Usable frames are rare and irregular, and one faulty frame shifts every comparison made with it.
- **C. One suspect.** One object must be judged unusual against imperfect look-alikes, with few dates.

## Papers kept
More detail is in `crossfield_optical.csv`. Every DOI resolved to the right paper; no retraction notices.

**1. Solar physics (A).** Löptien et al. 2016, [The shrinking Sun](https://doi.org/10.1051/0004-6361/201628112). It tracks simulated scenes with known motion to expose false motion. The tracker turns out to follow the bright side of features.
- *Carries over:* same kind of tracker, and relief also has bright sides.
- *Could break:* the rendering must be as detailed as the image.
- *Code:* pyflct, LGPL. *Test:* relight one image, 2 h. *Read in full.*
- *Already used?* Shadow bias is documented for landslides and glaciers.

**2. Econometrics (C).** Chernozhukov et al. 2021, [conformal inference for synthetic controls](https://doi.org/10.1080/01621459.2021.1920957). It predicts one unit from its comparators, then shuffles the errors in time. The result is a p-value for one unit.
- *Carries over:* one suspect, many comparators, few dates.
- *Could break:* errors must behave alike over time; snow and season may not.
- *Code:* scinference, GPL-3. *Test:* the spur against 101 rock controls with false event years, 6 h. *Read:* method and validity passages only.
- *Already used?* None found in one search.

**3. Electron microscopy (B).** Savitzky et al. 2018, [registration of noisy cryo-STEM frames](https://doi.org/10.1016/j.ultramic.2018.04.008). It measures shifts between all pairs of frames. Loops that do not add up reveal bad pairs.
- *Carries over:* we already have 767 redundant pairs.
- *Could break:* an error belonging to one frame cancels in every loop, so a second orbit is still needed.
- *Code:* rigidRegistration, MIT. *Test:* one position per date, 5 h. *Read nearly in full.*
- *Already used?* Yes, as TICOI (glaciers) and MPIC-OPT (landslides).

**4. Experimental mechanics (A).** Tong & Yang 2026, [pyALDIC](https://doi.org/10.48550/arXiv.2607.22755), preprint. It cuts matching windows along a known boundary, so the two sides never mix.
- *Carries over:* rock and ice share windows at the spur's edge.
- *Could break:* ice and shadow edges move.
- *Code:* BSD-3. *Test:* retrack 12-24 August with ice masked, 4 h. *Read nearly in full.*
- *Already used?* Yes, a simpler mask on a glacier (2014).

**5. Fluid mechanics (B).** Wieneke 2015, [error bars from correlation statistics](https://doi.org/10.1088/0957-0233/26/7/074002). It aligns two images and turns what still differs into an error bar for each vector.
- *Carries over:* hazy windows would count less.
- *Could break:* it cannot see bias, and shadow motion is bias.
- *Code:* none public found. *Test:* compare with control scatter, 6 h. *Read in full.*
- *Already used?* A related method exists for glaciers.

## Exploratory test E1 (separate from the planned tests)
Rule, fixed beforehand: predicted and observed control motion must correlate above 0.5, and subtracting the prediction must cut the controls' 95 % level by a fifth.
- **E1:** I relit the 12 August image with the 24 August sun. The tracker found exactly zero motion, because both copies share the same fine texture. The design could not work.
- **E1b,** designed after seeing that, tracked shading and shadows alone. Correlation was -0.12 and the 95 % level rose from 1.34 to 1.39 m. For the gully it predicted 0.2 m; 2.8 m was observed.

**Both failed.** A 30 m elevation model is probably too coarse to draw the shadows that matter. A 2 m model might change that.

## Nothing useful
- **Cell tracking:** links separate objects between frames; our surface is continuous.
- **Learned dense matching (computer vision):** aimed at large shifts, not hundredths of a pixel. Abstracts only.
- **Not kept because I could not read the method:** shadow-free images from time-lapse (computer vision, 10.1109/iccv.2001.937606) and contrast-proof descriptors (medical imaging, 10.1016/j.media.2012.05.008).

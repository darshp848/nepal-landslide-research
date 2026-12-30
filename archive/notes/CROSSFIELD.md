> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Cross-field methods search (asked for by the user, 23 Dec 2026)

Each track looks for papers in OTHER fields whose methods or tools could help with its own work.

## How
1. Write your two or three hardest bottlenecks as general problems, with no landslide or satellite words in them. Use what actually held
   you up, not what sounds interesting.
2. Search at least four fields that are not remote sensing, landslides, glaciology or seismology. The fields listed below are only starting
   points; the best find may be somewhere else.
3. Open the promising papers and read the method, not just the abstract. Prefer methods with public code and a published test of how they
   fail. Check each DOI. Legal copies only; paraphrase.
4. Keep at most six. For each: field; paper and DOI; what it does, in two plain sentences; which bottleneck it addresses; why it should carry
   over; which assumption could break here; code and licence; smallest test on data we already have; effort in hours; read in full or
   abstract only.
5. Say plainly if a field had nothing useful, and check whether someone already used the method on landslides or radar. If so, it is not new.
6. Rank them. Try only the top one, and only if it takes under about two hours and your main task is finished or waiting.

## Rules
- Your main task comes first. Do this while waiting for downloads or jobs, or after your report.
- Frozen rules and registered tests stay as they are. Anything adopted from this search is a new, separately named, exploratory test, reported
  beside the original whichever way it goes.
- Local agents: laptop limits in notes/BRIEF.md hold. No helper agents, one local job at a time.
- Output: `crossfield_<track>.md`, under 700 words, and `crossfield_<track>.csv` (field, title, year, doi, method, bottleneck, transfers_because,
  may_fail_because, code_url, first_test, hours, read_full, already_used_here).

## Bottlenecks and first places to look
| Track | General problem | Starting fields |
|---|---|---|
| nisar | rank a few weak clusters among many places looked at, when only a small part of the target can be seen; phase that wraps | brain imaging (cluster inference), particle physics (look-elsewhere effect), astronomy (transient vetting), MRI and optical metrology (phase unwrapping) |
| s1slc | measure a very small shift between two noisy, partly decorrelated speckle images | ultrasound elastography, particle image velocimetry, cryo-electron microscopy, digital image correlation |
| papers | when do people act on warnings, and how many false alarms can a system survive | intensive-care alarm fatigue, tornado and tsunami warning, aviation, industrial process alarms |
| insar | find a change in slope in irregular, gappy, noisy series, many at once | epidemiology, econometrics, exoplanet surveys, satellite health monitoring |
| seismic | find rare weak signals in noise that changes, and test a claimed precursor fairly | gravitational waves, passive underwater acoustics, neuroscience (spike detection), econometrics (placebo tests) |
| radar | state how likely a target is to be seen at all, and choose views that cover blind spots | ecology (occupancy and detection probability), sensor placement, search theory, robotics (next best view) |
| optical | sub-pixel movement between images with changing light, snow and shadow | cell tracking, solar physics, computer vision (dense matching), industrial inspection |
| forecastsim | predict time to failure from few failures and many units that have not failed yet | survival and joint models in medicine, bearing and battery prognostics, creep rupture and acoustic emission in materials, reliability |
| mlreview | detect very rare events when the base rate is tiny and labels are missing | medical screening, fraud detection, positive-unlabelled learning, nuclear test monitoring |

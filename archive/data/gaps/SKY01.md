> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# SKY01: can a sensor beside the river reach a satellite from the bottom of the valley?

Rule fixed before any result. Idea: outside adviser (`codex_06_hardware.md`). Kill mark is the adviser's.

- **Sites:** every distinct Nepal site in `flownet_sites.csv` (planned river posts, both valleys). Coordinates are rounded to 0.01 degree, so each is moved to the lowest cell of the 30 m terrain within 800 m, which stands for the river bank. Antenna 3 m above it.
- **Horizon:** height angle of the terrain every 3 degrees of direction, out to 30 km, with Earth curvature.
- **Moving satellites:** all Iridium satellites in `data/orbits/active.tle` whose name is IRIDIUM 100 to 199, 24 hours, every 10 seconds. Usable when higher than 8.2 degrees and at least 2 degrees above the terrain, for 20 seconds in a row.
- **Wait:** for messages starting every 10 seconds, the time until such a 20-second window begins.
- **Kill mark, per site:** rejected if more than 5 % of messages wait over 2 minutes.
- **Overall:** direct link "works" if at least 90 % of sites pass; "needs a relay" if under 70 %; between: "check each site".
- **Side results:** the best cell within 500 m and within 1 km (a relay on the valley side, height gain given); and a satellite standing still over 83.5 degrees east, usable if at least 2 degrees above the terrain in its direction.
- **Not covered:** trees, buildings, weather, time to register and send, price, permission in Nepal. A pass is needed, not enough.

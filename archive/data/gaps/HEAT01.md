> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# HEAT01: is unusual heat in the days before a big collapse common enough to be a useful warning sign?

Written 24 December 2026, before any temperature was fetched for any case except Langtang.
Known beforehand: at Langtang the 7 and 14 days before 26 August 2026 were the warmest of 47 years (ERA5, 5,600 m). That case suggested the idea, so it is **left out of the test**.

**Cases.** From `data/forecast/catalogue.csv` (outcome catastrophic_failure) and `data/cloud/notquake/notquake_all/notquake/cases.csv`: exact day known, coordinates known, 1983 to 2026.
Same event in both lists (within 50 km and 3 days) counts once. Several collapses at one place (within 20 km) within 60 days count once, the first.
Left out: Langtang 2026, open-pit mines, volcano flanks that fell in an eruption (Anak Krakatau), cases where |latitude| < 20.
**Cold-mountain group (main test):** types with ice, glacier or avalanche of rock and ice, or catalogue rows with a cryosphere entry other than none, or |latitude| >= 55. All cases are the second group.

**Weather.** NASA POWER (MERRA-2) daily mean temperature and rain at the source.
**Measure.** Mean temperature of days -7 to -1. Compared with the same dates, shifted by -7, 0 and +7 days, in the 10 years before and up to 10 years after (event year left out), after removing a straight-line
trend over those years, because recent years are warmer anyway. u = share of these comparison weeks that were cooler (ties half). With no link, u is spread evenly from 0 to 1.
Second measures, same way: 30-day temperature, 7-day and 30-day rain.

**Pass marks (main group, 7-day temperature).**
1. Mean u above 0.5 with one-sided p < 0.01 (100,000 random draws of even spread).
2. At least 30 % of cases at u >= 0.9 (10 % expected by chance).
Both met: heat deserves a place in a watch rule. Only the first: a real but weak link, background only. Neither: drop it as a warning sign.
Whatever happens, a hot-week alert at u >= 0.9 is on for about a tenth of all days, so it can never tell *which* slope or *which* day.

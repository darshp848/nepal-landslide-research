> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Part C (exploratory): does the link with heat fade with size? Fixed before any temperature was fetched

**Known beforehand:** published work finds small Mont Blanc rockfalls after hot summers; HEAT01 found no unusual heat before 53 large collapses. The volumes, dates and counts of the lists below had been looked at. No temperature had been fetched for them.

**Lists (open, with day, place and volume)**
- **Italian Alps:** Paranunzio and others 2019, PANGAEA 903761, 2000-2016, above 1,500 m. Rows called rockfall or blockfall with an exact day (time precision 1). Volume = listed value, or the middle (geometric mean) of the listed range. Rows without a volume are shown as their own class.
- **Yosemite, USA (no permafrost, a contrast):** Stock and others 2013, USGS Data Series 746. Rock falls and rock slides from 1984 on with an exact day and a best-estimate volume; earthquake-triggered ones left out.
- **Large collapses worldwide:** `catalogue.csv` of this project: catastrophic failures with an exact day and a volume, 1984 on, |latitude| 20 or more; Langtang 2026, open-pit mines and volcano flanks left out.
- Not open, so not used: the Mont Blanc lists (Legay's file on Zenodo has volumes but no dates, the list itself sits behind the publisher's block), and the PERMOS list (browser not reachable from here; PERMOS itself says it is not complete and not suited to statistics).

**Repeats:** events of one list and one class within 50 km and 3 days count once (the first).

**Classes:** under 1,000 m3; 1,000 to 100,000; 100,000 to 1 million; above 1 million; volume unknown.

**Measure:** NASA POWER (MERRA-2) daily mean temperature. Mean of the 7, 30 and 90 days before the event day, ranked against the same days, shifted by -7, 0 and +7 days, in the 10 years before and up to 10 years after (event year left out), after removing a straight-line trend over those years (as in HEAT01). u = share of comparison windows that were cooler. No link: mean u = 0.5. A second run leaves the trend in.

**Reported for each list, window and class:** number, mean u, 95 % interval from 5,000 redraws of whole calendar years, share with u of 0.9 or more (0.1 expected).
**Does it fade?** Rank correlation of u with log volume, pooled over the Italian and the large-collapse lists (mountain events) and for Yosemite alone; p from 5,000 shuffles of volumes. 30-day window is the main one. Classes with fewer than 10 events are shown but not interpreted.

**Limits known in advance:** smaller falls are reported mostly in summer and near people; that does not bias u, which compares the same days of the year, but a hot spell also brings more climbers and more reports.

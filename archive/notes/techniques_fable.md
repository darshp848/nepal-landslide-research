> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Techniques we have not used (Fable, 24 Dec 2026)

Research advice, not a hazard assessment. "Checked" means I queried the service today without a login.

## Answer
1. **Start tonight: dated 2 m height models (ArcticDEM strips) of past collapses in Alaska, Greenland and Iceland, with controls.** They measure metres of motion over years where radar gave nothing.
2. **Worst self-deception:** a slope the instrument could not measure is filed as "nothing found". At Langtang only 1.6 % of controls were covered worse than the scar.
3. **Free sharp images at several dates exist** (Esri Wayback). `gaps.md` says they do not.

## 1. Ranked techniques

| | Technique | Reveals what nothing so far can | Chance it teaches us something |
|---|---|---|---|
| 1 | ArcticDEM strip pairs | motion of 2 m or more and height loss over years; closes the 0.4 to 2.4 m/yr blind zone | 55 % |
| 2 | Joined weak signs, "unmeasurable" included | whether weak ranks together pick slopes when each alone fails | 40 % |
| 3 | Sharp image pairs (Wayback) | crack growth, not crack presence | 35 % |
| 4 | Clustering in space and time | whether one collapse raises the regional rate for weeks | 35 % |
| 5 | Ice speed on failing rock, all cases | the glacier as a strain gauge | 25 % |
| 6 | Ground photos and webcams | steep faces seen from the side | 15 % |
| 7 | Snow and ice loss on source areas | a decade-scale climate sign per slope | 15 % |

**1. ArcticDEM strips.** Source: https://stac.pgc.umn.edu/api/v1/collections/arcticdem-strips-s2s041-2m, files on public Amazon storage. **Checked:** partial reads work; 51 strips (2015 to 2022) over a Prince William Sound case area, 23 (2013 to 2022) at Tracy Arm, 48 (2012 to 2024) at Dickson Fjord. **Not Nepal:** the public EarthDEM set returned nothing at either site. Precedent: Dai 2020 (10.1029/2020GL089800), on an Alaskan slope that still stands.
- Test (3 h): every failure in the sealed list and the Alaska surveys with two strips at least a year apart, both before failure. Read 4 km windows; align on ground outside the footprints. Measure median downslope shift of the shaded relief and median height change, in the scar and in 20 matched footprints of the same pair. Plant a 3 m shift to count misses; uphill shifts are decoys. Freeze first.
- Pass: at least 40 % of usable failed slopes beyond the 95th percentile of their controls, with 8 or more usable. Kill: 15 % or fewer (chance gives 5 %), or under half of planted shifts recovered. Fewer than 8 usable: not testable.

**2. Joined weak signs.** At Langtang the rate ranked at the 98.6th percentile and poor coverage at the 98.4th; each was dismissed alone. Source: `failvscreep` results, no download.
- Test (1 h): frozen score, the mean rank of rate and of unmeasured share, against controls matched on terrain and glacier share but **not** on coverage. Langtang left out.
- Pass: failed slopes in the top 5 % in at least 30 % of cases, interval clear of 5 %. Kill: 10 % or fewer.

**3. Sharp image pairs.** Source: https://livingatlas.arcgis.com/wayback/. **Checked** through its tile and metadata services, one point per site: Langtang 6 Nov 2016, 22 Oct 2021, 25 Oct 2023 at about 0.5 m (one release timed out); Chamar 17 Nov 2013, 6 Nov 2016, 25 Nov 2018 at 0.3 to 0.5 m; Piz Cengalo 2011 and 2012. Dates are Esri's metadata. **I did not read Esri's terms of use; read them first.**
- Test (3 h): the blind two-pass scoring of `crackbase`, on pairs. Sign: a crack or scarp that is new or wider at the later date. Failed slopes with two dates before failure against ten coded standing slopes each. Block shifts are not usable: view angles differ, so steep ground is misplaced by metres.
- Pass: sign on at least 40 % of failed and at most 5 % of standing. Kill: under 20 % of failed, or agreement between passes (kappa) under 0.6.

**4. Clustering.** Two collapses 45 days and about 60 km apart: the least examined fact of 2026. `pastplaces` counts by year only. Source: sealed list and survey tables in its sandbox.
- Test (1 h): Knox test (10.2307/2985220). Pairs within 100 km and 60 days on different slopes (over 5 km apart). Leave out rain- and earthquake-triggered events and Nepal 2026. Shuffle years, keep the day of year.
- Pass: more pairs than 97.5 % of shuffles, and a rate after an event at least 3 times the base. Kill: interval includes 1 with 40 or more events. Limit: survey dates are bracketed by images, so use events with exact dates.

**5. Ice speed, all cases.** Source: ITS_LIVE (https://its-live.jpl.nasa.gov), as in the optical track; **not rechecked**. Test (2 h): every failure that carried ice; 30 to 60 day pairs; speed-up ranked among 30 glaciers matched on speed. Pass: top 5 % in at least 30 % of cases. Kill: 10 % or fewer.

**6. Ground photos, webcams.** Source: https://commons.wikimedia.org/w/api.php. **Checked:** 280 located files within 10 km of the scar; whether any shows the face: **not checked**. Test (1 h): count dated views. Pass: five or more across three years. Otherwise drop.

**7. Snow and ice loss.** Source: Sentinel-2 (https://earth-search.aws.element84.com/v1); **not rechecked**. Test (3 h): change in late-summer bare-rock share since 2016, failed against matched controls. Pass: beyond the controls' 90th percentile in at least 30 %. Kill: 15 % or fewer.

**Checked and empty:** Maxar's open disaster images (https://maxar-opendata.s3.amazonaws.com/events/catalog.json): the one scene near Langtang ends 3 km south of the scar.

## 2. Where the method, not nature, may give the nulls
1. **"Could not look" is counted as "saw nothing".** In `s1coh` 30 of 39 cases were unusable; the Langtang scar was 44 % measurable. `failvscreep` matches controls on coverage, which removes poor coverage as a sign by design. Check: test 2, and report every result as seen-and-quiet, seen-and-moving or unseen.
2. **Wrong time scale and quantity.** Tests sit at hours, 12 days, one week, or a ten-year mean speed. The published cracks at Langtang were open by September 2024 while yearly motion stayed under 0.2 m. Local opening over years (my inference) is averaged away by a mean speed over a footprint. Check: tests 1 and 3.
3. **Alarm-grade pass marks on information questions, and mixed cases.** A sign on 22 % of failures with an odds ratio of 7 was dropped for missing 60 %. Ice falls from Alaskan faces are pooled with deep rock slides. Check: restate every dropped sign as an odds ratio with its interval, split by two failure types fixed beforehand. No new data, 1 h.

## 3. The one test tonight
Test 1. Only it brings a new measurement to many cases with controls, independent of radar. If it stalls after a three-case pilot, switch to test 4: one hour, no downloads.

## 4. Stop
- New variants of seismic alarm rules and of the hot-week test.
- Further hindsight tests on Langtang alone: with so many run, some rank first by chance.
- Matching controls on coverage or coherence.
- Building the "looked and saw nothing" map and the daily alarm limit before any sign survives.
- The purchase plan, still.

## Not verified
Strip quality on steep faces; how many cases have two usable strips; Esri's terms; image dates beyond one point per site; ITS_LIVE and Sentinel-2 access today. Both DOIs lead to the named papers at Crossref; I did not reread them. Probabilities are my judgement.

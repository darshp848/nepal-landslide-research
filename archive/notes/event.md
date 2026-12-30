> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Event track: what is known about the 26 August 2026 collapse
Updated 23 Dec 2026. Tables: `notes/event_claims.csv` (33 claims, with source, review status and how much we read) and
`notes/event_timeline.csv` (27 rows). Papers: `papers/event/` (27 PDFs, all open). Scripts: `code/event/`.

## Short answers
- **Precursory motion:** probably yes, but its size is disputed by a factor of about 450, and no controlled test found it unusual
  against neighbouring slopes. No agreed speed-up in the last weeks.
- **Precursory seismicity:** yes for the last hours (several groups). The "20 days" version rests mainly on one station.
- **Warning:** the first public SMS came 38-39 min after collapse. The flow hit the border in about 7.7 min.
- **Name:** Tsangbu Ri (also Kimshung, 6781 m) is more accurate than Langtang Lirung.

## Which peak failed (measured by us)
Copernicus DEM, `code/event/catchment_peak.py`. The scar crown is 2.8 km from Tsangbu Ri and 3.6 km from Langtang Lirung (7234 m). The
3.92 km2 catchment above the scar tops out 30 m from Tsangbu Ri's summit; Lirung's summit is outside it (nearest cell 1.6 km). A cruder
steepest-climb test pointed 66% to Lirung, because its 150 m steps jump the divide.
Adhikari et al. (Seismica) also place it on Tsangbu Ri's northern flank. Suggested wording: "Tsangbu Ri
(Kimshung), Langtang Lirung massif". Most papers still say Langtang Lirung.

## Best values
| Quantity | Best | Range and source |
|---|---|---|
| Start | 02:52:10 UTC, 08:37:10 NPT | 02:52:10 USGS, :16 Seismica, :23 GFZ |
| Source | 28.288 N, 85.527 E, crown ~5150-5200 m | five mapped positions fall in or within 12 m of our scar; seismic ones miss by 1.5-3.6 km |
| Area | ~0.75-1.0 km2 | 0.49-1.84 km2 (Li); the 0.2 km2 in BRIEF is an outlier |
| Volume | ~100 Mm3 | 78-132 from imagery (Roy 99 +/-10, JMS 103, ICIMOD 132, Wu 78); other methods 27 (Park) to 492 (CLaSH) |
| First fall | ~1200-1300 m | 1.0-1.4 km |
| Source to port | ~3300-3400 m drop over ~22 km | 21.5-22.3 km |
| Mean speed to port | ~48 m/s | 40-54 m/s; modelled peaks 110-129 m/s |

It was not a lake outburst. An IRDR brief's 18-19 h dam is contradicted by the seismic record and the 7-min transit.

## Precursory motion
| Claim | Sensor, dates | Size | Where | Status |
|---|---|---|---|---|
| Wangchuk, ICIMOD | S1 descending, 7 Jul-24 Aug | up to 40 cm LOS | failed rock slope | agency report |
| Brencher | NISAR, 26 Jul-19 Aug | up to ~30 cm LOS | failed slope | LinkedIn, not opened |
| Roy et al., JISRS | NISAR InSAR and offsets, 20 Jun-19 Aug | not in abstract | failed escarpment | peer reviewed, paywalled |
| Meena | NISAR offsets, 26 Jul-19 Aug | 0.96 m in 24 d | crown | preprint |
| Wang, Landslides | S2/Landsat, 2017-2026 | 7.4 to 55 m/yr | hanging ice | peer reviewed, abstract read |
| Shirzaei, UNU | S1 descending, Jan-19 Aug | ~10 mm/month | lower glacier, source | not reviewed |
| Ming & Du | S1, 3 tracks, May-Aug | 2.4-5.5 mm/month LOS | source | preprint; 22 neighbours equal |
| Sah (phase) | S1 descending 19, 7 Jul-24 Aug | +7 +/-9 mm, null | 500 m disc on source | preprint |
| Sah (backscatter) | S1 ascending, 29 Jun-16 Aug | null at ~1 dB | source | preprint |
| Szczodrak | S1 and NISAR ascending, to 19 Aug | null at 15-40 mm | rock wall **below** source | peer reviewed |
| Carla, Landslides | 11 sharp images, 2020-2026 | ice still; bedrock cracks by 11 Sep 2024 | crown | peer reviewed |

### Resolving "no precursor" against "40 cm" (our inference)
1. **Different quantity.** Sah's backscatter paper measures brightness, not motion.
2. **Different place.** Szczodrak measured the stable wall below, and says so.
3. **Detection ceiling.** This is the real conflict. ICIMOD and Sah's phase paper use the same satellite, the same descending orbit, the
   same dates and overlapping ground. 40 cm in 48 days is 10 cm per 12-day pair, or 3.6 fringes. A C-band pair is unambiguous only to
   13.8 mm (Sah's own result), so motion that fast wraps and can look like zero. Sah's limit of ~13 mm/month holds only if true motion
   stayed under 13.8 mm per pair.

That does not prove 40 cm. ICIMOD gives no unwrapping method, coherence or error, and its map mixes signs (about -55 to +30 cm) with
gradients of roughly 1.5 fringes per 40 m pixel per pair, about three times what unwrapping tolerates. Treat it as an unverified maximum.
Support for decimetres or more comes from NISAR (Meena, Brencher, probably Roy), whose longer wavelength suits it.

Against its use as a warning: Meena's metre is the 94.7th percentile of a pre-set test, below its 95th threshold; the rate halved between
June and August; the source was one of 101 moving zones, 93 of them glaciers. Ming & Du and Pradhan also found nothing distinctive.
Wang (ice sped up) and Carla (ice stationary) disagree and we cannot settle it. The position IJDRS quotes for Wang's detachment is 2.1 km
outside the scar and 530 m too high; reading 85 deg 31' for 85 deg 32' would fix the height, so it is probably a misprint.

## Precursory seismicity
- **Adhikari, Seismica (peer reviewed):** ML 2.5 at ~08:20 NPT, 17 min before, <10 km south-east, depth ~9 km poorly known. Over 60 small
  matches in two weeks. The authors keep a tectonic origin open and claim no cause.
- **Esfahani, The Seismic Record (peer reviewed; the Gizmodo story):** 172 matches over 24 days at one station, Kakani (NK.KKN), 58 km
  away; about 92 fall in the last 9 h. Distance fits, direction unknown. No quiet control period and no other slopes tested.
- **Guo, Chinese Science Bulletin (peer reviewed):** signals at 06:04, 06:50 and 08:15-08:19 NPT, two near eyewitness reports of falls.
  Same Kakani station, so not independent.
- **CLaSH (web report):** repeaters from ~12 days, rising ~4 h before; adds other stations; cannot locate them.
- **Hirose (preprint, abstract):** at 132 km the wave type and direction matched the slope for 9 min before, longer than on any of 16
  background days. The only one with a background test.

Our rating: good for the last hours, moderate for two to three weeks, untested as an alarm.

## Warning timeline and lead times
08:37:10 collapse. 08:40 last Rasuwagadhi gauge report, 1.62 m (the "3 min" figure is this, not an arrival). 08:44:53 port hit on camera.
08:50 Rasuwagadhi report missing. 09:00-09:05 phone calls reach forecasters. 09:15-09:16 first SMS, 679,295 messages. 09:42 one
survivor receives it. The seismic centre logged M 4.4 but
sent no alert because it was not an earthquake.

Minutes left if an alarm fires at collapse +1, +3 or +5 min (arrival minus alarm; excludes delivery and walking time):

| Place | Arrival, min | +1 | +3 | +5 |
|---|---|---|---|---|
| Gyirong Port / Rasuwagadhi | 7.7 (6.2-9.2) | 6.7 | 4.7 | 2.7 |
| Timure | 8-16 (poor) | 7-15 | 5-13 | 3-11 |
| Syabrubesi | 13-23 | 12-22 | 10-20 | 8-18 |
| Betrawati | 43-53 | 42-52 | 40-50 | 38-48 |
| Devighat / Tadi | 83-93 | 82-92 | 80-90 | 78-88 |
| Galchhi | 103-113 | 102-112 | 100-110 | 98-108 |
| Devghat | 353-363 | 352-362 | 350-360 | 348-358 |

The SMS went out 15-26 min after the flood passed Syabrubesi and 4-15 min before it reached Betrawati. An alarm at +5 min could have
given Syabrubesi 8-18 min. At the border even +1 min leaves about 5-8 min, so delivery would have to be automatic. Most arrivals are
10-min gauge brackets. Malekhu, Mugling and Kali Khola are in the CSV.

## 11 October 2026, Budhi Gandaki
At 04:22:40 NPT (22:37:40 UTC, 10 Oct) the south face of Chamar failed in two stages 40-60 s apart: 28.5336 N, 84.9345 E, 5400-6600 m,
6-21 Mm3, 8.7 km to the Syar river in ~3 min (Calvelage preprint; Petley). First surge at Salleri ~10 min later. A field team (Stimson) and Sah report a landslide dam that broke about 06:00; Petley saw no dam collapse. Five
people were reported missing.

**No precursor found** (Sah, preprint, one author). NISAR kept the rock face within +/-2 cm LOS per 12-day pair to 4 days before. A second track
ended 9.5 h before: hanging glacier +2.1 cm, p = 0.12, but the face was mostly in shadow. Slow motion below ~1 m/yr is not excluded.

## Limits
- Paywalled or refused, so not read in full: both Nature news pieces, Roy (JISRS), Wang, both JMS papers, Tsou, Hirose, Gizmodo. LinkedIn
  posts not opened. We found no event paper by Shugar or Jacquemart.
- Seismica, The Seismic Record and Guo were read online; no PDF saved.
- No interferogram was processed in this track.

## Next
1. `nisar` and `s1slc` tracks: repeat 7 Jul-24 Aug on orbit 19 with an unwrapping-error check, then NISAR over the same pixels. If L-band
   shows 10 cm per 12 days, Sah's null is aliasing; if under 1 cm, ICIMOD's map is probably wrong.
2. Report rock and ice separately. Mixing them explains much of the 450-fold spread.
3. `seismic` track: run the Kakani templates on a year without failure and at a second station to get a false-alarm rate.
4. Get Roy et al. through a library; the only reviewed claim of fast motion on the failed segment (Kutoglu, also
   reviewed, reports about 2 cm there from 28 usable pixels, in the wrong direction for the slide).

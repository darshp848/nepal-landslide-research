"""Source of notes/event_claims.csv and notes/event_timeline.csv. Edit rows here and re-run."""
import csv
import pathlib

N = pathlib.Path("./notes")

CLAIM_COLS = ["id", "event", "topic", "claim", "sensor_or_station", "orbit_or_geometry", "dates", "magnitude",
              "where", "method", "author", "source", "status", "read_level", "our_reading"]
F, K, A, S = "full text", "key parts", "abstract only", "secondary only"
C = []


def c(*row):
    assert len(row) == len(CLAIM_COLS) - 1, (len(row), row[:3])
    C.append((f"C{len(C) + 1:02d}",) + row)


L, B = "Langtang 26 Aug 2026", "Budhi Gandaki 11 Oct 2026"
# --- motion claimed
c(L, "motion: yes", "Up to 40 cm line-of-sight motion before failure", "Sentinel-1 C-band InSAR", "descending",
  "2026-07-07 to 2026-08-24 (48 d)", "up to 40 cm LOS; Fig 9 lobe reads about -30 to -55 cm with +20 to +30 cm patches",
  "failed rock slope, about 28.285-28.292 N, 85.522-85.528 E", "InSAR; no unwrapping method, coherence or error given",
  "S. Wangchuk, ICIMOD", "ICIMOD synthesis 13 Oct 2026, Fig 9 (papers/event/icimod_synthesis.pdf)", "agency report, not peer reviewed", K,
  "Maximum, not a mean. Same orbit and dates as Sah calibrated. Could contain unwrapping error; unverified.")
c(L, "motion: yes", "Up to about 30 cm line-of-sight motion", "NISAR L-band InSAR", "not stated", "2026-07-26 to 2026-08-19",
  "up to ~30 cm LOS", "failed slope", "InSAR, no details", "Q. Brencher", "LinkedIn post cited by ICIMOD", "social media, not peer reviewed", S,
  "Post not opened. L-band makes 30 cm in 24 d measurable (1.25 cycles per 12 d).")
c(L, "motion: yes", "Slow downslope motion that sped up over months", "Sentinel-1", "descending stack, 18 images", "2026-01-08 to 2026-08-19",
  "~10 mm/month downslope (-4 to -6 mm/month LOS); up to ~2 mm/month2", "lower glacier and collapse zone", "multi-epoch InSAR",
  "M. Shirzaei / UNU-INWEH", "UNU-INWEH brief Dec 2026; Nature interview", "agency brief, not peer reviewed", K,
  "Author calls it a hotspot flag, not a warning. Matches Ming & Du, who find neighbours moving equally.")
c(L, "motion: yes", "Hanging glacier accelerated", "Sentinel-2 and Landsat optical", "nadir", "2017-02 to 2026-08",
  "7.4 to 55 m/yr from Jan 2026; >100 m cumulative", "hanging glacier ice, not the rock below", "enhanced pixel-offset tracking",
  "Wang et al.", "Landslides 2026 (paywalled)", "peer reviewed (received 1 Sep, accepted 7 Sep)", A,
  "Neighbouring main glacier unchanged. Read through abstract, Petley's blog and a review. The position quoted for it by IJDRS "
  "(28.2801 N 85.5496 E, 5308 m) is 2.1 km outside the scar and sits at 5840 m on the DEM: typo or another place, unresolved.")
c(L, "motion: weak", "Crown moved ~1 m in 24 d but did not pass a pre-set anomaly test", "NISAR L-band", "ascending track 98",
  "2026-07-26 to 2026-08-19", "0.96 m median; 94.7th percentile; 0.99 m in the 12 d from 20 Jun", "crown of source", "pixel offsets, whole-footprint screen",
  "Meena et al.", "EGUsphere-2026-5462 (papers/event/meena_egu.pdf)", "preprint", F,
  "No acceleration (8.3 then 4.0 cm/d). Source is 1 of 101 moving zones; 93 are glaciers.")
c(L, "motion: weak", "Centimetre-scale east and down motion inside mapped detachment", "NISAR GUNW", "ascending + descending",
  "2026-07-23 to 2026-08-19", "+24.9 mm east, -19.0 mm vertical (medians)", "UNOSAT detachment; 28 paired pixels", "two-geometry decomposition",
  "Kutoglu et al.", "Remote Sensing 18(21) 3727", "peer reviewed", K,
  "Only 28% of pixels had coherence >= 0.30; east is not the W-NW slide direction. Weak evidence either way.")
c(L, "motion: regional", "Source moved, but no faster than 22 neighbouring glaciers", "Sentinel-1 C-band", "3 tracks, 80 interferograms", "2026-05 to 2026-08",
  "-2.4 / -4.7 / -5.5 mm/month LOS", "source zone", "InSAR with ERA5 correction and controls", "Ming & Du", "Research Square 11708481 (ming_rs.pdf)", "preprint", F,
  "Real signal, not distinctive.")
c(L, "motion: yes", "Escarpment moved anomalously fast before failure", "NISAR L-band", "not stated in abstract", "2026-06-20 to 2026-08-19 (four intervals)",
  "not given in abstract", "escarpment segment that failed", "SBAS InSAR plus separate pixel offsets", "Roy et al.",
  "J. Indian Soc. Remote Sensing, 10.1007/s12524-026-02611-x, 16 Oct 2026", "peer reviewed, paywalled", A,
  "Only peer-reviewed claim of fast motion on the failed segment (Kutoglu reports ~2 cm). No numbers or control test visible to us.")
c(L, "motion: weak", "Fast flow in middle and lower glacier 2024-2026; detachment at the upper edge of the fast zone", "Sentinel-2", "nadir", "2024 to 2026",
  "speed shown in figure, no pre-failure jump claimed", "glacier centreline, detachment ~5.6 km from glacier top", "feature tracking", "Guo et al.",
  "Chinese Science Bulletin, 10.1360/CSB-2026-1255", "peer reviewed", F, "Long-term preconditioning, not a short-term precursor.")
# --- no motion
c(L, "motion: none found", "No clear surface change in six pre-set images", "Sentinel-2, 10 m", "nadir", "2025-10-06 to 2026-08-24 (45.85 h before)", "no unambiguous change",
  "source", "visual comparison", "R. Li", "arXiv 2609.04563 (arxiv_2609.04563.pdf)", "preprint", K, "Author says sub-pixel motion is not excluded.")
c(L, "motion: none found", "No backscatter precursor", "Sentinel-1 amplitude", "ascending 85", "2026-06-29 to 2026-08-16", "< ~1 dB over two months (event itself -13.3 dB)",
  "source", "amplitude change vs 80 control slopes", "A. K. Sah", "EarthArXiv X59N5N (sah_backscatter.pdf)", "preprint", F,
  "Does not measure displacement. Last image 10 d before failure.")
c(L, "motion: none found", "No displacement precursor; bound ~13 mm/month", "Sentinel-1 phase", "descending 19", "2026-07-07 to 2026-08-24 (last pass 50.6 h before)",
  "+7.3 mm over 48 d vs control scatter 8.9 mm (z=+0.82)", "500 m disc at 28.2853 N, 85.5252 E; 44% usable", "five chained 12-day pairs, 120 controls",
  "A. K. Sah", "EarthArXiv X5KZ3G (sah_calibrated.pdf)", "preprint", F,
  "Valid only if true motion stayed under 13.8 mm LOS per 12-day pair.")
c(L, "detection limit", "A 12-day C-band pair cannot measure more than 13.8 mm LOS; faster motion aliases", "Sentinel-1 phase", "any", "per pair", "13.8 mm LOS",
  "general", "half-fringe argument plus event test", "A. K. Sah", "EarthArXiv view/14966 (sah_bounded.pdf)", "preprint", K, "Key to the 40 cm conflict.")
c(L, "motion: none found", "Coherent rock wall below the source was stable", "Sentinel-1 and NISAR", "ascending 85 and ascending 98", "2026-05 to 2026-08-19",
  "none above 15-20 mm (S1) or 30-40 mm (NISAR) LOS", "rock wall 3990-4340 m, 0.35 km2, below the failed slope", "persistent scatterers", "Szczodrak et al.",
  "Remote Sensing 19(1) 17", "peer reviewed", K, "Different place. Authors say it does not cover the failed slope.")
c(L, "motion: ambiguous", "Glacier outlet faster in 2026, last weeks unresolved", "Sentinel-2", "nadir", "2022 to 2026-08", "2.4x spring to June; 1.4 m west in last 12 d, not resolved",
  "glacier outlet", "pixel offsets", "A. K. Sah", "ESSOAr 15011828 v1/v2", "preprint", A, "Ordinary years give 1.1-2.0x.")
c(L, "cracks", "Bedrock tension cracks and scarps visible two years earlier; ice stationary", "very-high-resolution optical, 11 images", "nadir/oblique", "2020 to 2026",
  "cracks visible 2024-09-11", "crown bedrock", "image interpretation", "Carla et al.", "Landslides 30 Nov 2026 (carla_preprint.pdf)", "peer reviewed, open access", F,
  "Strongest structural precursor. Conflicts with Wang's 55 m/yr on ice.")
c(L, "cracks", "In hindsight: faster ice, brown meltwater by 24 Aug, new crack", "Planet, Landsat 9", "nadir", "2026-08", "not quantified", "source glacier",
  "image interpretation", "HiRISK", "HiRISK NP3, 28 Aug 2026 (hirisk_np3.pdf)", "agency rapid report", F, "Retrospective.")
c(L, "motion: none found", "No distinctive wetness or index anomaly", "Sentinel-2 SWIR; multi-sensor index", "nadir", "2026 summer", "59th percentile of 17 controls; index 44.5 vs threshold 60",
  "source", "controls / heuristic index", "Pradhan; Asadollahi", "EarthArXiv X56F8S, X5KB85", "preprints", A, "Two separate nulls.")
# --- seismicity
c(L, "seismic precursor", "ML 2.5 event 17 min before; >60 small events in two weeks, several in the last hours", "NEMRC, NSSN and Chinese networks (19 stations used, nearest 63 km)", "",
  "2026-08-11 to 2026-08-26", "ML 2.5 at ~08:20 NPT, <10 km SE of source, depth ~9 km poorly constrained", "near source", "location + template matching", "Adhikari et al.",
  "Seismica 5(2) 3433", "peer reviewed fast report", F, "Authors do not exclude tectonic origin and make no causal claim.")
c(L, "seismic precursor", "Repeating small events from ~20 d before, most in the last hours", "NK.KKN (Kakani), 58 km, one station, 1-10 Hz", "", "2026-08-02 to 2026-08-26",
  "172 detections; about 92 in the last ~9 h", "distance ~54 km from S-P 6.5 s, no azimuth", "template matching", "Esfahani et al.",
  "The Seismic Record 6(4) 581 (Gizmodo and SSA story)", "peer reviewed", F, "One station, no location, no control period, retrospective.")
c(L, "seismic precursor", "Isolated repeaters from ~12 d before, rise ~4 h before", "NK.KKN, IO.EVN, Raspberry Shakes", "", "2026-08-14 to 2026-08-26", "4 templates", "cannot be located",
  "template matching", "Calvelage et al. (CLaSH)", "CLaSH StoryMap (data/event/pages/clash_storymap.txt)", "preliminary web report", F, "Partly independent support for the final hours.")
c(L, "seismic precursor", "Polarization turned toward the slope for ~9 min before collapse", "two stations at 57 and 132 km", "", "2026-08-10 to 2026-08-26", "above 16-day 95th percentile for 9 min",
  "azimuth toward source", "polarization analysis", "Hirose", "ESSOAr 15009381", "preprint", A, "Tested against 16 background days.")
c(L, "seismic precursor", "Signals at 06:04, 06:50 and 08:15-08:19 NPT", "NK.KKN (Kakani), vertical, 58 km", "", "2026-08-26", "not given",
  "06:04 and 08:15 are close to eyewitness reports of avalanching", "time-frequency analysis", "Guo et al.", "Chinese Science Bulletin, 10.1360/CSB-2026-1255", "peer reviewed", F,
  "Authors say possibly small falls; 06:50 and 08:19 are single-station. Same station as Esfahani, so not independent.")
c(L, "peak name", "Collapse was on Tsangbu Ri (Kimshung, 6781 m), near Langtang Lirung", "Copernicus DEM 30 m", "", "", "scar crown 2.8 km from Tsangbu Ri, 3.6 km from Lirung",
  "3.92 km2 catchment above scar tops out 30 m from Tsangbu Ri summit; Lirung summit is outside it", "drainage analysis (code/event/catchment_peak.py)",
  "measured by us; name used by Adhikari, Esfahani, JMS, Pradhan", "Seismica 5(2) 3433 and others", "our measurement", F, "Tsangbu Ri is the more accurate name.")
# --- size
for vol, who, src, st, rl, note in [
    ("132 Mm3 (115 rock + 17 ice)", "Hendrickx, in ICIMOD", "icimod_synthesis.pdf", "agency report", K, "DEM difference"),
    ("~110 Mm3 rock plus 10-20 Mm3 ice (video)", "Shugar", "video/transcript.txt", "interview", S, "no matching paper found"),
    ("~103 Mm3 incl. 12.6 ice", "Li et al.", "J. Mountain Science 2026", "peer reviewed", A, "source 0.76 km2 plus struck tongue 0.92 km2"),
    ("99 +/- 10 Mm3", "Roy et al.", "JISRS 10.1007/s12524-026-02611-x", "peer reviewed, paywalled", A, "0.99 km2, ~100 m mean depth"),
    ("78.4 Mm3, rock:ice 9:1", "Wu et al.", "wu_rs.pdf", "preprint", K, ""),
    ("27 (18-35) Mm3 moving volume", "Park et al.", "park_mixture.pdf", "preprint", K, "seismic force alone needs 3-5x more"),
    ("197-349 Mm3 (teleseismic), 284-492 (regional)", "Calvelage et al. (CLaSH)", "clash_storymap.txt", "preliminary", F, "seismic scaling, high outlier"),
]:
    c(L, "volume", vol, "", "", "2026-08-26", vol, "source", "", who, src, st, rl, note)
# --- Budhi Gandaki
c(B, "event", "Two-stage rock slope failure, main body 40-60 s after first", "regional seismic network", "", "2026-10-11 04:22:40 NPT", "6-21 Mm3; ran 8.7 km; reached Syar Khola in ~3 min",
  "Chamar south face, 28.5336 N 84.9345 E, 5400-6600 m", "seismic inversion, imagery", "Calvelage et al.; Petley (Eos)", "EarthArXiv X5C53P (calvelage_budhi_seismic.pdf)", "preprint; blog", K,
  "Petley saw no dam collapse; Stimson field team and Sah report a dam that breached ~06:00.")
c(B, "motion: none found", "Rock face did not move measurably up to 4 d before", "NISAR L-band", "ascending; descending 149", "2026-05 to 2026-10-10",
  "within +/-2 cm LOS per 12-d pair (~1 m/yr limit)", "rock face; hanging glacier +2.1 cm to 9.5 h before, p=0.12", "InSAR with controls", "A. K. Sah", "EarthArXiv X5QJ8G v2 (sah_budhi.pdf)",
  "preprint", K, "Face mostly in radar shadow on the last (9.5 h) pair.")

T_COLS = ["event", "time_npt", "min_after_collapse", "what", "place", "km_from_source", "kind", "confidence", "source",
          "lead_if_alarm_plus1", "lead_if_alarm_plus3", "lead_if_alarm_plus5"]
T = []


def t(time, m, what, place="", km="", kind="event", conf="reported", src="", arr=None, ev=L):
    lead = ["", "", ""]
    if arr:
        pre = "<=" if str(m).startswith("<=") else ""
        lead = [pre + "-".join(dict.fromkeys(f"{max(x - d, 0):.1f}" for x in arr)) for d in (1, 3, 5)]
    T.append([ev, time, m, what, place, km, kind, conf, src] + lead)


t("~04:00-08:20", "-277 to -17", "small seismic events, rate rising", "near source", 0, "precursor", "several groups, retrospective", "Esfahani; Adhikari; CLaSH")
t("08:20", -17, "ML 2.5-2.6 earthquake", "<10 km SE of source", "", "precursor", "located, origin debated", "Adhikari et al. (Seismica); ICIMOD/DMG")
t("08:37:10", 0, "collapse begins (02:52:10 UTC; other solutions 02:52:16 and 02:52:23)", "north flank of Langtang Lirung massif", 0, "event", "good to ~15 s", "USGS us7000tbwb; GFZ gfz2026qrfy; Seismica")
t("08:40", 3, "last gauge report, 1.62 m (warning level 6.0 m); not an arrival", "Rasuwagadhi", 22, "gauge", "logged", "Acharya; Kathmandu Post")
t("08:44:53", 7.7, "front reaches port (range 6.2-9.2 min)", "Gyirong Port / Rasuwagadhi", 22, "arrival", "camera time, good", "CCTV via Acharya; CLaSH 08:44:48", (6.2, 9.2))
t("08:45-08:53", "8-16", "front arrives", "Timure", 25, "arrival", "poor, +/-5 min or more", "Dahal; CLaSH", (8, 16))
t("08:50", 13, "Rasuwagadhi report missing; Syabrubesi last report 3.80 m", "Rasuwagadhi, Syabrubesi", "", "gauge", "logged; news merges the two stations", "Acharya")
t("08:50-09:00", "12.8-22.8", "gauge lost", "Syabrubesi", 35, "arrival", "10-min gauge bracket", "Acharya; Dahal 18 min", (12.8, 22.8))
t("09:00-09:05", "23-28", "phone calls reach the Flood Forecasting Division", "Kathmandu", "", "warning", "reported", "Kathmandu Post; Acharya")
t("09:15-09:16", "38-39", "first public warning; mass SMS, 679,295 messages", "Rasuwa, Nuwakot, Dhading, Chitwan", "", "warning", "reported", "Kathmandu Post; NDRRMA")
t("09:20-09:30", "42.8-52.8", "gauge lost", "Betrawati", 69, "arrival", "10-min gauge bracket", "Acharya; Dahal 49 min", (42.8, 52.8))
t("09:42", 65, "one survivor receives the SMS", "Hakubesi", "", "warning", "single account", "Kathmandu Post")
t("10:00-10:10", "82.8-92.8", "rise begins", "Tadi confluence / Devighat", "", "arrival", "10-min gauge bracket", "Acharya", (82.8, 92.8))
t("10:20-10:30", "102.8-112.8", "rise begins; peak 10:50, +8.5-9 m", "Galchhi", "88-102", "arrival", "10-min gauge bracket", "Acharya; Dahal 116 min", (102.8, 112.8))
t("10:28", 111, "further warnings issued", "downstream districts", "", "warning", "reported", "Kathmandu Post")
t("11:26", 168.8, "danger level crossed; bridge lost 11:43", "Malekhu", "", "arrival", "threshold time, not first rise", "Acharya", (168.8, 168.8))
t("11:45:35", 188.4, "second slide, M 4.2", "28.328 N 85.480 E", "", "event", "good", "USGS us7000tc90")
t("by 13:00", "<=262.8", "flood confirmed past", "Mugling", "", "arrival", "upper bound only", "Kathmandu Post; Acharya", (262.8, 262.8))
t("13:10", 272.8, "rise begins; danger 14:14-14:20, peak 12.3 m", "Kali Khola", "", "arrival", "gauge", "Acharya", (272.8, 272.8))
t("14:30-14:40", "352.8-362.8", "rise begins; peak 16:00, 6.57 m, 5850 m3/s", "Devghat", "178-201", "arrival", "10-min gauge bracket", "Acharya", (352.8, 362.8))
t("18:30", 593, "receding", "Devghat", "", "gauge", "reported", "Acharya")
t("04:22:40", 0, "collapse begins (22:37:40 UTC 10 Oct)", "Chamar massif south face", 0, "event", "good", "Calvelage et al.", None, B)
t("~04:26", 3, "debris reaches and blocks river", "Syar Khola", 8.7, "arrival", "modelled/seismic", "Calvelage et al.", None, B)
t("~04:30-04:40", "7-17", "first surge", "Salleri", 22.6, "arrival", "eyewitness/seismic", "Calvelage; Sah", None, B)
t("04:59", 36, "local warning on Facebook", "Budhi Gandaki valley", "", "warning", "reported", "Sah", None, B)
t("~06:00-06:15", "97-112", "landslide dam breaches", "Ungilung-Syar", "", "event", "field team and gauges; Petley saw no collapse", "Stimson Center; Sah", None, B)
t("06:30, 07:50, after 08:40", "127, 207, >257", "three or more rises, 07:50 at 5.01 m, largest last", "Arughat", 63, "arrival", "gauge", "Sah", None, B)

for name, cols, rows in (("event_claims.csv", CLAIM_COLS, C), ("event_timeline.csv", T_COLS, T)):
    with open(N / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print(name, len(rows), "rows")

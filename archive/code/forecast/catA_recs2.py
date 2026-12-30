# Catalogue part A, batch 2. Read on 2026-12-23 from cached texts (_txt_A), web pages fetched this session,
# and for Langtang/Chamar from the sibling 'event' track notes (notes/event.md, notes/event_claims.csv).

EVT = "./notes/event.md + event_claims.csv (sibling 'event' track, 23 Dec 2026)"
JOF = "10.1007/s10346-019-01332-2"
GUT = "10.5194/nhess-12-1277-2012"
ROB = "10.1007/s10346-017-0901-0"
MER = "10.5194/nhess-20-505-2020"
WAL = "10.1016/j.geomorph.2019.106933"
FRA = "10.5194/nhess-25-3027-2025"
JAC = "10.1130/G47211.1"
E19777 = "10.5194/egusphere-egu26-19777"
E3801 = "10.5194/egusphere-egu26-3801"
EUROCK = "10.68732/8499e8d929493751"
ESA = "https://eo4society.esa.int/?p=28817"
FLU = "10.5194/egusphere-egu24-20989"
SCE = "10.5194/egusphere-egu25-17719"
PIER = "https://academiaraetica.ch/assets/forschung-in-gr-2026/2026-07_29_buewo_slf_pierhoefer-piz_scerscen_eng.pdf"
ISSW = "https://arc.lib.montana.edu/snow-science/objects/ISSW2018_P07.6.pdf"
EIG = "https://meetings.copernicus.org/www.cosis.net/abstracts/EGU2007/03976/EGU2007-J-03976-1.pdf"

RECS = []

RECS.append(dict(
    id="langtang_lirung_2026", name="Langtang Lirung massif / Tsangbu Ri (Kimshung) rock-ice collapse", country="Nepal",
    lat=28.288, lon=85.527, failure_date="2026-08-26", outcome="catastrophic_failure",
    process_type="rock-ice avalanche turning into debris flow / flood",
    volume_m3=100e6, volume_note="about 100e6 m3 best value of the event track; imagery-based 78-132e6 (Roy et al. 99 +/- 10; ICIMOD 132 = 115 rock + 17 ice; Wu 78); Shugar (video) about 110e6 rock plus 10-20e6 ice; seismic scaling 27-492e6",
    lithology="", cryosphere="both", cryosphere_note="rock slope with hanging glacier ice; crown about 5150-5200 m",
    sensors=["Sentinel-1 InSAR (C-band, 12-day)", "NISAR InSAR and pixel offsets (L-band)", "optical offset tracking (Sentinel-2, Landsat)", "very-high-resolution optical images (cracks)", "Sentinel-1 backscatter", "regional seismic stations (precursory seismicity)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2024-09-11 (bedrock tension cracks visible, Carla et al.); Sentinel-1 slow motion reported from 2026-01",
    precursor_duration_days=714,
    peak_velocity_mm_day=83, peak_velocity_date="2026-06-20 to 2026-07-02",
    velocity_points=[
        {"date": "2026-07-07 to 2026-08-24", "v": 8.3, "unit": "mm/day LOS (40 cm in 48 d, stated as a maximum)", "sensor": "Sentinel-1 InSAR descending (ICIMOD, Wangchuk)", "src": EVT},
        {"date": "2026-07-26 to 2026-08-19", "v": 12.5, "unit": "mm/day LOS (up to ~30 cm in 24 d)", "sensor": "NISAR InSAR (Brencher, social-media post cited by ICIMOD)", "src": EVT},
        {"date": "2026-06-20 to 2026-07-02", "v": 8.3, "unit": "cm/day", "sensor": "NISAR pixel offsets, crown (Meena et al. preprint)", "src": EVT},
        {"date": "2026-07-26 to 2026-08-19", "v": 4.0, "unit": "cm/day", "sensor": "NISAR pixel offsets, crown (Meena et al. preprint; 0.96 m in 24 d)", "src": EVT},
        {"date": "2026-01-08 to 2026-08-19", "v": 10, "unit": "mm/month downslope", "sensor": "Sentinel-1 multi-epoch InSAR (Shirzaei / UNU-INWEH brief)", "src": EVT},
        {"date": "2026-05 to 2026-08", "v": 5.5, "unit": "mm/month LOS (three tracks: 2.4, 4.7, 5.5)", "sensor": "Sentinel-1 InSAR with controls (Ming & Du preprint)", "src": EVT},
        {"date": "2026-07-07 to 2026-08-24", "v": 0.15, "unit": "mm/day LOS (+7.3 mm in 48 d, not significant; bound ~13 mm/month)", "sensor": "Sentinel-1 phase, descending 19 (Sah preprint)", "src": EVT},
        {"date": "2026-01 to 2026-08", "v": 55, "unit": "m/yr (up from 7.4 m/yr)", "sensor": "Sentinel-2/Landsat offset tracking on hanging glacier ice (Wang et al., Landslides)", "src": EVT}],
    total_precursory_displacement_m="",
    trigger="none established; ML 2.5 event about 17 min before (origin left open by Adhikari et al.); rising small seismic events in the last hours",
    warning_issued="no", warning_lead_time_days="",
    evacuation="none before failure; first public SMS 38-39 min after collapse, flow reached the border in about 7.7 min",
    false_alarms_before="", fatalities=1494,
    radar_visibility="C-band: a 12-day Sentinel-1 pair is unambiguous only to 13.8 mm LOS, so decimetre motion wraps (Sah, EarthArXiv view/14966); 44% of a 500 m disc on the source usable; last descending pass 50.6 h before failure. L-band NISAR resolved decimetres to a metre. The coherent rock wall below the source showed nothing (Szczodrak et al.).",
    insar_detected_retrospectively="yes",
    sources=[{"doi": "", "url": "https://eartharxiv.org/repository/view/14966/", "cite": "Sah 2026, EarthArXiv preprint ('bounded' detection window); page did not render for me, read through the event-track notes"},
             {"doi": "", "url": "https://eartharxiv.org/repository/view/14717/", "cite": "Xu 2026, EarthArXiv preprint (reconstruction); page did not render for me"},
             {"doi": "", "url": "./papers/event/icimod_synthesis.pdf", "cite": "ICIMOD synthesis, 13 Oct 2026, Fig. 9 (agency report; via event-track notes)"},
             {"doi": "", "url": "", "cite": "Roy et al. 2026, J. Indian Soc. Remote Sensing, DOI 10.1007/s12524-026-02611-x as recorded by the event track (not re-verified by me)"},
             {"doi": "", "url": "./notes/event.md", "cite": "Event-track synthesis notes and claims table, 23 Dec 2026"}],
    _basis="secondary | " + EVT,
    field_basis={"precursor_duration_days": "derived (2024-09-11 cracks to 2026-08-26; documented distress, not acceleration) | " + EVT,
                 "fatalities": "fulltext, agency report (1,451 deaths in Nepal as of 21 Sep 2026 per NDRRMA plus 43 deaths reported by China; a further 5,745 and 519 missing) | papers/event/icimod_synthesis.pdf",
                 "radar_visibility": "fulltext, preprint (13.8 mm half-fringe limit, 44% usable descending disc) | papers/event/sah_bounded.pdf ; rest secondary | " + EVT,
                 "peak_velocity_mm_day": "secondary, DISPUTED (Meena NISAR offsets 8.3 cm/day; other estimates are 100-500 times lower) | " + EVT,
                 "insar_detected_retrospectively": "secondary, DISPUTED (ICIMOD/NISAR yes; Sah Sentinel-1 null) | " + EVT},
    notes="Most values here are second-hand, from the sibling event track's notes, which read the ICIMOD synthesis and the preprints. The EarthArXiv pages returned empty to me, so I read the local PDF copies (papers/event/) of the Sah 'bounded' preprint, the Xu preprint and the ICIMOD synthesis and confirmed in them: the ICIMOD sentence (Sentinel-1 LOS displacement of up to 40 cm, 7 Jul-24 Aug 2026, 48 days, 'across the failed area', Fig. 9, S. Wangchuk; NISAR up to ~30 cm over 26 Jul-19 Aug per a LinkedIn post), the 13.8 mm limit, and the casualty counts. ICIMOD itself lists as open whether that InSAR signal was slope deformation, glacier motion, or an atmospheric or geometric effect. Sah's preprint also reports that an ascending track covering 100% of the source has about four times the variance of the descending track covering 44%, and that the failure itself is invisible on the ascending track (z = -0.52) but clear on the descending (z = +3.43). Xu's preprint (data to 31 Aug 2026) uses only backscatter change, seismic and official reports and gives no precursory motion; it puts the source at about 5,200 m on the northern flank. THE DISAGREEMENT: ICIMOD (Wangchuk) reports up to 40 cm LOS from Sentinel-1 descending, 7 Jul-24 Aug 2026, with no unwrapping method, coherence or error given, and a map mixing signs (about -55 to +30 cm). Sah's preprints, same satellite, same orbit, same dates, find +7.3 mm over 48 d against a control scatter of 8.9 mm (z = +0.82) and no backscatter change above ~1 dB: 'no detectable precursor'. The event track's reading is that the two can coexist only through aliasing: 40 cm in 48 d is 10 cm per 12-day pair (3.6 fringes), above the 13.8 mm half-fringe limit, so a C-band null is valid only if true motion stayed below that. Independent L-band support for decimetres to a metre: Brencher (~30 cm), Meena (0.96 m in 24 d at the crown), Roy et al. (peer reviewed, no numbers in abstract). Against its use as a warning: Meena's value was the 94.7th percentile of a pre-set test (threshold 95th), the rate HALVED from June to August (8.3 then 4.0 cm/day), the source was 1 of 101 moving zones (93 glaciers), and Ming & Du found 22 neighbouring glaciers moving equally. Wang et al. (ice accelerated to 55 m/yr) and Carla et al. (ice stationary, bedrock cracks by 11 Sep 2024) also disagree. Spread between claims is about 450-fold. BRIEF.md adds, from the video: Jacquemart says motion seems to begin around or after the 2015 Gorkha earthquake, and the slope was seen moving only in retrospect. No published power-law or inverse-velocity fit. Fatalities = confirmed deaths only (1,451 Nepal + 43 China, ICIMOD synthesis of 13 Oct 2026); more than 6,000 were still listed missing, so the true toll is far higher."))

RECS.append(dict(
    id="chamar_budhi_gandaki_2026", name="Chamar south face rock-slope failure (Budhi Gandaki)", country="Nepal",
    lat=28.5336, lon=84.9345, failure_date="2026-10-11", outcome="catastrophic_failure",
    process_type="rock-slope failure / rock(-ice) avalanche, two stages 40-60 s apart",
    volume_m3="", volume_note="6-21e6 m3 (Calvelage et al. preprint); source at 5400-6600 m",
    cryosphere="both", cryosphere_note="hanging glacier on or beside the face",
    sensors=["NISAR InSAR (L-band, 12-day pairs)", "regional seismic network (event)"],
    precursor_observed="looked_none_found", velocity_points=[],
    trigger="", warning_issued="no", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="NISAR kept the rock face within +/-2 cm LOS per 12-day pair up to 4 days before; on the last pair (ending 9.5 h before) the face was mostly in radar shadow; hanging glacier +2.1 cm, p = 0.12",
    insar_detected_retrospectively="no",
    sources=[{"doi": "", "url": "./papers/event/sah_budhi.pdf", "cite": "Sah 2026, EarthArXiv preprint X5QJ8G v2 (single author; via event-track notes)"},
             {"doi": "", "url": "./papers/event/calvelage_budhi_seismic.pdf", "cite": "Calvelage et al. 2026, EarthArXiv preprint X5C53P (via event-track notes)"}],
    _basis="secondary | " + EVT,
    field_basis={"warning_issued": "secondary (no warning described) | " + EVT},
    notes="Extra NO-PRECURSOR case (item 20), all second-hand from the event track. A one-author preprint looked with L-band InSAR and controls and found nothing; slow motion below about 1 m/yr is not excluded. Five people were reported missing (not entered as a number). Petley saw no dam collapse; a field team and Sah report a landslide dam that broke about 06:00."))

RECS.append(dict(
    id="blatten_birch_2025", name="Kleines Nesthorn rock failures and Birch glacier collapse (Blatten)", country="Switzerland",
    lat=46.41, lon=7.83, failure_date="2025-05-28", outcome="catastrophic_failure",
    process_type="rock-slope failures loading a glacier, then glacier collapse / rock-ice avalanche",
    volume_m3=9e6, volume_note="more than 9e6 m3 rock and ice, about 3:1 (EGU26-19777); about 4e6 m3 of rock had fallen onto the glacier in late May; ESA page says about 10e6",
    cryosphere="both", cryosphere_note="permafrost rock slope above a small glacier that had thickened at the snout (up to 15 m, 2017-2023) and advanced about 50 m since 2019",
    sensors=["time-lapse camera at the glacier (since 2013)", "GPS on the rock slope (early May 2025, destroyed by rockfall within days)", "GB-InSAR IBIS-FM (installed 19 May 2025)", "deformation camera on the east moraine (installed 27 May 2025)", "satellite L-band InSAR ALOS-2 PALSAR-2 and SAOCOM (retrospective)"],
    precursor_observed="yes_before_event", precursor_first_date="2016-2017 (L-band InSAR, retrospective); acute phase recognised early May 2025",
    precursor_duration_days=25,
    velocity_points=[
        {"date": "2023", "v": 50, "unit": "cm/yr LOS (up to)", "sensor": "ALOS-2 / SAOCOM L-band InSAR, Kleines Nesthorn flank", "src": ESA},
        {"date": "2024-08", "v": 150, "unit": "cm/yr LOS (more than)", "sensor": "ALOS-2 / SAOCOM L-band InSAR, Kleines Nesthorn flank", "src": ESA}],
    trigger="rock failures from Kleines Nesthorn loading the glacier; then several days of glacier acceleration",
    warning_issued="yes", warning_lead_time_days=9,
    evacuation="Blatten evacuated on 19 May 2025; village was empty at failure",
    false_alarms_before="none reported", fatalities=1,
    radar_visibility="Seen by L-band satellites (ALOS-2, SAOCOM): slow motion from 2016-17, up to 50 cm/yr in 2023, over 150 cm/yr by August 2024. The ESA page says C-band often fails in such terrain; it does not say what Sentinel-1 showed here.",
    insar_detected_retrospectively="yes",
    sources=[{"doi": E19777, "url": "https://meetingorganizer.copernicus.org/EGU26/EGU26-19777.html", "cite": "Jacquemart et al. 2026, EGU26-19777 (abstract)"},
             {"doi": E3801, "url": "https://meetingorganizer.copernicus.org/EGU26/EGU26-3801.html", "cite": "Carrel et al. 2026, EGU26-3801 (abstract)"},
             {"doi": EUROCK, "url": "https://mag.net.mk/eurock2026/download.php?file=145", "cite": "Wetter et al. 2026, Eurock 2026 proceedings (Geoprevent monitoring paper)"},
             {"doi": "", "url": ESA, "cite": "ESA EO4Society, 8 Aug 2025 (Strozzi, Manconi): satellite radars and Blatten"},
             {"doi": "", "url": "https://www.wsl.ch/en/news/what-glacier-researchers-know-about-the-collapse-of-the-birch-glacier/", "cite": "WSL/ETH news, 2 Jun 2025"}],
    _basis="abstract | " + E19777,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "sensors": "fulltext | " + EUROCK + " ; secondary | " + ESA,
                 "precursor_first_date": "secondary | " + ESA + " ; fulltext | " + EUROCK,
                 "precursor_duration_days": "derived from fulltext ('beginning of May' rockfalls, taken as 3 May, to 28 May; approximate) | " + EUROCK,
                 "velocity_points": "secondary | " + ESA, "radar_visibility": "secondary | " + ESA, "insar_detected_retrospectively": "secondary | " + ESA,
                 "warning_issued": "fulltext | " + EUROCK, "warning_lead_time_days": "derived from fulltext (19 May evacuation to 28 May) | " + EUROCK,
                 "evacuation": "fulltext | " + EUROCK, "cryosphere_note": "secondary | WSL news 2 Jun 2025",
                 "false_alarms_before": "abstract (none mentioned) | " + E3801},
    notes="The warning chain was human-first: residents saw rockfall from Kleines Nesthorn at the start of May 2025 and told the authorities; a GPS was put on the slope and destroyed by rockfall within days; the existing camera showed the mountain visibly moving; the village was evacuated on 19 May, the day a ground radar was installed. A camera installed one day before the collapse measured glacier speeds of 'several tens of meters per day' in the last hours (no exact number given). The glacier had been camera-monitored since 2013 for its advance. A web search snippet of the ETH/VAW factsheet mentions the glacier speeding up in the months before, but I could not open the factsheet, so no number is entered. No dated rock-slope velocity for May 2025 was found in open sources. No published power-law fit found."))

RECS.append(dict(
    id="marmolada_2022", name="Marmolada glacier collapse", country="Italy",
    lat=46.43, lon=11.86, failure_date="2022-07-03", outcome="catastrophic_failure",
    process_type="ice avalanche (detachment of a small isolated glacier portion)",
    volume_m3=70400, volume_note="70 400 m3 (Francese et al. 2025 abstract); an earlier university release gives about 64 000 tonnes of water, ice and debris",
    cryosphere="glacier_ice", cryosphere_note="small isolated glacier remnant; meltwater had overpressurised the englacial drainage since mid-June",
    sensors=["none (no monitoring)", "pre/post satellite and aerial images, laser mapping, geophysics (retrospective)"],
    precursor_observed="looked_none_found", velocity_points=[],
    trigger="combination of hydrostatic pressure in crevasses, hydraulic jacking and reduced basal friction; earthquake trigger excluded",
    warning_issued="no", evacuation="none", false_alarms_before="", fatalities=11,
    radar_visibility="", insar_detected_retrospectively="",
    sources=[{"doi": FRA, "url": "https://nhess.copernicus.org/articles/25/3027/2025/", "cite": "Francese et al. 2025, NHESS"}],
    _basis="abstract | " + FRA,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_observed": "secondary (web-search summary of the Olivieri & Bettanini preliminary study: no clear signs beforehand, no warning broadcast; the NHESS abstract reports no displacement or velocity) ",
                 "warning_issued": "secondary (same search summary)", "sensors": "abstract | " + FRA},
    notes="No pre-failure displacement or velocity is reported in the NHESS abstract; the full paper (150 kB of text) was only read to the abstract. 'looked_none_found' rests on a search-result summary of a preliminary space-imagery study and should be checked against the full NHESS paper (a crevasse at the detachment line is discussed in the literature but I did not read it this session)."))

RECS.append(dict(
    id="fluchthorn_2023", name="Fluchthorn (Piz Fenga) summit rock-slope failure", country="Austria",
    lat=46.89, lon=10.23, failure_date="2023-06-12", outcome="catastrophic_failure",
    process_type="rock avalanche in permafrost (rock-ice avalanche after ice entrainment)",
    volume_m3=1e6, volume_note="about 1e6 m3 rock from the former 3399 m summit, plus about 120 000 m3 of ice eroded",
    lithology="crystalline rocks of the Silvretta nappe with solid pseudotachylitic sequences at the summit",
    cryosphere="permafrost", cryosphere_note="failure planes at 0 to -2 C with ice-filled fractures (IR drone right after the event)",
    sensors=["satellite InSAR (sensor not named in abstract)", "UltraCam and LiDAR surveys", "seismic", "observations by mountain guides"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2021-04 (start of InSAR window)",
    background_velocity_mm_yr=30,
    velocity_points=[
        {"date": "2021-04 to 2023-03", "v": 4.1, "unit": "cm/yr (lower end of range, +/-0.13)", "sensor": "satellite InSAR", "src": FLU},
        {"date": "2021-04 to 2023-03", "v": 7.1, "unit": "cm/yr (upper end of range, +/-0.13)", "sensor": "satellite InSAR", "src": FLU},
        {"date": "2021-04 to 2023-03", "v": 3, "unit": "cm/yr (westward motion of the whole Silvretta nappe)", "sensor": "satellite InSAR", "src": FLU}],
    trigger="", warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="InSAR gave 4.1-7.1 cm/yr over the area, but the authors tie it to nappe-scale westward motion (about 3 cm/yr), not to a signal specific to the failing summit; no acceleration is reported",
    insar_detected_retrospectively="yes",
    sources=[{"doi": FLU, "url": "https://meetingorganizer.copernicus.org/EGU24/EGU24-20989.html", "cite": "Krautblatter et al. 2024, EGU24-20989 (abstract)"}],
    _basis="abstract | " + FLU,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "background_velocity_mm_yr": "abstract (nappe-scale motion about 3 cm/yr) | " + FLU,
                 "insar_detected_retrospectively": "abstract (motion seen, but not distinctive of the failure) | " + FLU},
    notes="A near-negative case for satellite radar: a linear few-cm/yr signal shared with the whole nappe, and a summit that oversteepened 'without significant pre-failures'. Mountain guides saw single rockfalls before. The abstract says precursors of the last two years (small pre-failure volumes, seismic and kinematic precursors in UltraCam and LiDAR surveys) are analysed in Leinauer et al. 2023, which I could not find. The abstract dates the failure 12 June 2023; other accounts give 11 June (recalled, not checked)."))

RECS.append(dict(
    id="piz_scerscen_2024", name="Piz Scerscen rock-ice avalanche", country="Switzerland",
    lat=46.37, lon=9.89, failure_date="2024-04-14", outcome="catastrophic_failure",
    process_type="rock avalanche entraining glacier ice (rock-ice avalanche)",
    volume_m3=3.5e6, volume_note="3.5e6 m3 rock plus about 2e6 m3 glacier ice entrained, run-out almost 6 km (SLF article 2026); WSL news of June 2025 says 8-9e6 m3 of ice and debris in total; first estimates were about 1e6",
    cryosphere="both", cryosphere_note="permafrost ice and seeping water seen in the scar; glacier in the release zone with more meltwater than usual in the two preceding years",
    sensors=["satellite remote sensing and DEMs (retrospective, EGU25-17719)", "laser scans and drone point clouds (post-event)"],
    precursor_observed="unknown", velocity_points=[],
    trigger="water and refreezing in pre-existing discontinuities considered most plausible; not proven",
    warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="", insar_detected_retrospectively="",
    sources=[{"doi": SCE, "url": "https://meetingorganizer.copernicus.org/EGU25/EGU25-17719.html", "cite": "Sam, Bhardwaj & Temadri 2025, EGU25-17719 (abstract)"},
             {"doi": "", "url": PIER, "cite": "Pierhoefer & Heinen 2026, Academia Raetica / Buendner Woche, 29 Jul 2026"}],
    _basis="secondary | " + PIER,
    field_basis={"lat": "recalled", "lon": "recalled", "precursor_observed": "abstract | " + SCE, "sensors": "abstract | " + SCE},
    notes="The EGU25 abstract says pre-collapse dynamics were quantified from satellite data for several events including Piz Scerscen 2024 and Piz Cengalo 2017, and that the occurrence and size of anomalous motion varied between events; it gives no numbers and does not say which events showed motion. So 'unknown'. Smaller failures at the site in 2021 and 2023 are mentioned in a web-search summary only. People had been nearby half an hour before; no casualty figure read."))

RECS.append(dict(
    id="weissmies_trift_2017", name="Weissmies north-west face hanging glacier (above Trift glacier)", country="Switzerland",
    lat=46.13, lon=8.01, failure_date="2017-09-10", outcome="catastrophic_failure",
    process_type="ice avalanche (hanging glacier break-off, in several portions over about 10 min)",
    volume_m3=300000, volume_note="about 300 000 m3 in the paper body (Guetg 2018), about 400 000 m3 in its abstract; forecast was up to 400 000 m3; a later Geoprevent page says about 200 000 m3",
    cryosphere="glacier_ice", cryosphere_note="bed changing from freezing to melting; supporting Trift glacier thinning",
    sensors=["GB-InSAR (IDS IBIS-FM, Ku-band, Oct 2014-Apr 2017 and from 7 Sep 2017)", "42 MP deformation camera with image cross-correlation (from Feb 2017)"],
    precursor_observed="yes_before_event", precursor_first_date="2014 (summer, first instability); acceleration from mid/late August 2017",
    precursor_duration_days=21,
    peak_velocity_mm_day=3000, peak_velocity_date="2017-09-10",
    velocity_points=[
        {"date": "2017-09-09 (midday)", "v": 2.5, "unit": "m/day (exceeded)", "sensor": "GB-InSAR", "src": ISSW},
        {"date": "2017-09-10 (early morning, before first detachment)", "v": 3, "unit": "m/day (more than)", "sensor": "GB-InSAR", "src": ISSW}],
    trigger="none (progressive instability)", warning_issued="yes", warning_lead_time_days=0.7,
    evacuation="220 inhabitants of Saas-Grund evacuated on 9 Sep 2017 after an inverse-velocity forecast of failure within about 24 h",
    false_alarms_before="none described; Oct 2014-Apr 2017 several small (<20 000 m3) ice avalanches were predicted hours to days ahead",
    fatalities=0,
    radar_visibility="ground radar only; satellite radar not discussed", insar_detected_retrospectively="not_examined",
    sources=[{"doi": "", "url": ISSW, "cite": "Meier, Jacquemart, Steinacher, Jaeger & Funk 2018, Proc. ISSW 2018 Innsbruck, pp. 661-664 (no DOI)"}],
    _basis="fulltext | " + ISSW,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_duration_days": "derived from fulltext ('second half of August', taken as 20 Aug, to 10 Sep) | " + ISSW,
                 "warning_lead_time_days": "derived from fulltext (forecast and evacuation around noon 9 Sep; failure early morning 10 Sep, about 17 h) | " + ISSW,
                 "fatalities": "fulltext (no damage) | " + ISSW},
    notes="Forecast method: linear extrapolation of inverse velocity (equivalent to Voight alpha = 2); no fitted exponent published. Radar confirmed a 5-fold speed-up. At midday on 9 Sep the radar had to be reconfigured (azimuth resolution 4.4 to 8.8 mrad) because speeds passed 2.5 m/day, raising the ceiling to 5.2 m/day: a ground-radar aliasing limit. Secondary avalanches in the following days were predicted, with inverse velocities reaching 2-3 days/m before detaching (as printed). A Geoprevent web page gives 3.5 m/day before break-off, and dates the evacuation differently on different pages (8 or 9 Sep). The radar had been removed in April 2017 and the cheaper camera caught the August acceleration: radar availability 95%, camera 69%."))

RECS.append(dict(
    id="eiger_2006", name="Eiger east-flank rockslide (above Lower Grindelwald glacier)", country="Switzerland",
    lat=46.58, lon=8.03, failure_date="2006-07-13", outcome="partial_failure",
    process_type="rockslide with partial collapse",
    volume_m3=460000, volume_note="460 000 m3 collapsed on 13 July 2006 from a spur 270 m high and 250 m wide; a web summary of the later literature gives about 2e6 m3 for the whole moving mass",
    lithology="Jurassic limestone", cryosphere="none",
    cryosphere_note="glacial debuttressing: Lower Grindelwald glacier reached the back scar in the 19th century; permafrost not mentioned",
    sensors=["terrestrial laser scanning (5 scans in July, then Sept and Dec 2006)"],
    precursor_observed="yes_before_event", precursor_first_date="2006-05 (end of May, sliding began with frequent rockfall)",
    precursor_duration_days=44,
    peak_velocity_mm_day=650, peak_velocity_date="2006 summer",
    velocity_points=[
        {"date": "2006 summer", "v": 65, "unit": "cm/day", "sensor": "terrestrial laser scanning, rear block (mean)", "src": EIG},
        {"date": "2006 fall", "v": 11, "unit": "cm/day", "sensor": "terrestrial laser scanning, rear block (mean)", "src": EIG},
        {"date": "2006 summer", "v": 22, "unit": "cm/day", "sensor": "terrestrial laser scanning, front block (mean)", "src": EIG},
        {"date": "2006 fall", "v": 4, "unit": "cm/day", "sensor": "terrestrial laser scanning, front block (mean)", "src": EIG}],
    trigger="none; fatigue after loss of the glacier buttress", warning_issued="yes", warning_lead_time_days="",
    evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="not discussed", insar_detected_retrospectively="not_examined",
    sources=[{"doi": "", "url": EIG, "cite": "Oppikofer, Jaboyedoff & Keusen 2007, Geophys. Res. Abstr. 9, 03976 (EGU 2007 abstract, no DOI)"},
             {"doi": "10.1038/ngeo258", "url": "", "cite": "Oppikofer et al. 2008, Nature Geoscience (closed access; DOI and title matched in OpenAlex by the earlier agent, text not read)"}],
    _basis="abstract | " + EIG,
    field_basis={"lat": "recalled", "lon": "recalled", "cryosphere": "abstract (glacier retreat only; permafrost not mentioned) | " + EIG,
                 "precursor_duration_days": "derived from abstract (end of May, taken as 30 May, to 13 Jul 2006) | " + EIG,
                 "warning_issued": "abstract (measurements 'allowed for the prediction' of the 13 July event; no closure details) | " + EIG},
    notes="The remaining mass kept moving and slowed: rear block 65 cm/day in summer to 11 cm/day in fall 2006, front block 22 to 4 cm/day, so after the partial collapse this is also a decelerating case. A web summary of the Nature Geoscience letter says scanning began on 11 July 2006 and that rates up to 70 cm/day persisted for more than two years (not read by me). No fitted exponent found."))

RECS.append(dict(
    id="piz_cengalo_2017", name="Piz Cengalo north-east face (Bondo)", country="Switzerland",
    lat=46.29, lon=9.60, failure_date="2017-08-23", outcome="catastrophic_failure",
    process_type="rock avalanche with glacier-ice entrainment, turning into debris flows",
    volume_m3=3.0e6, volume_note="about 3e6 m3 granitoid rock; about 6e5 m3 glacier ice entrained (Walter et al. give over 1e6 m3 ice and debris removed)",
    lithology="granitoid rock", cryosphere="both", cryosphere_note="permafrost rock wall (ice seen in the 2011 scarp) above a small cirque glacier",
    sensors=["GB-InSAR (repeat campaigns)", "terrestrial laser scanning", "debris-flow alarm system in Val Bondasca"],
    precursor_observed="yes_before_event", precursor_first_date="2011-12-27 (first rock avalanche); scarp displacement measured from 2012",
    precursor_duration_days=20,
    velocity_points=[],
    trigger="none identified; no rainfall; permafrost may have played a destabilising role",
    warning_issued="partial", warning_lead_time_days="",
    evacuation="authorities were alerted in early August 2017 by rising rockfall and deformation rates; the debris flow was detected by the alarm system at 09:34; Bondo evacuated for weeks to months afterwards",
    false_alarms_before="", fatalities=8,
    radar_visibility="ground radar only in these sources; a satellite study (EGU25-17719) says pre-collapse dynamics were quantified but gives no numbers",
    insar_detected_retrospectively="",
    sources=[{"doi": MER, "url": "https://nhess.copernicus.org/articles/20/505/2020/", "cite": "Mergili et al. 2020, NHESS"},
             {"doi": WAL, "url": "https://doi.org/10.1016/j.geomorph.2019.106933", "cite": "Walter et al. 2020, Geomorphology (abstract read)"}],
    _basis="fulltext | " + MER,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_duration_days": "derived from fulltext ('early August 2017' alert, taken as 3 Aug, to 23 Aug; the slow acceleration began after 2015) | " + MER,
                 "warning_issued": "fulltext (authorities alerted and a debris-flow alarm worked, but eight hikers died in the valley) | " + MER},
    notes="Scarp displacement from radar interferometry and laser scanning was 'a few centimetres per year' in 2012-2015 and accelerated in the following years (no numbers in this source; they are in Amann et al. 2018 and Steinacher et al. 2018, not read). Early August 2017: more rockfall and higher deformation rates alerted the authorities; 21 Aug 2017: major rockfall; 23 Aug: collapse. The eight deaths were hikers in Val Bondasca. Walter et al. report a change in critical slope stability before failure. No fitted exponent found in the sources read."))

RECS.append(dict(
    id="piz_cengalo_2011", name="Piz Cengalo north-east face, 2011 rock avalanche", country="Switzerland",
    lat=46.29, lon=9.60, failure_date="2011-12-27", outcome="catastrophic_failure",
    process_type="rock avalanche from a toppling failure",
    volume_m3=1.75e6, volume_note="1.5-2e6 m3 (midpoint entered); travelled 1.5 km, no glacier ice entrained, no immediate debris flows",
    lithology="granitoid rock", cryosphere="permafrost", cryosphere_note="blue ice seen at the scarp",
    sensors=[], precursor_observed="unknown", velocity_points=[],
    trigger="", warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="", insar_detected_retrospectively="",
    sources=[{"doi": MER, "url": "https://nhess.copernicus.org/articles/20/505/2020/", "cite": "Mergili et al. 2020, NHESS"}],
    _basis="fulltext | " + MER,
    field_basis={"lat": "recalled", "lon": "recalled", "volume_m3": "derived from fulltext (midpoint of 1.5-2e6) | " + MER},
    notes="The sources read say nothing about motion before the 2011 event. It led to the early warning system that was in place in 2017."))

RECS.append(dict(
    id="mount_meager_2010", name="Mount Meager (Capricorn Creek) rock slide - debris flow", country="Canada",
    lat=50.623, lon=-123.501, failure_date="2010-08-06", outcome="catastrophic_failure",
    process_type="rock slide turning into debris flow (volcanic edifice flank collapse)",
    volume_m3=48.5e6, volume_note="48.5e6 m3 initial displaced mass (pre/post DEM)",
    lithology="Pleistocene rhyodacite flows, breccia and tuff with a dacite plug; highly fractured and hydrothermally altered",
    cryosphere="both", cryosphere_note="small glacier beside the source slope (debuttressing after Little Ice Age retreat); recent thaw of alpine permafrost cited as a factor",
    sensors=["historic aerial photographs 1948-2006 with SfM photogrammetry (retrospective)", "seismic (event only)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="1948",
    precursor_duration_days=22600,
    velocity_points=[],
    trigger="none: no distinct seismic or meteorological trigger; high pore pressures in the flank",
    warning_issued="no", evacuation="none before the slide; about 1500 Pemberton residents evacuated at night afterwards because of the landslide dam",
    false_alarms_before="", fatalities=0,
    radar_visibility="", insar_detected_retrospectively="not_examined",
    sources=[{"doi": GUT, "url": "https://nhess.copernicus.org/articles/12/1277/2012/", "cite": "Guthrie et al. 2012, NHESS"},
             {"doi": ROB, "url": "https://iris.unito.it/handle/2318/1662955", "cite": "Roberti et al. 2018 (online 2017), Landslides (title and DOI from Crossref in the cache; content from a web-search summary only)"}],
    _basis="fulltext | " + GUT,
    field_basis={"sensors": "secondary (web-search summary of Roberti et al.) | " + ROB,
                 "precursor_observed": "secondary (web-search summary of Roberti et al.) | " + ROB,
                 "precursor_first_date": "secondary (web-search summary of Roberti et al.) | " + ROB,
                 "precursor_duration_days": "derived (1948 to 2010, about 62 yr of documented distress, not acceleration) | " + ROB,
                 "fatalities": "abstract (no lives lost) | " + GUT},
    notes="Guthrie et al. describe the event and name no precursory motion. Roberti et al. (not read in full; search summary only) used air photos from 1948 to 2006 and report about 60 years of progressive fault development, toe bulging and precursory failures in 1998 and 2009 while the glacier below retreated. No displacement rates were found. Tension cracks persist on the remnant peak."))

RECS.append(dict(
    id="joffre_peak_2019", name="Joffre Peak north face (Cerise Creek), two landslides", country="Canada",
    lat=50.37, lon=-122.42, failure_date="2019-05-13", outcome="catastrophic_failure",
    process_type="rock avalanche turning into debris flow (two events, 13 and 16 May 2019)",
    volume_m3=5e6, volume_note="2-3e6 m3 each, 5e6 m3 combined (photogrammetry); headscarps at 2560 and 2690 m",
    cryosphere="both", cryosphere_note="glacier retreat and permafrost degradation named as conditioning factors",
    sensors=["photos by the public (citizen science)", "Sentinel-2 optical imagery (Sentinel Hub, retrospective)", "seismic (event only)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2018-10-23 to 2018-11-07 (large rockfall from the face)",
    precursor_duration_days=190,
    velocity_points=[],
    trigger="13 May: rapid snowmelt; 16 May: debuttressing by the first slide",
    warning_issued="no", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="not examined in this paper", insar_detected_retrospectively="not_examined",
    sources=[{"doi": JOF, "url": "https://europepmc.org/article/PMC/PMC7175743", "cite": "Friele et al. 2020, Landslides"}],
    _basis="fulltext | " + JOF,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_duration_days": "derived from fulltext (rockfall between 23 Oct and 7 Nov 2018 to 13 May 2019; paper says at least about 6 months) | " + JOF,
                 "warning_issued": "fulltext (no warning described; precursor photos were shared only on and after 13 May) | " + JOF},
    notes="Precursors were rockfall only, no displacement measured: a large rockfall from the later failure face between 23 Oct and 7 Nov 2018, debris from a wide vertical cleft visible on Sentinel imagery from March 2019, and noticeably more activity in March-April 2019. Skiers photographed the dirty slope the week before, but the photos were posted after the first slide. Second slide three days after the first."))

_fc = dict(
    name="Flat Creek glacier detachment (St. Elias Mountains)", country="USA (Alaska)", lat="", lon="",
    outcome="catastrophic_failure", process_type="glacier detachment (low-angle glacier)",
    volume_m3="", cryosphere="glacier_ice", cryosphere_note="cold-ice tongue blocking drainage, easily erodible bed",
    sensors=["satellite imagery and DEMs (retrospective)", "field measurements (post-event)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2011 (internal redistribution of ice after 2011)",
    velocity_points=[], warning_issued="no", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="", insar_detected_retrospectively="",
    sources=[{"doi": JAC, "url": "https://doi.org/10.1130/G47211.1", "cite": "Jacquemart et al. 2020, Geology (abstract read; full text blocked by a bot check)"}],
    _basis="abstract | " + JAC)
RECS.append(dict(_fc, id="flat_creek_2013", failure_date="2013-08-05",
    volume_note="not split in the abstract: both detachments together released 24.4-31.3e6 m3 of ice and rock; run-out more than 11 km",
    trigger="abnormally high meltwater input, with increased driving stress from ice redistributed after 2011",
    field_basis={"failure_date": "recalled (abstract says only 'peak of the 2013 melt season')", "warning_issued": "recalled (events were discovered afterwards)"},
    notes="The abstract gives four causes (high meltwater, erodible bed, poor subglacial drainage under a cold tongue, higher driving stress from an internal redistribution of ice after 2011) and no velocities. The redistribution (a bulge behind the frozen tongue) is the only precursor and was reconstructed afterwards. The exact day is from memory."))
RECS.append(dict(_fc, id="flat_creek_2015", failure_date="2015-07-31",
    volume_note="not split in the abstract: both detachments together released 24.4-31.3e6 m3; run-out more than 11 km",
    trigger="water input on a glacier left unstable by the 2013 detachment",
    field_basis={"failure_date": "recalled (abstract says only 'peak of the 2015 melt season')", "warning_issued": "recalled"},
    notes="Second detachment two years after the first, under a drastically altered stress regime that stayed sensitive to water input. No velocities in the abstract. The exact day is from memory."))

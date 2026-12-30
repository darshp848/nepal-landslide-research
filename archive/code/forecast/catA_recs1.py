# Catalogue part A, batch 1. Values read on 2026-12-23 from the cached texts in data/forecast/parts/_txt_A/.
# "_basis" = default basis for every filled key; field_basis lists the exceptions.

SHUGAR = "10.1126/science.abh4455"
KAAB18 = "10.1038/s41561-017-0039-7"
GILB18 = "10.5194/tc-12-2883-2018"
HUGG05 = "10.5194/nhess-5-173-2005"
KG23 = "10.5194/tc-17-2533-2023"
F16 = "10.5194/tc-10-1191-2016"
F08 = "10.3189/002214308786570845"
GIO20 = "10.1017/jog.2019.99"
PAUL19 = "10.3390/rs11060708"
SAHB = "Sah 2026 EarthArXiv preprint, https://eartharxiv.org/repository/view/14966/ (local PDF)"

RECS = []

RECS.append(dict(
    id="chamoli_2021", name="Ronti Peak north face (Chamoli disaster)", country="India",
    lat=30.37, lon=79.73, failure_date="2021-02-07", outcome="catastrophic_failure",
    process_type="rock-ice avalanche turning into debris flow",
    volume_m3=26.9e6, volume_note="26.5-27.3e6 m3 (95% CI) from DEM differencing; about 80% rock, 20% glacier ice; slab about 80 m thick, up to 550 m wide",
    lithology="schist and gneiss, sheared, interbedded contrasting rock types",
    cryosphere="both", cryosphere_note="hanging glacier on the failed block; north face likely cold permafrost several degrees below 0 C",
    sensors=["optical offset tracking (satellite feature tracking)", "optical satellite imagery (fracture mapping)", "seismic (event timing only)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2016",
    precursor_duration_days=1700,
    peak_velocity_mm_day=55, peak_velocity_date="2016-2021 (upper end of reported range)",
    velocity_points=[
        {"date": "2016 to 2021", "v": 5, "unit": "m/yr (lower end, horizontal)", "sensor": "optical feature tracking (Van Wyk de Vries et al. 2022, as quoted by Sah 2026)", "src": SAHB},
        {"date": "2016 to 2021", "v": 20, "unit": "m/yr (upper end, horizontal)", "sensor": "optical feature tracking (Van Wyk de Vries et al. 2022, as quoted by Sah 2026)", "src": SAHB}],
    total_precursory_displacement_m=25,
    trigger="none identified as a single trigger; source discusses water entering the widening fracture, freeze-thaw and thermal disturbance as possible contributors",
    warning_issued="no", evacuation="none; people at risk had little to no warning",
    false_alarms_before="", fatalities=204,
    radar_visibility="Too fast for 12-day C-band phase: 5-20 m/yr is 164-658 mm per pair, 12-48 times the 13.8 mm half-fringe limit, and winter coherence loss is highly variable (9 February control pairs lose 7-32% of the source disc); Sah (2026) finds nothing testable in routine Sentinel-1 products there. Motion was found by optical tracking instead.",
    insar_detected_retrospectively="no",
    sources=[{"doi": SHUGAR, "url": "https://eprints.whiterose.ac.uk/id/eprint/175202/", "cite": "Shugar et al. 2021, Science"},
             {"doi": "", "url": "https://eartharxiv.org/repository/view/14966/", "cite": "Sah 2026, EarthArXiv preprint 'Bounded at both ends' (local copy papers/event/sah_bounded.pdf read); quotes Van Wyk de Vries et al. 2022 and Tiwari et al. 2022, which I did not read"}],
    _basis="fulltext | " + SHUGAR,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_duration_days": "derived from fulltext (2016, month not given, to 7 Feb 2021 = 4.1-5.1 yr; midpoint entered) | " + SHUGAR,
                 "peak_velocity_mm_day": "secondary, derived (20 m/yr / 365) | " + SAHB, "peak_velocity_date": "secondary | " + SAHB,
                 "velocity_points": "secondary | " + SAHB,
                 "total_precursory_displacement_m": "secondary (midpoint of 20-30 m horizontal over 2016-2021; 25-40 m after viewing-angle correction) | " + SAHB,
                 "radar_visibility": "secondary (preprint, one author) | " + SAHB, "insar_detected_retrospectively": "secondary (preprint, one author) | " + SAHB},
    notes="Feature tracking found the block moving as early as 2016, most in the summers of 2017 and 2018; this opened a fracture up to 80 m wide through the glacier into bedrock (the later headscarp). The Science main text gives no velocity in numbers (the series is in supplementary fig. S4, not read); the 5-20 m/yr and 20-30 m figures are Van Wyk de Vries et al. (2022) as quoted in Sah's 2026 preprint, so second-hand. The same preprint quotes Tiwari et al. (2022): ground seismometers recorded precursory signals for 2.5 hours before detachment. Duration is of documented MOTION, not of an acceleration. fatalities = 204 dead or missing. The authors estimate a downstream warning system could have given 6-10 min at Tapovan (up to 20 min with sensors near the source); that is post-failure flow warning, not precursor warning. Radar/InSAR visibility is not discussed in the main text."))

RECS.append(dict(
    id="aru1_2016", name="Aru-1 glacier detachment", country="China (Tibet)",
    lat=34.0, lon=82.2, failure_date="2016-07-17", outcome="catastrophic_failure",
    process_type="glacier detachment (low-angle valley glacier)",
    volume_m3=68e6, volume_note="68 +/- 2 e6 m3 detached glacier volume (DEM differencing)",
    lithology="soft fine-grained sandstone and siltstone bed, clay/silt-rich till",
    cryosphere="glacier_ice", cryosphere_note="polythermal glacier, tongue margins frozen to bed, in a semi-arid permafrost region",
    sensors=["optical offset tracking (WorldView, Sentinel-2, Landsat)", "TanDEM-X / SRTM DEM differencing", "optical imagery (crevasses)", "Sentinel-1 backscatter (melt state, change detection)"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2013-12 (velocity); mass transfer since 2003 +/- 3 yr; cracks across glacier Sept 2015",
    precursor_duration_days=950,
    background_velocity_mm_yr=18250,
    peak_velocity_mm_day=500, peak_velocity_date="2016 spring",
    velocity_points=[
        {"date": "2013 late", "v": 0.18, "unit": "m/day", "sensor": "optical offset tracking", "src": KAAB18},
        {"date": "2016 spring", "v": 0.50, "unit": "m/day", "sensor": "optical offset tracking", "src": KAAB18},
        {"date": "steady state (modelled)", "v": 0.05, "unit": "m/day", "sensor": "ice-flow model", "src": KAAB18}],
    total_precursory_displacement_m="",
    trigger="high meltwater and rain input (10-25 mm rain in the two days before) on a soft bed; no single trigger named",
    warning_issued="no", evacuation="none", false_alarms_before="", fatalities=9,
    radar_visibility="Sentinel-1 (24-day repeat then) was used for backscatter and pre/post change detection only; very low backscatter 1 Jul-31 Aug 2016 (wet snow) is reported. No InSAR velocity is given.",
    insar_detected_retrospectively="not_examined",
    sources=[{"doi": KAAB18, "url": "https://www.dora.lib4ri.ch/wsl/item/wsl:16350", "cite": "Kaab et al. 2018, Nature Geoscience"},
             {"doi": GILB18, "url": "https://tc.copernicus.org/articles/12/2883/2018/", "cite": "Gilbert et al. 2018, The Cryosphere"}],
    _basis="fulltext | " + KAAB18,
    field_basis={"lat": "abstract | " + GILB18, "lon": "abstract | " + GILB18,
                 "background_velocity_mm_yr": "derived from fulltext (modelled steady-state 0.05 m/day x 365) | " + KAAB18,
                 "precursor_duration_days": "derived from fulltext (late 2013 taken as Dec 2013, to 17 Jul 2016) | " + KAAB18},
    notes="Surge-like speed-up in the medial bulge: 0.18 +/- 0.03 m/day (late 2013) to 0.50 +/- 0.04 m/day (spring 2016), 3-10 times the modelled steady state. Terminus advanced only 200 +/- 15 m from mid-2015. Strong crevassing weeks to months before; a mudflow-like fan from a crevasse seen two days before. Gilbert et al. fig. 9 compares the modelled mean sliding speed of the detachment zone with the Voight (1990) slope-failure law (dashed curves); no fitted exponent is printed in the text. lat/lon are the regional values in the Gilbert abstract, not the exact source."))

RECS.append(dict(
    id="aru2_2016", name="Aru-2 glacier detachment", country="China (Tibet)",
    lat=34.0, lon=82.2, failure_date="2016-09-21", outcome="catastrophic_failure",
    process_type="glacier detachment (low-angle valley glacier)",
    volume_m3=83e6, volume_note="83 +/- 2 e6 m3 detached glacier volume; deposit DEM differencing gives 102 e6 m3 avalanche volume",
    lithology="soft fine-grained sandstone and siltstone bed, clay/silt-rich till",
    cryosphere="glacier_ice", cryosphere_note="polythermal glacier; high-friction patch under the tongue (Gilbert et al.)",
    sensors=["optical imagery (Planet, WorldView, Sentinel-2: crevasses)", "optical offset tracking", "TanDEM-X DEM differencing"],
    precursor_observed="yes_before_event", precursor_first_date="2016-09 (crevasses); mass redistribution over the previous 5-6 yr",
    precursor_duration_days=6,
    background_velocity_mm_yr=43800,
    peak_velocity_mm_day=120, peak_velocity_date="2013-07 to 2016-04 (unchanged)",
    velocity_points=[
        {"date": "2013-07 to 2016-04", "v": 0.12, "unit": "m/day", "sensor": "optical offset tracking (medial bulge, average, unchanged)", "src": KAAB18}],
    total_precursory_displacement_m="",
    trigger="high meltwater input on a soft bed; no strong rain in the days immediately before",
    warning_issued="partial", warning_lead_time_days=0, evacuation="alert to Chinese authorities with a modelled run-out; per NASA Earth Observatory and CESBIO web accounts it arrived a few hours AFTER the glacier had already collapsed",
    false_alarms_before="", fatalities=0,
    radar_visibility="not discussed for precursors", insar_detected_retrospectively="not_examined",
    sources=[{"doi": KAAB18, "url": "https://www.dora.lib4ri.ch/wsl/item/wsl:16350", "cite": "Kaab et al. 2018, Nature Geoscience"},
             {"doi": GILB18, "url": "https://tc.copernicus.org/articles/12/2883/2018/", "cite": "Gilbert et al. 2018, The Cryosphere"}],
    _basis="fulltext | " + KAAB18,
    field_basis={"lat": "abstract | " + GILB18, "lon": "abstract | " + GILB18, "fatalities": "recalled",
                 "warning_issued": "fulltext (alert issued) | " + KAAB18 + " ; secondary, web-search summary (arrived hours too late) | https://science.nasa.gov/earth/earth-observatory/a-second-massive-ice-avalanche-in-tibet-88953",
                 "warning_lead_time_days": "secondary, web-search summary (warning reached the authorities a few hours after the collapse, so effective lead time is zero or slightly negative) | https://www.cesbio.cnrs.fr/multitemp/scientists-anticipate-another-glacier-collapse-in-tibet-from-satellite-data/",
                 "evacuation": "secondary, web-search summary | NASA Earth Observatory, CESBIO",
                 "background_velocity_mm_yr": "derived from fulltext (0.12 m/day x 365, measured 2013-2016, not a modelled background) | " + KAAB18,
                 "precursor_duration_days": "fulltext (minimum: crevasses visible on a Planet image six days before collapse; Gilbert et al. say days to weeks) | " + KAAB18},
    notes="NO velocity precursor: bulge speed stayed 0.12 +/- 0.03 m/day from July 2013 to April 2016 and the front did not advance. The only warning sign was fast-developing crevasses (sharp crack around the detachment a few days before), found on satellite images because Aru-1 had just failed 2.6 km away; an alert went to the Chinese authorities before the collapse. The date of the alert is not in the paper's main text (the crevasse image is six days before); web accounts (NASA Earth Observatory, CESBIO; read only as search summaries) say the warning arrived a few hours after the collapse. So: correctly anticipated, with a run-out forecast that matched, but too late to be a usable warning. Two flows at about 05:00 and 11:20 Beijing time. Useful as a case of 'anticipated by analogy, not by acceleration'."))

RECS.append(dict(
    id="kolka_2002", name="Kolka glacier / Dzhimarai-khokh (Karmadon)", country="Russia (North Ossetia)",
    lat=42.74, lon=44.47, failure_date="2002-09-20", outcome="catastrophic_failure",
    process_type="rock-ice avalanche entraining a whole valley glacier (glacier detachment)",
    volume_m3=100e6, volume_note="about 100e6 m3 avalanche (Huggel et al. abstract; 100-150e6 in text); initial rock/ice slope failure 18.5-27e6 m3; ice dam at Karmadon 115e6 m3; Gilbert et al. 2018 quote 130e6 m3",
    lithology="", cryosphere="both", cryosphere_note="hanging glaciers on a permafrost rock wall (Dzhimarai-khokh NNE face) above a surge-type valley glacier (last surge 1969/70)",
    sensors=["photos and field observations by mountaineers", "none (no instruments)"],
    precursor_observed="yes_before_event", precursor_first_date="2002 (weeks before, no date given)",
    precursor_duration_days="",
    velocity_points=[], trigger="rock/ice failure from the wall onto the glacier; enhanced water pressure in the glacier suspected; no earthquake trigger established",
    warning_issued="no", evacuation="none", false_alarms_before="", fatalities=140,
    radar_visibility="", insar_detected_retrospectively="not_examined",
    sources=[{"doi": HUGG05, "url": "https://nhess.copernicus.org/articles/5/173/2005/", "cite": "Huggel et al. 2005, NHESS"},
             {"doi": "10.1016/j.geomorph.2008.10.008", "url": "", "cite": "Evans et al. 2009, Geomorphology (closed access; title and DOI only, not read)"}],
    _basis="fulltext | " + HUGG05,
    field_basis={"lat": "recalled", "lon": "recalled", "fatalities": "abstract (ca. 140) | " + HUGG05},
    notes="Precursors were seen but not measured: repeated rock and ice falls from the wall in the days and weeks before (several million m3 judged from photographs), debris ramp loading the glacier asymmetrically, lakes forming on and beside the glacier (reported by mountaineers). No velocity numbers exist in this source. Kotlyakov et al. (2004), cited by Huggel, say a surge began some weeks before; Huggel et al. conclude the glacier was not in a surge phase. 'yes_before_event' here means humans saw the signs in real time; no monitoring or warning existed."))

RECS.append(dict(
    id="sedongpu_2018", name="Sedongpu glacier detachment (Gyala Peri)", country="China (Tibet)",
    lat=29.80, lon=94.92, failure_date="2018-10-16", outcome="catastrophic_failure",
    process_type="glacier detachment (after rock-ice avalanche loading)",
    volume_m3=130e6, volume_note="130 +/- 5 e6 m3 glacier tongue, in two parts on 16 and 29 Oct 2018, plus about 44 +/- 5 e6 m3 of surrounding moraine",
    lithology="", cryosphere="glacier_ice", cryosphere_note="low-angle debris-covered valley glacier tongue at about 3700 m; loaded by 17 and 33 e6 m3 rock-ice avalanches in late Oct 2017",
    sensors=["satellite image offset tracking (values quoted from Kaab et al. 2021 and Zhang et al. 2022; sensor not named in the text read)", "optical satellite stereo DEMs"],
    precursor_observed="yes_retrospective_only", precursor_first_date="2017-10",
    precursor_duration_days=355,
    background_velocity_mm_yr=109500,
    peak_velocity_mm_day=25000, peak_velocity_date="2018-10 (mid)",
    velocity_points=[
        {"date": "2017", "v": 0.3, "unit": "m/day", "sensor": "satellite offset tracking (cited)", "src": KG23},
        {"date": "2018-10 mid", "v": 25, "unit": "m/day", "sensor": "satellite offset tracking (cited)", "src": KG23}],
    trigger="loading by the Oct 2017 rock-ice avalanches, then surge-like acceleration with ponds and crevassing",
    warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="Sentinel-1 backscatter images were usable in this very cloudy valley for mapping river blockage and erosion; no InSAR velocity reported in the text read",
    insar_detected_retrospectively="",
    sources=[{"doi": KG23, "url": "https://tc.copernicus.org/articles/17/2533/2023/", "cite": "Kaab & Girod 2023, The Cryosphere"}],
    _basis="fulltext | " + KG23,
    field_basis={"background_velocity_mm_yr": "derived from fulltext (0.3 m/day x 365) | " + KG23,
                 "precursor_duration_days": "derived from fulltext (late Oct 2017 avalanches to 16 Oct 2018) | " + KG23,
                 "precursor_observed": "fulltext (velocities are from later studies; real-time status not stated) | " + KG23},
    notes="An 80-fold speed-up in about a year: about 0.3 m/day in 2017 to 25 m/day in mid-October 2018, with ponds on and beside the glacier and increased crevassing. After 2018 the basin lost about 335e6 m3 more by bed erosion and about 150e6 m3 in further rock-ice avalanches; cameras and geophones at the valley outlet (installed after 2018) registered those avalanches. Warning status and fatalities for 2018 are not given in this source. Second-hand, from Sah's 2026 preprint: Luo et al. (2022) found a maximum of 57.3 mm/yr LOS in the Sedongpu source area from 201 Sentinel-1 interferograms, had to discard the ascending orbit because of layover and shadow, and measured 57-74 m/yr on the glaciers by pixel-offset tracking (far above what C-band phase can follow)."))

RECS.append(dict(
    id="sedongpu_2021", name="Sedongpu ice-rock avalanche of 22 March 2021 (Gyala Peri)", country="China (Tibet)",
    lat=29.80, lon=94.92, failure_date="2021-03-22", outcome="catastrophic_failure",
    process_type="ice-rock avalanche", volume_m3=50e6, volume_note="approximately 50e6 m3, source at about 6500 m a.s.l.",
    cryosphere="both", cryosphere_note="", sensors=["seismic (event record)", "satellite imagery and DEMs", "river water-level gauge (automatic warning after blockage)"],
    precursor_observed="not_examined", velocity_points=[],
    trigger="none identified; no heightened seismicity found around the event, earthquakes seen as conditioning only",
    warning_issued="partial", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="", insar_detected_retrospectively="not_examined",
    sources=[{"doi": "10.5194/tc-16-1333-2022", "url": "https://tc.copernicus.org/articles/16/1333/2022/", "cite": "Zhao et al. 2022, The Cryosphere"}],
    _basis="fulltext | 10.5194/tc-16-1333-2022",
    field_basis={"lat": "fulltext (glacier tongue position) | " + KG23, "lon": "fulltext (glacier tongue position) | " + KG23},
    notes="Extra case (item 20). The paper does not look for pre-failure motion. 'partial' warning = an automatic water-level alarm fired on a sudden 2.2 m rise after the river was blocked, i.e. post-failure detection only. lat/lon are those of the former Sedongpu glacier tongue, not the 6500 m source."))

RECS.append(dict(
    id="grandes_jorasses_2014", name="Grandes Jorasses, Whymper hanging glacier (serac)", country="Italy",
    lat=45.87, lon=6.99, failure_date="2014-09-23", outcome="catastrophic_failure",
    process_type="ice avalanche (cold hanging glacier break-off)",
    volume_m3=105000, volume_note="about 105 000 m3 in total, in two events on 23 and 29 Sept 2014; did not reach the valley",
    lithology="", cryosphere="glacier_ice", cryosphere_note="cold hanging glacier, rupture just above the ice/bedrock interface",
    sensors=["automatic total station with prisms on stakes (2 h interval)", "GPS"],
    precursor_observed="yes_before_event", precursor_first_date="2008 (critical crevasse, autumn); surveyed without interruption from 2010; acceleration fitted from 2014-08-12",
    precursor_duration_days=42,
    background_velocity_mm_yr=7300,
    peak_velocity_mm_day="", peak_velocity_date="",
    velocity_points=[
        {"date": "2014-08-16 to 2014-09-16", "v": 0.02, "unit": "m/day", "sensor": "total station, fitted constant velocity us of the stable part", "src": F16},
        {"date": "2014-08-29 to 2014-09-29", "v": 0.0299, "unit": "m/day", "sensor": "total station, fitted us, stake 13", "src": F16}],
    total_precursory_displacement_m="",
    trigger="none (internal damage accumulation in cold ice)",
    warning_issued="yes", warning_lead_time_days=7,
    evacuation="alert sent to authorities, endangered area closed one week before the event",
    false_alarms_before="none reported; more than 5 years of monitoring before the break-off",
    fatalities=0,
    radar_visibility="not discussed (ground survey only)", insar_detected_retrospectively="not_examined",
    sources=[{"doi": F16, "url": "https://tc.copernicus.org/articles/10/1191/2016/", "cite": "Faillettaz et al. 2016, The Cryosphere"}],
    _basis="fulltext | " + F16,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "background_velocity_mm_yr": "derived from fulltext (us = 0.02 m/day x 365) | " + F16,
                 "precursor_duration_days": "derived from fulltext (daily forecast analysis from 12 Aug to first break-off 23 Sept; true onset of acceleration not stated) | " + F16,
                 "fatalities": "fulltext (no damage) | " + F16},
    notes="Published fit: displacement s(t) = s0 + us*t - a*(tc - t)^theta, plus log-periodic oscillation. Fitted theta = -0.24 (stake 13) and -0.25 (stake 14) for 16 Aug-16 Sep, giving tc = 3 Oct 2014 (48.0 +/- 5.1 d); theta = -0.99 and -0.98 (stakes 13, 2) for 29/30 Aug-29 Sep, giving tc = 10 Oct 2014. So the power-law critical time overshot the real break-offs (23 and 29 Sept) by 4-17 days, and the exponent is unstable between windows. The forecast actually issued used a velocity threshold: break-off expected between 23 Sept (0.5 m/day) and 29 Sept (1 m/day), which matched. Lead time is stated three ways in the paper: 10 days (abstract), 2 weeks (introduction), closure 1 week before (section 5). Break-off velocities in earlier events were 0.5-1.2 m/day; the last stake-14 reading was 16 Sept, 8 days before the first break-off; stake 13 was followed to 29 Sept. No velocity at a date is printed in the text beyond the fit parameters (series are in figures)."))

RECS.append(dict(
    id="weisshorn_1973", name="Weisshorn east-face hanging glacier 1973", country="Switzerland",
    lat=46.10, lon=7.72, failure_date="1973", outcome="partial_failure",
    process_type="ice avalanche (cold hanging glacier break-off)",
    volume_m3=160000, volume_note="160 000 m3 fell, one third of the 500 000 m3 unstable mass detected in summer 1972; progressive disaggregation in many small failures",
    cryosphere="glacier_ice", cryosphere_note="cold hanging glacier (ice temperature below 0 C at the bed)",
    sensors=["theodolite", "photogrammetry", "extensometer across the top crevasse"],
    precursor_observed="yes_before_event", precursor_first_date="1972 (summer)",
    precursor_duration_days=306,
    peak_velocity_mm_day=1200, peak_velocity_date="1973, just before rupture",
    velocity_points=[
        {"date": "1973, just before break-off (day ~306 of monitoring)", "v": 120, "unit": "cm/day", "sensor": "extensometer (velocity difference stable/unstable part)", "src": F08}],
    trigger="none (internal)", warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="pre-satellite-radar era", insar_detected_retrospectively="not_examined",
    sources=[{"doi": F08, "url": "https://doi.org/10.3189/002214308786570845", "cite": "Faillettaz et al. 2008, Journal of Glaciology (reports Flotron 1977 and Roethlisberger 1981)"}],
    _basis="fulltext | " + F08,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "precursor_duration_days": "fulltext (break-off at day 306 of monitoring; theodolite series 266 days, stopped 37 days before, then extensometer) | " + F08},
    notes="First velocity-based forecast of a glacier break-off. Flotron (1977) fitted v(t) = v0 + a*(tc - t)^(m-1) with m < 1 and obtained tc = day 322, 16 days AFTER the observed break-off at day 306. The value of m for 1973 is not printed in the text read. Theodolite velocities in fig. 5 span roughly 5-20 cm/day (axis values, not stated in text). Exact calendar date of the break-off is not in the text read. Whether a warning or closure was issued in 1973 is not stated in this source."))

RECS.append(dict(
    id="weisshorn_2005", name="Weisshorn east-face hanging glacier 2005", country="Switzerland",
    lat=46.10, lon=7.72, failure_date="2005-03-31", outcome="catastrophic_failure",
    process_type="ice avalanche (cold hanging glacier break-off)",
    volume_m3=520000, volume_note="120 000 m3 on 24 Mar 2005 plus 400 000 m3 on 31 Mar 2005; unstable mass had been estimated at 500 000 m3",
    cryosphere="glacier_ice", cryosphere_note="cold hanging glacier",
    sensors=["automatic total station with 7 reflectors (2 h interval)", "geophone (icequakes)", "automatic camera (daily photos)", "aerial photographs"],
    precursor_observed="yes_before_event", precursor_first_date="2000 (aerial photos show onset about 5 yr before); instruments from 2005-02-25",
    precursor_duration_days=34,
    background_velocity_mm_yr=36500,
    velocity_points=[
        {"date": "2005-02-25 to 2005-03", "v": 0.1, "unit": "m/day", "sensor": "total station, assumed steady motion us in the fit", "src": F08}],
    trigger="none (internal)", warning_issued="", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="not discussed (ground survey only)", insar_detected_retrospectively="not_examined",
    sources=[{"doi": F08, "url": "https://doi.org/10.3189/002214308786570845", "cite": "Faillettaz et al. 2008, Journal of Glaciology"}],
    _basis="fulltext | " + F08,
    field_basis={"lat": "recalled", "lon": "recalled",
                 "background_velocity_mm_yr": "derived from fulltext (us = 0.1 m/day x 365; an assumed fit constant, not a long-term creep rate) | " + F08,
                 "precursor_duration_days": "fulltext (33.5 days of instrumental monitoring before the main break-off; 26.5 before the first) | " + F08},
    notes="Published fit: s(t) = s0 + us*t - a*(tc - t)^m * [1 + C sin(2 pi ln(tc - t)/ln(lambda) + D)], us = 0.1 m/day, lambda = 1.93. Table 1: m = -0.30, -0.27, -0.24 with tc = 40.55, 42.79, 44.37 days (points 103, 104, 105). Table 2 (free fit): m = -0.193, -0.34, -0.59, -0.049 with tc = 39.78, 41.17, 41.59, 31.04 days. Real break-offs were at day 26.5 and 33.5, so tc overshoots by 6-18 days. No total-station data exist for the last week (bad weather); the seismic recorder failed after the first break-off. Icequake counts rose sharply 2-3 days before the first break-off. Smoothed stake velocities in fig. 12 range to about 0.6 m/day (axis, not stated in text). The system was installed to alert Randa; what closure or evacuation followed is not stated in the text read, so warning fields are left empty."))

RECS.append(dict(
    id="planpincieux_2014_2018", name="Planpincieux glacier, lower right lobe", country="Italy",
    lat=45.85, lon=6.97, failure_date="", outcome="no_failure_still_creeping",
    process_type="ice avalanche (temperate/polythermal glacier lobe, repeated break-offs)",
    volume_m3=55000, volume_note="largest single break-off seen 2014-2018 about 55 000 m3; 14 events above 10 000 m3 and more than 350 above 100 m3. This is NOT the volume of the whole unstable lobe (not given in this source).",
    cryosphere="glacier_ice", cryosphere_note="polythermal glacier, studied lobe is temperate; 2500-3500 m a.s.l.",
    sensors=["time-lapse camera with image cross-correlation (since Sept 2013)", "terrestrial radar interferometry (campaigns)", "robotised total station", "helicopter LiDAR", "GPR"],
    precursor_observed="yes_before_event", precursor_first_date="2011 (large crevasse opened)",
    peak_velocity_mm_day=1130, peak_velocity_date="2017",
    velocity_points=[
        {"date": "2014-2018 (annual maxima, range)", "v": 50, "unit": "cm/day", "sensor": "time-lapse image cross-correlation", "src": GIO20},
        {"date": "2014-2018 (annual maxima, range)", "v": 113, "unit": "cm/day", "sensor": "time-lapse image cross-correlation", "src": GIO20},
        {"date": "threshold for start of a speed-up phase", "v": 30, "unit": "cm/day", "sensor": "time-lapse image cross-correlation", "src": GIO20}],
    trigger="speed-up phases in the second half of the melt season (meltwater); some cut short by cooling and snowfall",
    warning_issued="yes",
    evacuation="Sept 2019: Val Ferret road closed and some buildings evacuated; Aug 2020: red zone evacuated, about 75 people, valley roads closed, 72 h high alert",
    false_alarms_before="at least 2 alerts with closures: 24-25 Sep 2019 (about 250 000 m3 said to be at risk) and 5-8 Aug 2020 (about 500 000 m3); the search results do not report the feared large collapse after either",
    fatalities=0,
    radar_visibility="ground-based radar used; satellite radar not discussed", insar_detected_retrospectively="not_examined",
    sources=[{"doi": GIO20, "url": "https://doi.org/10.1017/jog.2019.99", "cite": "Giordan et al. 2020, Journal of Glaciology"}],
    _basis="fulltext | " + GIO20,
    field_basis={"lat": "recalled", "lon": "recalled", "peak_velocity_date": "fulltext (maxima rose 2014-2017, fell in 2018; exact year of 113 cm/day is in Table 4, taken as 2017) | " + GIO20,
                 "warning_issued": "secondary (news, web-search summary: euronews 25 Sep 2019 and 6 Aug 2020, phys.org Aug 2020; not in the paper)",
                 "evacuation": "secondary (news, web-search summary) | https://www.euronews.com/2020/08/06/alps-glacier-collapse-fear-courmayeur-evacuated-as-huge-chunk-of-ice-threatens-to-break-aw",
                 "false_alarms_before": "secondary (news, web-search summary; outcome 'no collapse' not confirmed by a source this session)",
                 "fatalities": "recalled"},
    notes="NEGATIVE CLASS: repeated strong accelerations without a catastrophic collapse of the lobe. Each year has 2-3 sharp speed-ups ending in a slab break-off and then deceleration. Empirical activation thresholds: velocity >= 30 cm/day and 5-day mean acceleration >= 3 cm/day^2. Peak velocity correlates with break-off volume (acceleration does not). Active phases were fitted with Flotron's power law (their Eq. 3, Table 6); exponents not extracted here. The 2019 and 2020 alerts come from news items seen only as search summaries; they give volumes at risk but no velocities, and none reports what happened afterwards (from memory, no large collapse followed either alert; not verified)."))

_am_common = dict(
    name="Amney Machen (A'nye Maqen) glacier collapse", country="China (Qinghai)",
    lat=34.822, lon=99.44, outcome="catastrophic_failure",
    process_type="glacier detachment (collapse of a surging glacier loaded by rock/ice from a rock-slope instability)",
    cryosphere="both", cryosphere_note="surging valley glacier under a failing rock wall with hanging glaciers",
    sensors=["optical satellite imagery (Landsat, Sentinel-2, QuickBird)", "DEM differencing (SRTM vs HMA DEM)"],
    precursor_observed="yes_retrospective_only", velocity_points=[],
    warning_issued="no", evacuation="", false_alarms_before="", fatalities="",
    radar_visibility="", insar_detected_retrospectively="not_examined",
    sources=[{"doi": PAUL19, "url": "https://doi.org/10.3390/rs11060708", "cite": "Paul 2019, Remote Sensing"}],
    _basis="fulltext | " + PAUL19)
RECS.append(dict(_am_common, id="amney_machen_2004", failure_date="2004-02",
    volume_m3=36e6, volume_note="36e6 m3 per Chinese authorities (information board); Paul's own rough figure from deposit area and an assumed 10 m thickness is 20-25e6 m3",
    precursor_first_date="2003 (surge 2003/04)", trigger="surge likely triggered by rock/ice load from the slope instability",
    field_basis={"warning_issued": "fulltext (events were undocumented in the literature; no warning described) | " + PAUL19,
                 "failure_date": "fulltext (between Landsat scenes of 26 Jan and 11 Feb 2004) | " + PAUL19},
    notes="Collapse falls between Landsat images of 26 January and 11 February 2004. A surge preceded it; the same glacier surged 1987-1995 without collapsing (a built-in negative case). No velocities are given in the paper."))
RECS.append(dict(_am_common, id="amney_machen_2007", failure_date="2007-10",
    volume_m3="", volume_note="not quantified; smaller than Aru/Kolka",
    precursor_first_date="2007 (surge)", trigger="surge likely triggered by growing rock/ice load",
    field_basis={"warning_issued": "fulltext (no warning described) | " + PAUL19,
                 "failure_date": "fulltext (about 3 months before the QuickBird image of 13 Jan 2008) | " + PAUL19},
    notes="Date known only as about three months before 13 January 2008. Second collapse three years after the first; the failed mass was probably a loose ice/rock mixture. No velocities."))
RECS.append(dict(_am_common, id="amney_machen_2016", failure_date="2016-10",
    volume_m3="", volume_note="not quantified in the text read",
    precursor_first_date="2016-07 (glacier seen surging on 30 Jul 2016)", precursor_duration_days=70,
    trigger="surge likely triggered by material from the rock-slope instability",
    field_basis={"warning_issued": "fulltext (no warning described) | " + PAUL19,
                 "failure_date": "fulltext (between Sentinel-2 scenes of 28 Sep and 18 Oct 2016) | " + PAUL19,
                 "precursor_duration_days": "derived from fulltext (30 Jul 2016, first image showing the surge, to about 8 Oct 2016; lower bound) | " + PAUL19},
    notes="Sentinel-2 shows the glacier surging on 30 July 2016, at maximum extent shortly after 28 September, collapsed by 18 October 2016. A country road / pilgrim path was destroyed. No velocities; the surge is the only precursor and was recognised afterwards."))

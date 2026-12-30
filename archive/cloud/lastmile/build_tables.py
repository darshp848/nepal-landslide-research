"""Writes lastmile_places.csv and lastmile_studies.csv. Every value was read from the source named beside it.
Kinds: measured (by others), press (reported in the press), official, computed (earlier packets of this project), assumed."""
import csv, json, pathlib
OUT = pathlib.Path(__file__).resolve().parent if "__file__" in globals() else pathlib.Path(".")

P_HEAD = ["place", "district", "flood_arrival_min_after_0837", "arrival_source", "arrival_kind",
          "first_official_message_min", "minutes_left_after_message", "first_local_warning", "local_warning_source",
          "people_below_30m_computed", "dead_or_missing", "count_source_and_date", "what_the_count_means", "count_kind", "step", "why"]
SMS = "38-39 (SMS 09:15-09:16, NDRRMA SitRep 19); a second message 09:35"
P = [
 ["Rasuwagadhi border and dry port", "Rasuwa", "6-9 (UNU, PDNA: 7-8; camera at Gyirong 7.7)", "UNU brief; PDNA p.4; project event file", "official/measured", SMS, "none: water came about 30 min earlier", "none found", "ICIMOD; PDNA p.4", 242,
  "466 foreigners missing in Rasuwa (27 Aug); 623 foreigners declared dead (3 Dec)", "NDRRMA via BBC Nepali 27 Aug; NDRRMA 3 Dec", "where missing (district only); most were pilgrims and tourists at the border", "official via press", "a or b", "Even a 1-minute alarm leaves 5-8 minutes"],
 ["Timure", "Rasuwa", "8-16", "project event file; NDRRMA: gauge below lost before 08:50", "computed/official", SMS, "none", "none found", "PDNA p.4", 548,
  "part of Gosaikunda 493 and Aamachhodingmo 180 residents", "District office Rasuwa, 6 Dec (Radio Nepal, Kantipur)", "home municipality, not place swept away", "official via press", "a or b", "Water before any message"],
 ["Syabrubesi", "Rasuwa", "13-23 (last gauge signal 08:40, silent 08:50)", "project event file; NDRRMA RDNA map", "computed/official", SMS, "none", "none found; people on the ridge saw it at about 09:00", "NIMJN 3 Sep", 456,
  "part of Gosaikunda 493; local officials said at least 500 for the village", "District office 6 Dec; Guardian early Sep", "home municipality; local estimate", "official via press; press", "a or b", "Water before any message"],
 ["Mailung, Hakubesi and Upper Trishuli works", "Rasuwa", "22 at Upper Trishuli-1 (08:59); range used 20-35", "engineer on site, press report quoted by SANDRP", "press", SMS, "none", "none found at the works; about 40 seconds from sight to safety for those who ran", "SANDRP compilation", "",
  "workers: Upper Trishuli-1 322-576, 3B 122, 3A 42-43, Rasuwagadhi HPP 44; residents: part of Uttargaya 666", "Clickmandu 20 Sep; press 27 Aug-20 Sep; district office 6 Dec", "missing by employer; overlaps with residents and foreigners, do not add", "press", "b (some a)", "A 1-minute alarm would have left about 20 minutes"],
 ["Khalde, Satbise and Laharepauwa (Uttargaya)", "Rasuwa", "about 35-45", "between Upper Trishuli-1 (22) and Betrawati gauge (43)", "assumed from neighbours", SMS, "0-7", "resident ran house to house less than 10 min before the water; five municipal staff lost while warning by loudspeaker", "Khabarhub 21 Sep; Kathmandu Post 29 Aug", "",
  "315 missing from Khalde alone; Uttargaya 666 residents in all", "Himal Press (RSS) Sep; district office 6 Dec", "home settlement; home municipality", "press; official via press", "b, some c or d", "Message and water almost together; local word came minutes before"],
 ["Betrawati and Bidur-10, Kispang", "Nuwakot/Rasuwa", "43 or just after (gauge silent after 09:20); Guardian says by 08:50; UNU says about 2 h", "NDRRMA SitRep 19; Guardian; UNU brief", "official; press", SMS, "0-10 (80 if UNU is right)", "calls from Timure; police loudspeaker; pupils told by a teacher", "Khabarhub 21 Sep; NIMJN 3 Sep", 2011,
  "239 (Bidur-10), 121 (Kispang), 136 (Kalika), at least 250 (town, press)", "Sourya 8 Sep; INSEC 21 Sep; district office 6 Dec; Guardian early Sep", "home ward or municipality; the press figure may overlap", "press; official via press", "b, c and d mixed", "Some were warned, underestimated it and stayed or went to look"],
 ["Trishuli Bazaar, Dhunge and Bidur", "Nuwakot", "43-77 (school about 43; SMS and flood together 77)", "Nepali Times; Mongabay", "press", SMS, "5-40", "police loudspeakers; ward chair by loudspeaker; calls to head teacher about 09:10", "BBC Nepali 26 Aug; Khabarhub; Nepali Times", 1823,
  "Bidur 573 residents (includes Bidur-10); Nuwakot residents 657-813", "INSEC 21 Sep; NDRRMA SitRep 20", "home municipality", "press; official", "b, c and d mixed", "Lower bazaar left at once, upper bazaar had not yet moved (ward chair, BBC)"],
 ["Tribhuvan Trishuli school", "Nuwakot", "about 43", "Nepali Times", "press", SMS, "about 5", "four phone calls about 09:10", "Nepali Times; LIRNEasia", "", "none reported; about 900-1,643 pupils moved", "Nepali Times; LIRNEasia", "counter-example", "press", "saved", "A call from a known person upstream, a person in charge, a short walk"],
 ["Devighat", "Nuwakot", "83-93", "project event file", "computed", SMS, "about 45-55", "not found", "", 1233, "no separate count", "", "", "", "e", "No published count"],
 ["Galchhi and Malekhu", "Dhading", "103-113; Malekhu 169-193 (11:26-11:50)", "project event file; NDRRMA SitRep 19", "computed/official", SMS + "; 10:28; 11:50", "65-155", "loudspeakers", "Mongabay", 665, "no missing residents listed; 72 bodies found", "NDRRMA SitRep 20 (21 Sep)", "where found, not where swept away", "official", "few lost", "Over an hour; almost no residents on the missing list"],
 ["Mugling, Devghat and the plain", "Chitwan, Tanahun, Gorkha, Nawalparasi", "Mugling before 263; Devghat 353-403", "NDRRMA SitRep 19", "official", SMS, "225-365", "loudspeakers", "Mongabay", 130, "938 bodies found; no missing residents listed", "NDRRMA SitRep 20 (21 Sep)", "where found: Chitwan 367, Nawalparasi East 232, West 222, Gorkha 79, Tanahun 38", "official", "few lost", "Bodies were carried here from upstream"],
 ["Naukunda", "Rasuwa", "not on the main river", "", "", SMS, "", "", "", "", "63 residents", "District office 6 Dec", "home municipality; were elsewhere", "official via press", "e", "Place unknown"],
 ["People from other districts", "48 districts", "", "", "", SMS, "", "", "", "", "about 960-1,110 of the declared dead; Sept list: 1,836 reported in Rasuwa, 1,051 in Nuwakot", "computed from NDRRMA 3 Dec and district office 6 Dec; SitRep 20", "place only by reporting district; list had duplicates", "computed; official", "a or b likely, not proven", "Drivers, traders, workers and officials, mostly at the border and the works"],
]
S_HEAD = ["study", "year", "doi", "doi_leads_to_named_paper", "place", "hazard", "what_was_measured", "value", "kind", "how_much_read", "used_in_model_as"]
S = [
 ["Budimir et al.", 2020, "10.5194/gc-3-49-2020", "Nepal", "flood", "ever saw an SMS warning; found it very hard to understand; very likely / very unlikely to act; prefer in-person warning", "33 %; 40 % (n=46); 21 % / 46 %; 61 %", "in part (results on SMS)", "SMS reach and acting"],
 ["Bajracharya et al.", 2021, "10.3390/su13063577", "Nepal, Ratu", "flood", "homes told before the flood, before and one year after a community system; homes that evacuated; homes calling siren / SMS effective", "5 to 54.4 % (n=180); 42 to 56 %; 85 % / 57 %", "in part (results)", "phone tree reach"],
 ["Smith et al.", 2017, "10.5194/nhess-17-423-2017", "Nepal, Karnali", "flood", "warning time given by gauge readers phoning downstream", "2-3 h", "in part", "context"],
 ["Shrestha et al.", 2021, "10.1016/j.ijdrr.2021.102118", "Nepal", "flood", "review of last-mile gaps", "no number used", "title and abstract", "context"],
 ["Bhandari et al.", 2026, "10.3389/feart.2026.1744196", "Nepal", "several", "scoping review of risk communication", "no number used", "title and abstract", "context"],
 ["Mondal et al.", 2021, "10.2478/quageo-2021-0025", "Bangladesh", "flood", "homes that got a warning; homes that evacuated", "82 %; 40 % (n=377)", "abstract", "acting on SMS"],
 ["Wu et al.", 2026, "10.59297/88b3z432", "China, Liulimiao", "mountain flash flood", "left within 15 min; still there after 120 min", "42.6 %; 20.8 % (n=197)", "abstract", "getting ready"],
 ["Thieken et al.", 2023, "10.5194/nhess-23-973-2023", "Germany 2021", "flash flood", "got no warning; warned but did not expect severe flood; warned but did not know what to do", "29-35 %; 85 %; 46 % (n=1,315)", "in part (abstract, results)", "wording; evidence against"],
 ["Silva et al.", 2025, "10.5194/nhess-25-1501-2025", "Germany, Ahr", "flash flood", "warned at all; warned with evacuation advice; left or rescued; modelled cut in deaths with better spread", "57 %; 17.5 %; 34 %; up to 80 %", "in part (methods, results)", "evidence against"],
 ["Kreibich et al.", 2021, "10.1175/BAMS-D-20-0262.1", "Germany", "flood", "a warning cut losses only where people knew what to do", "contents loss ratio -4 points (n=4,468; money, not lives)", "in part (results)", "wording, direction only"],
 ["Bopp et al.", 2024, "10.1016/j.compenvurbsys.2023.102055", "France, Cannes", "tsunami drill", "phones in the zone that got a cell broadcast; message understood", "58.2 % (survey), 65.6 % (city staff); 81.2 %", "in part (results)", "cell broadcast reach"],
 ["Bopp et al.", 2020, "10.1016/j.ijdrr.2020.101909", "France", "any", "people reachable by cell broadcast or location SMS", "94 %", "abstract and excerpts", "cell broadcast reach"],
 ["McBride et al.", 2023, "10.1016/j.ssci.2022.105898", "United States", "earthquake alert test", "median delay of a cell broadcast alert", "6-13 s", "in part (results)", "cell broadcast delay"],
 ["Medina Morales et al.", 2025, "10.1016/j.ijdrr.2025.105794", "Spain, Gran Canaria", "drill", "median time to react to a cell broadcast; reacted within 10 min", "1 min 12 s; over 70 % (about 6 % answered)", "abstract", "getting ready, low end"],
 ["Makinoshima et al.", 2025, "10.1038/s43247-025-02819-8", "Japan, Noto 2024", "tsunami", "time to leave after the quake", "2-6 min", "in part (results)", "getting ready"],
 ["Makinoshima and Imamura", 2024, "10.1016/j.ijdrr.2024.104673", "Japan, Tohoku 2011", "tsunami", "departure times differ strongly between areas; over 20,000 trips", "14-34 min, as quoted in the Noto paper", "abstract", "getting ready, slow end"],
 ["Nakaya et al.", 2018, "10.1016/j.ijdrr.2018.02.037", "Japan 2011", "tsunami", "odds of evacuating if drilled; share that evacuated", "odds ratio 1.99 (95 % CI 1.53-2.61); 67 % (n=2,314)", "abstract", "drills"],
 ["Gregg et al.", 2006, "10.1007/s11069-006-0005-y", "Hawaii", "tsunami", "understood what the siren means, after 25 years of monthly tests", "13 %", "abstract", "sirens"],
 ["Naylor et al.", 2018, "10.1016/j.ijdrr.2018.05.022", "Japan 2011, older people", "tsunami", "got a warning; of those, acted", "81 %; 84 %", "abstract", "context"],
 ["Wang et al.", 2022, "10.1177/87552930221105104", "Indonesia, Palu 2018", "tsunami", "informal warnings from peers partly made up for missed natural signs", "n=488; no share used", "abstract", "phone tree, direction only"],
 ["Lim et al.", 2019, "10.1175/WCAS-D-18-0080.1", "United States", "tornado", "effect of false alarms on response", "fear of complacency 'may be overblown' (n=4,162)", "abstract", "not in model"],
 ["Watanabe et al.", 2026, "10.1007/s44394-026-00029-0", "Japan, Kyushu", "flood", "believed false-alarm rate lowers evacuation; true rate does not predict belief", "negative, size not taken (n=997)", "abstract", "not in model"],
 ["DeKay and McClelland", 1993, "10.1111/j.1539-6924.1993.tb01069.x", "many", "dam failure, flash flood", "deaths fall with warning time and rise with force", "no number used", "abstract", "context"],
 ["Uddin et al. (UNU-INWEH brief)", 2026, "10.53328/INB26KAU001", "Nepal 2026", "this flood", "event timing and damage", "see places table", "in full", "context"],
 ["National Planning Commission, PDNA", 2026, "", "Nepal 2026", "this flood", "surveyed homes that got any warning; warned Rasuwa homes with under 15 min", "54.2 %; 79 %", "in part (pages on event, warning, risk); no DOI, public PDF on npc.gov.np", "SMS reach, check"],
]
if __name__ == "__main__":
    chk = json.load(open(OUT / "doi_check.json"))
    with open(OUT / "lastmile_places.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(P_HEAD); [w.writerow(r) for r in P]; assert all(len(r) == len(P_HEAD) for r in P)
    with open(OUT / "lastmile_studies.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(S_HEAD)
        for a, y, d, pl, hz, m, v, rd, use in S:
            hit = chk.get(d, {})
            w.writerow([a, y, d, ("yes: " + hit["title"].replace("\xa0", " ")) if "title" in hit else "no DOI", pl, hz, m, v, "measured by others", rd, use])
    print(len(P), "places;", len(S), "studies;", sum("title" in chk.get(r[2], {}) for r in S), "DOIs confirmed at Crossref")

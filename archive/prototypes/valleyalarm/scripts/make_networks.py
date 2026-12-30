"""Write the network files. Real stations: coordinates and scales from the EarthScope FDSN station service, 24 Dec 2026."""
import json
import pathlib

D = pathlib.Path(__file__).parents[1] / "valleyalarm" / "data"
ZONES = [dict(code="TRISHULI", name="Lende - Bhote Koshi - Trishuli valley", lat=28.29, lon=85.53),
         dict(code="BUDHI", name="Syar - Budhi Gandaki valley", lat=28.53, lon=84.94)]
KKN = dict(code="NK.KKN..BHZ", lat=27.8, lon=85.279, scale=6.36672e8)
EVN = dict(code="IO.EVN..BHZ", lat=27.958651, lon=86.811653, scale=1.81222e9)
LSA = dict(code="IC.LSA.00.BHZ", lat=29.70325, lon=91.12762, scale=3.32861e9)
VALLEY = [dict(code="VT1", zone="TRISHULI", km=9.0, kind="geophone"), dict(code="VT2", zone="TRISHULI", km=15.0, kind="geophone"),
          dict(code="VT3", zone="TRISHULI", km=22.0, kind="stage"), dict(code="VB1", zone="BUDHI", km=8.0, kind="geophone"),
          dict(code="VB2", zone="BUDHI", km=15.0, kind="geophone"),
          # sites that only say "I am here": a phone tower, a hydropower intake, a gauge station
          dict(code="ST1", zone="TRISHULI", km=12.0, kind="heartbeat", interval_s=60), dict(code="ST2", zone="TRISHULI", km=22.0, kind="heartbeat", interval_s=60),
          dict(code="ST3", zone="TRISHULI", km=35.0, kind="heartbeat", interval_s=60), dict(code="SB1", zone="BUDHI", km=20.0, kind="heartbeat", interval_s=60)]
HYP = [("H1", 28.21, 83.98), ("H2", 28.00, 84.62), ("H3", 28.11, 85.30), ("H4", 27.80, 85.28), ("H5", 27.70, 86.20),
       ("H6", 27.96, 86.81), ("H7", 28.65, 84.10), ("H8", 27.45, 85.05)]
XF = [("H0040", 27.0665, 84.9373, 7.91683e8), ("H0260", 27.6733, 85.0928, 7.91683e8), ("H0380", 27.995, 85.2069, 7.8724e8), ("H0480", 28.2708, 85.3793, 7.8724e8),
      ("H0520", 28.4085, 85.3129, 7.86432e8), ("H0600", 28.7113, 85.2803, 7.86432e8), ("H0660", 28.9169, 85.4189, 7.86432e8), ("H0730", 29.1721, 85.3646, 7.86432e8)]
XQ = [("NA010", 27.8366, 85.1509, 9.46612e8), ("NA080", 28.271, 85.3793, 9.46612e8), ("NA100", 27.9277, 85.5546, 9.46612e8), ("NA130", 27.8776, 85.8915, 9.46629e8),
      ("NA150", 28.0016, 84.623, 7.47785e8), ("NA360", 27.2719, 85.6978, 9.46612e8), ("NA390", 27.4321, 84.3927, 9.46629e8), ("NA400", 27.2828, 84.9888, 5.0925e8)]
nets = {
    "hiclimb2003": dict(name="hiclimb2003", real=True, centre=[28.2, 85.4], region_km=200, zones=ZONES,
                        stations=[dict(code=f"XF.{c}.01.BHZ", lat=a, lon=b, scale=g) for c, a, b, g in XF],
                        note="Eight of about 60 stations of the Hi-CLIMB experiment, 2002-2005, now closed (network XF, doi:10.7914/SN/XF_2002). "
                             "A north-south line through the Trishuli source valley. Chosen by spacing alone, before any waveform was seen."),
    "namaste2015": dict(name="namaste2015", real=True, centre=[28.2, 85.4], region_km=200, zones=ZONES,
                        stations=[dict(code=f"XQ.{c}..HHZ", lat=a, lon=b, scale=g) for c, a, b, g in XQ],
                        note="Eight of about 30 stations of the rapid-response network after the 2015 Gorkha earthquake (NAMASTE), 2015-2016, now closed (network XQ). "
                             "All but one lie south of the high range. Chosen by spacing alone, before any waveform was seen. Scales are those of July and August 2015."),
    "nepal_open": dict(name="nepal_open", real=True, centre=[28.2, 85.6], region_km=200, stations=[KKN, EVN], zones=ZONES, min_stations=2,
                       note="The two broadband stations near the event whose data are openly archived. Whether they stream openly in real time was not checked."),
    "hypothetical8": dict(name="hypothetical8", real=False, centre=[28.2, 85.3], region_km=200,
                          stations=[dict(code=f"XX.{c}..BHZ", lat=a, lon=b) for c, a, b in HYP], zones=ZONES, valley_sensors=VALLEY,
                          note="INVENTED. Eight quiet broadband stations about 60 km apart and nine valley sites. None of these sensors exists; H4 and H6 sit where KKN and EVN are."),
}
for k, v in nets.items():
    (D / f"network_{k}.json").write_text(json.dumps(v, indent=1) + "\n")

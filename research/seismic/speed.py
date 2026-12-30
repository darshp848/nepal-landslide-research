import time, sys
from obspy import UTCDateTime as T
from obspy.clients.fdsn import Client
t0, t1 = T("2026-08-26T02:50"), T("2026-08-26T03:00")
for c, n, s, l, ch in [("IRIS", "IC", "LSA", "00", "BHZ"), ("IRIS", "21", "UT60", "00", "HHZ"), ("IRIS", "21", "UT55", "00", "HHZ"),
                       ("IRIS", "IO", "EVN", "--", "HHZ"), ("IRIS", "NK", "KKN", "--", "BHZ"), ("IRIS", "K5", "WANG", "--", "HHZ"),
                       ("IRIS", "IN", "SHL", "--", "HHZ"), ("IRIS", "BI", "DHAK", "*", "SHZ"),
                       ("RASPISHAKE", "AM", "R9445", "00", "EHZ"), ("RASPISHAKE", "AM", "R3C0B", "00", "EHZ"),
                       ("RASPISHAKE", "AM", "R6F10", "00", "EHZ")]:
    a = time.time()
    try:
        cl = Client(c, timeout=20, _discover_services=False)
        st = cl.get_waveforms(n, s, l, ch, t0, t1)
        msg = str(st[0])
    except Exception as e:
        msg = "ERR " + str(e).replace("\n", " ")[:100]
    print(n, s, round(time.time() - a, 1), msg, flush=True)
print(Client("RASPISHAKE").base_url)

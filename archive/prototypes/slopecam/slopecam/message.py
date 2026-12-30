"""The short message. 28 bytes for the radio, in the frame of sensornode/docs/message.md (pull request 1) with a new type 6,
and one text line of about 45 characters (never more than 60) for a satellite text service. Type 6 is unknown to older readers, which drop it."""
import struct

STATES = ("CANNOT_SEE", "LEARNING", "STILL", "MOVED")
SHORT = {"CANNOT_SEE": "BLIND", "LEARNING": "LEARN", "STILL": "STILL", "MOVED": "MOVED"}
TYPE_SLOPE, VERSION = 6, 1
M64 = (1 << 64) - 1


def siphash24(key, data):
    def rotl(x, n):
        return ((x << n) | (x >> (64 - n))) & M64
    k0, k1 = struct.unpack("<QQ", key)
    v = [k0 ^ 0x736F6D6570736575, k1 ^ 0x646F72616E646F6D, k0 ^ 0x6C7967656E657261, k1 ^ 0x7465646279746573]

    def rnd(n):
        for _ in range(n):
            v[0] = (v[0] + v[1]) & M64; v[1] = rotl(v[1], 13) ^ v[0]; v[0] = rotl(v[0], 32)
            v[2] = (v[2] + v[3]) & M64; v[3] = rotl(v[3], 16) ^ v[2]
            v[0] = (v[0] + v[3]) & M64; v[3] = rotl(v[3], 21) ^ v[0]
            v[2] = (v[2] + v[1]) & M64; v[1] = rotl(v[1], 17) ^ v[2]; v[2] = rotl(v[2], 32)
    pad = data + b"\0" * (7 - len(data) % 8) + bytes([len(data) & 255])
    for i in range(0, len(pad), 8):
        m = struct.unpack_from("<Q", pad, i)[0]
        v[3] ^= m; rnd(2); v[0] ^= m
    v[2] ^= 0xFF
    rnd(4)
    return v[0] ^ v[1] ^ v[2] ^ v[3]


def fields(rep):
    """The numbers that go out, from a tracker report. Distances in millimetres, right and down in the picture."""
    z = rep["zone"]
    seen = rep["state"] in ("STILL", "MOVED") and z >= 0
    lim = lambda v, a, b: int(min(max(round(float(v)), a), b))
    e = rep["err_cm"][z] if seen else float("nan")
    return dict(state=rep["state"], zone=z if seen else 63, clear=lim(100 * rep["clear"], 0, 100), pictures=lim(rep["n"], 0, 255),
                right_mm=lim(10 * rep["move_cm"][z][0], -32767, 32767) if seen else 0, down_mm=lim(10 * rep["move_cm"][z][1], -32767, 32767) if seen else 0,
                error_mm=lim(10 * e, 0, 254) if e == e else 255, total_cm=lim((rep["total_cm"][z] ** 2).sum() ** 0.5, 0, 255) if seen else 0,
                zones_moved=len(rep["moved"]), zones_unseen=min(rep["unseen"], 255))


def encode(f, key, net, src, boot, seq, batt_mv=0, faults=0, age_min=0, hops=2):
    b = struct.pack("<BBBBHHB", VERSION << 4 | TYPE_SLOPE, net, src, hops, boot & 0xFFFF, seq & 0xFFFF, 0)
    b += struct.pack("<BBBhhBBHBBBB", STATES.index(f["state"]) << 6 | f["zone"] & 63, f["clear"], f["pictures"], f["right_mm"], f["down_mm"],
                     f["error_mm"], f["total_cm"], batt_mv, f["zones_moved"], faults, f["zones_unseen"], min(age_min // 10, 255))
    return b + struct.pack("<I", siphash24(key, b) & 0xFFFFFFFF)


def decode(b, key):
    if len(b) != 28 or b[0] != (VERSION << 4 | TYPE_SLOPE):
        raise ValueError("not a slope message")
    if struct.unpack("<I", b[24:])[0] != siphash24(key, b[:24]) & 0xFFFFFFFF:
        raise ValueError("wrong signature")
    _, net, src, hops, boot, seq, _ = struct.unpack("<BBBBHHB", b[:9])
    s, clear, n, r, d, e, tot, mv, zm, faults, zu, age = struct.unpack("<BBBhhBBHBBBB", b[9:24])
    if clear > 100:
        raise ValueError("bad value")
    return dict(net=net, src=src, boot=boot, seq=seq, state=STATES[s >> 6], zone=s & 63, clear=clear, pictures=n, right_mm=r, down_mm=d,
                error_mm=e, total_cm=tot, batt_mv=mv, zones_moved=zm, zones_unseen=zu, faults=faults, age_min=10 * age)


def text(f, site, when, faults=0):
    """when: MMDDHH in UTC. 'c1 122410 MOVED z5 R+12 D+49 E4 T6 S87 N9 U2': zone 5 moved 12 mm right and 49 mm down, give or take 4;
    6 cm since the start; 87 % of the picture seen; 9 pictures; 2 zones not recognised. F.. at the end: something is broken."""
    s = f"{site[:6]} {when} {SHORT[f['state']]}"
    if f["state"] in ("STILL", "MOVED"):
        c = lambda v: f"{max(min(v, 9999), -9999):+d}"
        s += f" z{f['zone']} R{c(f['right_mm'])} D{c(f['down_mm'])} E{f['error_mm']} T{f['total_cm']}"
    s += f" S{f['clear']} N{min(f['pictures'], 99)} U{f['zones_unseen']}" + (f" F{faults}" if faults else "")
    if len(s) > 60:
        # Keep the site, time, state and all values. Compact the tagged fields.
        prefix = f"{site[:6]} {when} {SHORT[f['state']]} "
        s = prefix + s[len(prefix):].replace(" ", "")
    return s

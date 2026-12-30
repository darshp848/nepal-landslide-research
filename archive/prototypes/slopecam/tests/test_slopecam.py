import json, os, sys
from datetime import datetime, timedelta, timezone

import cv2
import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts"), os.path.join(ROOT, "phonetest")]
from slopecam import message, station
from slopecam.match import Spectral, ncc_match, optical_match
from slopecam.sim import Picture, Scene, Weather, fractal, sun
from slopecam.tracker import Files, Layout, Tracker, camera_model

KEY = b"EXAMPLE-KEY-0000"


def texture(seed, h, w):
    return cv2.GaussianBlur(fractal(np.random.default_rng(seed), h, w, 1.0), (0, 0), 0.9) * 25 + 120


def moved(im, dx, dy):
    y, x = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
    return cv2.remap(im, x - np.float32(dx), y - np.float32(dy), cv2.INTER_LANCZOS4)


@pytest.mark.parametrize("dx,dy", [(0.5, -0.3), (1.25, 2.4), (0, 0)])
def test_every_matcher_finds_a_known_shift(dx, dy):
    a = texture(1, 96, 96); b = moved(a, dx, dy)
    a, b = a[16:80, 16:80], b[16:80, 16:80]
    for ori in (True, False):
        sp = Spectral(64, orientation=ori)
        d, v = sp.peak(np.conj(sp.spectra(a[None])) * sp.spectra(b[None]), 5)
        assert np.abs(d[0] - (dx, dy)).max() < 0.08 and v[0] > 0.6
    assert np.abs(np.array(ncc_match(a, b, 5)[:2]) - (dx, dy)).max() < 0.1
    e, ok = optical_match(a.astype(np.uint8), b.astype(np.uint8), np.float32([[[32, 32]]]))
    assert ok[0] and np.abs(e[0] - 32 - (dx, dy)).max() < 0.1


def test_camera_model_ignores_points_that_moved():
    r = np.random.default_rng(0)
    xy = r.uniform(0, 3000, (80, 2)); L = r.uniform(2800, 3200, 80)
    x, y = ((xy - 1500) / 1500).T
    d = np.c_[3 + .2 * x - .1 * y, -2 + .2 * y + .1 * x + 1.5 * (L - np.median(L)) / np.median(L)]
    d[:12] += 1.0
    fit, _, _ = camera_model(xy, L, d, np.ones(80), (3000, 3000), 0.05)
    assert np.abs((d - fit(xy, L))[12:]).max() < 0.03


def test_message_signature_matches_the_example_of_the_sensor_unit():
    b = bytes.fromhex("1201020207002c010641b900d2041f00f9ff5f021200ffff")
    assert message.siphash24(KEY, b).to_bytes(8, "little")[:4].hex() == "228f2b98"


def test_message_round_trip_and_damage():
    f = dict(state="MOVED", zone=5, clear=87, pictures=9, right_mm=-12, down_mm=49, error_mm=4, zones_moved=2, total_cm=6, zones_unseen=2)
    b = message.encode(f, KEY, 1, 9, 3, 77, 3710)
    assert len(b) == 28
    g = message.decode(b, KEY)
    assert all(g[k] == v for k, v in f.items()) and g["batt_mv"] == 3710
    for i in range(28):
        with pytest.raises(ValueError):
            message.decode(b[:i] + bytes([b[i] ^ 4]) + b[i + 1:], KEY)
    assert len(message.text(f, "c1", "122410", 255)) <= 60


def test_sun_is_in_the_south_at_noon():
    s = sun(12, 170, 180)                                    # camera looks south, so the noon sun is not towards the camera
    assert s[2] < 0 and s[1] > 0.95 and abs(np.linalg.norm(s) - 1) < 1e-6
    assert sun(8, 170, 0)[0] > 0                             # looking north, the morning sun is on the right


def test_drawn_shift_is_the_true_shift():
    """The made-up camera must draw the shift it claims. The second picture needs other camera noise: the same noise pulls
    towards zero. The plain matcher is not used here, it pulls towards whole pixels by up to 0.09 px."""
    sc = Scene(77, 3000, hetero=0.0)
    w = dict(Weather(77, 1, True).rows[5], grad=0.0, cn2=1e-17, pan=[0, 0], roll=0.0, temp=0.0, haze=0.0)
    p = Picture(sc, w, frames=1); p.fr[0]["pan"] = np.zeros(2)
    q = Picture(sc, dict(w, seed=w["seed"] + 1), disp=(0.3, 0.6), frames=1); q.fr[0]["pan"] = np.zeros(2)
    x, y = int(sc.blk["x"]) - 40, int(sc.blk["y"]) - 40
    at = [(x + i, y + j) for i in range(-240, 241, 80) for j in (-160, -80, 0, 80, 160)]
    sp = Spectral(80)
    A, B = (sp.spectra([z.crop(0, i, j, 80) * 1.0 for i, j in at]) for z in (p, q))
    assert np.abs(np.median(sp.peak(np.conj(A) * B, 5)[0], 0) - (0.3, 0.6)).max() < 0.03
    f = p.whole()                                            # pieces and whole picture agree up to noise and JPEG
    assert abs(f[y:y + 80, x:x + 80].astype(float) - p.crop(0, x, y, 80)).mean() < 4


def site(tmp_path):
    c = dict(name="t1", net=1, unit=9, size=[1200, 900], pixel_um=1.55, lens_mm=50, patch_step_px=80,
             zones=[dict(box=[450, 300, 850, 640], distance_m=3000)],
             still_rock=[dict(box=[40, 40, 360, 860], distance_m=3000), dict(box=[920, 40, 1160, 860], distance_m=3000)])
    return c


def test_station_days_shift_fog_powercut_and_empty_folder(tmp_path):
    c, base = site(tmp_path), texture(5, 900, 1200)
    t0, states, r = datetime(2026, 1, 1, 6, tzinfo=timezone.utc), {}, np.random.default_rng(1)
    for h in [24 * d + k for d in range(7) for k in (0, 1, 2, 3)]:
        im = base.copy()
        if h >= 24 * 5:
            im[270:670, 420:880] = moved(base, 0, 0.8)[270:670, 420:880]
        im = moved(im, *r.normal(0, 1.5, 2))
        if h == 24 * 6 + 1:
            im = im * 0.02 + 150
        b = tmp_path / f"b{h}"; b.mkdir()
        if h != 24 * 6 + 2:
            cv2.imwrite(str(b / "0.jpg"), np.clip(im + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8))
        rep, raw, txt, fault = station.hour(c, str(tmp_path), str(b), t0 + timedelta(hours=h))
        states[h] = rep["state"], fault
        assert message.decode(raw, KEY)["state"] == rep["state"]
    assert states[24 * 4 + 3][0] == "STILL"
    assert states[24 * 5 + 3][0] == "MOVED"
    assert states[24 * 6 + 1][0] == "CANNOT_SEE"
    assert states[24 * 6 + 2] == ("CANNOT_SEE", station.FAULT["no_pictures"])
    F = station.FAULT
    go = lambda d, b="b0": station.hour(c, str(tmp_path), str(tmp_path / b), t0 + timedelta(days=d))
    (tmp_path / "memory" / "state.pkl").write_bytes(b"broken")
    assert go(8)[3] & F["memory_lost"]
    for f in (tmp_path / "memory").glob("ref_*.npz"):
        f.write_bytes(b"broken")
    assert go(9)[3] == F["memory_lost"]                      # says so once, then learns again
    assert go(10)[3] == 0
    assert go(4)[3] == F["clock"]
    assert go(3000)[3] == F["clock"]
    assert go(11)[3] == 0                                    # one wrong hour does no harm
    assert [go(3000 + d)[3] for d in range(3)] == [F["clock"]] * 3
    assert [go(12 + d)[3] for d in range(4)] == [F["clock"]] * 3 + [0]    # the clock comes back, and so does the camera
    (tmp_path / "count.json").write_text("{}")
    assert go(17)[3] == 0
    c["key_file"] = str(tmp_path / "none")
    assert go(18)[3] == F["no_key"]


def days(tr, base, plan, hours=(8, 10, 12, 14, 16), seed=1):
    """Feeds a small made-up slope to the tracker. plan(day, hour) -> (down shift of zone 0 in px, or None for cloud, camera pan, other surface)"""
    r, out = np.random.default_rng(seed), []
    other = texture(99, *base.shape)
    for d in range(plan.days):
        for h in hours:
            mv, pan, strange = plan(d, h)
            im = (other if strange else base).copy()
            if mv is None:
                im = im * 0.02 + 150
            elif mv:
                im[270:470, 420:660] = moved(im, 0, mv)[270:470, 420:660]
            im = moved(im, *(r.normal(0, 1, 2) + np.array(pan)))
            out.append((d, tr.step(Files([np.clip(im + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8)]), 24.0 * d + h, h)))
    return out


class Plan:
    def __init__(self, days, move=lambda d, h: 0.0, pan=lambda d: (0, 0), strange=lambda d: False):
        self.days, self.f = days, lambda d, h: (move(d, h), pan(d), strange(d))

    def __call__(self, d, h):
        return self.f(d, h)


def small():
    return station.layout(dict(size=[1200, 900], pixel_um=1.55, lens_mm=50, patch_step_px=60,
                               zones=[dict(box=[450 + 200 * i, 300 + 180 * j, 630 + 200 * i, 460 + 180 * j], distance_m=3000) for j in (0, 1) for i in (0, 1)],
                               still_rock=[dict(box=[40, 40, 360, 860], distance_m=3000), dict(box=[920, 40, 1160, 860], distance_m=3000)]))


BASE = texture(5, 900, 1200)
CM = 9.3


def said(out, first, last=999):
    return [r["state"] for d, r in out if first <= d <= last]


def test_still_slope_stays_still():
    o = days(Tracker(small()), BASE, Plan(10))
    assert set(said(o, 5)) == {"STILL"}


@pytest.mark.parametrize("cm", [1.0, 5.0, 20.0])
def test_steady_creep_does_not_fade_into_still(cm):
    o = days(Tracker(small()), BASE, Plan(22, lambda d, h: max(d + h / 24 - 5, 0) * cm / CM))
    assert np.mean([r["state"] == "MOVED" and r["zone"] == 0 for d, r in o if d >= 12]) > (0.5 if cm < 2 else 0.95)
    total = o[-1][1]["total_cm"][0][1]
    assert abs(total - 16.5 * cm) < 0.15 * 16.5 * cm + 1


def test_a_big_jump_is_followed():
    o = days(Tracker(small()), BASE, Plan(9, lambda d, h: 0.0 if d < 6 else 75 / CM))
    assert any(d == 6 and r["state"] == "MOVED" and r["zone"] == 0 for d, r in o)
    assert abs(o[-1][1]["total_cm"][0][1] - 75) < 2


def test_movement_during_a_long_blind_time_is_told():
    o = days(Tracker(small()), BASE, Plan(23, lambda d, h: 0.0 if d < 7 else None if d < 19 else 20 / CM))
    assert set(said(o, 7, 18)) == {"CANNOT_SEE"}
    assert all(any(d == day and r["state"] == "MOVED" and r["zone"] == 0 for d, r in o) for day in (19, 20))


def test_a_changed_surface_is_not_a_movement():
    """Zone 0 gets another surface for good (say, snow that stays). It must come back as still, not as jumped."""
    new = BASE.copy()
    new[290:470, 440:640] = texture(41, 900, 1200)[290:470, 440:640]
    tr, r = Tracker(small()), np.random.default_rng(3)
    out = [(d, tr.step(Files([np.clip((new if d >= 5 else BASE) + r.normal(0, 2, BASE.shape), 0, 255).astype(np.uint8)]), 24.0 * d + h, h)) for d in range(18) for h in (8, 10, 12, 14, 16)]
    assert not any(0 in q["moved"] for _, q in out)
    assert out[-1][1]["pos_cm"] is not None and abs(out[-1][1]["pos_cm"][0]).max() < 1


def test_big_knock_and_snowy_first_day_do_not_blind_it():
    o = days(Tracker(small()), BASE, Plan(8, pan=lambda d: (0, 0) if d < 5 else (45, 30)))
    assert said(o, 6) and set(said(o, 6)) == {"STILL"}
    o = days(Tracker(small()), BASE, Plan(12, strange=lambda d: d < 1))
    assert "STILL" in said(o, 9)


def test_phone_boards():
    from check import photo
    from measure import main
    r = np.random.default_rng(3)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for i, m in enumerate([(0, 0), (0, 2), (5, 0)]):
            cv2.imwrite(f"{d}/{i}.png", photo(r, 6000, m))
        cv2.imwrite(f"{d}/9.png", np.full((3024, 4032), 90, np.uint8))
        rows = main(d, quiet=True)
    assert rows[3][1] is None and "cannot see" in rows[3][2]
    assert np.abs(rows[1][1] - (0, 2)).max() < 1 and np.abs(rows[2][1] - (5, 0)).max() < 1

import h5py
import numpy as np
import pytest

from slopewatch import config, goff, madeup, measure
from slopewatch.config import Area

M = config.load().measure


def scene(tmp_path, seed=1, name="a.h5", **kw):
    s = madeup.scene(seed, **kw)
    madeup.write(tmp_path / name, s)
    return tmp_path / name, s


def run(path, s, settings=M, others=(), **area):
    a = Area("test", "test area", s.outline, **area)
    return measure.measure_file(path, a, settings, all_areas=[a, *others])


def test_finds_a_clean_shift_and_its_direction(tmp_path):
    p, s = scene(tmp_path, noise=0.3, shift_range_cm=50)
    r = run(p, s)
    assert r.refused is None
    c = r.components["range"]
    assert abs(c.value_cm - 50) <= c.error_cm and c.moved
    assert not r.components["along_track"].moved
    p, s = scene(tmp_path, noise=0.3, shift_range_cm=-50)
    assert run(p, s).components["range"].value_cm < -40


def test_quiet_ground_is_not_flagged_and_error_has_a_floor(tmp_path):
    p, s = scene(tmp_path, noise=0.01)
    c = run(p, s).components["range"]
    assert not c.moved and c.error_cm == M["error_floor_cm"]


def test_error_grows_with_noise(tmp_path):
    e = []
    for n in (0.5, 1.5):
        p, s = scene(tmp_path, seed=7, noise=n)
        e.append(run(p, s).components["range"].error_cm)
    assert e[1] > e[0]


def test_whole_scene_shift_is_not_movement(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    with h5py.File(p, "r+") as h:
        for la in ("layer1", "layer2", "layer3"):
            d = h[f"{goff.GRID}/pixelOffsets/HH/{la}/slantRangeOffset"]
            d[...] = d[...] + 3.0
    assert not run(p, s).components["range"].moved


def test_refuses_when_empty_or_too_scattered(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    with h5py.File(p, "r+") as h:
        h[f"{goff.GRID}/pixelOffsets/HH/layer2/slantRangeOffset"][...] = np.nan
    r = run(p, s)
    assert "usable" in r.refused and set(r.components) == {"along_track"}  # one direction can fail alone
    p, s = scene(tmp_path, noise=4.0)
    assert "disagree" in run(p, s).refused


def test_mask_zero_subswath_means_unusable(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    with h5py.File(p, "r+") as h:
        h[f"{goff.GRID}/pixelOffsets/mask"][...] = 10
    assert "usable" in run(p, s).refused


def test_water_is_unusable():
    assert goff.mask_ok(np.array([11, 111, 10, 1, 255, 21], "u1")).tolist() == [True, False, False, False, False, True]


def test_area_outside_the_file(tmp_path):
    p, _ = scene(tmp_path)
    with pytest.raises(goff.NotUsable, match="outside"):
        measure.measure_file(p, Area("x", "x", [[80, 20], [80.1, 20], [80.1, 20.1]]), M)


def test_area_cut_by_the_edge_of_the_file(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    x = np.array(s.outline)
    big = [[x[:, 0].mean(), x[:, 1].mean()], [x[:, 0].mean() + 2, x[:, 1].mean()], [x[:, 0].mean(), x[:, 1].mean() + 2]]
    with pytest.raises(goff.NotUsable, match="edge"):
        measure.measure_file(p, Area("x", "x", big), M)


def test_wrong_product_and_broken_file(tmp_path):
    p, s = scene(tmp_path)
    with h5py.File(p, "r+") as h:
        del h["science/LSAR/identification/productType"]
        h["science/LSAR/identification/productType"] = np.bytes_("GUNW")
    with pytest.raises(goff.NotUsable, match="GUNW"):
        run(p, s)
    (tmp_path / "b.h5").write_text("<html>login</html>")
    with pytest.raises(goff.NotUsable, match="not an HDF5"):
        run(tmp_path / "b.h5", s)


def test_header_facts_are_read(tmp_path):
    p, s = scene(tmp_path, direction="Descending", urgent=True)
    r = run(p, s)
    assert (r.direction, r.urgent, r.track, r.first, r.second, r.days) == ("Descending", True, 48, "2026-09-09", "2026-09-21", 12)


def test_a_moving_neighbour_on_the_list_does_not_disturb(tmp_path):
    p, s = scene(tmp_path, noise=0.2, shift_range_cm=50)
    r = run(p, s)
    # same scene, but the reader is told that the moving ground belongs to another listed area next door
    o = np.array(s.outline)
    next_door = Area("n", "n", (o + [0.012, 0]).tolist())
    r2 = measure.measure_file(p, next_door, M, all_areas=[next_door, Area("test", "t", s.outline)])
    assert r.components["range"].moved and not r2.components["range"].moved


def test_sight_lines():
    # satellite seen from the ground: due west, 40 degrees from the vertical
    los = np.array([-np.sin(np.radians(40)), 0, np.cos(np.radians(40))])
    away = measure.view(los, 40, downhill_azimuth=90, slope=30, min_sensitivity=0.3)
    assert away.share == pytest.approx(np.sin(np.radians(40)) * np.cos(np.radians(30)) + np.cos(np.radians(40)) * np.sin(np.radians(30)))
    assert away.blind is None
    assert "layover" in measure.view(los, 40, 270, 45, 0.3).blind
    assert "shadow" in measure.view(los, 40, 90, 55, 0.3).blind
    assert "across" in measure.view(los, 40, 270, 35, 0.3).blind
    assert measure.view(los, 40, None, None, 0.3) is None


def test_same_file_gives_same_answer(tmp_path):
    p, s = scene(tmp_path)
    assert run(p, s) == run(p, s)


def test_smeared_edges_do_not_hide_the_true_size(tmp_path):
    readings = []
    for seed in range(12):
        p, s = scene(tmp_path, seed=seed, noise=0.05, shift_range_cm=50)
        c = run(p, s).components.get("range")
        if c:
            assert abs(c.value_cm - 50) <= c.error_cm
            readings.append(c.value_cm)
    assert len(readings) >= 9 and np.median(readings) > 46


def test_area_rougher_than_its_surroundings_gets_a_larger_error(tmp_path):
    e = []
    for k in (1, 3):
        p, s = scene(tmp_path, seed=5, noise=0.6, noise_inside=k)
        e.append(run(p, s).components["range"].error_cm)
    assert e[1] > 2 * e[0]


def test_a_gap_over_part_of_the_area_does_not_stop_the_reading(tmp_path):
    p, s = scene(tmp_path, seed=3, noise=0.2, shift_range_cm=50)
    a = Area("test", "t", s.outline)
    with h5py.File(p, "r+") as h:
        w = goff.read(p, a, [], 1500, 30)
        north = w.y[np.where(w.inside.any(1))[0]]
        gap = (s.y <= north[0]) & (s.y > north[0] - 0.35 * (north[0] - north[-1]))
        d = h[f"{goff.GRID}/pixelOffsets/HH/layer2/slantRangeOffset"]
        v = d[...]
        v[gap] = np.nan
        d[...] = v
    c = run(p, s).components["range"]
    assert c.moved and abs(c.value_cm - 50) <= c.error_cm


def test_exact_zeros_are_gaps_not_offsets(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    w = goff.read(p, Area("t", "t", s.outline), [], 12000, 30)
    with h5py.File(p, "r+") as h:
        for f in goff.FIELDS.values():
            d = h[f"{goff.GRID}/pixelOffsets/HH/layer2/{f}"]
            v = d[...]
            v[np.ix_(np.isin(s.y, w.y[w.inside.any(1)]), np.isin(s.x, w.x[w.inside.any(0)]))] = 0
            d[...] = v
    r = run(p, s)
    assert r.components == {} and "usable" in r.refused


def test_window_sizes_that_contradict_each_other_withhold_the_flag(tmp_path):
    p, s = scene(tmp_path, noise=0.3, shift_range_cm=50)
    q, _ = scene(tmp_path, name="b.h5", noise=0.3, shift_range_cm=-50)
    with h5py.File(p, "r+") as h, h5py.File(q) as g:
        k = f"{goff.GRID}/pixelOffsets/HH/layer3/slantRangeOffset"
        h[k][...] = g[k][...]
    c = run(p, s).components["range"]
    assert c.contradicted and not c.moved


def test_width_of_the_matching_window_comes_from_the_file(tmp_path):
    a = []
    for width in (240, 400):
        p, s = scene(tmp_path, seed=4, noise=0.05, shift_range_cm=50, smear_m=width)
        w = goff.read(p, Area("t", "t", s.outline), [], 1500, 30)
        assert w.window["layer2"] == pytest.approx((width, width), rel=0.02)
        assert w.window["layer3"] == pytest.approx((2 * width, 2 * width), rel=0.02)
        a.append(run(p, s).components["range"].value_cm)
    assert a == pytest.approx([50, 50], abs=3)


def test_file_without_window_sizes_uses_the_setting(tmp_path):
    p, s = scene(tmp_path, noise=0.3, shift_range_cm=50)
    with h5py.File(p, "r+") as h:
        del h["science/LSAR/GOFF/metadata/processingInformation"]
    assert run(p, s).components["range"].moved


def test_damaged_data_block_is_a_plain_refusal(tmp_path):
    p, s = scene(tmp_path, noise=0.3)
    with h5py.File(p, "r+") as h:
        k = f"{goff.GRID}/pixelOffsets/HH/layer2/slantRangeOffset"
        v = h[k][...]
        del h[k]
        d = h.create_dataset(k, data=v, chunks=(100, 100), compression="gzip")
        for i in range(3):
            for j in range(3):
                d.id.write_direct_chunk((i * 100, j * 100), b"junk")
    with pytest.raises(goff.NotUsable, match="damaged"):
        run(p, s)

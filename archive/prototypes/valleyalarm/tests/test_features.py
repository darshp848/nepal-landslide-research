"""Station features: causal, independent of packet size, safe across gaps."""
import numpy as np
import pytest

from valleyalarm.features import FeatureConfig, StationFeatures

CFG = FeatureConfig(noise_s=300, noise_lag_s=60, warm_s=60, min_noise_rows=120)


def make(n_s=1500, fs=20.0, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1e-8, int(n_s * fs))
    t = np.arange(len(x)) / fs
    x += 2e-6 * np.sin(2 * np.pi * t / 25) * ((t > 1000) & (t < 1100))
    return x


def run(x, fs, sizes, t0=1000.0):
    f = StationFeatures(fs, CFG)
    i = 0
    k = 0
    while i < len(x):
        n = sizes[k % len(sizes)]
        f.push(t0 + i / fs, x[i:i + n])
        i += n
        k += 1
    return f


@pytest.mark.parametrize("sizes,t0", [([7, 131, 20, 999], 1000.0), ([20], 1000.0), ([100], 1000.0), ([100], 1000.013), ([33], 999.98)])
def test_same_rows_for_any_packet_size(sizes, t0):
    x = make()
    a = run(x, 20.0, [len(x)], t0)
    b = run(x, 20.0, sizes, t0)
    assert len(a) == len(b) > 1400
    for name in ("lp", "lp_env", "lp_noise", "hf_env", "hf_noise"):
        np.testing.assert_allclose(a.col(name), b.col(name), rtol=1e-6, atol=1e-15, equal_nan=True)
    np.testing.assert_array_equal(a.col("ok"), b.col("ok"))


def test_rows_do_not_change_when_later_data_arrive():
    x = make()
    whole = run(x, 20.0, [len(x)])
    cut = run(x[:20 * 1050], 20.0, [20 * 1050])
    n = len(cut)
    np.testing.assert_allclose(whole.col("lp_env")[:n], cut.col("lp_env"), rtol=1e-6, equal_nan=True)


def test_long_period_signal_raises_the_long_period_ratio_only():
    f = run(make(), 20.0, [200])
    i = 1080
    assert f.col("lp_env")[i] / f.col("lp_noise")[i] > 20
    assert f.col("hf_env")[i] / f.col("hf_noise")[i] < 2


def test_constant_offset_makes_no_transient():
    f = run(make()[:20 * 900] + 5e-3, 20.0, [200])
    g = run(make()[:20 * 900], 20.0, [200])
    np.testing.assert_allclose(f.col("lp")[200:], g.col("lp")[200:], atol=3e-10)


def test_long_gap_is_marked_not_ok_and_then_warms_up_again():
    x = make(1500)
    f = StationFeatures(20.0, CFG)
    f.push(1000.0, x[:20 * 700])
    f.push(1800.0, x[20 * 800:])
    ok = f.col("ok")
    assert ok[690]
    assert not ok[705:799].any()
    assert not ok[801:855].any(), "filters must settle after a gap"
    assert ok[900]


def test_tiny_gap_is_bridged():
    x = make(1500)
    f = StationFeatures(20.0, CFG)
    f.push(1000.0, x[:20 * 700])
    f.push(1701.0, x[20 * 701:])
    assert f.col("ok")[700:760].all()


def test_overlap_and_old_packets_are_dropped_and_counted():
    x = make(900)
    f = StationFeatures(20.0, CFG)
    f.push(1000.0, x[:20 * 600])
    f.push(1300.0, x[20 * 300:20 * 400])
    assert f.dropped_samples == 20 * 100
    f.push(1500.0, x[20 * 500:])
    g = run(x, 20.0, [len(x)])
    np.testing.assert_allclose(f.col("lp"), g.col("lp"), atol=1e-14, equal_nan=True)


def test_dead_channel_is_not_ok():
    x = make(1500)
    x[20 * 800:] = x[20 * 800]
    f = run(x, 20.0, [200])
    assert not f.col("ok")[900:].any()


def test_dead_spell_gives_the_same_rows_for_any_packet_size():
    x = make(1500)
    x[20 * 700:20 * 760] = x[20 * 700]
    a, b = run(x, 20.0, [len(x)]), run(x, 20.0, [20, 7, 131])
    np.testing.assert_array_equal(a.col("ok"), b.col("ok"))
    assert not a.col("ok")[710:800].any() and a.col("ok")[850]


def test_non_finite_samples_are_treated_as_a_gap():
    x = make(900)
    x[20 * 500:20 * 520] = np.nan
    f = run(x, 20.0, [200])
    assert not f.col("ok")[505:575].any()
    assert np.isfinite(f.col("lp")[600:]).all()


@pytest.mark.parametrize("fs", [20.0, 40.0, 50.0, 100.0])
def test_sampling_rates(fs):
    f = run(make(700, fs), fs, [333])
    assert abs(len(f) - 700) <= 1

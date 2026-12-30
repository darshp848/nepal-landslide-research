import numpy as np
from scipy.ndimage import gaussian_filter, shift
from scipy.signal import fftconvolve

def filter_image(a):
    return gaussian_filter(a, .75) - gaussian_filter(a, 3)

def sums(a):
    s = np.pad(a, ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2)
    return s[:, 32:, 32:] - s[:, :-32, 32:] - s[:, 32:, :-32] + s[:, :-32, :-32]

def track(a, b):
    t = a[:, 16:48, 16:48]
    t = t - t.mean((1, 2), keepdims=True)
    w = b[:, 11:53, 11:53]
    cross = fftconvolve(w, t[:, ::-1, ::-1], mode="valid", axes=(1, 2))
    energy = sums(w*w) - sums(w)**2 / 1024
    corr = cross / np.sqrt((t*t).sum((1, 2), keepdims=True) * energy)
    i = np.arange(len(t))
    y, x = np.divmod(corr.reshape(len(t), -1).argmax(1), 11)
    peak = corr[i, y, x]
    ok = (peak >= .7) & (y > 0) & (y < 10) & (x > 0) & (x < 10)
    i, y, x, peak = i[ok], y[ok], x[ok], peak[ok]

    def refine(left, right):
        return .5 * (left - right) / (left - 2*peak + right)

    dy = refine(corr[i, y-1, x], corr[i, y+1, x])
    dx = refine(corr[i, y, x-1], corr[i, y, x+1])
    result = np.full((len(t), 2), np.nan)
    result[i] = np.column_stack((5 - y - dy, x - 5 + dx))
    return result

rng = np.random.default_rng(20260410)
shape = (28, 64, 64)
terrain = gaussian_filter(rng.normal(size=shape), (0, 1.2, 1.2))
for row in (0, -1):
    a = filter_image(terrain)
    b = filter_image(shift(terrain, (0, row, 0), order=3, mode="reflect"))
    np.testing.assert_array_equal(np.rint(track(a, b)), np.tile([-row, 0], (28, 1)))

offsets = [0, .02, .1, .23, .5, 1]
print("regime,true_m,median_error_m,median_measured_m,p90_abs_error_m,frac_positive")
for regime, scale in [("clean", 0), ("noise", .30)]:
    rng = np.random.default_rng(42)
    signals = np.empty((100, len(offsets)))
    for trial in range(100):
        terrain = gaussian_filter(rng.normal(size=shape), (0, 1.2, 1.2))
        sd = terrain.std((1, 2), keepdims=True)
        n1, n2 = rng.normal(size=(2, *shape)) * (scale * sd)
        row, col = rng.uniform(-1, 1, 2)
        a = filter_image(terrain + n1)

        def moved(patches, north):
            return shift(patches, (0, row - north/3, col), order=3, mode="reflect")

        controls = moved(terrain[8:], 0)
        for j, north in enumerate(offsets):
            translated = np.concatenate((moved(terrain[:8], north), controls))
            b = filter_image(translated + n2)
            values = track(a, b)[:, 0]
            assert np.isfinite(values).all()
            signals[trial, j] = 3 * (np.median(values[:8]) - np.median(values[8:]))

    for truth, measured in zip(offsets, signals.T):
        error = measured - truth
        print(f"{regime},{truth},{np.median(error):.5f},{np.median(measured):.5f},"
              f"{np.percentile(abs(error), 90):.5f},{np.mean(measured > 0):.2f}")

"""Made-up phone photos of the printed boards with known shifts: does measure.py get them back? Prints errors in mm."""
import os, sys, tempfile
import cv2
import numpy as np
from make_board import marker
from measure import main

W, H, F = 4032, 3024, 2900.0                             # an ordinary phone, 12 megapixels, about 26 mm equivalent


def photo(r, dist, moved, S=4):
    """Wall in mm, boards at x = -260, 0, 260. Rendered from the wall by a hand-held camera at `dist` mm."""
    half = 700
    wall = np.full((2 * half // 1, 2 * half), 0, np.float32)
    g = np.random.default_rng(1)
    for s in (2, 8, 40):
        wall += cv2.GaussianBlur(g.standard_normal(wall.shape).astype(np.float32), (0, 0), s) * s
    wall = np.clip(120 + 8 * wall, 60, 190)
    wall = cv2.resize(wall, None, fx=S, fy=S, interpolation=cv2.INTER_LINEAR)
    for i, x in ((0, -260), (1, 0), (2, 260)):
        d = np.array(moved if i == 1 else (0, 0), float)
        page = np.full((297 * S, 210 * S), 235, np.float32)
        m = cv2.resize(marker(i), (160 * S, 160 * S), interpolation=cv2.INTER_NEAREST)
        page[42 * S:202 * S, 25 * S:185 * S] = 20 + 0.84 * m
        M = np.float32([[1, 0, (half + x - 105 + d[0]) * S], [0, 1, (half - 148 + d[1]) * S]])
        a = cv2.warpAffine(page, M, wall.shape[::-1], flags=cv2.INTER_LINEAR)
        k = cv2.warpAffine(np.ones_like(page), M, wall.shape[::-1], flags=cv2.INTER_LINEAR)
        wall = wall * (1 - k) + a
    rot = cv2.Rodrigues(np.radians(r.normal(0, [4, 6, 2])))[0]
    t = np.array([r.normal(0, dist * .03), r.normal(0, dist * .03), dist * r.uniform(.98, 1.02)])
    K = np.array([[F, 0, W / 2], [0, F, H / 2], [0, 0, 1]])
    Hm = K @ np.c_[rot[:, 0], rot[:, 1], t] @ np.array([[1 / S, 0, -half], [0, 1 / S, -half], [0, 0, 1]])
    mm = dist / F
    wall = cv2.GaussianBlur(wall, (0, 0), max(0.45 * mm * S, .3))
    im = cv2.warpPerspective(wall, Hm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=120)
    im = cv2.GaussianBlur(im, (0, 0), r.uniform(.6, 1.0)) * r.uniform(.7, 1.05)
    return np.clip(im + r.normal(0, 3, im.shape), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    dist = float(sys.argv[1]) if len(sys.argv) > 1 else 10000
    r = np.random.default_rng(int(dist))
    mv = [(0, 0)] * 3 + [(0, 1)] * 2 + [(0, 2)] * 2 + [(2, 0)] * 2 + [(3, 4)] * 2 + [(0, 10)] * 2 + [(0, 50)] * 2
    with tempfile.TemporaryDirectory() as d:
        for i, m in enumerate(mv):
            cv2.imwrite(os.path.join(d, f"{i:02d}.jpg"), photo(r, dist, m), [cv2.IMWRITE_JPEG_QUALITY, 92])
        rows = main(d, quiet=True)
    e = np.array([a[1] - np.array(m) if a[1] is not None else (np.nan, np.nan) for a, m in zip(rows, mv)])
    print(f"{dist / 1000:.0f} m: {np.isfinite(e[:, 0]).sum()} of {len(mv)} photos read, error of one photo: typical {np.nanstd(e):.2f} mm, worst {np.nanmax(np.abs(e)):.2f} mm;", rows[1][2])

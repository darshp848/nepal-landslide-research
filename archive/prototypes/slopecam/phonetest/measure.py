#!/usr/bin/env python3
"""Reads a folder of phone photos of the three printed boards and says how far the middle one moved.

    python measure.py FOLDER [--side 160]

Needs Python 3 with: pip install numpy scipy opencv-python-headless
"""
import argparse, csv, glob, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from slopecam.match import Spectral


def find(im):
    p = cv2.aruco.DetectorParameters()
    p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    p.minMarkerPerimeterRate = 0.005
    c, i, _ = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), p).detectMarkers(im)
    return {int(k): q.reshape(4, 2).astype(np.float64) for k, q in zip(i.ravel(), c)} if i is not None else {}


def homog(A, B):
    return cv2.findHomography(np.float64(A), np.float64(B), 0)[0]


def apply(H, p):
    return cv2.perspectiveTransform(np.float64(p)[None], H)[0]


def main(folder, side=160.0, quiet=False):
    fs = sorted(f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    if not fs:
        raise SystemExit("No .jpg or .png photos in this folder. iPhone: Settings, Camera, Formats, Most Compatible.")
    ref, rows = None, []
    sq = np.array([[0, 0], [side, 0], [side, side], [0, side]], float)
    for f in fs:
        im = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        name = os.path.basename(f)
        m = find(im) if im is not None else {}
        miss = [k for k in (0, 1, 2) if k not in m]
        if miss:
            rows.append((name, None, "cannot see board " + ", ".join({0: "left", 1: "middle", 2: "right"}[k] for k in miss)))
            continue
        size = np.mean([np.linalg.norm(m[k] - np.roll(m[k], 1, 0), axis=1).mean() for k in m])
        if ref is None:
            # the wall's own coordinates in mm, set by the left board; then refined with the size of all boards
            H = homog(sq, m[0])
            Hi = np.linalg.inv(H)
            wall = {0: sq.copy()}
            for _ in range(5):                              # the other two boards are squares of the same size too
                for k in (1, 2):
                    p = apply(Hi, m[k]); c = p.mean(0)
                    u = p[1] - p[0] + p[2] - p[3]; a = np.arctan2(u[1], u[0])
                    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
                    wall[k] = c + (sq - side / 2) @ R.T
                Hi = np.linalg.inv(homog(np.vstack([wall[k] for k in (0, 1, 2)]), np.vstack([m[k] for k in (0, 1, 2)])))
                q = apply(Hi, m[0]); wall[0] = q.mean(0) + (sq - side / 2)
            s = min(max(size / side, 0.15), 1.0)            # pixels a mm in the flattened picture
            n = int(round(side * 1.25 * s / 8)) * 8
            ref = dict(s=s, n=n, wall=wall, name=name, px=size, sp=Spectral(n, 0.9))
        s, n, wall, sp = ref["s"], ref["n"], ref["wall"], ref["sp"]

        def cut(k, Hm):
            """Board k, flattened, n x n pixels around the place where it was in the first photo."""
            o = wall[k].mean(0) - n / s / 2
            to = Hm @ np.array([[1 / s, 0, o[0]], [0, 1 / s, o[1]], [0, 0, 1]])
            return cv2.warpPerspective(im.astype(np.float32), to, (n, n), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        pts = {k: m[k] for k in (0, 2)}
        H = homog(np.vstack([wall[0], wall[2]]), np.vstack([pts[0], pts[2]]))
        if "F" not in ref:
            ref["F"] = {k: sp.spectra(cut(k, H)[None])[0] for k in (0, 1, 2)}
        d = {}
        for _ in range(2):                                  # line the still boards up better than their corners allow
            for k in (0, 2):
                q, v = sp.peak((np.conj(ref["F"][k]) * sp.spectra(cut(k, H)[None])[0])[None], 6)
                d[k] = q[0] / s if np.isfinite(q[0]).all() else np.zeros(2)
            x0, x2 = wall[0].mean(0), wall[2].mean(0)
            e = x2 - x0; L2 = e @ e
            t = d[2] - d[0]
            z = np.array([[e @ t, -(e[0] * t[1] - e[1] * t[0])], [e[0] * t[1] - e[1] * t[0], e @ t]]) / L2
            A = np.eye(3); A[:2, :2] += z; A[:2, 2] = d[0] - z @ x0
            H = H @ A
        rough = apply(np.linalg.inv(H), m[1]).mean(0) - wall[1].mean(0)
        w = np.linalg.inv(H)
        T = np.eye(3); T[:2, 2] = rough
        q, v = sp.peak((np.conj(ref["F"][1]) * sp.spectra(cut(1, H @ T)[None])[0])[None], 6)
        mv = rough + (q[0] / s if v[0] > 0.2 else 0)
        rows.append((name, mv, f"board {size:.0f} px wide, 1 mm = {size / side:.2f} px" + ("" if v[0] > 0.2 else ", BLURRED")))
    if not quiet:
        print("Movement of the middle board since the first photo. Right and down are positive.\n")
        print(f"{'photo':28s} {'right mm':>9s} {'down mm':>9s} {'total mm':>9s}")
        for a, mv, note in rows:
            print(f"{a[:28]:28s} " + (f"{mv[0]:9.1f} {mv[1]:9.1f} {np.hypot(*mv):9.1f}" if mv is not None else f"{'-':>9s} {'-':>9s} {'-':>9s}") + "   " + note)
        if ref:
            print(f"\nIn this test {0.54 * side / ref['px']:.1f} mm is as hard as 5 cm at 3 km for the real camera (0.54 pixel).")
        with open(os.path.join(folder, "result.csv"), "w", newline="") as h:
            w = csv.writer(h); w.writerow(["photo", "right_mm", "down_mm", "note"])
            w.writerows([a, *(["", ""] if mv is None else [round(mv[0], 2), round(mv[1], 2)]), note] for a, mv, note in rows)
        print("Also saved in result.csv in the same folder.")
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder"); a.add_argument("--side", type=float, default=160.0, help="measured width of the black square in mm")
    a = a.parse_args()
    main(a.folder, a.side)

import csv, sys
import numpy as np

with open("local_windows.csv", newline="") as f:
    rows = list(csv.DictReader(f))

out = csv.writer(sys.stdout)
out.writerow("site band T B TminusB xy_Tmed xy_Bp90 xyz_Tmed xyz_Bp90 T_outside_z shared_T shared_B shared_TminusB".split())

def predict(train, query, k):
    center = train[:, :k].mean(axis=0)

    def design(a):
        return np.column_stack((np.ones(len(a)), a[:, :k] - center))

    beta = np.linalg.lstsq(design(train), train[:, 3], rcond=None)[0]
    return design(query) @ beta

for site in ("P179", "P523"):
    windows = {
        (b, g): {
            (r["x"], r["y"]): [int(r[c]) for c in ("x", "y", "z", "cm")]
            for r in rows if (r["site"], r["band"], r["kind"]) == (site, b, g)
        }
        for b in "rn" for g in "TB"
    }
    shared = {g: windows["r", g].keys() & windows["n", g].keys() for g in "TB"}
    nt, nb = map(len, (shared["T"], shared["B"]))

    for b in "rn":
        T, B = (np.array(list(windows[b, g].values())) for g in "TB")
        metrics = [np.median(T[:, 3]) - np.median(B[:, 3])]
        for k in (2, 3):
            errors = [
                abs(B[i, 3] - predict(np.delete(B, i, 0), B[i:i+1], k)[0])
                for i in range(len(B))
            ]
            metrics.extend([
                np.median(T[:, 3] - predict(B, T, k)),
                np.percentile(errors, 90),
            ])

        outside = np.sum((T[:, 2] < B[:, 2].min()) | (T[:, 2] > B[:, 2].max()))
        common = "insufficient"
        if nt >= 3 and nb >= 8:
            t, bg = (
                np.median([windows[b, g][w][3] for w in shared[g]])
                for g in "TB"
            )
            common = f"{t-bg:.1f}"
        out.writerow([site, b, len(T), len(B), *[f"{v:.1f}" for v in metrics],
                      outside, nt, nb, common])

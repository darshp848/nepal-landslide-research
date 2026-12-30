"""Can the NISAR displacements of the rock patch give a failure date? Closed-form interval version of the inverse-velocity law, no resampling.

If 1/v falls linearly to zero at tf, the displacement between t1 and t2 is B ln((tf - t1) / (tf - t2)). Two pairs fix B and tf; a third pair tests them.
Range change of the patch in cm: 2-14 Jul +0.9 +- 1.0; 14-26 Jul +6.7 or -5.4 (cycle unknown); 26 Jul-19 Aug +54, with 10 to 20 cm honest error."""
import datetime as dt
import json

import numpy as np
from scipy.optimize import brentq

T0 = dt.datetime(2026, 7, 14, 12, 20)  # track 098 passes near 12:20 UTC
days = lambda *a: (dt.datetime(*a) - T0).total_seconds() / 86400
t2, t14, t26, t19 = -12.0, 0.0, 12.0, 36.0
fail = days(2026, 8, 26, 2, 52)
r = lambda tf: np.log((tf - t14) / (tf - t26)) / np.log((tf - t26) / (tf - t19))
out = []
print(f"failure {fail:.1f} days after 14 July; last image at {t19:.0f}; product public {days(2026, 8, 25, 1, 7):.1f}")
for july in (6.7, 5.7, 7.7):
    for aug in (54, 34, 44, 64, 74):
        q = july / aug
        lo, hi = t19 + 1e-9, 5000
        if (r(lo) - q) * (r(hi) - q) > 0:
            print(f"July {july:+.1f}, August {aug:+.0f}: no solution (steady or slowing)")
            continue
        tf = brentq(lambda t: r(t) - q, lo, hi)
        B = aug / np.log((tf - t26) / (tf - t19))
        back = B * np.log((tf - t2) / (tf - t14))
        out.append(dict(july=july, august=aug, tf=tf, error_days=tf - fail, predicted_2_14_jul=back))
        print(f"July {july:+.1f}, August {aug:+.0f}: predicted failure {(T0 + dt.timedelta(days=tf)):%d %b %H:%M}, {tf - fail:+.1f} days from the real one; implies {back:+.1f} cm on 2-14 July (measured +0.9 +- 1.0)")
print("July -5.4: velocity changes sign, the law cannot be applied")
json.dump(out, open("./data/nisar/inverse_velocity.json", "w"), indent=1)

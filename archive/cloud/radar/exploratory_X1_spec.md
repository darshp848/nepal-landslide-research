> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Exploratory test X1: weighted controls with conformal p values

Written 23 Dec 2026 after the registered test had been run and seen, and before any X1 number was computed. X1 does not replace or alter the registered tests.

Idea (Chernozhukov, Wuthrich and Zhu 2021, doi 10.1080/01621459.2021.1920957): predict the slope from a weighted mix of its controls, not from their plain median, and judge the leftover by shuffling time blocks.

- Data: the same dB series, the same control discs and the same passes as the registered test. Only passes from 1 July to 25 August of 2016-2026 are used, so that season is held fixed. Tested block: the 2026 passes.
- Weights: constrained Lasso, intercept free, sum of absolute weights at most 1. Controls whose centre is within 1000 m of the tested patch are left out as donors.
- Statistic A: mean of (observed - predicted) over the 2026 passes, weights fitted on 2016-2025 only. Judged by its rank among the controls, each treated the same way.
- Statistic B: conformal p value with weights fitted on all years under "no change", mean absolute leftover over the 2026 passes, moving-block shuffles. With about 50 passes its smallest possible p is about 0.02, so it is read at 0.05 and cannot reach the registered bar of 0.0083.
- Size check: share of controls with conformal p <= 0.05. It should be near 5 %.
- Sensitivity: a constant change of d dB is added to the 2026 passes of every control. d95 is the smallest d of either sign that puts 95 % of controls beyond the bar, which is the 99.17th percentile of |statistic| without a change. The registered statistic S1 gets the same treatment.
- X1 counts as useful only if d95 is at least 20 % smaller than for S1 in all four descending series (19D and 121D, VV and VH) and the size check stays at or below 10 %.
- Whatever comes out is reported.

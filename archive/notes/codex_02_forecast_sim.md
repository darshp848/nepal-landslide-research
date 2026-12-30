> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

# Independent review — forecast simulation

**Verdict: Run after fixes.** The underlying approach is worthwhile, especially modelling non-failing accelerations with the same law as failures. However, I would not commit several hours of computation to the current implementation.

I reviewed all six requested files read-only, including all 54 rows of `fits.csv`. I did not execute the simulation.

## 1. Verified implementation problems

Ordered by likely importance. Line numbers refer to `sim.py` unless specified.

| Finding | Effect | Smallest fix |
|---|---|---|
| **Different ground sampling by outcome.** Lines 319, 333 and `prior.json:61–62` evaluate failures hourly and creepers every three hours. | Optimistic two-tier performance. Failures receive three times as many opportunities to satisfy persistence. | Use identical cadence for both populations. |
| **Pre-installation measurements.** Lines 264–265, 325–327 and 338–340 calculate trailing 24-hour velocities and persistence before masking installation. | Optimistic lead by up to roughly 25 hours. | Mask velocities until `inst + 1 day`, then calculate persistence. |
| **Failure-time-dependent deployment.** Lines 322 and 335 start watch searches at `tf − 400` for failures and day 430 for creepers. | Future information determines operational history. Direction uncertain because the first watch permanently fixes the baseline. | Start both at warmup and implement identical prospective watch expiry rules. |
| **Perfect alias recognition.** Lines 197–203 use `dtrue` to identify ambiguity and supply an exact signed lower bound. | Optimistic information availability. Real coherence loss need not establish motion magnitude or direction. | Make blind-pair rejection the default. Retain perfect recognition as an optimistic scenario. |
| **Inconsistent noise treatment.** Lines 186–199 and 221–228 apply nominal phase noise floors even to monsoon observations and noisy offset tracking. Lines 264–265 independently redraw ground velocity noise at every evaluation. | Inflated significance, potentially excessive false alarms and distorted persistence. Net ranking uncertain. | Propagate actual measurement uncertainty through spans. Generate ground observations from noisy positions or a calibrated correlated error process. |
| **Persistence survives unlimited gaps.** Lines 160–170 retain `prev` across arbitrarily many missing acquisitions. | Optimistic detection across winter outages, potentially more false alarms. | Expire previous evidence after a specified maximum interval. |
| **Alarm states versus onsets.** Lines 239–249 credit any exceedance inside the warning window but count only separated onsets for negatives. | Sustained alarms can receive warning credit while contributing disproportionately few false alarms. | Apply one alarm-state machine to both classes. Report onset lead and fraction of time under alarm. |
| **Broken CSV output.** Lines 399–402 manually join fields containing commas. Six configuration names contain commas. Lines 456–457 subsequently parse them as CSV. | Corrupted columns and likely failed restart. Smoke test misses this. | Use `csv.DictWriter` and test round-trip parsing. |
| **Reproducibility.** Lines 81–88, 271–298 and 443–459 make draws dependent on chunk size, configuration order and scenario-list position. | No inherent directional bias, but comparisons and distributed reruns change. | Derive stable random streams from scenario identity, population, slope and sensor. Verify run metadata before skipping outputs. |

Additionally, shared output directories risk competing writes to `summary.csv` and `run_info.json` (462–466). Use separate scenario directories and one aggregation step.

**Checks that passed:** Historical baselines are backward-looking (147–155), multispan sums require complete observations (223–224), and satellite availability includes latency (232). Ground warning latency is included (329), although ground false-alarm timing omits it (342). No seismic observation model exists.

## 2. Priors and selection bias

**Verified from `fits.csv`:**

| Failure | Median α | Resolved T*, days |
|---|---:|---:|
| Vajont | 1.907 | None |
| Preonzo | 1.915 | 283–625 |
| Veslemannen | 2.056 | 0.648–61.7 |
| Stampa | 2.022 | 21–128 |

Only **four independent failures** underpin 29 fitted series. Sixteen series have resolved timescales. Veslemannen point 9 (`fits.csv:34`) contradicts the stated 14-day minimum. Some nominally resolved estimates have enormous uncertainty (`fits.csv:29,48`).

**Inference:** α near two is defensible as a central scenario. Its population standard deviation, lognormal T* distribution, independence of parameters, and episode frequency are not established. Observed peak ratios support substantial non-failing accelerations, but cannot establish their population incidence. I don't know whether the catalogue-derived background velocity prior is representative.

Selection for observable acceleration and extensive monitoring likely inflates warning performance. Three undetected precursors among 42 examined failures do not establish a physical sudden-failure fraction.

Recommended wording:

> Conditional simulated warning probabilities for slopes exhibiting Voight-type acceleration, under specified observation and non-failure assumptions. Population-wide Himalayan forecasting performance remains unknown.

## 3. Are the negatives difficult enough?

Partially. Lines 78–125 include seasonality and convincing arrested accelerations. Episode timing is uniform, with no explicit weather-triggered clustering, ice-motion population or abrupt displacement steps.

Add one stress scenario combining seasonally concentrated rain/melt pulses, occasional permanent displacement steps and a fast-moving ice subgroup. Correlate pulses with observation degradation. Their actual frequencies are unknown.

## 4. Is 10,000 + 10,000 sufficient?

Yes for approximate comparisons, insufficient for precise certification.

- Exposure: \(10,000(1095-430)/365=18,219\) slope-years.
- At FAR 0.01, expect approximately 182 alarms.
- Independent Poisson approximation gives a 95% range around **0.0085–0.0115**.

Bootstrap whole slopes to accommodate clustering. Threshold selection and evaluation on the same sample (376–384) produces optimistic estimates. Use independent validation or cross-fitting.

## 5. Missing limiting tests

- Constant noiseless creep, no seasonality or episodes → zero alarms for \(K>1\).
- Completely invisible slopes → zero satellite warnings and deployments.
- Increasing latency by two days → exactly two days less lead for unchanged detections.
- No ground alarm before installation plus 24 hours plus one evaluation interval.
- Identical histories through an alarm time → identical decisions regardless of subsequent failure.
- Identical seeds across chunk sizes and scenario subsets → identical results.
- Continuous alarm versus isolated excursions → explicitly verified onset counts.

**Bottom line:** Fix the observation and alarm accounting first. Then run a small validation and sensitivity study before scaling. The largest remaining scientific uncertainty is the non-failing population, particularly its extreme acceleration frequency.

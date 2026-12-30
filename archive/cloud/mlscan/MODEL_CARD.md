> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Model card: mlscan trees, version 1 (24 December 2026, UTC)

**Status: did not pass its own test.** Use for research and for choosing places to study, not for warnings.

| | |
|---|---|
| What it does | Scores 100 m pixels for signs of downslope motion in a two-year stack of Sentinel-1 interferograms |
| What it does not do | Predict collapse, date a failure, or show that a slope is safe |
| Type | LightGBM, 400 trees, 31 leaves, learning rate 0.05, L2 penalty 50; 55 hand-made features |
| Trained on | 8 regions, 5 draws each; about 94,000 planted-mover pixels and 501,000 others. No real mover was used |
| Never saw | French Alps, Central Andes, SE Taurus, northern California, Langtang |
| Input | LiCSAR unfiltered phase, coherence, height and viewing vectors; ESA WorldCover for the ice and water mask |
| Output | Moving candidate / no motion seen / **cannot see** / masked, plus a confidence |

## Performance in four locked regions (1 false find per 100 km², reversed-sign yardstick)
- Planted movers: 45.7 % found (best simple method there 36.1 %).
- Published real movers: 34.1 % found (smoothed stack 32.0 %; difference not clear).
- Movers of 2-5 cm/yr: 16 % found. Single two-month bursts: 4 % found.

## Known failures
- **False finds are probably undercounted in high cold ranges.** It flagged 32 % of searched ground in Nyainqentanglha, 17 % in the Tien Shan and 10 % in the Central Andes.
- **Stated confidence is unreliable:** too high pooled (0.53 stated, 0.43 true), in northern California (0.50, 0.25) and SE Taurus (0.59, 0.52); too low in the Central Andes (0.50, 0.55) and French Alps (0.58, 0.73). It also depends on how many movers were planted (40 per draw, far denser than most real ground). Read it as a ranking.
- Winter-only stacks halve recall. Forest and steep viewing reduce it.
- Thresholds do not carry over between regions; `score_area.py` resets its threshold on each area's reversed stack.
- Up to 24 % of planted uphill movers are flagged as downslope.
- Rates above about 42 cm/yr in the line of sight are ambiguous at 12-day spacing.
- Slopes under 10 degrees, water and permanent ice are never searched.

## Please do not
Describe a flagged slope as about to fail, or an unflagged one as safe. The slope that collapsed on 26 August 2026 was not flagged in 2018-2019 data.

Inputs carry their own terms: Copernicus Sentinel data (LiCSAR, COMET), ESA WorldCover CC BY 4.0. Contains modified Copernicus Sentinel data 2018-2024.

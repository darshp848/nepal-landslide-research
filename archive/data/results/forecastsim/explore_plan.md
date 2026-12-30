> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# EXPLORATORY test "explore_fewslope" (not part of the frozen main run)
Written before any result of it was computed. Idea: random-effects pooling for very few units (Friede et al. 2017,
10.1002/jrsm.1217), used to PREDICT a new unit, instead of treating the prior means as known.

Data: fits.csv, failed slopes only. One value per slope, because sensors on one slope are not independent.
- alpha: median over sensors; standard error = median half-width of the 16-84 % intervals. Four slopes.
- ln T*: median over sensors with a resolved T*; standard error = median of ln(hi/lo)/2, at most 1.5. Three slopes (Vajont unresolved).
Model: y_j ~ N(theta_j, s_j^2), theta_j ~ N(mu, tau^2); flat prior on mu; tau ~ half-normal, scale 0.25 for alpha and 1.0 for ln T*
(the paper's scale for log ratios); sensitivity with both scales doubled.
Simulation: 40 posterior draws of (mu_alpha, tau_alpha, mu_lnT, tau_lnT) replace alpha_mean, alpha_sd, T_median_d, T_sigma_ln of the base
scenario, for failing slopes and for arrested episodes alike; 6000 + 6000 slopes per draw; designs "S1 6 d + NISAR 12 d, NISAR delay 5 d"
and the two-tier design with 14 d deployment.
Outcome: spread over draws of P(warned >= 1 d) and P(warned >= 7 d) at 0.1 false alarms per slope-year (a) re-tuned per draw,
(b) with the thresholds of the frozen base run; and the realised false-alarm rate in (b).
Pass rule: the method is worth adopting if the 95 % range over draws is at least twice as wide as the main run's 95 % interval, i.e. if
four slopes, not the number of simulated slopes, set the uncertainty. It fails if the range is narrower than that.
Check of the method itself: leave out each slope in turn; does the 95 % predictive interval contain it?

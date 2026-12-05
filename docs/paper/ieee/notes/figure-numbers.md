# Numbers computed by scripts/build_figures.py

Rebuilt with every run of the script. Inputs are listed in the script header.

- fig_farfield: theta power-law slope on q in [20.2, 160] (asymptotic L = 160): -0.2356
- fig_farfield: asymptotic L = 160 at eta = 20: theta 0.0686, phi 0.1822, f' 1.04e-08
- fig_farfield: zero far values at L = 10: phi(0) -0.4292, theta(0) 0.2382
- fig_farfield: zero far values at L = 40: phi(0) -0.3630, theta(0) 0.2427
- fig_farfield: zero far values at L = 160: phi(0) -0.3078, theta(0) 0.2453
- fig_farfield: asymptotic L = 160: phi(0) -0.1200, theta(0) 0.2502
- fig_profiles: median seed by largest relative wall error: Single seed 3, Split seed 4, Staged-P seed 2, Staged-S seed 1
- fig_error_eta: phi error keeps one sign over [0, 20] in 20 of 20 runs
- fig_error_eta: in those runs, smallest |phi error| / largest |phi error| over [0, 20]: median 0.58, range 0.15 to 0.65
- fig_error_eta (c): median-seed run, largest |R_k| in [0, 0.5] and outside it: Single 0.41 and 0.0014; Split 0.29 and 0.0028; Staged-P 0.2 and 0.0017; Staged-S 0.052 and 0.00024
- fig_seeds [six wall values (no $\phi(0)$)]: medians (range) Single 0.00068 (0.0002 to 0.00097), Split 0.00019 (2.1e-05 to 0.0003), Staged-P 9.6e-05 (4.9e-05 to 0.0002), Staged-S 5.5e-05 (2.4e-05 to 0.00011)
- fig_seeds [six wall values (no $\phi(0)$)]: paired wins (row smaller) Single<Split 1/5; Single<Staged-P 0/5; Single<Staged-S 0/5; Split<Single 4/5; Split<Staged-P 2/5; Split<Staged-S 1/5; Staged-P<Single 5/5; Staged-P<Split 3/5; Staged-P<Staged-S 0/5; Staged-S<Single 5/5; Staged-S<Split 4/5; Staged-S<Staged-P 5/5
- fig_seeds [$\phi(0)$]: medians (range) Single 0.012 (0.0045 to 0.02), Split 0.0056 (0.00032 to 0.0086), Staged-P 0.0022 (0.00089 to 0.0042), Staged-S 0.0012 (0.0005 to 0.0023)
- fig_seeds [$\phi(0)$]: paired wins (row smaller) Single<Split 1/5; Single<Staged-P 0/5; Single<Staged-S 0/5; Split<Single 4/5; Split<Staged-P 1/5; Split<Staged-S 1/5; Staged-P<Single 5/5; Staged-P<Split 4/5; Staged-P<Staged-S 0/5; Staged-S<Single 5/5; Staged-S<Split 4/5; Staged-S<Staged-P 5/5
- fig_seeds [largest field relative $L^2$]: medians (range) Single 0.0084 (0.0024 to 0.011), Split 0.0025 (0.0004 to 0.0035), Staged-P 0.0012 (0.00056 to 0.0021), Staged-S 0.00062 (0.00026 to 0.0012)
- fig_seeds [largest field relative $L^2$]: paired wins (row smaller) Single<Split 1/5; Single<Staged-P 0/5; Single<Staged-S 0/5; Split<Single 4/5; Split<Staged-P 1/5; Split<Staged-S 0/5; Staged-P<Single 5/5; Staged-P<Split 4/5; Staged-P<Staged-S 0/5; Staged-S<Single 5/5; Staged-S<Split 5/5; Staged-S<Staged-P 5/5
- fig_time: PINN final largest relative wall error 0.00032 to 0.02; after Adam 0.62 to 8.6
- fig_time: PINN wall time 2590 to 15775 s; solve_bvp 0.159 to 0.327 s, error 2.1e-10 to 0.00012
- fig_time: fastest PINN run / solve_bvp at tol 1e-3: 1.62e+04
- fig_phi: fit through zero slope 2.671, r 0.989 over 20 runs
- fig_phi: theta(L) part is the largest of the three parts in 20 of 20 runs; its share of the summed magnitudes: median 0.60
- fig_acceptance: score below the true four-value error in 13 of 20 runs; largest factor 6.30 (bvp-B2-s1-1acfc652)
- fig_acceptance: Staged-P and Staged-S runs with true/score above 2: 6 of 10
- fig_acceptance: phi(0) estimate / true: median 1.01, range 0.99 to 1.13
- fig_acceptance: largest score 0.00089
- fig_acceptance: true relative phi(0) error above 1e-3 (from summary.csv): 16 of 20 runs

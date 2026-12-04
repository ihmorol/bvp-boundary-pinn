# Result figures and tables: what each shows and where its form comes from

Built by `python -m bvp_pinn.evaluation.plots`. Every figure follows a figure of one of the closest papers
in our literature review (docs/pinn/RESULT_FIGURES.md). Parameter-effect figures are left out: the values
are locked, so there is no parameter sweep.

| ID | What it shows | Form taken from |
|---|---|---|
| FB1 | f′, f″, g, θ, φ, χ over [0, 20]: reference A as a line, each arm's median-seed PINN as markers | squeezing flow 2026 Fig. 14; stretching cylinder 2026 Fig. 3; Falkner-Skan 2026 Fig. 1 (velocity and shear) |
| FB1b | the same, wall layer 0 ≤ η ≤ 1 | as FB1; our reference figures already split the wall layer |
| FB2 | absolute error of each field along η, log scale, one line per arm | squeezing flow 2026 Fig. 15; Falkner-Skan 2026 Fig. 3a |
| FB3 | final mean square residual per equation and error per condition, every seed | Falkner-Skan 2026 Fig. 5b; micropolar 2026 Fig. 5 (equations and conditions apart) |
| FB4 | loss, monitor loss and the five residuals against wall time, phase switches marked | micropolar 2026 Fig. 5; stretching cylinder 2026 Fig. 4; overfitting 2026 Fig. 1d (train against test) |
| FB5 | largest error per window after each stage, B2 and B3 | ours (retention question of PINN_PLAN) |
| FB6 | absolute residual of each equation along η, training points as ticks | Falkner-Skan 2026 Fig. 3b; overfitting 2026 Fig. 3 |
| FB7 | every seed of every arm for four metrics, paired seeds joined, medians | squeezing flow 2026 Figs. 20 to 22; PINNacle 2024 (spread over seeds); Falkner-Skan 2026 Fig. 5b |
| FB8 | histogram of the training points over η, window edges | micropolar 2026 Fig. 4 |
| FX1 | largest wall error against wall time, PINN runs and solve_bvp; legend gives the runs at once per arm | PINN against FEM 2024 Figs. 2 and 4 |
| FX2 | median minutes per run split into Adam, L-BFGS, Levenberg-Marquardt; label gives the runs at once (more than 1: times longer than alone) | micropolar 2026 Fig. 6 |
| TB2 | wall values per arm against reference A, with relative errors | micropolar 2026 Table 1; stretching cylinder 2026 Table 7 |
| TB3 | accuracy after Adam and final, paired-seed counts for rule G6 | PINNacle 2024 (mean and spread, failures kept) |
| TB4 | relative L2 and largest absolute error per field | stretching cylinder 2026 Tables 2 to 6; Falkner-Skan 2026 Table 2 |
| TB5 | absolute error of f′, θ, φ at report points over the seeds | squeezing flow 2026 Tables 4 to 7 |
| TX1 | cost per arm and the solve_bvp time to the same error | PINN against FEM 2024 |

# Is the campaign result reliable? What to show, and what to run next

Date: 2026-12-04. Question from the owner: based on our literature review and the closest papers, how do we verify that the P4 runs and their results are reliable, which numbers show that the solution is right, and should we run anything more? Builds on [CAMPAIGN_RESULTS_2026-12-04.md](CAMPAIGN_RESULTS_2026-12-04.md). New today: four independent checks of the 20 saved solutions ([tools/verify_campaign.py](../../tools/verify_campaign.py), output in `results/P4/verification/`). Nothing was trained.

## 1. Short answer

- **The result is reliable for what it claims.** Five things are each checked by a separate route: the problem, the reference, the PINN solutions, the comparison and the record. The closest papers check one or two of these. Section 3 lists every check and its evidence.
- **The strongest new evidence:** started from each of the 20 PINN solutions, the classical Newton solver (solve_bvp, tolerance 1e-8) converges in 0.8 to 1.2 s to the same solution as reference A, to 2.1e-10. The distance it moves equals the error we report, to 2e-10. So every PINN run sits next to the true discrete solution of branch A, not next to some other solution, and our error numbers are the real distance to it.
- **What we can claim:** at the locked case on [0, 20], a PINN with all twelve conditions built in reaches the classical solution to about 1e-4 relative on six wall values and 1e-3 on the fields. Staged training beats a single network in every seed. All of this takes hours against 0.16 s for solve_bvp.
- **What we cannot claim yet:** that a run repeats on the GPU, a fair time per arm for B1 and B2, and that the results have converged in the step budget.
- **Next:** write the paper from P4 now. Add three small, declared runs: one B2 run alone, one repeat of B0 seed 0, and, if GPU time allows, one budget study. Do not re-run the campaign to get better numbers (section 5).

## 2. How the closest papers check their results

From our analyses in `sources/literature/`. Author-reported practice, not our test of their work.

| Paper | How they check that the PINN is right | Seeds | What we do for the same point |
|---|---|---|---|
| Hard-constrained Falkner-Skan, 2026 | SciPy BVP reference at tol 1e-10 on the same truncated domain; metrics on 5 000 uniform points, not the training points; Table 2: wall shear and its error, residual MSE and largest residual, relative L2 of f′ and f″. They note that a BVP tolerance is not an error certificate | 1 | Same, plus a grid convergence index and an L error bar for the reference, the residual and error on a 4 001-point grid, 5 seeds (TB2, TB4, FB3, FB6) |
| Micropolar nanofluid, 2026 | Wall shear against published finite element values (Table 1); training MSE, RMSE, MAE of equations and conditions | 1 | All seven wall values and all fields against our own converged reference |
| Stretching cylinder, 2026 | Skin friction against an earlier paper (Table 7); L2 error per field, with the L2 never defined | 1 | Relative L2 defined (trapezoid on [0, 20], 4 001 points), for every field and derivative |
| Squeezing flow, 2026 | bvp4c reference; 100 independent runs; absolute error at 21 report points (min, max, mean, spread); MSE and Theil coefficient | 100 | 5 paired seeds; error at 10 report points over seeds (TB5); every run kept |
| PINNacle benchmark, 2024 | L2RE, L1RE and largest error; mean and spread over seeds; failed runs kept as NaN | 3 | Same metrics; failed runs kept by rule (none failed) |
| PINN against FEM, 2024 | Both methods on the same machine, accuracy against time, 10 repeats | 10 | solve_bvp timed on the same Colab machine, 5 repeats; PINN times marked by runs at once (TX1, FD8) |
| Failure as overfitting, 2026 | Error on fresh points, never on the training points | n/a | Training on 2 000 points; every metric on the 4 001-point grid |
| Acta Numerica survey, 2024 | Training loss is not error; the error cannot be computed during training | n/a | A reference-free error estimate (Newton step) decides acceptance; we show it against the truth (FD3) |
| Pitfalls report, 2022 | Every setting and judgment call written down; failures published | 1 | Settings hash, session records, declared rule, status log |

No paper in our review restarts a classical solver from the PINN solution to show which exact solution the PINN is next to. That check is ours (section 3, check C4).

## 3. Our checks, layer by layer

| Layer | Check | Result | Evidence |
|---|---|---|---|
| **A. The problem is the right one** | A1. Equations 14 to 18 and B1 to B12 against the source images | Pass: an independent transcription agrees to 2e-16 at 400 random states | [REFERENCE_AUDIT_2026-11-23.md](REFERENCE_AUDIT_2026-11-23.md) check 1 |
| | A2. Locked values cannot change | Guards refuse any other case file, other values or another L; tested | `config.load_case`, `tests/test_fixed_problem.py` |
| | A3. Software tests on the Colab machine | 65 of 65 passed on 2026-11-27 before training | `results/P4/campaign/logs/tests.log` |
| **B. The reference is right** | B1. Solver tolerance | solve_bvp at 1e-8, 1 543 nodes, largest RMS residual 1.0e-8 | `reference/locked-branchA-L20-tol1e-08/meta.json` |
| | B2. Grid convergence | Observed order 2; grid convergence index at most 8.5e-7 for every wall value | `reference/error_bars.md` |
| | B3. Three independent solvers | solve_bvp, the C++ box-scheme engine and RK multiple shooting agree to 1e-10; an independent solver written from the images agrees to 1e-11 | audit check 4; reference meta `V10` (8.8e-13) |
| | B4. Boundary conditions | Largest \|B\| 4.4e-16 | reference meta `V7` |
| | B5. Colab used the same reference | Equal to ours to 1.4e-14 | [results/P4/README.md](../../results/P4/README.md) |
| | B6. Distance from η → ∞ | At L = 20 the wall values are 1.6e-4 to 3e-4 relative from their η → ∞ limits, φ(0) 1.8e-3; χ′(0) has no limit (SPEC section 8.2). This is a property of the L = 20 problem, which the PINN solves too | `reference/l_choice.md` |
| **C. Each PINN solution is genuine** | C1. Boundary conditions, recomputed with the reference's NumPy code, not the network's construction | At most 3.3e-16 in all 20 runs | `verification/checks.csv` (new) |
| | C2. The saved derivatives are derivatives of the saved values (finite differences on the 4 001-point grid) | Mismatch 6.0e-5 to 7.9e-5, about the finite-difference floor on the reference (6.4e-5); the B1 runs sit slightly above it, at their window joins | `verification/checks.csv` (new) |
| | C3. Equations checked by a second code path: the reference solver's solved form at the network's states | Mismatch 3.1e-4 (B3 seed 0) to 9.1e-3 (B0 seed 1) of the size of each highest derivative; same order as FB3 | `verification/checks.csv` (new) |
| | C4. Newton polish: solve_bvp at 1e-8 started from each PINN solution | Converged in all 20, in 0.8 to 1.2 s, to reference A within 2.1e-10. The wall values moved by exactly the reported wall error (difference at most 2e-10) | `verification/checks.csv` (new) |
| | C5. Right branch, decaying tail | All 20 on branch A; m from 0.2356 to 0.2399 (reference 0.2390) | summary.csv, error_estimate.json |
| | C6. Error away from training points | All metrics on the 4 001-point grid, training on 2 000 points | evaluate.py |
| **D. The comparison is fair** | D1. No reference in training | `test_training_code_never_reads_the_reference` passed | tests.log, gate G5 |
| | D2. Rule declared before the runs; one run per seed; no re-runs; every run kept | Rule of 2026-11-24; 20 runs, 20 kept, none re-run for a better result | selection.json, failures.md |
| | D3. Same budgets, same refine chain, same precision, same GPU model | 20 000 Adam steps, L-BFGS, 260 LM steps; float64; Tesla T4 in all runs | meta.json of every run |
| | D4. Claims only with all 5 paired seeds | B2 > B0, B3 > B0, B3 > B2: 5 of 5. B1 > B0: 4 of 5, so no claim | TB3 |
| | D5. Same machine for the time comparison | solve_bvp and PINN on the same Colab VM, but PINN runs shared the GPU | TX1, FD8. **Gap** |
| **E. The record holds** | E1. Training code unchanged across sessions | The two commits used differ only outside training code | `test_later_commits_changed_no_training_code` |
| | E2. A run repeats | Two runs at once equal one alone, bit for bit, on CPU only | `tests/test_campaign.py`. **Not tested on the GPU** |

The reliability gaps are D5 and E2, and the budget question in section 5.

## 4. The numbers to show

These are the numbers a reviewer needs to accept the solution. Each row says where it already is. Medians and ranges are over the 5 seeds.

**Table A: the reference is converged.** Solver tolerance 1e-8, 1 543 nodes, largest RMS residual 1.0e-8; grid convergence index at most 8.5e-7; three solvers agree to 1e-10; boundary error 4.4e-16; L error at L = 20 per wall value (1.6e-4 to 3e-4, φ(0) 1.8e-3). Source: reference meta, error_bars.md, l_choice.md. Same role as the reference paragraph of the Falkner-Skan paper, with error bars they do not give.

**Table B: the PINN reaches it (the main table, per arm).** In the form of Falkner-Skan Table 2 with the spread of PINNacle:

| Row | B0 | B1 | B2 | B3 | Source |
|---|---|---|---|---|---|
| Runs accepted / on branch A | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 | summary.csv |
| Largest relative wall error, six values without φ(0) | 6.8e-4 (2.0e-4 to 9.7e-4) | 1.9e-4 (2.1e-5 to 3.0e-4) | 9.6e-5 (4.9e-5 to 2.0e-4) | 5.5e-5 (2.4e-5 to 1.1e-4) | summary.csv |
| φ(0) relative error | 1.2e-2 (4.5e-3 to 2.0e-2) | 5.6e-3 (3.2e-4 to 8.6e-3) | 2.2e-3 (8.9e-4 to 4.2e-3) | 1.2e-3 (5.0e-4 to 2.3e-3) | TB2 |
| Largest field relative L2 | 8.4e-3 | 2.5e-3 | 1.2e-3 | 6.2e-4 | TB3, TB4 |
| Residual MSE, 4 001 points | 6.7e-5 | 2.2e-5 | 2.0e-5 | 9.7e-7 | summary.csv |
| Largest boundary error | ≤ 3.3e-16 in all runs | | | | C1 |
| Wall values themselves beside the reference | TB2 | | | | wall_values.md |

**Table C: the arms, by paired seeds.** The G6 counts of TB3. This is where our claims come from.

**Table D: the solutions are genuine.** The four new checks of section 3 (C1 to C4), one line each, for all 20 runs. Short, and no other paper has it.

**Table E: cost.** TX1 with the runs-at-once column, solve_bvp 0.16 s at tolerance 1e-3 (1.2e-4 error) and 0.33 s at 1e-8. Add the alone times once measured (section 5).

**Figures, in this order:** FB1 (profiles: PINN on the reference), FD2 or FB2 (error along η), FB6 (residual along η), FB7 (all seeds, paired), FX1 or FD4 (error against time, with solve_bvp), FD9 (why φ(0) is the weak value). FD3 belongs in the method section, because it shows that the acceptance rule works without the reference.

**What to write next to the numbers.** "At equal budgets." "Against the L = 20 problem, which the PINN also solves." "φ(0) is not in the acceptance score; 16 of 20 runs would fail a 1e-3 bar on it." "B1 to B3 times were measured with two runs on one GPU."

## 5. Should we run more?

**First, what we must not do.** Re-running seeds, changing the acceptance rule now, dropping runs or tuning one arm after seeing the results would break the rules declared on 2026-11-24 ([PINN_PLAN.md](../pinn/PINN_PLAN.md) section 3). P4 stays the main result as it is. Any new run is a separate, declared experiment, reported next to P4, never in place of it.

**Then, ranked by what it adds to the paper:**

| # | Run | Why | Size | Need |
|---|---|---|---|---|
| 1 | None: write the paper from P4 | The five plan questions are answered; sections 3 and 4 hold the evidence | 0 GPU hours | Must |
| 2 | One B2 run alone on a T4 (or the timing step for B2) | Closes gap D5. B0 (0.72 h) and B3 seed 4 (1.04 h) are already alone times; B1 has alone step times (268 ms Adam, 4.9 s LM) | about 1 h, or minutes for the timing step | Must, for the cost claim |
| 3 | Repeat B0 seed 0 alone on a T4, same commit | Closes gap E2. GPU kernels need not give the same rounding each time. If it repeats, say so; if not, report the size of the change next to the seed spread | 0.72 h | Should |
| 4 | Budget study: B0 and B3, 5 seeds, Levenberg-Marquardt continued from each saved final model for 260 and 780 more steps | Every run stopped with the loss still falling (FD5). This shows whether the accuracy and the order of the arms hold with more budget. It needs a small new tool that loads `model.pt` and calls the same refine code, so the training code stays unchanged | about 5 to 6 h on one T4 | Could; declare the rule first |
| 5 | A far-tail variant aimed at φ(0) (for example more training points near η = 20) | FD9 shows the φ(0) error starts as a θ error at η = 20. This is a new method arm, not a fix of P4 | a new campaign | Later, only if the paper needs a better φ(0) |

For item 4, the rule to declare before it runs: the same seeds, the same acceptance rule, every run kept, and the comparison reported "at 260, 520 and 1 040 LM steps".

**What it would not change.** None of these runs can move the PINN close to solve_bvp in cost: a factor of about 10 000 in time. solve_bvp at its loosest tolerance (1.2e-4 in 0.16 s) is already more accurate than every PINN run, and it reaches 2e-10 in 0.33 s. That conclusion stands, and it matches the PINN against FEM study and the pitfalls report.

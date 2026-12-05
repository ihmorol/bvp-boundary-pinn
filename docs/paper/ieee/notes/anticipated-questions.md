# Anticipated questions, design choices, full configuration and experiment matrix

What did not fit in the 10 pages. Each answer names the file that supports it. Paths are from the repository root.

## Design choices and why

| Choice | Why | Support |
|---|---|---|
| L = 20 | Smallest L whose wall values (except phi(0)) agree to 1e-4 with the next L under the asymptotic form; a larger L costs the PINN more ((L + b)^4 wall weight, more points for the same wall density). Our judgment, not a fixed value | reference/study.json `settings.L_reference_note`; reference/l_choice.md; docs/reviews/FINAL_VERDICT_2026-12-05.md 2.3 |
| Asymptotic form for B10, B11 | theta and phi decay as q^(-m), m = 0.239; zero values at L = 10 move phi(0) by 3.6 times. The form imposes the same printed condition at infinity | reference/study.json ladders; docs/methodology/steps/31-far-theta-phi.md; FINAL_VERDICT 2.2 |
| All 12 conditions exact | Soft and part-soft pilots stuck at theta(0) near 0 with B4 missed by about 2.3 and weights of 1e9 to 1e10 | docs/methodology/steps/conditions.md "Hard, not soft"; docs/reviews/BOUNDARY_CONDITIONS_2026-11-26.md |
| Log input map | Gives the wall layer [0, 0.5] 34 % of the input range instead of 2.5 % | docs/methodology/steps/24-input-map.md |
| Smooth start profile, zero last layer | From a random start the pilots fell into a cold-wall state; the profile is the reference solvers' analytic guess, not reference data | docs/methodology/steps/26-start-profile.md |
| Two residual scales | Log alone stalled with the wall residual large (run E7); balanced alone left the theta tail flat (run X4); log then balanced reached the reference | docs/methodology/steps/35-residual-scale.md; docs/pinn/IMPLEMENTATION_NOTES.md 7.1 to 7.3 |
| Levenberg-Marquardt last | Cut the monitor loss from 2.3e-2 to 6.8e-7 in the B0 pilots where L-BFGS stalled | docs/methodology/steps/43-levenberg-marquardt.md |
| Windows 0, 0.5, 2, 6, 20 | Smaller near the wall; pilot values, never frozen | configs/pinn.json; docs/methodology/steps/37-stage-plan.md |
| No marching from the wall | A wall perturbation grows by about 6e5 by eta = 6 | docs/methodology/steps/37-stage-plan.md (tools/marching_growth.py) |
| phi(0) not in the score | Decided before the campaign; adding it would have rejected a pilot seed | docs/methodology/steps/48-score.md; PINN_PLAN section 3 |

## Full configuration (configs/pinn.json, unchanged for P4)

L 20.0; width 40; depth 4; input_map log; map_scale 0.1; n_points 2000; n_monitor 1000; stretch 5.0; bc_mode exact; tfc_decay 0.5; windows [0, 0.5, 2, 6, 20]; adam_steps 20000; lr 0.001; lr_end 0.0001; weight_alpha 0.9; weight_every 1000; lbfgs_iters 5000; lbfgs_history 50; log_every 100; threads 1; start smooth; start_rate 1.0; start_theta0 0.3; zero_last true; residual_scale log; weight_cap 1000; best_checkpoint false; resample_every 0; refine lbfgs:log+lm:balanced; lm_iters 260. Arms: B0 single; B1 windows; B2 staged, physics replay, weight 1.0; B3 staged, self replay, weight 1.0. Selection: score_max 0.001, tail_share_max 0.05, boundary_max 1e-8. Campaign P4: arms B0 to B3, seeds 0 to 4.

## Experiment matrix (campaign P4)

| Arm (code) | Seeds | Adam | Refine | Device | Runs at once | Commit | Hours per run (median) |
|---|---|---|---|---|---|---|---|
| Single (B0) | 0 to 4 | 20 000 | L-BFGS 5 000, LM 260 | Tesla T4 | 1 | e04e00d | 0.72 |
| Split (B1) | 0 to 4 | 20 000 | same, block LM | Tesla T4 | 2 | 4322ac5 | 4.23 |
| Staged-P (B2) | 0 to 4 | 4 x 5 000 | same | Tesla T4 | 2 | 4322ac5 | 1.81 |
| Staged-S (B3) | 0 to 4 | 4 x 5 000 | same | Tesla T4 | 2 (seed 4: 1) | 4322ac5 | 1.93 |

Source: results/P4/summary.csv, results/P4/cost.md, results/P4/README.md. Planned but not run: one Staged-P run alone, a GPU repeat of Single seed 0, an optional budget study (docs/reviews/RESULT_VERIFICATION_2026-12-04.md section 5).

## Reviewer questions with answers

1. **Why not just use L = 10 with zeros, as most papers do?** Because theta and phi decay as a power of eta here (kappa = 0.2 makes the convective terms weak). Zero values at L = 10 give phi(0) = -0.429 against -0.120 at infinity. Source: reference/study.json `dirichlet_L_ladder`; FINAL_VERDICT 2.1, 2.2.
2. **Do you change B10 and B11?** No. We impose them at eta = L through their asymptotic form; zero values at L are another way to impose the same condition at infinity. Source: docs/methodology/steps/conditions.md.
3. **Is the reference right?** Three solvers agree to about 3e-10; grid index at most 4.9e-7; boundary errors 4.4e-16; independent transcription to 2e-16. Source: reference/error_bars.md; reference/study.json; RESULT_VERIFICATION section 3.
4. **Is there an external benchmark?** No. Published benchmarks need other parameter values, which our rules forbid (AGENTS.md section 3). Source: FINAL_VERDICT 4.1 item 6.
5. **How do the nonlinear conditions become exact?** By keeping theta(0), phi(0), theta(L), phi(L) as the network gives them and building the other targets in a fixed order. Source: src/bvp_pinn/pinn/constraints.py; docs/methodology/steps/27 to 32.
6. **Could the PINN have converged to another solution?** No run was near branch B; solve_bvp started from each run converges to the reference and moves by exactly the reported error. Source: results/P4/verification/checks.csv; docs/reviews/DESCENT_CHECK_2026-12-05.md.
7. **Did training stop in a local minimum?** No. Every optimizer stopped on its budget, LM accepted all 260 steps, and the gradient at the final weights is not zero. Source: DESCENT_CHECK.
8. **Is "Staged-S beats Single" significant?** We call it consistent (5 of 5 paired seeds, sign test p = 0.0625), not significant, and only at equal step budgets. Source: results/P4/accuracy.md; FINAL_VERDICT 4.1 item 3.
9. **Why is phi(0) worse than the other wall values?** The far condition sets the level of phi from theta(L); the wall phi error is 2.67 times the theta(L) error (r = 0.99). Source: results/P4/diagnosis/phi_budget.csv.
10. **Why is phi(0) not in the acceptance score?** Declared before the campaign; with it, 16 of 20 runs would fail a 1e-3 bar. We did not change the rule after the runs. Source: configs/pinn.json; CAMPAIGN_RESULTS section 4 item 2.
11. **What does chi'(0) mean?** It is a number of the L = 20 problem only: Eq. (5) as printed has no decaying chi, and chi'(0) changes from -2.24 to -1.08 over L = 10 to 160. Supervisor question 9 is open. Source: reference/l_choice.md; FINAL_VERDICT 2.3.
12. **Are the time comparisons fair?** solve_bvp and the PINN ran on the same Colab machine; the PINN on a T4, solve_bvp on one CPU thread. Split and Staged-P runs shared the GPU, so their times are longer than alone. The gap (about 1e4) does not depend on this. Source: results/P4/cost.md; classical_timing.json.
13. **Were the settings tuned on the reference?** The training path came from single-seed pilots read against the reference, and the point count, budgets and windows were never frozen. We say so in Sections IV and VI. Source: configs/pinn.json `status`; PINN_PLAN status line.
14. **Why does each run record say the tree was changed (dirty)?** The Colab reference step rewrites tracked data files before training; a code-only check found no code change. Source: FINAL_VERDICT 4.1 item 5 (inference from tools/main_run.py:175).
15. **Can I reproduce it?** `uv sync`, `uv run pytest` (71 pass), then `tools/main_run.py` or `tools/colab_main_run.ipynb`; Single used commit e04e00d, the others 4322ac5. Source: results/P4/README.md; README.md.

More questions with evidence on the method boxes: docs/methodology/figures/bvp-methodology-answers.pdf.

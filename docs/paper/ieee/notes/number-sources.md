# Number sources

Every number in the paper, with the file and key it comes from. Paths are from the repository root. "figure-numbers" means `docs/paper/ieee/notes/figure-numbers.md`, which `scripts/build_figures.py` writes from the saved files on every run. Numbers that appear in several places are listed once.

## The problem

| Number | Where in the paper | Source |
|---|---|---|
| 22 fixed values (Delta 0.5 ... f_w 0.2) | III-A | docs/problem/parameters.md, "Locked physical coefficients"; configs/physical-case-pending.json |
| derivative orders 4, 2, 2, 2, 2; five fields; 12 conditions | Abstract, I, III-A | docs/methodology/steps/equations.md, conditions.md |
| 1/q = 5 and 2 beta_m/h^4 = 250 at eta = 0 | III-A | docs/problem/parameters.md, "Coefficient sizes" |
| Eqs. (1) to (5) with delta* = 0 | III-A | docs/problem/equations.md (R14 to R18), checked against src/bvp_pinn/reference/equations.py `residual_terms` |
| B1 to B12, stable B4 form | Table II, III-C | docs/problem/equations.md "Boundary errors from Eq. 19"; docs/methodology/steps/conditions.md |
| m, m_p, asymptotic form (7) | III-B | docs/methodology/steps/conditions.md and 31-far-theta-phi.md; src/bvp_pinn/reference/equations.py `far_conditions` |

## Reference and far end

| Number | Where | Source |
|---|---|---|
| m = 0.239 | III-B, Table VII | reference/study.json `branch_A.checks.far_decay_exponent_m` = 0.23902 |
| slope -0.236 of theta on q in [20.2, 160] | III-B, Fig. 2 | figure-numbers (fig_farfield), from reference/l_study.npz `A_asymptotic_L160` |
| theta(20) = 0.068, phi(20) = 0.18 | III-B, Fig. 2 | figure-numbers (fig_farfield: 0.0686, 0.1822); results/P4/nodes.md (theta 0.06831, phi 0.18254 at eta 20) |
| f' falls six orders before eta = 15 | III-B | Fig. 2a data, reference/l_study.npz `A_asymptotic_L160_z` row f1 (1.04e-8 at eta 20, figure-numbers) |
| phi(0) = -0.429 (zero, L = 10), -0.120 limit, factor 3.6 | Abstract, III-B, VI | reference/study.json `branch_A.dirichlet_L_ladder` L10 phi_0 = -0.42917; reference/l_choice.md v_inf phi_0 = -0.11993764; ratio 3.58 |
| 157 % at L = 160 (zero form) | III-B, VI | reference/study.json `dirichlet_L_ladder` L160 phi_0 = -0.307762 against v_inf; computed 157 % |
| All Table III cells | Table III | reference/study.json `branch_A.L_ladder` and `dirichlet_L_ladder` (wall values at L = 10, 20, 40, 80, 160); limits from reference/l_choice.md "Limits" (v_inf); percentages computed in this session (notes/progress.md) and equal to FINAL_VERDICT 2.1 where both give them |
| 1.6e-4 to 3.0e-4 from the limits (five wall values), phi(0) 1.8e-3 | III-B, VI, Table VII | reference/l_choice.md, "L error ... relative to v_inf", row L = 20 |
| 3.9e-4 change of phi(0) from L = 20 to 40; rule 1e-4 | III-B | reference/study.json `branch_A.checks.V5_change_to_next_L_by_key.phi_0` = 3.903e-4; `settings.agreement_rel` = 1e-4 |
| (L + b)^4: 1.7e5 at L = 20, 6.6e8 at L = 160 | III-B | reference/l_choice.md, table "What L does to the PINN", column (L + b)^4 on R14 |
| chi'(0) at L = 10 ... 160 | Table III | reference/study.json `L_ladder` ch1_0 |
| tol 1e-8, 1 543 nodes, residual 1.0e-8, condition errors 4.4e-16 | III-B, Table VII | reference/study.json `branch_A.final` (nodes 1543, max_rms_residual 9.98e-9, max_abs_bc 4.44e-16) |
| 40 pieces (shooting) | III-B | docs/methodology/steps/14-runge-kutta-shooting.md |
| 401 to 6 401 nodes, five meshes | III-B, Table VII | docs/methodology/steps/18-box-scheme.md |
| 48 guesses, branches A and B, 330 more starts | III-B | docs/reference-solver/SPEC_reference_solutions.md V6; reference/study.json `branch_scan` |
| deflated search | III-B | docs/methodology/steps/19-branch-search.md (52 starts, 105 Newton runs) |
| branch B m = -0.006 | III-B | docs/reviews/REFERENCE_AUDIT_2026-11-23.md check 5 (f(L) = -0.0036, m = -0.006) |
| GCI at most 4.9e-7 (wall values); 8.5e-7 for f(L) | Table VII | reference/error_bars.md, column GCI (largest wall value f2_0 4.93e-7; f_L 8.46e-7) |
| three solvers agree to about 3e-10 | Table VII | docs/methodology/steps/14 and 18 ("about 3 x 10^-10"); reference/study.json V10 max_rel_diff up to 2.8e-10 |
| transcription agrees to 2e-16 at 400 states | Table VII | docs/reviews/RESULT_VERIFICATION_2026-12-04.md A1 |
| Colab reference equals ours to 1.4e-14 | IV | results/P4/README.md "Checks done on the download" |

## Method and setup

| Number | Where | Source |
|---|---|---|
| correction decay 0.5; wall shape 6e-6 at eta = 6 | III-C, Table IV | configs/pinn.json `tfc_decay`; docs/methodology/steps/27-correction-rule.md |
| log map scale 0.1; 34 % against 2.5 % | III-D | configs/pinn.json `map_scale`; docs/methodology/steps/24-input-map.md |
| 77 ms against 1 682 ms | III-D | docs/pinn/RUNTIME_STRATEGY.md line 83 (measured, 2 000 points, order 4) |
| residual terms of size 1e3 near the wall | III-D | docs/methodology/steps/35-residual-scale.md |
| n = (4, 2, 2, 2, 2); c1 = 10/3, c2 = 0.4 | III-D | docs/methodology/steps/35-residual-scale.md; src/bvp_pinn/pinn/losses.py `residual_scale` |
| growth 6e5 by eta = 6 when marching | III-D | docs/methodology/steps/37-stage-plan.md (tools/marching_growth.py) |
| 3 201-node mesh | III-E | src/bvp_pinn/pinn/estimate.py `estimate(n=3201)` |
| estimate floor 4e-6 to 7.5e-5 | III-E | docs/methodology/steps/47-newton-step-estimate.md |
| bars: score 1e-3, tail share 0.05, boundary 1e-8 | Table V | configs/pinn.json `selection` |
| pilot scores 4e-5 to 3e-4, failed 0.04 and above | III-E | configs/pinn.json `selection.note` |
| 13 pilot runs, three accepted | III-E | docs/pinn/IMPLEMENTATION_NOTES.md line 127 |
| rule date 24 November 2026 | III-E, Table V, Table VII | docs/pinn/PINN_PLAN.md section 3; configs/pinn.json `selection.note` |
| 40 units, 4 layers, 5 205 and 20 820 weights | Table IV, IV | configs/pinn.json `width`, `depth`; results/P4/summary.csv `parameters` |
| 2 000, 1 000 points, stretch 5, 618 in [0, 0.5] | Table IV, IV | configs/pinn.json; docs/methodology/steps/23-points.md (618 of 2 000) |
| windows 0, 0.5, 2, 6, 20 | III-D, Table IV | configs/pinn.json `windows` |
| 20 000 Adam (5 000 per stage), lr 1e-3 to 1e-4 | Table IV, IV | configs/pinn.json; docs/methodology/steps/38-adam.md |
| 5 000 L-BFGS, history 50, 260 LM | Table IV, IV | configs/pinn.json `lbfgs_iters`, `lbfgs_history`, `lm_iters` |
| weights every 1 000 steps, cap 1 000; replay 1.0 | Table IV, III-D, IV | configs/pinn.json `weight_every`, `weight_cap`, `replay_weight` |
| K: 10 000 rows, 5 205 columns | IV | docs/methodology/steps/43-levenberg-marquardt.md |
| pilot values never frozen (P2b, P3 never ran) | Table IV, IV, VI | configs/pinn.json `status`; docs/pinn/PINN_PLAN.md status line |
| Tesla T4, PyTorch 2.15.0, one thread, 27 Nov to 4 Dec 2026 | IV | results/P4/README.md; runs/main-run-P4/runs/*/meta.json (`gpu`, `torch` 2.15.0+cu132, `threads` 1) |
| LM step 4.3 s alone, up to 8.9 s shared | IV | results/P4/summary.csv `lm_seconds`/260 (Single 4.3; largest 8.9, Split seed with partner) |
| solve_bvp timing: six tolerances, five repeats, median | IV | results/P4/classical_timing.json |
| sign test p = 0.0625 | IV, V-C | 2 x 0.5^5; docs/reviews/FINAL_VERDICT_2026-12-05.md 4.1 item 3 |
| 71 tests pass | IV, Table VII | `uv run pytest -q` on 2026-12-05: 71 collected, 71 passed |
| 65 of 65 on Colab | Table VII | results/P4/campaign/logs/tests.log (65 dots, 2026-11-27) |
| commits e04e00d, 4322ac5 | IV | results/P4/README.md |
| dirty flag cause | IV | docs/reviews/FINAL_VERDICT_2026-12-05.md 4.1 item 5 (inference from tools/main_run.py:175) |

## Results

| Number | Where | Source |
|---|---|---|
| 20 runs, all accepted, all branch A | Abstract, V | results/P4/summary.csv `accepted`, `nearest_branch`; results/P4/failures.md "None" |
| boundary errors at most 3.3e-16 | V-B, VI, Table VII | results/P4/verification/checks.csv `max_boundary_numpy` (max 3.33e-16) |
| six wall values: medians and ranges per arm (x 1e-4) | Table VI, V | results/P4/summary.csv `wall_rel_*` without phi_0; figure-numbers fig_seeds; equals TB2 largest values |
| phi(0) medians and ranges per arm | Table VI, V, Abstract | results/P4/summary.csv `wall_rel_phi_0`; results/P4/wall_values.md (TB2) |
| field L2 medians and ranges | Table VI, Abstract | results/P4/summary.csv `max_field_rel_l2`; results/P4/accuracy.md (TB3) |
| residual mean square medians 6.7e-5, 2.2e-5, 2.0e-5, 9.7e-7 | Table VI | results/P4/summary.csv `mean_residual_mse` (median per arm) |
| R_f median 3.0e-4, others 1.5e-5 or less (Single) | V-A | runs/main-run-P4/runs/bvp-B0-*/metrics.json `residual_mse` (median R14 3.0e-4, R16 1.5e-5, R18 1.3e-5) |
| paired counts | Table VI, V-A, V-C | figure-numbers fig_seeds "paired wins"; results/P4/accuracy.md (TB3) |
| factor 12 and 1.8 between medians | V-C | Table VI medians: 6.8e-4/5.5e-5 = 12.4; 9.6e-5/5.5e-5 = 1.75, 2.2e-3/1.2e-3 = 1.8 |
| hours per run, alone or shared | Table VI | results/P4/summary.csv `wall_seconds`, `runs_at_once`; results/P4/cost.md (TX1); diagnosis captions FD8 (Single ran one at a time) |
| Split step times 0.27 s, 4.9 s | Table VI | results/P4/campaign/logs/timing-cuda-B1.json |
| Staged-S seed 4 alone 1.04 h | Table VI | results/P4/summary.csv (3 730 s) and runs/main-run-P4/runs/bvp-B3-s4-d351fa87/schedule.json (`max_runs_at_once` 1) |
| solve_bvp 1.2e-4 in 0.16 s, 2.1e-10 in 0.33 s | Table VI, V | results/P4/classical_timing.json rows tol 1e-3 and 1e-8 |
| interface weight at the cap in all seeds | V-A | runs/main-run-P4/runs/bvp-B1-*/history.csv `w1/w0` ended 998 to 999.7 (computed this session) |
| window error after Adam stages 0.12 to 1.6 | V-A | runs/main-run-P4/runs/bvp-B2-*, bvp-B3-*/metrics.json `windows_by_stage`, trained windows only (computed this session) |
| residual in [0, 0.5]: 0.05 to 0.41; outside at most 2.8e-3 | V-B, Fig. 4c | figure-numbers fig_error_eta (c), from pred_eval.npz `R` of the median-seed runs |
| f' from 0.39 to 0.05 within eta = 0.5 | V-B | results/P4/nodes.md (TB5): reference f' 0.38645 at 0, 0.04603 at 0.5 |
| phi error one sign in 20 of 20; size change median factor 1.7 | V-B | figure-numbers fig_error_eta (ratio median 0.58, so 1/0.58 = 1.7) |
| absolute wall error medians 4.1e-4 (phi(0)), 5.2e-4 (f''(0)) | V-B | results/P4/diagnosis/captions.md, "Numbers used in the text" |
| after Adam 0.62 to 8.6 | V-D | figure-numbers fig_time; results/P4/summary.csv `after_adam_wall_rel_max` |
| field error cut by 2.6 to 3.9 orders | V-D | results/P4/summary.csv `after_adam_max_field_rel_l2` / `max_field_rel_l2` (2.65 to 3.85, computed this session) |
| fastest run 2 590 s; ratio 1.6e4 | V-D | figure-numbers fig_time |
| slope 2.67, r = 0.99; theta(L) part largest in 20 of 20 | V-E | figure-numbers fig_phi, from results/P4/diagnosis/phi_budget.csv |
| largest score 8.9e-4; largest wall error 2.0e-2 | V-F | figure-numbers fig_acceptance; results/P4/summary.csv |
| estimate too low in 13 of 20, up to 6.3 (Staged-P seed 1); 6 of 10 staged runs above 2 | V-F, VI | figure-numbers fig_acceptance, from runs/*/metrics.json `wall` and summary.csv `estimate_score` |
| phi(0) estimate over truth 0.99 to 1.13 | V-F | figure-numbers fig_acceptance, from metrics.json `error_estimate.phi_0` |
| 16 of 20 would fail a 1e-3 bar on phi(0) | Table V, V-F | figure-numbers fig_acceptance (from summary.csv `wall_rel_phi_0`) |
| Newton polish 0.8 to 1.2 s, to the reference within 2.1e-10, move equals error to 2e-10 | V-F, Table VII | results/P4/verification/checks.csv `polish_seconds`, `polish_to_reference_wall_rel`, `polish_moved_wall_rel` against `true_wall_rel_max` |
| derivatives 6.0e-5 to 7.9e-5, floor 6.4e-5 | Table VII | results/P4/verification/checks.csv `derivative_mismatch`; floor.json |
| equations 3.1e-4 to 9.1e-3 | Table VII | results/P4/verification/checks.csv `solved_form_H_mismatch` |
| m 0.236 to 0.240 (runs) | Table VII | docs/reviews/RESULT_VERIFICATION_2026-12-04.md C5 (0.2356 to 0.2399) |
| 260 of 260 LM steps accepted | V-G | runs/main-run-P4/runs/*/meta.json `lm_accepted_steps` = 260 (all 20) |
| loss fell to 0.26 (Staged-S) to 0.53 (Staged-P) over last 60 steps | V-G | results/P4/diagnosis/lm_tail.csv `drop_last_60_steps`, arm medians |
| gradient not zero at final weights, three runs | V-G | docs/reviews/DESCENT_CHECK_2026-12-05.md section 4 |
| Spearman 0.90 | V-G | meta.json `lm_final_loss` against summary.csv `wall_rel_max` (0.904, computed this session); DESCENT_CHECK section 2 |

## Literature (author-reported)

All cells of Table I: notes/literature-table.md, with page locators in sources/literature/<folder>/analysis.md.

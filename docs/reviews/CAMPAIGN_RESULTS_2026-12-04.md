# Campaign P4 results: what we found, what it means, what is left

Date: 2026-12-04. Built from the 20 finished runs and the Colab evaluation in [results/P4/](../../results/P4/README.md). The tables TB2 to TB5 and TX1, the figures FB1 to FB8, FX1 and FX2 were made on Colab by the main run. The figures FD1 to FD9 are new, made here from the same saved files by [tools/diagnose_campaign.py](../../tools/diagnose_campaign.py). Nothing was trained here. Every number below comes from those files; author-reported numbers of other papers stay author-reported.

## 1. Short answer

- **All 20 runs finished and passed the declared acceptance rule.** All 20 ended on branch A, with boundary errors at rounding level (at most 3e-16).
- **Six of the seven wall values are within 1e-3 relative in every run**, and within 1.1e-4 in every B3 run. **φ(0) is the exception:** 0.45 % to 2.0 % off in B0, 0.05 % to 0.23 % off in B3 (FD1).
- **The φ(0) error has one clear cause.** φ's level is set only by the far condition at η = 20, so a small θ error at η = 20 shifts φ everywhere, and the wall φ error is 2.7 times the far θ error (r = 0.99, FD9).
- **Staged training wins.** B2 and B3 beat B0 in all 5 paired seeds, and B3 beats B2 in all 5 paired seeds, on both the wall error and the field error (TB3). By our rule G6 these are claims. B1 beats B0 in 4 of 5 seeds only, so "B1 helps" is not a claim.
- **The classical solver is far ahead.** solve_bvp reaches 1.2e-4 wall error in 0.16 s on one CPU thread; the best PINN run reaches 3.2e-4 after hours on a GPU (FX1, FD4). This matches what the honest-comparison papers found.
- **What limits the PINN is known but not fixed:** the step budget (the loss still falls at the last Levenberg-Marquardt step in every run, FD5), the slow θ tail at the far end (FD2, FD9), and the stiff wall layer, where the residual is 100 to 1000 times larger than elsewhere (FD6).

## 2. The five questions of the plan

PINN_PLAN section 7 lists the questions the results must answer. Rule G6: "arm X beats arm Y" only if it holds in all 5 paired seeds.

| Question | Answer | Evidence | All 5 seeds agree? |
|---|---|---|---|
| 1. Does B0 reach the reference wall values? Which term limits it? | Yes for six of seven: largest relative error over f″(0), θ(0), θ′(0), φ′(0), g′(0), χ′(0) is 2.0e-4 to 9.7e-4. φ(0) is 4.5e-3 to 2.0e-2 off. The momentum equation R14 has the largest residual (median MSE 9.9e-5, against 2.7e-6 or less for R15 to R18), and its residual is largest in the wall layer. φ(0) is limited by the θ error at the far end, through the far condition | TB2, FB3, FB6, FD1, FD6, FD9 | Yes, every B0 seed has φ(0) as its worst wall value |
| 2. Do separate window networks (B1) help near the wall? | Not consistently. B1 has a lower error than B0 in 4 of 5 seeds; in seed 0 it is worse on both the wall error and the field error. B1 uses 4 times the parameters (20 820 against 5 205), its interface weight sits at the cap of 1000, and its residual has spikes at every window edge | TB3, FB7, FD7 | No: "no consistent effect" |
| 3. Do B2 or B3 do better than B0, and which retention form is better? | Both beat B0 in 5 of 5 seeds. B3 (self-replay) beats B2 (physics replay) in 5 of 5. Median largest wall error: B0 1.2e-2, B2 2.2e-3, B3 1.2e-3; median field L2: 8.4e-3, 1.2e-3, 6.2e-4. But the staged Adam phase does not give accurate windows: after each stage, the window errors stay at 0.1 to 2 (FB5). The gain shows only after the common refine chain. So the data support "staging gives the refine chain a better start", not "the network keeps accurate windows" | TB3, FB5, FB7, FD4 | Yes |
| 4. Where is the error largest, and does the residual point to the same place? | No. The residual is largest by far in [0, 0.5] (median per arm 0.05 for B3 to 0.41 for B0, against medians of 2e-4 to 2e-3 in the other windows). The error, scaled by each field's size, is about the same in all four windows, and for B0 it is largest in [6, 20]. The largest single error is the near-constant φ shift, set at the far end | FB6, FD2, FD6, FD9 | Yes, same pattern in every arm |
| 5. How far is each arm from solve_bvp at equal wall time? | Very far. solve_bvp gives 1.24e-4 at tolerance 1e-3 in 0.16 s and 2.1e-10 at 1e-8 in 0.33 s, one CPU thread. The PINN medians are 1.2e-3 (B3) to 1.2e-2 (B0) after 0.72 h (B0, alone) to 4.2 h (B1, shared), on a T4. No PINN run reaches solve_bvp's loosest tolerance | TX1, FX1, FD4 | Yes |

## 3. What the new figures show

The closest papers in our review draw their results a certain way; [RESULT_FIGURES.md](../pinn/RESULT_FIGURES.md) maps FB1 to FB8 and FX1, FX2 to them. The new figures FD1 to FD9 answer "what is wrong, and where", which those figures do not. Each one follows a figure type from our literature where one exists.

| ID | Shows | Main finding | Form taken from |
|---|---|---|---|
| FD1 | Relative error of each of the 7 wall values in each of the 20 runs, heat map | φ(0) is the worst value in every run. B1 seed 2 is the best single run (all values at or below 3e-4) | Falkner-Skan Table 2, micropolar Table 1, every seed kept as in PINNacle |
| FD2 | Signed error of φ and θ along η, all runs; absolute against relative wall error | The φ error keeps one sign and nearly one size from η = 0 to 20: a shift. B0, B2, B3 shift up, B1 shifts down. φ(0)'s absolute error (median 4.1e-4) is close to f″(0)'s (5.2e-4), but \|φ(0)\| = 0.12, so its relative error is 30 times larger | Squeezing Fig. 15, Falkner-Skan Fig. 3a, drawn signed |
| FD3 | The run's own error estimate against the truth; residual against true error | The Newton-step estimate tracks φ(0) almost exactly, but the score does not use φ(0). For the four scored values the estimate is up to 6.3 times too low (B2 seed 1); it is too low by more than 2 times in 6 of the 10 B2 and B3 runs. The evaluation-grid residual follows the field error only loosely: slope 0.39, r = 0.76 on log axes | Acta Numerica survey (loss is not error, pp. 657, 687); overfitting paper Fig. 1d |
| FD4 | Error after Adam and final, against hours, with solve_bvp | After Adam every run is far from the solution: largest field error 0.8 to 7. In 18 of 20 runs branch B is the nearer one. L-BFGS and Levenberg-Marquardt bring every run to branch A and gain 2.6 to 3.9 orders | Pitfalls report Fig. 5; PINN against FEM Figs. 2, 4 |
| FD5 | Levenberg-Marquardt loss over its 260 steps, every run | Still falling at the end in every run: over the last 60 steps by a median factor of 0.26 (B3) to 0.53 (B2). The budget stopped training, not a convergence test | Micropolar Fig. 5, cylinder Fig. 4, every seed |
| FD6 | Largest scaled error and largest residual per window | Residual in [0, 0.5] is about 100 to 1000 times that of other windows; the error is not | Falkner-Skan Fig. 3; overfitting Fig. 3 |
| FD7 | B1's interface weight over Adam; residual at window edges | The weight ratio climbs in steps and reaches the cap of 1000 by Adam step 5 000 to 10 000 in all seeds, then stays there. B1's residual spikes at η = 0.5, 2 and 6 | NTK paper Fig. 8a; Falkner-Skan Figs. 3b, 4b |
| FD8 | Hours per run and seconds per LM step, alone or shared | Sharing the T4 about doubles the LM step: 4.3 s (B0) and 4.4 s (B3 seed 4) alone, 6.4 to 8.9 s shared. B1 seed 4 shows 4.7 s because its partner had finished before its LM phase. B3 seed 4 ran alone in 1.04 h; the other B3 seeds took 1.92 to 1.98 h shared | Micropolar Fig. 6; same-hardware rule of the PINN against FEM study |
| FD9 | The φ error at η = 20 split into the parts from the θ, φ′ and f errors there | The θ(20) part is the largest of the three in every run. The wall φ error is 2.7 times the θ(20) error, r = 0.99 | Ours; no paper in our review splits an error this way |

## 4. Where it goes wrong, and why

1. **φ(0), through the far end.** φ appears without a derivative only in R18 (κ/q·f·φ) and in the far condition φ′ + (m_p φ − (Nt/Nb) m θ)/q = 0 at η = L ([reference/equations.py](../../src/bvp_pinn/reference/equations.py) `far_conditions`). So the equations fix φ′ and φ″ along η, and the far condition fixes the level. The PINN meets the far condition exactly (exact mode), so any θ error at η = 20 moves φ(20), and that shift carries back to the wall almost unchanged (FD2a, FD9). With Nt/Nb = 3, the gain from the θ(20) error to the wall φ error is 2.7. θ itself decays slowly (θ ∝ q^(−m) with m = 0.24, θ(20) = 0.068), and its error grows toward η = 20 in every run (FD2b). This is a property of the problem and of how the far field is imposed, not of one arm.
2. **The acceptance rule did not see it.** The score uses f″(0), θ(0), θ′(0) and φ′(0) only, decided on 2026-11-24 before the campaign. The estimate it is built on gets φ(0) right (FD3b). Had φ(0) been in the score with the same bar of 1e-3, 16 of 20 runs would have been rejected: all 5 of B0, 4 of B1, 4 of B2, 3 of B3. We must not change the rule now and re-judge; we report φ(0) separately and say so.
3. **Adam does little; the refine chain does the work.** After 20 000 Adam steps the field error is still of order 1 (FD4). L-BFGS and Levenberg-Marquardt on the full problem then reach 1e-4 to 1e-2. This agrees with the Falkner-Skan and micropolar papers, which also need L-BFGS after Adam, and with the optimizer paper's case for second-order refinement. It also means the arms differ mainly in where they hand the refine chain its start.
4. **The step budget stops every run.** All 20 runs used all 260 Levenberg-Marquardt steps, and the loss was still falling (FD5). Pilots P2b and P3, which were to freeze the budgets, never ran. So every comparison is "at equal budgets". A larger budget could change the numbers and maybe the order of the arms.
5. **The wall layer is stiff.** The largest residual in [0, 0.5] is 0.03 to 1.8 over the 20 runs, against 3e-5 to 2.2e-2 in the other windows (FD6b). The coefficients there are large (1/q = 5 at the wall). But the error is not larger there (FD6a), so a small residual away from the wall does not mean a small error, and a large one at the wall does not mean a large wall error. This is the point the Acta Numerica survey and the overfitting paper make: the residual is not the error.
6. **B1's balance was set by our cap.** The gradient-norm rule wanted a larger interface weight than 1000 in every seed (FD7a). So B1's result depends on the cap we chose. Its residual spikes at the window edges (FD7b) show the interfaces are not fully closed.
7. **Times are not comparable as they stand.** B0 ran alone, B1 and B2 shared the GPU with a second run, B3 both ways (FD8). Only the B0 times and B3 seed 4 are alone times. TX1 marks this, but an alone time for B1 and B2 is still missing for the cost question.

## 5. Against the related work

Different problems, different metrics. None of these numbers is directly comparable to ours; they show where our results sit.

| Paper (our analysis) | Their problem | What they report (author-reported) | Seeds | Ours, closest measure |
|---|---|---|---|---|
| Hard-constrained Falkner-Skan PINN, 2026 ([analysis](../../sources/literature/falkner-skan-hard-bc-2026/analysis.md)) | One 3rd-order equation, 3 conditions, all built in, L = 12 | Wall shear error 6.7e-7, relative L2 of f′ 2.8e-6 (Table 2) | 1 | B3 median wall error without φ(0) 5.5e-5, f′ relative L2 4.6e-4. Theirs is about 100 times better on a much simpler problem with one seed |
| Squeezing flow PINN, 2026 ([analysis](../../sources/literature/squeezing-2026/analysis.md)) | 4th-order momentum, constant coefficients, 8 plain conditions | Best of 100 runs 9.3e-9; per-node mean errors about 1e-6 to 1e-5 (Tables 4 to 7) | 100 | Our node errors (TB5) are about 1e-5 to 2.5e-3: worse, on a problem with wall-singular coefficients and 12 conditions |
| Micropolar nanofluid PINN, 2026 ([analysis](../../sources/literature/micropolar-2026/analysis.md)) | Closest physics; 4 fields, 9 conditions, η up to 7 | Only wall shear checked: largest relative deviation 3.8e-5 against FEM (Table 1); training MSE about 1e-5 | 1 | Our f″(0): B3 median 5.5e-5, B0 6.8e-4. Similar order for B3, but we check all seven wall values and all fields |
| Stretching cylinder PINN, 2026 ([analysis](../../sources/literature/cylinder-nano-2026/analysis.md)) | 3 fields, simple decay conditions | L2 error 3.5e-3; per field 1.1e-4 to 2.4e-2; skin friction gaps up to 0.004 (Tables 1 to 7) | 1 | Our field relative L2: B0 8.4e-3, B3 6.2e-4. B0 is similar, B3 better |
| PINNacle benchmark, 2024 ([analysis](../../sources/literature/pinnacle-benchmark-2024/analysis.md)) | 22 PDE tasks | Vanilla PINN reaches 10 % L2 error on 10 of 22 tasks | 3 | All 20 of our runs are below 2.1 % on every wall value and below 1.2 % relative L2 on every saved field and derivative |
| PINN against FEM, 2024 ([analysis](../../sources/literature/pinn-vs-fem-2024/analysis.md)) | Poisson, Allen-Cahn, Schrödinger | PINNs did not beat FEM on solve time or accuracy; 1 to 3 orders slower | 10 | Same finding: solve_bvp is about 4 orders faster and more accurate (FX1) |
| PINN pitfalls report, 2022 ([analysis](../../sources/literature/pinn-pitfalls-report-2022/analysis.md)) | Flow benchmarks | 32 h of PINN training to match a 20 s finite difference run | single | 0.7 to 4.4 h of PINN against 0.16 s of solve_bvp |
| NTK failure view, 2022 ([analysis](../../sources/literature/ntk-failure-2022/analysis.md)) | Poisson, wave | Boundary weights rise fast, then stay nearly fixed (Fig. 8a); large weights can destabilise | 10 trials | B1's interface weight rises in steps to our cap and stays (FD7a) |

What these papers do not have, and our campaign does: twelve conditions (including a Robin and a nonlinear radiation condition) built into the output; one fixed case checked against a converged classical reference on every field and seven wall values; four training structures with five paired seeds each and every run kept; a reference-free acceptance rule declared before the runs; and a cost comparison with the classical solver on the same machine.

## 6. Did we reach the goal?

The research goal in [PRD.md](../plans/PRD.md) section 2: find out how well a PINN with η as its only input solves this BVP against the classical reference, and compare the basic structure (B0, B1) with knowledge retention (B2, B3).

| Part of the goal | Status | Evidence |
|---|---|---|
| Classical reference with convergence evidence (D1, D2) | Done before the campaign; the Colab reference equals ours to 1.4e-14 | reference/, results/P4/README.md |
| PINN arms B0 to B3, 5 seeds each | Done: 20 of 20 finished and accepted | summary.csv, failures.md ("None") |
| Error evaluation against the reference | Done: fields, wall values, residuals, report points | TB2 to TB5, FB1 to FB8 |
| Compare the structures | Done for this case and these budgets: staged training (B2, B3) beats a single network (B0); self-replay beats physics replay; window networks (B1) show no consistent effect | TB3, FB7 |
| Cost comparison with the classical solver | Done in direction (solve_bvp far ahead). Not clean in size: B1 and B2 have no alone times | TX1, FX1, FD8 |
| Figures FB1 to FB5, TB1, TB2, FX1, TX1 (PRD section 3) | Done, plus FB6 to FB8, FX2, FD1 to FD9 | results/P4/figures, results/P4/diagnosis |

So the goal as written is reached. What we can claim is narrower than "the PINN solves the BVP": it reaches about 1e-4 on most wall values and 1e-3 on the fields, φ(0) excepted, at a cost far above the classical solver.

## 7. What is still open

1. **Report φ(0) honestly.** Keep the declared rule and the 20 accepted runs. Add a sentence and FD1 or FD9 to the paper: φ(0) is the weak wall value, and why. Say that 16 of 20 runs would fail a 1e-3 bar on φ(0).
2. **Alone times for B1 and B2.** One run each alone on a T4 (or the timing step for B2) so the cost table compares like with like. B3 seed 4 (1.04 h alone) and B0 (0.72 h) are already alone. Fix the B0 `schedule.json` backfill in `tools/main_run.py` so TX1 shows 1 instead of "unknown".
3. **Say "at equal budgets" everywhere.** Every run stopped at the LM step limit. If there is GPU time later, one budget study (for example B0 and B3 with 2 or 4 times the LM steps, 5 seeds) would show whether the order of the arms holds. This is a new experiment and must be declared before it runs.
4. **The paper draft.** [docs/paper/main.tex](../paper/main.tex) still shows the pilot figure. It needs the campaign tables and a chosen set of figures: FB1, FB2 or FD2, FB7, FX1, FD4, FD9 carry the main story.
5. **B1's cap.** State that the cap set B1's interface weight. A run with another cap would be a new experiment, not part of this campaign.
6. **Not checked here:** why each run's `meta.json` says `dirty: true` while every session record shows a clean tree at session start.

# Is the work enough? Verdict on P4, our claims and the two far-end choices

Date: 2026-12-05. Question from the owner: the runs are complete; check the results, the code and our claims against the references and benchmarks, find flaws we do not know about, judge our two far-end choices (L = 20 instead of 10, and the asymptotic far conditions for θ and φ instead of zero at L), and give a final verdict. The supervisor said L can be 10 and θ, φ can be set to zero at the far end. This review builds on [CAMPAIGN_RESULTS_2026-12-04.md](CAMPAIGN_RESULTS_2026-12-04.md) and [RESULT_VERIFICATION_2026-12-04.md](RESULT_VERIFICATION_2026-12-04.md). Nothing was trained. Every solve below is the locked case (Eqs. 14 to 18, B1 to B12, the 22 values); only L and the far form change.

## 1. Verdict

- **The numbers are right for the problem we solved.** The PINN solutions are real solutions of the L = 20 problem, and the reference is converged. I recomputed every P4 error from the saved predictions: exact match with summary.csv. All 71 tests pass.
- **Both far-end choices can be defended, and our own data does it.** With θ(10) = φ(10) = 0, φ(0) is −0.429 against −0.120 for the η → ∞ problem, and θ(0) moves by 4.8 %. Our L = 20 reference is within 0.03 % for θ(0) and 0.18 % for φ(0).
- **The work is enough for a narrow paper, not yet for submission.** Three things block it: the supervisor must accept the far-end treatment (it changes every number), the paper draft is still the pilot version and has wrong lines, and two small runs are missing for the cost and repeat claims.
- **Do not switch the main result to L = 10 with zeros.** It would make the PINN look better against its own reference while it solves a problem far from the printed one.

## 2. The two far-end choices

### 2.1 What the supervisor's option does to the answer

Branch A, locked case. Relative distance from the η → ∞ limit in brackets. Limits from [reference/l_choice.md](../../reference/l_choice.md).

| Setup | f″(0) | θ(0) | θ′(0) | φ(0) | g′(0) | f(L) | χ′(0) |
|---|---:|---:|---:|---:|---:|---:|---:|
| L = 10, θ = φ = 0 at L (supervisor) | −4.0893 (2.7 %) | 0.2382 (4.8 %) | −1.2963 (2.9 %) | −0.4292 (258 %) | −2.7992 (2.5 %) | 0.2023 (4.8 %) | −2.388 |
| L = 10, asymptotic | −4.2064 (0.055 %) | 0.2503 (0.017 %) | −1.2591 (0.010 %) | −0.1185 (1.2 %) | −2.8729 (0.041 %) | 0.1914 (0.86 %) | −2.238 |
| **L = 20, asymptotic (P4)** | −4.2033 (0.017 %) | 0.2502 (0.030 %) | −1.2594 (0.018 %) | −0.1202 (0.18 %) | −2.8713 (0.016 %) | 0.1932 (0.033 %) | −2.009 |
| L = 160, θ = φ = 0 at L | −4.1557 (1.1 %) | 0.2453 (2.0 %) | −1.2745 (1.2 %) | −0.3078 (157 %) | −2.8413 (1.1 %) | 0.1976 (2.3 %) | −1.738 |
| L = 2 560, θ = φ = 0 at L | −4.1811 (0.55 %) | 0.2479 (0.95 %) | n/a | −0.2291 (91 %) | n/a | 0.1952 (1.1 %) | n/a |
| η → ∞ limit | −4.2040 | 0.25026 | −1.2592 | −0.11994 | −2.8718 | 0.19311 | no limit |

Sources: L = 10 to 160 from `reference/study.json` (`L_ladder`, `dirichlet_L_ladder`), confirmed today by fresh solves at tol 1e-8. L = 320 to 2 560 with zeros at L: one-off solves today with `bvp_pinn.reference.solver.solve_case` (far_field "dirichlet", tol 1e-8, each started from the previous L), not saved as a tool.

### 2.2 Why the asymptotic form is the right way to impose B10 and B11

1. **The printed condition is at infinity.** θ → 0 and φ → 0 as η → ∞. Zero at L and the asymptotic form are both ways to impose that at a finite L. Neither changes B10 or B11. The question is only which one is closer to infinity at the same L. The table answers it: about 100 times closer.
2. **The cause is κ = 0.2.** Every convective term in Eqs. 16 and 17 carries κ/q, so far out θ decays only as q^(−m), with m = 0.24. At η = 20 the solution still has θ = 0.068 and φ = 0.18 (φ changes sign near the wall). Zero at L = 10 pulls the whole tail down, and the wall values move with it.
3. **Both forms head to the same limit.** The zero-at-L ladder converges with order about 0.3 in L. Extrapolated from L = 640, 1 280 and 2 560, its limits of f″(0), θ(0), θ′(0), φ′(0), g′(0) and f(L) agree with the asymptotic-form limits to 7e-4 to 1.5e-3 (φ(0) is not yet in its asymptotic range). So the asymptotic reference solves the same problem, only much closer to infinity.
4. **Why papers use L = 10 with zeros.** In the usual curved-sheet papers the curvature parameter is large, so the convective term is strong and the tail is short. Our κ is 0.2, so that shortcut fails. Lentini and Keller (1980) is the standard method for this case. Our record also shows a published curved-sheet table with a domain-length error (status log, V11 entry before 2026-11-24).
5. **The risk is the wording.** The paper says "we replace B10 and B11 at η = L by ...". A reader can take that as a changed condition. Write "we impose B10 and B11 at η = L through their asymptotic form".
6. **Our choice has a cost.** The asymptotic condition ties φ's level to θ(20). That is the full cause of the PINN's φ(0) error: wall φ error = 2.72 × θ(20) error, r = 0.99 over the 20 runs (recomputed today). With φ(L) = 0, φ's level is pinned, so the PINN's φ(0) error against its own reference would likely fall. **[judgment, not run]** That is the reason the supervisor's option is tempting, and the reason it is not a fair trade: the error moves out of the PINN and into the problem.

### 2.3 L = 20 instead of 10

- With the asymptotic form, L = 10 is not bad: five wall values are within 5.5e-4. But φ(0) is 1.2 % off and f(L) 0.86 %, and below L = 20 the values swing through their limits, so a small error at L = 10 can be luck.
- At L = 10 the L error of φ(0) (1.2 %) would be as large as the PINN's own φ(0) error (B0 median 1.2 %). It would hide the PINN result against η → ∞.
- The PINN cost difference is small: LM step 19 s at L = 10 against 24 s at L = 20 on one CPU thread (estimate in l_choice.md, not measured).
- So L = 20 is defensible. Say plainly that it is our judgment and that its first rule (1e-4 agreement with the next L) fails for φ(0) (3.9e-4).
- **χ has no right L.** Eq. 18 as printed has no decaying χ, so χ → 0 at infinity cannot hold for any choice. χ′(0) is −2.39 (L = 10, zeros), −2.24 (L = 10, asymptotic), −2.01 (L = 20) and −1.08 (L = 160). Supervisor question 9 is still open, and it matters: the supervisor's option changes χ′(0) by 11 % to 19 %.

### 2.4 What to tell the supervisor

"With θ(10) = φ(10) = 0, φ(0) is −0.43, but the η → ∞ problem gives −0.12; θ(0) moves by 4.8 % and f″(0) by 2.7 %. Even at L = 2 560 the zero form is still 1 % off in θ(0) and 91 % in φ(0), because θ and φ decay only like (η + κ)^(−0.24) when κ = 0.2. The asymptotic form at L = 20 is within 0.03 % for θ(0) and 0.18 % for φ(0). It imposes the same printed condition, θ, φ → 0 at infinity. We can give both reference sets; the code has both modes."

If the supervisor still wants L = 10 with zeros, run it as a new declared experiment next to P4, never in place of it. It needs a reference folder at L = 10, a PINN exact layer with θ(L) = φ(L) = 0, and a decision on the guard that ties the PINN's L to the reference's L (AGENTS.md section 3).

## 3. What proves the result

| Layer | Evidence | Strength |
|---|---|---|
| Right equations | Transcription checked against the source images, a SymPy copy and an independent transcription (2e-16) | Strong for copying; says nothing about the physics |
| Right reference | solve_bvp, Runge-Kutta shooting and the C++ box scheme agree to 1e-10; GCI at most 4.9e-7 for every wall value; boundary errors 4.4e-16; L error measured | Strong |
| PINN solutions are genuine | solve_bvp started from each PINN solution goes to reference A and moves exactly the reported error (C4); boundary errors 3.3e-16; branch A in 20 of 20 | Strong. No paper in our review has this check |
| Our numbers are right | Recomputed today from saved predictions: largest difference from summary.csv is 0.0 | Strong |
| Fair comparison | No reference in training (test), rule declared before the runs, every run kept, seeds paired | Strong |
| External benchmark | None exists for this exact case. The supervisor's draft validates its MATLAB code against published papers at other values (its Table 3), but gives no number for this case | **Missing** |

## 4. Flaws and problems

### 4.1 New today

1. **The paper draft understates the far-end effect.** It says zero at η = 10 "shifts the wall values by up to 5 %". φ(0) moves by a factor of 3.6 (258 %). Fix this line; the true number is our strongest argument.
2. **The paper draft is still the pilot version.** The abstract says the comparison is pending, the table of campaign questions (`tab:plan`) has every measured cell "pending", and the results are two pilot seeds at 1 000 points. It also says the wall values change by at most 7e-5 per doubling of L from L = 20, but φ(0) changes by 3.9e-4.
3. **5 of 5 seeds is not significance.** A two-sided sign test on 5 of 5 paired seeds gives p = 0.062. B3 against B0 is a large and consistent effect (median ratio 9, ranges do not overlap), but do not call it significant. B3 against B2 (ratio 1.8) is the weakest of the three claims.
4. **"Largest wall error" is φ(0) in every run.** So TB3's wall column ranks the arms by φ(0). On the six other wall values the B0, B2, B3 order is the same, but B2 against B1 is 3 of 5.
5. **The `dirty: true` flag is explained.** The Colab reference step solves the reference again and rewrites tracked data files (reference/, engine/out/*.csv), so `git status` is not empty when training starts. The code-only check ([tools/main_run.py:175](../../tools/main_run.py#L175)) found no code change in any session (`start.json`: `code_changes` empty). Benign; record it in results/P4/README.md. **[inference from the code]**
6. **No external benchmark.** Reviewers in this field expect a code-validation table against published results, as the supervisor's own draft has. Our rule forbids solves at other values (AGENTS.md section 3), so we cannot make one. Our answer is three independent solvers and an independent transcription. The team and the supervisor should agree that this is enough before submission.

### 4.2 Already on record, still open

7. Every run stopped at the 260-step LM limit with the loss still falling. All comparisons hold "at equal budgets" only.
8. φ(0) is not in the acceptance score; 16 of 20 runs would fail a 1e-3 bar on it. The estimate is up to 6.3 times too low on the scored values.
9. B1 and B2 shared the GPU; no alone times, so the cost table is not like for like.
10. A repeat on the GPU is not tested.
11. Staging gains show only after the refine chain; the Adam-phase windows are not kept (window errors 0.1 to 2).
12. B1's interface weight sat at our cap of 1 000, so B1's result depends on the cap.
13. The training path and the acceptance bars came from pilots run with the reference known.

## 5. Against the usual criteria

| Criterion | Status |
|---|---|
| Problem stated and fixed | Met |
| Code verification (equations solved right) | Met, strong |
| Solution verification (mesh and domain error) | Met. Mesh error 5e-7; domain error measured and reported (φ(0) 1.8e-3) |
| Validation against an external benchmark | Not met for this case (by rule) |
| Reproducible | Mostly. Code, configs, hashes and session records kept. GPU repeat not tested |
| Fair, declared comparison | Met |
| Statistics | Descriptive only, n = 5. State p = 0.062 if a test is asked for |
| Claims match evidence | The review docs do. The paper draft does not yet |
| Physical meaning | Not claimed (supervisor, 2026-11-19). χ has no decaying solution as printed |

## 6. What we can claim, and what we cannot

| We can claim | We cannot claim |
|---|---|
| A PINN with all twelve conditions built in reaches a verified classical reference of the fixed case at L = 20: about 1e-4 on six wall values (B3 median 5.5e-5), 1e-3 on the fields, φ(0) 0.05 % to 2 % | That the PINN is faster or more accurate than solve_bvp (it is about 4 orders slower and less accurate) |
| Staged training beats one network in all 5 paired seeds at equal budgets | That the difference is statistically significant, or that it holds at larger budgets |
| The far field of this problem decays as a power, so zero at a short L is wrong by up to 5 % (φ(0) by a factor of 3.6) | That the results have converged in training budget |
| A reference-free Newton-step estimate tracks the error and caught the wrong pilot runs | That χ′(0) is a physical result (it is a number of the L = 20 problem) |

## 7. Next, in order

1. Take the table of section 2.1 to the supervisor and settle the far-end treatment and question 9 (χ) before writing more.
2. Rewrite the paper from P4: fix the "up to 5 %" line and the 7e-5 line, and change "replace B10 and B11" to "impose B10 and B11 through".
3. The two small runs already ranked in RESULT_VERIFICATION section 5: B2 alone on a T4, and a repeat of B0 seed 0.
4. Only if the supervisor asks: L = 10 with zeros as a new declared campaign, reported next to P4.

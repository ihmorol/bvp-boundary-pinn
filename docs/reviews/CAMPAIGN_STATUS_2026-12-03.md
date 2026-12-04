# Campaign P4: status after five Colab GPU sessions

Note of 2026-12-04: all 20 runs have since finished and been evaluated. The final results are in [CAMPAIGN_RESULTS_2026-12-04.md](CAMPAIGN_RESULTS_2026-12-04.md); this file stays as the record of 2026-12-03.

Date: 2026-12-03. Read from the shared Drive folder `bvp-boundary-pinn/main-run-P4` (run folders, `steps/`, `logs/`, seven `environment-*.json`). Nothing was trained or evaluated for this review. The wall values below were compared with reference A only to check the runs (AGENTS.md section 3); the official evaluation has not run, because it starts after the last run.

## 1. Where the campaign stands

13 of 20 runs are finished: B0 seeds 0 to 4, B1 seeds 0 to 4, B2 seeds 0 to 2. Left: B2 seeds 3 and 4, B3 seeds 0 to 4.

| Session (start) | Device | Runs at once | What happened |
|---|---|---|---|
| 11-27 12:37 | CPU | 2 | Ended before any training; a GPU session started 8 minutes later |
| 11-27 12:45 | T4 | 1 | Tests, reference, dry run, timing, B0 seeds 0 to 4 (0.72 h each). B1 seed 0 cut after about 50 min |
| 11-27 19:39 | T4 | 2 | New code (4322ac5). B1 seeds 0 and 1 (4.2 h each) |
| 12-02 13:49 | CPU | 2 | Nothing started: a B1 run on CPU was expected to take longer than the 4.5 h limit |
| 12-02 14:34 | T4 | 2 | B1 seeds 2 and 3 (4.4 h each) |
| 12-03 03:39 | T4 | 2 | B2 seed 0 (03:39 to 05:28). B1 seed 4 ran beside it and was cut when the session ended early (inferred: run order, and B2 seed 0's schedule.json says two at once from 03:39) |
| 12-03 07:01 | T4 | 2 | B1 seed 4 (3.9 h), B2 seeds 1 and 2 (1.75 h each) |

Every finished run trained on a Tesla T4 with torch 2.15.0+cu132, float64, the same commit's training code (e04e00d and 4322ac5 differ only in scheduling, evaluation, tools and docs). No run trained on the CPU. Every run folder has its model, history, points, error estimate and verdict.

## 2. What the runs say

**All 13 runs pass the acceptance rule** and all reached branch A: m between 0.2356 and 0.2399 (reference 0.2390), tail share at most 0.0092 (bar 0.05), largest boundary error at most 3e-16.

Wall values against reference A. Largest relative error over f″(0), θ(0), θ′(0), φ′(0), χ′(0), from each run's own self check. φ(0) and g′(0) are not in the self check, so they are not in this table.

| Seed | B0 | B1 | B2 |
|---|---|---|---|
| 0 | 2.0e-4 | 2.5e-4 | 4.9e-5 |
| 1 | 9.7e-4 | 1.3e-4 | 8.9e-5 |
| 2 | 6.8e-4 | 2.1e-5 | 9.6e-5 |
| 3 | 7.0e-4 | 3.0e-4 | pending |
| 4 | 4.2e-4 | 1.9e-4 | pending |

Read with care. These are 5 of the 7 wall values, before the official evaluation, at equal step budgets. B1 is below B0 in seeds 1 to 4 and above it in seed 0, so by rule G6 "B1 beats B0" does not hold on this measure. B2 is below B0 in the three seeds it has so far.

## 3. What could challenge the research

| Finding | Evidence | Why it matters | Suggested response |
|---|---|---|---|
| φ(0) is probably much less accurate than the scored wall values | The error estimate of each run gives φ(0) relative errors of 3.6e-4 to 2.1e-2 (B0 seed 1: 2.1e-2), against 1.4e-5 to 8.9e-4 for the scored values. The score does not include φ(0) (`SCORE_KEYS` in pinn/estimate.py). The reference itself moves φ(0) by 3.9e-4 from L = 20 to 40 | A claim such as "the PINN reaches the reference wall values" may fail for φ(0) | Let the evaluation measure φ(0) against the reference (TB2 does). Keep the declared rule for the main claim; report φ(0) separately. Adding φ(0) to the rule now would be a change after seeing results and must be reported as one |
| The acceptance estimate can be 5 times too optimistic | Score divided by the true error above: 0.16 and 0.22 (B2 seeds 1, 2), 0.62 to 0.92 (B0), 1.24 to 2.63 (B1) | The rule accepts runs without the reference. So far no accepted run is above the 1e-3 bar (largest 9.7e-4), but B0 seed 1 is close | Report the score next to the true error for every run (TB3 has the columns) |
| B1's interface weight sits at its cap | Weights 1 / 1000 in all five B1 runs; `weight_cap` is 1000 | The gradient-norm rule wanted more; our cap, not the rule, set B1's balance | State it in the method; a reviewer may ask how B1 does with another cap |
| Every run stopped at the Levenberg-Marquardt step limit | 260 of 260 steps accepted in all 13 runs; B1 seed 4's loss still fell from 7.3e-6 to 1.1e-6 over the last 120 steps | Accuracy is limited by the budget, not converged. Arms are compared at equal budgets, which is fair, but a larger budget could reorder them. The budgets are still pilot values (P2b and P3 never ran) | Say "at equal budgets" in every comparison |
| The equations are not met to 1e-3 everywhere | 24 % to 45 % of the training points have a largest residual above 1e-3 (`failure_share`) | Accurate wall values with large residuals in places; FB6 will show where | Report FB6 as it is |
| Run times are not comparable as they stand | B0 ran alone; B1 and B2 ran two at once. B1's Adam step took 486 to 519 ms shared against 268 ms measured alone; its LM step 8.1 to 8.9 s against 4.9 s | The cost question (PINN_PLAN section 7, question 5) would be biased against the shared arms | Use times measured alone for cost: the timing step has B0 and B1; B2 and B3 need one alone measurement each |
| B0 has no `schedule.json` | Runs written later by the backfill only if every earlier session ran one at a time; the stopped CPU session of 11-27 12:37 recorded 2 | TX1 would show "unknown" for B0 although its per-step times (54 to 56 ms) match the alone timing (54 ms) | Fix the backfill to look only at sessions on the same device; small change in tools/main_run.py |
| Part of the campaign log is missing | `logs/campaign.log` has no lines from the sessions of 11-27 12:45 and 12-03 03:39, although their environment files and usage lines exist | Lines written just before Colab cut a session never reached Drive. Run folders are complete, so no result is lost; only the session story is incomplete | None needed for results; this file records the sessions |

## 4. Two runs at once on Colab: what it gave

Less than estimated. Each B1 run took 1.7 to 1.9 times as long with two at once, so two at once finished about 1.05 to 1.15 times the work of one at a time, not the 1.2 to 1.8 estimated on 2026-11-28. The usage lines show why: the GPU was busy 77 % to 100 % of the time and the CPU load was 2.4 to 2.8 on 2 CPUs. The free GPU memory (0.6 to 4.5 GB used of 15) never was the limit: the T4's float64 speed and Colab's 2 CPUs were. Two cut runs were lost: B1 seed 0 (about 50 min) and B1 seed 4 (in the 12-03 03:39 session).

## 5. Free GPUs instead of switching Google accounts

Colab cannot borrow a GPU from another free cloud. It can connect only to a local runtime or to a Google Cloud VM, which costs money ([Colab local runtimes](https://research.google.com/colaboratory/local-runtimes.html), [Colab marketplace VMs](https://research.google.com/colaboratory/marketplace.html)). The useful free option is to run the same pipeline elsewhere.

| Service | What it gives (source) | Fit for us |
|---|---|---|
| Kaggle Notebooks | T4 x2: two Tesla T4, 4 CPU cores, 29 GB RAM; 12 h per session; 20 GB of saved output; "Save Version" runs in the background ([Kaggle docs](https://www.kaggle.com/docs/notebooks), read 2026-12-03). About 30 GPU hours a week, reported by third parties ([fastero](https://fastero.com/blog/kaggle-gpu), [dev.to](https://dev.to/amrendra_singh_c700783152/kaggle-gpu-free-limit-what-you-get-and-how-to-use-it-f8i)). Kaggle's page still lists a P100; 2026 sources say it was retired on 2026-09-15 | Best. Same GPU model as all 13 runs, so times and rounding stay comparable. One run per T4 with 2 CPUs each runs about as fast as alone on Colab. Needs a phone-verified account for GPU and internet |
| Lightning AI | Free credits; sources disagree on the hours (about 22 to 50 T4 hours); the free Studio restarts every 4 h ([pricing](https://lightning.ai/pricing), [modal](https://modal.com/resources/best-free-cloud-gpu-tiers)) | Same 4-hour problem as Colab |
| SageMaker Studio Lab | T4, 4 h per day, after an approved request ([aifree.dev](https://aifree.dev/learn/free-gpu-for-ai)) | Too short |
| Colab CPU | Allowed, but B0 to B2 trained on the T4 | Mixes devices in the time comparison |

Estimate for Kaggle (not measured there): B2 alone on a T4 about 1.0 h (1.75 h shared divided by the 1.8 slowdown seen in B1), B3 assumed similar. Seven runs on two T4s: four rounds, about 4 h, plus about 10 min of setup and 15 to 30 min of evaluation. One Kaggle session of 12 h is enough.

## 6. Next steps

1. Build a Kaggle version of the notebook: read `main-run-P4` from a Kaggle dataset, give each run its own T4 (one run per GPU, so two at once on T4 x2), run in the background with "Save Version", and save `main-run-P4` to the output. Fix the B0 backfill in the same change. Training code stays unchanged; the main run checks it again.
2. Run the 7 runs left on Kaggle. Copy the new run folders back to Drive.
3. Run the evaluation (the main run's evaluate step) on all 20 runs. Then decide, with the numbers, how to report φ(0), B1's capped weight and the budget limit.
4. For the cost question, time B2 and B3 alone once on a T4 (a few minutes with the timing tool), so every arm has an alone time.

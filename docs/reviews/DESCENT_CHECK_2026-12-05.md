# Was training stuck in a local minimum? (campaign P4, 2026-12-05)

Question: did gradient descent stop in a local minimum, so that the P4 solutions sit in a wrong valley? Checked from the saved files of all 20 runs (`history.csv`, `meta.json`, `stage*.pt`, `model.pt`, `points.npz`) and the two references at L = 20. Nothing was trained and nothing in `runs/` or `results/` was changed. Scripts and raw output are in the session scratchpad and are not kept.

## Short answer

No. Every optimizer stopped on its step budget, not because it stalled. Every run ends in branch A's valley, and the error falls with the loss in the same way in all 20 runs. What the runs show is slow progress in a flat, badly scaled valley, and an unfinished budget. That is not the same as a local minimum, and the fix is different: more steps or better conditioning, not a new start.

## 1. Why each optimizer stopped

| Optimizer | Stop | Loss near the end | Reading |
|---|---|---|---|
| Adam (all stages) | step budget | the stage's last value is its lowest in every stage of every run; median of the last 10 % is 0.39 to 0.90 of the median 20 % earlier | still falling |
| L-BFGS, log scale | evaluation cap 6 250 (15 runs); 5 000-iteration cap (B1, 5 571 to 5 811 evaluations) | last 1 000 evaluations cut the loss by a factor 0.75 to 1.00; B2 seed 0 flat at 4.94e-3 from 5 000 to 6 250 | slowing, one run flat |
| Levenberg-Marquardt, balanced scale | `max_iter` (260) in 20 of 20 | 260 of 260 steps accepted in every run, loss falls at every step, last 20 steps cut it by 0.36 to 0.90 | still falling |

At a local minimum with a nonzero loss, Levenberg-Marquardt steps stop gaining: steps are rejected and the damping μ grows. Here no step was rejected in any run, and μ ended small (9e-6 to 3e-3), within a factor 5 of its smallest value in the run. The quadratic model was still trusted when the budget ran out.

## 2. The valley is the right one

- All 20 runs end on branch A. solve_bvp started from each PINN solution converges to reference A and moves exactly the reported error (RESULT_VERIFICATION_2026-12-04).
- The problem at L = 20 has a second solution, branch B, so the loss has at least two zero points. No run was ever near B (table below).
- Across the 20 runs the error follows the final loss: Spearman 0.90 for the largest wall error, 0.90 for φ(0), 0.93 for the largest field L2 error, all with a log-log slope near 0.55. Error ∝ √loss is what a nondegenerate solution gives, because the loss is a squared residual. A run in a wrong valley would sit off this line, with a low loss and a large error. None does.

### The "nearer branch B after Adam" tag is misleading

FD4 says 18 of 20 runs were nearer branch B after Adam. That tag (`nearest_branch` in `evaluation/evaluate.py`) compares θ alone by relative L2. After Adam, θ was far from both branches, and B's θ has a much larger norm, so any wrong θ looks relatively closer to B. The other fields say the opposite:

| After Adam, 20 runs | to branch A | to branch B |
|---|---|---|
| f, relative L2 | 0.05 to 0.83 | 11 to 33 |
| θ, relative L2 | 0.16 to 7.1 | 0.75 to 1.84 |
| f″(0) | −2.0 to −5.2 (A: −4.20) | (B: −6.95) |
| m = Pr κ f(L)/(1 + Nr A³) | 0.12 to 0.36 (A: 0.239) | (B: −0.006) |

So after Adam every run was on A's side, with θ still poor. Adam ended far from any solution (wall error 0.6 to 8.6 relative) because its budget ran out, not because it found B. The FD4 title and caption should say "far from both branches", or the tag should use f as well.

## 3. What is real: a flat, badly scaled valley

- L-BFGS slowed to almost nothing in the B1 and B2 runs (factor 0.83 to 1.00 per 1 000 evaluations at the end). Levenberg-Marquardt then cut the balanced loss by 3 to 4 orders from the same point. A first-order method stalls in a long, flat valley; a Gauss-Newton method does not. This is ill-conditioning, not a dead end.
- Levenberg-Marquardt itself slowed in 17 of 20 runs. Median fall per step for B0, B1 and B2 went from 0.010, 0.014 and 0.027 decades (steps 100 to 160) to 0.007, 0.006 and 0.005 (steps 200 to 260). B3 held at about 0.007 to 0.010. This is linear convergence that is getting slower, so somewhere below there is a floor set by the network (5 205 weights) and the 2 000 points. The runs do not show how far it is.
- If error ∝ √loss holds, cutting the φ(0) error tenfold needs the loss 100 times lower: at the end-of-run rates that is about 200 to 430 more LM steps (0.3 to 0.9 hours per run on a T4). This is a lower bound, because the rate is falling.
- The two scales disagree at the end. During LM the log-scale loss (L-BFGS's objective) went up in 12 of 20 runs. All of the rise is R14 (the f equation) beyond η = 6, where the log scale multiplies by up to q⁴ ≈ 1.7e5 and the balanced scale does not. Near the network's limit, the weighting decides where the leftover residual goes. The f field error stays small (relative L2 about 2.6e-4 in B3 seed 0), so this does not hurt accuracy.

## 4. Probe at the final weights

Three one-network runs: the best (B3 seed 0), the worst (B0 seed 1), and the run whose L-BFGS went flat (B2 seed 0). Computed at the saved final weights, on the 2 000 training points and the balanced scale (LM's own objective). J is the 10 000 × 5 205 Jacobian of the residual rows, r the residual, s the singular values of J. The loss computed here equals the one in meta.json to all printed digits.

| At the final weights | B3 s0 | B2 s0 | B0 s1 |
|---|---:|---:|---:|
| loss | 8.19e-9 | 1.42e-7 | 2.89e-6 |
| relative gradient, \|J′r\| / (s_max \|r\|) | 0.14 | 0.08 | 0.11 |
| loss share outside every direction the weights can move | < 1e-4 | < 1e-4 | < 1e-4 |
| weight directions with s/s_max above 1e-8 (of 5 205) | 114 | 116 | 95 |
| loss share along directions with s/s_max from 1e-8 to 1e-4 | 0.97 | 0.99 | 0.99 |
| one more LM step at the run's own μ: loss change | −3.6 % | −0.8 % | −1.8 % |
| that step: actual fall / predicted fall | 0.61 | 0.57 | 0.62 |
| that step: φ(0) relative error | 5.0e-4 → 4.8e-4 | 8.9e-4 → 8.8e-4 | 2.0e-2 → 2.0e-2 |
| the same step with 100 times less damping: loss | 3.4e-4 | 1.8e-2 | 1.2e-1 |

Reading:

- At a local minimum with a nonzero loss, the gradient is zero and the residual is at right angles to every direction the weights can move. Here the gradient is 8 to 14 % of its largest possible size, and almost all of the residual lies along directions the weights can move. So these end points are not stationary points.
- Those directions are very flat: 97 to 99 % of the loss sits where s/s_max is between 1e-8 and 1e-4. Removing it needs a long step along them, and then the linear model fails: with 100 times less damping the loss jumps by 4 to 5 orders. So LM has to keep μ large, and each step removes only 1 to 4 % of the loss. This is the slow, still-falling LM tail of section 1.
- Only about 100 of the 5 205 weight directions change the residual by more than 1e-8 of the strongest one. Most weights are nearly invisible to the residual, which is normal for an over-parameterized network and is the source of the bad conditioning.

## What to say

- Can say: no run stopped in a local minimum. Every run ended on its budget in branch A's valley, with the loss still falling and the error falling with it. At the final weights the gradient is not zero, and one more LM step still lowers the loss and the φ(0) error.
- Can say: the training is ill-conditioned; L-BFGS stalls and LM slows, which is why the refine chain needs a second-order method.
- Cannot say: the runs reached the network's best possible accuracy. The floor is not measured.
- Fix: FD4's title "18 of 20 runs nearer branch B" (see section 2).

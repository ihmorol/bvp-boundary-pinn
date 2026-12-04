# Speaking notes: the one-page methodology overview

For the meeting on 2026-11-28. The page: [bvp-methodology-overview.pdf](figures/bvp-methodology-overview.pdf) ([PNG](figures/bvp-methodology-overview-preview.png), [SVG](figures/bvp-methodology-overview.svg)). It sits between the [compact page](figures/bvp-methodology-compact.pdf) (13 steps plus all equations) and the [six-page version](figures/bvp-methodology-detailed.pdf) (72 steps). It shows every training step in 21 numbered boxes and no equations.

Walk it group by group, top to bottom. One or two lines per box is enough. Every number comes from `configs/pinn.json`, `configs/reference.json` or the code; the [step files](steps/README.md) have the detail and the code lines.

## Where we stand

- The classical reference is built and verified.
- The PINN code is complete and tested (64 tests). B0 reached reference A in two pilot seeds.
- B1, B2 and B3 have only had dry runs. The 20-run campaign has not run, so the page shows no results.

## 1 · Fixed problem

1. **Fixed case.** The 22 parameter values are locked and read-only. Eqs. 14 to 18 and B1 to B12 are used exactly as given. The code refuses any other value.
2. **Unknowns.** Five fields, f, g, θ, φ and χ, each a function of η alone. So the network has one input and five outputs.
3. **Domain 0 to L = 20.** The wall is at η = 0 and the far end at L = 20. For θ and φ the far conditions take the asymptotic (decaying) form, because they decay only slowly.
4. **Shared equation code.** The equations and conditions are written once in code, checked against a SymPy copy, and used by both the reference and the PINN.

## 2 · Reference

5. **solve_bvp.** The problem as 12 first-order ODEs, solved with SciPy solve_bvp. Tolerance down to 10⁻⁸ and L up to 160, to see that the answer settles.
6. **Cross-checks.** Runge-Kutta shooting and our C++ box scheme agree with solve_bvp to about 10⁻¹⁰.
7. **Reference A.** A branch search finds two solutions. A is the one where θ and φ decay at the far end. It is used only to test the PINN after training, never in training.

## 3 · PINN model

8. **Training points.** 2 000 values of η in [0, 20], denser near the wall where the fields change fastest. The equations are enforced at these points. 1 000 more points are kept apart; they only measure the loss and never enter a gradient.
9. **Network.** One input, η, and five outputs. η is log-scaled first, then 4 tanh layers of 40. Training starts from a smooth guess profile.
10. **Exact conditions.** B1 to B12 are built into the output (a TFC layer), so they hold exactly for any weights. That includes the nonlinear ones, B4, B10 and B11.
11. **Physics loss.** The residuals of Eqs. 14 to 18 at the training points. Taylor-mode differentiation gives all derivatives up to fourth order in one pass. The loss is the mean of the scaled squared residuals. No reference data goes in.

## 4 · Train each run

12. **Four arms × 5 seeds.** B0 is one network on the whole domain. B1 is four window networks with a continuity term at the joins. B2 and B3 train one network window by window and keep the earlier windows with physics replay (B2) or with the network's own earlier outputs (B3). Seeds 0 to 4, paired across arms.
13. **Adam.** 20 000 steps on the log residual scale, learning rate falling from 10⁻³ to 10⁻⁴. A non-finite loss stops the run, and the stop is recorded as a result.
14. **L-BFGS.** 5 000 iterations on the log residual scale, all points, the same for every arm.
15. **Levenberg-Marquardt.** 260 damped Gauss-Newton steps on the balanced residual scale. In the B0 pilots this stage did most of the accuracy work.
- **Monitor loss lower?** After each refine stage (14 and 15), if the loss on the monitor points did not fall, that stage is undone.

## 5 · Acceptance

16. **Self check.** Without the reference, the run checks that θ and φ decay at the far end and that θ has no constant offset there.
17. **Newton-step estimate.** One Newton step of the C++ solver, started from the PINN answer, estimates the PINN error at the wall. It must be at most 10⁻³.
- **All hold?** The rule was fixed before any campaign run and uses no reference. Rejected runs stay in every table, and no seed is re-run for a better result.

## 6 · Test and report

18. **Test against A.** After all 20 runs, every run is compared with reference A at the reference's own 4 001 points (not the 2 000 training points: the trained network can be read at any η): errors in the fields, the wall values and the residuals.
19. **Retention and cost.** The error per window (do B2 and B3 keep the earlier windows?), after Adam and at the end. And the cost against solve_bvp at equal error.
- **Same in all 5 seeds?** A claim that one arm beats another needs all 5 paired seeds. Otherwise we report no consistent effect.
20. **Report.** Tables and figures, and every failure with its cause.

## 7 · Main run

21. **Colab notebook.** One notebook runs it all in order: tests, reference, dry run, timing, the 20 training runs and the evaluation. Everything is saved to Google Drive, and it resumes after a disconnect.

## Open points to raise (not on the page)

1. **Far end at L = 20, asymptotic form.** θ and φ decay only as a power of η, so setting them to zero at a finite η shifts the wall values by several percent. We impose asymptotic conditions at L = 20 instead (Lentini and Keller, 1980). The wall values are then within 1.6 to 3.3 × 10⁻⁴ (relative) of the η → ∞ values, φ(0) within 1.8 × 10⁻³. Is this acceptable?
2. **Target branch A.** On a finite domain two solutions meet all conditions. In branch B, f(∞) < 0, so θ cannot decay to zero. We use branch A. Do you agree?
3. **Training budgets.** 2 000 points, 20 000 Adam steps, 5 000 L-BFGS iterations, 260 Levenberg-Marquardt steps, the window edges and the replay weight are pilot values, not yet fixed. The full campaign is worked out at about 20 hours on a T4 GPU (13 to 30 hours, not measured). Is that budget fine, or should the first campaign be smaller?

Sources: [SPEC_reference_solutions.md](../reference-solver/SPEC_reference_solutions.md) section 8, [L_STUDY.md](../plans/L_STUDY.md), [questions-for-supervisor.md](../problem/questions-for-supervisor.md) questions 7 and 8, and the [step files](steps/README.md).

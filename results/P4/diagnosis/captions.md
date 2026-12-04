# Diagnosis figures, campaign P4

Built by `uv run python -I tools/diagnose_campaign.py`. Data in the CSV files next to the figures.

## FD1: Wall error map

Relative error of the seven wall values against reference A for all 20 runs. φ(0) is the darkest column in every arm. The acceptance score uses only the four starred values. Form: the per-case error tables of the Falkner-Skan paper (Table 2) and the wall tables of the micropolar paper (Table 1), drawn per run as PINNacle keeps every seed.

## FD2: φ error is a shift

(a, b) PINN minus reference for φ and θ along η in every run. The φ error keeps one sign and almost one size from the wall to η = 20. (c) Median absolute and relative wall error: φ(0) has a mid-sized absolute error, but |φ(0)| = 0.12 is the second smallest wall value, so its relative error is the largest. Form: the pointwise error plots of the squeezing (Fig. 15) and Falkner-Skan (Fig. 3a) papers, drawn signed to show the shape.

## FD3: Self check against truth

(a) The acceptance score (Newton-step estimate, four wall values) against the true error. (b) The same estimate for φ(0), which the score does not use: it tracks the truth closely. (c) Residual MSE on the 4 001-point grid against the true field error, with a log-log fit (slope 0.39, r = 0.76). Form: the Acta Numerica survey's point that the loss is not the error (pp. 657, 687) and the train against test plots of the overfitting paper (Fig. 1d).

## FD4: Error path over training time

Each run as two points: after Adam (hollow, at the Adam time) and final (filled). Runs marked A were nearer branch A after Adam; all others were nearer branch B. solve_bvp is shown at its six tolerances. Times of B1 to B3 include sharing the GPU with a second run (FD8). Form: the accuracy against wall time plots of the pitfalls report (Fig. 5) and the PINN against FEM study (Figs. 2, 4).

## FD5: Levenberg-Marquardt tail

LM loss (balanced scale) of every run over its 260 steps, divided by its first value. The title gives the median factor by which the loss still fell over the last 60 steps. The budget stopped every run, not a convergence test. Form: the phase-marked convergence plots of the micropolar (Fig. 5) and cylinder (Fig. 4) papers, drawn for every seed.

## FD6: Error and residual by window

Per window, the largest absolute error over f, g, θ, φ, χ (each divided by the largest |value| of that field in the reference) and the largest pointwise residual on the 4 001-point grid. Bars: median over seeds; dots: each seed. Form: the pointwise error and residual pair of the Falkner-Skan paper (Fig. 3) and the residual between training points of the overfitting paper (Fig. 3), summed up by window.

## FD7: B1 interface

(a) Ratio of B1's interface weight to its equation weight over Adam, five seeds, with the cap of 1000. (b) Largest pointwise residual of B0 and B1 near the window edges 0.5, 2 and 6. Form: the weight trajectories of the NTK paper (Fig. 8a) and the Falkner-Skan paper (Fig. 4b), and its pointwise residual (Fig. 3b).

## FD8: Time and sharing

(a) Hours per run and (b) seconds per Levenberg-Marquardt step, hollow when the run trained alone, filled when it shared the T4 with a second run. B0's runs have no schedule.json, but the session log shows they ran one at a time. Black bars: the alone timing step of the main run (B0, B1). Form: the cost profiles of the micropolar paper (Fig. 6) and the same-hardware rule of the PINN against FEM study.

## FD9: Where the φ(0) error comes from

φ appears without a derivative only in R18 and in the far condition at η = L, so the far condition sets the level of φ. (a) For every run, the φ error at η = L split into the parts caused by the θ(L), φ′(L) and f(L) errors (one input changed at a time; their sum is within 1.5 % of the bar mark), and the φ error at the wall. (b) φ error at the wall against θ error at η = L, with a fit through zero (slope 2.7, r = 0.99). Ours: no paper in our review splits an error this way.

## Numbers used in the text

- Median absolute wall error over the 20 runs: f″(0) 5.2e-04, θ(0) 2.4e-05, θ′(0) 7.4e-05, φ(0) 4.1e-04, φ′(0) 2.2e-04, g′(0) 2.8e-04, χ′(0) 1.7e-04
- Median relative wall error over the 20 runs: f″(0) 1.2e-04, θ(0) 9.7e-05, θ′(0) 5.9e-05, φ(0) 3.4e-03, φ′(0) 5.9e-05, g′(0) 9.6e-05, χ′(0) 8.7e-05
- FD3c log-log fit of field error on residual MSE: slope 0.39, r = 0.76
- FD9b fit through zero of the wall φ error on the θ error at η = L: slope 2.67, r = 0.989

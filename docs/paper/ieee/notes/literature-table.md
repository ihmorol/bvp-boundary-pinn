# Literature table (Table I of the paper) with locators

Built with the research-synthesis skill (workflows 03 and 09). Rows: published, peer-reviewed PINN studies that we read in full (`sources/literature/<folder>/analysis.md`). Many full texts we read are the arXiv version of the published paper; the analysis file names the version. Cells are what the paper reports (author-reported), checked against the analysis file and its page locators.

Value codes: Yes, Partial, No, Not reported (NR). "No" is used only where the paper's own method makes the answer clear (for example all error checks use a reference); "NR" where the paper gives no information. "n/a" where the column does not apply (bounded domain).

| # | Study (folder) | Problem: fields, orders, conditions | Far field | Conditions imposed | Reference used; verified? | What is compared | Seeds | Error judged without a reference | Cost against a classical solver |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Soltani Motlagh 2026 (micropolar-2026) | ODE BVP, 4 fields (3,2,2,2), 9 conditions, 2 couple fields at the wall (p. 5) | Cut at eta = 7, zero values; cut not checked (p. 8) | Soft, equal weights (pp. 7-8) | FEM wall shear of an earlier paper at other values (Table 1, p. 10); No | f''(0) in 4 cases; training MSE (p. 9-10) | 1 run | No | PINN time only (311.5 min, Fig. 6 p. 10) |
| 2 | Khan 2026 (cylinder-nano-2026) | Non-similar ODE BVP, 3 fields (3,2,2), 7 conditions (p. 6) | eta_inf not stated (p. 7) | Soft, weights 1 (p. 8) | solve_bvp or bvp4c, named both ways, settings not given (pp. 1, 9); No | L2 per field; skin friction against an earlier paper (Tables 1-7) | 1 run | No | NR |
| 3 | Daraz 2026 (squeezing-2026) | ODE BVP on [0, 1], 3 fields (4,2,2), 8 value or slope conditions (p. 6) | n/a (bounded) | Soft, one penalty weight (p. 14) | bvp4c-type collocation to 1e-9 (pp. 13-14); Partial (tolerance only) | Errors at 21 nodes, MSE, Theil (pp. 16, 29-34) | 100 runs | Partial: a fixed-point certificate for its constant-coefficient operator (p. 13), not used to accept runs | NR |
| 4 | Kapoor 2024 (beams-2024) | Time-dependent beam PDEs, 4th order in space, up to 4 fields (pp. 4-10) | n/a | Soft, lumped mean (p. 4) | Manufactured analytic solutions (p. 4); Yes | Relative L2 against FDM and other PINNs (Table I, p. 7) | NR | No | NR (no times, p. 11) |
| 5 | Wang 2021 (gradient-pathologies-2021) | Helmholtz 2D, Klein-Gordon, lid-driven cavity (pp. 14-22) | n/a | Soft, adaptive weights | Analytic or numerical; NR | Weight rule and architecture (Tables 2-3) | 10 trials (p. 15) | No | PINN time only (p. 17) |
| 6 | Krishnapriyan 2021 (failure-modes-2021) | 1D convection, reaction, reaction-diffusion, time-dependent (pp. 5-10) | n/a | Soft | Analytic (p. 4); Yes | Curriculum, time-marching seq2seq against one network (pp. 7-10) | at least 10 (p. 4) | No | NR |
| 7 | Lu 2021 hPINN (hpinn-hard-constraints-2021) | Inverse design: holography and Stokes PDEs (pp. 4-21) | n/a | Hard for Dirichlet and periodic; penalty or AL for the rest (pp. 4-8) | FDFD and spectral element (pp. 11, 21); NR | Soft, penalty, AL; design against FDFD adjoint and FEM (pp. 11-21) | 3 inits (p. 11) | No | NR |
| 8 | Wang 2022 NTK (ntk-failure-2022) | 1D Poisson, wave equation (pp. 10-14) | n/a | Soft, NTK weights | Analytic; Yes | NTK weights against fixed (pp. 10-14) | 10 trials (sweep) | No | NR |
| 9 | Chuang 2022 (pinn-pitfalls-report-2022) | 2D unsteady Navier-Stokes: Taylor-Green, cylinder (p. 31) | n/a | Soft | Analytic; PetIBM finite difference (p. 31) | PINN against finite difference (pp. 31-32) | 1 | No | Yes, on other hardware (8 A100 against K40 + CPU, p. 31): 32 h against under 20 s (p. 28) |
| 10 | Son 2023 AL-PINN (al-pinn-2023) | Helmholtz, Burgers, Klein-Gordon, 2D NS (pp. 5-9) | n/a | Augmented Lagrangian (p. 3) | Analytic or numerical; NR | AL against penalty, SA, annealing, NTK (Tables 1-3) | 10 trials (p. 8) | No | PINN time only (App. C) |
| 11 | Berrone 2023 (bc-comparison-2023) | Elliptic, elasticity, Eikonal, convection; Dirichlet only (pp. 5-16) | n/a | Hard lifting against penalty, Nitsche, VPINN (p. 5) | Exact or fine FEniCS (pp. 13-15); Yes | Four Dirichlet routes (Sec. 4) | NR | No | NR |
| 12 | Grossmann 2024 (pinn-vs-fem-2024) | Poisson 1D-3D, Allen-Cahn, Schroedinger (pp. 3, 8-21) | n/a | Soft (vanilla) | Analytic or fine FEM (p. 7); Yes | PINN against FEM, accuracy against time | 10 repeats (p. 8) | No | Yes, same machine |
| 13 | Hao 2024 PINNacle (pinnacle-benchmark-2024) | 22 PDE tasks, 1D to 5D (p. 4) | n/a | Soft, some weighted (pp. 5-6) | FEM and spectral (p. 5); NR | About 12 PINN variants incl. FBPINN windows (Table 3) | 3 (p. 7) | No | PINN time only (Table 12) |
| 14 | Ours | ODE BVP, 5 fields (4,2,2,2,2), 12 conditions, 3 nonlinear, 3 couple fields at the wall | Asymptotic form at L = 20; zero form measured; L ladder 10 to 160 | Hard, all 12 | Three solvers, GCI, L error; Yes | 4 arms; 7 wall values, all fields | 5 paired, all kept | Yes: Newton-step estimate, rule declared before the runs | Partial: same Colab VM; two arms shared the GPU |

Gap check (workflow 09, bounded to these 13 studies plus the cited method papers):

- G1 far field: rows 1 and 2 are the only half-line problems; both cut the domain and neither checks the cut. Row 3 is bounded. Kept.
- G2 conditions: hard construction appears only for Dirichlet or periodic conditions (rows 7, 11); TFC papers cited in text handle linear conditions. No row builds in nonlinear or field-coupling conditions. Kept.
- G3 loss is not error: no row accepts or rejects runs without a reference; row 3 gives a certificate for its own constant-coefficient operator. Kept, worded as "no study we read uses a reference-free estimate to accept or reject runs".
- G4 two-point problems: windows (row 13, FBPINN; Jagtap 2020 in text) and sequential training (row 6; Wight 2021, Mattey 2022, Penwarden 2023 in text) were tested on PDEs, the sequential ones on time-dependent problems. No row tests them on a two-point ODE problem. Kept.
- G5 fair reporting: rows 1, 2, 9 report one run; only row 12 times the PINN and the classical solver on the same machine. Kept.

Bounded claim: these statements hold for the studies we read, not for the whole field (novelty not verified by a systematic search).

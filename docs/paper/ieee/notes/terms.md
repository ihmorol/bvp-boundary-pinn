# Terms: one name per concept

Starts from docs/methodology/steps/glossary.md. The paper uses the left column only.

| Paper term | Meaning | Not used in the paper |
|---|---|---|
| reference | Branch A solution of the fixed problem at L = 20, from solve_bvp at tol 1e-8 | reference A (once, when branches are named), ground truth, exact solution |
| branch A, branch B | The two solutions found; A has a decaying far field | |
| fixed problem | Eqs. (1) to (5) here (source Eqs. 14 to 18), conditions B1 to B12, the 22 fixed values | locked case (repo term) |
| fixed values | The 22 parameter values | locked values, supervisor values |
| wall values | f''(0), theta(0), theta'(0), phi(0), phi'(0), g'(0), chi'(0) | wall quantities |
| far end | eta = L | infinity point |
| asymptotic form | B10 and B11 imposed at eta = L as theta'(L) = -m theta(L)/(L + kappa) and the phi analogue | asymptotic far conditions (allowed once), replaced conditions (never) |
| zero far values | theta(L) = phi(L) = 0 | Dirichlet cut, supervisor option |
| L error | Distance of an L = 20 value from its eta -> infinity limit | domain error |
| exact output layer | The construction that meets all 12 conditions for any weights (TFC form named once) | TFC layer, hard layer |
| residuals R_f, R_g, R_theta, R_phi, R_chi | Left sides of Eqs. (1) to (5) | R14 to R18 (code names) |
| residual scale | Fixed weight s_k(eta) on each residual: log scale and balanced scale | |
| arm | One training structure: Single, Split, Staged-P, Staged-S | B0, B1, B2, B3 (shown once in Table IV) |
| window | [0, 0.5], [0.5, 2], [2, 6], [6, 20] | subdomain |
| physics replay, self replay | Retention terms of Staged-P and Staged-S | |
| refine chain | L-BFGS then Levenberg-Marquardt on the full problem | |
| budget | Step limits: 20 000 Adam, 5 000 L-BFGS, 260 LM | |
| run | One arm with one seed | |
| paired seeds | Seeds 0 to 4, the same points and start in every arm | |
| campaign P4 | The 20 runs | |
| acceptance rule | Declared test, no reference | selection rule |
| Newton-step estimate | One box-scheme Newton step from the PINN state | error estimator |
| score | Largest estimated relative error of f''(0), theta(0), theta'(0), phi'(0) | |
| largest relative wall error | Max over the seven wall values of relative error against the reference | |
| relative L2 error | Trapezoid on the 4 001-point grid over [0, 20] | L2RE |
| consistent | Holds in all 5 paired seeds; not "significant" | wins, beats |

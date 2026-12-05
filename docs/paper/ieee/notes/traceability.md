# Traceability: gap to conclusion

Final, matching the compiled main.pdf (10 pages). Contributions C1 to C4 appear in the same order in Section I (list), Section III (B to E) and Section VI (Findings).

| Gap | Introduced | Method part | Code file | Result table or figure | Conclusion point |
|---|---|---|---|---|---|
| G1 far field not checked | I (gap paragraph), II-A, Table I col. "Far field" | III-B: power-law tails (6), asymptotic form (7), three-solver reference, L choice (C1) | src/bvp_pinn/reference/equations.py `far_conditions`; src/bvp_pinn/reference/solver.py; engine/bvp_engine.cpp; tools/reference_error_bars.py; tools/l_choice.py | Fig. 2, Table III, Table VII (reference rows) | VI Findings, first (C1) |
| G2 nonlinear coupled conditions not built in | I, II-B, Table I col. "Conditions imposed" | III-C: exact output layer (8) and build order, Table II (C2) | src/bvp_pinn/pinn/constraints.py | Table VI text, Table VII (conditions row: 3.3e-16) | VI Findings, second (C2) |
| G4 windows and staging untested on two-point problems | I, II-C, Table I col. "What is compared" | III-D: loss (10), scales (9), refine chain (11), four arms, Table IV (C3) | src/bvp_pinn/pinn/train.py, losses.py, lm.py, model.py; configs/pinn.json | Table VI, Fig. 5, V-A questions 2 and 3 | VI Findings, third (C3) |
| G3 runs judged with the reference | I, II-D, Table I col. "Error judged without a reference" | III-E: Newton-step estimate (12), score, Table V (C4) | src/bvp_pinn/pinn/estimate.py; engine/bvp_engine.cpp `--estimate` | Fig. 8, V-F, Table VII | VI Findings, fourth (C4) |
| G5 one run, no same-machine timing | I, II-D, Table I cols. "Seeds", "Cost" | IV: five paired seeds, every run kept, timing protocol (C3) | src/bvp_pinn/evaluation/classical.py; tools/main_run.py | Table VI (time rows, pending cells), Fig. 6, V-D | VI Findings, third; Limits |

The phi(0) result (V-E, Fig. 7) and the residual-against-error finding (V-B, Fig. 4) link G1 and G3: the far form sets the phi(0) error, and the residual does not show it.

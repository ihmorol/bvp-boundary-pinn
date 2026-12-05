# One-page outline (10 pages, IEEEtran journal, two columns)

| Section | Budget | Content | Floats |
|---|---|---|---|
| Abstract, Index Terms | 0.3 p | Problem, gap, what we measure, main numbers, cost, meaning; 150 to 250 words, one paragraph; 6 index terms | |
| I Introduction | 1 p | Similarity BVPs and wall values; PINN practice from Table I; gaps G1 to G5; measurement, not a new method; contributions C1 to C4; guide | Fig. 1 overview (figure*) |
| II Related work and gaps | 1.5 p | A similarity-flow PINNs and the far field (G1); B imposing conditions (G2); C optimizers and domain structure (G4); D judging and reporting (G3, G5); what each leaves open | Table I literature (table*) |
| III Problem and method | 2.5 p | A fixed problem, Eqs. (1) to (5), 22 values; B far field and reference (C1); C exact output layer (C2); D loss, optimizers, arms (C3); E acceptance rule (C4) | Table II conditions, Table IV arms and settings, Table V acceptance rule |
| IV Implementation and setup | 1 p | Network, points, budgets (pilot values, never frozen), LM details, hardware, timing protocol, evaluation metrics, claim rule, reproduction (uv sync, pytest, main_run, notebook, commits) | |
| V Results | 2.5 p | A five questions; B reference and far end; C accuracy; D paired seeds; E cost; F why phi(0) is weak (post-run analysis); G judging without the reference; verification | Table III far end, Table VI results (table*), Table VII verification (table*), Figs. 2 to 7 (column) |
| VI Conclusion | 0.5 p | C1 to C4 findings in order; limits and threats; future work and open decisions | |
| References | 1 p | About 45 verified entries | |

Figures (column width unless noted): Fig. 1 overview (figure*), Fig. 2 profiles (FB1 redrawn), Fig. 3 signed theta and phi error along eta (FD2 redrawn), Fig. 4 paired seeds (FB7 redrawn), Fig. 5 error against time (FX1 and FD4 redrawn, no branch tag), Fig. 6 phi(0) budget (FD9b redrawn), Fig. 7 estimate against truth (FD3 redrawn). Figs. 6 and 7 and the error split are analyses made after the runs.

# Story spine

1. **Problem.** Similarity reductions turn boundary-layer flows into coupled ODE boundary value problems on a half line, and PINNs are now often used to solve them.
2. **Why it matters.** The quantities people report are wall values, and they depend on the whole solution, including a far tail that a small training loss does not control.
3. **Prior work.** The PINN studies of these flows that we read cut the domain at a fixed length, add the conditions to the loss, show one run and check one wall value against an earlier paper.
4. **Gap.** None of them checks the cut, builds in nonlinear conditions that couple fields at the wall, judges a run without a reference, or times the PINN against a classical solver on the same machine (literature table, G1 to G5).
5. **Our idea.** We make a measurement, not a new method: on one fixed hard problem (five fields, orders 4, 2, 2, 2, 2, twelve conditions, 22 fixed values) we measure how close a PINN gets to a verified classical reference, at what cost, and whether a run can be judged without the reference.
6. **How we test it.** A reference from three independent solvers with grid and domain error bars; all twelve conditions built into the network output; four training arms with five paired seeds and every run kept; an acceptance rule, declared before the runs, from one Newton step of an independent box scheme; 20 runs on one Tesla T4 timed against solve_bvp on the same machine.
7. **What we found.** All 20 runs pass the rule and reach the reference to about 1e-4 relative on six of the seven wall values (Staged-S median 5.5e-5) and 1e-3 on the fields; phi(0) is the weak value (0.05 % to 2 %) because the far condition sets its level from theta(20).
8. **What else.** Staged training does better than one network in all 5 paired seeds at equal budgets; zero far values at L = 10 move phi(0) by a factor of about 3.6, because theta and phi decay only as a power of eta; the Newton-step estimate tracks the error and rejected the wrong pilot runs.
9. **What it means.** For this class of problem, the far-field treatment and the way a run is judged decide more than the network does; the PINN can reach a verified reference, but solve_bvp is about four orders faster and more accurate, so the PINN is not a replacement here.

## Contributions (same order and scope in the introduction, the method and the conclusion)

- C1 (G1). A verified reference for the fixed problem and a measurement of the far-field effect: theta and phi decay as a power of eta, so zero far values at a short L give large wall errors; we impose B10 and B11 at eta = L through their asymptotic form.
- C2 (G2). An exact output layer that meets all twelve conditions for any network weights, including the three nonlinear ones and the three that couple fields at the wall, by building them in a fixed order.
- C3 (G4, G5). A controlled comparison of four training arms (Single, Split, Staged-P, Staged-S) with five paired seeds, every run kept, equal budgets, and a cost comparison with solve_bvp on the same machine.
- C4 (G3). A reference-free acceptance rule, declared before the runs, from one Newton step of an independent box scheme, and a check of how well it tracks the true error.

## Section openings and endings (check in review)

| Section | Opens with | Ends leading into |
|---|---|---|
| I Introduction | wall values of similarity flows depend on the far tail | Section II places this in the PINN literature |
| II Related work | four themes and what each leaves open | the method answers G1 to G4 in that order |
| III Problem and method | the fixed problem, then C1 to C4 | Section IV gives the settings and the machine |
| IV Setup | network, points, budgets, hardware, reproduction | Section V reports the measurements |
| V Results | the five questions first | Section VI says what it means and what it does not |
| VI Conclusion | what we found, limits, future work | end |

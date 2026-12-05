# Progress log for the IEEE paper

Read this first after a context reset. Newest entry at the bottom of each list.

## Template

- IEEEtran.cls: "IEEEtran.cls 2015/08/26 version V1.8b". IEEEtran.bst: "Version 1.14 (2015/08/26)".
- SHA-256 at the start (2026-12-05), system copy and our copy are equal:
  - IEEEtran.cls da751920a317ed318b7b5cd7fa585a6cc7d28502d457856382e9be24b10a3bd7
  - IEEEtran.bst 314f0ece704568faf827011bac498650691b2b5ee06320720830e782416d5a5f

## Phase 1: sources read (done)

- AGENTS.md, writing vocabulary, docs/README.md.
- Reviews: FINAL_VERDICT (sections 2.1 table, 4 flaws, 6 claims), RESULT_VERIFICATION (sections 3 checks, 4 numbers, 5 runs to add), CAMPAIGN_RESULTS (five questions), DESCENT_CHECK (no local minimum; FD4 "nearer branch B" tag is misleading, do not use it).
- results/P4: summary.csv (20 rows), TB2 wall_values.md, TB3 accuracy.md, TB4 fields.md, TB5 nodes.md, TX1 cost.md, failures.md (none), classical_timing.json, figures/captions.md, diagnosis/captions.md.
- reference: error_bars.md, l_choice.md, study.json (L_ladder and dirichlet_L_ladder at L = 10, 20, 40, 80, 160).
- PINN_PLAN.md, steps 23 to 49 and 57, 69, 70, glossary, equations.md, conditions.md, configs/pinn.json, constraints.py, estimate.py, model.py.
- Old draft docs/paper/main.tex (method text and 40 references; wrong lines: "up to 5 %", "7e-5 per doubling", "replace B10 and B11").
- Literature: LITERATURE_GAP_STRATEGY, paper-analysis-tracker, RESEARCH_NOTES, papers-tldr, analysis.md headers of all 25 papers.

## Key facts gathered

- Reference A at L = 20 (study.json final): f''(0) -4.2032976, theta(0) 0.2501853, theta'(0) -1.2594353, phi(0) -0.1201550, phi'(0) 3.7783060, g'(0) -2.8713023, chi'(0) -2.0087347, f(L) 0.1931737. 1 543 nodes, tol 1e-8, max RMS residual 9.98e-9, max |B| 4.4e-16.
- GCI (error_bars.md): wall values at most 4.93e-7 (f''(0)); f(L) 8.46e-7. So "4.9e-7" is the seven wall values and "8.5e-7" includes f(L).
- L error at L = 20 (l_choice.md): 1.6e-4 to 3.3e-4, phi(0) 1.8e-3. Change 20 to 40 (study.json V5): phi(0) 3.9e-4; others 3.6e-5 to 6.9e-5.
- Dirichlet ladder (zero theta, phi at L): L = 10 phi(0) -0.42917, theta(0) 0.238225, f''(0) -4.089313.
- classical_timing.json: solve_bvp 0.159 s at tol 1e-3 (wall error 1.24e-4), 0.327 s at tol 1e-8 (2.1e-10), Colab, 1 thread, 5 repeats.
- configs/pinn.json: n_points, budgets, window edges are pilot values, never frozen (P2b, P3 never ran).
- Each meta.json dirty: true; FINAL_VERDICT 4.1 item 5: Colab reference step rewrites tracked data files; code-only check found no code change.

## Next

Phase 2: verify literature (Crossref), build literature table.

## Phase 2 to 3: done (2026-12-05)

- pytest: 71 collected, 71 passed (`uv run pytest -q`, exit 0; the double -q hides the summary line).
- Literature: notes/references-verified.md, notes/uncited-preprints.md, notes/literature-table.md (13 published rows + ours; G1 to G5 all kept).
- Planning: notes/story-spine.md, notes/terms.md, notes/traceability.md.
- Figures: scripts/build_figures.py makes fig_profiles, fig_error_eta, fig_seeds, fig_time, fig_phi, fig_acceptance (88 mm wide); numbers it computes go to notes/figure-numbers.md; grayscale copies in notes/gray-check/.
- Overview: scripts/overview.json built with the methodology-flowchart skill on an A4-portrait canvas, SVG converted to outlined PDF with PyMuPDF, cropped with pdfcrop to figures/fig_overview.pdf (580 x 216 pt; prints 18.1 cm wide). Source SVG in scripts/fig_overview.svg.

## Next

Phase 4: main.tex, sections/, tables/, references.bib, notes/number-sources.md.

## Phase 4: draft written and compiled (2026-12-05)

- main.tex, sections/00 to 06, tables/ (7 tables), references.bib (47 entries, 39 cited), figures/ (8 PDFs).
- The user asked mid-task for more visual evidence of how the equations behave and what the model predicts. Added fig_farfield (power-law tail and zero far values, values in the legend) and a residual panel (c) in fig_error_eta. Kept all figures; cut prose and captions instead.
- Compiled to 10 pages with no overfull boxes after: tighter prose (about 5 900 words), shorter captions, one shared power of ten per row in Table VI, one-line rows in Table VII, Table I group rows removed, eight less essential citations dropped (Rosca, Karniadakis, Schiassi, Penwarden, McClenny, Chen, Urban, Hairer).
- Far-end table moved into Section III-B, so table numbers follow the user's list (I literature to VII verification).

## Next

number-sources.md, review rounds (skills), writing check on .tex, PDF read-back, check_records, status log and README, final report.

## Phase 5 to 8: done (2026-12-05)

- Reviews: critical thinking, statistics, pre-submission, humanizer, PDF read-back. Changes and conflicts in notes/review.md.
- Final: 10 pages (letter), abstract 248 words, no LaTeX warnings, all fonts embedded, no Type 3. A clean copy of the folder builds to the same text and reads nothing outside it.
- check_records passed. Template SHA-256 at the end equal to the start (cls da751920..., bst 314f0ece...).
- status-log entry and docs/README.md row added. Nothing committed.

## New-reader summary (from the PDF)

PINNs are used for the ODE boundary value problems of boundary-layer flows, but the studies read cut the half line at a fixed length, use penalty conditions, show one run and cannot tell whether an answer is right without a reference. No study checks the cut, builds in nonlinear coupled wall conditions, judges runs without a reference, tests window or staged training on a two-point problem, or times the PINN against a classical solver on the same machine. On one fixed five-field problem with twelve conditions, the authors build a three-solver reference with asymptotic far conditions, a PINN whose output meets all twelve conditions exactly, four training arms with five paired seeds, and an acceptance rule from one Newton step of a box scheme declared before the runs. All 20 runs come within 1e-3 of the reference on six of seven wall values (best arm median 5.5e-5), phi(0) is weaker because the far condition passes the theta(L) error into it, staged training beats one network in all five paired seeds at equal step budgets, and zero far values at L = 10 would move phi(0) by a factor of 3.6. The far-field treatment and the way a run is judged matter more than the network here, and the PINN is far slower and less accurate than solve_bvp, so it is a measurement tool, not a replacement.

# Review log, conflicts and open decisions

## Skills used and what each changed

| Skill | What it changed |
|---|---|
| research-synthesis (workflows 03, 09) | Built Table I from the analysis files with page locators (notes/literature-table.md); kept only published studies read in full; bounded every gap to "the studies we read"; marked "No" only where the paper's own method settles it. All five gaps G1 to G5 were supported and kept |
| methodology-flowchart | Built Fig. 1 from scripts/overview.json on an A4-portrait canvas so text stays about 7.6 pt at 18.1 cm; removed badges to fit titles; the reference arrow is labelled "checks only"; converted to outlined text (no Type 3 fonts) |
| scientific-visualization | Redrew FB1, FD2 (with a new residual panel), FB7, FX1/FD4, FD9b and FD3 at 88 mm, Okabe-Ito colours plus one marker or line style per arm, paper arm names, no titles inside; dropped the misleading "nearer branch B" tag of FD4; grayscale copies in notes/gray-check/. Added Fig. 2 (far-field behaviour) after the owner asked for more visual evidence |
| scientific-critical-thinking | Six claim fixes: "equal step budgets" added to every arm claim; "about 1e-4" replaced by "within 1e-3 in every run, best-arm median 5.5e-5"; "the largest error is the phi shift" replaced (not true in absolute terms); "the loss held only the equations" replaced by "no boundary terms" (Split and staged arms have extra terms); "rejected nothing it should have kept" replaced by "accepted all 20, including runs with phi(0) error up to 2e-2"; "three nonlinear" qualified "as imposed" |
| statistical-analysis | Added that the 5-of-5 rule was declared before the runs, that many pairs on correlated measures get no multiplicity correction so all comparisons are descriptive, and "Pearson r" for the fit through zero |
| pre-submission-reviewer | Found two citations printing as raw keys (an accent tilde from my own edit) and fixed them; added non-breaking tildes before citations in prose; referenced three numbered equations that were never cited; split three over-wide equation lines; allowed display breaks so the equation block no longer overflows a column. No banned words or dashes found. Retrieval-based novelty search was not run (only the reference check was) |
| humanizer | Plain technical voice kept (no added personality). Replaced 34 prose semicolons with periods or the owner's connectors (and, so, but); removed sentences that only repeated a table |
| anthropic-skills:pdf | Read back the compiled PDF: 10 letter pages, all fonts embedded, no Type 3; the read-back found the raw-key citations above |

Scientific Agent Skills (the visualization, critical-thinking and statistics skills) ask to be cited, but the only record is arXiv:2609.00065, a preprint. The owner's rule allows only peer-reviewed citations, so it is listed in uncited-preprints.md instead.

## Conflicts between sources, and the side followed

| Conflict | Sources | Followed |
|---|---|---|
| Test count 60, 64, 65 or 71 | README.md (60), steps README (64), RESULT_VERIFICATION A3 and results/P4/campaign/logs/tests.log (65 on Colab, 2026-11-27), FINAL_VERDICT (71) | `uv run pytest -q` today: 71 collected, 71 passed. The paper says 71 now and 65 on the GPU machine before training; README.md and the steps README are stale |
| Grid convergence bound 4.9e-7 or 8.5e-7 | FINAL_VERDICT 3 (4.9e-7), RESULT_VERIFICATION B2 (8.5e-7) | reference/error_bars.md: 4.93e-7 is the largest over the seven wall values, 8.46e-7 is f(L). Both reviews are right for their scope; the paper gives 4.9e-7 for wall values |
| Campaign "not run" | README.md and docs/methodology/steps/README.md | results/P4 (20 finished runs). Both files are stale; not edited (outside the task) |
| meta.json dirty: true | every run's meta.json against session records (clean) | FINAL_VERDICT 4.1 item 5: the Colab reference step rewrites tracked data files; code-only check found no change (inference from the code). Stated in Section IV |
| Repo private or public | README.md (private) against steps README (public) | No repository link in the paper |
| Pilot values never frozen | configs/pinn.json status | Said in Table IV, Section IV and Section VI |
| L = 320 to 2 560 zero-form values | FINAL_VERDICT 2.1 (one-off solves, not saved) | Not used; Table III uses saved L = 10 to 160 only |
| phi(0) error range "0.05 % to 2 %" | FINAL_VERDICT 6 | results/P4/summary.csv: smallest is Split seed 2, 3.2e-4, so 0.03 % to 2 % over all runs (0.05 % to 0.23 % for Staged-S) |
| "about 1e-4 on six wall values" | FINAL_VERDICT 6, RESULT_VERIFICATION 1 | summary.csv: Single reaches 9.7e-4; the paper says "within 1e-3 in every run, best-arm median 5.5e-5" |
| Single's median momentum residual 9.9e-5, others at most 2.7e-6 | CAMPAIGN_RESULTS Q1 | runs/*/metrics.json `residual_mse`: median R14 3.0e-4, R16 1.5e-5, R18 1.3e-5. Data files followed |
| Window residual medians "2e-4 to 2e-3" outside [0, 0.5]; ratio "100 to 1000" | CAMPAIGN_RESULTS Q4 and section 4 | pred_eval.npz `R`: medians 5e-5 to 5.5e-3, ratio 50 to 230 (median runs). Paper uses the data numbers only through Fig. 4c |
| Window error after stages "0.1 to 2" | CAMPAIGN_RESULTS Q3 | metrics.json `windows_by_stage`, trained windows only: 0.12 to 1.6 |
| Split interface weight "at the cap by step 5 000 to 10 000" | CAMPAIGN_RESULTS FD7 | history.csv: ratio reaches 999 between steps 5 000 and 16 000 (one seed ends at 998). Paper says only "ended at the cap" |
| Refine chain gain "2.6 to 3.9 orders" | CAMPAIGN_RESULTS FD4 | True for the largest field error (2.65 to 3.85); for the wall error it is 2.5 to 4.1. Paper names the field error |
| FD4 tag "18 of 20 nearer branch B after Adam" | CAMPAIGN_RESULTS against DESCENT_CHECK | DESCENT_CHECK (newer): the tag compares theta only and misleads; not used |
| Old draft lines "up to 5 %", "7e-5 per doubling", "replace B10 and B11" | docs/paper/main.tex | Corrected: factor 3.6, 3.9e-4 for phi(0), "impose ... through their asymptotic form". Old draft left unchanged |

## Decisions for the owner or the supervisor

1. Author list and order: the paper says "Authors to be agreed".
2. Credit for the equations: the model and its similarity form come from an unpublished draft whose authors are not named or cited. Decide how to credit them (co-authorship, acknowledgment or a later citation).
3. Far-end treatment: the paper uses the asymptotic form at L = 20 and reports the zero form as a measurement. The supervisor said L = 10 with zeros is allowed; FINAL_VERDICT 2.4 has the text to send.
4. Supervisor question 9 on chi: Eq. (5) as printed has no decaying chi; chi'(0) depends on L.
5. Code availability statement: placeholder text; decide where and when the code and data are released.
6. Target journal: IEEEtran journal format was used. Candidates to weigh: IEEE Access (broad scope), IEEE Transactions on Neural Networks and Learning Systems (published a PINN beam study we cite), or a computational-physics journal (would need a reformat).
7. The AI-use acknowledgment wording.
8. Whether to run the three small declared runs that fill the pending cells.

## Assumptions to check

- The similarity transformation follows Kumar et al. 2023 and the dipole follows Andersson and Valnes 1998: taken from the draft's own citations as recorded in docs/literature/RESEARCH_NOTES.md; we did not read Andersson and Valnes.
- Many Table I cells come from the arXiv version of the published paper (our analyses); the published versions may differ slightly.
- "Single ran one at a time" relies on the session log (FD8 caption), because B0 runs have no schedule.json.
- The three-run local-minimum probe (gradient not zero) and the "330 more starts" come from dated reviews, not from saved data files.
- Seeds "give the same training points" in every arm (glossary); we did not check that network initial weights match across arms.
- The Split per-step alone times (0.27 s, 4.9 s) come from the timing step, not from a full alone run.

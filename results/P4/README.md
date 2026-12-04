# Campaign P4: results

The main campaign: arms B0 to B3, seeds 0 to 4, 20 runs, all trained on a free Colab Tesla T4 between 2026-11-27 and 2026-12-04. The Colab main run evaluated them on 2026-12-04 at 04:45. Everything here was downloaded from the shared Drive folder `bvp-boundary-pinn/main-run-P4` on 2026-12-04 (435 files, none failed). The analysis is in [docs/reviews/CAMPAIGN_RESULTS_2026-12-04.md](../../docs/reviews/CAMPAIGN_RESULTS_2026-12-04.md).

## What is where

| Path | What it holds | Made by |
|---|---|---|
| `summary.csv` | One row per run: verdict, errors after Adam and final, residuals, times, runs at once | `bvp_pinn.evaluation.evaluate` on Colab |
| `wall_values.md` (TB2), `accuracy.md` (TB3), `fields.md` (TB4), `nodes.md` (TB5), `cost.md` (TX1), `failures.md` | The result tables | `bvp_pinn.evaluation.plots` on Colab |
| `classical_timing.json` | solve_bvp time and error at six tolerances, same Colab machine | `bvp_pinn.evaluation.classical` on Colab |
| `settings.json` | The settings and case hash the campaign used | evaluate |
| `figures/` | FB1 to FB8, FX1, FX2 and their captions | plots, on Colab |
| `diagnosis/` | FD1 to FD9, their captions and the CSV data behind them | `tools/diagnose_campaign.py`, here |
| `verification/` | Four independent checks of each saved solution: boundary conditions, derivatives, solved form, Newton polish (`checks.csv`) | `tools/verify_campaign.py`, here |
| `campaign/` | Session records: `environment-*.json` (one per Colab session), `logs/`, `steps/`, `schedules/` (schedule.json of each run), `run_settings.json` | the main run on Colab |

The run folders themselves (model, history, points, predictions, about 41 MB with the dry run and reference copies) are in `runs/main-run-P4/`, which git does not track. They keep the Drive layout: `runs/main-run-P4/runs/<run_id>/`.

## Checks done on the download

- All 20 run folders are complete: config, history, model, points, error estimate, verdict, metrics, predictions; B2 and B3 also have stage0 to stage3.
- The reference the Colab evaluation used (`runs/main-run-P4/reference/locked-branchA-L20-tol1e-08`) equals ours in `reference/` to 1.4e-14 in every state. Its SHA-256 differs because it was solved again on Colab.
- `configs/pinn.json` on Drive is the same file as ours.
- Every run trained on a Tesla T4 with torch 2.15.0+cu132. B0 trained with commit e04e00d, B1 to B3 with 4322ac5. These two commits differ only in scheduling, evaluation, tools and docs (`test_later_commits_changed_no_training_code`).
- Each session record shows a clean git tree at session start (`dirty` empty). Each run's `meta.json` says `dirty: true`; the record does not say which file was changed, so the cause is not known.

## Rebuild

```bash
uv run python -I tools/diagnose_campaign.py --campaign P4 --runs runs/main-run-P4/runs
BVP_RUNS_DIR=runs/main-run-P4/runs uv run python -m bvp_pinn.evaluation.plots --campaign P4
```

The first rebuilds `diagnosis/` and trains nothing. The second rebuilds the tables and `figures/` from the same files. `uv run python -I tools/verify_campaign.py --campaign P4 --runs runs/main-run-P4/runs` rebuilds `verification/` (about 20 s, solve_bvp only).

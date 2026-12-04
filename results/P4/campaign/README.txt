Main run of the five-field boundary problem, written by tools/main_run.py.

steps/            one file per finished step; start.json holds the commit and settings hash
logs/             the full output of every step (tests, reference, smoke, timing, campaign, evaluate);
                  usage.log: GPU and CPU use during the campaign, every ten minutes
environment-*.json  machine, packages, GPU and settings of every session
configs/          the configs the run used (physical case, reference settings, PINN settings)
reference/        the classical reference built in this run: branch folders, study, L error bars
engine_out/       box-scheme convergence and the deflation branch search
runs/             one folder per PINN run: config, history, models, verdict, metrics, predictions;
                  schedule.json: how many runs trained beside it
results/P4/   summary.csv, failures.md, settings.json, accuracy.md (TB3), wall_values.md (TB2),
                  cost.md (TX1), classical_timing.json, figures/ (FB1 to FB5, FX1)
smoke/            the dry pipeline check; its numbers mean nothing

Commit: 4322ac540d20c63fd82308b402127199767d39b9

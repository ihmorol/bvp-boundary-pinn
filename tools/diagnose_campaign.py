"""Diagnosis figures FD1 to FD8 for one finished campaign: where the PINN error sits, why, and what
limits it. They add to FB1 to FB8 and FX1, FX2 of bvp_pinn.evaluation.plots; docs/pinn/RESULT_FIGURES.md
and results/<campaign>/diagnosis/captions.md give the paper each figure follows.

Reads saved files only: results/<campaign>/summary.csv, classical_timing.json, the run folders
(metrics.json, error_estimate.json, meta.json, history.csv, pred_eval.npz, schedule.json), the
locked reference and logs/timing-*.json. Trains nothing and runs no model.

    uv run python -I tools/diagnose_campaign.py --campaign P4
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from bvp_pinn.figstyle import MM, OI, STYLE, WIDE, letters, plt, save

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference/locked-branchA-L20-tol1e-08/reference.npz"
ARMS = {"B0": (OI["blue"], "-", "o"), "B1": (OI["vermillion"], "--", "s"),
        "B2": (OI["green"], "-.", "^"), "B3": (OI["purple"], ":", "D")}
WALL = [("f2_0", "f″(0)"), ("theta_0", "θ(0)"), ("th1_0", "θ′(0)"), ("phi_0", "φ(0)"),
        ("ph1_0", "φ′(0)"), ("g1_0", "g′(0)"), ("ch1_0", "χ′(0)")]
SCORED = ("f2_0", "theta_0", "th1_0", "ph1_0")  # pinn/estimate.py SCORE_KEYS
FIELDS = [("f", 0), ("g", 4), ("θ", 6), ("φ", 8), ("χ", 10)]
WINDOWS = [(0.0, 0.5), (0.5, 2.0), (2.0, 6.0), (6.0, 20.0)]
CAPTIONS: list[tuple[str, str, str]] = []


def read_rows(results):
    with open(results / "summary.csv") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for k, v in list(r.items()):
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
        r["seed"] = int(r["seed"])
    return sorted(rows, key=lambda r: (r["arm"], r["seed"]))


def run_file(runs, rid, name):
    return runs / rid / name


def jload(path):
    return json.loads(path.read_text())


def history(runs, rid):
    with open(run_file(runs, rid, "history.csv")) as fh:
        return list(csv.DictReader(fh))


def caption(fid, title, text):
    CAPTIONS.append((fid, title, text))


def fd1_wall_map(rows, runs, out):
    """Relative error of every wall value in every run, as a heat map."""
    data = np.array([[jload(run_file(runs, r["run_id"], "metrics.json"))["wall"][k]["rel_error"] for k, _ in WALL]
                     for r in rows])
    fig, ax = plt.subplots(figsize=(120 * MM, 120 * MM), layout="constrained")
    im = ax.imshow(np.log10(data), cmap="viridis", vmin=-5.5, vmax=-1.5, aspect="auto")
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            ax.text(j, i, f"{v:.0e}".replace("e-0", "e-"), ha="center", va="center", fontsize=5.5,
                    color="white" if np.log10(v) < -3.3 else "black")
    ax.set_xticks(range(len(WALL)), [n + ("*" if k in SCORED else "") for k, n in WALL])
    ax.set_yticks(range(len(rows)), [f"{r['arm']} s{r['seed']}" for r in rows])
    for y in (4.5, 9.5, 14.5):
        ax.axhline(y, color="white", lw=1.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.6, label="log10 relative error against reference A")
    cb.ax.tick_params(labelsize=6)
    ax.set_title("FD1: relative error of each wall value, every run (* = in the acceptance score)")
    save(fig, out / "FD1_wall_error_map")
    caption("FD1", "Wall error map",
            "Relative error of the seven wall values against reference A for all 20 runs. φ(0) is the darkest "
            "column in every arm. The acceptance score uses only the four starred values. Form: the per-case "
            "error tables of the Falkner-Skan paper (Table 2) and the wall tables of the micropolar paper "
            "(Table 1), drawn per run as PINNacle keeps every seed.")
    return data


def fd2_phi_offset(rows, runs, ref, out):
    """Signed error of φ and θ along η, every run: is the φ error a shift or a shape error?"""
    eta, zr = ref["eta"], ref["z"]
    fig, axes = plt.subplots(1, 3, figsize=(WIDE, 62 * MM), layout="constrained")
    for r in rows:
        col, ls, _ = ARMS[r["arm"]]
        with np.load(run_file(runs, r["run_id"], "pred_eval.npz"), allow_pickle=False) as d:
            assert np.allclose(d["eta"], eta)
            z = d["z"]
        lab = r["arm"] if r["seed"] == 0 else None
        axes[0].plot(eta, z[8] - zr[8], color=col, ls=ls, lw=0.7, label=lab)
        axes[1].plot(eta, z[6] - zr[6], color=col, ls=ls, lw=0.7, label=lab)
    for ax, name in zip(axes[:2], ("φ", "θ")):
        ax.axhline(0, color="0.5", lw=0.5)
        ax.set(xscale="symlog", xlabel="η (linear below 1, log above)", ylabel=f"{name}_PINN − {name}_ref",
               title=f"signed error of {name}, 20 runs", xlim=(0, 20))
        ax.set_xticks([0, 0.5, 1, 2, 5, 10, 20], ["0", "0.5", "1", "2", "5", "10", "20"])
    axes[0].legend(frameon=False, ncol=2)
    # (c) absolute against relative error of each wall value, median over all 20 runs
    ws = [jload(run_file(runs, r["run_id"], "metrics.json"))["wall"] for r in rows]
    absmed = [np.median([w[k]["abs_error"] for w in ws]) for k, _ in WALL]
    relmed = [np.median([w[k]["rel_error"] for w in ws]) for k, _ in WALL]
    refv = [abs(ws[0][k]["reference"]) for k, _ in WALL]
    x = np.arange(len(WALL))
    ax = axes[2]
    ax.bar(x - 0.2, absmed, 0.4, color=OI["sky"], label="absolute error")
    ax.bar(x + 0.2, relmed, 0.4, color=OI["orange"], label="relative error")
    for i, v in enumerate(refv):
        ax.text(i, 2e-6, f"|ref|\n{v:.2f}", ha="center", fontsize=5)
    ax.set(yscale="log", ylim=(1e-6, 3e-2), title="median over the 20 runs")
    ax.set_xticks(x, [n for _, n in WALL], fontsize=6)
    ax.legend(frameon=False, fontsize=6)
    fig.suptitle("FD2: the φ error is a near-constant shift; φ(0) is small, so its relative error is large")
    letters(axes)
    save(fig, out / "FD2_phi_shift")
    caption("FD2", "φ error is a shift",
            "(a, b) PINN minus reference for φ and θ along η in every run. The φ error keeps one sign and almost "
            "one size from the wall to η = 20. (c) Median absolute and relative wall error: φ(0) has a "
            "mid-sized absolute error, but |φ(0)| = 0.12 is the second smallest wall value, so its relative "
            "error is the largest. Form: the pointwise error plots of the squeezing (Fig. 15) and "
            "Falkner-Skan (Fig. 3a) papers, drawn signed to show the shape.")
    return absmed, relmed


def fd3_self_check(rows, runs, out):
    """Does the run's own error estimate, or its loss, predict the true error?"""
    fig, axes = plt.subplots(1, 3, figsize=(WIDE, 62 * MM), layout="constrained")
    table = []
    for r in rows:
        col, _, mk = ARMS[r["arm"]]
        m = jload(run_file(runs, r["run_id"], "metrics.json"))["error_estimate"]
        ref = jload(run_file(runs, r["run_id"], "metrics.json"))["wall"]
        est_s = max(abs(m[k]["estimated"]) / abs(ref[k]["reference"]) for k in SCORED)
        true_s = max(abs(m[k]["true"]) / abs(ref[k]["reference"]) for k in SCORED)
        est_p, true_p = abs(m["phi_0"]["estimated"]), abs(m["phi_0"]["true"])
        lab = r["arm"] if r["seed"] == 0 else None
        axes[0].scatter(true_s, est_s, marker=mk, color=col, s=16, label=lab)
        axes[1].scatter(true_p, est_p, marker=mk, color=col, s=16, label=lab)
        meta = jload(run_file(runs, r["run_id"], "meta.json"))
        axes[2].scatter(r["mean_residual_mse"], r["max_field_rel_l2"], marker=mk, color=col, s=16, label=lab)
        table.append({"run_id": r["run_id"], "score_estimated": est_s, "score_true": true_s,
                      "phi0_abs_estimated": est_p, "phi0_abs_true": true_p,
                      "lm_final_loss": meta.get("lm_final_loss"), "mean_residual_mse": r["mean_residual_mse"],
                      "max_field_rel_l2": r["max_field_rel_l2"]})
    for ax, lo, hi in ((axes[0], 1e-5, 3e-3), (axes[1], 1e-5, 3e-3)):
        ax.plot([lo, hi], [lo, hi], color="0.5", lw=0.6, ls="--", label="estimate = truth")
        ax.set(xscale="log", yscale="log", xlim=(lo, hi), ylim=(lo, hi))
    axes[0].axhline(1e-3, color=OI["vermillion"], lw=0.6, ls=":", label="acceptance bar 1e-3")
    axes[0].set(xlabel="true largest relative error, scored wall values", ylabel="estimated (the score)",
                title="(a) acceptance score")
    axes[1].set(xlabel="true |φ(0) error|", ylabel="estimated |φ(0) error|", title="(b) φ(0), not scored")
    xs = np.array([t["mean_residual_mse"] for t in table])
    ys = np.array([t["max_field_rel_l2"] for t in table])
    slope, icept = np.polyfit(np.log10(xs), np.log10(ys), 1)
    rho = np.corrcoef(np.log10(xs), np.log10(ys))[0, 1]
    xx = np.logspace(np.log10(xs.min()), np.log10(xs.max()), 20)
    axes[2].plot(xx, 10 ** icept * xx ** slope, color="0.5", lw=0.6, ls="--",
                 label=f"fit: slope {slope:.2f}, r = {rho:.2f}")
    axes[2].set(xscale="log", yscale="log", xlabel="residual MSE, evaluation grid",
                ylabel="largest field relative L2 error", title="(c) residual against true error")
    axes[0].legend(frameon=False, fontsize=5.5, loc="lower right")
    axes[1].legend(frameon=False, fontsize=5.5, loc="upper left")
    axes[2].legend(frameon=False, fontsize=5.5, loc="upper left")
    fig.suptitle("FD3: can the run judge itself without the reference?")
    save(fig, out / "FD3_self_check")
    caption("FD3", "Self check against truth",
            "(a) The acceptance score (Newton-step estimate, four wall values) against the true error. (b) The "
            "same estimate for φ(0), which the score does not use: it tracks the truth closely. (c) Residual MSE on "
            f"the 4 001-point grid against the true field error, with a log-log fit (slope {slope:.2f}, "
            f"r = {rho:.2f}). Form: the Acta Numerica survey's point that the loss is not the error (pp. 657, 687) "
            "and the train against test plots of the overfitting paper (Fig. 1d).")
    return table, slope, rho


def fd4_error_path(rows, timing, out):
    """Error after Adam and at the end against time, and solve_bvp."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 66 * MM), layout="constrained")
    for ax, (k_end, k_adam, label) in zip(axes, (("max_field_rel_l2", "after_adam_max_field_rel_l2", "largest field relative L2"),
                                                  ("wall_rel_max", "after_adam_wall_rel_max", "largest relative wall error"))):
        for r in rows:
            col, _, mk = ARMS[r["arm"]]
            t0, t1 = r["adam_seconds"] / 3600, r["wall_seconds"] / 3600
            ax.plot([t0, t1], [r[k_adam], r[k_end]], color=col, lw=0.5, alpha=0.6)
            ax.scatter(t0, r[k_adam], marker=mk, facecolor="white", edgecolor=col, s=14, lw=0.8)
            ax.scatter(t1, r[k_end], marker=mk, color=col, s=14, label=r["arm"] if r["seed"] == 0 else None)
            if r["after_adam_nearest_branch"] == "A":
                ax.annotate("A", (t0, r[k_adam]), fontsize=5, xytext=(2, 2), textcoords="offset points")
        if timing and k_end == "wall_rel_max":
            for row in timing["rows"]:
                ax.scatter(row["median_seconds"] / 3600, row["wall_rel_max"], marker="x", color="k", s=14)
            ax.scatter([], [], marker="x", color="k", s=14, label="solve_bvp, 6 tolerances")
        ax.set(xscale="log", yscale="log", xlabel="hours from the start of the run", ylabel=label)
        ax.xaxis.set_minor_formatter(plt.NullFormatter())
        ax.legend(frameon=False, fontsize=6, loc="lower left" if k_end == "max_field_rel_l2" else "upper center")
    axes[0].set_xticks([0.3, 0.5, 1, 2, 4], ["0.3", "0.5", "1", "2", "4"])
    axes[0].set_title("hollow: after Adam, filled: final (after L-BFGS and LM)")
    axes[1].set_title("solve_bvp: 0.16 to 0.33 s on one CPU thread")
    fig.suptitle("FD4: Adam ends far from the solution (18 of 20 runs nearer branch B); the refine chain does the work")
    letters(axes)
    save(fig, out / "FD4_error_path")
    caption("FD4", "Error path over training time",
            "Each run as two points: after Adam (hollow, at the Adam time) and final (filled). Runs marked A "
            "were nearer branch A after Adam; all others were nearer branch B. solve_bvp is shown at its six "
            "tolerances. Times of B1 to B3 include sharing the GPU with a second run (FD8). Form: the accuracy "
            "against wall time plots of the pitfalls report (Fig. 5) and the PINN against FEM study (Figs. 2, 4).")


def fd5_lm_tail(rows, runs, out):
    """Levenberg-Marquardt loss in every run, scaled to its value at the first LM step."""
    fig, axes = plt.subplots(1, 4, figsize=(WIDE, 58 * MM), layout="constrained", sharey=True)
    tails = []
    for ax, arm in zip(axes, ARMS):
        col, ls, _ = ARMS[arm]
        for r in (r for r in rows if r["arm"] == arm):
            lm = [(int(h["step"]), float(h["loss"])) for h in history(runs, r["run_id"]) if h["phase"] == "lm"]
            steps, loss = map(np.array, zip(*lm))
            ax.semilogy(steps, loss / loss[0], color=col, lw=0.8)
            last = loss[-1] / loss[np.searchsorted(steps, steps[-1] - 60)]
            tails.append({"run_id": r["run_id"], "lm_first": loss[0], "lm_last": loss[-1],
                          "drop_last_60_steps": last, "lm_steps": int(steps[-1])})
        drops = [t["drop_last_60_steps"] for t in tails if t["run_id"].startswith(f"bvp-{arm}-")]
        ax.set(title=f"{arm}: ×{np.median(drops):.2f} over the last 60", xlabel="LM step")
        ax.axvline(200, color="0.6", lw=0.5, ls=":")
    axes[0].set_ylabel("LM loss / loss at the first LM step")
    fig.suptitle("FD5: the loss still falls at the last of the 260 Levenberg-Marquardt steps in every run\n"
                 "(title: median factor by which the loss fell over steps 200 to 260)")
    save(fig, out / "FD5_lm_tail")
    caption("FD5", "Levenberg-Marquardt tail",
            "LM loss (balanced scale) of every run over its 260 steps, divided by its first value. The title gives "
            "the median factor by which the loss still fell over the last 60 steps. The budget stopped every run, "
            "not a convergence test. Form: the phase-marked convergence plots of the micropolar (Fig. 5) and "
            "cylinder (Fig. 4) papers, drawn for every seed.")
    return tails


def fd6_where(rows, runs, ref, out):
    """Largest error and largest residual per window, every run."""
    eta, zr = ref["eta"], ref["z"]
    scale = {n: np.abs(zr[i]).max() for n, i in FIELDS}
    err = {arm: [] for arm in ARMS}
    res = {arm: [] for arm in ARMS}
    table = []
    for r in rows:
        with np.load(run_file(runs, r["run_id"], "pred_eval.npz"), allow_pickle=False) as d:
            z, R = d["z"], np.abs(d["R"])
        e_run, r_run = [], []
        for a, b in WINDOWS:
            m = (eta >= a) & (eta <= b)
            e = max(np.abs(z[i][m] - zr[i][m]).max() / scale[n] for n, i in FIELDS)
            q = R[:, m].max()
            e_run.append(e)
            r_run.append(q)
            table.append({"run_id": r["run_id"], "window": f"{a:g}-{b:g}", "largest_scaled_error": e,
                          "largest_residual": q})
        err[r["arm"]].append(e_run)
        res[r["arm"]].append(r_run)
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 62 * MM), layout="constrained")
    x = np.arange(len(WINDOWS))
    for ax, data, label in ((axes[0], err, "largest |error| / max|field|, five fields"),
                            (axes[1], res, "largest |residual|, five equations")):
        for k, arm in enumerate(ARMS):
            col, _, mk = ARMS[arm]
            v = np.array(data[arm])
            xs = x + (k - 1.5) * 0.18
            ax.bar(xs, np.median(v, 0), 0.17, color=col, alpha=0.35, label=arm)
            for row in v:
                ax.scatter(xs, row, marker=mk, color=col, s=6, zorder=3)
        ax.set(yscale="log", ylabel=label)
        ax.set_xticks(x, [f"[{a:g}, {b:g}]" for a, b in WINDOWS])
        ax.set_xlabel("η window (B1 to B3 window edges)")
    axes[0].legend(frameon=False, ncol=4, fontsize=6)
    axes[0].set_title("error: about the same size in every window")
    axes[1].set_title("residual: largest by far in [0, 0.5]")
    fig.suptitle("FD6: the residual points at the wall layer, the error does not sit there alone")
    letters(axes)
    save(fig, out / "FD6_error_and_residual_by_window")
    caption("FD6", "Error and residual by window",
            "Per window, the largest absolute error over f, g, θ, φ, χ (each divided by the largest |value| of "
            "that field in the reference) and the largest pointwise residual on the 4 001-point grid. Bars: median "
            "over seeds; dots: each seed. Form: the pointwise error and residual pair of the Falkner-Skan paper "
            "(Fig. 3) and the residual between training points of the overfitting paper (Fig. 3), summed up by window.")
    return table


def fd7_b1(rows, runs, ref, out, cap):
    """B1: the interface weight over Adam, and the residual at the window edges."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 60 * MM), layout="constrained")
    eta = ref["eta"]
    for r in (r for r in rows if r["arm"] == "B1"):
        h = [x for x in history(runs, r["run_id"]) if x["phase"] == "adam" and x["w1"]]
        steps = [int(x["step"]) for x in h]
        axes[0].plot(steps, [float(x["w1"]) / float(x["w0"]) for x in h], lw=0.8, label=f"seed {r['seed']}")
    axes[0].axhline(cap, color="0.4", ls="--", lw=0.6, label=f"cap {cap:g}")
    axes[0].set(yscale="log", xlabel="Adam step", ylabel="interface weight / equation weight",
                title="(a) B1 weight ratio reaches the cap by step 5 000 to 10 000")
    axes[0].legend(frameon=False, fontsize=6, ncol=2)
    for arm in ("B0", "B1"):
        col, ls, _ = ARMS[arm]
        for r in (r for r in rows if r["arm"] == arm):
            with np.load(run_file(runs, r["run_id"], "pred_eval.npz"), allow_pickle=False) as d:
                Rm = np.abs(d["R"]).max(0)
            axes[1].semilogy(eta, Rm + 1e-18, color=col, ls=ls, lw=0.5, alpha=0.8,
                             label=f"{arm}, 5 seeds" if r["seed"] == 0 else None)
    for e in (0.5, 2.0, 6.0):
        axes[1].axvline(e, color="0.5", ls=":", lw=0.6)
    axes[1].set(xlim=(0.2, 8), xscale="log", xlabel="η (dotted: B1 window edges)", ylabel="largest |residual|",
                title="(b) B1 has residual spikes at its window edges")
    axes[1].xaxis.set_minor_formatter(plt.NullFormatter())
    axes[1].set_xticks([0.2, 0.5, 1, 2, 4, 6, 8], ["0.2", "0.5", "1", "2", "4", "6", "8"])
    axes[1].legend(frameon=False, fontsize=6)
    fig.suptitle("FD7: what the window split of B1 costs")
    save(fig, out / "FD7_b1_interface")
    caption("FD7", "B1 interface",
            "(a) Ratio of B1's interface weight to its equation weight over Adam, five seeds, with the cap of 1000. "
            "(b) Largest pointwise residual of B0 and B1 near the window edges 0.5, 2 and 6. Form: the weight "
            "trajectories of the NTK paper (Fig. 8a) and the Falkner-Skan paper (Fig. 4b), and its pointwise "
            "residual (Fig. 3b).")


def fd8_time(rows, logs, out):
    """Wall time per run against runs at once, with the alone timings of the timing step."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 60 * MM), layout="constrained")
    for k, arm in enumerate(ARMS):
        col, _, mk = ARMS[arm]
        for r in (r for r in rows if r["arm"] == arm):
            n = r["runs_at_once"] if isinstance(r["runs_at_once"], float) else 1.0
            alone_unrecorded = not isinstance(r["runs_at_once"], float)
            axes[0].scatter(k + (n - 1.5) * 0.3, r["wall_seconds"] / 3600, marker=mk, s=18,
                            color="white" if n == 1 else col, edgecolor=col)
            axes[1].scatter(k + (n - 1.5) * 0.3, r["lm_seconds"] / r["lm_steps"], marker=mk, s=18,
                            color="white" if n == 1 else col, edgecolor=col)
    for name in ("B0", "B1"):
        p = logs / f"timing-cuda-{name}.json"
        if p.exists():
            t = jload(p)
            k = list(ARMS).index(name)
            axes[1].hlines(t["lm_step_s"], k - 0.4, k + 0.4, color="k", lw=1.0)
    axes[1].plot([], [], color="k", lw=1.0, label="timing step, alone")
    axes[0].scatter([], [], marker="o", color="white", edgecolor="k", label="alone (B0: from the session log)")
    axes[0].scatter([], [], marker="o", color="k", label="two runs at once")
    for ax, yl in ((axes[0], "hours per run"), (axes[1], "seconds per LM step")):
        ax.set_xticks(range(4), list(ARMS))
        ax.set(ylabel=yl, ylim=(0, None))
        ax.legend(frameon=False, fontsize=6)
    axes[0].set_title("(a) wall time per run (left: alone, right: shared)")
    axes[1].set_title("(b) LM step time: sharing the T4 about doubles it")
    fig.suptitle("FD8: run times depend on how many runs shared the GPU, not only on the arm")
    save(fig, out / "FD8_time_and_sharing")
    caption("FD8", "Time and sharing",
            "(a) Hours per run and (b) seconds per Levenberg-Marquardt step, hollow when the run trained alone, "
            "filled when it shared the T4 with a second run. B0's runs have no schedule.json, but the session log "
            "shows they ran one at a time. Black bars: the alone timing step of the main run (B0, B1). Form: the "
            "cost profiles of the micropolar paper (Fig. 6) and the same-hardware rule of the PINN against FEM study.")


def fd9_phi_budget(rows, runs, ref, out):
    """Where the φ shift comes from. φ appears without a derivative only in R18 (κ/q f φ) and in the far
    condition φ′ + (m_p φ − (Nt/Nb) m θ)/q = 0 at η = L (reference/equations.py far_conditions), so the far
    condition sets the level of φ. Both the PINN (exact mode) and the reference meet it, so the φ error at L
    splits exactly into the parts from the θ, φ′ and f errors at L. Changing one input at a time."""
    from bvp_pinn.config import load_case
    p, _ = load_case()
    zr = ref["z"]
    q = float(ref["eta"][-1]) + p["kappa"]

    def phi_L(f, th, ph1):
        A = 1 + (p["theta_w"] - 1) * th
        m = p["Pr"] * p["kappa"] * f / (1 + p["Nr"] * A ** 3)
        mp = p["Le"] * p["Pr"] * p["kappa"] * f
        return (p["Nt"] / p["Nb"] * m * th - q * ph1) / mp

    base = phi_L(zr[0, -1], zr[6, -1], zr[9, -1])
    assert abs(base - zr[8, -1]) < 1e-9, "the reference must meet its own far condition"
    table = []
    for r in rows:
        with np.load(run_file(runs, r["run_id"], "pred_eval.npz"), allow_pickle=False) as d:
            z = d["z"]
        table.append({"run_id": r["run_id"], "arm": r["arm"], "seed": r["seed"],
                      "dphi_0": z[8, 0] - zr[8, 0], "dphi_L": z[8, -1] - zr[8, -1], "dtheta_L": z[6, -1] - zr[6, -1],
                      "from_theta_L": phi_L(zr[0, -1], z[6, -1], zr[9, -1]) - base,
                      "from_ph1_L": phi_L(zr[0, -1], zr[6, -1], z[9, -1]) - base,
                      "from_f_L": phi_L(z[0, -1], zr[6, -1], zr[9, -1]) - base})
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 64 * MM), layout="constrained", width_ratios=(1.6, 1))
    ax = axes[0]
    x = np.arange(len(table))
    parts = [("from_theta_L", "from the θ(L) error", OI["orange"]), ("from_ph1_L", "from the φ′(L) error", OI["sky"]),
             ("from_f_L", "from the f(L) error", OI["grey"])]
    pos, neg = np.zeros(len(table)), np.zeros(len(table))
    for key, label, col in parts:
        v = np.array([t[key] for t in table])
        ax.bar(x, v, 0.7, bottom=np.where(v >= 0, pos, neg), color=col, label=label)
        pos, neg = pos + np.clip(v, 0, None), neg + np.clip(v, None, 0)
    ax.scatter(x, [t["dphi_L"] for t in table], marker="_", color="k", s=40, zorder=3, label="φ error at η = L")
    ax.scatter(x, [t["dphi_0"] for t in table], marker="o", facecolor="white", edgecolor="k", s=12, zorder=3,
               label="φ error at the wall")
    ax.axhline(0, color="0.5", lw=0.5)
    ax.set_xticks(x, [f"{t['arm']}\ns{t['seed']}" for t in table], fontsize=5.5)
    ax.set(ylabel="φ_PINN − φ_ref", title="(a) the far condition splits the φ error at η = L")
    ax.legend(frameon=False, fontsize=5.5, ncol=2, loc="upper right")
    ax = axes[1]
    xs = np.array([t["dtheta_L"] for t in table])
    ys = np.array([t["dphi_0"] for t in table])
    for t in table:
        col, _, mk = ARMS[t["arm"]]
        ax.scatter(t["dtheta_L"], t["dphi_0"], marker=mk, color=col, s=16, label=t["arm"] if t["seed"] == 0 else None)
    k = float(np.sum(xs * ys) / np.sum(xs * xs))
    rho = float(np.corrcoef(xs, ys)[0, 1])
    xx = np.linspace(xs.min(), xs.max(), 10)
    ax.plot(xx, k * xx, color="0.5", ls="--", lw=0.6, label=f"φ(0) error ≈ {k:.1f} × θ(L) error, r = {rho:.2f}")
    ax.axhline(0, color="0.8", lw=0.5)
    ax.axvline(0, color="0.8", lw=0.5)
    ax.set(xlabel="θ error at η = L (× 1e-4)", ylabel="φ error at the wall", title="(b) the wall error follows the θ tail error")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v * 1e4:g}"))
    ax.legend(frameon=False, fontsize=5.5, loc="upper left")
    fig.suptitle("FD9: the φ(0) error starts as a θ error at the far end, passed to φ by the far condition")
    save(fig, out / "FD9_phi_error_budget")
    caption("FD9", "Where the φ(0) error comes from",
            "φ appears without a derivative only in R18 and in the far condition at η = L, so the far condition "
            "sets the level of φ. (a) For every run, the φ error at η = L split into the parts caused by the "
            "θ(L), φ′(L) and f(L) errors (one input changed at a time; their sum is within 1.5 % of the bar mark), "
            "and the φ error at the wall. (b) φ error at the wall against θ error at η = L, with a fit through zero "
            f"(slope {k:.1f}, r = {rho:.2f}). Ours: no paper in our review splits an error this way.")
    return table, k, rho


def write_csv(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default="P4")
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    ap.add_argument("--results", default=None)
    ap.add_argument("--logs", default=None, help="folder with timing-cuda-*.json (default results/<c>/campaign/logs)")
    a = ap.parse_args(argv)
    results = Path(a.results) if a.results else ROOT / "results" / a.campaign
    runs = Path(a.runs)
    logs = Path(a.logs) if a.logs else results / "campaign" / "logs"
    out = results / "diagnosis"
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(STYLE)
    rows = read_rows(results)
    with np.load(REF, allow_pickle=False) as d:
        ref = {k: d[k] for k in d.files}
    timing_path = results / "classical_timing.json"
    timing = jload(timing_path) if timing_path.exists() else None
    cap = jload(run_file(runs, rows[0]["run_id"], "config.json"))["weight_cap"]

    wall = fd1_wall_map(rows, runs, out)
    absmed, relmed = fd2_phi_offset(rows, runs, ref, out)
    check, slope, rho = fd3_self_check(rows, runs, out)
    fd4_error_path(rows, timing, out)
    tails = fd5_lm_tail(rows, runs, out)
    windows = fd6_where(rows, runs, ref, out)
    fd7_b1(rows, runs, ref, out, cap)
    fd8_time(rows, logs, out)
    budget, k_phi, rho_phi = fd9_phi_budget(rows, runs, ref, out)
    write_csv(out / "phi_budget.csv", budget)

    write_csv(out / "wall_errors.csv", [{"run_id": r["run_id"], **{k: v for (k, _), v in zip(WALL, row)}}
                                        for r, row in zip(rows, wall)])
    write_csv(out / "self_check.csv", check)
    write_csv(out / "lm_tail.csv", tails)
    write_csv(out / "windows.csv", windows)
    lines = ["# Diagnosis figures, campaign " + a.campaign, "",
             "Built by `uv run python -I tools/diagnose_campaign.py`. Data in the CSV files next to the figures.", ""]
    for fid, title, text in CAPTIONS:
        lines += [f"## {fid}: {title}", "", text, ""]
    lines += ["## Numbers used in the text", "",
              f"- Median absolute wall error over the 20 runs: " + ", ".join(f"{n} {v:.1e}" for (_, n), v in zip(WALL, absmed)),
              f"- Median relative wall error over the 20 runs: " + ", ".join(f"{n} {v:.1e}" for (_, n), v in zip(WALL, relmed)),
              f"- FD3c log-log fit of field error on residual MSE: slope {slope:.2f}, r = {rho:.2f}",
              f"- FD9b fit through zero of the wall φ error on the θ error at η = L: slope {k_phi:.2f}, r = {rho_phi:.3f}", ""]
    (out / "captions.md").write_text("\n".join(lines))
    print(f"wrote {len(CAPTIONS)} figures and 5 tables to {out}")


if __name__ == "__main__":
    main()

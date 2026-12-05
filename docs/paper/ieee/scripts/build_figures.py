"""Build the result figures of the IEEE paper from the saved campaign P4 files. Trains nothing.

Run from the repository root:
    uv run python -I docs/paper/ieee/scripts/build_figures.py

Reads (never writes): results/P4/summary.csv, results/P4/classical_timing.json,
results/P4/diagnosis/phi_budget.csv, reference/locked-branchA-L20-tol1e-08/reference.npz,
runs/main-run-P4/runs/<run_id>/{pred_eval.npz, metrics.json}.
Writes: docs/paper/ieee/figures/fig_*.pdf and fig_*_gray.png (grayscale check), and
docs/paper/ieee/notes/figure-numbers.md with every number a caption or the text takes from here.

Style: one IEEE column (88 mm), serif text at 7.5 pt, Okabe-Ito colours with a different marker
per arm so the arms stay apart in grayscale. Arm names follow the paper (Table IV):
B0 Single, B1 Split, B2 Staged-P, B3 Staged-S.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "docs" / "paper" / "ieee" / "figures"
NOTES = ROOT / "docs" / "paper" / "ieee" / "notes" / "figure-numbers.md"
RUNS = ROOT / "runs" / "main-run-P4" / "runs"
P4 = ROOT / "results" / "P4"
REF = ROOT / "reference" / "locked-branchA-L20-tol1e-08" / "reference.npz"

ARMS = ["B0", "B1", "B2", "B3"]
NAME = {"B0": "Single", "B1": "Split", "B2": "Staged-P", "B3": "Staged-S"}
COLOR = {"B0": "#0072B2", "B1": "#D55E00", "B2": "#009E73", "B3": "#CC79A7"}
MARK = {"B0": "o", "B1": "s", "B2": "^", "B3": "D"}
LINE = {"B0": "-", "B1": "--", "B2": "-.", "B3": ":"}
W = 88 / 25.4  # one IEEE column, inches
KAPPA = 0.2
STATE = {"f": 0, "f1": 1, "f2": 2, "g": 4, "theta": 6, "th1": 7, "phi": 8, "ph1": 9, "chi": 10, "ch1": 11}
WALL = ["f2_0", "theta_0", "th1_0", "phi_0", "ph1_0", "g1_0", "ch1_0"]
SCORE = ["f2_0", "theta_0", "th1_0", "ph1_0"]

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5, "legend.fontsize": 6.5,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.linewidth": 0.6, "lines.linewidth": 0.9,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
    "legend.frameon": False, "pdf.fonttype": 42, "savefig.dpi": 600, "axes.spines.top": False,
    "axes.spines.right": False, "legend.handlelength": 1.6, "legend.borderaxespad": 0.3,
})

notes: list[str] = []


def note(line: str) -> None:
    notes.append(line)


def summary() -> list[dict]:
    with open(P4 / "summary.csv") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except ValueError:
                pass
        r["seed"] = int(r["seed"])
    return rows


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf")
    gray = NOTES.parent / "gray-check" / f"{name}_gray.png"
    gray.parent.mkdir(exist_ok=True)
    fig.savefig(gray, dpi=200)
    from PIL import Image  # grayscale copy for the check; not used by the paper

    Image.open(gray).convert("L").save(gray)
    plt.close(fig)


def median_seed(rows, arm, key="wall_rel_max"):
    sub = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r[key])
    return sub[len(sub) // 2]


def fig_profiles(rows, ref):
    """PINN (median seed per arm) on the reference: f', theta, phi, chi against q = eta + kappa."""
    eta, z = ref["eta"], ref["z"]
    q = eta + KAPPA
    fig, axes = plt.subplots(2, 2, figsize=(W, 2.15), layout="constrained", sharex=True)
    panels = [("f1", r"$f'$"), ("theta", r"$\theta$"), ("phi", r"$\phi$"), ("chi", r"$\chi$")]
    marks = np.unique(np.geomspace(1, len(eta) - 1, 16).astype(int))
    for ax, (key, label) in zip(axes.flat, panels):
        i = STATE[key]
        ax.plot(q, z[i], color="black", lw=0.9, label="reference", zorder=1)
        for j, arm in enumerate(ARMS):
            run = median_seed(rows, arm)
            p = np.load(RUNS / run["run_id"] / "pred_eval.npz")
            idx = marks[j::4] if len(marks) > 4 else marks
            ax.plot(q[idx], p["z"][i][idx], ls="none", marker=MARK[arm], ms=3.2, mfc="none", mew=0.8,
                    color=COLOR[arm], label=NAME[arm], zorder=2)
        ax.set_xscale("log")
        ax.set_ylabel(label)
        ax.axhline(0, color="0.75", lw=0.5, zorder=0)
    for ax in axes[1]:
        ax.set_xlabel(r"$q=\eta+\kappa$ (log scale)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=5, handletextpad=0.2, columnspacing=0.8)
    save(fig, "fig_profiles")
    note("fig_profiles: median seed by largest relative wall error: " + ", ".join(
        f"{NAME[a]} seed {median_seed(rows, a)['seed']}" for a in ARMS))


def fig_error_along_eta(rows, ref):
    """Signed theta and phi error along eta, every run; then the largest equation residual."""
    eta, z = ref["eta"], ref["z"]
    q = eta + KAPPA
    fig, axes = plt.subplots(3, 1, figsize=(W, 2.85), layout="constrained", sharex=True,
                             height_ratios=[1, 1, 0.9])
    spread = []
    for r in rows:
        p = np.load(RUNS / r["run_id"] / "pred_eval.npz")
        for ax, key in zip(axes[:2], ["theta", "phi"]):
            err = p["z"][STATE[key]] - z[STATE[key]]
            ax.plot(q, err * 1e4, color=COLOR[r["arm"]], ls=LINE[r["arm"]], lw=0.7, alpha=0.9)
            if key == "phi":
                spread.append((r["run_id"], err[0], err.min(), err.max()))
    for ax, key in zip(axes[:2], [r"$\theta$", r"$\phi$"]):
        ax.axhline(0, color="0.6", lw=0.5)
        ax.set_ylabel(key + r" error ($\times 10^{-4}$)")
    peak = {}
    for a in ARMS:
        run = median_seed(rows, a)
        p = np.load(RUNS / run["run_id"] / "pred_eval.npz")
        res = np.abs(p["R"]).max(axis=0)
        axes[2].plot(q, res, color=COLOR[a], ls=LINE[a], lw=0.7)
        wall = eta <= 0.5
        peak[a] = (res[wall].max(), res[~wall].max())
    axes[2].set_yscale("log")
    axes[2].set_ylabel(r"largest $|R_k|$")
    for e in (0.5, 2, 6):
        axes[2].axvline(e + KAPPA, color="0.8", lw=0.5, zorder=0)
    for ax, tag in zip(axes, "abc"):
        ax.set_xscale("log")
        ax.text(0.005, 0.97, f"({tag})", transform=ax.transAxes, va="top", fontsize=7)
    axes[2].set_xlabel(r"$q=\eta+\kappa$ (log scale)")
    for arm in ARMS:
        axes[0].plot([], [], color=COLOR[arm], ls=LINE[arm], label=NAME[arm])
    axes[0].legend(loc="upper left", ncol=2, handlelength=2.2, bbox_to_anchor=(0.06, 1.0))
    save(fig, "fig_error_eta")
    same_sign = sum(1 for _, e0, lo, hi in spread if lo * hi > 0)
    note(f"fig_error_eta: phi error keeps one sign over [0, 20] in {same_sign} of {len(spread)} runs")
    ratio = [min(abs(lo), abs(hi)) / max(abs(lo), abs(hi)) for _, e0, lo, hi in spread if lo * hi > 0]
    if ratio:
        note(f"fig_error_eta: in those runs, smallest |phi error| / largest |phi error| over [0, 20]: "
             f"median {np.median(ratio):.2f}, range {min(ratio):.2f} to {max(ratio):.2f}")
    note("fig_error_eta (c): median-seed run, largest |R_k| in [0, 0.5] and outside it: " + "; ".join(
        f"{NAME[a]} {peak[a][0]:.2g} and {peak[a][1]:.2g}" for a in ARMS))


def fig_farfield():
    """How the equations behave far out: power-law tails, and what zero far values do (l_study.npz)."""
    d = np.load(ROOT / "reference" / "l_study.npz")
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.85), layout="constrained")
    ref_eta, ref_z = d["A_asymptotic_L160_eta"], d["A_asymptotic_L160_z"]
    q = ref_eta + KAPPA
    ax = axes[0]
    ax.plot(q, ref_z[STATE["theta"]], color="black", lw=1.0, label=r"$\theta$")
    ax.plot(q, ref_z[STATE["f1"]], color="0.55", lw=1.0, ls="--", label=r"$f'$")
    # power-law fit of theta on [20, 160] in log-log, to show the slope
    m = (q >= 20.2) & (q <= 160)
    slope, icpt = np.polyfit(np.log(q[m]), np.log(ref_z[STATE["theta"]][m]), 1)
    qq = np.geomspace(1, 160, 20)
    ax.plot(qq, np.exp(icpt) * qq ** slope, color="#0072B2", lw=0.8, ls=":",
            label=f"$q^{{{slope:.3f}}}$")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(1e-6, 1)
    ax.set_xlabel(r"$q=\eta+\kappa$")
    ax.set_ylabel("value (log scale)")
    ax.legend(loc="lower left", handlelength=1.6)
    ax.set_title("(a) asymptotic form, $L=160$", loc="left", pad=2, fontsize=7)
    ax = axes[1]
    ax.plot(q, ref_z[STATE["phi"]], color="black", lw=1.0,
            label=f"asymptotic: ${ref_z[STATE['phi']][0]:.3f}$")
    for L, ls in [(10, "--"), (40, "-."), (160, ":")]:
        e, zz = d[f"A_dirichlet_L{L}_eta"], d[f"A_dirichlet_L{L}_z"]
        ax.plot(e + KAPPA, zz[STATE["phi"]], color="#D55E00", lw=0.9, ls=ls,
                label=f"zero, $L={L}$: ${zz[STATE['phi']][0]:.3f}$")
    ax.set_xscale("log")
    ax.axhline(0, color="0.8", lw=0.5, zorder=0)
    ax.set_xlabel(r"$q=\eta+\kappa$")
    ax.set_ylabel(r"$\phi$")
    ax.legend(loc="lower right", handlelength=1.5, fontsize=5.8, borderaxespad=0.1,
              title=r"$\phi(0)$", title_fontsize=6)
    ax.set_title(r"(b) $\phi$: zero far values", loc="left", pad=2, fontsize=7)
    save(fig, "fig_farfield")
    i20 = np.argmin(abs(ref_eta - 20))
    note(f"fig_farfield: theta power-law slope on q in [20.2, 160] (asymptotic L = 160): {slope:.4f}")
    note(f"fig_farfield: asymptotic L = 160 at eta = 20: theta {ref_z[STATE['theta']][i20]:.4f}, "
         f"phi {ref_z[STATE['phi']][i20]:.4f}, f' {ref_z[STATE['f1']][i20]:.2e}")
    for L in (10, 40, 160):
        zz = d[f"A_dirichlet_L{L}_z"]
        note(f"fig_farfield: zero far values at L = {L}: phi(0) {zz[STATE['phi']][0]:.4f}, theta(0) {zz[STATE['theta']][0]:.4f}")
    note(f"fig_farfield: asymptotic L = 160: phi(0) {ref_z[STATE['phi']][0]:.4f}, theta(0) {ref_z[STATE['theta']][0]:.4f}")


def six_wall(r):
    return max(r[f"wall_rel_{k}"] for k in ["f2_0", "theta_0", "th1_0", "ph1_0", "g1_0", "ch1_0"])


def fig_seeds(rows):
    """Every seed of every arm, paired seeds joined, median bar."""
    metrics = [(six_wall, "six wall values\n(no $\\phi(0)$)"),
               (lambda r: r["wall_rel_phi_0"], "$\\phi(0)$"),
               (lambda r: r["max_field_rel_l2"], "largest field\nrelative $L^2$")]
    fig, axes = plt.subplots(1, 3, figsize=(W, 1.8), layout="constrained")
    for ax, (fn, title) in zip(axes, metrics):
        vals = {a: {r["seed"]: fn(r) for r in rows if r["arm"] == a} for a in ARMS}
        for s in range(5):
            ax.plot(range(4), [vals[a][s] for a in ARMS], color="0.78", lw=0.5, zorder=0)
        for j, a in enumerate(ARMS):
            v = list(vals[a].values())
            ax.plot([j] * 5, v, ls="none", marker=MARK[a], ms=3.2, color=COLOR[a], mfc=COLOR[a], zorder=2)
            ax.plot([j - 0.28, j + 0.28], [np.median(v)] * 2, color="black", lw=1.0, zorder=3)
        ax.set_yscale("log")
        ax.set_xticks(range(4), [NAME[a] for a in ARMS], rotation=60, ha="right", rotation_mode="anchor")
        ax.set_xlim(-0.5, 3.5)
        ax.set_title(title, pad=2)
    axes[0].set_ylabel("relative error")
    save(fig, "fig_seeds")
    for fn, title in metrics:
        name = title.replace("\n", " ")
        vals = {a: {r["seed"]: fn(r) for r in rows if r["arm"] == a} for a in ARMS}
        line = []
        for a in ARMS:
            for b in ARMS:
                if a != b:
                    wins = sum(vals[a][s] < vals[b][s] for s in range(5))
                    line.append(f"{NAME[a]}<{NAME[b]} {wins}/5")
        med = ", ".join(f"{NAME[a]} {np.median(list(vals[a].values())):.2g} "
                        f"({min(vals[a].values()):.2g} to {max(vals[a].values()):.2g})" for a in ARMS)
        note(f"fig_seeds [{name}]: medians (range) {med}")
        note(f"fig_seeds [{name}]: paired wins (row smaller) " + "; ".join(line))


def fig_time(rows):
    """Largest relative wall error against wall time: PINN after Adam and final, solve_bvp."""
    ct = json.loads((P4 / "classical_timing.json").read_text())
    fig, ax = plt.subplots(figsize=(W, 1.8), layout="constrained")
    for a in ARMS:
        sub = [r for r in rows if r["arm"] == a]
        ax.plot([r["adam_seconds"] for r in sub], [r["after_adam_wall_rel_max"] for r in sub], ls="none",
                marker=MARK[a], ms=3.2, mfc="none", mew=0.7, color=COLOR[a])
        ax.plot([r["wall_seconds"] for r in sub], [r["wall_rel_max"] for r in sub], ls="none",
                marker=MARK[a], ms=3.4, color=COLOR[a], label=NAME[a])
    t = [row["median_seconds"] for row in ct["rows"]]
    e = [row["wall_rel_max"] for row in ct["rows"]]
    ax.plot(t, e, ls="none", marker="*", ms=5, color="black", label="solve_bvp")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("wall time (s)")
    ax.set_ylabel("largest relative wall error")
    ax.legend(loc="lower right", ncol=1, handletextpad=0.2)
    ax.text(7e2, 3, "after Adam (hollow)", fontsize=6.5, va="center", ha="right")
    ax.text(7e2, 3e-3, "final (filled)", fontsize=6.5, va="center", ha="right")
    ax.text(0.45, 1.2e-4, "solve_bvp, six tolerances", fontsize=6.5, va="center", ha="left")
    save(fig, "fig_time")
    fin = [r["wall_rel_max"] for r in rows]
    note(f"fig_time: PINN final largest relative wall error {min(fin):.2g} to {max(fin):.2g}; "
         f"after Adam {min(r['after_adam_wall_rel_max'] for r in rows):.2g} to "
         f"{max(r['after_adam_wall_rel_max'] for r in rows):.2g}")
    note(f"fig_time: PINN wall time {min(r['wall_seconds'] for r in rows):.0f} to "
         f"{max(r['wall_seconds'] for r in rows):.0f} s; solve_bvp {min(t):.3f} to {max(t):.3f} s, "
         f"error {min(e):.2g} to {max(e):.2g}")
    ratio = min(r["wall_seconds"] for r in rows) / ct["rows"][0]["median_seconds"]
    note(f"fig_time: fastest PINN run / solve_bvp at tol 1e-3: {ratio:.3g}")


def fig_phi(rows):
    """Wall phi error against theta error at eta = L (phi_budget.csv)."""
    with open(P4 / "diagnosis" / "phi_budget.csv") as fh:
        b = list(csv.DictReader(fh))
    x = np.array([float(r["dtheta_L"]) for r in b])
    y = np.array([float(r["dphi_0"]) for r in b])
    slope = float(x @ y / (x @ x))
    rr = float(np.corrcoef(x, y)[0, 1])
    fig, ax = plt.subplots(figsize=(W, 1.7), layout="constrained")
    xs = np.linspace(x.min() * 1.1, x.max() * 1.1, 2)
    ax.plot(xs * 1e4, slope * xs * 1e4, color="0.4", lw=0.8, ls="--",
            label=f"fit through 0: slope {slope:.2f}, $r$ = {rr:.2f}")
    for a in ARMS:
        m = [i for i, r in enumerate(b) if r["arm"] == a]
        ax.plot(x[m] * 1e4, y[m] * 1e4, ls="none", marker=MARK[a], ms=3.4, color=COLOR[a], label=NAME[a])
    ax.axhline(0, color="0.8", lw=0.5, zorder=0)
    ax.axvline(0, color="0.8", lw=0.5, zorder=0)
    ax.set_xlabel(r"$\theta$ error at $\eta=L$ ($\times 10^{-4}$)")
    ax.set_ylabel(r"$\phi$ error at the wall ($\times 10^{-4}$)")
    ax.legend(loc="upper left", handletextpad=0.2)
    save(fig, "fig_phi")
    share = [abs(float(r["from_theta_L"])) / (abs(float(r["from_theta_L"])) + abs(float(r["from_ph1_L"]))
                                              + abs(float(r["from_f_L"]))) for r in b]
    largest = sum(abs(float(r["from_theta_L"])) >= max(abs(float(r["from_ph1_L"])), abs(float(r["from_f_L"])))
                  for r in b)
    note(f"fig_phi: fit through zero slope {slope:.3f}, r {rr:.3f} over {len(b)} runs")
    note(f"fig_phi: theta(L) part is the largest of the three parts in {largest} of {len(b)} runs; "
         f"its share of the summed magnitudes: median {np.median(share):.2f}")


def fig_acceptance(rows):
    """Reference-free estimate against the true error: (a) the score, (b) phi(0)."""
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.85), layout="constrained")
    stats = []
    for r in rows:
        m = json.loads((RUNS / r["run_id"] / "metrics.json").read_text())
        ee, wall = m["error_estimate"], m["wall"]
        true4 = max(abs(wall[k]["rel_error"]) for k in SCORE)
        score = r["estimate_score"]
        est_phi = abs(ee["phi_0"]["estimated"])
        true_phi = abs(ee["phi_0"]["true"])
        axes[0].plot(true4, score, ls="none", marker=MARK[r["arm"]], ms=3.2, color=COLOR[r["arm"]])
        axes[1].plot(true_phi, est_phi, ls="none", marker=MARK[r["arm"]], ms=3.2, color=COLOR[r["arm"]])
        stats.append((r["run_id"], r["arm"], true4, score, true_phi, est_phi))
    for ax, lim in zip(axes, [(1e-5, 2e-3), (3e-5, 4e-3)]):
        ax.plot(lim, lim, color="0.4", lw=0.7, ls="--")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.set_aspect("equal")
    axes[0].axhline(1e-3, color="0.3", lw=0.6, ls=":")
    axes[0].text(1.2e-5, 1.15e-3, "bar $10^{-3}$", fontsize=6)
    axes[0].set_xlabel("true error, four scored values")
    axes[0].set_ylabel("score (estimate)")
    axes[1].set_xlabel(r"true $\phi(0)$ error (absolute)")
    axes[1].set_ylabel(r"estimated $\phi(0)$ error")
    axes[0].set_title("(a)", loc="left", pad=2)
    axes[1].set_title("(b)", loc="left", pad=2)
    for a in ARMS:
        axes[1].plot([], [], ls="none", marker=MARK[a], ms=3.2, color=COLOR[a], label=NAME[a])
    axes[1].legend(loc="upper left", handletextpad=0.1, fontsize=6, borderaxespad=0.1)
    save(fig, "fig_acceptance")
    under = [(rid, t / s) for rid, a, t, s, _, _ in stats if s < t]
    worst = max(under, key=lambda x: x[1]) if under else None
    note(f"fig_acceptance: score below the true four-value error in {len(under)} of {len(stats)} runs; "
         f"largest factor {worst[1]:.2f} ({worst[0]})" if worst else "fig_acceptance: score never below")
    staged = [(rid, t / s) for rid, a, t, s, _, _ in stats if a in ("B2", "B3")]
    note(f"fig_acceptance: Staged-P and Staged-S runs with true/score above 2: "
         f"{sum(v > 2 for _, v in staged)} of {len(staged)}")
    pr = [e / t for *_, t, e in stats]
    note(f"fig_acceptance: phi(0) estimate / true: median {np.median(pr):.2f}, range {min(pr):.2f} to {max(pr):.2f}")
    note(f"fig_acceptance: largest score {max(x[3] for x in stats):.2g}")
    note(f"fig_acceptance: true relative phi(0) error above 1e-3 (from summary.csv): "
         f"{sum(r['wall_rel_phi_0'] > 1e-3 for r in rows)} of {len(rows)} runs")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = summary()
    assert len(rows) == 20, len(rows)
    ref = np.load(REF)
    fig_farfield()
    fig_profiles(rows, ref)
    fig_error_along_eta(rows, ref)
    fig_seeds(rows)
    fig_time(rows)
    fig_phi(rows)
    fig_acceptance(rows)
    NOTES.write_text("# Numbers computed by scripts/build_figures.py\n\n"
                     "Rebuilt with every run of the script. Inputs are listed in the script header.\n\n"
                     + "\n".join(f"- {n}" for n in notes) + "\n")
    print("\n".join(notes))


if __name__ == "__main__":
    main()

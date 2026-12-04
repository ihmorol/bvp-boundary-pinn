"""Figure 4 of the paper draft (docs/paper/): pilot B0 runs against reference A.

Reads saved arrays only: runs/<id>/pred_eval.npz and the locked reference. Trains nothing.
Run: uv run python -I tools/build_paper_figures.py
"""
from pathlib import Path

import numpy as np

from bvp_pinn.figstyle import OI, MM, STYLE, letters, plt, save

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference/locked-branchA-L20-tol1e-08/reference.npz"
OUT = ROOT / "docs/paper/figures"

# Order of the 12 saved states: f, f1, f2, f3, g, g1, theta, th1, phi, ph1, chi, ch1.
FIELDS = [(1, "$f'$", OI["blue"], "-"), (6, r"$\theta$", OI["vermillion"], "--"),
          (8, r"$\phi$", OI["green"], "-."), (10, r"$\chi$", OI["purple"], ":")]
TAILS = [("bvp-B0-s0-3a276995", "seed 0, accepted", OI["blue"], "-"),
         ("bvp-B0-s0-ef1aa5d1", "E8, small unscaled loss", OI["vermillion"], "--"),
         ("bvp-B0-s0-2f46f204", "X4, balanced scale only", OI["green"], "-.")]


def load(run):
    d = np.load(ROOT / "runs" / run / "pred_eval.npz")
    return d["eta"], d["z"]


def main():
    plt.rcParams.update(STYLE)
    ref = np.load(REF)
    eta, zr = ref["eta"], ref["z"]
    fig, axes = plt.subplots(3, 1, figsize=(88 * MM, 122 * MM), constrained_layout=True)

    ax = axes[0]
    ax.plot(eta, zr[6], color=OI["black"], lw=2.2, alpha=0.35, label="reference A")
    for run, label, colour, ls in TAILS:
        e, z = load(run)
        assert np.allclose(e, eta)
        ax.plot(e, z[6], color=colour, ls=ls, label=label)
    ax.set_xlabel(r"$\eta$")
    ax.set_ylabel(r"$\theta$")
    ax.set_xlim(0, 20)
    ax.legend(frameon=False, loc="center right")

    for ax, run, title in [(axes[1], "bvp-B0-s0-3a276995", "seed 0"),
                           (axes[2], "bvp-B0-s1-3a276995", "seed 1")]:
        e, z = load(run)
        assert np.allclose(e, eta)
        for k, name, colour, ls in FIELDS:
            ax.semilogy(e, np.abs(z[k] - zr[k]) + 1e-16, color=colour, ls=ls, label=name)
        ax.set_xlim(0, 20)
        ax.set_ylim(1e-8, 1e-2)
        ax.set_xlabel(r"$\eta$")
        ax.set_ylabel(f"absolute error, {title}")
    axes[1].legend(frameon=False, ncol=4, loc="upper right")
    letters(axes)
    OUT.mkdir(parents=True, exist_ok=True)
    save(fig, OUT / "fig_pilot_b0")


if __name__ == "__main__":
    main()

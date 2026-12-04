"""Independent checks of the saved campaign solutions, outside the training code.

For every run it reads pred_eval.npz (the network's states z and highest derivatives H on the 4 001-point
evaluation grid, which is not the training grid) and checks:

1. Derivatives: each saved derivative against a finite difference of the state below it. The same check on
   the reference gives the finite-difference floor.
2. Equations in solved form: H from the network against H from the reference solver's NumPy right-hand side
   (reference/equations.py highest_derivatives) at the network's own states. A code path the PINN never used.
3. Boundary conditions B1 to B12 with the reference's NumPy boundary function, far form "local".
4. Newton polish: scipy solve_bvp at tol 1e-8 started from the network's solution. It shows which solution
   the PINN sits next to, and how far it moves to get there.

Trains nothing; the reference enters only as the thing compared against. Writes results/<c>/verification/.

    uv run python -I tools/verify_campaign.py --campaign P4 --runs runs/main-run-P4/runs
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from bvp_pinn.config import load_case, load_reference_settings
from bvp_pinn.reference import equations as eq
from bvp_pinn.reference import solver as sv

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference/locked-branchA-L20-tol1e-08/reference.npz"
WALL = ["f2_0", "theta_0", "th1_0", "phi_0", "ph1_0", "g1_0", "ch1_0"]
# (derivative row, state row) in z; H rows 0..4 are f4, g2, th2, ph2, ch2 of z rows 3, 5, 7, 9, 11
CHAINS = [(1, 0), (2, 1), (3, 2), (5, 4), (7, 6), (9, 8), (11, 10)]
H_OF = [3, 5, 7, 9, 11]


def derivative_mismatch(eta, z, H):
    """Largest |saved derivative - finite difference|, scaled by max |derivative|, over all chains."""
    worst = 0.0
    for d, s in CHAINS:
        fd = np.gradient(z[s], eta, edge_order=2)
        worst = max(worst, np.abs(z[d] - fd)[2:-2].max() / np.abs(z[d]).max())
    for h, s in enumerate(H_OF):
        fd = np.gradient(z[s], eta, edge_order=2)
        worst = max(worst, np.abs(H[h] - fd)[2:-2].max() / np.abs(H[h]).max())
    return worst


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default="P4")
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    a = ap.parse_args(argv)
    out = ROOT / "results" / a.campaign / "verification"
    out.mkdir(parents=True, exist_ok=True)
    p, _ = load_case()
    settings = load_reference_settings()
    L = float(settings["L_reference"])
    with np.load(REF, allow_pickle=False) as d:
        ref = {k: d[k] for k in d.files}
    eta = ref["eta"]
    ref_wall = {"f2_0": ref["z"][2, 0], "theta_0": ref["z"][6, 0], "th1_0": ref["z"][7, 0], "phi_0": ref["z"][8, 0],
                "ph1_0": ref["z"][9, 0], "g1_0": ref["z"][5, 0], "ch1_0": ref["z"][11, 0]}
    floor = derivative_mismatch(eta, ref["z"], ref["H"])
    with open(ROOT / "results" / a.campaign / "summary.csv") as fh:
        rows = sorted(csv.DictReader(fh), key=lambda r: (r["arm"], int(r["seed"])))
    table = []
    for r in rows:
        with np.load(Path(a.runs) / r["run_id"] / "pred_eval.npz", allow_pickle=False) as d:
            assert np.allclose(d["eta"], eta)
            z, H = d["z"], d["H"]
        deriv = derivative_mismatch(eta, z, H)
        H_eq = eq.highest_derivatives(eta, z, p)
        solved = max(np.abs(H[h] - H_eq[h]).max() / np.abs(ref["H"][h]).max() for h in range(5))
        bc = np.abs(eq.boundary(z[:, 0], z[:, -1], p, L=sv.far_L(L, settings), far_form="local")).max()
        sub = np.unique(np.r_[np.arange(0, eta.size, 4), eta.size - 1])
        pol = sv.solve_case(p, L, 1e-8, settings, label="polish", x=eta[sub], y=z[:, sub].copy())
        moved = max(abs(pol.wall[k] - z[{"f2_0": 2, "theta_0": 6, "th1_0": 7, "phi_0": 8, "ph1_0": 9,
                                         "g1_0": 5, "ch1_0": 11}[k], 0]) / abs(ref_wall[k]) for k in WALL)
        to_ref = max(abs(pol.wall[k] - ref_wall[k]) / abs(ref_wall[k]) for k in WALL) if pol.status == 0 else np.nan
        table.append({"run_id": r["run_id"], "derivative_mismatch": deriv, "solved_form_H_mismatch": solved,
                      "max_boundary_numpy": float(bc), "polish_status": pol.status, "polish_seconds": pol.seconds,
                      "polish_moved_wall_rel": moved, "polish_to_reference_wall_rel": to_ref,
                      "true_wall_rel_max": float(r["wall_rel_max"])})
        print(f"{r['run_id']}: derivatives {deriv:.1e} (floor {floor:.1e}), solved form {solved:.1e}, "
              f"boundary {bc:.1e}, polish status {pol.status} in {pol.seconds:.2f} s, moved {moved:.2e}, "
              f"then {to_ref:.1e} from reference A")
    with open(out / "checks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    (out / "floor.json").write_text(json.dumps({"reference_derivative_mismatch": floor}, indent=1))
    print(f"finite-difference floor on the reference: {floor:.1e}; wrote {out}/checks.csv")


if __name__ == "__main__":
    main()

"""MC gate — F62 / CL-1269, R-CL96-1: a revisited cell's holdout boundary, fixed (O3') or rolling (O1)?
Session A7, worktree wt-A7, 2026-12-10. Pre-registration: research/R-CL96-1-revisit-boundary-four-steps.md
section 4 (commit f636c918), committed before this file.

    py -3.14 scripts/mc_r_cl96_1_revisit_boundary.py --seed 96 --run-on 2026-12-10
    py -3.14 scripts/mc_r_cl96_1_revisit_boundary.py --seed 20261210 --run-on 2026-12-10
    py -3.14 scripts/mc_r_cl96_1_revisit_boundary.py --fresh --run-on 2026-12-10   # seed = ordinal of --run-on
    py -3.14 scripts/mc_r_cl96_1_revisit_boundary.py --plant P1|P2|P3 ...            # must go RED (exit 1)

WORLDS (section 4, every figure there with its provenance): 400 cells, 10% edge, N0 in {800, 1600, 3200},
6 visits, growth U(0.5%, 3%) a revisit, M = 8 candidates r = mu + sqrt(.5) z + sqrt(.5) e, edge mu 0.06 on
member 0, grid redrawn with q = 0.3 a revisit, 10% of cells lose U(1%, 5%) of their head at a revisit.
ONE VISIT: candidate = the highest Sharpe on [h, b); PASS when its holdout t on [b, T) >= 1.645.
POLICIES: O1 rolling b = h + int(.75 (T - h)); O3' the reserved bar when CONFIRMED (head unmoved since the
reservation), else O1's b (UNLOCATED); O2 visit 1 only.
CRITERIA: C1 O3' FP <= O1 FP + 0.01; C2 O3' POW >= O1 POW - 0.02; C3 O3' trains on no bar an earlier judge
read (its fixed visits), O1 does. C4 (O3' FP - O2 FP) reported, not deciding. GREEN = C1, C2, C3 (exit 0).
PLANTS replace O3' and must break C3: P1 the judge's selection rolling (only the pilot fixed), P2 the index
used with no confirmation, P3 the reservation re-written each visit (O5).
FEASIBILITY (o4e): null_cells and edge_cells counted from the world grid BEFORE any visit is scored,
handed to `prereg_feasibility.require_inputs`.
Deterministic: SeedSequence([seed, world, 0]) per grid and ([seed, world, 1, cell]) per cell; no clock (the fresh seed is the ordinal of --run-on).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant P1: the judge's selection keeps the rolling boundary while the pilot is fixed; O3' trains on read bars -> C3 fails -> RED (exit 1)",
            "--plant P2: the reserved index used with no confirmation under head trim -> C3 fails -> RED (exit 1)",
            "--plant P3: the reservation re-written at every visit (O5) -> C3 fails -> RED (exit 1)"],
    "green": ["unplanted: O3' cumulative null false pass within O1's + 0.01 (C1), edge power within O1's - 0.02 (C2), and no fixed visit trains on a read bar while O1 does (C3); exit 0"],
    "same_path": "holdout.boundary_for_dated's arithmetic int(total * (1 - 0.25)); holdout_reservation.check's MATCH / MISMATCH by index",
    "seeds": {"fixed": [96, 20261210], "fresh": ["ordinal of --run-on"]},
}
CELLS, EDGE_SHARE, VISITS, M = 400, 0.10, 6, 8
N0 = (800, 1600, 3200)
GROW = (0.005, 0.03)
MU_EDGE, Q_REGRID, TRIM_SHARE, TRIM = 0.06, 0.3, 0.10, (0.01, 0.05)
FRAC, T_PASS = 0.25, 1.645
TOL_FP, TOL_POW = 0.01, 0.02
WORLDS = 20


def rolling(h, t):
    return h + int((t - h) * (1.0 - FRAC))


def world_grid(rng):
    """The cells' shapes, drawn BEFORE any return: what the feasibility count reads."""
    n0 = rng.choice(N0, size=CELLS)
    edge = np.zeros(CELLS, bool)
    edge[rng.choice(CELLS, size=int(CELLS * EDGE_SHARE), replace=False)] = True
    return n0, edge


def cell_visits(rng, n0):
    """(head, end) in absolute bar time for each visit, and the grid version of each visit."""
    t, h, out, ver, vers = int(n0), 0, [], 0, []
    trims = rng.random() < TRIM_SHARE
    for v in range(VISITS):
        if v:
            t += max(1, int(t * rng.uniform(*GROW)))
            if trims:
                h += max(1, int((t - h) * rng.uniform(*TRIM)))
            if rng.random() < Q_REGRID:
                ver += 1
        out.append((h, t))
        vers.append(ver)
    return out, vers


def returns(rng, t_end, n_ver, edge):
    z = rng.standard_normal(t_end)
    e = rng.standard_normal((n_ver, M, t_end))
    r = np.sqrt(0.5) * z[None, None, :] + np.sqrt(0.5) * e
    if edge:
        r[:, 0, :] += MU_EDGE
    return r


def _sharpe(x):
    sd = x.std(axis=-1, ddof=1)
    return np.where(sd > 0, x.mean(axis=-1) / np.where(sd > 0, sd, 1), 0.0)


def judge(r_ver, h, b, t):
    cand = int(np.argmax(_sharpe(r_ver[:, h:b])))
    hold = r_ver[cand, b:t]
    sd = hold.std(ddof=1)
    tstat = hold.mean() / (sd / np.sqrt(len(hold))) if sd > 0 else 0.0
    return tstat >= T_PASS


def run_cell(rng, n0, edge, policy):
    """Per visit: (passed, trained_on_read, fixed, unlocated). `policy` in O1, O3, O2, P1, P2, P3."""
    visits, vers = cell_visits(rng, n0)
    r = returns(rng, visits[-1][1], vers[-1] + 1, edge)
    h1, t1 = visits[0]
    res_b = rolling(h1, t1)                       # the reservation, written at visit 1
    reads, out = [], []
    for v, ((h, t), ver) in enumerate(zip(visits, vers)):
        if policy == "O2" and v:
            out.append((False, False, False, False))
            continue
        confirmed = h == h1                       # reserved bar and reserved end bar unmoved
        fixed, unloc = False, False
        if policy in ("O1", "O2"):
            sel_b = hold_b = rolling(h, t)
        elif policy == "O3":
            if confirmed:
                sel_b = hold_b = res_b
                fixed = True
            else:
                sel_b = hold_b = rolling(h, t)
                unloc = True
        elif policy == "P1":                      # pilot fixed, the judge's own split rolling
            sel_b = hold_b = rolling(h, t)
            fixed = True
        elif policy == "P2":                      # the index, no confirmation
            sel_b = hold_b = h + (res_b - h1)
            fixed = True
        elif policy == "P3":                      # re-reserve every visit (O5)
            sel_b = hold_b = rolling(h, t)
            fixed = True
        else:
            raise ValueError(policy)
        trained = any(sel_b > rb and h < rt for rb, rt in reads)
        passed = judge(r[ver], h, sel_b, t) if hold_b == sel_b else False
        reads.append((hold_b, t))
        out.append((passed, trained, fixed, unloc))
    return out


def _grid_seed(seed, w):
    return np.random.SeedSequence([seed, w, 0])


def _cell_seed(seed, w, c):
    return np.random.SeedSequence([seed, w, 1, c])


def run_world(seed, w, arms):
    n0, edge = world_grid(np.random.default_rng(_grid_seed(seed, w)))
    acc = {a: dict(null_pass=0, edge_pass=0, trainread=0, fixed=0, unloc=0) for a in arms}
    for c in range(CELLS):
        for a in arms:
            rng = np.random.default_rng(_cell_seed(seed, w, c))   # the SAME draws for every arm
            vis = run_cell(rng, int(n0[c]), bool(edge[c]), a)
            anyp = any(p for p, _, _, _ in vis)
            acc[a]["edge_pass" if edge[c] else "null_pass"] += int(anyp)
            acc[a]["trainread"] += sum(1 for _, tr, fx, _ in vis
                                       if tr and (fx or a in ("O1", "O2")))
            acc[a]["fixed"] += sum(1 for _, _, fx, _ in vis if fx)
            acc[a]["unloc"] += sum(1 for _, _, _, u in vis if u)
    return acc


def run(seed, plant=None, worlds=WORLDS):
    o3 = plant or "O3"
    arms = ("O1", o3, "O2")
    # FEASIBILITY, before any visit is scored: the grids alone
    n_null = n_edge = 0
    for w in range(worlds):
        _, edge = world_grid(np.random.default_rng(_grid_seed(seed, w)))
        n_null += int((~edge).sum())
        n_edge += int(edge.sum())
    feas = pf.require_inputs({"null_cells": pf.times_entry(n_null), "edge_cells": pf.times_entry(n_edge)})
    tot = {a: dict(null_pass=0, edge_pass=0, trainread=0, fixed=0, unloc=0) for a in arms}
    for w in range(worlds):                       # the same grids as counted above
        acc = run_world(seed, w, arms)
        for a in arms:
            for k, v in acc[a].items():
                tot[a][k] += v
    fp = {a: tot[a]["null_pass"] / n_null for a in arms}
    pw = {a: tot[a]["edge_pass"] / n_edge for a in arms}
    c1 = fp[o3] <= fp["O1"] + TOL_FP
    c2 = pw[o3] >= pw["O1"] - TOL_POW
    c3 = tot[o3]["trainread"] == 0 and tot["O1"]["trainread"] > 0
    return {"seed": seed, "plant": plant, "worlds": worlds, "feasibility": feas,
            "null_cells": n_null, "edge_cells": n_edge,
            "FP": fp, "POW": pw, "totals": tot,
            "C1": {"holds": bool(c1), "O3": fp[o3], "O1_plus_tol": fp["O1"] + TOL_FP},
            "C2": {"holds": bool(c2), "O3": pw[o3], "O1_minus_tol": pw["O1"] - TOL_POW},
            "C3": {"holds": bool(c3), "O3_trainread": tot[o3]["trainread"],
                   "O1_trainread": tot["O1"]["trainread"]},
            "C4_reported": {"O3_minus_O2_FP": fp[o3] - fp["O2"]},
            "verdict": "GREEN" if (c1 and c2 and c3) else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--plant", choices=("P1", "P2", "P3"))
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seed = _dt.date.fromisoformat(a.run_on).toordinal() if a.fresh else a.seed
    if seed is None:
        ap.error("--seed or --fresh")
    rec = run(seed, a.plant, a.worlds)
    rec["run_on"] = a.run_on
    text = json.dumps(rec, sort_keys=True, indent=1, default=float)
    print(text)
    if a.out:
        write_record(text + "\n", a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out))
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())

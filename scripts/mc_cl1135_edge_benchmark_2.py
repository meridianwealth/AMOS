r"""R-CL1135-1 gate 2 (F284 / CL-1135): E3X-K scored on the MONEY, against pre-registration 2 in
research/R-CL1135-1-edge-against-zero.md section 7.

Loads the worlds of scripts/mc_cl1135_edge_benchmark.py (gate 1) at its git blob, checked at run time, and sizes
through the production `evidence_sizing`. E3X-K, for a timing route (section 6):

    fraction = min( E0 fraction , 0.25 * shrink * min(alpha_x / xbar / variance, FULL_KELLY_CAP) ),  0 if alpha_x <= 0
    alpha_x  = mean(r) - xbar * mean(b),  xbar = n_informative / n   (the production record's own counts)

and the HOLD route is E0. Criteria C1, C4, P2, C5, C3, C6 and F as pre-registered.

    py -3.14 scripts/mc_cl1135_edge_benchmark_2.py --seed 20270303 --out artifacts/mc_cl1135/run3.json
    py -3.14 scripts/mc_cl1135_edge_benchmark_2.py --seed 20270304 --out artifacts/mc_cl1135/run4.json
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

R24 = {
    "red": ["P2: E0's mean fraction in W-BETA against W-ZERO (drift bought as capital, the planted defect)"],
    "green": ["C4: E3XK on the same worlds", "C3: W-HOLD identity", "C6: never above E0"],
    "same_path": "the production sizer evidence_sizing on every arm; E3XK only lowers a fraction",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270303, 20270304"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE1 = HERE / "scripts" / "mc_cl1135_edge_benchmark.py"
GATE1_BLOB = "74f055f1811fd704105814ad322797054074b1ad"

from adaptive_apex.testing.evidence_sizing import (  # noqa: E402
    FULL_KELLY_CAP, KELLY_FRACTION, SIZED, evidence_sizing)

N = 1260
QS = (0.3, 0.6)
C1_TOL = 0.08
C4_RATIO = 1.5
P2_RATIO = 2.0
C5_RATIO = 0.65


def git_blob(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")      # git stores LF; a Windows checkout carries CRLF
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_gate1():
    got = git_blob(GATE1)
    if got != GATE1_BLOB:
        raise SystemExit(f"gate 1 is blob {got}, not the pinned {GATE1_BLOB}: refused")
    spec = importlib.util.spec_from_file_location("mc_cl1135_gate1", GATE1)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def e3xk(r, b, es):
    if es.status != SIZED or es.n == 0 or es.n_informative == 0:
        return 0.0
    xbar = es.n_informative / es.n
    ax = sum(r) / len(r) - xbar * sum(b) / len(b)
    if ax <= 0:
        return 0.0
    full = min((ax / xbar) / es.variance, FULL_KELLY_CAP)
    return min(es.sized_fraction, min(1.0, KELLY_FRACTION * es.shrink * full))


def cell(g, rng, mu, q, s, hold=False):
    out = {"share_E0": 0, "share_E3XK": 0, "frac_E0": 0.0, "frac_E3XK": 0.0, "above_E0": 0, "hold_breaks": 0}
    for _ in range(g.WORLDS):
        b, r, _x = g.draw(rng, N, mu, q, s, hold)
        es = evidence_sizing(r)
        f0 = es.sized_fraction
        fk = f0 if hold else e3xk(r, b, es)
        out["share_E0"] += f0 > 0
        out["share_E3XK"] += fk > 0
        out["frac_E0"] += f0
        out["frac_E3XK"] += fk
        out["above_E0"] += fk > f0
        out["hold_breaks"] += hold and fk != f0
    for k in ("share_E0", "share_E3XK", "frac_E0", "frac_E3XK"):
        out[k] /= g.WORLDS
    return out


def run(seed):
    g = load_gate1()
    rng = random.Random(seed)
    cells = {}
    for q in QS:
        cells[f"W-ZERO|{q}"] = cell(g, rng, 0.0, q, 0.0)
        cells[f"W-BETA|{q}"] = cell(g, rng, g.DRIFT, q, 0.0)
        for mu in (0.0, g.DRIFT):
            cells[f"W-SKILL|{mu}|{q}"] = cell(g, rng, mu, q, g.SKILL)
        cells[f"W-NEG|{q}"] = cell(g, rng, g.DRIFT, q, -g.SKILL)
    cells["W-HOLD"] = cell(g, rng, g.DRIFT, 1.0, 0.0, hold=True)
    c1, c4, p2, c5, feas = [], [], [], [], []
    for q in QS:
        z, bt, sk = cells[f"W-ZERO|{q}"], cells[f"W-BETA|{q}"], cells[f"W-SKILL|0.0|{q}"]
        d = bt["share_E3XK"] - z["share_E0"]
        c1.append((f"q={q}", round(d, 4), d <= C1_TOL))
        r4 = bt["frac_E3XK"] / z["frac_E0"] if z["frac_E0"] > 0 else float("inf")
        c4.append((f"q={q}", round(r4, 4), r4 <= C4_RATIO))
        r2 = bt["frac_E0"] / z["frac_E0"] if z["frac_E0"] > 0 else 0.0
        p2.append((f"q={q}", round(r2, 4), r2 >= P2_RATIO))
        r5 = sk["frac_E3XK"] / sk["frac_E0"] if sk["frac_E0"] > 0 else 0.0
        c5.append((f"q={q}", round(r5, 4), r5 >= C5_RATIO))
        for k in (f"W-ZERO|{q}", f"W-BETA|{q}", f"W-SKILL|0.0|{q}"):
            feas.append((k, round(cells[k]["share_E0"] * g.WORLDS)))
    above = sum(v["above_E0"] for v in cells.values())
    verdict = {
        "C1": {"rows": c1, "pass": all(x[-1] for x in c1)},
        "C4": {"rows": c4, "pass": all(x[-1] for x in c4)},
        "P2_plant_red": {"rows": p2, "pass": all(x[-1] for x in p2)},
        "C5": {"rows": c5, "pass": all(x[-1] for x in c5)},
        "C3": {"hold_breaks": cells["W-HOLD"]["hold_breaks"], "pass": cells["W-HOLD"]["hold_breaks"] == 0},
        "C6": {"worlds_above_E0": above, "pass": above == 0},
        "F": {"rows": feas, "pass": all(k > 0 for _, k in feas)},
    }
    verdict["GREEN"] = all(v["pass"] for v in verdict.values())
    return {"seed": seed, "R24": R24, "gate1_blob": GATE1_BLOB, "N": N,
            "constants": {"C1_TOL": C1_TOL, "C4_RATIO": C4_RATIO, "P2_RATIO": P2_RATIO, "C5_RATIO": C5_RATIO},
            "cells": cells, "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rec = run(a.seed)
    v = rec["verdict"]
    for k in ("C1", "C4", "P2_plant_red", "C5", "C3", "C6", "F"):
        print(k, "PASS" if v[k]["pass"] else "FAIL",
              json.dumps({kk: vv for kk, vv in v[k].items() if kk != "pass"}, default=str))
    print("GREEN" if v["GREEN"] else "RED")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, default=str), a.out)
    return 0 if v["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""MC gate — F176 / CL-697 condition (a) RE-RUN AT B = 3, because the US size
redo (6439c35c; pre-registered a694437a, gate-corrected df915f43) moved the
US basket from 4 to 3. Session A3, 2026-11-17.

    py -3.14 scripts/mc_cl697_basket_selection_b3.py --prereg SHA
    py -3.14 scripts/mc_cl697_basket_selection_b3.py --prereg SHA --seed 20261118 --artifact X
    py -3.14 scripts/mc_cl697_basket_selection_b3.py --quick           # smoke, writes nothing
    py -3.14 scripts/mc_cl697_basket_selection_b3.py --plant-snoop     # must go RED

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN, smoke included; a full run
REFUSES without --prereg and writes it into the artifact.
=========================================================================
EVERYTHING is `mc_cl697_basket_selection.py`'s (6d060edf, measure 04d27019:
the same 10 names, the frozen RHO10, worlds, WFR, BHY q 0.05 at pi 0.10 over
m = 613, 4,000 nulls, 1,000 edges, 200 batches, s 0.7, tau 55.71), imported,
with the basket size 3 in place of 4:
  RA     AMD LIN COST     (R-a at B = 3; fee 18.17 bps median at N/3)
  C      AMD COST DE      (longest history, fee tie-break; fee 19.08)
  E      AVGO DE AMD      (seed 20261117's draw of 3 from the 10; fee 19.38)
  SNOOP  per cell, the 3 names with the best development-span Sharpe.
Measured mean rho of the sets (frozen RHO10): RA 0.285, C 0.218, E 0.329.
DECISION RULE (unchanged): among RA, C, E the highest net BHY true pass; a gap
under 2 se between the top two goes to the lower fee. SNOOP is never chosen.
If C wins, it carries step 1's survivorship break (Brown et al. 1992) into
the ask, stated, not hidden.
GATES: G1 honest rules' null RAW false pass inside the 99% band at 4,000; G2
RHO10 mean 0.3416 within 0.01. PLANT --plant-snoop: RA chosen per cell on
returns -> G1 RED.
Artifact artifacts/mc_cl697_basket_selection_b3.json. Exit 1 RED, 0 GREEN, 2 refused.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from scripts import mc_cl697_sample_size_basket as P  # noqa: E402
from scripts import mc_cl697_basket_selection as S  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

B = 3
SETS = {"RA": ("AMD.US", "LIN.US", "COST.US"), "C": ("AMD.US", "COST.US", "DE.US"),
        "E": ("AVGO.US", "DE.US", "AMD.US")}
FEE_BPS = {"RA": 18.17, "C": 19.08, "E": 19.38}
OUT = os.path.join("artifacts", "mc_cl697_basket_selection_b3.json")
R24 = {"red": ["--plant-snoop: RA chosen per cell on development returns; G1 -> RED"],
       "green": ["unplanted: honest null false pass in band; RHO10 as measured; exit 0"],
       "same_path": "mc_cl697_basket_selection's worlds and measure, imported, at B = 3",
       "seeds": {"fixed": [20261117], "fresh": "--seed 20261118"}}


def simulate(rng, chol, n_cells, s, snoop_ra):
    a = math.sqrt(P.VAR_CORR)
    T = P.SEG * P.NSEG
    idx = {k: [S.NAMES.index(m) for m in v] for k, v in SETS.items()}
    out = {k: [] for k in ("RA", "C", "E", "SNOOP")}
    mu = s / math.sqrt(252.0)
    for _ in range(n_cells):
        z = chol @ P._t_unit(rng, 5, (len(S.NAMES), T))
        x = mu + a * z[:, None, :] + math.sqrt(1 - a * a) * rng.standard_normal((len(S.NAMES), P.K, T))
        dev = x[:, :, : P.SEG * P.DEV]
        sr = dev.mean(-1) / dev.std(-1, ddof=1)
        best = list(np.argsort(-sr.max(1))[:B])
        sets = dict(idx)
        sets["SNOOP"] = best
        if snoop_ra:
            sets["RA"] = best
        for k, ix in sets.items():
            out[k].append(float(P._pvals(P._readings(S._sums(x[ix].mean(0)[None]))["WFR"])[0]))
    return {k: np.array(v) for k, v in out.items()}


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261117)
    ap.add_argument("--prereg", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-snoop", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    if not (a.quick or a.plant_snoop) and not a.prereg:
        print("REFUSED: a full run names its pre-registration commit with --prereg")
        return 2
    n_null, n_edge, n_batches = (650, 150, 30) if a.quick else (4000, 1000, 200)
    m = S.rho_matrix()
    chol = np.linalg.cholesky(m)
    rng = np.random.default_rng(a.seed)
    nulls = simulate(rng, chol, n_null, 0.0, a.plant_snoop)
    lo, hi = P._band(n_null)
    red = []
    mean_rho = float(m[np.triu_indices(len(S.NAMES), 1)].mean())
    if abs(mean_rho - 0.3416) > 0.01:
        red.append(f"G2 RHO10 mean {mean_rho:.3f} is not the measured 0.3416")
    fp = {k: float((v <= P.ALPHA).mean()) for k, v in nulls.items()}
    for k in ("RA", "C", "E"):
        if not (lo <= fp[k] <= hi):
            red.append(f"G1 {k} null false pass {fp[k]:.4f} outside [{lo:.4f}, {hi:.4f}]")
    tp, se = {}, {}
    for k in ("RA", "C", "E", "SNOOP"):
        s_net = S.S_EDGE - S.TAU_P50 * FEE_BPS.get(k, FEE_BPS["RA"]) / 1e4
        p = simulate(rng, chol, n_edge, s_net, a.plant_snoop)[k]
        brng = np.random.default_rng(a.seed + 7)
        ne = int(round(0.10 * P.M_BATCH))
        acc = []
        for _ in range(n_batches):
            ie = brng.choice(len(p), ne, replace=False)
            inn = brng.choice(len(nulls[k]), P.M_BATCH - ne, replace=False)
            ok = P._batch_passes(np.concatenate([p[ie], nulls[k][inn]]), None, None, None, 0, "BHY")
            acc.append(ok[:ne].mean())
        tp[k] = float(np.mean(acc))
        se[k] = float(np.std(acc, ddof=1) / math.sqrt(max(1, n_edge // ne)))
    ranked = sorted(("RA", "C", "E"), key=lambda k: -tp[k])
    top, second = ranked[0], ranked[1]
    chosen = (min((top, second), key=lambda k: FEE_BPS[k])
              if tp[top] - tp[second] < 2 * math.hypot(se[top], se[second]) else top)
    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"prereg_commit": a.prereg, "script_sha256": sha, "seed": a.seed, "basket": B,
           "plant_snoop": a.plant_snoop, "n_null": n_null, "n_edge": n_edge, "n_batches": n_batches,
           "band99": [lo, hi], "null_raw_false_pass": fp, "net_true_pass_s0.7": tp, "se": se,
           "chosen": chosen, "sets": SETS, "fee_bps": FEE_BPS, "red": red, "R24": R24}
    if not (a.quick or a.plant_snoop):
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    print(f"prereg {a.prereg} seed {a.seed} B={B} band [{lo:.4f}, {hi:.4f}]")
    for k in ("RA", "C", "E", "SNOOP"):
        print(f"  {k:5s} null false pass {fp[k]:.4f}   net true pass {tp[k]:.3f} (se {se[k]:.3f})")
    print(f"CHOSEN: {chosen} {SETS.get(chosen)}")
    if red:
        print(("RED (plant seen): " if a.plant_snoop else "RED: ") + f"{len(red)} breach(es)")
        for x in red:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if a.plant_snoop else ""))
    return 1 if a.plant_snoop else 0


if __name__ == "__main__":
    sys.exit(main())

"""MC gate — F176 / CL-697 condition (a): WHICH 4 US names. The selection
rule, stated before any returns, against a basket chosen on returns, in
planted worlds. Session A3, 2026-11-17. Step 4 of four (steps 1-3: the
dated addition "CONDITION (a)" in research/R-CL697-sample-size-and-basket.md,
commit abdb5b98).

    py -3.14 scripts/mc_cl697_basket_selection.py --prereg SHA                 # fixed seed
    py -3.14 scripts/mc_cl697_basket_selection.py --prereg SHA --seed 20261118 --artifact X
    py -3.14 scripts/mc_cl697_basket_selection.py --quick                      # smoke, writes nothing
    py -3.14 scripts/mc_cl697_basket_selection.py --plant-snoop                # must go RED

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN, smoke included. A full run
REFUSES without --prereg and writes it into the artifact.
=========================================================================
NAMES. The 10 eligible US names (universe, screening PASS, registry-priced):
AAPL MSFT AMD AVGO LRCX COST TJX LIN CAT DE. Their pairwise correlation is
the MEASURED daily price correlation 2021-11-17..2026-11-17 (frozen in
artifacts/mc_cl697_basket_selection_rho10.json as RHO10, derived from data; nearest-PSD repaired if needed), used as the
correlation of the rule's returns across names (an upper proxy, grade E).
WORLDS. Per cell, each name carries K = 8 rule variants over T = 8,064 daily
bars cut into 8 segments of 1,008 (the parent's construction): variant k of
name n is  mu + a z_n + sqrt(1 - a^2) g_{n,k},  a = sqrt(0.73), z the names'
joint unit-variance t(5) factor through the Cholesky of RHO10, g iid normal.
mu = s / sqrt(252) for an edge, 0 for a null. The basket's variant k is the
equal-weight mean over its 4 names. The basket is read by the parent's WFR
(per-fold refit plus the holdout, imported) and p = 1 - PSR(SR, 0).
RULES (sets fixed from today's data; SNOOP chosen per cell on its returns):
  RA     AMD LIN COST DE         (R-a: the refined rule, step 3)
  C      AMD MSFT COST DE        (longest history, fee tie-break)
  E      COST LRCX MSFT AMD      (fixed-seed random)
  SNOOP  per cell, the 4 names with the best development-span (segments
         0-5) Sharpe of their best variant: a basket chosen on returns.
MEASURES. Null RAW false pass (p <= 0.05) per rule over 4,000 null cells;
true pass at gross s 0.7 (the decided US MDS80) per rule over 1,000 edge
cells under BHY q 0.05 in 200 batches of m = 613 at pi 0.10 (each rule's own
nulls; CORRECTED after the smoke, which measured per-cell RAW and saturated
at 1.000 for every rule), NET of each set's median member fee at N/4 (RA 20.05, C 20.65,
E 21.0 bps: the registry at own prices, step 1) times tau p50 55.71.
DECISION RULE:
  among the HONEST rules (RA, C, E), the one with the highest net true pass;
  a gap under 2 se between the top two goes to the lower fee. SNOOP is never
  chosen; its null false pass is the size of the risk condition (a) closes.
GATES (R24):
  G1 every honest rule's null RAW false pass is inside the 99% binomial band
     of 0.05 at 4,000 cells (a fixed set cannot inflate the null).
  G2 the measured RHO10 is used: its mean pairwise value is within 0.01 of
     0.3416 (the 45-pair mean of the frozen RHO_FILE, measured before the first run).
PLANT: --plant-snoop  RA is chosen per cell like SNOOP -> G1 RED.
REPORTED (decides nothing): SNOOP's null false pass and true pass.
Deterministic: seeded; no clock. Exit 1 RED, 0 GREEN, 2 refused.
Artifact artifacts/mc_cl697_basket_selection.json.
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
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {"red": ["--plant-snoop: RA chosen per cell on development returns; G1 null false pass leaves the band -> RED"],
       "green": ["unplanted: honest rules' null RAW false pass inside the 99% band; RHO10 as measured; exit 0"],
       "same_path": "the parent's segment layout, WFR reading and PSR p-value, imported",
       "seeds": {"fixed": [20261117], "fresh": "--seed 20261118"}}

NAMES = ("AAPL.US", "MSFT.US", "AMD.US", "AVGO.US", "LRCX.US", "COST.US", "TJX.US",
         "LIN.US", "CAT.US", "DE.US")
SETS = {"RA": ("AMD.US", "LIN.US", "COST.US", "DE.US"),
        "C": ("AMD.US", "MSFT.US", "COST.US", "DE.US"),
        "E": ("COST.US", "LRCX.US", "MSFT.US", "AMD.US")}
FEE_BPS = {"RA": 20.05, "C": 20.65, "E": 21.0}
TAU_P50 = 55.71
S_EDGE = 0.7
OUT = os.path.join("artifacts", "mc_cl697_basket_selection.json")
RHO_FILE = os.path.join("artifacts", "mc_cl697_basket_selection_rho10.json")


def rho_matrix():
    with open(os.path.join(REPO, RHO_FILE), encoding="utf-8") as fh:
        pairs = json.load(fh)
    n = len(NAMES)
    m = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            v = pairs.get(f"{NAMES[i]}|{NAMES[j]}", pairs.get(f"{NAMES[j]}|{NAMES[i]}"))
            m[i, j] = m[j, i] = v
    w, V = np.linalg.eigh(m)
    if w.min() <= 1e-8:
        m = V @ np.diag(np.maximum(w, 1e-6)) @ V.T
        d = np.sqrt(np.diag(m))
        m = m / np.outer(d, d)
    return m


def _sums(x):
    """x (cells, K, T) -> (cells, K, NSEG, 4) power sums per segment."""
    n, k, _ = x.shape
    x = x.reshape(n, k, P.NSEG, P.SEG)
    x2 = x * x
    return np.stack([x.sum(-1), x2.sum(-1), (x2 * x).sum(-1), (x2 * x2).sum(-1)], -1)


def simulate(rng, chol, n_cells, s, snoop_ra):
    """{rule: p-values} for n_cells worlds at per-name Sharpe s."""
    a = math.sqrt(P.VAR_CORR)
    T = P.SEG * P.NSEG
    idx = {k: [NAMES.index(m) for m in v] for k, v in SETS.items()}
    out = {k: [] for k in ("RA", "C", "E", "SNOOP")}
    mu = s / math.sqrt(252.0)
    for _ in range(n_cells):
        z = chol @ P._t_unit(rng, 5, (len(NAMES), T))
        x = mu + a * z[:, None, :] + math.sqrt(1 - a * a) * rng.standard_normal((len(NAMES), P.K, T))
        dev = x[:, :, : P.SEG * P.DEV]
        sr = dev.mean(-1) / dev.std(-1, ddof=1)
        best = np.argsort(-sr.max(1))[:4]
        sets = dict(idx)
        sets["SNOOP"] = list(best)
        if snoop_ra:
            sets["RA"] = list(best)
        for k, ix in sets.items():
            b = x[ix].mean(0)[None]
            out[k].append(float(P._pvals(P._readings(_sums(b))["WFR"])[0]))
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
    m = rho_matrix()
    chol = np.linalg.cholesky(m)
    rng = np.random.default_rng(a.seed)
    nulls = simulate(rng, chol, n_null, 0.0, a.plant_snoop)
    lo, hi = P._band(n_null)
    red = []
    mean_rho = float(m[np.triu_indices(len(NAMES), 1)].mean())
    if abs(mean_rho - 0.3416) > 0.01:
        red.append(f"G2 RHO10 mean {mean_rho:.3f} is not the measured 0.3416")
    fp = {k: float((v <= P.ALPHA).mean()) for k, v in nulls.items()}
    for k in ("RA", "C", "E"):
        if not (lo <= fp[k] <= hi):
            red.append(f"G1 {k} null false pass {fp[k]:.4f} outside [{lo:.4f}, {hi:.4f}]")
    tp, se = {}, {}
    for k in ("RA", "C", "E", "SNOOP"):
        fee = FEE_BPS.get(k, FEE_BPS["RA"])
        s_net = S_EDGE - TAU_P50 * fee / 1e4
        p = simulate(rng, chol, n_edge, s_net, a.plant_snoop)[k]
        # CORRECTED after the smoke, before any full run: per-cell RAW true
        # pass saturated at 1.000 for every rule and could not decide; the
        # measure is the ruled batch control, BHY at q 0.05 over m = 613 at
        # pi 0.10, with each rule's own null p-values (as the size run).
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
    if tp[top] - tp[second] < 2 * math.hypot(se[top], se[second]):
        chosen = min((top, second), key=lambda k: FEE_BPS[k])
    else:
        chosen = top

    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"prereg_commit": a.prereg, "script_sha256": sha, "seed": a.seed, "quick": a.quick,
           "plant_snoop": a.plant_snoop, "n_null": n_null, "n_edge": n_edge, "n_batches": n_batches, "band99": [lo, hi],
           "rho10_mean": mean_rho, "null_raw_false_pass": fp, "net_true_pass_s0.7": tp, "se": se,
           "chosen": chosen, "sets": SETS, "fee_bps": FEE_BPS, "red": red, "R24": R24}
    if not (a.quick or a.plant_snoop):
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    print(f"prereg {a.prereg} seed {a.seed}  RHO10 mean {mean_rho:.3f}  band [{lo:.4f}, {hi:.4f}]")
    for k in ("RA", "C", "E", "SNOOP"):
        print(f"  {k:5s} null false pass {fp[k]:.4f}   net true pass at s {S_EDGE}: {tp[k]:.3f} (se {se[k]:.3f})")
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

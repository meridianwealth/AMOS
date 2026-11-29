"""MC gate — F176 / CL-697: the sample-size door's READINGS and the basket size,
on planted worlds, with batch false-discovery control. Session A3, 2026-11-16.

    py -3.14 scripts/mc_cl697_sample_size_basket.py                  # fixed seed, full run
    py -3.14 scripts/mc_cl697_sample_size_basket.py --quick          # small, for a smoke
    py -3.14 scripts/mc_cl697_sample_size_basket.py --seed 20261116  # fresh seed
    py -3.14 scripts/mc_cl697_sample_size_basket.py --plant-leak-fold   # must go RED
    py -3.14 scripts/mc_cl697_sample_size_basket.py --plant-bh-off      # must go RED

THE ASK (ledger note 96784e20, Hussain "yes", 2026-11-16): break-test the
door's readings (holdout only; walk-forward plus holdout with refit; batch
control as BH and as deflated Sharpe), then a pre-registered simulation on
planted worlds (edges plus null) measuring false-pass rate, true-pass rate and
batch FDR; CL-697's basket size is set from its result, the rho values his
(0.1 and 0.2, as live-review's analytic used). Nothing in the judge changes.

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN (its sha256 is in the note)
=========================================================================
WORLDS. One CELL is one rule judged on one series of T = 8,064 dated daily
bars (live-review's typical daily cell, answers r20261111-b88fad4 LF05.07:
8,064 dated rows, holdout 2,016 = HOLDOUT_FRACTION 0.25). T is cut into eight
segments of 1,008: dev = segments 0-5 (6,048 bars), holdout = segments 6-7.
`walk_forward.plan`'s 5 anchored steps on dev give window 1,008 and 5,040
out-of-sample bars (the same answers record).
  * A cell carries a basket of B instruments; the rule's return on each has
    annual Sharpe s (equal Sharpe per member, as the analytic assumed) and
    pairwise correlation rho. The equal-weight basket return is
        sqrt(rho) f + sqrt((1-rho)/B) z
    with f a unit-variance Student-t(5) common factor and z unit-variance
    Student-t(4+B): the mean of B iid t(5) has excess kurtosis 6/B, which
    t(4+B) matches (chosen a priori; tails matter to PSR's V term).
  * K = 8 parameter VARIANTS per cell, pairwise correlated 0.73 (the
    estate's within-family figure, as `mc_discrimination` uses it), all
    carrying the same drift: selection among them is the realistic selection
    the judge's grid makes, and it is harmless only where it is out of sample.
  * s in {0 (null), 0.5, 0.75, 1.0}; rho in {0.1, 0.2} (Hussain's); B in
    {1, 2, 3, 4, 5, 7, 10}. Batch m = 613 (cells judged in 7 days,
    funnel_history, the same record). Prior share of real edges in a batch
    pi in {0.02, 0.10}, a priori: bracket the judged pass rates the estate
    has recorded (6%, CL-13) without asserting either.

READINGS (each a one-sided p = 1 - PSR(SR_hat, 0) on the window it reads,
PSR exactly as `deflated_sharpe.probabilistic_sharpe`):
  H     today's door: variant chosen on dev, PSR on the holdout (n = 2,016).
        p <= 0.05 is identically MinTRL <= n.
  WFR   walk-forward WITH per-fold refit plus the holdout (n = 7,056): fold i
        (i = 1..5) chooses its variant on segments 0..i-1 and is read on
        segment i; the holdout is read with the dev-chosen variant.
  WFN   the BREAK: the same 7,056 bars, but every fold uses the dev-chosen
        variant, so 5,040 of them were in the selection sample. This is what
        reading `walk_forward.plan`'s folds without a refit would do today.
CONTROLS over a batch of 613: RAW (p <= 0.05 per cell), BH (q = 0.05,
Benjamini-Hochberg 1995), BHY (q / c(m), Benjamini & Yekutieli 2001 Thm 1.3 —
ADDED after run 3: the break-test's item 6 found Hussain's ruling under
addendum 481 takes BHY for the look ledger, PRDS not established), BONF (p <= 0.05/613), DSR (PSR against the expected
maximum Sharpe of 613 trials with the batch's own cross-cell SR variance,
`deflated_sharpe.expected_max_sharpe`, >= 0.95).

MEASURES per (reading, control, s, rho, B, pi): true-pass rate (planted edge
cells passing), false-pass rate (null cells passing), batch FDR (mean over
batches of false / max(passes, 1)).

DECISION RULE, PRE-REGISTERED:
  D1  a reading is ADMISSIBLE only if its null false-pass rate under RAW is
      inside the binomial 99% band of 0.05 at its null-cell count (no reading
      may be admitted that is anti-conservative on its own).
  D2  a control is ADMISSIBLE only if its batch FDR <= 0.05 + 2 standard
      errors at both pi.
  D3  CL-697's basket size, per rho: the smallest B at which the recommended
      (admissible reading, admissible control) reaches true-pass >= 0.80 at
      s = 0.5, reported beside the same for s = 0.75. If no B <= 10 reaches it,
      that is the finding, said as such; no B is extrapolated.
  D4  the recommended pair is the admissible one with the highest true-pass
      at s = 0.5, B = 1, rho = 0.1, pi = 0.10.
  D5  the analytic predictions are scored, not trusted: live-review predicted
      H/RAW s=0.5 B=1 power 0.41; WFR plus holdout under BONF needs B = 4
      (rho 0.1) and 7 (rho 0.2) at s=0.5. A miss beyond 0.10 in power, or by
      more than one basket member, is recorded as the analytic being wrong.

WHAT IS NOT CLAIMED. Every edge is constant through the series: no decay, no
regime. Cells in one batch are independent (live cells share instruments, so
their p-values are positively dependent; BH holds under PRDS, Benjamini &
Yekutieli 2001, and the independence here flatters no control over another).
Basket membership is planted, not chosen; a basket the loop CHOOSES is a new
trial dimension and must be counted (the note's break-test, item 4).

PLANTS (R-24, two-way, same worlds):
  --plant-leak-fold  the refit reading chooses fold i's variant on segments
                     0..i, its own test segment included -> its null RAW false
                     pass must leave the band -> RED.
  --plant-bh-off     the BH control applied at a per-test 0.05 -> its FDR must
                     breach D2 at pi = 0.02 -> RED.
GREEN: unplanted, H and WFR null RAW false pass inside the band and BH's FDR
inside D2; WFN is EXPECTED outside the band (the break, reported, not graded).

Deterministic: seeded numpy Generator; no clock. Exit 1 on a plant seen RED or
a green-side breach; 0 otherwise. Artifact artifacts/mc_cl697_sample_size_basket.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np
from scipy.stats import norm, binom

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    expected_max_sharpe, probabilistic_sharpe)
from adaptive_apex.research.look_ledger import harmonic, step_up  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-leak-fold: refit reading selects on its own test fold; null RAW false pass leaves the 99% band -> RED",
            "--plant-bh-off: BH applied at per-test 0.05; batch FDR breaches 0.05 + 2se at pi 0.02 -> RED"],
    "green": ["unplanted: H and WFR null RAW false pass inside the 99% binomial band of 0.05; BH FDR <= 0.05 + 2se at both pi; exit 0"],
    "same_path": "the same planted worlds and seeds under the as-specified readings and the planted readings",
    "seeds": {"fixed": [20261116], "fresh": "--seed <run day> on demand"},
}

SEG = 1008
NSEG = 8
DEV = 6
K = 8
VAR_CORR = 0.73
M_BATCH = 613
ALPHA = 0.05
SHARPES = (0.5, 0.75, 1.0)
RHOS = (0.1, 0.2)
BASKETS = (1, 2, 3, 4, 5, 7, 10)
PIS = (0.02, 0.10)
OUT = os.path.join("artifacts", "mc_cl697_sample_size_basket.json")


def _t_unit(rng, df, shape):
    return rng.standard_t(df, size=shape) / math.sqrt(df / (df - 2.0))


def _segment_sums(rng, n_cells, s_ann, rho, b):
    """Per (cell, variant, segment) raw power sums [n, S1, S2, S3, S4]."""
    sd_pool = math.sqrt(rho + (1.0 - rho) / b)
    mu = s_ann / math.sqrt(252.0)          # per-instrument per-bar Sharpe, sigma 1
    a = math.sqrt(VAR_CORR)
    out = np.empty((n_cells, K, NSEG, 4))
    T = SEG * NSEG
    for c in range(n_cells):
        common = (math.sqrt(rho) * _t_unit(rng, 5, T)
                  + math.sqrt((1.0 - rho) / b) * _t_unit(rng, 4 + b, T))
        g = rng.standard_normal((K, T)) * sd_pool
        x = mu + a * common[None, :] + math.sqrt(1.0 - a * a) * g
        x = x.reshape(K, NSEG, SEG)
        x2 = x * x
        out[c, :, :, 0] = x.sum(-1)
        out[c, :, :, 1] = x2.sum(-1)
        out[c, :, :, 2] = (x2 * x).sum(-1)
        out[c, :, :, 3] = (x2 * x2).sum(-1)
    return out


def _stats(S1, S2, S3, S4, n):
    m = S1 / n
    var = S2 / n - m * m
    var = np.maximum(var, 1e-300)
    sd = np.sqrt(var)
    c3 = S3 / n - 3 * m * S2 / n + 2 * m ** 3
    c4 = S4 / n - 4 * m * S3 / n + 6 * m * m * S2 / n - 3 * m ** 4
    sr = m / sd
    return sr, c3 / sd ** 3, c4 / var ** 2


def _psr(sr, thr, n, skew, kurt):
    v = 1.0 - skew * sr + ((kurt - 1.0) / 4.0) * sr ** 2
    v = np.maximum(v, 1e-12)
    return norm.cdf((sr - thr) * np.sqrt(n - 1.0) / np.sqrt(v))


def _readings(sums, leak_fold=False):
    """Return dict reading -> (sr, skew, kurt, n) arrays over cells."""
    n_cells = sums.shape[0]
    ci = np.arange(n_cells)

    def pick(seg_lo, seg_hi):          # variant with best SR on segs [lo, hi)
        s = sums[:, :, seg_lo:seg_hi, :].sum(2)
        n = SEG * (seg_hi - seg_lo)
        sr, _, _ = _stats(s[..., 0], s[..., 1], s[..., 2], s[..., 3], n)
        return sr.argmax(1)

    k_dev = pick(0, DEV)
    hold = sums[ci, k_dev, DEV:, :].sum(1)
    out = {}
    nh = SEG * (NSEG - DEV)
    out["H"] = (*_stats(*hold.T, nh), nh)
    wfr = hold.copy()
    wfn = hold.copy()
    for i in range(1, DEV):
        k_i = pick(0, i + 1) if leak_fold else pick(0, i)
        wfr += sums[ci, k_i, i, :]
        wfn += sums[ci, k_dev, i, :]
    nw = nh + SEG * (DEV - 1)
    out["WFR"] = (*_stats(*wfr.T, nw), nw)
    out["WFN"] = (*_stats(*wfn.T, nw), nw)
    return out


def _pvals(r):
    sr, sk, ku, n = r
    return 1.0 - _psr(sr, 0.0, n, sk, ku)


def _batch_passes(p, sr, sk, ku, n, control, bh_off=False):
    m = len(p)
    if control == "RAW":
        return p <= ALPHA
    if control == "BONF":
        return p <= ALPHA / m
    if control in ("BH", "BHY"):
        if bh_off and control == "BH":
            return p <= ALPHA
        # the estate's own step-up (look_ledger, ruling under addendum 481),
        # not a second implementation: c = 1 is BH, c = c(m) is BHY
        c = 1.0 if control == "BH" else harmonic(m)
        idx, _ = step_up(p.tolist(), q=ALPHA, c=c)
        passed = np.zeros(m, bool)
        passed[list(idx)] = True
        return passed
    if control == "DSR":
        sr0 = expected_max_sharpe(trials=m, trial_sr_variance=float(np.var(sr, ddof=1)))
        return _psr(sr, sr0, n, sk, ku) >= 1.0 - ALPHA
    raise ValueError(control)


def run(seed, n_edge, n_null, n_batches, leak_fold=False, bh_off=False):
    rng = np.random.default_rng(seed)
    nulls, edges = {}, {}
    for rho in RHOS:
        for b in BASKETS:
            nulls[(rho, b)] = _readings(_segment_sums(rng, n_null, 0.0, rho, b), leak_fold)
            for s in SHARPES:
                edges[(s, rho, b)] = _readings(_segment_sums(rng, n_edge, s, rho, b), leak_fold)

    # self-check: the vectorised PSR is the estate's PSR
    r = nulls[(RHOS[0], 1)]["H"]
    for j in range(3):
        want = probabilistic_sharpe(sharpe=float(r[0][j]), threshold=0.0, observations=int(r[3]),
                                    skewness=float(r[1][j]), kurtosis=float(r[2][j]))
        got = float(_psr(r[0][j], 0.0, r[3], r[1][j], r[2][j]))
        assert abs(want - got) < 1e-9, (want, got)

    rows = []
    null_fpr = {}
    for (rho, b), rd in nulls.items():
        for name, rr in rd.items():
            null_fpr[(name, rho, b)] = float((_pvals(rr) <= ALPHA).mean())
    brng = np.random.default_rng(seed + 1)
    for (s, rho, b), rd in edges.items():
        for name in ("H", "WFR", "WFN"):
            ep, nr = _pvals(rd[name]), nulls[(rho, b)][name]
            npv = _pvals(nr)
            for pi in PIS:
                ne = int(round(pi * M_BATCH))
                acc = {c: [0.0, 0.0, []] for c in ("RAW", "BH", "BHY", "BONF", "DSR")}
                for _ in range(n_batches):
                    # WITHOUT replacement (smoke 2026-11-16: drawing with
                    # replacement duplicated extreme nulls and defeated BH;
                    # a subsample of iid cells is iid, so each batch is honest)
                    ie = brng.choice(len(ep), ne, replace=False)
                    inn = brng.choice(len(npv), M_BATCH - ne, replace=False)
                    p = np.concatenate([ep[ie], npv[inn]])
                    sr = np.concatenate([rd[name][0][ie], nr[0][inn]])
                    sk = np.concatenate([rd[name][1][ie], nr[1][inn]])
                    ku = np.concatenate([rd[name][2][ie], nr[2][inn]])
                    for c in acc:
                        ok = _batch_passes(p, sr, sk, ku, rd[name][3], c, bh_off)
                        tp, fp = ok[:ne].sum(), ok[ne:].sum()
                        acc[c][0] += tp / max(ne, 1)
                        acc[c][1] += fp / (M_BATCH - ne)
                        acc[c][2].append(fp / max(tp + fp, 1))
                for c, (tpr, fpr, fdrs) in acc.items():
                    fd = np.array(fdrs)
                    rows.append({"reading": name, "control": c, "sharpe": s, "rho": rho, "basket": b,
                                 "pi": pi, "true_pass": tpr / n_batches, "false_pass": fpr / n_batches,
                                 "fdr": float(fd.mean()),
                                 # se on the DISJOINT batches the pool supports, not on
                                 # the overlapping draws (run 2, 2026-11-16: 200 draws of
                                 # 600 from 1,500 nulls share one pool's tail, and their
                                 # naive se was ~0.003 against a real pool-to-pool spread)
                                 "fdr_se": float(fd.std(ddof=1) / math.sqrt(
                                     max(1, min(len(fd), len(npv) // (M_BATCH - ne))))) if len(fd) > 1 else 0.0})
    return rows, null_fpr


def _band(n):
    lo, hi = binom.ppf(0.005, n, ALPHA) / n, binom.ppf(0.995, n, ALPHA) / n
    return float(lo), float(hi)


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-leak-fold", action="store_true")
    ap.add_argument("--plant-bh-off", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    n_edge, n_null, n_b = (80, 650, 40) if a.quick else (400, 6000, 200)
    rows, null_fpr = run(a.seed, n_edge, n_null, n_b, a.plant_leak_fold, a.plant_bh_off)
    lo, hi = _band(n_null)

    red = []
    for (name, rho, b), f in null_fpr.items():
        if name in ("H", "WFR") and not (lo <= f <= hi):
            red.append(f"null RAW false pass {name} rho={rho} B={b}: {f:.4f} outside [{lo:.4f}, {hi:.4f}]")
    for r in rows:
        if r["control"] in ("BH", "BHY") and r["reading"] in ("H", "WFR") and r["fdr"] > ALPHA + 2 * r["fdr_se"]:
            red.append(f"BH FDR {r['reading']} s={r['sharpe']} rho={r['rho']} B={r['basket']} pi={r['pi']}: "
                       f"{r['fdr']:.4f} > {ALPHA} + 2se ({r['fdr_se']:.4f})")

    def tp(read, ctrl, s, rho, b, pi=0.10):
        for r in rows:
            if (r["reading"], r["control"], r["sharpe"], r["rho"], r["basket"], r["pi"]) == (read, ctrl, s, rho, b, pi):
                return r["true_pass"]

    basket = {}
    for read in ("H", "WFR"):
        for ctrl in ("RAW", "BH", "BHY", "BONF", "DSR"):
            for rho in RHOS:
                for s in SHARPES:
                    need = next((b for b in BASKETS if tp(read, ctrl, s, rho, b) >= 0.80), None)
                    basket[f"{read}/{ctrl}/rho={rho}/s={s}"] = need

    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"script_sha256": sha, "seed": a.seed, "quick": a.quick,
           "plants": {"leak_fold": a.plant_leak_fold, "bh_off": a.plant_bh_off},
           "n_edge": n_edge, "n_null": n_null, "n_batches": n_b, "band99": [lo, hi],
           "null_raw_false_pass": {f"{k[0]}/rho={k[1]}/B={k[2]}": v for k, v in null_fpr.items()},
           "min_basket_for_power_0.80_at_pi_0.10": basket, "rows": rows, "red": red, "R24": R24}
    if a.artifact or not (a.plant_leak_fold or a.plant_bh_off or a.quick):
        # the record route: never over an existing record that says otherwise
        write_record(json.dumps(art, indent=1), a.artifact or OUT)

    print(f"null RAW false pass (99% band [{lo:.4f}, {hi:.4f}], n={n_null}):")
    for read in ("H", "WFR", "WFN"):
        vals = [null_fpr[(read, rho, b)] for rho in RHOS for b in BASKETS]
        print(f"  {read:4s} min {min(vals):.4f}  max {max(vals):.4f}")
    print("min basket for true-pass >= 0.80 (pi 0.10):")
    for k, v in basket.items():
        print(f"  {k:28s} {v}")
    print("B=1, rho=0.1, pi=0.10 true-pass / FDR:")
    for r in rows:
        if r["basket"] == 1 and r["rho"] == 0.1 and r["pi"] == 0.10:
            print(f"  {r['reading']:4s} {r['control']:4s} s={r['sharpe']:.2f} tp {r['true_pass']:.3f} "
                  f"fp {r['false_pass']:.4f} fdr {r['fdr']:.3f}")
    planted = a.plant_leak_fold or a.plant_bh_off
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red[:12]:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())

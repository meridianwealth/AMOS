"""F60 simulation leg — PRE-REGISTERED before the first run (2026-10-09).

WORLDS. Daily log return r_t = L_t * s_t * z_t; s_t a stationary log-AR(1)
stochastic volatility, z_t Student-t(5) scaled to unit variance. L_t is the
volatility LEVEL path, the thing a break moves:
  S   stationary                 L = 1
  DEC secular decline            log L linear 0 -> ln 0.35 (crypto-like fall)
  BDN break down at mid          L = 1 then 0.5
  BUP break up at mid            L = 1 then 2.0
  SMB SMALL break down at mid    L = 1 then 0.85   (Pesaran-Timmermann's case
                                 where pre-break data should still help)
  RISE secular rise              log L linear 0 -> ln 2
  SPK transient spike            L = 2 for bars [1200,1500), else 1
ORACLE. The declared semantics is "the 0.30 tail of the CURRENT volatility
distribution". In simulation the current distribution is known: the feature
scales with L, so the oracle threshold is L_t * Q*, Q* the 0.70 quantile of
the feature at L = 1 from one long stationary path. SPK's oracle is the same
rule and is reported but EXCLUDED from the decision, because whether a
one-year spike is "a new current distribution" is exactly what the semantics
does not settle.

DECISION RULE, fixed before running:
  1. Candidates eligible for ADOPTION are fixed depths in bars, D >= 252, and
     expanding (D = infinity) — R-EST-5: "depth ... expressed in bars ...
     fixed to the model version ... adaptive selection deferred".
     EW half-lives and the across-window average (AveW) are run as
     comparators only; if either beats the best eligible depth by more than
     one accuracy point in the minimax, that is recorded as a finding for
     R-EST-5's amendment route, not adopted.
  2. Score = accuracy against the oracle label (calm/volatile) on the
     SECOND half of each world, mean over seeds. Regret of a policy in a
     world = best eligible policy's score minus its score. Choose the
     eligible policy minimising WORST-CASE regret over {S, DEC, BDN, BUP,
     SMB, RISE}.
  3. Reported alongside, never deciding: |share - 0.30| on the second half,
     the corrected-Kupiec occasion rate (size on S), threshold relative error.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from f60_proto import thresholds  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402

N = 3000
LOOKBACK = 20
import os
PHI = float(os.environ.get("F60_PHI", "0.985")); ETA = float(os.environ.get("F60_ETA", "0.11"))
BASE = 0.045                # ~71% annualised, crypto-like
WORLDS = ["S", "DEC", "BDN", "BUP", "SMB", "RISE", "SPK"]
DECIDING = ["S", "DEC", "BDN", "BUP", "SMB", "RISE"]
ELIGIBLE = [("expanding",), ("rolling", 252), ("rolling", 504),
            ("rolling", 756), ("rolling", 1008), ("rolling", 1512)]
COMPARATORS = [("ew", 126), ("ew", 252), ("avew", (252, 504, 1008, None))]


def level(world, n=N):
    t = np.arange(n)
    if world == "S":
        return np.ones(n)
    if world == "DEC":
        return np.exp(np.log(0.35) * t / (n - 1))
    if world == "RISE":
        return np.exp(np.log(2.0) * t / (n - 1))
    if world == "BDN":
        return np.where(t < n // 2, 1.0, 0.5)
    if world == "BUP":
        return np.where(t < n // 2, 1.0, 2.0)
    if world == "SMB":
        return np.where(t < n // 2, 1.0, 0.85)
    if world == "SPK":
        return np.where((t >= 1200) & (t < 1500), 2.0, 1.0)
    raise ValueError(world)


def sv(rng, n):
    h = np.zeros(n)
    e = rng.standard_normal(n)
    sd0 = ETA / math.sqrt(1 - PHI ** 2)
    h[0] = rng.standard_normal() * sd0
    for i in range(1, n):
        h[i] = PHI * h[i - 1] + ETA * e[i]
    z = rng.standard_t(5, n) / math.sqrt(5 / 3)
    return np.exp(h - sd0 ** 2 / 2) * BASE * z


def feature_vol(r):
    """Annualised std (ddof=1) of the trailing LOOKBACK returns, the same
    statistic as `features_at` (index i uses returns i-19..i)."""
    n = len(r)
    out = np.full(n, np.nan)
    for i in range(LOOKBACK - 1, n):
        out[i] = np.std(r[i - LOOKBACK + 1:i + 1], ddof=1) * math.sqrt(252)
    return out


def qstar():
    rng = np.random.default_rng(999)
    v = feature_vol(sv(rng, 200_000))
    return float(np.nanquantile(v, 0.70))


def run_world(world, seed, Q):
    rng = np.random.default_rng([seed, WORLDS.index(world)])
    L = level(world)
    r = sv(rng, N) * L
    v = feature_vol(r)
    idx = np.where(~np.isnan(v))[0]
    vols = v[idx]
    lvl = L[idx]
    oracle_th = lvl * Q
    res = {}
    for pol in ELIGIBLE + COMPARATORS:
        th = thresholds(vols, pol)
        ok = [k for k in range(len(vols)) if th[k] is not None]
        hit = np.array([vols[k] > th[k] for k in ok], dtype=int)
        orc = np.array([vols[k] > oracle_th[k] for k in ok], dtype=int)
        thv = np.array([th[k] for k in ok])
        half = len(ok) // 2
        cov = RP.coverage_test(list(hit), 0.30)
        res[str(pol)] = {
            "acc2": float((hit[half:] == orc[half:]).mean()),
            "acc": float((hit == orc).mean()),
            "share2": float(hit[half:].mean()),
            "occ": bool(cov.get("significant")),
            "threl2": float(np.mean(np.abs(thv[half:] / oracle_th[np.array(ok)][half:] - 1))),
            "p11": cov["dependence"].get("p11"),
        }
    return res


if __name__ == "__main__":
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    Q = qstar()
    print("Q* =", round(Q, 4))
    agg = {}
    for w in WORLDS:
        rows = [run_world(w, s, Q) for s in range(seeds)]
        agg[w] = {}
        for pol in rows[0]:
            m = {k: [r[pol][k] for r in rows] for k in rows[0][pol]}
            agg[w][pol] = {
                "acc2": float(np.mean(m["acc2"])),
                "acc2_se": float(np.std(m["acc2"], ddof=1) / math.sqrt(seeds)),
                "share2": float(np.mean(m["share2"])),
                "abs_share_err2": float(np.mean(np.abs(np.array(m["share2"]) - 0.30))),
                "occ_rate": float(np.mean(m["occ"])),
                "threl2": float(np.mean(m["threl2"])),
                "p11": float(np.mean([x for x in m["p11"] if x is not None])),
            }
        print("==", w)
        for pol, a in agg[w].items():
            print(f"   {pol:34s} acc2={a['acc2']:.4f}±{a['acc2_se']:.4f} "
                  f"share2={a['share2']:.3f} |err|={a['abs_share_err2']:.3f} "
                  f"occ={a['occ_rate']:.3f} threl={a['threl2']:.3f} p11={a['p11']:.3f}")
    # decision
    elig = [str(p) for p in ELIGIBLE]
    best = {w: max(agg[w][p]["acc2"] for p in elig) for w in DECIDING}
    regret = {p: max(best[w] - agg[w][p]["acc2"] for w in DECIDING) for p in elig}
    allp = list(agg["S"].keys())
    regret_all = {p: max(best[w] - agg[w][p]["acc2"] for w in DECIDING) for p in allp}
    print("WORST-CASE REGRET (eligible):")
    for p in sorted(elig, key=regret.get):
        print(f"   {p:34s} {regret[p]:.4f}")
    print("WORST-CASE REGRET (comparators vs eligible best):")
    for p in allp:
        if p not in elig:
            print(f"   {p:34s} {regret_all[p]:.4f}")
    chosen = min(elig, key=regret.get)
    print("CHOSEN:", chosen)
    out = Path(__file__).with_name(f"f60_sim_{seeds}_phi{PHI}.json")
    out.write_text(json.dumps({"Q": Q, "seeds": seeds, "agg": agg,
                               "regret": regret, "regret_all": regret_all,
                               "chosen": chosen}, indent=1))
    print("wrote", out)

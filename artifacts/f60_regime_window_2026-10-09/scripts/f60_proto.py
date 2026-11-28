"""F60 prototype: candidate threshold-sample policies for the causal labeller.

Scratch only. The EXPANDING policy must reproduce `filtered_labels` exactly;
that equivalence is asserted before any other figure is trusted.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402

CALM = "LOW_VOLATILITY_RANGE"


def feats(series):
    closes = RE._closes(series)
    out = []
    for i in range(len(closes)):
        f = RE.features_at(closes, i)
        if f is not None:
            out.append((closes[i][0], f.volatility, f.trailing_return))
    return out


def q_interp(sorted_arr, q):
    n = len(sorted_arr)
    if n == 1:
        return float(sorted_arr[0])
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    fr = pos - lo
    return float(sorted_arr[lo] * (1 - fr) + sorted_arr[hi] * fr)


def wq(vals, w, q):
    """Weighted quantile: smallest v with cumulative normalised weight >= q,
    linear between midpoints (Hyndman-Fan style for weights)."""
    o = np.argsort(vals, kind="mergesort")
    v = vals[o]
    ww = w[o]
    c = np.cumsum(ww) - 0.5 * ww
    c /= ww.sum()
    return float(np.interp(q, c, v))


def thresholds(vols, policy, q=0.70, min_history=252):
    """Threshold for each usable index n >= min_history, from vols[:n]."""
    n_all = len(vols)
    th = [None] * n_all
    kind = policy[0]
    for n in range(min_history, n_all):
        past = vols[:n]
        if kind == "expanding":
            th[n] = q_interp(np.sort(past), q)
        elif kind == "rolling":
            W = policy[1]
            th[n] = q_interp(np.sort(past[-W:]), q)
        elif kind == "ew":
            h = policy[1]
            lam = 0.5 ** (1.0 / h)
            age = np.arange(n - 1, -1, -1, dtype=float)
            th[n] = wq(past, lam ** age, q)
        elif kind == "avew":
            ws = policy[1]
            ts = []
            for W in ws:
                ts.append(q_interp(np.sort(past if W is None else past[-W:]), q))
            th[n] = float(np.mean(ts))
        else:
            raise ValueError(policy)
    return th


def label(series, policy, q=0.70, min_history=252):
    F = feats(series)
    vols = np.array([f[1] for f in F])
    th = thresholds(vols, policy, q, min_history)
    out = {}
    for n, (ts, v, r) in enumerate(F):
        if th[n] is None:
            continue
        if v <= th[n]:
            s = CALM
        else:
            s = "VOLATILE_DRAWDOWN" if r < 0 else "VOLATILE_ADVANCE"
        out[ts] = (s, "FILTERED")
    return out, F


def fwd_vol(F, k=20):
    """Annualised realised vol of the NEXT k log returns, from the features'
    own closes is not available here, so use the feature vol k bars ahead:
    features_at(i+k) covers returns i+1..i+k exactly (LOOKBACK=20)."""
    assert k == RE.LOOKBACK
    return {F[i][0]: F[i + k][1] for i in range(len(F) - k)}


def metrics(labels, F):
    ks = sorted(labels)
    hits = [0 if labels[t][0] == CALM else 1 for t in ks]
    cov = RP.coverage_test(hits, 0.30)
    dr = RP.drift(hits)
    dep = cov["dependence"]
    # per calendar year share
    years = {}
    for t, h in zip(ks, hits):
        years.setdefault(t[:4], []).append(h)
    yshare = {y: sum(v) / len(v) for y, v in years.items() if len(v) >= 120}
    # information: within-year forward-vol ratio volatile/calm
    fv = fwd_vol(F)
    ratios = []
    for y in years:
        vv = [fv[t] for t, h in zip(ks, hits) if t[:4] == y and h and t in fv]
        cc = [fv[t] for t, h in zip(ks, hits) if t[:4] == y and not h and t in fv]
        if len(vv) >= 20 and len(cc) >= 20:
            ratios.append(np.mean(vv) / np.mean(cc))
    return {
        "n": len(hits),
        "share": cov.get("realised_share"),
        "adj_lr": cov.get("adjusted_lr"),
        "sig": cov.get("significant"),
        "h1": dr["first_half"], "h2": dr["second_half"],
        "p11": dep.get("p11"), "p00": (1 - dep["p01"]) if dep.get("p01") is not None else None,
        "year_min": min(yshare.values()) if yshare else None,
        "year_max": max(yshare.values()) if yshare else None,
        "fwd_ratio_within_year": float(np.mean(ratios)) if ratios else None,
        "n_years_ratio": len(ratios),
    }


POLICIES = [
    ("expanding",),
    ("rolling", 252), ("rolling", 504), ("rolling", 756), ("rolling", 1008),
    ("rolling", 1512),
    ("ew", 126), ("ew", 252), ("ew", 504),
    ("avew", (252, 504, 1008, None)),
]


def load():
    import scripts.run_specifications as R
    from scripts.regime_loop import PAIRS
    prices = R.load_prices()
    out = {}
    for sym in sorted(set(PAIRS.values())):
        p = prices.get(sym)
        if p:
            out[sym] = [{"ts": d, "close": v} for d, v in sorted(p.items())]
    return out, prices


if __name__ == "__main__":
    data, prices = load()
    # 1. equivalence: expanding prototype == live filtered_labels
    for sym, s in data.items():
        a = RE.filtered_labels(s)
        b, _ = label(s, ("expanding",))
        assert a == b, sym
    print("EQUIVALENCE: prototype expanding == filtered_labels on",
          len(data), "instruments")
    res = {}
    for sym, s in data.items():
        res[sym] = {}
        for pol in POLICIES:
            lab, F = label(s, pol)
            res[sym][str(pol)] = metrics(lab, F)
        print(sym, len(s), s[0]["ts"], s[-1]["ts"])
        for pol, m in res[sym].items():
            print(f"   {pol:34s} share={m['share']} h1={m['h1']} h2={m['h2']} "
                  f"adjLR={m['adj_lr']} p11={m['p11']} yr=[{m['year_min'] and round(m['year_min'],3)},"
                  f"{m['year_max'] and round(m['year_max'],3)}] fwd={m['fwd_ratio_within_year'] and round(m['fwd_ratio_within_year'],3)}")
    out = Path(__file__).with_name("f60_proto_real.json")
    out.write_text(json.dumps(res, indent=1, default=str))
    print("wrote", out)

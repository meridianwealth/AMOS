"""F60 / CL-171 gate — the causal labeller's BOUNDED threshold sample.

THE QUESTION. Does the live labeller (`regime_estimator.filtered_labels` at
its defaults) hold the declared tail share where the volatility LEVEL moves,
at a stated cost where it does not — and is it causal, ruled, reproducible
and named once?

WORLDS. Daily log return = L_t * s_t * z_t: s_t a stationary log-AR(1)
stochastic volatility (phi 0.985 — measured hit persistence 0.955-0.96
against 0.91-0.95 on the ten regime-loop instruments, so slightly MORE
persistent than the data, stated), z_t Student-t(5) at unit variance, L_t a
level path. DECLINE: log L linear to ln 0.35. STATIONARY: L = 1. The oracle
label is "feature above L_t times the 0.70 quantile of the feature at
L = 1", Q* from one long seeded stationary path — the declared semantics,
"the 0.30 tail of the CURRENT distribution", which only a simulation knows.

THE CHECKS, each applied to a CANDIDATE labeller (the green twin is the
live one; each plant substitutes one defect):
  C1 drift   — on DECLINE worlds the candidate beats the unbounded
               labeller on oracle accuracy AND on |share - 0.30|.
  C2 cost    — on STATIONARY worlds the candidate loses at most
               STATIONARY_COST_BOUND accuracy to the unbounded labeller.
  C3 causal  — labels up to a cut are unchanged when every bar AFTER it is
               replaced, at C3_CUTS cuts alternating a violent shock and a
               flat price. Two weaker versions were MEASURED to miss: a plain
               prefix comparison missed a 40-bar lookahead on 2 of 3 seeds,
               and three shocked cuts on 1 of 3 — forty extreme values in a
               1,008-bar sample move a 0.70 quantile about one percentile,
               so a label flips only where a bar sits at the threshold. A
               causal labeller is invariant at EVERY cut, so many cuts buy
               power at no cost in false alarms.
  C4 floor   — a depth below R-EST-5's 250 bars is refused.
  C5 version — a FILTERED-1 row re-derived through `hit_sequence` with its
               labeller named equals the unbounded labeller's labels.
  C6 named once — the version map's current depth equals the signature's.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402

R24 = {
    "red": [
        "unbounded-as-live: the retired FILTERED-1 labeller (depth None) put "
        "in the live labeller's place — on DECLINE worlds it must lose to "
        "itself on nothing and fail C1, the drift the bound exists to stop",
        "over-short: a depth of 252 bars — legal under the floor, but on "
        "STATIONARY worlds it must cost more than STATIONARY_COST_BOUND "
        "accuracy and fail C2, the efficiency Clark & McCracken say an "
        "unbounded window keeps when nothing breaks",
        "floor-breach: a rolling labeller that ACCEPTS 100 bars — C4 must "
        "read the acceptance as a breach of R-EST-5's floor",
        "lookahead: a labeller whose threshold sample includes bars AFTER "
        "the labelled one — C3's prefix test must catch it",
        "version-mix: a scorer that re-derives an old row with the LIVE "
        "labeller instead of the one the row names — C5 must catch it",
        "drifted-map: a version map whose current depth differs from the "
        "signature's default — C6 must catch the second copy",
    ],
    "green": [
        "the live labeller at its defaults through C1-C6 on the same worlds "
        "and the same seeds: it beats the unbounded labeller on DECLINE "
        "(accuracy and share error), costs at most STATIONARY_COST_BOUND on "
        "STATIONARY, is causal, refuses the sub-floor depth, reproduces "
        "FILTERED-1 by name, and agrees with its own map",
    ],
    "same_path": (
        "every plant and the twin run the identical worlds (same generator, "
        "same seeds, same oracle Q*) through the identical six checks; a "
        "plant differs only in the one labeller property it breaks"
    ),
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal"},
}

N = 3000
LOOKBACK = RE.LOOKBACK
PHI, ETA, BASE = 0.985, 0.11, 0.045
#: Worlds per cell. MEASURED 2026-10-09 over 300 worlds (seed 424242): the
#: per-world sd of the live-minus-unbounded accuracy difference is 0.053 on
#: STATIONARY and 0.061 on DECLINE, so 60 worlds give a standard error of
#: 0.0068 and 0.0078. *(The first draft of this comment said "~0.065,
#: measured at 200 worlds" — reasoned, not measured; struck by measuring.)*
WORLDS_PER_CELL = 60
#: The most stationary-world accuracy the bound may cost. DERIVED FROM
#: SIMULATION: the cost is 0.031 +- 0.003 over those 300 worlds (0.028 over
#: the 200-seed selection run; 0.019 at phi 0.97), and 0.05 sits ~2.8
#: standard errors above it at WORLDS_PER_CELL — a healthy labeller goes red
#: on a fresh seed ~0.3% of the time. The over-short plant costs ~0.13.
STATIONARY_COST_BOUND = 0.05
DEPTH_FLOOR = RE.MIN_THRESHOLD_DEPTH_BARS
#: C3's cut points. CHOSEN A PRIORI: every 23rd bar from 600 to 2,900, about
#: one hundred, so a lookahead that moves the threshold by a percentile is
#: met by a near-threshold bar somewhere; see C3.
C3_CUTS = tuple(range(600, 2900, 23))


def _sv(rng, n):
    h = np.zeros(n)
    e = rng.standard_normal(n)
    sd0 = ETA / math.sqrt(1 - PHI ** 2)
    h[0] = rng.standard_normal() * sd0
    for i in range(1, n):
        h[i] = PHI * h[i - 1] + ETA * e[i]
    z = rng.standard_t(5, n) / math.sqrt(5 / 3)
    return np.exp(h - sd0 ** 2 / 2) * BASE * z


def _level(kind, n=N):
    t = np.arange(n)
    if kind == "STATIONARY":
        return np.ones(n)
    if kind == "DECLINE":
        return np.exp(np.log(0.35) * t / (n - 1))
    raise ValueError(kind)


def world(seed: int, kind: str, i: int):
    rng = np.random.default_rng([int(seed), 0 if kind == "STATIONARY" else 1, int(i)])
    L = _level(kind)
    r = _sv(rng, N) * L
    px = 100.0 * np.exp(np.cumsum(r))
    series = [{"ts": f"D{k:05d}", "close": float(p)} for k, p in enumerate(px)]
    return series, L


def q_star() -> float:
    rng = np.random.default_rng(999)
    r = _sv(rng, 200_000)
    v = [np.std(r[k - LOOKBACK + 1:k + 1], ddof=1) * math.sqrt(252)
         for k in range(LOOKBACK - 1, len(r))]
    return float(np.quantile(v, 0.70))


def _oracle(series, L, Q):
    closes = RE._closes(series)
    out = {}
    for k in range(len(closes)):
        f = RE.features_at(closes, k)
        if f is not None:
            out[closes[k][0]] = f.volatility > L[k] * Q
    return out


def _score(labels, oracle):
    ks = sorted(labels)[len(labels) // 2:]
    hit = [labels[k][0] != "LOW_VOLATILITY_RANGE" for k in ks]
    acc = sum(h == oracle[k] for h, k in zip(hit, ks)) / len(ks)
    return acc, abs(sum(hit) / len(hit) - 0.30)


# --------------------------------------------------------- planted labellers

def _rolling(series, *, depth, lookahead=0, vol_quantile=0.70, min_history=252):
    """A PLANT's labeller: rolling sample with NO floor check, optionally
    reading `lookahead` bars past the labelled one. Never a production path."""
    closes = RE._closes(series)
    feats = [(k, RE.features_at(closes, k)) for k in range(len(closes))]
    usable = [(k, f) for k, f in feats if f is not None]
    vols = [f.volatility for _, f in usable]
    out = {}
    for n in range(min_history, len(usable)):
        lo = max(0, n - depth + lookahead)
        sample = sorted(vols[lo:n + lookahead])
        k, f = usable[n]
        out[closes[k][0]] = (
            "LOW_VOLATILITY_RANGE" if f.volatility <= RE._quantile(sample, vol_quantile)
            else ("VOLATILE_DRAWDOWN" if f.trailing_return < 0 else "VOLATILE_ADVANCE"),
            "FILTERED")
    return out


def _live(series, **kw):
    return RE.filtered_labels(series, **kw)


def _live_scorer(series, q, labeller):
    return RP.hit_sequence(series, q, labeller=labeller)[1]


def _mixing_scorer(series, q, labeller):
    return RP.hit_sequence(series, q)[1]           # ignores the row's labeller


CANDIDATES = {
    "green": dict(label=_live, scorer=_live_scorer,
                  depth_map=dict(RE.LABELLER_DEPTHS), accepts_floor=None),
    "unbounded-as-live": dict(label=lambda s, **kw: RE.filtered_labels(s, depth=None, **kw)),
    "over-short": dict(label=lambda s, **kw: RE.filtered_labels(s, depth=252, **kw)),
    "floor-breach": dict(accepts_floor=lambda s: _rolling(s, depth=100)),
    "lookahead": dict(label=lambda s, **kw: _rolling(s, depth=RE.THRESHOLD_DEPTH_BARS,
                                                    lookahead=40)),
    "version-mix": dict(scorer=_mixing_scorer),
    "drifted-map": dict(depth_map={**RE.LABELLER_DEPTHS,
                                   RE.LABELLER_VERSION: RE.THRESHOLD_DEPTH_BARS + 252}),
}


def run_checks(cand: dict, seed: int, Q: float, cache: dict) -> dict:
    label = cand.get("label", _live)
    out = {}
    # C1 / C2 — rates over WORLDS_PER_CELL worlds each.
    for kind in ("DECLINE", "STATIONARY"):
        d_acc, d_err = [], []
        for i in range(WORLDS_PER_CELL):
            key = (seed, kind, i)
            if key not in cache:
                s, L = world(seed, kind, i)
                orc = _oracle(s, L, Q)
                base = _score(RE.filtered_labels(s, depth=None), orc)
                cache[key] = (s, orc, base)
            s, orc, base = cache[key]
            acc, err = _score(label(s), orc)
            d_acc.append(acc - base[0])
            d_err.append(err - base[1])
        out[kind] = {"acc_minus_unbounded": float(np.mean(d_acc)),
                     "abs_err_minus_unbounded": float(np.mean(d_err)),
                     "se": float(np.std(d_acc, ddof=1) / math.sqrt(len(d_acc)))}
    out["C1"] = (out["DECLINE"]["acc_minus_unbounded"] > 0
                 and out["DECLINE"]["abs_err_minus_unbounded"] < 0)
    out["C2"] = -out["STATIONARY"]["acc_minus_unbounded"] <= STATIONARY_COST_BOUND
    # C3 — causality on one decline world, the future replaced by a shock.
    s, _, _ = cache[(seed, "DECLINE", 0)]
    base_labels = label(s)
    c3 = True
    for m, cut in enumerate(C3_CUTS):
        px, shocked = s[cut - 1]["close"], list(s[:cut])
        for j in range(cut, len(s)):
            if m % 2 == 0:
                px *= math.exp(0.30 if j % 2 else -0.30)
            shocked.append({"ts": s[j]["ts"], "close": px})
        got = label(shocked)
        keep = [k for k in base_labels if k <= s[cut - 1]["ts"]]
        c3 &= bool(keep) and all(got.get(k) == base_labels[k] for k in keep)
    out["C3"] = c3
    # C4 — a sub-floor depth must be refused.
    acc_fn = cand.get("accepts_floor")
    try:
        if acc_fn is None:
            RE.filtered_labels(s[:800], depth=DEPTH_FLOOR - 150)
        else:
            acc_fn(s[:800])
        out["C4"] = False
    except RE.RegimeEstimatorError:
        out["C4"] = True
    # C5 — a FILTERED-1 row re-derived by name equals the unbounded labeller.
    scorer = cand.get("scorer", _live_scorer)
    ref = RE.filtered_labels(s, depth=None)
    want = [0 if ref[k][0] == "LOW_VOLATILITY_RANGE" else 1 for k in sorted(ref)]
    out["C5"] = scorer(s, 0.70, "FILTERED-1") == want
    # C6 — one copy of the live depth.
    dm = cand.get("depth_map", dict(RE.LABELLER_DEPTHS))
    out["C6"] = dm.get(RE.LABELLER_VERSION) == RE.filtered_labels.__kwdefaults__["depth"]
    out["pass"] = all(out[c] for c in ("C1", "C2", "C3", "C4", "C5", "C6"))
    return out


EXPECTED_FAIL = {"unbounded-as-live": "C1", "over-short": "C2", "floor-breach": "C4",
                 "lookahead": "C3", "version-mix": "C5", "drifted-map": "C6"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh-seed", type=int, default=None,
                    help="default: the run day's ordinal")
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f60_regime_window.json"))
    args = ap.parse_args()
    fresh = args.fresh_seed if args.fresh_seed is not None else dt.date.today().toordinal()
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    Q = q_star()
    report = {"q_star": Q, "worlds_per_cell": WORLDS_PER_CELL,
              "stationary_cost_bound": STATIONARY_COST_BOUND, "seeds": seeds,
              "runs": {}}
    ok, plants_run, plants_red = True, 0, 0
    for seed in seeds:
        cache = {}
        for name, cand in CANDIDATES.items():
            res = run_checks(cand, seed, Q, cache)
            report["runs"].setdefault(name, {})[str(seed)] = res
            if name == "green":
                good = res["pass"]
            else:
                plants_run += 1
                # A plant must go RED on ITS OWN clause — a plant red for
                # another reason is a broken plant, not a working gate.
                good = (not res["pass"]) and (not res[EXPECTED_FAIL[name]])
                plants_red += int(good)
            ok &= good
            print(f"seed {seed:>7} {name:18s} pass={res['pass']!s:5} "
                  + " ".join(f"{c}={res[c]!s:5}" for c in ("C1", "C2", "C3", "C4", "C5", "C6"))
                  + f"  dec_acc={res['DECLINE']['acc_minus_unbounded']:+.4f}"
                  + f" stat_acc={res['STATIONARY']['acc_minus_unbounded']:+.4f}"
                  + ("" if good else "   <-- UNEXPECTED"), flush=True)
    verdict = (f"{'GREEN' if ok else 'RED'}: {plants_red} of {plants_run} plants RED on "
               f"their own clause over {len(seeds)} seeds; green twin "
               f"{'passes' if ok else 'see runs'} at {WORLDS_PER_CELL} worlds per cell")
    report["verdict"] = verdict
    Path(args.out).write_text(json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
    print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

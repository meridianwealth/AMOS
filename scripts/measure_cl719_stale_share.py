r"""Step 1 of CL-719 (the CL-03 re-open): break-test the stale share and its 0.25 bound, each on its own.

    py -3.14 scripts/measure_cl719_stale_share.py [--failures PATH] [--seeds 20] [--bars 2000]

Three legs. Each reads only what it names, and nothing is written.
  LIVE    the shadow record: `regime_lag_shadow` on the judged-failure store, READ-ONLY. It reports
          the stale share by interval, and the stale bars per regime entry against the cell's own
          median hold (the regime_lag door's threshold).
  NULL    synthetic series with NO regimes (iid Gaussian returns) against series WITH regimes (a
          two-state Markov volatility switch, persistence 0.995, vol ratio 3). The stale share of each
          is computed through the shipped `filtered_labels` / `smoothed_labels` / `measure_lag`. If the
          two distributions overlap, the statistic does not see regimes.
  BOUND   the largest stale share reachable in either synthetic world, against 0.25.

Seeded and deterministic. No clock is read. Exit 0 always: this is a measurement, not a gate.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.research.regime_lag import measure_lag            # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels, smoothed_labels  # noqa: E402

LIVE_DEFAULT = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\loop_state\bg_failures.jsonl")


def _q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")


def live(path: Path):
    rows = [json.loads(l) for l in path.open(encoding="utf-8") if l.strip().startswith("{")]
    sh = [r for r in rows if isinstance(r.get("regime_lag_shadow"), dict)]
    by_iv = defaultdict(list)
    per_entry_vs_hold = []
    for r in sh:
        s = r["regime_lag_shadow"]
        if s.get("value") is None:
            continue
        by_iv[r.get("interval", "?")].append(s["value"])
        hold = ((r.get("g1_door_values") or {}).get("regime_lag") or {}).get("threshold")
        if s.get("transitions") and hold:
            per_entry_vs_hold.append((s["stale_bars"] / s["transitions"], float(hold)))
    print(f"LIVE {path.name}: {len(sh)} rows with the shadow, "
          f"{sum(1 for r in sh if r['regime_lag_shadow'].get('would_reject'))} would_reject")
    for iv, v in sorted(by_iv.items()):
        print(f"  {iv:>4}: n {len(v):4d}  min {min(v):.3f}  median {_q(v, .5):.3f}  "
              f"p90 {_q(v, .9):.3f}  max {max(v):.3f}")
    if per_entry_vs_hold:
        ratios = [e / h for e, h in per_entry_vs_hold if h > 0]
        print(f"  stale bars per regime entry / the cell's median hold: n {len(ratios)}, "
              f"median {_q(ratios, .5):.3f}, p90 {_q(ratios, .9):.3f}, max {max(ratios):.3f}; "
              f"share >= 0.5: {sum(1 for x in ratios if x >= .5) / len(ratios):.3f}, "
              f">= 1.0: {sum(1 for x in ratios if x >= 1) / len(ratios):.3f}")
    return by_iv


def _series(rng, n, regimes: bool):
    px, out, state = 100.0, [], 0
    for i in range(n):
        if regimes and rng.random() > 0.995:
            state = 1 - state
        vol = 0.01 * (3.0 if (regimes and state) else 1.0)
        px *= math.exp(rng.gauss(0.0, vol))
        out.append({"ts": f"t{i:06d}", "close": px})
    return out


def _series_with_truth(rng, n):
    """As `_series(regimes=True)`, also returning the TRUE state per bar."""
    px, out, states, state = 100.0, [], [], 0
    for i in range(n):
        if rng.random() > 0.995:
            state = 1 - state
        px *= math.exp(rng.gauss(0.0, 0.01 * (3.0 if state else 1.0)))
        out.append({"ts": f"t{i:06d}", "close": px})
        states.append(state)
    return out, states


def truth_vs_proxy(seeds: int, bars: int):
    """TRUTH leg: the stale share against the KNOWN regime path, beside the
    stale share against the smoothed labels the door uses as truth. A true
    high-volatility bar takes the smoothed label's direction where that label
    is volatile, else VOLATILE_ADVANCE, so only the VOLATILITY regime's
    timing differs between the two truths."""
    proxy, true, centred = [], [], []
    for s in range(seeds):
        w, states = _series_with_truth(random.Random(7290 + s), bars)
        f, sm = filtered_labels(w), smoothed_labels(w)
        tl = {}
        for row, st in zip(w, states):
            ts = row["ts"]
            if ts not in sm:
                continue
            if st == 0:
                tl[ts] = ("LOW_VOLATILITY_RANGE", "SMOOTHED")
            else:
                lab = sm[ts][0]
                tl[ts] = (lab if lab != "LOW_VOLATILITY_RANGE" else "VOLATILE_ADVANCE", "SMOOTHED")
        mp, mt = measure_lag(f, sm), measure_lag(f, tl)
        proxy.append(mp.stale_bars / mp.regime_bars)
        true.append(mt.stale_bars / mt.regime_bars)
        mc = measure_lag(f, centred_labels(w))
        centred.append(mc.stale_bars / mc.regime_bars)
    print(f"TRUTH stale share vs SMOOTHED labels: median {statistics.median(proxy):.3f}  max {max(proxy):.3f}")
    print(f"TRUTH stale share vs the TRUE path:   median {statistics.median(true):.3f}  max {max(true):.3f}")
    print(f"TRUTH stale share vs CENTRED labels:  median {statistics.median(centred):.3f}  max {max(centred):.3f}")
    print(f"  true > proxy in {sum(t > p for t, p in zip(true, proxy))} of {len(true)} worlds; "
          f"true >= 0.25 in {sum(t >= .25 for t in true)}; centred >= 0.25 in {sum(c >= .25 for c in centred)}")
    print(f"  rank correlation with the TRUE stale share: proxy {_spearman(proxy, true):.3f}, "
          f"centred {_spearman(centred, true):.3f}; mean |centred - true| "
          f"{sum(abs(c - t) for c, t in zip(centred, true)) / len(true):.3f}, "
          f"mean |proxy - true| {sum(abs(p - t) for p, t in zip(proxy, true)) / len(true):.3f}")
    return proxy, true


def _spearman(a, b):
    def ranks(x):
        o = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        for k, i in enumerate(o):
            r[i] = float(k)
        return r
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else float("nan")


CENTRED_HALF = 10       # half of the estimator's own LOOKBACK (20): the same span, centred


def centred_labels(window, *, vol_quantile: float = 0.70):
    """A hindsight truth that does not share the filter's TRAILING lag: the
    volatility of the 2*CENTRED_HALF returns centred on each bar, against the
    whole-series quantile at the estimator's own 0.70, with the direction of
    the centred return. Marked SMOOTHED (it reads the future, so it is a
    target only)."""
    closes = [r["close"] for r in window]
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    feats = {}
    for i in range(CENTRED_HALF + 1, len(closes) - CENTRED_HALF):
        seg = rets[i - CENTRED_HALF - 1:i + CENTRED_HALF - 1]
        m = sum(seg) / len(seg)
        feats[i] = (math.sqrt(sum((x - m) ** 2 for x in seg) / (len(seg) - 1)), sum(seg))
    vols = sorted(v for v, _ in feats.values())
    thr = vols[min(len(vols) - 1, int(vol_quantile * len(vols)))]
    out = {}
    for i, (v, r) in feats.items():
        state = ("LOW_VOLATILITY_RANGE" if v <= thr else
                 "VOLATILE_DRAWDOWN" if r < 0 else "VOLATILE_ADVANCE")
        out[window[i]["ts"]] = (state, "SMOOTHED")
    return out


def pilot_leg(seeds: int, bars: int, window: int = 120):
    """PILOT leg (2026-11-16): `pilot_test` kills a candidate whose pilot window
    spans fewer than two DISTINCT filtered labels. On known-regime worlds, how
    often does the filtered count read < 2 while the TRUE window spans both
    volatility states (a kill lateness can cause), and the reverse? Windows
    are the `window` bars before a split at 70% of the series, as the pilot's
    "block immediately before held-out start"."""
    lost = gained = both_true = 0
    total = 0
    for s in range(seeds):
        for k in range(10):
            w, states = _series_with_truth(random.Random(7390 + 100 * s + k), bars)
            f = filtered_labels(w)
            end = int(0.7 * len(w))
            seg = range(end - window, end)
            fl = {f[w[i]["ts"]][0] for i in seg if w[i]["ts"] in f}
            f_vol = {("LOW" if x == "LOW_VOLATILITY_RANGE" else "VOL") for x in fl}
            t_vol = {states[i] for i in seg}
            total += 1
            both_true += len(t_vol) == 2
            lost += len(fl) < 2 and len(t_vol) == 2
            gained += len(fl) >= 2 and len(t_vol) < 2
    print(f"PILOT {total} windows of {window} bars: true window spans both volatility states in {both_true}; "
          f"filtered count < 2 while true spans 2: {lost}; filtered >= 2 while true spans 1: {gained}")
    return lost, gained, total


def null_vs_regimes(seeds: int, bars: int):
    res = {}
    for regimes in (False, True):
        vals = []
        for s in range(seeds):
            w = _series(random.Random(7190 + s), bars, regimes)
            m = measure_lag(filtered_labels(w), smoothed_labels(w))
            vals.append(m.stale_bars / m.regime_bars if m.regime_bars else float("nan"))
        res["regimes" if regimes else "no regimes"] = vals
        print(f"NULL {'WITH regimes' if regimes else 'NO regimes  '}: n {len(vals)}  "
              f"min {min(vals):.3f}  median {statistics.median(vals):.3f}  max {max(vals):.3f}")
    a, b = res["no regimes"], res["regimes"]
    # Mann-Whitney U as the overlap measure: the probability a regime series reads higher
    u = sum((x > y) + 0.5 * (x == y) for x in b for y in a) / (len(a) * len(b))
    print(f"  P(stale share of a regime series > a regime-free one) = {u:.3f} "
          "(0.5 = the statistic cannot tell them apart)")
    print(f"BOUND 0.25 against the largest synthetic value {max(a + b):.3f}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--failures", type=Path, default=LIVE_DEFAULT)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--bars", type=int, default=2000)
    a = ap.parse_args(argv)
    if a.failures.exists():
        live(a.failures)
    null_vs_regimes(a.seeds, a.bars)
    truth_vs_proxy(a.seeds, a.bars)
    pilot_leg(a.seeds, a.bars)
    return 0


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())

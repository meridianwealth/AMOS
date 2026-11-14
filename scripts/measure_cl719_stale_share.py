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
    return 0


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())

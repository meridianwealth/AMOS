"""How accurate is the regime estimator? Scored, not argued.

Operator asked (2026-09-01) whether the estimator's accuracy has been
measured. It had not — but the MEASUREMENT MACHINERY already exists in
`regime_estimator.py` itself (checked before building, per the standing
rule): `filtered_labels` are the causal calls the estimator could have
declared in real time; `smoothed_labels` are the hindsight targets §35
reserves for scoring; `score_agreement` compares them and carries its
own control (the majority-class baseline that stops a stopped-clock
estimator reading as skilled). This script WIRES those three across a
diverse spread of real cached series — a fourth implementation of
nothing.

Read it as: `agreement` is how often the real-time call matched what
hindsight says the regime was; beating `baseline` is the skill claim;
`persistence` near 1 means calls do not flip-flop day to day.

Usage:
    python scripts/regime_estimator_accuracy.py
"""

from __future__ import annotations

import csv
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.regime_estimator import (   # noqa: E402
    filtered_labels, score_agreement, smoothed_labels)

INSTRUMENTS = ["AMD_US", "AAPL_US", "MSFT_US", "JNJ_US", "XOM_US",
               "BTC-USD_CC", "ETH-USD_CC", "SOL-USD_CC"]


def window_from_cache(stem):
    path = REPO / "data" / "cache" / f"{stem}_daily.csv"
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return [{"ts": r["date"], "close": r["value"]}
            for r in rows if r.get("value")]


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    results = {}
    print(f"{'instrument':<14}{'bars':>7}{'agree':>8}{'baseline':>10}"
          f"{'edge':>7}{'persist':>9}")
    for stem in INSTRUMENTS:
        try:
            window = window_from_cache(stem)
        except FileNotFoundError:
            print(f"{stem:<14} no cache — skipped")
            continue
        causal = filtered_labels(window)
        targets = smoothed_labels(window)
        calls = {ts: (state, None) for ts, (state, _) in causal.items()}
        s = score_agreement(calls, targets)
        if not s["n"]:
            print(f"{stem:<14} no overlap — skipped")
            continue
        edge = s["agreement"] - s["majority_class_baseline"]
        results[stem] = {
            "n": s["n"], "agreement": round(s["agreement"], 4),
            "baseline": round(s["majority_class_baseline"], 4),
            "edge_over_baseline": round(edge, 4),
            "persistence": round(s["persistence"], 4),
            "declared": s["declared_distribution"],
            "target": s["target_distribution"]}
        print(f"{stem:<14}{s['n']:>7}{s['agreement']:>8.1%}"
              f"{s['majority_class_baseline']:>10.1%}{edge:>+7.1%}"
              f"{s['persistence']:>9.1%}", flush=True)

    if results:
        agrees = sorted(r["agreement"] for r in results.values())
        edges = sorted(r["edge_over_baseline"] for r in results.values())
        summary = {"instruments": len(results),
                   "agreement_min": agrees[0], "agreement_max": agrees[-1],
                   "edge_min": edges[0], "edge_max": edges[-1]}
        print(f"\nacross {len(results)} instruments: agreement "
              f"{agrees[0]:.1%}..{agrees[-1]:.1%}, edge over baseline "
              f"{edges[0]:+.1%}..{edges[-1]:+.1%}")
    else:
        summary = {"instruments": 0}
    out = {"method": "filtered_labels (causal) scored against "
                     "smoothed_labels (hindsight) via score_agreement; "
                     "real cached series, no synthetic data",
           "summary": summary, "per_instrument": results}
    (REPO / "data" / "loop_state" / "regime_estimator_accuracy.json"
     ).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("written: data/loop_state/regime_estimator_accuracy.json")


if __name__ == "__main__":
    main()

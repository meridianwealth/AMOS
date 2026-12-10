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

F130 / CL-1194 (2026-12-10): the record now NAMES THE LABELLER that made it
(`labeller_version`, `labeller_depth`) and the day it was measured, and the
causal labels are made at that labeller's own depth, so the stamp and the
computation cannot part. The record written before this carried neither, and
health check c19 read it GREEN for two months after FILTERED-2 shipped; it
reproduces FILTERED-1's scores (research/R-CL1194-c19-labeller-version.md).

Usage:
    python scripts/regime_estimator_accuracy.py [--measured-on YYYY-MM-DD]
                                                [--root DIR]
`--root` is the tree whose data/cache is read and whose
data/loop_state/regime_estimator_accuracy.json is written (default: this
script's own tree).
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.regime_estimator import (   # noqa: E402
    LABELLER_VERSION, filtered_labels, labeller_depth, score_agreement,
    smoothed_labels)

INSTRUMENTS = ["AMD_US", "AAPL_US", "MSFT_US", "JNJ_US", "XOM_US",
               "BTC-USD_CC", "ETH-USD_CC", "SOL-USD_CC"]
OUT_REL = pathlib.Path("data") / "loop_state" / "regime_estimator_accuracy.json"


def window_from_cache(stem, root=REPO):
    path = pathlib.Path(root) / "data" / "cache" / f"{stem}_daily.csv"
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return [{"ts": r["date"], "close": r["value"]}
            for r in rows if r.get("value")]


def score(windows, *, measured_on):
    """The record for {instrument: window}, scored by the SHIPPED labeller at
    its own depth, and naming it. Pure: no file is read or written here."""
    depth = labeller_depth(LABELLER_VERSION)
    results = {}
    for stem, window in windows.items():
        causal = filtered_labels(window, depth=depth)
        targets = smoothed_labels(window)
        calls = {ts: (state, None) for ts, (state, _) in causal.items()}
        s = score_agreement(calls, targets)
        if not s["n"]:
            continue
        edge = s["agreement"] - s["majority_class_baseline"]
        results[stem] = {
            "n": s["n"], "agreement": round(s["agreement"], 4),
            "baseline": round(s["majority_class_baseline"], 4),
            "edge_over_baseline": round(edge, 4),
            "persistence": round(s["persistence"], 4),
            "declared": s["declared_distribution"],
            "target": s["target_distribution"]}
    if results:
        agrees = sorted(r["agreement"] for r in results.values())
        edges = sorted(r["edge_over_baseline"] for r in results.values())
        summary = {"instruments": len(results),
                   "agreement_min": agrees[0], "agreement_max": agrees[-1],
                   "edge_min": edges[0], "edge_max": edges[-1]}
    else:
        summary = {"instruments": 0}
    return {"method": "filtered_labels (causal) scored against "
                      "smoothed_labels (hindsight) via score_agreement; "
                      "real cached series, no synthetic data",
            "labeller_version": LABELLER_VERSION,
            "labeller_depth": depth,
            "measured_on": measured_on,
            "summary": summary, "per_instrument": results}


def main(argv=None) -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--measured-on",
                    default=_dt.datetime.now(_dt.timezone.utc).date().isoformat())
    ap.add_argument("--root", default=str(REPO))
    a = ap.parse_args(argv)
    windows = {}
    for stem in INSTRUMENTS:
        try:
            windows[stem] = window_from_cache(stem, a.root)
        except FileNotFoundError:
            print(f"{stem:<14} no cache — skipped")
    out = score(windows, measured_on=a.measured_on)
    print(f"labeller {out['labeller_version']} (depth "
          f"{out['labeller_depth']}), measured_on {out['measured_on']}")
    print(f"{'instrument':<14}{'bars':>7}{'agree':>8}{'baseline':>10}"
          f"{'edge':>7}{'persist':>9}")
    for stem, r in out["per_instrument"].items():
        print(f"{stem:<14}{r['n']:>7}{r['agreement']:>8.1%}"
              f"{r['baseline']:>10.1%}{r['edge_over_baseline']:>+7.1%}"
              f"{r['persistence']:>9.1%}")
    s = out["summary"]
    if s["instruments"]:
        print(f"\nacross {s['instruments']} instruments: agreement "
              f"{s['agreement_min']:.1%}..{s['agreement_max']:.1%}, edge "
              f"over baseline {s['edge_min']:+.1%}..{s['edge_max']:+.1%}")
    from adaptive_apex.runtime import durable_replace as _dr  # kill-safe
    dest = pathlib.Path(a.root) / OUT_REL
    _dr.write_text(dest, json.dumps(out, indent=1), encoding="utf-8")
    print(f"written: {dest}")


if __name__ == "__main__":
    main()

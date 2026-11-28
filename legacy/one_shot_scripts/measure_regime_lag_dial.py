"""Measure the regime-lag dial for the session-market class. ONE counted trial.

**THE DECISION THIS IMPLEMENTS, taken under the research protocol rather than
deferred to a ruling queue:** the regime-lag dial is the one F28 dial that
gates a PRECONDITION — the nested test refuses to run until the label passes
the lag test — so deferring the measurement means the first spawned strategy
stalls at exactly the moment the loop is meant to start. Spending the trial
now converts a future stall into a present, priced measurement. R-CL-19 is
binding as written: *"the estimator config is per instrument class and each
is counted"* — so this run registers ONE prospective `estimator config` trial
before computing anything, and resolves it with the measurement.

WHAT IS MEASURED, AND WITH WHAT
================================
The existing estate, wired not rebuilt: `regime_estimator.filtered_labels`
(causal) against `regime_estimator.smoothed_labels` (hindsight target),
compared by `research/regime_lag.measure_lag` — the door's own instrument.
One config: the estimator's registered defaults (vol_quantile 0.70,
min_history 252), on daily bars, per instrument of the working session-market
universe. Changing any of those numbers here would be a SECOND config and a
second counted trial; none is changed.

**The dial is the class's WORST median lag across instruments** — the
conservative aggregation: a dial set to the friendliest instrument would pass
the precondition on markets where the label runs slower than the strategy
holds.

Usage:
    python scripts/measure_regime_lag_dial.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.run_specifications as rs                     # noqa: E402
from adaptive_apex.research.regime_lag import measure_lag   # noqa: E402
from adaptive_apex.research.trial_registry import (         # noqa: E402
    Trial, TrialType, read, register, resolve)
from adaptive_apex.runtime.regime_estimator import (        # noqa: E402
    filtered_labels, smoothed_labels)

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "regime_lag_dial.json"

UNIVERSE = ("EFA", "GSG", "IEF", "SPY", "VNQ")
TRIAL_ID_TEMPLATE = "ESTIMATOR-CONFIG-SESSION-DAILY-{run_on}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()

    trial_id = TRIAL_ID_TEMPLATE.format(run_on=args.run_on)
    if trial_id not in {t.trial_id for t in read(POOL)}:
        register(POOL, Trial(
            trial_id=trial_id, date=args.run_on,
            trial_type=TrialType.ESTIMATOR_CONFIG,
            instrument_bar_size="session-market class, 1d "
                                f"({'/'.join(UNIVERSE)})",
            basis=("R-CL-19: one estimator config per instrument class, "
                   "counted. Config = regime_estimator registered defaults "
                   "(vol_quantile 0.70, min_history 252) on daily bars; "
                   "measures the filtered-label lag that sets the F28 "
                   "regime-lag dial and gates the nested test's "
                   "precondition. Registered before any label was computed.")))

    prices = rs.load_prices()
    per_instrument = {}
    for ticker in UNIVERSE:
        panel = rs.series_for(prices, [ticker])
        window = [{"ts": d, "close": px} for d, px in panel[ticker]]
        filtered = filtered_labels(window)
        smoothed = smoothed_labels(window)
        if not filtered or not smoothed:
            per_instrument[ticker] = {"error": "estimator produced no labels"}
            continue
        m = measure_lag(filtered, smoothed)
        per_instrument[ticker] = {
            "median_lag_bars": m.median_lag, "mean_lag_bars": m.mean_lag,
            "worst_lag_bars": m.worst_lag, "transitions": m.transitions,
            "unresolved": m.unresolved, "caught": len(m.lags)}

    medians = [v["median_lag_bars"] for v in per_instrument.values()
               if isinstance(v.get("median_lag_bars"), (int, float))]
    dial = max(medians) if medians else None

    record = {
        "measured_on": args.run_on, "trial_id": trial_id,
        "instrument_class": "session-market, 1d",
        "config": {"vol_quantile": 0.70, "min_history": 252},
        "per_instrument": per_instrument,
        "regime_lag_dial_bars": dial,
        "aggregation": ("worst median across instruments — a dial set to the "
                        "friendliest instrument would pass the precondition "
                        "on markets where the label runs slower than the "
                        "strategy holds"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")

    summary = ("; ".join(
        f"{t}: median {v.get('median_lag_bars')}, "
        f"{v.get('unresolved')} unresolved of {v.get('transitions')}"
        for t, v in per_instrument.items()))
    resolve(POOL, trial_id, date=args.run_on,
            result_summary=f"regime-lag dial = {dial} bars (worst median). "
                           f"{summary}"[:900])

    print(f"regime-lag dial (session-market class, 1d): {dial} bars")
    for t, v in per_instrument.items():
        print(f"  {t:<5} median {v.get('median_lag_bars')} "
              f"mean {v.get('mean_lag_bars') and round(v['mean_lag_bars'],1)} "
              f"worst {v.get('worst_lag_bars')} "
              f"({v.get('caught')} caught, {v.get('unresolved')} unresolved "
              f"of {v.get('transitions')} transitions)")
    print(f"  written: {OUT.relative_to(REPO)}; trial {trial_id} resolved")


if __name__ == "__main__":
    main()

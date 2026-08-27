"""The CROSS-ASSET regime loop — one joint view, not several single-asset ones.

**WHY THIS IS A SEPARATE LOOP.** `regime_loop.py` runs the SINGLE-ASSET
estimator independently per instrument and emits one call each. Two parallel
single-asset views are not a cross-asset view: they cannot see participation
collapsing across a universe, or correlations converging, which is the whole
content of R-VOC-4's CROSS_ASSET_STATES and the thing this model exists for.

**IT RUNS ON A DAILY CADENCE, DELIBERATELY.** Its inputs are end-of-day —
realised volatility, the advance/decline breadth series, cross-sectional
dispersion — and EODHD serves no intraday on this plan (403, measured
2026-08-25). Polling this every minute would recompute an unchanged panel and
manufacture the appearance of activity. It emits when the panel gains a bar.

THE FOUR INPUTS, AND HOW HONEST EACH ONE IS
============================================
`participation` — **REAL, not a proxy.** The advancing share across the 804
point-in-time S&P 500 constituents, computed 2026-08-25 from the
survivorship-free roster. Available on 4,181 of 4,989 panel rows; before that
the loop falls back to the advancing share of a 15-ETF universe, which is a
much narrower measure. **The row count is reported rather than smoothed
over.**

`vix` — **A PROXY, and the weakest of the four.** SPY's trailing 21-bar
realised volatility. Real VIX is FORWARD-looking implied volatility; this is
backward-looking realised. They diverge exactly when it matters — realised vol
is low right up until it isn't.

`term_ratio` — a proxy: 21-bar over 63-bar realised vol. Rises when trouble is
recent, which is the shape of a term structure inverting, arrived at
differently.

`rho_proxy` — cross-sectional dispersion of same-day returns, negated. Low
dispersion means everything moved together.

**THE MODEL WAS FITTED ON 60% AND EMITS ON THE REST**, and its parameter set
carries `effective_from`, so `ParameterStore` refuses to answer for any date
before the model existed. That refusal is the bitemporal guarantee, not an
inconvenience — it is what stops a call being attributed to a model that had
not been fitted yet.

DETERMINISM
===========
The clock is read at the edge and threaded into the record, never inside a
decision.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
import time
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402

PANEL = REPO / "artifacts" / "cross_asset_panel.csv"
LOG = REPO / "artifacts" / "cross_asset_regime_calls.jsonl"
POLL_SECONDS = 900          # 15 minutes; the panel changes once a day
WINDOW = 300


def load_panel():
    rows = list(csv.DictReader(PANEL.open(encoding="utf-8")))
    return [{k: (v if k == "ts" else float(v)) for k, v in r.items()}
            for r in rows]


def main() -> int:
    panel = load_panel()
    cut = int(len(panel) * 0.6)
    end = panel[cut - 1]["ts"]
    ps = C.fit({r["ts"]: r for r in panel[:cut]}, fit_input_span_end=end,
               recorded_at=end, effective_from=panel[cut]["ts"],
               decided_by="cross-asset loop 2026-08-26",
               decision_basis="fitted on the first 60% of the panel; the "
                              "remainder is held out and emitted on")
    store = ParameterStore()
    store.register(ps)
    est = C.CrossAssetEstimator(store)
    print(f"  panel {len(panel)} rows, fitted to {end}, emitting from "
          f"{panel[cut]['ts']}")

    # **THE HISTORICAL SWEEP IS THE SIMULATION RECORD.** One call per held-out
    # bar, written before the loop starts polling, so "how the market ran" is
    # a series and not a single reading.
    LOG.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    written, last = 0, None
    with LOG.open("a", encoding="utf-8") as fh:
        for j in range(cut + WINDOW, len(panel)):
            w = panel[j - WINDOW:j]
            try:
                dist, note = est.estimate(w, computed_at=w[-1]["ts"])
            except Exception:  # noqa: BLE001
                continue
            top = max(dist, key=dist.get)
            fh.write(json.dumps({
                "recorded_at": now, "as_of_bar": w[-1]["ts"],
                "declared_regime": top, "distribution": dist,
                "margin": round(sorted(dist.values())[-1]
                                - sorted(dist.values())[-2], 4),
                "note": note, "phase": "historical-sweep",
                "participation_source": "breadth-804" if w[-1]["ts"] >= "2010-01-05"
                                        else "etf-15-fallback",
            }) + "\n")
            written += 1
            last = (w[-1]["ts"], top)
    print(f"  historical sweep: {written} calls, last {last}")

    print(f"  now polling every {POLL_SECONDS}s for new panel bars\n")
    seen = len(panel)
    while True:
        time.sleep(POLL_SECONDS)
        try:
            panel = load_panel()
        except Exception as exc:  # noqa: BLE001
            print(f"  panel reload failed: {type(exc).__name__}")
            continue
        if len(panel) <= seen:
            continue                       # nothing new; emit nothing
        seen = len(panel)
        w = panel[-WINDOW:]
        try:
            dist, note = est.estimate(w, computed_at=w[-1]["ts"])
        except Exception as exc:  # noqa: BLE001
            print(f"  estimate failed: {type(exc).__name__}")
            continue
        top = max(dist, key=dist.get)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "recorded_at": datetime.now(timezone.utc).isoformat(),
                "as_of_bar": w[-1]["ts"], "declared_regime": top,
                "distribution": dist, "note": note, "phase": "live",
            }) + "\n")
        print(f"  new bar {w[-1]['ts']}  ->  {top}")


if __name__ == "__main__":
    raise SystemExit(main())

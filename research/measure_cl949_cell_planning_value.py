r"""CL-949 (F258-DATA-GATE-CAN-TEST-CONSTANT), four-step STEP 1: each basis for
the data gate's PER-CELL planning value, broken alone on our own stores. READ-ONLY.

    py -3.14 research/measure_cl949_cell_planning_value.py --live <live tree root> --json <artifact>

The gate (`research/data_gate.evaluate`) reads a regime cell CAN-TEST when
`bars_in_cell x family_trips_per_bar >= MIN_TRADES` (30). The standing loop hands
it ONE figure for every family, the cross-family minimum
(`loop_background.GATE_TRIPS_PER_BAR`, log_corridor's flips halved, 0.0012).
This script asks, for each candidate basis, how often its can-test reading
agrees with what each family ACTUALLY did in that cell.

TRUTH, per (instrument, family, regime cell): the family's GRID candidate is
walked causally over the series (`pilot_test.rule_positions`, the loop's own
positions pass), and each COMPLETED round trip (`pilot_test.round_trips`'s
definition: a trip opens leaving flat, completes returning to flat, a reversal
does both) is credited to the regime label of the bar it OPENED on, the label
being the loop's own `regime_estimator.filtered_labels`. A cell is truly
testable for a family when its credited completed trips reach MIN_TRADES.

DECLARED LIMITS (each named again in the note):
  * the GRID candidate stands for the family; the loop runs the cell's
    convention candidate (`family_scope.cell_convention`), which can differ;
  * entry-attribution is a proxy for "the trips a regime-conditional test of
    this family in this cell would see": a trip that opens in the cell and runs
    past its end is counted whole;
  * the whole series is read (no development / holdout cut), because the gate
    itself reads the whole labelled series; truth here is hindsight BY DESIGN:
    it scores the options, it is never offered as one (R-CL-22: no rule is
    bound at the gate);
  * the series is the newest ADJUSTED cache file (`held_book`), as in
    R-CL895-1 step 1, whose reconstruction matched the written records exactly.

OPTIONS (the note's section 1 names and breaks each):
  SQ   the cross-family minimum, one figure for every family (shipped)
  PF   per family: the family's own completed-trip prior
       (`data_gate.completed_trips_prior(TURNOVER[f])`), one reading per
       (cell, family)
  ANY  the cell is testable if ANY family's PF clears it (the cross-family MAX)
  MED  one central figure: the median family's PF
  NONE no planning reading: the record carries bars per cell only
INSTRUMENTS: F198's ten (the estate's measured basket) plus a SEEDED sample of
the store's other daily records (seed and size chosen a priori, below), and a
1h leg on F198's ten whose hourly file exists.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import random
import statistics
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

#: R1 - chosen a priori: the sample's seed is today's date, its size the number
#: that keeps the run under ~15 minutes at CL-955's measured ~0.5 s per
#: family-instrument pass (research/R-CL955-turnover-table-four-steps.md 1.2 O3).
SEED = 20261120
SAMPLE = 30
MIN_TRADES = 30          # the loop's MIN_TRADES (chosen a priori, CLT; MIN_TRADES_BASIS)


def read_hourly(live: Path, sym: str):
    p = live / "data" / "cache" / f"{sym.replace('.', '_')}_1h.csv"
    if not p.exists():
        return None
    rows = []
    with p.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["value"])))
            except (KeyError, ValueError):
                continue
    return rows


def credited_trips(series, positions: dict, labels: dict) -> collections.Counter:
    """Completed round trips per regime label of the OPENING bar."""
    from adaptive_apex.research.pilot_test import _sign
    out: collections.Counter = collections.Counter()
    prev, open_label = 0, None
    for i in sorted(positions):
        cur = _sign(positions[i])
        if cur != prev:
            if prev and open_label is not None:
                out[open_label] += 1
            if cur:
                lab = labels.get(series[i][0])
                open_label = lab[0] if lab else None
        prev = cur
    return out


def score(rows, option_prior) -> dict:
    """Confusion of an option's can-test reading against truth, over rows of
    (family, bars, truth_trips). `option_prior(family)` -> trips/bar or None."""
    c = collections.Counter()
    for fam, bars, trips in rows:
        p = option_prior(fam)
        if p is None:
            c["no_answer"] += 1
            continue
        says = bars * p >= MIN_TRADES
        is_ = trips >= MIN_TRADES
        c[("TP" if is_ else "FP") if says else ("FN" if is_ else "TN")] += 1
    n = c["TP"] + c["FP"] + c["FN"] + c["TN"]
    pos, neg = c["TP"] + c["FN"], c["FP"] + c["TN"]
    return {**dict(c), "n": n,
            "accuracy": (c["TP"] + c["TN"]) / n if n else None,
            "false_testable_share_of_truly_untestable": c["FP"] / neg if neg else None,
            "missed_share_of_truly_testable": c["FN"] / pos if pos else None,
            "reads_testable_share": (c["TP"] + c["FP"]) / n if n else None}


def run_leg(name, instruments, load, fams, priors, rs, lb, filtered_labels, log):
    from adaptive_apex.research.pilot_test import rule_positions
    rows, per_cell, per_inst, errors = [], [], {}, {}
    for sym in instruments:
        series = load(sym)
        if not series or len(series) <= rs.WARMUP + 10:
            errors[sym] = "no series"
            continue
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        bars = collections.Counter(v[0] for v in labels.values())
        if not bars:
            errors[sym] = "no labels"
            continue
        t0 = time.time()
        truth = {}
        for f in fams:
            try:
                pos = rule_positions(series, rs.SINGLE[f], rs.GRIDS[f][1], warmup=rs.WARMUP)
            except Exception as exc:                                  # noqa: BLE001
                errors[f"{sym}/{f}"] = f"{type(exc).__name__}: {str(exc)[:80]}"
                continue
            truth[f] = credited_trips(series, pos, labels)
        for lab, n in sorted(bars.items()):
            fam_truth = {f: truth[f].get(lab, 0) for f in truth}
            for f, t in fam_truth.items():
                rows.append((f, n, t))
            testable_fams = sorted(f for f, t in fam_truth.items() if t >= MIN_TRADES)
            per_cell.append({"instrument": sym, "cell": lab, "bars": n,
                             "families_truly_testable": len(testable_fams),
                             "families": len(fam_truth)})
        per_inst[sym] = {"bars": len(series), "labelled": sum(bars.values()),
                         "cells": dict(bars), "seconds": round(time.time() - t0, 1)}
        log(f"{name} {sym}: {len(series)} bars, {len(bars)} cells, "
            f"{per_inst[sym]['seconds']} s")
    scored = {o: score(rows, fn) for o, fn in priors.items()}
    mixed = sum(1 for c in per_cell if 0 < c["families_truly_testable"] < c["families"])
    none_ = sum(1 for c in per_cell if c["families_truly_testable"] == 0)
    all_ = sum(1 for c in per_cell if c["families"] and
               c["families_truly_testable"] == c["families"])
    return {"instruments_read": len(per_inst), "rows": len(rows), "cells": len(per_cell),
            "cells_where_families_DISAGREE_in_truth": mixed,
            "cells_no_family_can_test_in_truth": none_,
            "cells_every_family_can_test_in_truth": all_,
            "scored": scored, "per_instrument": per_inst, "per_cell": per_cell,
            "errors": errors}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live = Path(a.live)
    sys.path.insert(0, str(_ROOT / "scripts"))
    import scripts.run_specifications as rs                           # noqa: E402
    import scripts.loop_background as lb                              # noqa: E402
    from adaptive_apex.research.data_gate import completed_trips_prior  # noqa: E402
    from adaptive_apex.research.held_book import load_adjusted_series  # noqa: E402
    from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

    fams = sorted(f for f in lb.TURNOVER if f in rs.SINGLE and f in rs.GRIDS)
    pf = {f: completed_trips_prior(lb.TURNOVER[f]) for f in fams}
    sq = lb.GATE_TRIPS_PER_BAR
    priors = {"SQ": lambda f: sq,
              "PF": lambda f: pf[f],
              "ANY": lambda f, m=max(pf.values()): m,
              "MED": lambda f, m=statistics.median(pf.values()): m,
              "NONE": lambda f: None}

    f198 = json.loads((_ROOT / "artifacts/f198_wiring/run1.json").read_text(encoding="utf-8"))
    basket = sorted({c["instrument"] for c in f198["cells"]})
    store = json.loads((live / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))
    daily_syms = sorted({k.split("@")[0] for k in store["records"] if "@1d@" in k} - set(basket))
    sample = sorted(random.Random(SEED).sample(daily_syms, min(SAMPLE, len(daily_syms))))
    cache = live / "data" / "cache"

    def load_daily(sym):
        try:
            return load_adjusted_series(sym, cache)
        except Exception:                                               # noqa: BLE001
            return None

    out = {"measured_on": "2026-11-20", "script": "research/measure_cl949_cell_planning_value.py",
           "min_trades": MIN_TRADES, "seed": SEED, "sample_size": SAMPLE,
           "families": fams, "pf_completed_trips_per_bar": pf, "sq": sq,
           "any_max": max(pf.values()), "med": statistics.median(pf.values()),
           "bars_needed": {"SQ": MIN_TRADES / sq,
                           "PF": {f: (MIN_TRADES / p if p else None) for f, p in pf.items()},
                           "ANY": MIN_TRADES / max(pf.values()),
                           "MED": MIN_TRADES / statistics.median(pf.values())},
           "basket": basket, "sample": sample,
           "daily_records_in_store_outside_basket": len(daily_syms)}
    log = lambda s: print(s, flush=True)                                # noqa: E731
    out["daily_basket"] = run_leg("1d-basket", basket, load_daily, fams, priors, rs, lb,
                                  filtered_labels, log)
    out["daily_sample"] = run_leg("1d-sample", sample, load_daily, fams, priors, rs, lb,
                                  filtered_labels, log)
    out["hourly_basket"] = run_leg("1h-basket", basket, lambda s: read_hourly(live, s), fams,
                                   priors, rs, lb, filtered_labels, log)
    from adaptive_apex.governance import gate_report                   # noqa: E402
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True, default=str), a.json)
    for leg in ("daily_basket", "daily_sample", "hourly_basket"):
        L = out[leg]
        print(leg, {k: L[k] for k in ("instruments_read", "cells", "rows",
                                      "cells_where_families_DISAGREE_in_truth",
                                      "cells_no_family_can_test_in_truth",
                                      "cells_every_family_can_test_in_truth")})
        for o, s in L["scored"].items():
            print("  ", o, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

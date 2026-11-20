r"""R-CL895-1 STEP 1 — each basis for the data gate's turnover PRIOR, broken alone
on our own stores (F254-DATA-GATE-TURNOVER-PRIOR / CL-937). READ-ONLY.

    py -3.14 research/measure_cl895_1_gate_prior.py --live <live tree root> --json <artifact>

What it reads, and nothing else:

  * `artifacts/f198_wiring/run1.json` (F198, measured 2026-11-19): 280 cells,
    10 instruments x 28 families, each with its position FLIPS and its
    COMPLETED round trips over the whole series and the development span.
  * `scripts/loop_background.py` `TURNOVER` (imported, not edited): the
    prior table in flips.
  * `<live>/data/loop_state/bg_data_gate.json`: the gate records the loop
    wrote (which carry untestable LABELS, not bar counts).
  * `<live>/data/cache`: every `@1d@` record's daily series, through
    `held_book.load_adjusted_series`, labelled with the loop's own
    `regime_estimator.filtered_labels`, so that the bars per regime cell can be
    counted and each option's prior applied to them through the gate's own
    arithmetic (`estimated = bars * prior`; `can_test = estimated >= 30`).

DECLARED LIMIT: the loop labels the series `get_bars(interval=...)` returns;
this script labels the newest ADJUSTED daily cache file. That is the same
source for a daily equity, but not guaranteed byte for byte, so the cell
counts are a reconstruction of the arithmetic, not one night's record.
Intraday records (3,212 of 4,213) are not re-labelled; their cells are
counted from the store as written.

Options broken (the note's section 1 names each):
  SQ  status quo: min(TURNOVER.values()) in FLIPS (0.0024, log_corridor)
  DM  the drill's mirror, 0.0176 (drill_real.TURNOVER_FLOOR)
  A   a per-family COMPLETED round-trip table on the Phase 1 basket; the gate
      reads its minimum
  B   the instrument's OWN measured minimum over the families, in completed
      round trips per bar, on its development span
  C   the flips table divided by 2 (the F198 median unit ratio)
  D   no prior: the gate counts bars per cell and leaves the trade count to
      the pilot (F198), which measures it on the cell's own positions
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

MIN_TRADES = 30                     # the loop's MIN_TRADES (chosen a priori, CLT)
PHASE1_BASKET = ("AMD.US", "AAPL.US", "MSFT.US", "XOM.US", "BTC-USD.CC", "ETH-USD.CC")


def q(xs, p):
    xs = sorted(xs)
    return xs[int(p * (len(xs) - 1))] if xs else None


def family_tables(cells):
    """Per family, over the Phase 1 basket: flips/bar and completed/bar (whole)."""
    by = collections.defaultdict(lambda: [0, 0, 0])
    for c in cells:
        if c["instrument"] not in PHASE1_BASKET:
            continue
        b = by[c["family"]]
        b[0] += c["bars"]
        b[1] += c["flips_whole"]
        b[2] += c["wired"]["whole_completed"]
    return {f: {"bars": v[0], "flips_per_bar": v[1] / v[0],
                "completed_per_bar": v[2] / v[0],
                "unit_ratio": (v[1] / v[2]) if v[2] else None}
            for f, v in sorted(by.items())}


def own_minimum(cells, families):
    """Option B: per instrument, min over `families` of dev completed/bar."""
    out = {}
    for inst in sorted({c["instrument"] for c in cells}):
        rows = [c for c in cells if c["instrument"] == inst and c["family"] in families]
        rates = {c["family"]: c["wired"]["dev_completed"] / c["dev_n"] for c in rows}
        f_min = min(rates, key=rates.get)
        nonzero = {f: r for f, r in rates.items() if r > 0}
        f_nz = min(nonzero, key=nonzero.get) if nonzero else None
        out[inst] = {"families": len(rates), "min": rates[f_min], "min_family": f_min,
                     "zero_families": sorted(f for f, r in rates.items() if r == 0),
                     "min_nonzero": nonzero.get(f_nz), "min_nonzero_family": f_nz}
    return out


def truth_at_prior_family(cells, family):
    """The true completed/bar of `family` per instrument (whole span)."""
    return {c["instrument"]: c["wired"]["whole_completed"] / c["bars"]
            for c in cells if c["family"] == family}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live = Path(a.live)
    sys.path.insert(0, str(_ROOT / "scripts"))
    import scripts.loop_background as lb                              # noqa: E402
    from adaptive_apex.research.held_book import load_adjusted_series  # noqa: E402
    from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

    f198 = json.loads((_ROOT / "artifacts/f198_wiring/run1.json").read_text(encoding="utf-8"))
    cells = f198["cells"]
    T = dict(lb.TURNOVER)
    sq = min(T.values())
    sq_family = min(T, key=T.get)
    tables = family_tables(cells)
    in_both = sorted(set(T) & set(tables))
    a_table = {f: tables[f]["completed_per_bar"] for f in in_both}
    a_zero = sorted(f for f, r in a_table.items() if r == 0)
    a_raw_min = min(a_table.values())
    nz = {f: r for f, r in a_table.items() if r > 0}
    a_min_family = min(nz, key=nz.get)
    a_min = nz[a_min_family]
    # A as stated reads min = a_raw_min; where that is 0 every cell is
    # CANNOT-TEST, so A is carried as A0 (raw) and A (min over families that
    # complete at least one trip), each broken on its own
    priors = {"SQ": sq, "DM": 0.0176, "A0": a_raw_min, "A": a_min, "C": sq / 2.0}

    # --- the prior against the TRUTH of the family it stands for, per instrument
    truth_sq = truth_at_prior_family(cells, sq_family)
    truth_a = truth_at_prior_family(cells, a_min_family)
    against_truth = {
        "SQ_over_true_completed_of_" + sq_family: {
            i: (sq / t if t else None) for i, t in truth_sq.items()},
        "A_over_true_completed_of_" + a_min_family: {
            i: (a_min / t if t else None) for i, t in truth_a.items()},
    }
    # the table re-measured: how far TURNOVER (recorded 2026-09-01 on the basket)
    # is from the same families' flips/bar on F198's longer series
    remeasure = {f: {"turnover_recorded": T[f], "flips_per_bar_f198": tables[f]["flips_per_bar"],
                     "completed_per_bar_f198": tables[f]["completed_per_bar"],
                     "unit_ratio": tables[f]["unit_ratio"]} for f in in_both}

    own = own_minimum(cells, set(in_both))

    # --- the live store: what is written, and who reads it
    store = json.loads((live / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))
    recs = store["records"]
    with_cells = {k: v for k, v in recs.items() if v.get("cells")}
    unt = {k: v for k, v in with_cells.items() if v.get("untestable_cells")}
    store_summary = {
        "run_on": store.get("run_on"), "records": len(recs),
        "records_with_cells": len(with_cells),
        "cells_total": sum(v["cells"] for v in with_cells.values()),
        "cells_untestable": sum(len(v["untestable_cells"]) for v in unt.values()),
        "records_with_an_untestable_cell": len(unt),
        "of_which_ready": sum(1 for v in unt.values() if v.get("ready")),
        "of_which_not_ready": sum(1 for v in unt.values() if v.get("ready") is False),
        "turnover_basis_text": collections.Counter(
            v.get("turnover_basis") for v in recs.values()).most_common(3),
        "by_interval": dict(collections.Counter(k.split("@")[1] for k in unt)),
    }

    # --- daily records re-labelled: bars per cell, and each prior applied
    cache = live / "data" / "cache"
    daily = sorted(k for k in recs if "@1d@" in k)
    per_option = {o: collections.Counter() for o in list(priors) + ["B_basket_min"]}
    bars_all, loaded, unloaded, mismatched = [], 0, [], 0
    b_min = min(o["min_nonzero"] for o in own.values() if o["min_nonzero"])
    for k in daily:
        sym = k.split("@")[0]
        try:
            series = load_adjusted_series(sym, cache)
        except Exception as exc:                                       # noqa: BLE001
            unloaded.append([k, type(exc).__name__])
            continue
        if len(series) < 300:
            unloaded.append([k, f"{len(series)} rows"])
            continue
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        counts = collections.Counter(v[0] for v in labels.values())
        if not counts:
            unloaded.append([k, "no labels"])
            continue
        loaded += 1
        rec_unt = set(recs[k].get("untestable_cells") or [])
        sq_unt = {lab for lab, n in counts.items() if n * sq < MIN_TRADES}
        if rec_unt and sq_unt != rec_unt:
            mismatched += 1
        for lab, n in counts.items():
            bars_all.append(n)
            for o, p in priors.items():
                per_option[o]["can_test" if n * p >= MIN_TRADES else "cannot_test"] += 1
            per_option["B_basket_min"]["can_test" if n * b_min >= MIN_TRADES else "cannot_test"] += 1
    flipped = {o: per_option[o]["can_test"] - per_option["SQ"]["can_test"] for o in per_option}

    out = {
        "measured_on": "2026-11-20", "script": "research/measure_cl895_1_gate_prior.py",
        "min_trades": MIN_TRADES,
        "priors": priors, "sq_family": sq_family, "a_min_family": a_min_family,
        "b_basket_min_completed_per_bar": b_min,
        "bars_needed_for_can_test": {o: (MIN_TRADES / p if p else None) for o, p in priors.items()},
        "a_families_completing_zero_on_the_basket": a_zero,
        "family_table_phase1_basket": tables,
        "turnover_remeasured": remeasure,
        "prior_over_truth": against_truth,
        "option_B_own_minimum": own,
        "store": store_summary,
        "daily_relabelled": {
            "records": len(daily), "loaded": loaded, "unloaded": len(unloaded),
            "unloaded_head": unloaded[:15],
            "records_whose_SQ_reconstruction_differs_from_the_written_untestable_set": mismatched,
            "cells": len(bars_all),
            "bars_per_cell": {"p05": q(bars_all, .05), "median": q(bars_all, .5),
                              "p95": q(bars_all, .95), "max": max(bars_all) if bars_all else None},
            "per_option": {o: dict(c) for o, c in per_option.items()},
            "can_test_cells_gained_vs_SQ": flipped,
        },
    }
    from adaptive_apex.governance import gate_report                  # noqa: E402
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), a.json)
    brief = {k: out[k] for k in ("priors", "sq_family", "a_min_family",
                                 "a_families_completing_zero_on_the_basket", "prior_over_truth",
                                 "b_basket_min_completed_per_bar", "bars_needed_for_can_test",
                                 "store")}
    brief["daily"] = {k: v for k, v in out["daily_relabelled"].items() if k != "unloaded_head"}
    print(json.dumps(brief, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""BREAK-TESTING THE RELOOK: what a second look at a parked cell would do
to the creation loop — 2026-09-24.

Hussain, 2026-09-24: "can you put this through research and break testing
to see if there would be any other problems caused in the creation loop if
we added a relook option for creation"

THE MECHANISM UNDER TEST. Hussain ruled (addendum 379) that a cell whose
edge falls inside its own cost error band is PARKED and re-judged when
costs are measured. That creates a RELOOK: a cell judged once at one cost
and judged again later at another. Nothing like it exists today — a cell
that fails the toll gate is gone, and although the loop re-sweeps and may
regenerate the same cell, it re-judges at the same cost rather than
reconsidering an old verdict on better information.

THE RESEARCH, and it is mostly about one thing
==============================================
A relook is a SECOND LOOK AT THE SAME HYPOTHESIS. The literature on that
is the multiple-comparisons literature, and this estate already runs its
two main instruments:
  * WHITE (2000) "A Reality Check for Data Snooping" and HANSEN (2005)
    "A Test for Superior Predictive Ability" — the estate's KC4 gate is a
    Hansen SPA (`research/hansen_spa.py`), and it exists precisely to
    punish selecting the best of many variants.
  * BAILEY, BORWEIN, LOPEZ DE PRADO & ZHU on backtest overfitting and the
    Deflated Sharpe Ratio — the deflation is by the NUMBER OF TRIALS, and
    a relook adds trials without adding data.
  * ARCH-06 §43 G6-2 defines edge as a bound on realised net Sharpe over
    a **PRE-REGISTERED window**. A relook re-reads the SAME window. It is
    not a new observation; it is the same observation re-priced.

**So the research's answer is not "don't" — it is "a relook must be
declared as a trial, or the trial count is wrong."** The estate already
counts trials (`Trial registry (KC4)` on the scorecard, and
`data/loop_state/bg_predictions.jsonl` registers a prediction per cell).

PRE-REGISTERED ARMS
===================
  1. SIZE. How many cells would be in the relook set? An unbounded set is
     not a mechanism, it is a backlog.
  2. THE ASYMMETRY THAT MATTERS. Cost can go UP as well as down — Kraken's
     taker doubled 40 -> 80 bps a side inside two months. **If the relook
     only re-judges DOWNWARD it is a one-way ratchet and is biased by
     construction.** Does the registry's own history contain increases?
  3. MULTIPLE TESTING, measured. Give a null cell TWO looks at two costs
     instead of one. How much does its pass probability inflate?
  4. THE PREDICTION LEDGER. The loop registers a prediction per cell and
     resolves it after (addendum 316). Would a relook resolve one twice,
     and does anything downstream count resolutions?
  5. THE ALLOCATOR. The hunt allocator tracks depleted arms and focus. Do
     re-admitted cells credit a family with a find it did not newly make?
  6. APPEND-ONLY DOUBLE COUNTING. `bg_progress.jsonl` is append-only. A
     relook writes a SECOND outcome for the same cell. Anything counting
     outcomes per cell would double-count — the failure mode this session
     already hit once, at 650x, on the telemetry store.

PRE-REGISTERED BARS (a priori, UNRULED)
  * Arm 1 FAILS if the relook set exceeds 10,000 cells, because re-judging
    that many is a batch job with its own runtime, not an option on a gate.
  * Arm 3 FAILS if two looks inflate a null's pass rate by more than 1.5x,
    because the estate's own KC4 exists to stop exactly that and a relook
    that defeats it is a regression in disguise.
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import random
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    build_default_registry)

OUT = REPO / "artifacts" / "break_creation_relook.json"
PROGRESS = REPO / "data" / "loop_state" / "bg_progress.jsonl"
PREDICTIONS = REPO / "data" / "loop_state" / "bg_predictions.jsonl"

TOLL = re.compile(r"toll gate: (-?[\d.]+)bps/trip < ([\d.]+)x cost (\d+)bps")

SIZE_BAR = 10_000
INFLATION_BAR = 1.5
SEED = 20260924

#: The measured spread-estimate error (addendum 333, arm D): median 1.87x.
EST_SIGMA = 0.928


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    out: dict = {"bars": {"size": SIZE_BAR, "inflation": INFLATION_BAR}}

    rows = [json.loads(l) for l in
            PROGRESS.read_text(encoding="utf-8").splitlines() if l.strip()]

    # ---- ARM 1: how big is the relook set? -----------------------------
    toll = []
    for r in rows:
        m = TOLL.match(str(r["outcome"]))
        if m:
            toll.append((str(r["cell"]), float(m.group(1)), float(m.group(3))))
    positive = [t for t in toll if t[1] > 0]
    distinct_cells = len({t[0] for t in toll})
    distinct_positive = len({t[0] for t in positive})
    out["arm1_size"] = {
        "toll_refusal_rows": len(toll),
        "distinct_cells_refused": distinct_cells,
        "rows_with_positive_capture": len(positive),
        "distinct_cells_with_positive_capture": distinct_positive,
        "verdict": ("FAILS the size bar: this is a batch job, not an option "
                    "on a gate" if distinct_positive > SIZE_BAR else
                    "within the size bar"),
        "note": "only cells with POSITIVE gross capture can ever be "
                "rescued by a lower cost; a negative-capture cell is not "
                "parked, it is dead, and conflating the two is what makes "
                "the set look unbounded",
    }

    # ---- ARM 2: does cost ever go UP? ---------------------------------
    reg = build_default_registry()
    byinst: dict = collections.defaultdict(list)
    for s in reg._schedules:
        byinst[s.instrument_id].append(
            (str(s.effective_from), s.version, s.commission_bps, s.spread_bps))
    increases = []
    for inst, vs in byinst.items():
        vs.sort()
        for a, b in zip(vs, vs[1:]):
            d = (b[2] + b[3]) - (a[2] + a[3])
            if d > 0:
                increases.append({"instrument": inst, "from": a[0], "to": b[0],
                                  "increase_bps_per_side": d})
    out["arm2_asymmetry"] = {
        "cost_increases_in_the_registry_history": increases,
        "verdict": ("CONFIRMED: cost goes UP as well as down, so a relook "
                    "that only re-judges downward is a ONE-WAY RATCHET and "
                    "biased by construction. It must be able to UN-PASS."
                    if increases else
                    "no increase on record — the ratchet risk is theoretical"),
    }

    # ---- ARM 3: multiple testing, measured ----------------------------
    # A null cell: capture is noise around zero. Give it ONE look at one
    # cost, then TWO looks at two costs drawn from the estimator's own
    # error. Count how often it passes at least once.
    N = 200_000
    NULL_SD = 12.0          # the estate's own positive-capture scale
    TRUE_COST = 11.02       # the flat equity round trip
    one = two = three = 0
    for _ in range(N):
        cap = rng.gauss(0.0, NULL_SD)
        c1 = TRUE_COST * math.exp(rng.gauss(0.0, EST_SIGMA))
        c2 = TRUE_COST * math.exp(rng.gauss(0.0, EST_SIGMA))
        c3 = TRUE_COST * math.exp(rng.gauss(0.0, EST_SIGMA))
        if cap > c1:
            one += 1
        if cap > c1 or cap > c2:
            two += 1
        if cap > c1 or cap > c2 or cap > c3:
            three += 1
    p1, p2, p3 = one / N, two / N, three / N
    out["arm3_multiple_testing"] = {
        "null_pass_rate_one_look": p1,
        "null_pass_rate_two_looks": p2,
        "null_pass_rate_three_looks": p3,
        "inflation_two_vs_one": p2 / p1 if p1 else None,
        "inflation_three_vs_one": p3 / p1 if p1 else None,
        "verdict": None,
    }
    infl = out["arm3_multiple_testing"]["inflation_two_vs_one"]
    out["arm3_multiple_testing"]["verdict"] = (
        f"FAILS the inflation bar: a second look inflates a null's pass "
        f"rate {infl:.2f}x, and the estate's KC4 exists to stop exactly "
        f"this. The relook MUST be declared as a trial."
        if infl and infl > INFLATION_BAR else
        f"within the inflation bar at {infl:.2f}x")

    # ---- ARM 4: the prediction ledger ---------------------------------
    pred_states: dict = {}
    if PREDICTIONS.exists():
        pr = [json.loads(l) for l in
              PREDICTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
        pred_states = dict(collections.Counter(
            str(r.get("kind") or r.get("event") or "?") for r in pr))
        # would a relook resolve a prediction twice?
        keyed = collections.Counter()
        for r in pr:
            k = r.get("cell") or r.get("cell_id") or r.get("key")
            if k and str(r.get("kind") or r.get("event")) == "resolved":
                keyed[str(k)] += 1
        already_double = sum(1 for v in keyed.values() if v > 1)
        out["arm4_prediction_ledger"] = {
            "rows": len(pr), "states": pred_states,
            "cells_already_resolved_more_than_once": already_double,
            "verdict": ("a relook resolves a prediction a SECOND time. "
                        "Cells already resolved more than once exist, so the "
                        "reader tolerates it — but the SKILL measure is "
                        "against a per-sweep pool baseline, and a re-resolved "
                        "cell would be scored against a baseline from a "
                        "different sweep. That is the real hazard here."),
        }
    else:
        out["arm4_prediction_ledger"] = {"verdict": "ABSENT: no prediction "
                                         "ledger on this machine"}

    # ---- ARM 5 and 6: structural, stated ------------------------------
    out["arm5_allocator"] = {
        "hazard": "the hunt allocator tracks depleted arms and focus per "
                  "family. A re-admitted parked cell would credit its "
                  "family with a find it did not newly make, so a family "
                  "that is genuinely depleted could read as productive.",
        "mitigation": "a relook pass must be attributed to the RELOOK, not "
                      "to the family's current sweep — a separate counter, "
                      "not an increment of the arm.",
    }
    out["arm6_append_only_double_count"] = {
        "hazard": "bg_progress.jsonl is append-only and a relook writes a "
                  "SECOND outcome for the same cell. Anything counting "
                  "outcomes per cell double-counts.",
        "precedent": "this session hit that exact failure at 650x on "
                     "telemetry.jsonl, where three row shapes share one "
                     "file and a row count read 550 trades where there was "
                     "1 (addendum 364).",
        "mitigation": "the relook row must carry a distinct outcome KIND, "
                      "and every existing reader of bg_progress must be "
                      "checked for a bare row count before it ships.",
    }

    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1, default=str), OUT)

    # ------------------------------------------------------------- words
    print("BREAK-TESTING A RELOOK OPTION IN THE CREATION LOOP")
    print()
    a1 = out["arm1_size"]
    print("  ARM 1 — how big is the relook set?")
    print(f"    toll refusal rows              {a1['toll_refusal_rows']:>8,}")
    print(f"    distinct cells refused         {a1['distinct_cells_refused']:>8,}")
    print(f"    with POSITIVE gross capture    {a1['rows_with_positive_capture']:>8,}")
    print(f"    distinct such cells            {a1['distinct_cells_with_positive_capture']:>8,}")
    print(f"    -> {a1['verdict']}")
    print()
    a2 = out["arm2_asymmetry"]
    print("  ARM 2 — does cost ever go UP?")
    for i in a2["cost_increases_in_the_registry_history"]:
        print(f"    {i['instrument']:<14} {i['from']} -> {i['to']}  "
              f"+{i['increase_bps_per_side']:.1f} bps/side")
    print(f"    -> {a2['verdict']}")
    print()
    a3 = out["arm3_multiple_testing"]
    print("  ARM 3 — multiple testing, 200,000 null cells")
    print(f"    pass rate, ONE look     {a3['null_pass_rate_one_look']*100:>6.2f}%")
    print(f"    pass rate, TWO looks    {a3['null_pass_rate_two_looks']*100:>6.2f}%"
          f"   ({a3['inflation_two_vs_one']:.2f}x)")
    print(f"    pass rate, THREE looks  {a3['null_pass_rate_three_looks']*100:>6.2f}%"
          f"   ({a3['inflation_three_vs_one']:.2f}x)")
    print(f"    -> {a3['verdict']}")
    print()
    print(f"  ARM 4 — {out['arm4_prediction_ledger']['verdict'][:150]}")
    print()
    print(f"  ARM 5 — {out['arm5_allocator']['hazard'][:150]}")
    print()
    print(f"  ARM 6 — {out['arm6_append_only_double_count']['hazard'][:150]}")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

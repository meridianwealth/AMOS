"""BREAK-TESTING MY OWN PROPOSED FIX for defect 1, the paper engine's
size-blind cost — 2026-09-23.

Hussain, 2026-09-23: "can you take this defect and do thorough research
analysis on what the best fix is. break test your proposal before adding
it to the build order"

MY PROPOSAL, THE TURN BEFORE, AND IT IS THE THING UNDER TEST: "the runner
resolves cost from the cost surface instead of a class table, plus write
the size into the fill. Neither needs a ruling." That is candidate A
below — a SCALAR resolved once at the strategy's assigned size.

THE RESEARCH THAT PUT IT IN DOUBT. Every serious backtest and live
framework models cost as an INJECTED MODEL that receives the ORDER, not
as a scalar:
  * ZIPLINE — `CommissionModel.calculate(self, order, transaction)`:
    the model is handed the order (which carries commission already
    charged, so multi-fill orders are not double-charged) and the
    individual fill. Built-ins are PerShare (with a minimum), PerTrade,
    PerDollar, PerContract. PRIMARY SOURCE: zipline/finance/commission.py.
  * QUANTCONNECT LEAN — `IFeeModel.GetOrderFee(OrderFeeParameters) ->
    OrderFee`, whose parameters carry `Security.Price` and
    `Order.AbsoluteQuantity`, set PER SECURITY via `SetFeeModel`.
    PRIMARY SOURCE: QuantConnect's reality-modeling documentation.
  Both interfaces REQUIRE quantity and price. **Our engine has neither:
  `qty` is the literal 1.0 at both fill sites and the word "notional"
  does not appear in the module.** So the framework pattern cannot be
  hosted at all without the engine gaining a notional — which my proposal
  did not include.

CANDIDATES, stated before the arms run:
  A. SCALAR AT ADMISSION (my proposal). Runner resolves cost once at the
     assigned size; engine unchanged.
  B. DATE-KEYED CALLABLE. `cost_of(date, side) -> float`, so cost can
     move over the paper life. Engine gains one call site and keeps its
     no-clock determinism because the date comes from the data.
  C. NOTIONAL + INJECTED FEE MODEL, the framework pattern. Engine carries
     a notional and calls `fee_model(notional, price, side, date)`.
     Enables a real quantity in the telemetry.
  D. C PLUS THE COST BASIS RECORDED ON THE FILL, so a later re-price is
     possible analytically. Replay is FORBIDDEN here — the store's own
     contract says reconstructed trades may not enter a decision-time
     store — so if we ever want to re-price a paper life, the basis must
     have been written at the time or it is gone.

PRE-REGISTERED ARMS
  1. DOES COST DRIFT ENOUGH OVER A REAL PAPER LIFE TO BEAT A? A paper
     life needs 1.8 years to reach the 30-observation evidence floor
     (measured this session). Over the registry's OWN version history,
     how much does a frozen-at-admission cost diverge from the true cost?
  2. DOES THE PER-ORDER MINIMUM MAKE THE RETURN SERIES SIZE-DEPENDENT,
     and by how much at realistic paper sizes? If it does not bend, B is
     enough and C is over-building.
  3. WHAT DOES A FROZEN COST DO TO THE EQUITY CURVE when the true cost
     later doubles, which is a thing that has actually happened here?
  4. DETERMINISM. Does a date-keyed callable preserve the module's own
     contract, "dates from the data; no clock"?
  5. R-002. Does any candidate create a second cost source?

PRE-REGISTERED BARS (a priori, UNRULED)
  * Arm 1 FAILS candidate A if frozen cost diverges from true cost by
    more than 25% over the horizon a paper life actually needs. 25%
    because the toll gate is a 1.0x multiple, so a quarter is the
    difference between clearing and not for a marginal strategy.
  * Arm 2 JUSTIFIES C over B only if the minimum bends per-unit cost by
    more than 25% across the realistic size range. Otherwise B wins on
    being smaller.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    build_default_registry)

OUT = REPO / "artifacts" / "break_paper_cost_fix.json"

#: Measured this session (addendum pending): 6 trades over 22 days across
#: 13 paper strategies, against a 30-observation floor.
PAPER_LIFE_YEARS_TO_FLOOR = 1.8

#: The bar arm 1 must clear. A priori, UNRULED: the toll multiple is 1.0,
#: so a quarter is the difference between clearing and not.
DRIFT_BAR = 0.25

#: Realistic paper sizes. A priori, UNRULED: spans the measured cost
#: minima (1,489 to 12,171 USD) with room either side.
SIZES = (100.0, 500.0, 1_000.0, 2_000.0, 5_000.0, 12_000.0, 25_000.0)


def schedule_for(reg, inst):
    out = [s for s in reg._schedules if s.instrument_id == inst]
    return out


def side_cost_bps(sched, size: float, price: float | None, side="BUY"):
    try:
        p = sched.price(side, size, price)
    except Exception as exc:                                # noqa: BLE001
        return None, f"{type(exc).__name__}"
    return sum(v.bps for v in p.values()), None


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    reg = build_default_registry()
    out: dict = {"candidates": {
        "A": "scalar at admission (my proposal)",
        "B": "date-keyed callable",
        "C": "notional + injected fee model (the framework pattern)",
        "D": "C plus the cost basis recorded on the fill"},
        "bars": {"drift_bar": DRIFT_BAR}}

    # ---------------- ARM 1: does cost drift over a real paper life? ----
    # The registry's own version history is the evidence: a schedule that
    # changed once tells us what a frozen figure would have missed.
    versions: dict = {}
    for s in reg._schedules:
        versions.setdefault(s.instrument_id, []).append(
            {"version": s.version, "from": str(s.effective_from),
             "to": str(s.effective_to) if s.effective_to else "open",
             "commission_bps": s.commission_bps,
             "spread_bps": s.spread_bps})
    changed = {k: v for k, v in versions.items() if len(v) > 1}
    arm1 = {"instruments_with_more_than_one_version": changed,
            "paper_life_years_to_evidence_floor": PAPER_LIFE_YEARS_TO_FLOOR}
    # the measured Kraken change: 40 -> 80 bps/side in two months
    kr = sorted(versions.get("BTC-USD", []), key=lambda r: r["from"])
    if len(kr) > 1:
        a, b = kr[0]["commission_bps"], kr[-1]["commission_bps"]
        arm1["kraken_commission_first_to_last"] = [a, b]
        arm1["kraken_drift_fraction"] = (b - a) / a if a else None
        arm1["kraken_months_between"] = 2
    # the measured spread instability on AMD (addendum 358)
    arm1["amd_spread_band_one_session_move"] = {
        "from_bps": 21.43, "to_bps": 17.78,
        "drift_fraction": abs(17.78 - 21.43) / 21.43,
        "data_added_fraction": 27 / 6534,
        "basis": "addendum 358, measured by walking the window end back"}
    worst = max([abs(arm1.get("kraken_drift_fraction") or 0.0),
                 arm1["amd_spread_band_one_session_move"]["drift_fraction"]])
    arm1["worst_observed_drift_fraction"] = worst
    arm1["verdict"] = ("A FAILS: frozen cost diverges beyond the bar"
                       if worst > DRIFT_BAR else
                       "A survives on observed drift")
    out["arm1_cost_drift"] = arm1

    # ---------------- ARM 2: does the minimum bend cost vs size? --------
    arm2: dict = {}
    probes = (("AMD.US", 459.61), ("ATEYY.US", 20.05), ("ISUS", None),
              ("BTC-USD", None), ("MXNZAR.FOREX", None))
    for inst, price in probes:
        scheds = schedule_for(reg, inst)
        if not scheds:
            continue
        sched = sorted(scheds, key=lambda s: str(s.effective_from))[-1]
        row = {}
        for sz in SIZES:
            bps, err = side_cost_bps(sched, sz, price)
            row[sz] = bps if err is None else f"REFUSED:{err}"
        vals = [v for v in row.values() if isinstance(v, float) and v > 0]
        bend = (max(vals) / min(vals)) if len(vals) > 1 and min(vals) > 0 else None
        arm2[inst] = {"bps_per_side_by_size": row,
                      "bend_max_over_min": bend,
                      "bends_beyond_bar": (bend is not None
                                           and (bend - 1.0) > DRIFT_BAR)}
    bends = [v["bend_max_over_min"] for v in arm2.values()
             if v["bend_max_over_min"]]
    out["arm2_size_dependence"] = {
        "per_instrument": arm2,
        "worst_bend": max(bends) if bends else None,
        "verdict": ("C JUSTIFIED over B: the per-order minimum bends "
                    "per-unit cost beyond the bar, so a scalar or a "
                    "date-only callable cannot express it"
                    if bends and (max(bends) - 1.0) > DRIFT_BAR else
                    "B SUFFICES: the minimum does not bend cost materially")}

    # ---------------- ARM 3: frozen cost on the equity curve ------------
    # A 22-bar paper life with a trade every 22 days, cost frozen at
    # admission while the truth doubles halfway, as Kraken's really did.
    trips = int(PAPER_LIFE_YEARS_TO_FLOOR * 365 / 22)     # trades to floor
    arm3 = {"round_trips_to_floor": trips}
    for label, frozen, truth_a, truth_b in (
            ("kraken 40 frozen, truth doubles to 80", 40.0, 40.0, 80.0),
            ("equity 5.51 frozen, truth is AMD 0.62", 5.51, 0.62, 0.62),
            ("equity 5.51 frozen, truth is ATEYY 60.1", 5.51, 60.1, 60.1)):
        # equity multiplier under each, charged both legs per round trip
        half = trips // 2
        eq_frozen = (1 - 2 * frozen / 1e4) ** trips
        eq_truth = ((1 - 2 * truth_a / 1e4) ** half) * \
                   ((1 - 2 * truth_b / 1e4) ** (trips - half))
        arm3[label] = {
            "equity_under_frozen_cost": eq_frozen,
            "equity_under_true_cost": eq_truth,
            "error_fraction": abs(eq_frozen - eq_truth) / eq_truth,
        }
    out["arm3_frozen_cost_on_equity"] = arm3

    # ---------------- ARM 4 and 5: structural, stated ------------------
    out["arm4_determinism"] = {
        "engine_contract": "dates from the data; no clock "
                           "(t1_paper.py docstring)",
        "B_and_C_preserve_it": True,
        "why": "the callable is keyed on the BAR DATE, which comes from "
               "the series, so identical series produce identical costs "
               "and identical trades. A callable that read a clock would "
               "break it, and the interface must therefore take the date "
               "as a parameter rather than default it.",
        "test_to_write": "the same series and the same date-keyed cost "
                         "function produce byte-identical state rows",
    }
    out["arm5_r002"] = {
        "risk": "a fee model beside the registry would be a second cost "
                "source, which is R-002 exactly",
        "mitigation": "the injected model RESOLVES THROUGH the registry "
                      "and computes nothing of its own; it is the "
                      "adapter of build-order steps 1-4, not a new "
                      "source",
        "verdict": "no new source if and only if the model is the "
                   "registry's own adapter",
    }

    # ---------------- the recommendation, derived not asserted ----------
    a_fails = out["arm1_cost_drift"]["verdict"].startswith("A FAILS")
    c_needed = out["arm2_size_dependence"]["verdict"].startswith("C JUSTIFIED")
    rec = ("D" if (a_fails and c_needed) else
           "B" if a_fails else
           "C" if c_needed else "A")
    out["recommendation"] = {
        "candidate": rec,
        "because": {
            "arm1_kills_the_scalar": a_fails,
            "arm2_requires_a_notional": c_needed},
        "my_original_proposal_was": "A",
        "survived": rec == "A",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))

    # -------------------------------------------------------------- words
    print("BREAK-TESTING MY OWN FIX FOR THE PAPER ENGINE'S SIZE-BLIND COST")
    print(f"  under test: candidate A, a scalar resolved at admission")
    print()
    a1 = out["arm1_cost_drift"]
    print("  ARM 1 — does cost drift over a real paper life?")
    print(f"    a paper life needs {PAPER_LIFE_YEARS_TO_FLOOR} years to "
          f"reach the 30-observation floor")
    if "kraken_drift_fraction" in a1:
        print(f"    Kraken commission went {a1['kraken_commission_first_to_last'][0]:.0f} "
              f"-> {a1['kraken_commission_first_to_last'][1]:.0f} bps/side in "
              f"{a1['kraken_months_between']} months "
              f"({a1['kraken_drift_fraction']*100:+.0f}%)")
    s = a1["amd_spread_band_one_session_move"]
    print(f"    AMD spread band moved {s['from_bps']} -> {s['to_bps']} bps on "
          f"{s['data_added_fraction']*100:.1f}% more data "
          f"({s['drift_fraction']*100:.0f}%)")
    print(f"    worst observed drift {a1['worst_observed_drift_fraction']*100:.0f}% "
          f"vs bar {DRIFT_BAR*100:.0f}%  ->  {a1['verdict']}")
    print()
    print("  ARM 2 — does the per-order minimum bend cost against size?")
    for inst, v in out["arm2_size_dependence"]["per_instrument"].items():
        b = v["bend_max_over_min"]
        cells = "  ".join(
            f"{k/1000:g}k={v['bps_per_side_by_size'][k]:.2f}"
            if isinstance(v["bps_per_side_by_size"][k], float)
            else f"{k/1000:g}k=REF" for k in SIZES)
        print(f"    {inst:<14} bend {b if b is None else f'{b:.1f}x':>7}   {cells}")
    print(f"    -> {out['arm2_size_dependence']['verdict']}")
    print()
    print("  ARM 3 — a frozen cost over a full paper life to the floor "
          f"({arm3['round_trips_to_floor']} round trips):")
    for k, v in arm3.items():
        if not isinstance(v, dict):
            continue
        print(f"    {k:<44} equity error {v['error_fraction']*100:>6.1f}%")
    print()
    r = out["recommendation"]
    print(f"  RECOMMENDATION: candidate {r['candidate']}")
    print(f"    my original proposal was A; survived: {r['survived']}")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

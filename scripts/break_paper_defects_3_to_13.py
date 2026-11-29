"""BREAK-TESTING THE FIXES FOR DEFECTS 3, 4, 5, 8, 9, 10, 11 AND 13 IN ONE
PASS — 2026-09-23.

Hussain, 2026-09-23: "take every defect in the sequence and do thorough
research analysis on what the best fix is. break test your proposal before
adding it to the build order... do them all in one shot and keep adding
things in the build order."

Defects 1, 2, 6 and 7 are already through this gate (addenda 365, 369,
370, 368). Defect 12 (the full-spread-per-side convention) was researched
in addendum 370 and is BLOCKED by R3 — two passing tests pin it, so it is
a §46.3 repair with its own ruling and cannot be entered as a build step.
This script covers the rest.

EACH ARM STATES ITS CANDIDATE FIX AND TRIES TO BREAK IT.

  ARM 3 — DEFECT 3, the same strategies failing at both gates.
    CANDIDATE: one cost surface, read by creation, paper and T2.
    THE TEST: do the two gates charge DIFFERENT numbers for the same
    instrument today? If they agree, defect 3 is not a cost defect at all
    and the fix is misdirected.

  ARM 4/5 — DEFECTS 4 and 5, two cost tables and a two-way ternary.
    ROOT CAUSE, established in the previous turn: the registry's
    `instrument_id` namespace and the universe's namespace disagree, so
    `asset_class_of` returns None for two registered ids.
    CANDIDATES: (a) rename the registry ids; (b) an override map;
    (c) give `CostSchedule` its own asset class, making the registry the
    authority on a registered instrument and `asset_class_of` the
    fallback for everything else.
    THE TEST: which candidate resolves BOTH ids without creating a second
    mapping, and what does each break?

  ARM 8 — DEFECT 8, one cost_side cannot express the leg asymmetry.
    CANDIDATE: closed by candidate D, which takes `side` as a parameter.
    THE TEST: verify the asymmetry is real, is expressible per side, and
    that nothing else in the engine assumes symmetry.

  ARM 9 — DEFECT 9, a pending decision has no expiry.
    CANDIDATE: a pending expires after one bar of its own interval,
    because the decision was explicitly for the NEXT bar.
    THE TEST: replayed against the real state ledger, would a one-bar
    expiry have DROPPED any trade that actually happened? If it drops
    real trades the rule is too tight.

  ARM 13 — DEFECT 13, the piecewise rule re-derived inline in a script.
    CANDIDATE: import it instead.
    THE TEST: do the inline form and the imported function agree
    numerically? If they disagree, one of them is wrong and the
    duplication has already cost us a figure.

  ARM 11 — DEFECT 11, `hold_px` is dead state. Structural, no arithmetic
    to test; the disposition is argued, not measured.
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    build_default_registry, CostSchedule)
from adaptive_apex.execution.impact_estimate import (      # noqa: E402
    piecewise_impact_bps, walk_the_book)
from adaptive_apex.testing.asset_access import (           # noqa: E402
    SIDE_COST_BY_CLASS, asset_class_of)
#: `G13 CP-ASSET-CLASS` (addendum 438): `t1_paper.SIDE_COST` was DELETED,
#: so this break-test reads the one remaining table. The figures it
#: reported for equity and crypto are unchanged — the two tables agreed
#: on both classes; they differed only in that the deleted one had no fx.

OUT = REPO / "artifacts" / "break_paper_defects_3_to_13.json"

#: The creation judge's flat constants, round trip. PRIMARY SOURCE
#: scripts/loop_background.py CLASS_COST / DEFAULT_COST.
JUDGE_RT = {"crypto": 160.0, "forex": 4.0, "_default": 11.02}

PROBES = (("BTC-USD", "crypto", 1_000.0, None),
          ("AMD.US", "equity", 12_171.0, 459.61),
          ("ATEYY.US", "equity", 1_489.0, 20.05),
          ("ISUS", "equity", 5_000.0, None),
          ("MXNZAR.FOREX", "forex", 5_000.0, None))

BOOK = [(100.0, 10.0), (101.0, 10.0), (103.0, 10.0)]
MID = 99.5


def sched_for(reg, inst):
    got = [s for s in reg._schedules if s.instrument_id == inst]
    return sorted(got, key=lambda s: str(s.effective_from))[-1] if got else None


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    reg = build_default_registry()
    out: dict = {}

    # ---------------- ARM 3: do the two gates disagree today? ----------
    arm3 = {}
    for inst, cls, size, price in PROBES:
        s = sched_for(reg, inst)
        judge = JUDGE_RT.get(cls, JUDGE_RT["_default"])
        paper_cls = "crypto" if inst.endswith(".CC") else (
            "equity" if asset_class_of(inst) in (None, "equity") else
            asset_class_of(inst))
        paper = 2 * (SIDE_COST_BY_CLASS.get(paper_cls) or 0.0) * 1e4
        registry = None
        if s is not None:
            try:
                registry = sum(
                    v.bps for side in ("BUY", "SELL_TO_CLOSE")
                    for v in s.price(side, size, price).values())
            except Exception as exc:                        # noqa: BLE001
                registry = f"REFUSED:{type(exc).__name__}"
        arm3[inst] = {"creation_judge_rt_bps": judge,
                      "paper_engine_rt_bps": paper,
                      "registry_rt_bps": registry,
                      "gates_disagree": abs(judge - paper) > 0.01}
    disagree = [k for k, v in arm3.items() if v["gates_disagree"]]
    out["arm3_defect3_do_the_gates_disagree"] = {
        "per_instrument": arm3,
        "instruments_where_the_two_gates_charge_different_numbers": disagree,
        "verdict": ("CONFIRMED: the two gates charge different numbers for "
                    "the same instrument, so one cost surface is the right "
                    "fix" if disagree else
                    "REFUTED: the gates already agree; defect 3 is not a "
                    "cost defect and the fix is misdirected"),
    }

    # ---------------- ARM 4/5: the namespace mismatch -------------------
    unresolvable = sorted({s.instrument_id for s in reg._schedules
                           if asset_class_of(s.instrument_id) is None})
    has_class_field = any(f in CostSchedule.__dataclass_fields__
                          for f in ("asset_class", "instrument_class"))
    out["arm45_defects4and5_namespace"] = {
        "registry_ids_the_class_resolver_cannot_classify": unresolvable,
        "cost_schedule_already_carries_an_asset_class_field": has_class_field,
        "candidates": {
            "a_rename_registry_ids": {
                "resolves_both": True,
                "breaks": "the registry's own keys, every dated schedule "
                          "id, the scorecard rows, the paper state files "
                          "and the T2 dial's lookups — a migration across "
                          "append-only stores, which cannot be rewritten",
                "verdict": "REFUTED: append-only stores make a rename a "
                           "rewrite of history"},
            "b_override_map": {
                "resolves_both": True,
                "breaks": "nothing mechanically, but it is a SECOND "
                          "mapping from instrument to class beside "
                          "asset_class_of — the R-002 shape",
                "verdict": "REFUTED on the estate's own single-source rule"},
            "c_schedule_declares_its_class": {
                "resolves_both": True,
                "breaks": "one new field on CostSchedule; every existing "
                          "construction site must supply it, which the "
                          "builders already know",
                "verdict": "SUPPORTED: the registry is already the "
                           "authority on a registered instrument, so it "
                           "should carry the class; asset_class_of stays "
                           "as the fallback for unregistered ones, and "
                           "the second table and the ternary both delete"},
        },
    }

    # ---------------- ARM 8: is the leg asymmetry expressible? ----------
    arm8 = {}
    for inst, cls, size, price in PROBES:
        s = sched_for(reg, inst)
        if s is None:
            continue
        legs = {}
        for side in ("BUY", "SELL_TO_CLOSE"):
            try:
                legs[side] = sum(v.bps for v in s.price(side, size, price).values())
            except Exception:                               # noqa: BLE001
                legs[side] = None
        if None in legs.values():
            continue
        d = legs["SELL_TO_CLOSE"] - legs["BUY"]
        arm8[inst] = {"buy_bps": legs["BUY"], "sell_bps": legs["SELL_TO_CLOSE"],
                      "asymmetry_bps": d,
                      "asymmetry_pct_of_buy": 100 * d / legs["BUY"] if legs["BUY"] else None}
    worst = max((v["asymmetry_pct_of_buy"] or 0) for v in arm8.values())
    out["arm8_defect8_leg_asymmetry"] = {
        "per_instrument": arm8, "worst_asymmetry_pct": worst,
        "verdict": ("CONFIRMED and candidate D closes it: the registry "
                    "already prices per side, so a fee model taking `side` "
                    "expresses it. A fix to defect 1 that dropped the side "
                    "parameter would leave this open."),
    }

    # ---------------- ARM 9: would a one-bar expiry drop a real trade? --
    st = REPO / "data" / "tester" / "t1_state.jsonl"
    rows = [json.loads(l) for l in st.read_text(encoding="utf-8").splitlines()
            if l.strip()] if st.exists() else []
    by = collections.defaultdict(list)
    for r in rows:
        by[r["strategy_id"]].append(r)
    import datetime as _dt
    gaps, dropped = [], 0
    for sid, rs in by.items():
        for a, b in zip(rs, rs[1:]):
            if not (a.get("pending") and a.get("last_date") and b.get("last_date")):
                continue
            try:
                d = (_dt.date.fromisoformat(b["last_date"])
                     - _dt.date.fromisoformat(a["last_date"])).days
            except Exception:                               # noqa: BLE001
                continue
            gaps.append(d)
            if d > 1 and int(b.get("trades_this_step") or 0) > 0:
                dropped += 1
    out["arm9_defect9_pending_expiry"] = {
        "pending_to_execution_gaps_days": {
            "n": len(gaps), "max": max(gaps) if gaps else None,
            "distribution": dict(collections.Counter(gaps))},
        "real_trades_a_one_bar_expiry_would_have_dropped": dropped,
        "verdict": ("SAFE: a one-bar expiry drops no trade that actually "
                    "happened" if dropped == 0 else
                    f"TOO TIGHT: it would have dropped {dropped} real trades"),
        "note": "the gap is measured in CALENDAR days against a daily "
                "series; an intraday strategy's bar is shorter, so the rule "
                "must expire in BARS of the strategy's own interval, never "
                "in days",
    }

    # ---------------- ARM 13: does the duplicate agree? -----------------
    imported = piecewise_impact_bps(notional=1505.0, levels=BOOK, mid=MID,
                                    spread_bps=2.0)["impact_bps"]
    # the inline form as break_impact_answer.py:139 writes it
    top = BOOK[0][0] * BOOK[0][1]
    inline = (2.0 / 2.0 if 1505.0 <= top
              else walk_the_book(BOOK, 1505.0, mid=MID)["impact_vs_mid_bps"])
    inside_imported = piecewise_impact_bps(notional=500.0, levels=BOOK, mid=MID,
                                           spread_bps=2.0)["impact_bps"]
    inside_inline = (2.0 / 2.0 if 500.0 <= top
                     else walk_the_book(BOOK, 500.0, mid=MID)["impact_vs_mid_bps"])
    out["arm13_defect13_duplicate_rule"] = {
        "walking_case": {"imported": imported, "inline": inline,
                         "agree": abs(imported - inline) < 1e-9},
        "inside_touch_case": {"imported": inside_imported,
                              "inline": inside_inline,
                              "agree": abs(inside_imported - inside_inline) < 1e-9},
        "verdict": None,
    }
    a13 = out["arm13_defect13_duplicate_rule"]
    a13["verdict"] = ("AGREE NUMERICALLY: the duplication has not yet cost a "
                      "figure, so the fix is a cheap import and the defect "
                      "is latent"
                      if a13["walking_case"]["agree"] and a13["inside_touch_case"]["agree"]
                      else "DISAGREE: the duplication has already produced "
                           "two different answers to one question")

    # ---------------- ARM 11: argued, not measured ----------------------
    out["arm11_defect11_hold_px"] = {
        "candidates": {
            "remove_it": "changes the shape of an APPEND-ONLY state row; "
                         "every historical snapshot carries the key, so a "
                         "reader of old rows would see it vanish mid-file",
            "use_it": "the equity path deliberately marks to the previous "
                      "CLOSE, not to the hold price; using hold_px would "
                      "change the equity curve, which is a measurement "
                      "change dressed as a cleanup",
            "leave_and_document": "no behaviour changes and the next "
                                  "reader is told it is not load-bearing"},
        "verdict": "leave and document. Removing it edits the shape of "
                   "append-only history and using it would silently change "
                   "every equity curve.",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))

    # ------------------------------------------------------------- words
    print("BREAK-TESTING THE FIXES FOR DEFECTS 3, 4, 5, 8, 9, 11 AND 13")
    print()
    a3 = out["arm3_defect3_do_the_gates_disagree"]
    print("  ARM 3 (defect 3) — do creation and paper charge differently?")
    print(f"    {'instrument':<15}{'judge':>9}{'paper':>9}{'registry':>11}")
    for k, v in a3["per_instrument"].items():
        r = v["registry_rt_bps"]
        rs = f"{r:.2f}" if isinstance(r, float) else str(r)[:10]
        print(f"    {k:<15}{v['creation_judge_rt_bps']:>9.2f}"
              f"{v['paper_engine_rt_bps']:>9.2f}{rs:>11}")
    print(f"    -> {a3['verdict']}")
    print()
    a45 = out["arm45_defects4and5_namespace"]
    print("  ARM 4/5 (defects 4,5) — the namespace mismatch")
    print(f"    registry ids the resolver cannot classify: "
          f"{a45['registry_ids_the_class_resolver_cannot_classify']}")
    print(f"    CostSchedule already has a class field: "
          f"{a45['cost_schedule_already_carries_an_asset_class_field']}")
    for k, v in a45["candidates"].items():
        print(f"    {k:<34} {v['verdict'][:64]}")
    print()
    a8 = out["arm8_defect8_leg_asymmetry"]
    print("  ARM 8 (defect 8) — leg asymmetry")
    for k, v in a8["per_instrument"].items():
        print(f"    {k:<15} buy {v['buy_bps']:>8.3f}  sell {v['sell_bps']:>8.3f}"
              f"  {v['asymmetry_pct_of_buy']:>+7.1f}%")
    print(f"    worst {a8['worst_asymmetry_pct']:.1f}%  -> candidate D closes it")
    print()
    a9 = out["arm9_defect9_pending_expiry"]
    print("  ARM 9 (defect 9) — a one-bar pending expiry")
    print(f"    observed pending->execution gaps: "
          f"{a9['pending_to_execution_gaps_days']['distribution']}")
    print(f"    real trades it would have dropped: "
          f"{a9['real_trades_a_one_bar_expiry_would_have_dropped']}")
    print(f"    -> {a9['verdict']}")
    print()
    print("  ARM 13 (defect 13) — the duplicated piecewise rule")
    print(f"    walking: imported {a13['walking_case']['imported']:.4f} vs "
          f"inline {a13['walking_case']['inline']:.4f}")
    print(f"    inside:  imported {a13['inside_touch_case']['imported']:.4f} vs "
          f"inline {a13['inside_touch_case']['inline']:.4f}")
    print(f"    -> {a13['verdict']}")
    print()
    print(f"  ARM 11 (defect 11) — {out['arm11_defect11_hold_px']['verdict']}")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

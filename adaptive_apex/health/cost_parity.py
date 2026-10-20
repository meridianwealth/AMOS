"""HC.cost.fixed_fee_parity — do the estate's cost readers carry the SAME per-order fixed fee?

F101 / CL-346 (RULED by Hussain, ledger addendum 837, "yees"; research/R-F101-sizer-fixed-fee.md).

THE GAP, NAMED (R3). A fixed per-order fee — IBKR's USD 2.00 fx minimum, its USD 0.35 US-equity
minimum, ISUS's GBP 1.00 order minimum — is one cost with several readers: T2's restatement adds it to
every paper fill at the deployed size (`testing/framework_deployment.restate`), the evidence sizer nets
it from the returns it sizes on (`testing/evidence_sizing`, since F101), creation charges it at the
creation notional (`research/cell_cost.registry_cost`), and paper charges a rate and leaves it to T2
(ruling 737, condition 2). CL-346 was two of those readers disagreeing, found by reading. Nothing
asked the question nightly, so the next disagreement would be found the same way, or not at all.

THE QUESTION, by mechanism and not by instrument. For every T2 status row whose deployed dial carries a
flat component, FINDING when any two readers disagree:
  (a) the sizer's netted flat per side differs from the registry flat this row restates (> TOL_BPS);
  (b) T2's restatement per fill is below the row's own registry flat per side (> TOL_BPS): T2 has
      dropped part of the fee the registry carries at the deployed size;
  (c) creation's registry charge at the creation notional omits the flat the registry carries there.
Paper is RECORDED, never judged: under condition 2 its figure carries no flat by design, and T2's
restatement is what carries it, so (b) is the check that paper's share is covered.

A row T2 wrote before F101 has no `fixed_fee_per_side_bps` field; (a) reads UNMEASURED there, never a
finding. A row with no deployed dial is not asked. The tolerance is the restatement's own rounding
(`framework_deployment` rounds to 4 decimals of a bps, so up to 5e-5 apart), doubled: chosen a priori.

Born in SHADOW (H68): the detector gate decides when it may raise. DETERMINISM: reads the T2 status
store and the registry as of the store's own as_of; no clock.
"""
from __future__ import annotations

import json
import os
from typing import Callable, Dict, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.cost.fixed_fee_parity"
COMPONENT = (44, "Pilot sizing & ramp")
STATUS = os.path.join("data", "tester", "t2_status.json")
#: twice the restatement's own rounding (round(..., 4) bps): chosen a priori
TOL_BPS = 1e-4

FINDING, OK, UNMEASURED, NOT_ASKED = "FINDING", "OK", "UNMEASURED", "NOT_ASKED"


def _creation_flat_check(instrument: str, as_of: str,
                         share_price: Optional[float]) -> Tuple[str, str]:
    """(c): does creation's registry charge at the creation notional include the registry's flat?"""
    from adaptive_apex.research.cell_cost import CREATION_NOTIONAL_USD, registry_cost
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    rc = registry_cost(instrument, as_of=as_of, share_price_usd=share_price)
    if not rc.priced or rc.round_trip is None:
        return UNMEASURED, f"creation cannot price {instrument}: {rc.reason[:120]}"
    d = resolve_cost_dial(instrument=instrument, on=as_of, notional_usd=CREATION_NOTIONAL_USD,
                          share_price_usd=share_price)
    if not isinstance(d, CostDial):
        return UNMEASURED, f"the registry cannot price {instrument} at the creation notional"
    need = d.dial_bps + d.at_notional["flat_round_trip_bps"]
    got = rc.round_trip * 1e4
    if got + 2 * TOL_BPS < need:
        return FINDING, (f"creation charges {got:.4f} bps round trip at USD {CREATION_NOTIONAL_USD:,.0f}, "
                         f"below the registry's rate plus flat {need:.4f}")
    return OK, f"creation carries the flat ({got:.4f} >= {need:.4f} bps)"


def parity_rows(status: dict, *, creation_check: Optional[Callable] = None) -> List[dict]:
    """One row per T2 status row whose deployed dial carries a flat component."""
    creation_check = creation_check or _creation_flat_check
    as_of = str(status.get("as_of") or "")
    out = []
    for sid, row in sorted((status.get("status") or {}).items()):
        cost = (row or {}).get("cost") or {}
        dial = (cost.get("deployed") or {}).get("dial_at_deployed") or {}
        if dial.get("flat_round_trip_bps") is None:
            continue
        flat_side = float(dial["flat_round_trip_bps"]) / 2.0
        if flat_side <= TOL_BPS:
            continue
        inst = (cost.get("dial") or {}).get("instrument")
        rec = {"strategy_id": sid, "instrument": inst, "flat_per_side_bps": round(flat_side, 6),
               "deployed_usd": dial.get("notional_usd"), "findings": [], "readings": {}}
        # (b) T2's restatement against its own registry flat
        restate = dial.get("per_fill_restatement_bps")
        if restate is None:
            rec["readings"]["t2_restate"] = UNMEASURED
        elif float(restate) + TOL_BPS < flat_side:
            rec["readings"]["t2_restate"] = FINDING
            rec["findings"].append(f"T2 restates {float(restate):.4f} bps a fill, below the registry "
                                   f"flat {flat_side:.4f} it carries at the deployed size")
        else:
            rec["readings"]["t2_restate"] = OK
        # (a) the sizer's netted flat against the same flat
        budget = row.get("budget") or {}
        if "fixed_fee_per_side_bps" not in budget:
            rec["readings"]["sizer"] = UNMEASURED
        elif budget["fixed_fee_per_side_bps"] is None:
            rec["readings"]["sizer"] = FINDING
            rec["findings"].append(f"the sizer nets no fixed fee while T2 restates a flat of "
                                   f"{flat_side:.4f} bps a side ({str(budget.get('fixed_fee'))[:80]})")
        elif abs(float(budget["fixed_fee_per_side_bps"]) - flat_side) > TOL_BPS:
            rec["readings"]["sizer"] = FINDING
            rec["findings"].append(f"the sizer nets {float(budget['fixed_fee_per_side_bps']):.4f} bps a "
                                   f"side, the registry flat T2 restates is {flat_side:.4f}")
        else:
            rec["readings"]["sizer"] = OK
        # (c) creation at its own notional
        if inst:
            px = ((cost.get("dial") or {}).get("at_notional") or {}).get("share_price_usd")
            try:
                verdict, why = creation_check(inst, as_of, px)
            except Exception as exc:          # a reader that raises is UNMEASURED, never OK
                verdict, why = UNMEASURED, f"creation check raised {type(exc).__name__}: {exc}"[:160]
            rec["readings"]["creation"] = verdict
            if verdict == FINDING:
                rec["findings"].append(why)
        rec["readings"]["paper"] = "BY_T2_RESTATE (ruling 737 condition 2)"
        out.append(rec)
    return out


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def fixed_fee_parity_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                             creation_check: Optional[Callable] = None
                             ) -> Tuple[CheckReceipt, List[dict]]:
    path = os.path.join(repo, STATUS)
    note = f"{STATUS}: each row's deployed flat against the sizer, T2's restatement and creation"
    try:
        with open(path, encoding="utf-8") as fh:
            status = json.load(fh)
    except (OSError, ValueError) as exc:
        return _receipt(run_on, "SKIPPED", note, f"the T2 status store could not be read: {exc}"), []
    rows = parity_rows(status, creation_check=creation_check)
    if not rows:
        return _receipt(run_on, "SKIPPED", note, "no T2 row carries a deployed flat fee: nothing to ask"), rows
    bad = [r for r in rows if r["findings"]]
    counts: Dict[str, Dict[str, int]] = {}
    for r in rows:
        for reader, v in r["readings"].items():
            counts.setdefault(reader, {}).setdefault(v.split(" ")[0], 0)
            counts[reader][v.split(" ")[0]] += 1
    tally = "; ".join(f"{k} " + ", ".join(f"{n} {v}" for v, n in sorted(c.items()))
                      for k, c in sorted(counts.items()))
    if bad:
        detail = (f"{len(bad)} of {len(rows)} rows: two readers disagree on the fixed fee - "
                  + " | ".join(f"{r['strategy_id']} {r['instrument']}: " + "; ".join(r["findings"])
                               for r in bad[:8]) + f" || {tally}")
        outcome = "AMBER"
    else:
        detail = f"{len(rows)} rows carry a deployed flat fee; no two readers disagree || {tally}"
        outcome = "GREEN"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail), rows

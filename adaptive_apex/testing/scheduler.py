"""The deployment scheduler — live slots by evidence, existence for free.

**THE TWO LANES (correction 1 + P5 fix 1, ratified 2026-08-30):** the
six-step allocation below IS the measurement lane — it runs ANY DAY a
measured trigger occurs (a strategy newly meets the T2 gate, an alarm
frees a slot, an eligibility fact changes, a pin arrives), and every
run writes the FULL candidate table — winners and losers — to the
telemetry store. Only research-lane changes wait for boundaries:
envelope and slot counts, slot-score weights, the hysteresis margin,
exchange-rate and threshold rulings. Those arrive as FILE VERSIONS this
module reads and records, never as arguments a run can vary.

**HYSTERESIS IS INACTIVE (P5 fix 2):** until T2 measures the cost of
churn, incumbents are ABSOLUTELY protected — no replacement contest
occurs at all; a challenger meets a full class and is recorded
"no vacancy" in the table. Slots fill only when VACANT: a freed slot,
an unfilled envelope line, or a pin. "Refused-if-blank" binds from the
first real replacement contest onward, once a measured churn cost
exists to set the margin from.

**THE SLOT SCORE (T-R16):** E × W × D ÷ F — running-score edge (forward
evidence, NEVER recent P&L) × current regime weight (edge map,
filtered) × marginal diversification (1 − downside-ρ to the CURRENTLY
LIVE book, recomputed after every fill because each filled slot changes
what diversifies) ÷ capital-plus-margin footprint. Each factor is an
already-ruled object; the composite adds no estimator, only a product.
The worked example is the allocator's personality: 0.3 × 0.8 × 0.9 ÷ 1
= 0.216 beats 0.4 × 0.9 × 0.3 ÷ 1 = 0.108 — the book buys bets it does
not already have.

**THE ENVELOPE IS HUSSAIN'S** (`config/slot_envelope.yaml`, T-R18):
zero everywhere until ruled, which allocates nothing while every passed
strategy keeps earning at T0+T1 (T-R15 — nobody stops running).

DETERMINISM: pure; the trigger and date are threaded; identical inputs
produce identical allocations and identical tables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

from adaptive_apex.testing.telemetry_store import write_batch

MEASUREMENT_TRIGGERS = ("t2_gate_met", "slot_freed",
                        "eligibility_change", "pin", "park")


class SchedulerMisuse(Exception):
    pass


def pilot_eligibility_from_evidence(evidence) -> "tuple[bool, str]":
    """F181 / CL-716 (RULED by Hussain, ledger note under addendum 1231,
    "recommendation taken"): may this candidate take a PILOT slot by its
    current evidence?

    The allocator's slots are the t2-envelope-v1 pilots ("chosen by the slot
    allocator in T2-gate order", addendum 183). ARCH-06 §43 authorises non-zero
    capital at G5. G6-2 belongs to G6, "Scale increase", and is measured over
    the Stage-2 operating window, which only the pilot can produce. So the
    pilot reads no edge bound. What it keeps is addendum 1198's ruled floor: a
    holder whose evidence is not SIZED is sized zero and takes no slot. CL-704's
    "window must be closed" clause, which 1198 never ruled, is dropped here. It
    stays where it belongs, in `eligibility_from_evidence`, the scale test.
    A window that closes with G6-2 unmet stops scale, not the pilot ((3v), the
    optional vacate, was not adopted).
    """
    if not isinstance(evidence, Mapping) or not evidence:
        return False, "no forward-evidence block: nothing sized, so no slot"
    status = str(evidence.get("status", ""))
    if status == "NO_EVIDENCE":
        return False, "evidence status NO_EVIDENCE"
    if status == "UNSIZED_BELOW_FLOOR":
        return False, ("below the ruled 30-observation floor: sized zero, so no slot "
                       "(CL-704, ledger addendum 1198)")
    if status != "SIZED":
        return False, f"evidence status {status or 'absent'}: not sized, so no slot"
    return True, ("SIZED at or above the ruled floor: a pilot is G5's, and G6-2 gates "
                  "scale, not the pilot (ARCH-06 §43; CL-716, addendum 1231)")


def eligibility_from_evidence(evidence) -> "tuple[bool, str]":
    """I48 (2026-10-05, research/R-I48-gate-floor-and-calibration.md): is
    this candidate eligible for a live slot BY THE CURRENT EVIDENCE?

    No number is introduced here. The definition is the architecture's —
    ARCH-06 §43 G6-2, edge is the lower 95% bound on realised NET Sharpe over
    a pre-registered window — read from the T2 row's `budget.evidence` block
    that `evidence_sizing.py` already writes (`edge_lower_95`, `status`).
    Why at the allocator and not only at the T2 gate: a gate verdict is about
    its moment (time-of-check / time-of-use — Bishop & Dilger 1996), and
    `allocate` runs on later triggers; and the growth-optimal fraction at a
    non-positive edge is zero (MacLean–Thorp–Ziemba), so a vacant slot holds
    nothing rather than the least-negative candidate. Not a second gate: one
    owner of the figure (the evidence block), one definition (§43).

    Returns (eligible, reason). No block, or a block without the bound, is
    INELIGIBLE with the reason — a figure nothing could prove wrong is not
    evidence (I38d's rule, applied where money is placed).

    F178 / CL-704 (RULED by Hussain, ledger addendum 1198, "1 ratified"),
    for every holder: (1) a holder whose evidence is not SIZED is refused,
    so one below the ruled 30-observation floor never takes a slot it is
    sized zero for; (2) the bound read is `g62_lower_95`, §43's single look
    over the pre-registered window (`evidence_sizing.G62_WINDOW_BARS`), not
    the rolling `edge_lower_95`, which re-asked as n grew confirmed 37 to
    40% of no-edge holders within 60 months against 2.5%
    (research/R-CL666-reentrant-time-limit.md section 7). A block without
    the window field predates the ruling and is refused, never read through
    the rolling figure.

    F181 / CL-716 (RULED by Hussain, ledger note under addendum 1231,
    "recommendation taken"): THIS IS THE SCALE TEST. ARCH-06 §43 places
    non-zero capital at G5 and scale at G6, of which G6-2 is one requirement,
    measured over the Stage-2 operating window. It is asked by
    `t2_live_gate.next_ramp_step` and `t2_live_gate.order_notional_gbp`
    before any size above the t2-envelope-v1 pilot. The allocator's pilot
    slots read `pilot_eligibility_from_evidence` instead.
    """
    ok, why = pilot_eligibility_from_evidence(evidence)
    if not ok:
        return False, why + " (G6-2 unmet)"
    if "g62_lower_95" not in evidence:
        return False, ("the evidence block carries no G6-2 window bound: written before "
                       "CL-704, so the single look cannot be read (G6-2 unmet)")
    lo = evidence.get("g62_lower_95")
    if lo is None:
        return False, ("G6-2 window not closed or measured no edge: "
                       + str(evidence.get("g62_basis") or "no basis recorded"))
    try:
        lo_f = float(lo)
    except (TypeError, ValueError):
        return False, "the evidence block carries no lower 95% bound on edge (G6-2 unmet)"
    if not lo_f > 0.0:
        return False, (f"G6-2 unmet: lower 95% bound on net edge over the pre-registered "
                       f"window is {lo_f:+.4f}, not above zero")
    return True, (f"G6-2 met: lower 95% bound on net edge {lo_f:+.4f} over the "
                  "pre-registered window")


@dataclass(frozen=True)
class Candidate:
    strategy_id: str
    slot_class: str
    edge: float                  # E: running-score edge, forward only
    regime_weight: float         # W: edge map, filtered
    downside_rho: float          # to the CURRENT live book
    footprint: float             # F: capital + margin
    eligible: bool = True
    ineligibility: str = ""

    def score(self, rho_now: Optional[float] = None) -> float:
        rho = self.downside_rho if rho_now is None else rho_now
        d = 1.0 - max(0.0, min(1.0, rho))
        if self.footprint <= 0:
            raise SchedulerMisuse(
                f"{self.strategy_id}: a non-positive footprint makes the "
                "opportunity-cost denominator meaningless")
        return self.edge * self.regime_weight * d / self.footprint


@dataclass(frozen=True)
class Allocation:
    filled: tuple                # (strategy_id, slot_class, score, why)
    remainder: tuple             # stays at T1, earning
    table: tuple                 # the full candidate table, all rows


def allocate(telemetry_path, *, trigger: str, decided_on: str,
             envelope: Mapping, envelope_version: str,
             candidates: Sequence[Candidate],
             incumbents: Mapping,          # slot_class -> [strategy_id]
             pins: Sequence[Mapping] = (),
             parks: Sequence[Mapping] = (),
             rho_after_fill=None,
             thresholds_version: str = "thresholds-v0",
             evidence: Optional[Mapping] = None) -> Allocation:
    """The six-step procedure, measurement-lane. Every run writes the
    full table; `rho_after_fill(candidate, filled_ids)` lets the caller
    recompute D as the book grows (defaults to the candidate's own rho).

    **A REQUIREMENT ON THE FUTURE CALLER, stated here because there is not yet
    one (F18, 2026-10-01).** `incumbents` arrives as `slot_class ->
    [strategy_id]` — **IDs only, with no scoreable candidate behind them** — so
    no incumbent is ever scored at decision time. The consequence is already on
    the record: `counterfactual_allocation` below is an unconditional literal
    claiming the top remainders *"would have challenged the incumbents"*, and
    that contest **cannot be evaluated from the batch row, even in principle**.
    The author could not compute it, so a sentence was written in its place.

    **Whoever first wires this function should pass incumbents as scoreable
    `Candidate`s, and record them in the table with `outcome="incumbent"` and
    their score**, so the incumbent contest becomes derivable on day one rather
    than discovered missing after the first batch.
    `testing/allocator_counterfactual.py` derives everything the table DOES
    support and reports that contest as `UNDERIVABLE` with this reason; it
    becomes derivable the moment incumbents carry scores.

    This function has **no production caller today** — only `tests/
    test_scheduler.py` — which is why the deployment scheduler has produced
    zero `ALLOC-` batches and why `health/allocator_learning.py` grades its
    questions SKIPPED. The requirement is recorded at the seam because that is
    where the caller will meet it; changing the signature now would be
    designing against an imaginary caller.
    """
    if trigger not in MEASUREMENT_TRIGGERS:
        raise SchedulerMisuse(
            f"trigger {trigger!r} is not a measured event "
            f"{MEASUREMENT_TRIGGERS}. Envelope, weight, hysteresis and "
            "threshold CHANGES are research-lane file versions, not "
            "run triggers (P5 fix 1).")
    for p in list(pins) + list(parks):
        if not str(p.get("reason", "")).strip():
            raise SchedulerMisuse(
                "a pin or park without a one-line reason is an input "
                "nobody can audit (T-R18)")

    # I48: eligibility is DERIVED from the current evidence where the
    # caller supplies it (strategy_id -> the T2 row's budget.evidence block);
    # a caller's eligible=True is overridden, never the reverse. Without an
    # evidence mapping the caller's flags stand, as before — stated, so the
    # future production caller knows which path it is on.
    # F181 / CL-716 (ruled, addendum 1231): these slots are the envelope's
    # PILOTS, so the test is the pilot's (the floor), not G6-2's, which gates
    # scale in `t2_live_gate`.
    if evidence is not None:
        derived = []
        for c in candidates:
            ok, why = pilot_eligibility_from_evidence(evidence.get(c.strategy_id))
            if c.eligible and not ok:
                derived.append(Candidate(c.strategy_id, c.slot_class, c.edge, c.regime_weight,
                                         c.downside_rho, c.footprint, eligible=False,
                                         ineligibility=why))
            else:
                derived.append(c)
        candidates = derived

    filled, table = [], []
    live = {cls: list(ids) for cls, ids in incumbents.items()}
    parked_ids = {p["strategy_id"] for p in parks}

    # 1 — pins first; parked incumbents leave (both logged in the table)
    for p in pins:
        cls = p["slot_class"]
        live.setdefault(cls, []).append(p["strategy_id"])
        filled.append((p["strategy_id"], cls, None,
                       f"PIN: {p['reason']}"))
        table.append({"strategy_id": p["strategy_id"], "slot_class": cls,
                      "outcome": "pinned", "reason": p["reason"]})
    for cls in live:
        for sid in list(live[cls]):
            if sid in parked_ids:
                live[cls].remove(sid)
                table.append({"strategy_id": sid, "slot_class": cls,
                              "outcome": "parked",
                              "reason": next(p["reason"] for p in parks
                                             if p["strategy_id"] == sid)})

    # 2/3/4 — eligibility, score, fill by class into VACANT slots only
    by_class: dict = {}
    for c in candidates:
        by_class.setdefault(c.slot_class, []).append(c)
    for cls, cands in by_class.items():
        cap = int(envelope.get(cls, {}).get("slots", 0))
        occupied = len(live.get(cls, []))
        vacancies = max(0, cap - occupied)
        scored = []
        for c in cands:
            if not c.eligible:
                table.append({"strategy_id": c.strategy_id,
                              "slot_class": cls, "outcome": "ineligible",
                              "reason": c.ineligibility or "unspecified"})
                continue
            scored.append(c)
        # greedy fill with D recomputed after each addition
        chosen_ids: list = []
        while vacancies > 0 and scored:
            best, best_score = None, None
            for c in scored:
                rho = (rho_after_fill(c, tuple(chosen_ids))
                       if rho_after_fill else None)
                s = c.score(rho)
                if best_score is None or s > best_score:
                    best, best_score = c, s
            scored.remove(best)
            chosen_ids.append(best.strategy_id)
            live.setdefault(cls, []).append(best.strategy_id)
            filled.append((best.strategy_id, cls, round(best_score, 6),
                           "vacant slot, top score"))
            table.append({"strategy_id": best.strategy_id,
                          "slot_class": cls, "outcome": "filled",
                          "score": round(best_score, 6)})
            vacancies -= 1
        # 5 — hysteresis INACTIVE (fix 2): full class = no contest
        for c in scored:
            rho = (rho_after_fill(c, tuple(chosen_ids))
                   if rho_after_fill else None)
            s = c.score(rho)
            why = ("no vacancy; hysteresis inactive until T2 measures "
                   "churn cost (P5 fix 2) — incumbents absolutely "
                   "protected, no replacement contest occurs"
                   if cap and occupied else
                   f"class cap {cap}, occupied {occupied}: no vacancy")
            table.append({"strategy_id": c.strategy_id,
                          "slot_class": cls, "outcome": "remainder_T1",
                          "score": round(s, 6), "reason": why})

    remainder = tuple(r["strategy_id"] for r in table
                      if r["outcome"] in ("remainder_T1", "ineligible"))

    # 6 — the full table, winners and losers, on EVERY run (fix 1)
    write_batch(telemetry_path,
                batch_id=f"ALLOC-{decided_on}-{trigger}",
                decided_on=decided_on, candidate_table=table or
                [{"outcome": "empty-run", "trigger": trigger}],
                pins=list(pins), parks=list(parks),
                counterfactual_allocation=(
                    "hysteresis inactive: with contests enabled the "
                    "top remainder scores would have challenged the "
                    "incumbents — recorded for the margin's future "
                    "calibration"),
                hysteresis_holds=[r for r in table
                                  if r["outcome"] == "remainder_T1"
                                  and "no vacancy; hysteresis" in
                                  str(r.get("reason", ""))],
                near_miss_dials=[], channel_silence=[],
                envelope_version=envelope_version,
                thresholds_version=thresholds_version)
    return Allocation(filled=tuple(filled), remainder=remainder,
                      table=tuple(table))

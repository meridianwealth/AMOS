"""The matured attribution router — realized outcomes credited back to the
prospecting decisions that caused them. Built now, fed later.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every fabric decision carries its
expected value at decision time (stage 0's refusals guarantee it), and
nothing scores those EVs against what actually happened. What the system
does in its absence: the fabric's priors — the P-R28 seed, the neutral
extractability factors, the crowding exponent — stay grade E forever,
because nothing measures them.

**INPUTS ARE EMPTY UNTIL THE TESTER PRODUCES TELEMETRY** (the pinned build
slot, addendum 163). That is a posture, not a defect: stage 0 wrote
decision-time EVs precisely so this module can score RETROACTIVELY the day
telemetry arrives. Running it on empty inputs returns an empty report that
says why it is empty — never a zero that reads as a measurement.

THE RULES, FROM THE SPEC'S `return_router` NODE (each enforced here)
=====================================================================
* **Maturation = max(triple-penance horizon, family MinTRL forward count).**
  An outcome routed before BOTH dates have passed is refused — crediting
  an immature contribution is exactly the chasing the maturation exists to
  prevent. The two dates are supplied by the caller from the testing
  loop's own records (R-CL-16 owns triple-penance; R-CL-15/18 own MinTRL);
  this module does not recompute them — no fourth copy.
* **Credits are shrunk** toward zero by n/(n+K): one vindicated strategy
  must not flip a patch's standing (the R-CL-18 pattern — re-ruling shrunk
  toward the prior). K a priori below, grade E.
* **Phase-boundary only, anti-chasing:** `route()` ACCUMULATES; only
  `apply_at_boundary()` emits the credit report, and it requires the
  boundary date to be supplied. Mid-phase reads see pending items, never
  applied credits (R-CL-17: re-rulings are logged; R-CL-18: shrunk at the
  boundary).
* ~~**Membership-weighted split (P-R16):** a strategy whose instrument
  belongs to several patches credits each by the supplied membership
  weight; weights must sum to 1 — double credit is refused, not averaged
  away.~~ *(struck 2026-12-18, CL-1458: S3-3, RULED by Hussain 2026-12-11,
  research/R-FABRIC-CONTRACT-2026-12-10.md section 5.6, withdrew C-L6's
  sum-to-1.)* **Two records, no split (S3-3):** the stock's own matured
  performance is the stock's record (`maturation_legs.stock_credits`);
  THIS module keeps the group's record. A strategy in several groups gives
  each group its WHOLE contribution. A membership value is C-L10's k/(k+2)
  STRENGTH in [0, 1], carried on the group's member list and never
  multiplied into the credit.
* **The join is by strategy id** through the fabric ledger's hand_off LOOK
  rows (Q4's ruling made the id mandatory there for exactly this join).

DETERMINISM: no clock; every date is supplied.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping, Sequence, Tuple

from adaptive_apex.prospecting.fabric_ledger import FabricEntry, FabricEvent

#: Credit shrinkage strength — a priori, grade E: a patch needs ~4 matured
#: outcomes before its realized record outweighs the zero prior.
ROUTER_K = 4.0


class RouterMisuse(Exception):
    pass


@dataclass(frozen=True)
class MaturedOutcome:
    """One strategy's matured, shortfall-adjusted live contribution —
    produced by the testing loop, consumed here."""
    strategy_id: str
    contribution: float
    matured_on: str
    #: Both maturation legs, from the testing loop's own records.
    triple_penance_horizon_end: str
    min_trl_forward_end: str
    #: patch_id -> membership STRENGTH in [0, 1] (C-L10's k/(k+2)); no sum
    #: is required (S3-3 withdrew C-L6's sum-to-1, CL-1458).
    membership: Mapping[str, float] = field(default_factory=dict)
    #: F283 / CL-1651 (R-CL1651-1 RULED, addendum 2037): a D1 outcome is a
    #: RE-STATED snapshot of the strategy's credit, superseding its earlier
    #: one, opened at `opens_on` (two calendar months after its first paper
    #: period). Its guard is the opening date, not the two legs, which D1
    #: does not use.
    restated: bool = False
    opens_on: str = ""

    def __post_init__(self):
        if not self.membership:
            raise RouterMisuse(
                f"{self.strategy_id}: no membership — an outcome that names "
                "no patch cannot credit one")
        for patch, s in self.membership.items():
            if not (isinstance(s, (int, float)) and math.isfinite(s)
                    and 0.0 <= s <= 1.0):
                raise RouterMisuse(
                    f"{self.strategy_id}: membership strength {s!r} for "
                    f"{patch} is not a finite value in [0, 1] (C-L10's "
                    "k/(k+2); S3-3)")
        if self.restated:
            if not (self.opens_on or "").strip():
                raise RouterMisuse(
                    f"{self.strategy_id}: a re-stated (D1) outcome names no "
                    "opening date — its guard would refuse nothing")
            if self.matured_on < self.opens_on:
                raise RouterMisuse(
                    f"{self.strategy_id}: credited on {self.matured_on}, before "
                    f"it opens on {self.opens_on} (two calendar months of paper, "
                    "addendum 2037) — crediting it early is the chasing the "
                    "cap exists to prevent")
            return
        required = max(self.triple_penance_horizon_end,
                       self.min_trl_forward_end)
        if self.matured_on < required:
            raise RouterMisuse(
                f"{self.strategy_id}: matured_on {self.matured_on} precedes "
                f"max(triple-penance end, MinTRL forward end) = {required} — "
                "crediting an immature contribution is the chasing the "
                "maturation rule exists to prevent")


@dataclass(frozen=True)
class PatchCredit:
    patch_id: str
    raw: float
    shrunk: float
    n_outcomes: int
    basis: str
    #: The group's members this boundary, in routing order: each one's
    #: strategy_id, its WHOLE contribution and its membership strength.
    members: Tuple[Mapping, ...] = ()
    #: CL-1651: True when every member is a re-stated (D1) snapshot, so the
    #: row supersedes the group's earlier rows; a reader that SUMS rows
    #: across boundaries double counts.
    restated: bool = False


class ReturnRouter:
    """Accumulates matured outcomes; applies them only at a phase boundary."""

    def __init__(self):
        self._pending: list = []

    def route(self, outcome: MaturedOutcome,
              ledger_entries: Sequence[FabricEntry]) -> None:
        """Queue one matured outcome. The strategy must join to a hand_off
        LOOK in the ledger — an outcome the fabric never handed off is not
        the fabric's to credit or debit."""
        handoffs = [e for e in ledger_entries
                    if e.event is FabricEvent.LOOK and e.stage == "hand_off"
                    and e.strategy_id == outcome.strategy_id]
        if not handoffs:
            raise RouterMisuse(
                f"{outcome.strategy_id}: no hand_off LOOK in the fabric "
                "ledger — the fabric did not surface this strategy, so its "
                "outcome routes to no fabric decision (the Q4 join, empty)")
        self._pending.append(outcome)

    def pending(self) -> Tuple[MaturedOutcome, ...]:
        return tuple(self._pending)

    def apply_at_boundary(self, *, boundary_on: str
                          ) -> Mapping[str, PatchCredit]:
        """The phase-boundary application. Empty pending returns an empty
        report WITH its reason — never a zero that reads as measured."""
        if not (boundary_on or "").strip():
            raise RouterMisuse("boundary_on is required — credits apply at "
                               "a NAMED boundary, never continuously")
        for o in self._pending:
            if o.matured_on > boundary_on:
                raise RouterMisuse(
                    f"{o.strategy_id}: matured_on {o.matured_on} is after "
                    f"the boundary {boundary_on} — it belongs to the next "
                    "boundary, not this one")
        # S3-3 (CL-1458): each group gets each member's WHOLE contribution;
        # the strength rides on the member list, never on the credit.
        members: dict = {}
        for o in self._pending:
            for patch, strength in o.membership.items():
                m = {"strategy_id": o.strategy_id,
                     "contribution": o.contribution, "strength": strength}
                if o.restated:
                    m["restated"] = True
                members.setdefault(patch, []).append(m)
        report = {}
        for patch, ms in sorted(members.items()):
            n = len(ms)
            raw = sum(m["contribution"] for m in ms)
            shrink = n / (n + ROUTER_K)
            restated = all(m.get("restated") for m in ms)
            report[patch] = PatchCredit(
                patch_id=patch, raw=raw, shrunk=raw * shrink, n_outcomes=n,
                basis=(f"{n} matured outcome(s), shrunk by n/(n+{ROUTER_K}) "
                       f"= {shrink:.2f} toward the zero prior (R-CL-18 "
                       "pattern, a priori K, grade E); the group's record, "
                       "each member's whole contribution, no split (S3-3, "
                       "Hussain 2026-12-11); applied at boundary "
                       + boundary_on
                       + ("; RE-STATED (D1, addendum 2037): this row "
                          "SUPERSEDES the group's earlier rows, never add "
                          "it to them" if restated else "")),
                members=tuple(ms), restated=restated)
        self._pending.clear()
        return report


# ---------------------------------------------------------------------------
# P-R39 / P-R40 — the two learning loops (spec amendment 2026-09-03).
# ---------------------------------------------------------------------------

#: EB shrinkage prior for bucket vindication — Beta(1,1), a priori: no
#: bucket claims a rate before an outcome arrives. Grade E.
_VIND_PRIOR = (1.0, 1.0)

#: P-R40's one-step move size and shrink toward initial (M-R3 pattern) —
#: a priori, grade E, boundary-re-rulable.
_WEIGHT_STEP = 0.1
_SHRINK_TO_INITIAL = 0.25


def bucket_vindication(gate_outcomes, *, boundary_on: str) -> Mapping:
    """P-R39: per bucket, multis that passed the simplicity gate over
    multi attempts — hierarchical EB shrinkage via the Beta(1,1) prior.
    Consumes ONLY outcomes whose producing batch has closed
    (`batch_closed` true) — the fabric never reads current held-out
    results; open-batch outcomes are refused loudly, not skipped."""
    rates: dict = {}
    for o in gate_outcomes:
        if not o.get("batch_closed"):
            raise RouterMisuse(
                f"{o.get('strategy_id')}: simplicity-gate outcome from an "
                "OPEN batch — P-R39's timing clause forbids the fabric "
                "reading current held-out results")
        if o.get("matured_on", "") > boundary_on:
            raise RouterMisuse(
                f"{o.get('strategy_id')}: matures after this boundary")
        a, b = rates.get(o["bucket_id"], _VIND_PRIOR)
        rates[o["bucket_id"]] = (a + (1 if o["admitted"] else 0),
                                 b + (0 if o["admitted"] else 1))
    return {bucket: {"rate": a / (a + b), "n": int(a + b - 2),
                     "basis": (f"P-R39 at boundary {boundary_on}: "
                               f"Beta{_VIND_PRIOR} prior + closed-batch "
                               "outcomes; P-R33 parameters re-ruled at "
                               "boundaries only")}
            for bucket, (a, b) in sorted(rates.items())}


def passing_vindication_step(*, current_weight: float,
                             initial_weight: float,
                             row_class_yield: float,
                             shadow_yield: float,
                             phases_below_shadow: int) -> Mapping:
    """P-R40: one step per phase at boundaries, shrunk toward initial
    (M-R3). Above the shadow counterfactual -> one step up; below -> one
    step down; two consecutive phases below -> the row class also drops
    one attention level (reported; the allocator applies it)."""
    direction = 1.0 if row_class_yield > shadow_yield else -1.0
    stepped = current_weight + direction * _WEIGHT_STEP
    new_weight = (stepped
                  + _SHRINK_TO_INITIAL * (initial_weight - stepped))
    return {
        "weight": new_weight,
        "drop_attention_level": phases_below_shadow >= 2,
        "basis": (f"P-R40: yield {row_class_yield:.4f} vs shadow "
                  f"{shadow_yield:.4f} -> one step {direction:+.0f} x "
                  f"{_WEIGHT_STEP}, shrunk {_SHRINK_TO_INITIAL} toward "
                  f"initial {initial_weight} (M-R3 pattern); "
                  f"{phases_below_shadow} phase(s) below the shadow "
                  "slice"),
    }

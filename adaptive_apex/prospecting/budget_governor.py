"""The budget-vector governor — bandits-with-knapsacks, fail-closed.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The fabric spends seven budget
types and nothing enforces Hussain's outer envelope: a runaway loop could
spend without limit and no code would refuse it. What the system does in its
absence: stage 1 ran cache-only precisely BECAUSE no governor existed to
authorise a costed act — the absence was worked around, not closed.

DESIGN, WITH BASES (R1)
========================
* **Outer envelope is the operator's logged input and the governor may NEVER
  raise it** (P-R4, grade A: bandits-with-knapsacks for multi-resource
  limits; the outer/inner split makes a runaway impossible by construction).
  The operative envelope is `data/prospecting/envelope_phase1.json`; a
  ceiling of null means METERED, UNBOUND this phase — Hussain, 2026-09-02.
* **Breach halts new looks, fail-closed** (spec `outer_envelope`, verbatim).
  The refusal names the budget type and the arithmetic.
* **Reserve price = dual price** (P-R11, derived from data: the design Monte
  Carlo showed 57% of unguarded deep looks landing on barren patches; a
  fixed reserve cut looks 39% for 7% fewer finds). A look proceeds only if
  expected gain per unit cost exceeds the current dual price for every
  budget type it spends.
* **Dual updates are smoothed and rate-limited** (P-R18, grade A: BwK dual
  dynamics oscillate; smoothing is the standard remedy). Step size is
  research-lane: changing it mid-phase is a re-ruling, and the constants
  say so beside their values.
* **Spend is computed from the fabric ledger's cost vectors, never tracked
  in a second store** — the ledger is the single source (R-002's lesson).
* **Pilot capital carries R-CL-21's futures condition**: the in-force text
  conditions futures on contract-level confirmation by the appointed Sharia
  authority before real money. Spot/cash pilot spend binds at the logged
  £1,000; a futures commitment without an authority confirmation reference
  is refused regardless of remaining budget. (Reconciliation recorded in
  envelope_draft_2026-09-01.md, 2026-09-02.)

DETERMINISM: no clock. Phase progress (`phase_elapsed` in [0,1]) is supplied
by the caller; dual prices update only when asked, by supplied observations.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Tuple

from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES, FabricLedger, metered

ENVELOPE_VERSION = 1

#: Dual-price update constants — RESEARCH LANE (P-R18): a mid-phase change
#: is a phase re-ruling, countable under R-CL-17. Chosen a priori.
DUAL_STEP = 0.25        #: smoothing weight toward the raw utilisation signal
DUAL_MAX_MOVE = 0.5     #: hard cap on one update's absolute price move

#: The evidence-density floor (spec node `evidence_density_floor`,
#: operator-ratified 2026-09-02): provisional 30 looks per active patch per
#: evaluation window, grade E, from the bucket Monte Carlo's scale (seed 99).
GRID_FLOOR_LOOKS_PER_PATCH = 30.0


def line_period(line: "BudgetLine") -> str:
    """'day' for a line whose unit is per day (the envelope's
    `eodhd_api_calls_per_day`): its quota RENEWS each day. 'phase' for every
    other line (F245 / CL-1142, CL-1424)."""
    return "day" if str(line.unit).endswith("_per_day") else "phase"


class GovernorMisuse(Exception):
    """The governor was asked to do something the envelope forbids."""


class EnvelopeBreach(GovernorMisuse):
    """Fail-closed: the look would cross Hussain's outer envelope."""



def _add(total: Optional[float], v: Optional[float]) -> Optional[float]:
    """F326 / CL-1406: once a type is UNMETERED anywhere it stays None."""
    if total is None or v is None:
        return None
    return total + float(v)

@dataclass(frozen=True)
class BudgetLine:
    ceiling: Optional[float]
    unit: str
    basis: str
    futures_require_authority_confirmation: bool = False


@dataclass
class Envelope:
    phase: str
    logged_on: str
    lines: Mapping[str, BudgetLine]

    @classmethod
    def load(cls, path) -> "Envelope":
        p = Path(path)
        if not p.exists():
            raise GovernorMisuse(
                f"{p}: no envelope on disk. The governor does not start "
                "without the operator's logged values — blank = HALT "
                "(Q1, addendum 163)."
            )
        payload = json.loads(p.read_text(encoding="utf-8"))
        if payload.get("envelope_version") != ENVELOPE_VERSION:
            raise GovernorMisuse(
                f"{p}: envelope_version {payload.get('envelope_version')!r}, "
                f"this reader handles {ENVELOPE_VERSION}"
            )
        budgets = payload.get("budgets", {})
        missing = set(BUDGET_TYPES) - set(budgets)
        if missing:
            raise GovernorMisuse(
                f"{p}: budget types missing from the envelope: {sorted(missing)}. "
                "A type not in the envelope is a blank bracket — HALT."
            )
        lines = {
            k: BudgetLine(
                ceiling=v.get("ceiling"),
                unit=v.get("unit", ""),
                basis=v.get("basis", ""),
                futures_require_authority_confirmation=bool(
                    v.get("futures_require_authority_confirmation", False)),
            ) for k, v in budgets.items()
        }
        for k, line in lines.items():
            if not line.basis.strip():
                raise GovernorMisuse(f"{p}: budget {k!r} has no basis (R1)")
        return cls(phase=payload.get("phase", ""),
                   logged_on=payload.get("logged_on", ""), lines=lines)


class BudgetGovernor:
    def __init__(self, envelope: Envelope):
        self.envelope = envelope
        #: Dual (shadow) prices per budget type, all starting at zero: with
        #: nothing binding, the reserve is zero and looks are gated by their
        #: own expected gain — "when finds bind it falls toward zero" (spec).
        self.dual_prices = {k: 0.0 for k in BUDGET_TYPES}
        #: Why each price is what it is; filled by `for_tick` (CL-1142).
        self.dual_basis: dict = {}

    # -- spend: read from the single source ------------------------------

    @staticmethod
    def spend_from_ledger(ledger_path) -> Mapping[str, Optional[float]]:
        """Lifetime spend per type. F326 / CL-1406: a type any row carries
        UNMETERED (None, or listed in `fabric_ledger.UNMETERED_TYPES`) reads
        None, never the sum of the rows that did meter it: a partial sum is a
        value the declared gap does not license (R4 clause c)."""
        totals = {k: 0.0 for k in BUDGET_TYPES}
        for e in FabricLedger.read_all(ledger_path):
            cv = metered(e.cost_vector)
            if cv:
                for k, v in cv.items():
                    totals[k] = _add(totals[k], v)
        return totals

    # -- the two gates every look passes ---------------------------------

    def authorise_look(self, *, cost_vector: Mapping[str, float],
                       expected_gain: float,
                       spend_so_far: Mapping[str, float]
                       ) -> Tuple[bool, str]:
        """Fail-closed envelope check, then the reserve-price check.
        Returns (authorised, reason) — refusal is a routing event for the
        allocator, so this returns rather than raises for the reserve; only
        an envelope BREACH raises, because breach halts ALL new looks."""
        for k, cost in cost_vector.items():
            line = self.envelope.lines[k]
            if line.ceiling is None:
                continue
            # F326 / CL-1406: a ceilinged line cannot know its room from an
            # UNMETERED cost or an UNMEASURED spend; fail-closed (P-R4).
            if cost is None or (cost > 0 and spend_so_far.get(k, 0.0) is None):
                raise EnvelopeBreach(
                    f"{k}: cost {'UNMETERED' if cost is None else cost} "
                    f"against spend {spend_so_far.get(k, 0.0)!r} "
                    "(None = UNMETERED) under ceiling "
                    f"{line.ceiling} {line.unit}: the room cannot be known. "
                    "Fail-closed (P-R4; R4 clause c, an unmetered cost is "
                    "not a zero).")
            if cost > 0:
                if spend_so_far.get(k, 0.0) + cost > line.ceiling:
                    raise EnvelopeBreach(
                        f"{k}: {spend_so_far.get(k, 0.0)} spent + {cost} "
                        f"asked > ceiling {line.ceiling} {line.unit}. "
                        "Fail-closed: new looks halt and this is reported "
                        "(P-R4). The governor cannot raise its own allowance."
                    )
        for k, cost in cost_vector.items():
            if cost is not None and cost > 0 and self.dual_prices[k] > 0:
                if expected_gain / cost <= self.dual_prices[k]:
                    return (False,
                            f"reserve: expected gain {expected_gain} per "
                            f"unit {k} cost {cost} does not clear the dual "
                            f"price {self.dual_prices[k]:.4f} (P-R11) — "
                            "the look is banked, not spent")
        return (True, "authorised")

    def authorise_pilot_commitment(self, *, amount_gbp: float,
                                   instrument_type: str,
                                   spend_so_far: Mapping[str, float],
                                   authority_confirmation_ref: Optional[str] = None
                                   ) -> Tuple[bool, str]:
        """Pilot capital is its own gate: the R-CL-21 futures condition rides
        here, ahead of any budget arithmetic."""
        line = self.envelope.lines["pilot_capital"]
        if (instrument_type == "futures"
                and line.futures_require_authority_confirmation
                and not (authority_confirmation_ref or "").strip()):
            return (False,
                    "R-CL-21: a futures contract needs contract-level "
                    "confirmation by the appointed Sharia authority before "
                    "real money; no confirmation reference was supplied. "
                    "Refused regardless of remaining budget.")
        if line.ceiling is not None:
            spent = spend_so_far.get("pilot_capital", 0.0)
            if spent + amount_gbp > line.ceiling:
                raise EnvelopeBreach(
                    f"pilot_capital: {spent} committed + {amount_gbp} asked "
                    f"> ceiling {line.ceiling} {line.unit} (fail-closed)")
        return (True, "authorised")

    # -- the evidence-density floor (grid expansion gate) -----------------

    def authorise_grid_expansion(self, *, active_patches: int,
                                 looks_in_window: float) -> Tuple[bool, str]:
        """The spec's `evidence_density_floor` node (added 2026-09-02,
        operator-ratified): the active grid may expand only while trailing
        looks-per-active-patch clears the floor. Governor-side and
        fail-closed like every envelope line; a refused expansion is the
        CALLER'S to queue on the frontier — refusal is a routing event."""
        if active_patches < 1:
            raise GovernorMisuse(
                f"active_patches {active_patches}: an empty grid has no "
                "density — seed it before asking to expand it")
        density = looks_in_window / active_patches
        if density < GRID_FLOOR_LOOKS_PER_PATCH:
            return (False,
                    f"evidence density {density:.1f} looks/active patch < "
                    f"floor {GRID_FLOOR_LOOKS_PER_PATCH} (provisional, grade "
                    "E, bucket MC seed 99: false-discovery share doubled as "
                    "looks-per-patch halved). Expansion refused and queued "
                    "on the frontier; re-ruled from measurement at the "
                    "first boundary after tier-3 begins.")
        return (True, f"density {density:.1f} clears the floor "
                      f"{GRID_FLOOR_LOOKS_PER_PATCH}")

    # -- spend and prices by the line's PERIOD (F245 / CL-1142, CL-1424) ---

    @staticmethod
    def spend_by_period(envelope: "Envelope", ledger_path, on: str
                        ) -> Mapping[str, float]:
        """`spend_so_far` as each line's ceiling means it (CL-1424): a
        per-day line (unit ending `_per_day`) reads the spend ledgered for
        day `on` (`occurred_at`, as the acquisition lane always has); every
        other line reads the lifetime sum, exactly as `spend_from_ledger`.
        Before this, the allocator and pre-screener were handed the lifetime
        sum for every line, a per-day quota included."""
        life = {k: 0.0 for k in BUDGET_TYPES}
        today = {k: 0.0 for k in BUDGET_TYPES}
        for e in FabricLedger.read_all(ledger_path):
            cv = metered(e.cost_vector)
            if cv:
                same_day = str(e.occurred_at or "")[:10] == on
                for k, v in cv.items():
                    life[k] = _add(life[k], v)
                    if same_day:
                        today[k] = _add(today[k], v)
        return {k: (today[k] if line_period(envelope.lines[k]) == "day" else life[k])
                for k in BUDGET_TYPES}

    @classmethod
    def for_tick(cls, envelope: "Envelope", ledger_path, on: str
                 ) -> "BudgetGovernor":
        """A governor whose dual prices are REPLAYED from the fabric ledger
        for tick date `on` (F245 / CL-1142, R-CL1142-1 O7r, PROVISIONAL;
        research/R-CL1142-1-dual-price-four-steps.md, gate
        scripts/mc_cl1142_dual_price.py GREEN). Pure function of the ledger
        and `on`: every governor a tick builds reads the same prices, and no
        second store holds them. `dual_basis` says why each price is what it is.

        * unbound line (ceiling null): 0, as before.
        * per-day line: 0 BY CONSTRUCTION. Its quota renews at the reset and
          unused quota is lost, so a price carried across days can only bank
          looks while today's room remains (measured: about 13% fewer calls
          served in sustained-pressure worlds); within the day the ceiling's
          cut is the allocation. A price here would be a RANKING device,
          which needs unequal measured gains (acquisition gain is UNMEASURED).
        * phase line: the shipped P-R18 rule (`update_dual_price`, unchanged
          constants) replayed once per completed calendar day of `on`'s
          phase, strictly before `on`, fed by the phase's cumulative spend
          (accumulated in day order). Horizon = `phase_calendar`'s calendar
          quarter, an UNRULED a-priori basis: PROVISIONAL R-CL1142-1.
        """
        import datetime as _dt
        from adaptive_apex.prospecting.phase_calendar import (
            phase_of, phase_started_on)
        gov = cls(envelope)
        gov.dual_basis = {}
        q0 = _dt.date.fromisoformat(phase_started_on(on))
        y, m = q0.year + (q0.month + 2) // 12, (q0.month + 2) % 12 + 1
        q_days = (_dt.date(y, m, 1) - q0).days
        day = _dt.date.fromisoformat(on)
        phase_lines = [k for k, ln in envelope.lines.items()
                       if ln.ceiling is not None and line_period(ln) == "phase"]
        by_day = {k: {} for k in phase_lines}
        unmetered: dict = {}
        if phase_lines:
            for e in FabricLedger.read_all(ledger_path):
                cv = metered(e.cost_vector)
                if not cv:
                    continue
                d = str(e.occurred_at or "")[:10]
                if not (q0.isoformat() <= d < on):
                    continue
                for k in phase_lines:
                    if k in cv and cv[k] is None:
                        # F326 / CL-1406: never priced as a zero.
                        unmetered[k] = unmetered.get(k, 0) + 1
                        continue
                    v = float(cv.get(k, 0.0) or 0.0)
                    if v:
                        by_day[k][d] = by_day[k].get(d, 0.0) + v
        for k, line in envelope.lines.items():
            if line.ceiling is None:
                gov.dual_basis[k] = "unbound (ceiling null): no shadow price"
                continue
            if line_period(line) == "day":
                gov.dual_basis[k] = (
                    f"renewing per-day line: price 0 by construction "
                    f"(R-CL1142-1 O7r; unused quota is lost at the reset)")
                continue
            cum, n = 0.0, (day - q0).days
            for j in range(n):
                d = (q0 + _dt.timedelta(days=j)).isoformat()
                cum += by_day[k].get(d, 0.0)
                gov.update_dual_price(k, spend=cum, phase_elapsed=(j + 1) / q_days)
            gov.dual_basis[k] = (
                f"phase line: shipped P-R18 rule replayed over {n} completed "
                f"day(s) of {phase_of(on)}, phase spend {cum:g} of ceiling "
                f"{line.ceiling:g} (horizon = calendar quarter, PROVISIONAL "
                f"R-CL1142-1)"
                + (f"; {unmetered[k]} UNMETERED contribution(s) not priced, "
                   "so the price is a LOWER bound (F326 / CL-1406)"
                   if unmetered.get(k) else ""))
        return gov

    # -- dual-price dynamics ---------------------------------------------

    def update_dual_price(self, budget_type: str, *, spend: float,
                          phase_elapsed: float) -> float:
        """Anytime-average-cost signal: utilisation of the phase-prorated
        ceiling. Smoothed (DUAL_STEP) and rate-limited (DUAL_MAX_MOVE) per
        P-R18. Unbound budgets keep price zero — with no scarcity there is
        no shadow price.

        *F245 / CL-1142 (2026-12-11):* production reads prices through
        `for_tick`, which calls this only for PHASE lines with the phase's
        spend. Do not wire this to a per-day line or feed it lifetime spend
        over a quarter: on the live record the first shows a price on no day
        whatever the pressure (realised spend never passes the ceiling that
        truncates it), and the second priced the per-day line on 72 of 102
        days at 2.4% use (research/R-CL1142-1-dual-price-four-steps.md §1)."""
        if not (0.0 < phase_elapsed <= 1.0):
            raise GovernorMisuse(
                f"phase_elapsed {phase_elapsed} outside (0, 1] — supplied, "
                "never derived from a clock")
        line = self.envelope.lines[budget_type]
        if line.ceiling is None:
            self.dual_prices[budget_type] = 0.0
            return 0.0
        allowed_so_far = line.ceiling * phase_elapsed
        utilisation = spend / allowed_so_far if allowed_so_far > 0 else 0.0
        raw = max(0.0, utilisation - 1.0)
        current = self.dual_prices[budget_type]
        target = (1 - DUAL_STEP) * current + DUAL_STEP * raw
        move = max(-DUAL_MAX_MOVE, min(DUAL_MAX_MOVE, target - current))
        self.dual_prices[budget_type] = max(0.0, current + move)
        return self.dual_prices[budget_type]

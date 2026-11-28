"""§18's pre-registration record — the instrument for a rule the estate already has.

**THE GAP.** ARCH-06 §18 [AMENDED v1.1] requires four mandatory fields —
`effective_n_planned`, `detection_power`, `k_eff_at_registration`,
`deflated_threshold` — and states: *"A hypothesis is not registered until all
four are populated."* Measured 2026-08-19: **all four had ZERO occurrences in
code.** The estate held the rule and not the instrument.

THIS REGISTRY RECORDS. IT DOES NOT REFUSE.
--------------------------------------------
A gate refuses; a record records. They are separate mechanisms and neither
substitutes for the other. §18's power gate — *"Where detection_power is below
0.80 the hypothesis may be registered only as exploratory"* — is ruled and is
its own act. **Nothing here blocks a run.** What it does is make the four
fields, and the reason each is or is not populated, impossible to omit
silently.

No deflation function is built. `kill_criteria.KC4_MISSING` refuses to deflate
and says why — Bonferroni, a deflated Sharpe and a raised KC1 multiple *"give
different verdicts on the same margin"* — and no method is pre-registered.
~~**KC1 is NOT deflated**: it stays a risk gate, with a deflated Sharpe ruled
in as the significance test alongside it.~~ **STRUCK 2026-08-20 — THIS
SENTENCE ASSERTED A RULING THAT DID NOT EXIST.** Searched that day across the
ruling register, `MILESTONE_LEDGER.md` and the whole tree: no ruling for a
deflated Sharpe, or for any deflation method, was ever recorded. The ledger
says the opposite in terms — *"No deflation formula is pre-registered
anywhere"* (addendum at `MILESTONE_LEDGER.md:9152`).

**It was right about the SHAPE and wrong about the METHOD, and unrecorded in
either case** — which is the more instructive half. A governance module
carrying an unrecorded ruling reads as authority to everything downstream,
and this one sat directly above the count KC4 consumes.

**Now true, and now RECORDED: R-KILL-3** (Hussain, 2026-08-20) rules that KC1
is not deflated and stays a risk gate, with **Hansen's SPA** — not a deflated
Sharpe — running alongside it as the significance test (R-KILL-1). No metric
bridge is built here, and under R-KILL-3 none is needed: the bridge was
unbuildable because return-per-maxDD is a path functional with no stable
sampling distribution, which is a property of the metric rather than a gap in
the tooling.

THE R-002 ANSWER: `MULTIPLE_COMPARISONS_LEDGER` ALREADY IS THIS COUNT
-----------------------------------------------------------------------
`strategy_testing/kill_criteria.py:111` holds §7's ledger — four prose strings,
with `comparisons_count(True) == 5`. **A registry that left it standing as a
second count would create the defect it exists to close.**

So this module **CONSULTS it and never copies it**: `_LEDGER_PRIORS` below is
`MULTIPLE_COMPARISONS_LEDGER` imported, and the prose lives in exactly one
place. What this module adds is the GRAIN the ledger cannot express.

**THE TWO ARE AT DIFFERENT GRAINS, AND THEY DISAGREE.** The ledger counts
CANDIDATES — one row per idea. §18's `k_eff_at_registration` counts
EVALUATIONS, nominally: S023's 45-point sizing sweep is **45**, not 1, per
FIX4's own fallback, *"conservative, and wrong in the safe direction"*.

**THE DISCREPANCY IS RECORDED HERE AND DELIBERATELY NOT FIXED.**
`tests/test_kill_criteria_kc4_kc5.py` pins `comparisons_count(True) == 5` —
*"four priors plus S023 as the fifth."* Under nominal counting that figure is
wrong. **Re-scoping it inside the act that mechanises the count is R3's shape**
— changing a check in the act whose build reddens it — and this estate has
ruled against that twice. The pin stands; the re-scoping is a separate act.
Until it happens, `comparisons_count()` is authoritative for KC4's candidate
count and this registry is authoritative for §18's evaluation count, and a
reader must not average them.

**`EvidenceRecorder` cannot hold this**, and not because its `EvidenceType` is
a closed `Literal`: it has **NO READ PATH AT ALL** — `record`,
`record_candidate_decision`, `record_trade_opened`, `record_trade_closed`, and
nothing that reads back. `k_eff_at_registration` is the count of what came
before, so it cannot be computed by a writer that cannot read.

THE TWO NULLS ARE OPPOSITE PROBLEMS
-------------------------------------
Both `deflated_threshold` and `detection_power` are unpopulated today, and
storing them the same way would hide the difference that matters:

  * **`deflated_threshold` is blocked on an UNRULED METHOD.** No formula is
    pre-registered, so no threshold can be computed. That null **BLOCKS a
    claim** — nothing can be declared significant against a bar that does not
    exist. Safe by construction.

  * **`detection_power` is blocked on an UNREGISTERED INPUT.** FIX4 supplies
    the method completely; what is missing is the registered effect size. And
    because nothing classifies exploratory versus confirmatory, **every result
    carries confirmatory weight by omission.** That null **PERMITS a claim.**

`NullKind` is therefore stored on every unpopulated field. A record that
cannot distinguish a blocked claim from a permitted one reproduces the defect
it was built to expose.

THREE STATES, THREE SIGNALS
-----------------------------
Following `parameter_store.ParameterSetMalformed` — *"two different facts that
must not share one signal"* — extended to three:

  * `POPULATED`  — a value was measured and is here.
  * `UNKNOWABLE` — no value can be recovered, and why is stated. **An
    unknowable entry recorded as unknowable is worth more than an absent one**:
    it stops the count reading as smaller than it is.
  * absent       — nobody said. **Refused at construction**, naming the field.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from adaptive_apex.strategy_testing.kill_criteria import (
    MULTIPLE_COMPARISONS_LEDGER,
)

#: §7's ledger, CONSULTED. The prose has exactly one home and this is not it.
_LEDGER_PRIORS = MULTIPLE_COMPARISONS_LEDGER

#: §18's four, by name, so a reader can check the list against the section.
REQUIRED_FIELDS = ("effective_n_planned", "detection_power",
                   "k_eff_at_registration", "deflated_threshold")


class HypothesisMalformed(ValueError):
    """A hypothesis was registered without a field §18 requires.

    Distinct from a field being UNKNOWABLE, deliberately: that is a stated
    finding about the record, this is a producer that said nothing.
    """


class FieldState(str, Enum):
    POPULATED = "POPULATED"
    UNKNOWABLE = "UNKNOWABLE"


class NullKind(str, Enum):
    """Which way an unpopulated field fails. **The distinction is the point.**"""

    #: No method is ruled, so nothing can be computed. Nothing can be claimed
    #: against it either — the null is safe by construction.
    BLOCKS_A_CLAIM = "BLOCKS_A_CLAIM"
    #: The method exists; an input is unregistered. Absent classification,
    #: results carry confirmatory weight BY OMISSION.
    PERMITS_A_CLAIM = "PERMITS_A_CLAIM"


@dataclass(frozen=True)
class Field:
    """One of §18's four, with its state and — where null — its kind."""

    state: FieldState
    value: Optional[float] = None
    #: Required when the field is not populated. Never guessed.
    null_kind: Optional[NullKind] = None
    reason: str = ""

    def __post_init__(self) -> None:
        if self.state is FieldState.POPULATED:
            if self.value is None:
                raise HypothesisMalformed(
                    "a POPULATED field carries no value; populated and "
                    "unknowable are different statements")
            return
        if self.null_kind is None:
            raise HypothesisMalformed(
                "an UNKNOWABLE field must state its NullKind. A null that "
                "blocks a claim and a null that permits one are opposite "
                "problems, and a record that cannot tell them apart "
                "reproduces the defect it exists to expose.")
        if not self.reason.strip():
            raise HypothesisMalformed(
                "an UNKNOWABLE field must say why. 'Unknown' with no ground "
                "is indistinguishable from nobody having looked.")


def populated(value: float) -> Field:
    return Field(state=FieldState.POPULATED, value=float(value))


def unknowable(kind: NullKind, reason: str) -> Field:
    return Field(state=FieldState.UNKNOWABLE, null_kind=kind, reason=reason)


@dataclass(frozen=True)
class Hypothesis:
    """One EVALUATION. **The atom is the evaluation, not the candidate.**

    A 45-point sweep writes 45 rows. Recording one row saying "swept 45"
    stores a summary and loses the ability to reconstruct either the candidate
    count or the cumulative k_eff from the record.
    """

    hypothesis_id: str
    candidate: str
    #: What the row observed. CLOSED TRADES, per the ruling — FIX4's power
    #: table is denominated in trades, and a strategy in the market 10% of the
    #: time should not get credit for the 90% it sat out.
    observations: Field
    effective_n_planned: Field
    detection_power: Field
    k_eff_at_registration: Field
    deflated_threshold: Field
    note: str = ""

    def __post_init__(self) -> None:
        for name in REQUIRED_FIELDS + ("observations",):
            value = getattr(self, name)
            if value is None:
                raise HypothesisMalformed(
                    f"{self.hypothesis_id}: {name} is required and has no "
                    "default. §18: 'A hypothesis is not registered until all "
                    "four are populated' — and a field nobody mentioned is "
                    "not the same as one recorded UNKNOWABLE, which is a "
                    "finding. Absent is silence.")
            if not isinstance(value, Field):
                raise HypothesisMalformed(
                    f"{self.hypothesis_id}: {name} is {value!r}, not a Field. "
                    "A bare number cannot say whether it was measured or "
                    "assumed.")
        if not str(self.hypothesis_id or "").strip():
            raise HypothesisMalformed("a hypothesis with no id cannot be counted")

    @property
    def fully_populated(self) -> bool:
        """§18's own bar: all four populated."""
        return all(getattr(self, n).state is FieldState.POPULATED
                   for n in REQUIRED_FIELDS)


class HypothesisRegistry:
    """The cumulative, never-reset count §18 requires.

    `k_eff_at_registration` is computed from the registry's OWN PRIOR STATE at
    the moment of registration — *"monotonic across the programme, never reset
    between sessions, projects or analysts"* — which is why a writer with no
    read path cannot supply it.
    """

    def __init__(self, entries: Optional[list] = None):
        self._entries: list = list(entries or [])

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def entries(self) -> tuple:
        return tuple(self._entries)

    def k_eff_now(self) -> int:
        """The count a hypothesis registering NEXT would carry.

        NOMINAL, never correlation-deflated: an effective count is a different
        quantity and estimating one here would invent a statistic.
        """
        return len(self._entries)

    def register(self, hypothesis: Hypothesis) -> Hypothesis:
        """Record one evaluation, stamping `k_eff_at_registration` from state.

        The caller does NOT supply the count — it is read off the registry, so
        it cannot disagree with what is actually recorded.
        """
        stamped = Hypothesis(
            hypothesis_id=hypothesis.hypothesis_id,
            candidate=hypothesis.candidate,
            observations=hypothesis.observations,
            effective_n_planned=hypothesis.effective_n_planned,
            detection_power=hypothesis.detection_power,
            k_eff_at_registration=populated(self.k_eff_now()),
            deflated_threshold=hypothesis.deflated_threshold,
            note=hypothesis.note,
        )
        self._entries.append(stamped)
        return stamped

    def candidates(self) -> tuple:
        """Distinct candidates — the ledger's grain, DERIVED from the atom."""
        seen = []
        for entry in self._entries:
            if entry.candidate not in seen:
                seen.append(entry.candidate)
        return tuple(seen)


# ─────────────────────────────── the backfill
#
# **NOT EMPTY, DELIBERATELY.** An unknowable entry recorded as unknowable is
# worth more than an absent one: it stops the count reading as smaller than it
# is. Every classification below was verified against a primary source before
# being written, and the source is named on each.

_UNRULED_METHOD = unknowable(
    NullKind.BLOCKS_A_CLAIM,
    "no deflation method is pre-registered (kill_criteria.KC4_MISSING); with "
    "no formula there is no threshold, so nothing can be claimed significant "
    "against it")

_UNREGISTERED_EFFECT_SIZE = unknowable(
    NullKind.PERMITS_A_CLAIM,
    "FIX4 supplies the method in full; the registered effect size is missing. "
    "Nothing classifies exploratory versus confirmatory, so results carry "
    "confirmatory weight BY OMISSION")


def _prior(hypothesis_id: str, candidate: str, observations: Field,
           note: str) -> Hypothesis:
    return Hypothesis(
        hypothesis_id=hypothesis_id,
        candidate=candidate,
        observations=observations,
        effective_n_planned=unknowable(
            NullKind.PERMITS_A_CLAIM,
            "pre-discipline: no plan was recorded before the run, so no "
            "planned N exists to compare the achieved one against"),
        detection_power=_UNREGISTERED_EFFECT_SIZE,
        k_eff_at_registration=populated(0.0),   # restamped on registration
        deflated_threshold=_UNRULED_METHOD,
        note=note,
    )


def opening_registry() -> HypothesisRegistry:
    """The registry as it opens — the priors this estate can account for.

    **WHAT IS RECONSTRUCTABLE, AND WHAT IS NOT** — measured, not assumed:

      * `SMA-50 on BTC` — RECONSTRUCTABLE at 1. STRATEGY_HISTORY.md §2/§3:
        *"Exactly one parameter (the 50-day lookback), committed at 50.
        Frozen"* and *"It was not derived from data and not swept."* One
        evaluation, on the record.
      * `S023 sizing sweep` — RECONSTRUCTABLE at 45. MILESTONE_LEDGER.md:9907:
        *"all 45 sized points classified from sp500_breadth_daily.csv."*
      * `v1 — trend_breakout` — UNKNOWABLE. Its NULL is sourced (commit
        87724ee: 255 candidate entries, +5.12 bps net), but 255 is an
        OBSERVATION count, not a variant count. The model carries FOUR knobs
        — `min_target_bps`, `min_stop_bps`, `min_adx`, `horizon_days`
        (`trend_breakout_v1.py:179-184`) — and no record states how many were
        swept.
      * `v2 — mean_reversion` — UNKNOWABLE. STRATEGY_HISTORY.md:1498:
        *"nullity remains genuinely UNSOURCED — no commit, no artifact, no
        numbers anywhere"*, standing as pre-discipline history.
      * `v3 — SMA-200 regime allocation` — UNKNOWABLE. §7 names it; no
        parameterisation or sweep count is recorded anywhere searched.

    So the opening state is **two reconstructable and three unknowable**. The
    act commissioning this module said two and FOUR; the fourth could not be
    found — see the act's premise report. `v4` is not an entry at all: §15
    ratified *"v4 consumes no comparison"* (Hussain, 29/07/2026).
    """
    registry = HypothesisRegistry()

    registry.register(_prior(
        "PRIOR-v1-trend-breakout", "v1 — trend_breakout",
        observations=populated(255.0),
        note="null SOURCED at 87724ee (255 entries, +5.12 bps net); variant "
             "count UNKNOWABLE — four knobs, no sweep record"))

    registry.register(_prior(
        "PRIOR-v2-mean-reversion", "v2 — mean_reversion",
        observations=unknowable(
            NullKind.PERMITS_A_CLAIM,
            "no commit, no artifact, no numbers anywhere "
            "(STRATEGY_HISTORY.md:1498)"),
        note="entirely unsourced; pre-discipline history, not struck and not "
             "relied upon"))

    registry.register(_prior(
        "PRIOR-v3-sma200-regime", "v3 — SMA-200 regime allocation",
        observations=unknowable(
            NullKind.PERMITS_A_CLAIM,
            "§7 records the kill; no run artifact or count was found"),
        note="no parameterisation recorded"))

    registry.register(_prior(
        "PRIOR-sma50-btc-diagnostic", "SMA-50 on BTC",
        observations=populated(1.0),
        note="RECONSTRUCTABLE: one parameter, committed at 50, explicitly "
             "not swept (STRATEGY_HISTORY.md §2/§3)"))

    for point in range(1, 46):
        registry.register(_prior(
            f"PRIOR-S023-sizing-{point:02d}", "S023 sizing sweep",
            observations=unknowable(
                NullKind.PERMITS_A_CLAIM,
                "the grid point was classified, not traded; no closed-trade "
                "count exists per point"),
            note="RECONSTRUCTABLE at 45 points (MILESTONE_LEDGER.md:9907). "
                 "One ROW PER EVALUATION, per the grain ruling — a single "
                 "row saying 'swept 45' would lose both the candidate count "
                 "and the cumulative k_eff."))

    return registry

"""The kill switches — graduated by CAUSE, ratified 2026-08-31
(addendum 151).

Three tiers, and the tiering IS the design decision (basis: T-R5's own
Monte Carlo — returns-triggered kills false-fired on 35% of genuine
strategies; Subrahmanyam 1994 (A) on halts amplifying panic; Carver
(B, sells books) shaping the graduated middle without deciding it):

* **Tier 1 — OPERATIONAL, binary, instant.** Parity defect, spec-hash
  mismatch, data-feed loss, netting-violation attempt, venue reject
  storm. These are FAULTS — a machine computing wrongly must stop
  computing, and no statistics apply. Trips the estate's EXISTING
  `data/kill_switch.json` (wired, not duplicated) and halts all new
  orders; filed as a REAL lesson.
* **Tier 2 — RISK, graduated, never binary.** The exposure multiplier
  steps down as book drawdown crosses ½ (→ 0.5×) and ¾ (→ 0.25×) of
  the R-CL-16 ruled stop-out, reaching 0 AT the limit — Grossman–Zhou
  made discrete, on the ruled number, no new threshold. An ES-budget
  breach halves the budget. Returns pain de-risks; it never flips a
  switch.
* **Tier 3 — BOOK CIRCUIT BREAKER, human re-entry.** A one-day book
  loss beyond 5× target daily vol (chosen a priori and stated blunt:
  a five-sigma day is outside anything the sizing model claims to
  know) halts NEW orders pending operator review — the single place a
  human re-enters, and it fails closed until the review is recorded.

Every trip writes the telemetry verdict ledger via the caller with the
channel, the evidence and the thresholds in force — auditable per
correction 2.

*Dated note, 2026-10-12 (F02, CL-172 and CL-65 decision 1; ruled by Hussain
2026-10-09, ledger addendum 665):* Tier 2's limit is NO LONGER "the R-CL-16
ruled stop-out". ~~steps down as book drawdown crosses ½ (→ 0.5×) and ¾
(→ 0.25×) of the R-CL-16 ruled stop-out~~ — the per-strategy half and quarter
rungs are RETIRED (*"yes"*), and the rungs now step against the BOOK's loss
limit L from the venue's high point, read from `config/capital_framework.yaml`
by `testing/capital_framework.book_tier`, which calls `evaluate_risk_tier`
below with `ruled_dd_limit=L`. Tier 3's target daily vol is likewise the
framework's L / 2.165 / sqrt(252) (`book_circuit_breaker`), not a free input.
The functions here are unchanged arithmetic; what changed is which limit a
live caller passes. R-CL-16's stop-out retires a STRATEGY at the forward stage
(`testing/forward_judge.py`, frozen at creation) and is not a de-risking rung.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from typing import Optional, Sequence

REPO = pathlib.Path(__file__).resolve().parents[2]
KILL_SWITCH = REPO / "data" / "kill_switch.json"

OPERATIONAL_FAULTS = ("parity_defect", "spec_hash_mismatch",
                      "data_feed_loss", "netting_violation",
                      "venue_reject_storm")
CIRCUIT_SIGMA = 5.0     # a priori; a 5-sigma day is outside the model


class SwitchMisuse(Exception):
    pass


@dataclass(frozen=True)
class SwitchState:
    tier: int
    action: str           # halt_all | derisk | halt_new | none
    multiplier: float     # exposure multiplier after this evaluation
    channel: str
    reason: str


def trip_operational(fault: str, *, detail: str,
                     kill_switch_path=None) -> SwitchState:
    """Tier 1: a named fault flips the estate's kill switch — binary,
    because a fault is not a distribution."""
    if fault not in OPERATIONAL_FAULTS:
        raise SwitchMisuse(
            f"{fault!r} is not an operational fault "
            f"{OPERATIONAL_FAULTS}. Performance pain is Tier 2's "
            "graduated business — a returns-shaped binary kill is the "
            "exact failure T-R5's Monte Carlo measured.")
    p = pathlib.Path(kill_switch_path or KILL_SWITCH)
    p.parent.mkdir(parents=True, exist_ok=True)
    # F98 / CL-336: published whole; a rename a reader blocks past the retry
    # budget falls back to the in-place write (R-F98-2) — an unset switch is
    # worse than one written in place.
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps({"enabled": False, "tripped_by": fault,
                                  "detail": detail[:300]}, indent=1),
                   encoding="utf-8", if_refused="in_place")
    return SwitchState(1, "halt_all", 0.0, fault,
                       f"operational fault: {detail[:160]}")


def evaluate_risk_tier(*, book_drawdown: float,
                       ruled_dd_limit: float,
                       es_used_fraction: float) -> SwitchState:
    """Tier 2: graduated de-risking on the RULED stop-out's fractions."""
    if ruled_dd_limit <= 0:
        raise SwitchMisuse("a non-positive ruled limit grades nothing")
    frac = max(0.0, book_drawdown) / ruled_dd_limit
    if frac >= 1.0:
        return SwitchState(2, "derisk", 0.0, "drawdown_vs_stopout",
                           "AT the ruled stop-out: exposure zero; "
                           "retirement is R-CL-16's business")
    if frac >= 0.75:
        return SwitchState(2, "derisk", 0.25, "drawdown_vs_stopout",
                           f"drawdown at {frac:.0%} of the ruled "
                           "stop-out: exposure to a quarter")
    if frac >= 0.50:
        return SwitchState(2, "derisk", 0.5, "drawdown_vs_stopout",
                           f"drawdown at {frac:.0%} of the ruled "
                           "stop-out: exposure halved")
    if es_used_fraction > 1.0:
        return SwitchState(2, "derisk", 0.5, "es_budget",
                           f"ES budget used {es_used_fraction:.0%}: "
                           "budget halved until inside")
    return SwitchState(2, "none", 1.0, "", "in control")


def evaluate_circuit_breaker(*, day_return: float,
                             target_daily_vol: float,
                             review_recorded: bool) -> SwitchState:
    """Tier 3: the five-sigma day halts NEW orders until the operator's
    review is recorded — fail closed, human re-entry."""
    if target_daily_vol <= 0:
        raise SwitchMisuse("a non-positive target vol measures nothing")
    sigmas = -day_return / target_daily_vol
    if sigmas >= CIRCUIT_SIGMA and not review_recorded:
        return SwitchState(3, "halt_new", 0.0, "book_circuit_breaker",
                           f"one-day loss of {sigmas:.1f} sigma "
                           f"(>= {CIRCUIT_SIGMA}): new orders halted "
                           "pending operator review; fails closed")
    return SwitchState(3, "none", 1.0, "", "inside the breaker")


def combined_multiplier(states: Sequence[SwitchState]) -> float:
    """The book's exposure multiplier is the MINIMUM across tiers —
    the most cautious voice wins, always. An EMPTY evaluation is 0.0:
    a caller that evaluated no tiers has not earned exposure — fail
    closed, never open (found in the break-test: the earlier default
    of 1.0 handed full exposure to a forgotten call)."""
    return min((s.multiplier for s in states), default=0.0)

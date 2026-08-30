"""T2/T3 — the live order path: built, tested, and REFUSED until the
Sharia authority's sign-off is recorded (R-CL-21).

**THE GATE THAT ISN'T OURS TO OPEN:** every function that could lead to
a real order calls `require_authority` first, which reads the sign-off
record (`data/compliance/authority_signoff.json`) and raises while it
is absent or does not cover the instrument's class. There is no bypass
argument. The record itself is written by the OPERATOR when the
authority signs — this module only ever reads it.

WHAT IS BUILT BEHIND THE GATE, each to its ruling:

* **T-R4 pilot sizing** — the smallest venue-permitted size, and the
  modelled impact must be ≤ 10% of the F28 cost dial WITH provenance
  (an unmeasured impact refuses; the pilot is a measuring instrument
  and its own footprint must be small against what it measures).
* **T-R6 evidence ramp** — 25% → 50% → 100% of target, reviewed
  MONTHLY; each step requires ALL THREE: T-R3 precision held at the
  current size, no F28 dial crossed, and the capacity watch re-measured
  at the new size. Steps fire on measured cost evidence, never returns.
* **T-R9 book-level netting** — before any order, exposures net per
  instrument across ALL live strategies and the combined position
  re-checks the mandate gates: no short (net < 0 refused), no borrowed
  exposure (net cost above cash refused). The gate sees the book,
  because two compliant strategies can sum to a non-compliant book.
* **T-R2 live-minus-twin shortfall** — the four Perold parts computed
  for real: delay (decision → execution price move), explicit (fees),
  implicit (live fill vs the twin's pessimistic fill), opportunity (the
  unfilled remainder marked at the close). Feeds the telemetry store's
  per-trade shape unchanged.

DETERMINISM: pure computation; the sign-off file is the only read.
"""

from __future__ import annotations

import json
import pathlib
from typing import Mapping, Optional, Sequence

REPO = pathlib.Path(__file__).resolve().parents[2]
SIGNOFF = REPO / "data" / "compliance" / "authority_signoff.json"

RAMP_STEPS = (0.25, 0.50, 1.00)


class LiveGateClosed(Exception):
    """No recorded authority sign-off covers this order. R-CL-21."""


class LiveGateMisuse(Exception):
    pass


def require_authority(instrument_class: str,
                      signoff_path=None) -> Mapping:
    """The one door to a real order. Reads the operator-written record;
    raises while it is absent, unsigned, or silent on this class."""
    p = pathlib.Path(signoff_path or SIGNOFF)
    if not p.exists():
        raise LiveGateClosed(
            "no Sharia authority sign-off is recorded: the ladder runs "
            "to T1 (R-CL-21). The T1 phase's dossiers exist so approval "
            "day is go day — this gate opens when the operator writes "
            f"the record at {p.name}.")
    rec = json.loads(p.read_text(encoding="utf-8"))
    if not (rec.get("authority") or "").strip() or \
            not (rec.get("signed_on") or "").strip():
        raise LiveGateClosed("the sign-off record is incomplete: it "
                             "must name the authority and the date")
    classes = rec.get("classes_covered") or []
    if instrument_class not in classes:
        raise LiveGateClosed(
            f"the sign-off covers {classes}, not "
            f"{instrument_class!r} — contract-level coverage is per "
            "class (R-CL-21), never assumed across classes")
    return rec


def pilot_size(*, venue_minimum: float, modelled_impact_bps: float,
               impact_provenance: str, cost_dial_bps: float) -> float:
    """T-R4: the pilot is a measuring instrument."""
    if not (impact_provenance or "").strip():
        raise LiveGateMisuse(
            "a modelled impact without provenance is an unmeasured "
            "number wearing a model (R1); the pilot refuses")
    if venue_minimum <= 0:
        raise LiveGateMisuse("a venue minimum must be positive")
    if modelled_impact_bps > 0.10 * cost_dial_bps:
        raise LiveGateMisuse(
            f"modelled impact {modelled_impact_bps:.2f}bps exceeds 10% "
            f"of the cost dial ({cost_dial_bps:.2f}bps): the "
            "instrument's own footprint would pollute what it measures "
            "(T-R4)")
    return venue_minimum


def next_ramp_step(*, current_fraction: float, precision_met: bool,
                   dials_crossed: Sequence[str],
                   capacity_remeasured_at_new_size: bool) -> float:
    """T-R6: one step up, monthly, on measured cost evidence only."""
    if current_fraction not in (0.0,) + RAMP_STEPS:
        raise LiveGateMisuse(f"{current_fraction} is not a ramp state")
    if dials_crossed:
        raise LiveGateMisuse(
            f"dials crossed {list(dials_crossed)}: a step never fires "
            "over an alarm — that is the demotion lane's business")
    if not precision_met:
        raise LiveGateMisuse("T-R3 precision not held at the current "
                             "size: keep measuring, not sizing")
    if not capacity_remeasured_at_new_size:
        raise LiveGateMisuse(
            "capacity not re-measured at the new size: the per-step "
            "re-measurement IS the guard for the nonlinearity the ramp "
            "simulation did not model (T-R6's own basis)")
    idx = RAMP_STEPS.index(current_fraction) if \
        current_fraction in RAMP_STEPS else -1
    return RAMP_STEPS[min(idx + 1, len(RAMP_STEPS) - 1)]


def net_book_check(*, instrument: str, live_positions: Mapping,
                   order_qty: float, price: float,
                   cash_available: float) -> float:
    """T-R9: the mandate gates see the BOOK, not the strategy.

    Returns the post-order net quantity, or refuses: net short is the
    mandate's no-short line; net cost beyond cash is borrowed exposure.
    """
    net_now = float(sum(live_positions.get(instrument, {}).values())) \
        if isinstance(live_positions.get(instrument), Mapping) else \
        float(live_positions.get(instrument, 0.0))
    net_after = net_now + order_qty
    if net_after < 0:
        raise LiveGateMisuse(
            f"{instrument}: net position would be {net_after} — the "
            "combined book goes short, which no single compliant "
            "strategy can excuse (T-R9)")
    if order_qty > 0 and order_qty * price > cash_available:
        raise LiveGateMisuse(
            f"{instrument}: the buy needs {order_qty * price:.2f} "
            f"against cash {cash_available:.2f} — borrowed exposure, "
            "refused at the book level")
    return net_after


def shortfall_vs_twin(*, decision_price: float, live_fill: float,
                      twin_fill: float, fees_bps: float,
                      filled_qty: float, ordered_qty: float,
                      close_after: float, side: str) -> dict:
    """T-R2: live minus twin, in the four Perold parts (bps of decision
    price, adverse positive). The unfilled remainder is marked at the
    close — an opportunity cost measured, not imagined."""
    if side not in ("buy", "sell"):
        raise LiveGateMisuse("side must be buy or sell")
    sgn = 1.0 if side == "buy" else -1.0
    if ordered_qty <= 0 or filled_qty < 0 or filled_qty > ordered_qty:
        raise LiveGateMisuse("quantities must satisfy 0 <= filled <= "
                             "ordered, ordered > 0")
    delay = sgn * (twin_fill - decision_price) / decision_price * 1e4
    implicit = sgn * (live_fill - twin_fill) / decision_price * 1e4
    unfilled = ordered_qty - filled_qty
    opportunity = (sgn * (close_after - decision_price) / decision_price
                   * 1e4 * (unfilled / ordered_qty)) if unfilled else 0.0
    return {"delay": delay, "explicit": fees_bps,
            "implicit": implicit, "opportunity": opportunity}

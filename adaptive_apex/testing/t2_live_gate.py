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

import math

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


def _require_finite(**values) -> None:
    """F286: a live-gate input that is not a finite number is refused by name.
    The gate cannot refuse what it cannot compare (K01)."""
    for name, v in values.items():
        try:
            ok = math.isfinite(float(v))
        except (TypeError, ValueError):
            ok = False
        if not ok:
            raise LiveGateMisuse(
                f"{name}={v!r} is not a finite number; the gate cannot judge it "
                "and refuses (F286)")


def pilot_size(*, venue_minimum: float, modelled_impact_bps: float,
               impact_provenance: str, cost_dial_bps: float) -> float:
    """T-R4: the pilot is a measuring instrument."""
    if not (impact_provenance or "").strip():
        raise LiveGateMisuse(
            "a modelled impact without provenance is an unmeasured "
            "number wearing a model (R1); the pilot refuses")
    # F286 / CL-1278: every refusal below is a comparison, and a comparison
    # with NaN is False, so a NaN impact or dial switched the bound off and a
    # NaN minimum came back as the pilot size. Finite first.
    _require_finite(venue_minimum=venue_minimum,
                    modelled_impact_bps=modelled_impact_bps,
                    cost_dial_bps=cost_dial_bps)
    if venue_minimum <= 0:
        raise LiveGateMisuse("a venue minimum must be positive")
    if modelled_impact_bps > 0.10 * cost_dial_bps:
        raise LiveGateMisuse(
            f"modelled impact {modelled_impact_bps:.2f}bps exceeds 10% "
            f"of the cost dial ({cost_dial_bps:.2f}bps): the "
            "instrument's own footprint would pollute what it measures "
            "(T-R4)")
    return venue_minimum


class ScaleNotAuthorised(LiveGateClosed):
    """A size above the t2-envelope-v1 pilot without ARCH-06 §43 G6-2 met.
    F181 / CL-716 (RULED by Hussain, ledger note under addendum 1231)."""


def require_g62_for_scale(evidence) -> str:
    """F181 / CL-716 (RULED, addendum 1231, "recommendation taken"): G6-2 gates
    SCALE. ARCH-06 §43: G5 "Authorises non-zero capital"; G6 is "Scale
    increase", and G6-2 (the lower 95% bound on realised net Sharpe over the
    pre-registered window) is one of its requirements. The test is the one
    owner's, `scheduler.eligibility_from_evidence` (CL-704's single look over
    `evidence_sizing.G62_WINDOW_BARS`); nothing is re-derived here. Raises
    `ScaleNotAuthorised` unless it is met; returns its reason."""
    from adaptive_apex.testing.scheduler import eligibility_from_evidence
    ok, why = eligibility_from_evidence(evidence)
    if not ok:
        raise ScaleNotAuthorised(
            f"a size above the pilot needs ARCH-06 §43 G6-2 met (CL-716): {why}")
    return why


def order_notional_gbp(*, requested_gbp: float, pilot_notional_gbp: float,
                       evidence) -> float:
    """The notional a T2 order may carry, decided in ONE place (F181 / CL-716).

    At or below the pilot (t2-envelope-v1, addendum 183) the order is G5's and
    reads no edge bound: the pilot is how G6-2's evidence is gathered. Above
    the pilot it is a scale increase, and G6-2 must be met
    (`require_g62_for_scale`). The ramp (`next_ramp_step`) and every other
    path that would size above the pilot come through here or through
    `require_g62_for_scale`.
    """
    pilot = float(pilot_notional_gbp)
    req = float(requested_gbp)
    if not pilot > 0.0:
        raise LiveGateMisuse(f"a pilot notional must be positive, got {pilot_notional_gbp!r}")
    if not req > 0.0:
        raise LiveGateMisuse(f"an order notional must be positive, got {requested_gbp!r}")
    if req > pilot:
        require_g62_for_scale(evidence)
    return req


def next_ramp_step(*, current_fraction: float, precision_met: bool,
                   dials_crossed: Sequence[str],
                   capacity_remeasured_at_new_size: bool,
                   evidence) -> float:
    """T-R6: one step up, monthly, on measured cost evidence only, and ONLY
    for a holder that has met ARCH-06 §43 G6-2 (F181 / CL-716, RULED,
    addendum 1231). Every ramp state sizes above the pilot, so every call
    asks G6-2 first through `require_g62_for_scale`, and refuses with
    `ScaleNotAuthorised` while it is unmet. `evidence` (the T2 row's
    `budget.evidence` block) has no default: a guard with an opt-out is not a
    guard. Cost evidence still decides WHEN to step (T-R6). G6-2 decides
    WHETHER a step above the pilot may exist at all."""
    if current_fraction not in (0.0,) + RAMP_STEPS:
        raise LiveGateMisuse(f"{current_fraction} is not a ramp state")
    require_g62_for_scale(evidence)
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
    # F286 / CL-1291: a NaN cash read, a NaN quantity or a NaN book position
    # failed both comparisons below and was admitted; a negative price made
    # the buy's cost negative and passed the borrowed-exposure line. The book
    # gate refuses exactly the inputs that mean the book is unknown.
    _require_finite(order_qty=order_qty, price=price,
                    cash_available=cash_available, net_now=net_now)
    if price <= 0:
        raise LiveGateMisuse(
            f"{instrument}: price {price} is not positive; a buy's cost cannot "
            "be judged against cash on it (T-R9)")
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
    close — an opportunity cost measured, not imagined.

    F68 / CL-1197 (session A2, 2026-12-21): ALL FOUR PARTS ARE ON ONE
    DENOMINATOR, the ORDER's paper notional (decision price x ordered
    quantity), so they sum to the implementation shortfall (Perold 1988).
    Before, delay, implicit and explicit were bps per FILLED unit while
    opportunity was weighted by the unfilled share of the ORDER: on a half
    fill the four summed to 460 bps against the Perold figure of 355.1
    (the register row's own arithmetic). The executed parts are now
    weighted by the filled fraction; their per-filled-unit figures, which
    a reader of execution quality wants, are kept under `per_filled_unit`
    and named so, never summed with the opportunity part. `total` is the
    sum. `fees_bps` stays bps of the FILLED notional at the fill price, the
    estate's one fee convention (`exchange_rate_wire.realised_fill_cost`),
    weighted by the filled fraction like the other executed parts; against
    a Perold figure that puts the fee on the decision price it differs by
    fees x (fill / decision - 1), 0.1 bps in the row's example (355.0
    against 355.1). At a full fill every part is unchanged."""
    if side not in ("buy", "sell"):
        raise LiveGateMisuse("side must be buy or sell")
    sgn = 1.0 if side == "buy" else -1.0
    if ordered_qty <= 0 or filled_qty < 0 or filled_qty > ordered_qty:
        raise LiveGateMisuse("quantities must satisfy 0 <= filled <= "
                             "ordered, ordered > 0")
    delay_u = sgn * (twin_fill - decision_price) / decision_price * 1e4
    implicit_u = sgn * (live_fill - twin_fill) / decision_price * 1e4
    explicit_u = fees_bps
    f = filled_qty / ordered_qty
    unfilled = ordered_qty - filled_qty
    opportunity = (sgn * (close_after - decision_price) / decision_price
                   * 1e4 * (unfilled / ordered_qty)) if unfilled else 0.0
    delay, implicit, explicit = delay_u * f, implicit_u * f, explicit_u * f
    return {"delay": delay, "explicit": explicit,
            "implicit": implicit, "opportunity": opportunity,
            "total": delay + explicit + implicit + opportunity,
            "filled_fraction": f,
            # nothing filled: no executed unit to state a cost per
            "per_filled_unit": ({"delay": delay_u, "explicit": fees_bps,
                                 "implicit": implicit_u} if filled_qty else None),
            "basis": ("bps of the ORDER's paper notional (decision price x "
                      "ordered qty): delay, implicit and explicit weighted by "
                      "the filled fraction, opportunity by the unfilled; the "
                      "four sum to `total` (Perold 1988). `per_filled_unit` is "
                      "per executed unit (explicit as passed, on the filled "
                      "notional) and is never summed with opportunity "
                      "(F68 / CL-1197)")}

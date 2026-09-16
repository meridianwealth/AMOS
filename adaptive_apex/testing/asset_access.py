"""Asset access for the tester — class, cost and series resolution per
(instrument, interval), with BLOCKED as a first-class outcome.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Operator directive 2026-09-03:
the tester loop must trade all timeframes, all asset classes, and
multi-asset strategies — with data blockers CLASSIFIED as blocked, never
crashed on and never silently daily-stepped. What the system did in its
absence: both runners hardwired `get_daily`, the intake carried no
interval, and an intraday or FX pass would have been paper-stepped
against DAILY bars — the wrong series, silently.

THREE RESOLUTIONS, EACH FAIL-CLOSED
====================================
* **Class** from the instrument's vendor suffix (.CC crypto, .FOREX fx,
  .COMM commodity, .US and exchange-suffixed tickers equity). An
  unresolvable suffix is BLOCKED("class unresolved"), never guessed —
  the class picks the cost schedule, and a guessed class is a guessed
  fee.
* **Cost** per class from the tester's DECLARED side costs. Equity,
  crypto and fx (2026-09-11, the registered fx-cross interims) carry
  measured/registered interims today; commodity is BLOCKED("cost
  schedule absent") — the cost registry's own rule (no default, no
  nearest match, no silent zero) applied to paper: a paper fill charged
  an invented fee is an invented result.
* **Series** via the timeframe-agnostic `get_bars` (addendum 162): 1d
  everywhere; intraday native for crypto; non-crypto intraday is
  BLOCKED("vendor: EODHD intraday plan") — the same one-branch unlock
  the creation loop already carries.

A BLOCKED strategy stays IN the pipeline: the runners record it in the
blocked snapshot each cycle with its reason, and it starts stepping the
day its blocker lifts — no re-admission, no code change.

DETERMINISM: pure resolution; fetch dates threaded by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from adaptive_apex.data_vendors.market_data import (
    IntradayUnavailable,
    MarketDataMisuse,
    get_bars,
)

#: Declared side costs per class — R1: equity 5.51bps/side is the
#: measured IBKR interim (t1_paper's own constant); crypto 80bps/side the
#: registered Kraken figure; fx 29.45bps/side is the WIDEST of the three
#: registered fx-cross interim schedules (MXNZAR: 0.20 commission + 29.25
#: Corwin-Schultz spread, cost_registry.FX_CROSS_SPREADS, 2026-09-11) —
#: class-wide conservative, deliberately overstating the tighter crosses;
#: the per-cross truth lives in the registry. commodity carries NONE: no
#: registered schedule exists, and the registry's no-silent-zero rule
#: reaches paper.
SIDE_COST_BY_CLASS = {"equity": 5.51 / 1e4, "crypto": 80.0 / 1e4,
                      "fx": 29.45 / 1e4}

INTERVALS_OK = ("15m", "1h", "4h", "8h", "1d")


@dataclass(frozen=True)
class Blocked:
    """A classified blocker — the pipeline holds the strategy, states
    why, and re-tries every cycle for free."""
    reason: str


def asset_class_of(instrument: str) -> Optional[str]:
    inst = (instrument or "").upper()
    if inst.endswith(".CC"):
        return "crypto"
    if inst.endswith(".FOREX"):
        return "fx"
    if inst.endswith(".COMM"):
        return "commodity"
    if "." in inst:  # exchange-suffixed ticker (.US, .LSE, ...)
        return "equity"
    return None  # unresolvable — the caller blocks, never guesses


def resolve_access(instrument: str, interval: str, *, fetched_on: str):
    """(asset_class, cost_side, series) or Blocked. The single door both
    runners use, so a blocker is classified once, identically, in T0 and
    T1."""
    if interval not in INTERVALS_OK:
        return Blocked(f"interval {interval!r} not in {INTERVALS_OK} — "
                       "a bar size the estate has not ruled is not "
                       "stepped, it is refused")
    cls = asset_class_of(instrument)
    if cls is None:
        return Blocked(f"class unresolved for {instrument!r} — a guessed "
                       "class is a guessed fee")
    cost = SIDE_COST_BY_CLASS.get(cls)
    if cost is None:
        return Blocked(f"cost schedule absent for class {cls!r} — no "
                       "registered side cost; the registry's no-default "
                       "rule reaches paper (unblock: measure and register "
                       "the schedule)")
    try:
        series = get_bars({"symbol": instrument, "source": "eodhd"},
                          interval=interval, fetched_on=fetched_on)
    except IntradayUnavailable as exc:
        return Blocked(f"vendor: {str(exc)[:160]}")
    except MarketDataMisuse as exc:
        return Blocked(f"data: {str(exc)[:160]}")
    return cls, cost, series


def legs_of(registry_row: dict) -> Tuple[str, ...]:
    """A strategy's instruments: the multi-asset list where one exists,
    else the single instrument. Order preserved — leg identity is
    positional in the telemetry key."""
    legs = registry_row.get("instruments")
    if legs:
        return tuple(legs)
    return (registry_row["instrument"],)


def leg_key(strategy_id: str, instrument: str,
            legs: Sequence[str]) -> str:
    """Per-leg state/telemetry key. Single-leg strategies keep their bare
    id — the running book's rows stay valid; multi-leg strategies key
    each leg `sid::instrument` (R-CL-26: per-instrument running scores
    beside the aggregate)."""
    if len(legs) == 1:
        return strategy_id
    return f"{strategy_id}::{instrument}"

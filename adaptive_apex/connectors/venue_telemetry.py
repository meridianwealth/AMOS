"""Venue fills into Phase 6 telemetry — read-only, attributed or held.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Phase 6's intake seam takes rows of
`kind: REAL` and nothing produced them: `kraken_adapter` notes its private API
"for future use" with no implementation, and `ibkr_state_provider` reads
fills nobody converts. The venue adapters existed for MARKET DATA and ORDERS;
the telemetry leg — fills back out, measured, into the loop — is this module.

**READ-ONLY BY CONSTRUCTION.** The two endpoints used are Kraken
`TradesHistory` and IBKR `/iserver/account/trades` — both queries, neither
able to place, amend or cancel anything. This module imports no order path
and carries none.

ATTRIBUTION, OR HOLDING — NEVER GUESSING
=========================================
A fill becomes telemetry only when it can be ATTRIBUTED to a loop strategy,
because `Telemetry.strategy_id` is what the router keys the F28 profile on.
Nothing in the loop has traded yet, so today every venue fill is historical
and unattributed — and those are captured to a HOLDING file as evidence,
never converted: a fill assigned to a strategy by guesswork would be forward
evidence manufactured at the seam. Attribution arrives with the deployment
spec's order tagging (client order ids carrying the strategy id).

WHAT A FILL CAN AND CANNOT MEASURE, STATED PER FIELD
=====================================================
* `observed_cost_bps` — MEASURABLE from Kraken's own fee and cost fields
  (`fee / cost`, in bps). For IBKR, commission appears per execution where
  the account reports it; absent, the field is None, not zero — the ISUS
  schedule's own lesson (unmeasured components are exclusions, never zero).
* `observed_delay_bars` — NOT measurable from fills alone: it needs the
  signal timestamp, which lives with the loop's order submission, not the
  venue. None until the deployment spec tags orders.
* `observed_drawdown`, regime fields — the loop's own accounting, not the
  venue's. None here always.

CREDENTIALS
============
Read from the environment by the same names `kraken_adapter` documents.
**Never logged, never echoed, never stored** — the standing rule. Error
messages name the VARIABLE, not the value.

DETERMINISM
===========
The conversion functions are pure and tested; the network calls are isolated
in two thin fetchers a test never touches.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence


class VenueTelemetryMisuse(Exception):
    """The capture was asked to do something it must not."""


@dataclass(frozen=True)
class VenueFill:
    """One fill, venue-normalised. Fields None where the venue reports nothing."""

    venue: str
    fill_id: str
    symbol: str
    side: str
    executed_at: str
    quantity: Optional[float]
    price: Optional[float]
    notional: Optional[float]
    fee: Optional[float]
    #: The strategy this fill belongs to, from order tagging. None = held.
    strategy_id: Optional[str] = None

    @property
    def fee_bps(self) -> Optional[float]:
        if self.fee is None or not self.notional:
            return None
        return 10_000.0 * self.fee / self.notional


# ------------------------------------------------------------------ fetchers

def fetch_kraken_fills(*, api_key: str, api_secret: str,
                       nonce: Optional[int] = None) -> tuple:
    """Kraken TradesHistory — a QUERY; cannot place or cancel anything.

    `nonce` is injectable for tests; live callers omit it and the wall clock
    is read HERE, at the I/O boundary, which the determinism rule permits —
    a nonce is transport, not a decision input.
    """
    import requests

    path = "/0/private/TradesHistory"
    payload = {"nonce": str(nonce if nonce is not None else int(time.time() * 1000))}
    body = urllib.parse.urlencode(payload)
    message = path.encode() + hashlib.sha256(
        (payload["nonce"] + body).encode()).digest()
    signature = base64.b64encode(
        hmac.new(base64.b64decode(api_secret), message, hashlib.sha512).digest())
    response = requests.post(
        "https://api.kraken.com" + path, data=payload,
        headers={"API-Key": api_key, "API-Sign": signature.decode()},
        timeout=20)
    data = response.json()
    if data.get("error"):
        raise VenueTelemetryMisuse(
            f"Kraken TradesHistory error: {data['error']}. Credentials are "
            "read from KRAKEN_API_KEY / KRAKEN_API_SECRET; values are never "
            "printed.")
    return normalise_kraken(data.get("result", {}).get("trades", {}))


def fetch_ibkr_fills(state_provider) -> tuple:
    """IBKR current-day executions via the existing state provider's
    read-only `/iserver/account/trades` call. Needs the local gateway up."""
    snapshot = state_provider.get_broker_state()
    return normalise_ibkr(snapshot.get("fills") or [])


# -------------------------------------------------------------- normalisers

def normalise_kraken(trades: Mapping) -> tuple:
    """Kraken's TradesHistory dict into VenueFills. Pure; tested."""
    fills = []
    for fill_id, t in sorted(trades.items()):
        cost = _f(t.get("cost"))
        fills.append(VenueFill(
            venue="kraken", fill_id=str(fill_id),
            symbol=str(t.get("pair", "")), side=str(t.get("type", "")),
            executed_at=str(t.get("time", "")),
            quantity=_f(t.get("vol")), price=_f(t.get("price")),
            notional=cost, fee=_f(t.get("fee"))))
    return tuple(fills)


def normalise_ibkr(trades: Sequence[Mapping]) -> tuple:
    """IBKR's trades list into VenueFills. Commission absent -> None, not 0."""
    fills = []
    for t in trades:
        qty = _f(t.get("size"))
        px = _f(t.get("price"))
        fills.append(VenueFill(
            venue="ibkr", fill_id=str(t.get("execution_id", "")),
            symbol=str(t.get("symbol", "")),
            side=str(t.get("side", "")),
            executed_at=str(t.get("trade_time", "")),
            quantity=qty, price=px,
            notional=(qty * px) if qty and px else None,
            fee=_f(t.get("commission"))))
    return tuple(fills)


def _f(value) -> Optional[float]:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------- telemetry conversion

def fill_to_telemetry_row(fill: VenueFill, *, telemetry_id: str) -> dict:
    """One ATTRIBUTED fill into one `kind: REAL` intake row.

    Refuses an unattributed fill: assigning a strategy by guesswork would be
    forward evidence manufactured at the seam. Unmeasurable fields are None,
    each for the reason the module docstring states per field.
    """
    if not fill.strategy_id:
        raise VenueTelemetryMisuse(
            f"fill {fill.fill_id} ({fill.venue} {fill.symbol}) has no "
            "strategy attribution. It belongs in the holding file, not the "
            "telemetry seam — a guessed attribution is manufactured evidence.")
    return {
        "telemetry_id": telemetry_id, "kind": "REAL",
        "date": fill.executed_at, "strategy_id": fill.strategy_id,
        "observed_cost_bps": fill.fee_bps,
        "observed_delay_bars": None,       # needs the loop's signal timestamp
        "observed_parameter_drift_steps": None,
        "observed_regime_lag_bars": None,
        "observed_drawdown": None,          # the loop's accounting, not the venue's
        "regime_edge_faded": False,
        "running_score_fell": False,
        "source": (f"{fill.venue} fill {fill.fill_id}: {fill.side} "
                   f"{fill.quantity} {fill.symbol} @ {fill.price}, "
                   f"fee {fill.fee} ({fill.fee_bps and round(fill.fee_bps, 2)} bps)"),
    }


def hold_unattributed(path, fills: Sequence[VenueFill], *,
                      captured_on: str) -> int:
    """Unattributed fills into the holding file — evidence, not telemetry.

    Idempotent by (venue, fill_id).
    """
    p = Path(path)
    seen = set()
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                seen.add((row["venue"], row["fill_id"]))
    written = 0
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for fill in fills:
            if fill.strategy_id or (fill.venue, fill.fill_id) in seen:
                continue
            fh.write(json.dumps({
                "venue": fill.venue, "fill_id": fill.fill_id,
                "symbol": fill.symbol, "side": fill.side,
                "executed_at": fill.executed_at, "quantity": fill.quantity,
                "price": fill.price, "notional": fill.notional,
                "fee": fill.fee, "fee_bps": fill.fee_bps,
                "captured_on": captured_on,
                "status": ("HELD: no strategy attribution — order tagging "
                           "arrives with the deployment spec; a guessed "
                           "attribution would be manufactured evidence"),
            }, ensure_ascii=False) + "\n")
            written += 1
    return written

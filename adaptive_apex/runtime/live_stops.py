"""THE LIVE STOP, wired: what every live sender must hold before an entry, and the venue-held
protective stop it rests after one (F28 / CL-1085). RULED: R-CL1085-1, ledger addendum 1911.

THE GAP, NAMED (R3). The ruled planners (`exit_plan`, E3; `operator_flatten`, H3; addendum 1629)
had no caller: no live sender placed a stop (`live_bot.py` dropped `stop_bps` at the entry fill,
the Kraken adapter refused every type but MKT and LIMIT), the kill switch, a suspension and the
dead-man each cancelled anything booked, and T2 and the bar loop could send a live entry with no
stop rule at all. What the system did in the gap's absence: a filled live position was held with
nothing at the venue to protect it, until a person acted.

WHAT THIS MODULE DECIDES (pure but for `read_switch`, which reads one version-controlled file),
each part as ruled (research/R-CL1085-1-four-steps.md sections 3.2, 14 and 16):

  * A3 + A1 `read_switch` / `entry_gate` - one switch per sender, OFF by default; while OFF every
    live entry of that sender is REFUSED. ON counts only with `validated_by` naming the journal
    row of a validate-only send of the stop order (A3). An unreadable file reads OFF.
  * F1 - `stop_bps` None, 0.0 or not a positive finite number is NO STOP RULE: no live entry.
  * G `TRIGGER_BY_CLASS` - crypto: Kraken `stop-loss` (market on trigger) on the `index` trigger;
    equities: IBKR `STP` on IBKR's default trigger (Last on a simulated stop); FX: IBKR `STP` on
    IBKR's default (single bid/ask). IBKR's trigger method is never sent: the default IS the ruling.
  * H1 `stop_level` - the strategy's own distance from OUR entry fill. No crowd heuristic and no
    round-number offset (the provision was DROPPED by section 16's T2).
  * I `plan_stop` - equities and FX: I2, the size scaled by s / (s + g), g the class's measured p95
    gap overshoot, so a gap past the stop stays inside the risk budget; crypto: I3, the stop at
    `I3_WIDEN` times the strategy's distance and the size divided by the same factor (equal risk).
  * B2 `is_protective` - the predicate the kill switch, the suspension response and the dead-man
    read to SPARE a resting protective stop (they still cancel entries and exits).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The gate (scripts/mc_cl1085_wiring.py,
scripts/mc_cl1085_crowd_levels.py) scored policies in simulation; this is the one place every
sender reads them from, so a fourth sender cannot re-derive a level, a size or a trigger of its own.

LIMITS, carried as ruled: predation by the party HOLDING a resting stop is not measured and price
data cannot measure it; the equities and FX crowd-level reads are daily-grain.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Tuple

VERSION = "live-stops-1"
RULING = "R-CL1085-1 (ledger addendum 1911)"

#: The live senders, each with its own switch (part A, "one switch per sender").
LIVE_BOT, T2, BAR_LOOP = "live_bot", "t2", "bar_loop"
SENDERS = (LIVE_BOT, T2, BAR_LOOP)

SWITCH_PATH = Path(__file__).resolve().parents[2] / "config" / "live_stops.yaml"

CRYPTO, EQUITY, FX = "crypto", "equity", "fx"

#: The role a protective stop carries in the order book (B2 reads it).
ROLE_PROTECTIVE = "PROTECTIVE_STOP"
#: The estate's order type word for a venue-held stop; each adapter maps it to its venue's.
ORDER_TYPE_STOP = "STOP"

#: G, per class (ruled). `trigger` None = the venue's default, never sent.
TRIGGER_BY_CLASS = {
    CRYPTO: {"venue": "kraken", "trigger": "index", "tif": "GTC"},
    EQUITY: {"venue": "ibkr", "trigger": None, "tif": "GTC"},
    FX: {"venue": "ibkr", "trigger": None, "tif": "GTC"},
}

#: I2's g, per class: the p95 overshoot past a 2% stop when a gap fills it. Derived from data:
#: research/R-CL1085-1-four-steps.md section 12.1 (`research/cl1085/gap_fill_step1.py` on the
#: daily stores, 2015 on; crypto 2023 on): US equities 343 bps, FX 832 bps, crypto 0 (no session
#: gap: 0 of 3,640 pierces). EU and Asia equities BORROW the US figure, as section 15 stated.
GAP_P95_BPS = {CRYPTO: 0.0, EQUITY: 343.0, FX: 832.0}

#: I3's widening. Chosen a priori in the pre-registration (section 15: I3 "has its stop at 4% and
#: sizes 1/0.04" against I1's 2%), ruled for crypto only in addendum 1911.
I3_WIDEN = 2.0

SIZING_BY_CLASS = {CRYPTO: "I3", EQUITY: "I2", FX: "I2"}


@dataclass(frozen=True)
class Switch:
    sender: str
    on: bool
    reason: str


@dataclass(frozen=True)
class StopPlan:
    asset_class: str
    strategy_stop_bps: float
    stop_bps: float          # the distance the venue stop rests at, from our entry fill
    size_factor: float       # multiplies the sender's configured size
    sizing: str              # I2 or I3
    basis: str


#: A SIMULATION harness's bot (a fake venue, never a live sender) measuring something other than
#: the stop: the order race, the testing engine, the restart scenarios. Passed explicitly at
#: their construction, so the stop gate is visibly not exercised there, rather than every
#: harness world being refused by A1. No live entry point may pass it: pinned by
#: tests/test_cl1085_live_stops.py, which reads `run_live_loop.py` and `run_live_bot.py`.
HARNESS_UNGATED = Switch("harness", False, "a simulation harness: the live stop gate is not "
                                           "exercised (never a live sender)")


def read_switch(sender: str, path: Optional[Path] = None) -> Switch:
    """The sender's switch. Fail-closed: anything but a clean ON with a validation reads OFF."""
    if sender not in SENDERS:
        return Switch(sender, False, f"{sender!r} is not a live sender this switch knows")
    p = Path(path) if path is not None else SWITCH_PATH
    try:
        import yaml
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        row = (doc or {}).get("senders", {}).get(sender)
    except Exception as exc:  # noqa: BLE001 - an unreadable switch is OFF
        return Switch(sender, False, f"the live stop switch could not be read "
                                     f"({type(exc).__name__}): OFF")
    if not isinstance(row, Mapping):
        return Switch(sender, False, f"the live stop switch has no row for {sender}: OFF")
    if row.get("enabled") is not True:
        return Switch(sender, False, f"the live stop switch for {sender} is OFF ({RULING}, A3+A1: "
                                     "every live entry is refused until Hussain turns it on)")
    validated = row.get("validated_by")
    if not (isinstance(validated, str) and validated.strip()):
        return Switch(sender, False, f"the live stop switch for {sender} reads enabled with no "
                                     "validate-only send named (A3): OFF")
    return Switch(sender, True, f"ON, validated by {validated.strip()}")


def has_stop_rule(stop_bps: Any) -> bool:
    """F1: only a positive finite distance is a stop rule. 0.0 is NOT a stop at the entry price."""
    try:
        v = float(stop_bps)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v) and v > 0.0


def entry_gate(sender: str, stop_bps: Any, *, switch: Optional[Switch] = None) -> Tuple[bool, str]:
    """May this sender send a LIVE entry? The switch first (A1), then the stop rule (F1)."""
    sw = switch if switch is not None else read_switch(sender)
    if not sw.on:
        return False, sw.reason
    if not has_stop_rule(stop_bps):
        return False, (f"no stop rule, no live entry ({RULING}, F1): the strategy declares "
                       f"stop_bps {stop_bps!r}; a level is never invented")
    return True, f"{sw.reason}; the strategy's own stop rule gives {float(stop_bps)} bps"


def class_of(symbol: str, venue: str = "") -> str:
    """The stop class: the venue decides crypto (Kraken holds crypto only); else the symbol's own
    suffix through the one router (`data_vendors.routing.asset_class_of`)."""
    if str(venue).lower() == "kraken":
        return CRYPTO
    from adaptive_apex.data_vendors.routing import asset_class_of
    c = asset_class_of(symbol)
    if c in (CRYPTO, EQUITY, FX):
        return c
    raise ValueError(f"no stop class for {symbol!r} on {venue!r}")


def plan_stop(asset_class: str, strategy_stop_bps: float) -> StopPlan:
    """Part I, per class, from the strategy's own distance (H1)."""
    if not has_stop_rule(strategy_stop_bps):
        raise ValueError(f"no stop rule ({strategy_stop_bps!r}): no plan (F1)")
    s = float(strategy_stop_bps)
    rule = SIZING_BY_CLASS.get(asset_class)
    if rule == "I3":
        return StopPlan(asset_class, s, s * I3_WIDEN, 1.0 / I3_WIDEN, "I3",
                        f"I3: the stop at {I3_WIDEN}x the strategy's {s} bps, the size / {I3_WIDEN}")
    if rule == "I2":
        g = GAP_P95_BPS[asset_class]
        return StopPlan(asset_class, s, s, s / (s + g), "I2",
                        f"I2: the size x {s}/({s}+{g}), g the class's p95 gap overshoot")
    raise ValueError(f"no sizing rule for class {asset_class!r}")


def stop_level(entry_price: float, stop_bps: float) -> float:
    """H1: the stop's price, from OUR entry fill and the plan's distance. Long only (spot)."""
    if not (entry_price > 0) or not has_stop_rule(stop_bps):
        raise ValueError(f"no stop level from entry {entry_price!r} and {stop_bps!r} bps")
    return float(entry_price) * (1.0 - float(stop_bps) / 10_000.0)


def stop_order_request(*, asset_class: str, symbol: str, venue: str, quantity: float,
                       stop_price: float, client_order_id: str) -> dict:
    """The protective SELL stop's request, in the estate's shape; the adapter maps the words."""
    spec = TRIGGER_BY_CLASS[asset_class]
    if str(venue).lower() != spec["venue"]:
        raise ValueError(f"a {asset_class} stop rests at {spec['venue']}, not {venue!r}")
    if not (quantity > 0) or not (stop_price > 0) or not client_order_id:
        raise ValueError("a protective stop needs a positive quantity and level and our client id")
    req = {"symbol": symbol, "venue": venue, "side": "SELL", "quantity": float(quantity),
           "order_type": ORDER_TYPE_STOP, "stop_price": float(stop_price), "tif": spec["tif"],
           "client_order_id": client_order_id, "role": ROLE_PROTECTIVE}
    if spec["trigger"] is not None:
        req["trigger"] = spec["trigger"]
    return req


def is_protective(order: Any) -> bool:
    """B2's predicate over either order shape the book holds."""
    role = order.get("role") if isinstance(order, Mapping) else getattr(order, "role", None)
    return role == ROLE_PROTECTIVE

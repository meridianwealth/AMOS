"""The T2 station — evaluate every T1 strategy against the promotion
gate; where it passes, walk the live path to the ORDER EDGE and stop
there unless a transport is wired and the sign-off covers the class.

Operator's resolved tasks 1-2 (2026-09-03, addendum 183). One runner,
three honest outcomes per strategy:

* **HOLDING AT T1** — the gate's failing conditions named (today: every
  strategy, on the n >= 30 fill floor; ~4 weeks at 8 fills/week per the
  ruled arithmetic).
* **READY — AWAITING TRANSPORT** — gate met, sign-off covers the class,
  slot allocated, netting clean: everything but the broker call, which
  is an injected adapter (`--live` requires one; the default DRY run
  prints the order it WOULD place). The IBKR/Kraken transport wiring is
  the remaining unblock, recorded, not simulated.
* **REFUSED** — the live gate's own refusals (sign-off silent on the
  class, netting violation, kill switch) — surfaced verbatim.

Naming per T-R2: the paper run continues for life as the TWIN; the live
strategy at T2 carries the bare id. The first real fills start the
twin-vs-live shortfall comparison (Perold wiring, task 3) and the
return router's food.

Usage:
    python scripts/t2_live_run.py --as-of 2026-09-03 [--live]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.asset_access import (        # noqa: E402
    asset_class_of, legs_of)
from adaptive_apex.testing.budget_estimator import (    # noqa: E402
    estimate_budget)
from adaptive_apex.testing.shortfall_pool import (      # noqa: E402
    own_containment_fixed_n, pool_shortfalls)
from adaptive_apex.testing.promotion_judge import (     # noqa: E402
    t2_promotion_gate)
from adaptive_apex.testing.t2_live_gate import (        # noqa: E402
    LiveGateClosed, LiveGateMisuse, require_authority)

REG = REPO / "data" / "tester" / "registry.jsonl"
LIVE_ORDERS = REPO / "data" / "tester" / "live_orders.jsonl"

#: Execution venue per asset class — the registry's own rule: Kraken is
#: crypto's TRADING venue (never its data vendor); IBKR carries equities.
VENUE_BY_CLASS = {"crypto": "kraken", "equity": "ibkr"}


def _live_order(instrument: str, cls: str, notional_gbp: float,
                strategy_id: str, as_of: str) -> dict:
    """The wired order edge: existing factory -> adapter -> submit_order.
    Fail-closed at every step — missing venue, credentials or price
    REFUSES with the reason; nothing simulates a fill. A submitted
    order's raw result is appended to live_orders.jsonl (append-only)
    and starts the twin-vs-live Perold comparison."""
    from adaptive_apex.execution.live_factory import build_live_adapter
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    venue = VENUE_BY_CLASS.get(cls)
    if venue is None:
        return {"state": "REFUSED", "why": f"no execution venue ruled "
                                           f"for class {cls!r}"}
    try:
        adapter = build_live_adapter(venue, {})
        adapter.connect()
        event = adapter.get_latest_market_event(instrument)
        price = float(event.get("last") or event.get("close") or 0)
        if price <= 0:
            return {"state": "REFUSED",
                    "why": f"{venue}: no live price for {instrument}"}
        qty = notional_gbp / price  # GBP~USD 1:1 a priori, conservative
        order = LiveOrderRouter().build_entry_order(
            instrument, venue, qty,
            intent={"strategy_id": strategy_id, "stage": "T2-pilot",
                    "label": "IMPACT-FREE pilot (envelope v1)"})
        result = adapter.submit_order(order)
        with LIVE_ORDERS.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"as_of": as_of, "order": order,
                                 "result": result}) + "\n")
        return {"state": "LIVE_ORDER_SUBMITTED", "order": order,
                "result_ref": "data/tester/live_orders.jsonl"}
    except Exception as exc:  # credentials, connectivity, venue rejects
        return {"state": "REFUSED",
                "why": f"{venue} transport: {type(exc).__name__}: "
                       f"{str(exc)[:160]}"}
PARITY = REPO / "data" / "tester" / "t0_parity.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
ENVELOPE = REPO / "data" / "tester" / "t2_envelope_v1.json"
OUT = REPO / "data" / "tester" / "t2_status.json"

#: The dossier-class name the sign-off record uses, per asset class.
SIGNOFF_CLASS = {"equity": "spot_equity", "crypto": "spot_crypto"}

#: F28 cost dial per class, bps — R1: the declared paper charge doubled
#: round-trip (equity 5.51x2, crypto 80x2), the same interims the ruled
#: arithmetic quoted ("a 40 bps dial" for equities' order of magnitude).
COST_DIAL_BPS = {"equity": 2 * 5.51, "crypto": 2 * 80.0}


def _parity_streak_unbroken(sid: str) -> bool:
    if not PARITY.exists():
        return False
    rows = [json.loads(l) for l in
            PARITY.read_text(encoding="utf-8").splitlines() if l.strip()]
    mine = [r for r in rows if r["strategy_id"] == sid]
    return bool(mine) and all(r["verdict"] == "PARITY_OK" for r in mine)


def _paper_fills_bps(sid: str) -> list:
    """Per-fill paper shortfall vs decision price, bps, from telemetry
    trade rows (the twin's own record). Paper charges the declared cost
    by construction, so these cluster at the interim — the CI gate is
    measuring the RULER until live fills arrive, which is the point."""
    if not TELEMETRY.exists():
        return []
    out = []
    for line in TELEMETRY.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("strategy_id") != sid or row.get("shape") != "trade":
            continue
        # The dial bounds COSTS: explicit + implicit per Perold. Delay
        # (overnight drift) and opportunity are tracked in the same
        # telemetry row but deliberately NOT counted against the cost
        # dial — conflating drift with fees is the mistake Perold's
        # decomposition exists to prevent (task 3's own wording).
        sf = row.get("shortfall") or {}
        parts = 0.0
        for name in ("explicit", "implicit"):
            v = sf.get(name)
            if isinstance(v, (int, float)):
                parts += float(v)
        if row.get("fills"):
            out.append(parts)
    return out


def _budget_for(s: dict, cls: str, dial_bps: float) -> dict:
    """The per-strategy recommended budget range, from what is measured
    today: forward returns from the T1 equity path, ADV from the OHLCV
    cache, sizing via the ruled machinery. Every gap declared."""
    from dataclasses import asdict
    sid = s["strategy_id"]
    inst = legs_of(s)[0]
    # forward per-step returns from the twin's equity snapshots
    eq = []
    state_path = REPO / "data" / "tester" / "t1_state.jsonl"
    if state_path.exists():
        for line in state_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row["strategy_id"] == sid:
                    eq.append(row["equity"])
    rets = [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]
    peak = max(eq) if eq else 1.0
    dd = (peak - eq[-1]) / peak if eq else 0.0
    # ADV from the stage-8 OHLCV cache, if this instrument has one
    adv = None
    safe = inst.replace("/", "-").replace(".", "_")
    ohlcv = REPO / "data" / "cache" / f"{safe}_ohlcv.csv"
    if ohlcv.exists():
        import csv as _csv
        dvs = sorted(float(r["close"]) * float(r["volume"]) for r in
                     _csv.DictReader(ohlcv.open(encoding="utf-8")))
        if dvs:
            adv = dvs[len(dvs) // 2]
    est = estimate_budget(
        strategy_id=sid, venue=VENUE_BY_CLASS.get(cls, "ibkr"),
        declared_side_cost_bps=dial_bps / 2,  # dial is round-trip
        median_dollar_volume=adv, capital_gbp=1000.0,
        forward_returns=rets, current_drawdown=dd,
        # R-CL-16's calculated limit needs forward history this book
        # does not have yet; path_risk's stated 30% ruin floor stands
        # in, declared provisional.
        ruled_dd_limit=0.30)
    return asdict(est)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--live", action="store_true",
                    help="require a wired transport; without one this "
                         "flag refuses rather than pretends")
    args = ap.parse_args()

    envelope = json.loads(ENVELOPE.read_text(encoding="utf-8"))
    strategies = [json.loads(l) for l in
                  REG.read_text(encoding="utf-8").splitlines() if l.strip()]
    status = {}
    # T-R12: pool per (family, venue) BEFORE the gate — the assembly the
    # gate's own docstring asks its caller for and nobody did. Each pool
    # carries who is in it and each member's own n (item 1, addendum 303).
    class_of = {s["strategy_id"]: asset_class_of(legs_of(s)[0])
                for s in strategies}
    fills_by_sid = {s["strategy_id"]: _paper_fills_bps(s["strategy_id"])
                    for s in strategies}
    pools, key_of, pool_refused = pool_shortfalls(
        strategies, fills_by_sid, class_of=class_of,
        venue_by_class=VENUE_BY_CLASS)
    # T-R8 wired (item 14 S2, 2026-09-18): the measured paper/live
    # exchange rate per pool, both sides T-R3-gated; recorded beside the
    # status so T1 reads the rate it weights by. Live rows without a
    # shortfall number are counted, never read as zero.
    from adaptive_apex.testing.exchange_rate_wire import (
        live_shortfalls, measure as measure_exchange_rates)
    _live_rows = ([json.loads(l) for l in
                   LIVE_ORDERS.read_text(encoding="utf-8").splitlines()
                   if l.strip()] if LIVE_ORDERS.exists() else [])
    _live_by_sid, _live_without = live_shortfalls(_live_rows)
    _dial_by_key = {}
    for _sid, _key in key_of.items():
        _d = COST_DIAL_BPS.get(class_of.get(_sid) or "")
        if _d is not None:
            _dial_by_key[tuple(_key)] = _d
    exchange_rates = measure_exchange_rates(
        pools=pools, key_of=key_of, live_by_sid=_live_by_sid,
        dial_by_key=_dial_by_key, on=args.as_of)
    for s in strategies:
        sid = s["strategy_id"]
        cls = class_of[sid] or "unknown"
        dial = COST_DIAL_BPS.get(cls)
        if dial is None:
            status[sid] = {"state": "REFUSED",
                           "why": f"no cost dial for class {cls!r}"}
            continue
        fills = fills_by_sid[sid]
        budget = _budget_for(s, cls, dial)
        pool = pools.get(key_of.get(sid))
        pooled = list(pool.values) if pool is not None else fills
        het = pool.heterogeneity if pool is not None else None
        pool_report = {
            "pool_key": list(key_of[sid]) if sid in key_of else None,
            "pooled_n": len(pooled),
            "pool_members": dict(pool.members) if pool is not None else {},
            "heterogeneity": (
                {"computable": het.computable, "members_used": het.members_used,
                 "q": het.q, "df": het.df, "i2": het.i2,
                 "tau2_bps2": het.tau2_bps2, "exceeds_95": het.exceeds_95,
                 "note": het.note} if het is not None else None),
            "own": own_containment_fixed_n(fills, cost_dial_bps=dial),
            "pool_refused_reason": pool_refused.get(sid),
        }
        gate = t2_promotion_gate(
            parity_streak_unbroken=_parity_streak_unbroken(sid),
            paper_trade_count=len(fills),
            expected_trade_range=(1, 10 ** 6),
            paper_shortfall_mean_bps=(sum(fills) / len(fills)
                                      if fills else None),
            cost_dial_bps=dial,
            pooled_shortfalls_bps=pooled)
        if not gate.passed:
            status[sid] = {"state": "HOLDING_AT_T1", "why": gate.reason,
                           "n_fills": len(fills), "budget": budget,
                           "pool": pool_report}
            continue
        try:
            require_authority(SIGNOFF_CLASS.get(cls, cls))
        except LiveGateClosed as exc:
            status[sid] = {"state": "REFUSED", "why": str(exc)[:200]}
            continue
        order = {"strategy_id": sid, "instrument": legs_of(s)[0],
                 "notional_gbp": envelope["pilot_notional_gbp"],
                 "label": "IMPACT-FREE pilot (envelope v1)"}
        if args.live:
            status[sid] = _live_order(legs_of(s)[0], cls,
                                      envelope["pilot_notional_gbp"],
                                      sid, args.as_of)
            status[sid]["pool"] = pool_report
        else:
            status[sid] = {"state": "READY_AWAITING_LIVE_FLAG",
                           "dry_order": order, "pool": pool_report,
                           "note": "transport wired (live_factory -> "
                                   "submit_order); --live is the "
                                   "operator's act, never the loop's"}
    OUT.write_text(json.dumps({"as_of": args.as_of, "status": status,
                               "exchange_rates": exchange_rates,
                               "live_rows_without_shortfall": _live_without},
                              indent=2, sort_keys=True), encoding="utf-8")
    for sid, st in status.items():
        print(f"{sid:<14} {st['state']}: {st.get('why', st.get('dry_order'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

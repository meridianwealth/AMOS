"""GBP10 crypto round-trip probe — the ratified probe sequence on the
Kraken GBP pair. Operator-approved 2026-09-03 ("its approved by me.
trade with 10£"); the standing probe authorization (2026-08-07, three
probes, GBP100 bound each, enforced below) covers the shape.

THE SEQUENCE (runtime/execution_probe's ratified pattern, adapted to a
fractional-quantity venue — the original is IBKR-shaped with pence
prices and integer shares, stated there):
  preflight (kill switch ENABLED -> proceed; authority covers
  spot_crypto; balance covers notional; bound <= GBP100; validate-only
  AddOrder passes) -> market BUY -> poll to closed -> market SELL of the
  EXACT filled quantity -> poll to closed -> record everything.

A probe is an EXPERIMENT, not a trading decision: no signal, no kernel,
no edge claim. The
§32 stranding hazard is handled the ratified way:
the sell is attempted up to 3 times and a failure leaves a LOUD record
naming the open position, never a silent exit.

Usage:  python scripts/crypto_probe_run.py --as-of 2026-09-03 --live
        (without --live: preflight + validate-only, no order)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter  # noqa: E402
from adaptive_apex.runtime import account_lock, money_path  # noqa: E402
from adaptive_apex.runtime.kill_switch import KillSwitch  # noqa: E402

NOTIONAL_GBP = 10.0
AUTHORISED_BOUND_GBP = 100.0
SYMBOL = "BTC-GBP"
OUT = REPO / "data" / "tester"


def _env() -> dict:
    env = {}
    # CL-244 (addendum 717/783): the LIVE tree's `.env` — a frozen release
    # beside the repo carries none; `secret_env` resolves it through the stamp
    from adaptive_apex import secret_env as _SE
    for line in _SE.env_file_path(REPO).read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def _record(payload: dict) -> None:
    from adaptive_apex.governance.locked_append import open_append
    with open_append(OUT / "live_orders.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _wait_closed(adapter, order_id: str, tries: int = 20) -> dict:
    for _ in range(tries):
        st = adapter.get_order_status(order_id)
        if str(st.get("status", "")).upper() in ("CLOSED", "FILLED",
                                                 "CANCELED"):
            return st
        time.sleep(1.5)
    return st


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()

    # F105 (CL-374). A LIVE round trip is sent only by code anchored at the
    # machine's REGISTERED live root, so an estate copy, a sandbox or a
    # restored checkpoint carrying an arm never reaches the venue; and it
    # holds the venue account's lock for the round trip like every other
    # order sender (CL-122), so it never trades beside a live runner. Both
    # come before the adapter exists. The validate-only run places nothing
    # and is not gated: the weekly probe runs it in every root by design.
    lock = None
    if args.live:
        print({"live_root": money_path.require_live_root("crypto_probe_run --live")})
        lock = account_lock.AccountLock(
            "kraken", lock_dir=str(money_path.paths("live").lock_dir))
        print({"account_lock": lock.acquire(started=args.as_of,
                                            entry_point="crypto_probe_run")})
    try:
        return _probe(args)
    finally:
        if lock is not None:
            lock.release()


class ProbeHalt(RuntimeError):
    """F268 / CL-1209: a probe guard refused; nothing is sent. Raised
    explicitly, so no interpreter flag can remove it."""


def _halt_unless(ok: bool, why: str) -> None:
    if not ok:
        raise ProbeHalt(why)


def _probe(args) -> int:
    # -- preflight, every check loud -------------------------------------
    # F105 (CL-369): the switch is the anchored GLOBAL file, read by the
    # switch's own reader (F73: nothing parses it by hand) — a missing,
    # corrupted or non-boolean switch halts, as in the live loop.
    ks = KillSwitch(str(money_path.paths("live").kill_switch)).check_settled()
    # F204 / CL-796: then, while GLOBAL runs, the probe's VENUE and INSTRUMENT
    # switches beside it (`kill_switch.order_reading`, scopes only).
    if ks["enabled"] is True and not ks["fail_closed"]:
        from adaptive_apex.runtime import kill_switch as _ks
        ks = _ks.order_reading(money_path.paths("live").kill_switch, venue="kraken",
                               instrument=SYMBOL, include_global=False)
    # F268 / CL-1209 (research/R-F268-probe-sender.md): every guard raises
    # explicitly; a bare `assert` is removed under -O / PYTHONOPTIMIZE, which
    # sent this probe with the kill switch HALTED.
    _halt_unless(ks["enabled"] is True and not ks["fail_closed"],
                 f"kill switch not enabled ({ks['status']}) — halt")
    signoff = json.loads((REPO / "data" / "compliance" /
                          "authority_signoff.json").read_text(encoding="utf-8"))
    _halt_unless("spot_crypto" in signoff.get("classes_covered", []),
                 "authority sign-off does not cover spot_crypto — halt")
    _halt_unless(NOTIONAL_GBP <= AUTHORISED_BOUND_GBP,
                 f"notional GBP {NOTIONAL_GBP} exceeds the authorised GBP {AUTHORISED_BOUND_GBP} — halt")

    env = _env()
    adapter = LiveKrakenAdapter({"api_key": env["KRAKEN_API_KEY"],
                                 "api_secret": env["KRAKEN_API_SECRET"]})
    adapter.connect()
    bal = adapter.verify_credentials()
    gbp = float(bal.get("ZGBP", 0))
    _halt_unless(gbp >= NOTIONAL_GBP * 1.1, f"GBP balance {gbp} too thin — halt")

    ev = adapter.get_latest_market_event(SYMBOL)
    ask, bid = float(ev["ask"]), float(ev["bid"])
    decision_price = ask                      # the price the buy assumes
    qty = round(NOTIONAL_GBP / ask, 8)
    print(f"preflight: GBP {gbp:.2f} · {SYMBOL} ask {ask:.1f} bid {bid:.1f} "
          f"spread {(ask-bid)/ask*1e4:.1f}bps · qty {qty:.8f} "
          f"(~GBP{qty*ask:.2f})")

    validated = adapter.submit_order({"symbol": SYMBOL, "side": "BUY",
                                      "quantity": qty, "order_type": "MKT",
                                      "validate": True})
    print("validate-only:", validated["status"])
    if not args.live:
        print("dry run complete — rerun with --live to trade")
        return 0

    # -- the round trip ---------------------------------------------------
    t0 = time.time()
    buy = adapter.submit_order({"symbol": SYMBOL, "side": "BUY",
                                "quantity": qty, "order_type": "MKT"})
    buy_status = _wait_closed(adapter, buy["order_id"])
    buy_fills = adapter.get_order_fills(buy["order_id"])
    _record({"as_of": args.as_of, "probe": "GBP10-roundtrip", "leg": "BUY",
             "decision_price": decision_price, "order": buy,
             "status": buy_status, "fills": buy_fills})
    filled_qty = float(buy_status.get("filled_quantity") or
                       sum(float(f.get("qty", f.get("vol", 0)))
                           for f in buy_fills) or qty)
    print(f"BUY closed: qty {filled_qty:.8f} status "
          f"{buy_status.get('status')}")

    # F268 / CL-1208 (research/R-F268-probe-sender.md): the §32 stranding
    # guard re-sends ONLY a SELL the venue's answer proves it did not place
    # (`venue_errors.refusal_of`: TRANSIENT). An answer that leaves the SELL's
    # existence unknown (AMBIGUOUS) or a PERMANENT refusal is recorded and
    # never re-sent; once a SELL is accepted, only the READS are retried, so a
    # failed status read can never become a second market SELL (as T2, CL-536,
    # and the bar loop, `submit_resolution`, already do).
    from adaptive_apex.execution.venue_errors import RejectionClass, refusal_of
    sell = sell_status = sell_fills = None
    for attempt in range(3):
        try:
            sell = adapter.submit_order({"symbol": SYMBOL, "side": "SELL",
                                         "quantity": filled_qty,
                                         "order_type": "MKT"})
            break
        except Exception as exc:
            ref = refusal_of(exc)
            print(f"SELL attempt {attempt + 1} failed ({ref.rejection_class.value}): {exc}")
            if ref.rejection_class is not RejectionClass.TRANSIENT:
                unknown = ref.rejection_class is not RejectionClass.PERMANENT
                _record({"as_of": args.as_of, "probe": "GBP10-roundtrip", "leg": "SELL",
                         "status": ("SELL-UNKNOWN-NOT-RESENT" if unknown
                                    else "FAILED-OPEN-POSITION"),
                         "rejection_class": ref.rejection_class.value,
                         "reason": str(exc)[:200], "open_qty": filled_qty,
                         "action_required": ("check Kraken for the SELL before any close"
                                             if unknown else "manual close on Kraken")})
                print(f"!! SELL {'MAY EXIST' if unknown else 'REFUSED'} — not re-sent — "
                      f"{filled_qty:.8f} BTC — check Kraken")
                return 1
            time.sleep(3)
    if sell is not None:
        for attempt in range(3):              # the SELL exists: retry the reads only
            try:
                sell_status = _wait_closed(adapter, sell["order_id"])
                sell_fills = adapter.get_order_fills(sell["order_id"])
                break
            except Exception as exc:
                print(f"SELL read {attempt + 1} failed (the SELL is not re-sent): {exc}")
                time.sleep(3)
        if sell_status is None:
            _record({"as_of": args.as_of, "probe": "GBP10-roundtrip", "leg": "SELL",
                     "status": "SELL-SENT-UNREAD", "order": sell, "open_qty": filled_qty,
                     "action_required": "read the SELL's outcome on Kraken"})
            print(f"!! SELL {sell.get('order_id')} SENT, outcome unread — not re-sent")
            return 1
    if sell is None:
        _record({"as_of": args.as_of, "probe": "GBP10-roundtrip",
                 "leg": "SELL", "status": "FAILED-OPEN-POSITION",
                 "open_qty": filled_qty,
                 "action_required": "manual close on Kraken"})
        print(f"!! SELL FAILED — OPEN POSITION {filled_qty:.8f} BTC — "
              "manual close required")
        return 1
    _record({"as_of": args.as_of, "probe": "GBP10-roundtrip", "leg": "SELL",
             "decision_price": bid, "order": sell, "status": sell_status,
             "fills": sell_fills})

    # -- the measurement (the probe's whole point) ------------------------
    def _avg_price(status, fills):
        px = status.get("avg_fill_price") or status.get("price")
        if px:
            return float(px)
        tot = sum(float(f.get("qty", f.get("vol", 0))) for f in fills)
        if tot > 0:
            return sum(float(f.get("px", f.get("price", 0))) *
                       float(f.get("qty", f.get("vol", 0)))
                       for f in fills) / tot
        return None

    buy_px = _avg_price(buy_status, buy_fills)
    sell_px = _avg_price(sell_status, sell_fills)
    fees = 0.0
    for st in (buy_status, sell_status):
        fees += float(st.get("fee") or 0)
    report = {
        "as_of": args.as_of, "probe": "GBP10-roundtrip",
        "elapsed_s": round(time.time() - t0, 1),
        "qty": filled_qty, "decision_ask": decision_price,
        "buy_fill": buy_px, "sell_fill": sell_px, "fees_gbp": fees,
        "buy_slippage_bps": (None if buy_px is None else
                             round((buy_px - decision_price)
                                   / decision_price * 1e4, 2)),
        "round_trip_cost_bps": (None if None in (buy_px, sell_px) else
                                round((buy_px - sell_px) / buy_px * 1e4
                                      + fees / (filled_qty * buy_px) * 1e4,
                                      2)),
        "model_round_trip_bps": 160.0,
    }
    (OUT / "probe_gbp10_result.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

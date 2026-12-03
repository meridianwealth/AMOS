"""The post-only FACT probe on Kraken: four acts, VALIDATE-ONLY. It cannot place an order.

F206 / CL-803 (research/R-CL803-maker-live-probe.md, research/R-CL803-1-probe-options.md). Kraken's own
pages leave three answers unstated: what a post-only order that would match returns, whether a GTD expiry
combines with the post flag, and what a cancel returns for an order that rested. One order settles each.
This script builds the four orders that would ask, and sends each to the venue with `validate` set, which
Kraken documents as "the order will be validated only, it will not trade in the matching engine".

THERE IS NO LIVE ARM, AND THAT IS DELIBERATE. A live resting order is a venue order and spends money: it is
Hussain's to allow (R-CL803-1, not yet put to him). `plan_acts` stamps `validate: True` on every request,
`validate_acts` refuses any request without it, and this file has no flag that removes it. The live arm is
a later build with its own ruling and its own record.

IT IS STILL AN ORDER SENDER, AND IS GATED AS ONE (F105; CL-919). It builds a venue adapter and calls its
submit, so `main` requires the machine's registered live root and holds the venue account's lock before the
adapter exists, exactly as the live senders do. It therefore does not run from a worktree or a copy.

EVERY FIGURE IS AN ARGUMENT, NONE IS A DEFAULT. How far "far" is, how long an order rests and how long the
at-touch order waits are parameters R-CL803-1's third step fixes with their basis. Nothing here chooses one.

THE FOUR ACTS, each a post-only BUY of the stated notional:
  1 expire    far below the bid, GTD with an expiry: does GTD combine with post, and what does expiry read as
  2 cancel    far below the bid, GTC, to be cancelled by its sender after a stated rest: what a cancel returns
  3 match     priced at the ask, so it would take liquidity: the venue's accepted-then-cancelled answer
  4 touch     at the bid, GTD with a timeout: the maker flag and fee of a real fill, or a real timeout

Usage:  py -3.14 scripts/postonly_probe_run.py --as-of 2026-11-20 --notional-gbp N --far-pct P
            --expire-s S --rest-s S --touch-timeout-s S
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

SYMBOL = "BTC-GBP"


class ProbePlanRefused(ValueError):
    """The plan cannot be built honestly from what it was given."""


def _on_tick(price: float, decimals: int, rounding) -> float:
    q = Decimal(1).scaleb(-decimals)
    return float(Decimal(repr(float(price))).quantize(q, rounding=rounding))


def plan_acts(*, bid: float, ask: float, notional_gbp: float, price_decimals: int,
              ordermin: float, far_pct: float, expire_s: int, rest_s: int,
              touch_timeout_s: int, symbol: str = SYMBOL) -> list:
    """The four requests, in order. Pure: no clock, no network, no default figure.

    A BUY's price is rounded DOWN onto the tick, so rounding can never carry a resting price toward the
    touch; the matching act's price is rounded UP for the same reason, the other way.
    """
    if not (bid > 0 and ask > 0 and ask >= bid):
        raise ProbePlanRefused(f"the touch is not a book: bid {bid!r}, ask {ask!r}")
    if not (0 < far_pct < 100):
        raise ProbePlanRefused(f"far_pct must be inside (0, 100), got {far_pct!r}")
    for name, value in (("expire_s", expire_s), ("rest_s", rest_s),
                        ("touch_timeout_s", touch_timeout_s)):
        if isinstance(value, bool) or int(value) != value or value <= 0:
            raise ProbePlanRefused(f"{name} must be whole positive seconds, got {value!r}")
    # F26 / CL-1034: an unread floor (the adapter's None) is refused, never planned on as 0.0.
    if (ordermin is None or isinstance(ordermin, bool) or not isinstance(ordermin, (int, float))
            or not (0 < ordermin < float("inf"))):
        raise ProbePlanRefused(
            f"the venue's minimum order size was not read (got {ordermin!r}): no plan without it")
    quantity = round(notional_gbp / ask, 8)
    if quantity < ordermin:
        raise ProbePlanRefused(
            f"quantity {quantity:.8f} is under the venue's minimum {ordermin}: a notional of "
            f"{notional_gbp} at {ask} cannot be ordered")
    far = _on_tick(bid * (1.0 - far_pct / 100.0), price_decimals, ROUND_FLOOR)
    touch = _on_tick(bid, price_decimals, ROUND_FLOOR)
    match = _on_tick(ask, price_decimals, ROUND_CEILING)
    if not far < touch:
        raise ProbePlanRefused(f"the far price {far} is not below the touch {touch}")

    def order(price, tif, **extra):
        return {"symbol": symbol, "side": "BUY", "order_type": "LIMIT", "quantity": quantity,
                "price": price, "post_only": True, "tif": tif, "validate": True, **extra}

    return [
        {"act": "expire", "asks": "does GTD combine with post, and what does an expiry read as",
         "expects_fill": False, "request": order(far, "GTD", expire_after_s=int(expire_s))},
        {"act": "cancel", "asks": "what a cancel returns for an order that rested",
         "expects_fill": False, "cancel_after_s": int(rest_s), "request": order(far, "GTC")},
        {"act": "match", "asks": "what a post-only order that would match is answered with",
         "expects_fill": False, "request": order(match, "GTC")},
        {"act": "touch", "asks": "the maker flag and fee of a real fill, or a real timeout",
         "expects_fill": None, "request": order(touch, "GTD", expire_after_s=int(touch_timeout_s))},
    ]


def validate_acts(adapter, acts: list) -> list:
    """Send each act VALIDATE-ONLY. A request that lost its validate stamp is refused, never sent."""
    out = []
    for act in acts:
        req = act["request"]
        if req.get("validate") is not True:
            raise ProbePlanRefused(
                f"act {act['act']!r} carries no validate stamp; this script places no order")
        try:
            res = adapter.submit_order(dict(req))
            out.append({"act": act["act"], "status": res.get("status"),
                        "payload": res.get("validated_payload"), "venue": res.get("raw")})
        except Exception as exc:                       # the venue's refusal IS the reading
            out.append({"act": act["act"], "status": "REFUSED", "error": repr(exc)[:300]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--notional-gbp", type=float, required=True)
    ap.add_argument("--far-pct", type=float, required=True)
    ap.add_argument("--expire-s", type=int, required=True)
    ap.add_argument("--rest-s", type=int, required=True)
    ap.add_argument("--touch-timeout-s", type=int, required=True)
    args = ap.parse_args(argv)

    # F105 (CL-374, CL-122), and CL-919: this file builds a venue adapter and calls its submit, so it is an
    # order sender in the money path's census and carries what every sender carries. It runs only from the
    # machine's REGISTERED live root, and it holds the venue account's lock for its whole run, so it never
    # talks to the venue beside a live runner. Both come before the adapter exists. That its sends are
    # validate-only is not an exemption: the gate and the lock are the sender's, not the order's.
    from adaptive_apex.runtime import account_lock, money_path
    print({"live_root": money_path.require_live_root("postonly_probe_run")})
    lock = account_lock.AccountLock("kraken", lock_dir=str(money_path.paths("live").lock_dir))
    print({"account_lock": lock.acquire(started=args.as_of, entry_point="postonly_probe_run")})
    try:
        return _probe(args)
    finally:
        lock.release()


def _probe(args) -> int:
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    from adaptive_apex.runtime import money_path
    from adaptive_apex.runtime.kill_switch import KillSwitch
    from adaptive_apex import secret_env

    ks = KillSwitch(str(money_path.paths("live").kill_switch)).check_settled()
    if ks["enabled"] is not True or ks["fail_closed"]:
        print(f"kill switch not enabled ({ks['status']}) - halt")
        return 1
    env = {}
    for line in secret_env.env_file_path(REPO).read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    adapter = LiveKrakenAdapter({"api_key": env["KRAKEN_API_KEY"],
                                 "api_secret": env["KRAKEN_API_SECRET"], "symbols": (SYMBOL,)})
    adapter.connect()
    ev = adapter.get_latest_market_event(SYMBOL)
    acts = plan_acts(bid=float(ev["bid"]), ask=float(ev["ask"]), notional_gbp=args.notional_gbp,
                     price_decimals=adapter._price_decimals(SYMBOL),
                     ordermin=adapter.dust_floor(SYMBOL), far_pct=args.far_pct,
                     expire_s=args.expire_s, rest_s=args.rest_s,
                     touch_timeout_s=args.touch_timeout_s)
    print(json.dumps({"as_of": args.as_of, "symbol": SYMBOL, "bid": ev["bid"], "ask": ev["ask"],
                      "placed": 0, "acts": acts, "validated": validate_acts(adapter, acts)},
                     indent=1, default=str))
    print("validate-only: no order was placed; the live arm is not built (R-CL803-1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

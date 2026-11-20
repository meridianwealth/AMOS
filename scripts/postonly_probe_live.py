"""F206 / CL-803, R-CL803-1 RULED (Hussain, "okay do it", ledger note ec880505): the post-only probe's
LIVE arm. It places the four fact orders on BTC-GBP at GBP 7 each, inside the coded bounds.

    py -3.14 scripts/postonly_probe_live.py --as-of 2026-11-20T16:00Z --run-id P803A
    py -3.14 scripts/postonly_probe_live.py --as-of ... --run-id P803A      # the same id = a RESTART:
                                                                            # reconcile, unwind, stop

It is the tested state machine `adaptive_apex/execution/postonly_probe_runner.py` (690b0b60, 4b6212a2;
its gate `scripts/mc_cl803_probe_runner.py` PASSED on run 3, 9d83778d), wired to the Kraken adapter by
`LiveVenue` below and nothing else. The bounds are the runner's, as ruled: at most 6 orders, GBP 14 at
risk, the venue's dead-man at 60 s renewed every 15 s, every fill unwound or a loud STRANDED record.

Before the adapter exists: the registered live root (F105) and the Kraken account lock, held for the whole
run, so it never runs beside a live runner. Before the first order: the kill switch enabled and settled,
the venue online, and NO open order on the account, since the dead-man cancels all of them.

Every venue answer goes to the run's journal, `data/live/postonly_probe/<run_id>.jsonl` under the live
root, one appended line per row; a restart with the same run id reads it and reconciles. The wall clock is
read here, at the edge, and passed to the runner (S8). Credentials are read from the secrets file and
never printed (S11).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution import postonly_probe_runner as R  # noqa: E402

SYMBOL = "BTC-GBP"

#: The ruled parameters (step 3 of research/R-CL803-1-probe-options.md, section 103; the gate's PARAMS),
#: each basis there. price_decimals is the venue's own, read at run time.
STEP3 = dict(symbol=SYMBOL, notional_gbp=7.0, far_pct=5.0, expire_s=300, rest_s=300,
             touch_timeout_s=300, unwind_post_s=300, deadman_s=60, renew_s=30, poll_s=15,
             max_orders=6, max_at_risk_gbp=14.0, qty_decimals=8)

_STATUS = {"OPEN": "open", "PENDING": "open", "FILLED": "filled", "CANCELLED": "canceled",
           "EXPIRED": "expired"}


class ProbeRefused(RuntimeError):
    """A precondition does not hold; nothing was sent."""


def map_submit_error(exc: BaseException) -> Exception:
    """A Kraken submit failure in the runner's terms. An answer that does not prove the order absent is
    a LOST answer (the runner then looks it up and never resends)."""
    from adaptive_apex.execution.venue_errors import VenueError as KrakenError
    from adaptive_apex.runtime.order_rejection import RejectionClass
    if not isinstance(exc, KrakenError):
        if isinstance(exc, ValueError):           # the adapter refused before any payload existed
            return R.VenueError(f"refused before sending: {exc}")
        return R.VenueLostAnswer(repr(exc)[:200])
    codes = " ".join(exc.codes)
    if "Rate limit" in codes:
        return R.VenueRateLimited(codes)
    if "cancel_only" in codes:
        return R.VenueCancelOnly(codes)
    if exc.order_may_exist:
        return R.VenueLostAnswer(codes)
    if exc.rejection_class == RejectionClass.PERMANENT:
        return R.VenueRefused(codes)
    return R.VenueError(codes)


class LiveVenue:
    """The runner's venue contract over `LiveKrakenAdapter`. A run reference maps to Kraken's
    `cl_ord_id` deterministically (`venue_client_order_id`), so a restart finds the same orders."""

    def __init__(self, adapter, symbol: str = SYMBOL):
        self.a = adapter
        self.symbol = symbol
        self.last: dict = {}                      # ref -> the adapter's last normalized answer

    @staticmethod
    def cid(ref: str) -> str:
        from adaptive_apex.execution.venue_errors import venue_client_order_id
        return venue_client_order_id(ref)

    def touch(self):
        ev = self.a.get_latest_market_event(self.symbol)
        return float(ev["bid"]), float(ev["ask"])

    def arm_deadman(self, timeout_s: int) -> None:
        self.a.cancel_all_orders_after(int(timeout_s))

    def submit(self, request: dict) -> dict:
        ref = request["client_order_id"]
        req = {k: v for k, v in request.items() if k != "client_order_id"}
        req["client_order_id"] = self.cid(ref)
        try:
            ans = self.a.submit_order(req)
        except Exception as exc:
            raise map_submit_error(exc) from exc
        return {"order_id": ans.get("order_id"), "status": ans.get("status")}

    def find(self, ref: str):
        st = self.a.find_order_by_client_id(self.cid(ref))
        if st is None:
            return None
        self.last[ref] = st
        return {"ref": ref, "state": _STATUS.get(st.get("status"), "open"),
                "filled_qty": float(st.get("filled_quantity") or 0.0),
                "avg_price": float(st.get("avg_fill_price") or 0.0) or None,
                "maker": None, "fee": float(st.get("fee") or 0.0),
                "cost": float(st.get("notional_cost") or 0.0), "reason": st.get("reason"),
                "raw_status": st.get("raw_status")}

    def cancel(self, ref: str) -> dict:
        st = self.last.get(ref) or self.a.find_order_by_client_id(self.cid(ref))
        if st is None:
            return {"result": "unknown_order"}
        try:
            self.a.cancel_order(st["order_id"])
        except Exception as exc:
            if "Unknown order" in " ".join(getattr(exc, "codes", ()) or ()):
                return {"result": "unknown_order"}
            raise
        return {"result": "canceled"}


class FileJournal:
    """One JSON line per row, appended under the append lock; `rows()` reads the file back."""

    def __init__(self, path: pathlib.Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, row: dict) -> None:
        from adaptive_apex.governance.locked_append import append_line
        # append_line adds the row end itself and refuses a row holding a newline. The first live run
        # (Hussain, 2026-11-20, run P803A) crashed here, at the first row and before any order, because
        # a newline was passed. json.dumps escapes any newline inside a value, so one row stays one line.
        append_line(self.path, json.dumps(row, sort_keys=True, default=str))

    def rows(self) -> list:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]


class WallClock:
    def now(self) -> float:
        return time.time()

    def sleep(self, s: float) -> None:
        time.sleep(s)


def preflight(adapter, symbol: str = SYMBOL) -> dict:
    """Refuse unless the venue is online and the ACCOUNT holds no open order (the dead-man cancels every
    order of the account, so the probe runs only while none rests)."""
    sysst = adapter.system_status()
    if sysst.get("status") != "online":
        raise ProbeRefused(f"venue status {sysst.get('status')!r}, not online")
    open_orders = adapter.list_open_orders()
    if open_orders:
        raise ProbeRefused(f"{len(open_orders)} open order(s) on the account; the dead-man would "
                           "cancel them. Nothing sent")
    return {"venue": sysst, "open_orders": 0}


def fee_answer(venue: LiveVenue, rows: list) -> list:
    """Each filled order's fee rate as the venue charged it: fee / cost in bps (the maker-fee answer)."""
    out = []
    for ref, st in sorted(venue.last.items()):
        filled = float(st.get("filled_quantity") or 0.0)
        cost = float(st.get("notional_cost") or 0.0)
        if filled > 0 and cost > 0:
            out.append({"ref": ref, "side": st.get("side"), "order_type": st.get("order_type"),
                        "post_only": st.get("post_only"), "filled_qty": filled, "cost": cost,
                        "fee": float(st.get("fee") or 0.0),
                        "fee_bps": round(float(st.get("fee") or 0.0) / cost * 1e4, 2),
                        "reason": st.get("reason")})
    return out


def run(adapter, *, run_id: str, journal, clock, price_decimals: int) -> dict:
    params = R.ProbeParams(price_decimals=price_decimals, **STEP3)
    venue = LiveVenue(adapter)
    restart = bool([r for r in journal.rows() if r.get("run_id") == run_id])
    if not restart:
        preflight(adapter)
    out = R.ProbeRunner(run_id=run_id, venue=venue, clock=clock, journal=journal, params=params).run()
    out["fees"] = fee_answer(venue, journal.rows())
    out["restart"] = restart
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--run-id", required=True, help="letters and digits; the same id again = restart")
    args = ap.parse_args(argv)
    if not args.run_id.isalnum():
        print("run id must be letters and digits")
        return 2
    # F105 (CL-374, CL-122): an order sender runs only from the registered live root, holding the
    # account's lock for its whole run. Both come before the adapter exists.
    from adaptive_apex.runtime import account_lock, money_path
    print({"live_root": money_path.require_live_root("postonly_probe_live")})
    live = money_path.paths("live")
    lock = account_lock.AccountLock("kraken", lock_dir=str(live.lock_dir))
    print({"account_lock": lock.acquire(started=args.as_of, entry_point="postonly_probe_live")})
    try:
        return _live(args, live)
    finally:
        lock.release()


def _live(args, live) -> int:
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    from adaptive_apex.runtime.kill_switch import KillSwitch
    from adaptive_apex import secret_env

    ks = KillSwitch(str(live.kill_switch)).check_settled()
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
    journal = FileJournal(live.root / "data" / "live" / "postonly_probe" / f"{args.run_id}.jsonl")
    try:
        out = run(adapter, run_id=args.run_id, journal=journal, clock=WallClock(),
                  price_decimals=adapter._price_decimals(SYMBOL))
    except ProbeRefused as exc:
        print(f"REFUSED, nothing sent: {exc}")
        return 1
    print(json.dumps(out, indent=1, default=str))
    print(f"journal: {journal.path}")
    return 3 if out.get("stranded") else 0


if __name__ == "__main__":
    raise SystemExit(main())

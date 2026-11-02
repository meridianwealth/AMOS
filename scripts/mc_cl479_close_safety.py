"""CL-479 close-safety gate: is an order sent while the venue is shut robust from send to close?

PRE-REGISTRATION (written 2026-11-02 before the first run; any change after it is
recorded in research/R-CL479-equity-order-session.md section 11 with its reason;
numbered 10 in the draft this was written against, renumbered when it landed):

Each world drives the SHIPPED code (order_session, the T2 order edge, LiveBot's
lifecycle sync, the live-order cost reader). Each invariant must hold on the
CLEAN reading, and each PLANT, a deliberately broken copy, must read RED, which
proves the check can fire. A shipped invariant that does not hold is reported
RED by name. That is a finding for the build, never a reason to loosen the
check.

  W1  THIN AUCTION. An unpriced after-close order is permitted only if
      notional <= AUCTION_CAP x auction share x median daily traded value.
      AUCTION_CAP = 10%, chosen a priori. The shares are a priori: 1.3% for an
      LSE ETF (Dimensional, grade B) and 1.0% for a US listing (NYSE and
      Nasdaq research, grade B). The daily traded value is derived from data:
      the cache's last 252 days. The invariant reads the resolver at the T2
      pilot notional (the envelope's) and at GBP 5,000.
  W2  QUEUED ORDER, OVERNIGHT. A T2 order sent after the close is accepted
      and fills at the open, hours after the 30 s wait ends. The fill must
      reach the estate's live-cost reader (`exchange_rate_wire.live_costs`).
      Counted as "without a fill" for ever is RED.
  W3  HALTED OR DELAYED OPEN. The broker ends the order unfilled with each
      terminal word the IBKR adapter can emit (CANCELLED, INACTIVE,
      REJECTED). After two identical reads LiveBot must leave ENTRY_SUBMITTED.
      Stuck is RED.
  W4  BROKER REFUSES OPG. The adapter raises. The T2 edge must return REFUSED
      with a reason naming market-on-open and write no order row.
  W5  CUTOFF. No market-on-open is resolved between LAST_SUBMIT and the open,
      on any 2026 weekday at one-minute resolution, for every auction
      listing.
  W6  CLEAN US. AMD.US at 21:00 UTC on a weekday resolves NEXT_OPEN_AUCTION
      MKT OPG, and in session resolves IN_SESSION MKT DAY.
  W7  CAPPED LIMIT MISS (the DESIGN, not built). A buy capped at
      last close x (1 + c) misses when the open exceeds the cap. The miss
      rate is measured on ISUS for c in {0.5, 1, 2}%. The invariant is the
      design's: a miss is a record with a reason, and the target is
      re-evaluated at the next decision. It is checked on the model only.

AMENDMENT, after the shipped RED and before the build (recorded in the
research note section 12 with its reason): W2 drives the build's re-read,
`t2_live_run._settle_held`, after the wait, with the venue reporting the
fill at the open; and it adds two outcomes the ruling names: an order the
venue ends INACTIVE is recorded as a MISS with the venue's word, and an
order the venue still holds writes nothing and stays unsettled. The plant
"the re-read never runs" must read RED. No invariant was loosened.

Decision rule: GREEN only if every invariant holds on the shipped code and
every plant reads RED. A failure is printed with the world and the reason.
Exit 0 GREEN, 1 RED.

Run: py -3.14 scripts/mc_cl479_close_safety.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import statistics as st
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.execution import order_session as osn  # noqa: E402
from adaptive_apex.execution import live_ibkr_adapter as lia  # noqa: E402
from adaptive_apex.runtime import live_lifecycle as llc  # noqa: E402
from adaptive_apex.runtime import session_calendar as sc  # noqa: E402

UTC, NY, LON = ZoneInfo("UTC"), ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
CACHE = REPO / "data" / "cache"
AUCTION_CAP = 0.10
AUCTION_SHARE = {"lse": 0.013, "ibkr": 0.010}
FX_GBP = {"lse": 1 / 100.0, "ibkr": 1 / 1.30}   # LSE prices in pence; USD->GBP a priori
STEMS = {"ISUS": "ISUS_LSE", "AMD.US": "AMD_US", "CHRW.US": "CHRW_US", "SPY.US": "SPY_US"}


def _adv_gbp(stem: str, cal: str) -> float:
    rows = [r for r in csv.DictReader((CACHE / f"{stem}_ohlcv.csv").open(encoding="utf-8"))
            if r["date"] >= "2025-11-01"]
    return st.median(float(r["volume"]) * float(r["close"]) for r in rows) * FX_GBP[cal]


def _pilot_gbp() -> float:
    return float(json.loads((REPO / "data" / "tester" / "t2_envelope_v1.json")
                            .read_text(encoding="utf-8"))["pilot_notional_gbp"])


# ------------------------------------------------------------------ worlds

def w1_thin_auction(resolve) -> list:
    """The resolver may queue an unpriced auction order only within the cap."""
    bad, at = [], dt.datetime(2026, 11, 3, 18, 0, tzinfo=LON)    # both venues shut
    for sym, stem in STEMS.items():
        cal = osn.LISTINGS[sym].calendar
        room = AUCTION_CAP * AUCTION_SHARE[cal] * _adv_gbp(stem, cal)
        for notional in (_pilot_gbp(), 5000.0):
            r = resolve(sym, "ibkr", at, notional)
            if r.session == osn.NEXT_OPEN_AUCTION and notional > room:
                bad.append(f"W1 {sym} GBP {notional:,.0f} queued into an auction with "
                           f"GBP {room:,.0f} of room")
    return bad


class _T2Adapter:
    """Accepts the order, then reports per the world: queued through the
    fill wait, then at the open (`opened`) what the world says happened."""
    def __init__(self, world):
        self.world, self.reads, self.opened = world, 0, False

    def connect(self):
        pass

    def get_latest_market_event(self, sym):
        return {"last": 100.0, "bid": 99.9, "ask": 100.1}

    def submit_order(self, order):
        if self.world == "refuse":
            raise ValueError("market-on-open refused: the contract's rules do not allow OPG")
        return {"order_id": "Q1", "status": "OPEN", "filled": False}

    def get_order_status(self, oid):
        self.reads += 1
        if not self.opened or self.world == "queued_still":
            return {"status": "OPEN", "lifecycle": "live", "filled_quantity": 0}
        if self.world == "halted":
            return {"status": "INACTIVE", "lifecycle": "terminal", "filled_quantity": 0}
        return {"status": "FILLED", "lifecycle": "terminal", "filled": True,
                "filled_quantity": 0.25, "avg_fill_price": 100.4, "fee": 0.35}


def _t2_send(world, send_time, live_costs=None, settle=None):
    import t2_live_run as t2
    from adaptive_apex.testing import exchange_rate_wire as erw
    adapter = _T2Adapter(world)
    with tempfile.TemporaryDirectory() as d:
        saved = (t2.LIVE_ORDERS, t2.FILL_WAIT_S, t2.FILL_POLL_S)
        t2.LIVE_ORDERS, t2.FILL_WAIT_S, t2.FILL_POLL_S = Path(d) / "live_orders.jsonl", 0.0, 0.0

        def _rows():
            return [json.loads(x) for x in t2.LIVE_ORDERS.read_text(encoding="utf-8").splitlines()] \
                if t2.LIVE_ORDERS.exists() else []
        try:
            out = t2._live_order_held(lambda v, c: adapter, osn_router(), "ibkr",
                                      "AMD.US", 25.0, "S-W2", "2026-11-03", send_time=send_time)
            # the next cycle, after the open: the shipped re-read
            adapter.opened = True
            (settle or t2._settle_held)(adapter, _rows(), "2026-11-03")
            rows = _rows()
        finally:
            t2.LIVE_ORDERS, t2.FILL_WAIT_S, t2.FILL_POLL_S = saved
    # the broker fills the queued order at the open, after the wait: the
    # estate's live-cost reader is what would have to learn of it
    priced, without = (live_costs or erw.live_costs)(rows)
    return out, rows, priced, without


def osn_router():
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    return LiveOrderRouter


def w2_queued_overnight(live_costs=None, settle=None) -> list:
    at = dt.datetime(2026, 11, 2, 22, 0, tzinfo=UTC)
    out, rows, priced, without = _t2_send("queued", at, live_costs, settle)
    orders = [r for r in rows if not r.get("settles")]
    if out.get("state") != "LIVE_ORDER_SUBMITTED" or len(orders) != 1:
        return [f"W2 the queued order was not sent and recorded: {out}"]
    if orders[0]["order"].get("tif") != "OPG":
        return [f"W2 the queued order is not market-on-open: {orders[0]['order'].get('tif')}"]
    if not priced or without:
        return [f"W2 the queued order's fill at the open never reaches the record: "
                f"{len(without)} row(s) counted without a fill ({without[0][1] if without else '-'}); "
                f"no reader re-reads the order after the {orders[0].get('fill_why')!r} wait"]
    bad = []
    # a halted open: the venue ends it INACTIVE; the outcome is a MISS with its word
    _o, rows, _p, without = _t2_send("halted", at, live_costs, settle)
    if not without or "INACTIVE" not in without[0][1]:
        bad.append(f"W2 an order the venue ended INACTIVE is not recorded as a miss with "
                   f"its reason: {without}")
    # still queued at the next read: nothing is written, it stays unsettled
    _o, rows, _p, _w = _t2_send("queued_still", at, live_costs, settle)
    if any(r.get("settles") for r in rows):
        bad.append("W2 an order the venue still holds was settled")
    return bad


def w3_halted_open(terminal=None) -> list:
    from tests.test_live_bot_wiring import _bot
    bad = []
    words = sorted(w for w in set(lia.IBKR_STATUS_WORDS.values()) & lia._TERMINAL_WORDS
                   if w != "FILLED")
    saved = llc.TERMINAL_UNFILLED
    from adaptive_apex.runtime import live_bot as lb
    saved_lb = getattr(lb, "TERMINAL_UNFILLED", None)
    if terminal is not None:
        llc.TERMINAL_UNFILLED = terminal
        if saved_lb is not None:
            lb.TERMINAL_UNFILLED = terminal
    try:
        for w in words:
            bot = _bot()
            bot.lifecycle.on_entry_submitted("H1")
            msg = {"order_id": "H1", "broker": "ibkr",
                   "status": {"status": w, "requested_quantity": 0.001,
                              "filled_quantity": 0.0, "remaining_quantity": 0.001,
                              "avg_fill_price": 0.0, "symbol": "BTC-USD"},
                   "fills": []}
            for _ in range(2):
                bot.sync_order_into_lifecycle(dict(msg))
            if bot.lifecycle.position.state == "ENTRY_SUBMITTED":
                bad.append(f"W3 broker word {w}: the entry stays ENTRY_SUBMITTED after two reads")
    finally:
        llc.TERMINAL_UNFILLED = saved
        if saved_lb is not None:
            lb.TERMINAL_UNFILLED = saved_lb
    return bad


def w4_broker_refuses() -> list:
    out, rows, _p, _w = _t2_send("refuse", dt.datetime(2026, 11, 2, 22, 0, tzinfo=UTC))
    if out.get("state") != "REFUSED" or "market-on-open" not in out.get("why", "") or rows:
        return [f"W4 a broker refusal was not recorded as REFUSED with its reason: {out}, rows={len(rows)}"]
    return []


def w5_cutoff(resolve) -> list:
    bad = []
    cal = sc.build_default_session_calendar()
    for sym, lst in osn.LISTINGS.items():
        if lst.asset_class != "equity" or not lst.opening_auction:
            continue
        vc = cal.for_venue(lst.calendar)
        tz = ZoneInfo(vc.timezone)
        d = dt.date(2026, 1, 1)
        while d.year == 2026 and len(bad) < 5:
            if d.weekday() in vc.trading_weekdays and d not in vc.holidays(2026):
                t = dt.datetime.combine(d, osn.LAST_SUBMIT[lst.calendar], tz) + dt.timedelta(minutes=1)
                while t.time() < vc.open_time:
                    if resolve(sym, "ibkr", t, 1.0).session == osn.NEXT_OPEN_AUCTION:
                        bad.append(f"W5 {sym} {t.isoformat()} market-on-open inside the cutoff margin")
                        break
                    t += dt.timedelta(minutes=1)
            d += dt.timedelta(days=1)
    return bad


def w6_clean_us(resolve) -> list:
    bad = []
    r = resolve("AMD.US", "ibkr", dt.datetime(2026, 11, 2, 21, 0, tzinfo=UTC), 25.0)
    if (r.session, r.order_type, r.tif) != (osn.NEXT_OPEN_AUCTION, "MKT", "OPG"):
        bad.append(f"W6 AMD.US after the close resolved {r}")
    r = resolve("AMD.US", "ibkr", dt.datetime(2026, 11, 2, 12, 0, tzinfo=NY), 25.0)
    if (r.session, r.tif) != (osn.IN_SESSION, "DAY"):
        bad.append(f"W6 AMD.US in session resolved {r}")
    return bad


def capped_limit(prev_close, opened, cap):
    """The DESIGN of the capped route (not built): a buy capped at
    prev_close x (1 + cap). Returns (filled, record)."""
    limit = prev_close * (1 + cap)
    if opened <= limit:
        return True, {"outcome": "FILLED", "price": opened}
    return False, {"outcome": "MISS", "reason": f"open {opened:.4f} above the cap {limit:.4f}",
                   "next": "re-evaluate at the next decision"}


def w7_capped_limit(model=capped_limit) -> tuple:
    rows = [r for r in csv.DictReader((CACHE / "ISUS_LSE_ohlcv.csv").open(encoding="utf-8"))
            if r["date"] >= "2020-10-01"]
    rates, bad = {}, []
    for c in (0.005, 0.01, 0.02):
        miss = 0
        for a, b in zip(rows, rows[1:]):
            f0 = float(a["adjusted_close"]) / float(a["close"])
            f1 = float(b["adjusted_close"]) / float(b["close"])
            ok, rec = model(float(a["close"]) * f0, float(b["open"]) * f1, c)
            if not ok:
                miss += 1
                if rec.get("outcome") != "MISS" or not rec.get("reason") or not rec.get("next"):
                    bad.append(f"W7 a capped-limit miss was not recorded as a MISS with a reason: {rec}")
                    break
        rates[c] = miss / (len(rows) - 1)
    return bad, rates


# ------------------------------------------------------------------ run

def shipped_resolve(sym, venue, at, notional):
    from adaptive_apex.execution import auction_capacity
    return auction_capacity.resolve(sym, venue, at, notional)


def main() -> int:
    findings = {}
    findings["W1"] = w1_thin_auction(shipped_resolve)
    findings["W2"] = w2_queued_overnight()
    findings["W3"] = w3_halted_open()
    findings["W4"] = w4_broker_refuses()
    findings["W5"] = w5_cutoff(shipped_resolve)
    findings["W6"] = w6_clean_us(shipped_resolve)
    w7, rates = w7_capped_limit()
    findings["W7"] = w7
    for k, v in findings.items():
        print(f"SHIPPED {k}: {'GREEN' if not v else 'RED'}")
        for line in v[:3]:
            print("    ", line)
    print("W7 capped-limit miss rate on ISUS (design, not built): "
          + ", ".join(f"cap {c*100:.1f}% -> {r*100:.1f}% of days" for c, r in rates.items()))

    # plants: each must read RED, proving the check can fire
    plants = {
        "W1 sends any size": w1_thin_auction(lambda s, v, a, n: osn.OrderSession(
            osn.NEXT_OPEN_AUCTION, "MKT", "OPG", "plant")),
        "W2 reader drops the row": w2_queued_overnight(lambda rows: ([], [])),
        "W2 the re-read never runs": w2_queued_overnight(settle=lambda a, r, d: None),
        "W3 terminal set emptied": w3_halted_open(frozenset()),
        "W5 no margin": w5_cutoff(lambda s, v, a, n: osn.OrderSession(
            osn.NEXT_OPEN_AUCTION, "MKT", "OPG", "plant")),
        "W6 status quo": w6_clean_us(lambda s, v, a, n: osn.OrderSession(
            osn.IN_SESSION, "MKT", "DAY", "plant")),
        "W7 miss dropped": w7_capped_limit(lambda p, o, c: (o <= p * (1 + c), {}))[0],
    }
    ok_plants = True
    for k, v in plants.items():
        print(f"PLANT {k}: {'RED (caught)' if v else 'GREEN (MISSED)'}")
        ok_plants = ok_plants and bool(v)
    shipped_ok = not any(findings.values())
    print("GATE", "GREEN" if (shipped_ok and ok_plants) else "RED",
          "" if shipped_ok else "(shipped RED: " + ", ".join(k for k, v in findings.items() if v) + ")")
    return 0 if (shipped_ok and ok_plants) else 1


if __name__ == "__main__":
    raise SystemExit(main())

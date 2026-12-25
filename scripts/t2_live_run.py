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

Dated note, 2026-09-19 (build order line 13, item 11): every priced
strategy's `budget` block carries `evidence` (the evidence-sizing record:
informative count, t^2, shrink, full Kelly, the sized fraction) and
`bound` (the 2x-Kelly bound in words) — on NOT VIABLE and below-floor
rows too, so the record shows evidence accumulating. The T1 equity path
is read from `T1_STATE` (a module constant, so a planted pass can point
it at a fixture).

Dated note, 2026-09-19 (build order line 11, item 2, R-B): the cost dial
is resolved per strategy from the cost registry as of `--as-of`, round
trip (`testing/cost_dial.py`); the per-class table is gone. A strategy
whose instrument the registry cannot price is REFUSED with the
registry's reason and is keyed to no pool. Every status row carries
`cost`: the dial's provenance, the pool's dial, and the F28 margin.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.asset_access import (        # noqa: E402
    asset_class_of, leg_key, legs_of)
from adaptive_apex.testing.budget_estimator import (    # noqa: E402
    estimate_budget)
from adaptive_apex.testing.shortfall_pool import (      # noqa: E402
    pool_shortfalls)
from adaptive_apex.testing.promotion_judge import (     # noqa: E402
    t2_promotion_gate)
from adaptive_apex.execution.live_route import live_route_absent_reason
# F200 (CL-100): every append to a live store is under the store's OS lock
from adaptive_apex.governance.locked_append import open_append  # noqa: E402
from adaptive_apex.testing.t2_live_gate import (        # noqa: E402
    LiveGateClosed, LiveGateMisuse, order_notional_gbp, require_authority)
from adaptive_apex.testing.containment import (          # noqa: E402
    fidelity_block, venue_fidelity_absent)

REG = REPO / "data" / "tester" / "registry.jsonl"
#: CL-395: the root whose `config/void_evidence.yaml` T2 honours (a plant
#: points it at its own root; live, the repository).
VOID_ROOT = REPO
#: F03 (CL-847, CL-814): the roots whose screening register and measured
#: spread stores T2 reads (a plant points each at its own root; live, the
#: repository), as `VOID_ROOT` is pointed.
SCREENING_ROOT = REPO
SPREAD_ROOT = REPO
#: F03 / CL-814 (R-CL814-1): where the convention re-check store is read.
RECHECK_ROOT = REPO
LIVE_ORDERS = REPO / "data" / "tester" / "live_orders.jsonl"
#: F74 / CL-1600 (2026-12-23): the two stores the runner reads beyond its named
#: files, as SEAMS a planted world points at its own copy (`tests/t2_screened_world.py`),
#: as it points `SCREENING_ROOT`. Before this, seven reads named these paths literally,
#: so a plant read the tree's live fx and series cache through the link in the linked
#: tree and nothing in an unlinked worktree: `test_cost_dial`'s planted pass read
#: 1194.48 there (GBPUSD 1.3395 cached) and 1600.0 here (the a-priori 1:1).
#: None means "under REPO, read at call time", so a plant that repoints `REPO` (the
#: F68 and CL-869 plants) still moves these reads; a planted world sets them directly.
CACHE_DIR = None
LIVE_DIR = None


def _cache_dir():
    return CACHE_DIR if CACHE_DIR is not None else REPO / "data" / "cache"


def _live_dir():
    return LIVE_DIR if LIVE_DIR is not None else REPO / "data" / "live"

#: Execution venue per asset class — the registry's own rule: Kraken is
#: crypto's TRADING venue (never its data vendor); IBKR carries equities
#: and, from 2026-09-19 (build order line 11), fx — the registry's three
#: fx-cross schedules are registered AT ibkr (addenda 266/267), and this
#: map lacking fx is why fx strategies could be keyed to no pool. Used
#: for POOLING and the live-order transport; the cost DIAL takes its
#: venue from the schedule that resolves (`testing/cost_dial.py`).
VENUE_BY_CLASS = {"crypto": "kraken", "equity": "ibkr", "fx": "ibkr"}


#: CL-276: how long the pilot waits for its fill through the venue's own
#: status read. Chosen a priori: a market pilot fills in seconds (the GBP 10
#: Kraken probes, addendum 291), and the IBKR adapter's own submit already
#: polls; past this the row says no fill was found and the reader counts it.
FILL_WAIT_S = 30.0
FILL_POLL_S = 2.0


def _venue_fidelity(costs: list, gaps: list, dial_rec) -> dict:
    """CL-276: T2's venue fidelity reading for one strategy — its realised
    live costs against the registry's all-in at the pilot size, or the
    declared absence saying how many live rows carry no cost and why."""
    a = getattr(dial_rec, "at_notional", None) or {}
    total, flat = a.get("total_round_trip_bps"), a.get("flat_round_trip_bps")
    if not costs:
        why = (f"no venue fill with a realised cost yet ({len(gaps)} live row(s) "
               f"without one" + (f": {gaps[0][:80]}" if gaps else "") + ")")
        return venue_fidelity_absent(why)
    if not total or total <= 0:
        return venue_fidelity_absent("no registry all-in at the pilot size to read against")
    return fidelity_block(costs, d_fill=float(total) / 2.0,
                          flat_per_fill_bps=(float(flat) / 2.0 if flat is not None
                                             and 0 <= flat < total else None),
                          sample_source="venue")


def _reference_quote(event: dict) -> tuple:
    """CL-276: the quote MIDPOINT at submission when the venue gives a bid
    and an ask; the last price otherwise, with the basis named."""
    try:
        bid, ask = float(event.get("bid") or 0), float(event.get("ask") or 0)
    except (TypeError, ValueError):
        bid = ask = 0.0
    if bid > 0 and ask > 0 and ask >= bid:
        return (bid + ask) / 2.0, "mid"
    last = float(event.get("last") or event.get("price") or event.get("close") or 0)
    return (last if last > 0 else None), ("last" if last > 0 else "none")


def _sizing_price(event: dict) -> tuple:
    """F268 / CL-1330, CL-1375: the price a pilot is sized by. The last trade
    under any of the adapters' keys (`last`, IBKR's `close` = field 31,
    Kraken's `price`); with none, the bid/ask midpoint when the quote is
    two-sided and uncrossed; else 0.0 (refused by the caller). The basis is
    named. Before, only `last` or `close` were read, so every Kraken order and
    every IBKR quote without a last trade was refused as "no live price"."""
    for key in ("last", "close", "price"):
        try:
            v = float(event.get(key) or 0)
        except (TypeError, ValueError):
            v = 0.0
        if v > 0:
            return v, key
    px, basis = _reference_quote(event)
    return (float(px), basis) if px and basis == "mid" else (0.0, "none")


def _bounded_sizing(quote_px: float, quote_basis: str, decision_px) -> tuple:
    """F268 / CL-1372 (research/R-F268-quote-grade-and-collar.md): the price a
    pilot's quantity is divided by is the HIGHER of the venue's quote and the
    decision bar's price, so neither price's error can grant size: a quote
    82% below the decision price no longer sends 5.6 times the notional, and
    a market that has fallen since the bar sends a little less, never more.
    No new number: the bound is the two prices the path already reads. With
    no decision bar the quote alone sizes it, and the basis says so.
    Both prices are in the venue's unit (`_decision_bar`, CL-1343: pence on
    an LSE line, as IBKR quotes it)."""
    q = float(quote_px)
    try:
        d = float(decision_px) if decision_px is not None else None
    except (TypeError, ValueError):
        d = None
    if d is None or d <= 0:
        return q, f"quote ({quote_basis}); no decision price to bound it"
    if d > q:
        return d, f"decision_price (above the quote's {quote_basis})"
    return q, f"quote ({quote_basis})"


#: F268 / CL-1510, RULED R-CL1510-1 ("yes", ledger addendum 1949; four steps
#: research/R-CL1510-1-order-edge-refusal.md, gate scripts/mc_cl1510_1_band.py):
#: the widest distance a T2 send's venue quote may lie from its decision price.
#: Provenance: chosen a priori, informed by data. On T2's 35-name roster over the
#: last 500 bars it refuses 2 of 17,500 real one-session moves (0.011%), and
#: every x100, /100 and 82%-low quote and 90.1% of wrong-instrument quotes; it
#: equals LULD's widest band for a stock above $0.75 (23rd Amendment), applied to
#: a horizon of up to a session where LULD's is five minutes.
QUOTE_DECISION_BAND = 0.20


def _edge_refusal(venue: str, quote_px: float, decision_px, quote: dict):
    """F268 / CL-1510 (R-CL1510-1, O1' with O4b): why a T2 send is refused at
    the order edge, or None. Read after the quote and the decision price,
    before anything is sized, journalled or sent:
    * no decision price: the band cannot be checked and the decision is not on
      the record, so the send fails closed (the estate's unreadable-input rule,
      as CL-1501's cash check);
    * the quote more than QUOTE_DECISION_BAND from the decision price, both in
      the venue's unit and both read for the venue symbol the order goes to, so
      a wrong unit, a wrong instrument or a bad print is refused, not sized;
    * an IBKR quote IBKR answered with no grade (`reference_grade` NO_ANSWER,
      `ibkr_entitlement.verdict_of`: "An absent grade is NO_ANSWER, never
      realtime"); the connector asks for field 6509 since CL-1332/1333.
    No age bound and no realtime-only rule (the ruling's O3 and O4a, not taken).
    Each refusal states the two prices and the band."""
    try:
        d = float(decision_px) if decision_px is not None else None
    except (TypeError, ValueError):
        d = None
    if d is None or d <= 0:
        return ("CL-1510: no decision price on record for this send, so the quote "
                "cannot be checked against it; refused (fail closed, R-CL1510-1)")
    q = float(quote_px)
    gap = abs(q / d - 1.0)
    if gap > QUOTE_DECISION_BAND:
        return (f"CL-1510: the {venue} quote {q:g} is {gap:.1%} from the decision "
                f"price {d:g}, beyond the {QUOTE_DECISION_BAND:.0%} band (R-CL1510-1); "
                "a wrong unit, instrument or print is not sent")
    if venue == "ibkr" and (quote or {}).get("reference_grade") == "NO_ANSWER":
        return ("CL-1510: IBKR answered this quote with no market-data grade "
                "(field 6509 absent: NO_ANSWER), so it is not sent on it (R-CL1510-1, O4b)")
    return None


def _quote_read(event: dict, venue: str, send_epoch) -> dict:
    """F268 / CL-1202: what the order record must say about its quote. The
    venue's grade as sent (`quote_mode`, IBKR field 6509) and as read by the
    estate's one reader of it (`ibkr_entitlement.verdict_of`, first letter;
    absent is NO_ANSWER, never realtime); None where the venue's event has no
    grade field at all (Kraken). The quote's age at the send, from the
    event's ORIGIN time (`ts`, CL-72) and the threaded send time, never a
    clock read (S8). The venue's own delay for the grade, from the one
    registered table (`spread_estimate.QUOTE_GRADE_DELAY_MINUTES`: IBKR US
    delayed, 15 minutes), None where none is on the record."""
    from adaptive_apex.connectors.ibkr_entitlement import verdict_of
    from adaptive_apex.execution.spread_estimate import QUOTE_GRADE_DELAY_MINUTES
    graded = "quote_mode" in event
    mode = event.get("quote_mode") if graded else None
    grade = verdict_of(mode) if graded else None
    origin = _epoch(event.get("ts"))
    age = (round(float(send_epoch) - origin, 3)
           if origin is not None and send_epoch is not None else None)
    delay = None
    if graded:
        by_venue = QUOTE_GRADE_DELAY_MINUTES.get(str(mode or "")[:1], {})
        delay = by_venue.get(venue, by_venue.get(None))
    return {"quote_mode": mode, "reference_grade": grade, "quote_ts": event.get("ts"),
            "quote_age_s": age, "quote_delay_min": delay}


def _graded(quote: dict) -> dict:
    """What the cost row (`live_orders.jsonl`, `exchange_rate_wire.live_costs`'
    one input) carries of `_quote_read`: the grade and the raw value, and only
    where the venue graded its quote. The reader reads an absent grade as no
    grade, exactly as before; the age, the delay and the sizing basis are the
    ORDER's, and stay on its SUBMIT_INTENT."""
    if quote.get("reference_grade") is None:
        return {}
    return {"quote_mode": quote.get("quote_mode"),
            "reference_grade": quote.get("reference_grade")}


#: F268 / CL-1331: the venue words for an order that may still trade (Kraken
#: through `live_kraken_adapter._normalize_order`; IBKR's own words through
#: `live_ibkr_adapter.IBKR_STATUS_WORDS`, which its `get_order_status` returns
#: verbatim beside `lifecycle`). A fill read under one of these is PART of the
#: order's fill: Kraken's `vol_exec` is cumulative while the order is 'open'.
_WORKING = frozenset({"OPEN", "PENDING", "PENDING_CANCEL", "SUBMITTED", "PRESUBMITTED",
                      "PENDINGSUBMIT", "PENDINGCANCEL", "PARTIALLY_FILLED", "PARTIAL",
                      "PENDING_LOOKUP", "UNKNOWN", "LOOKUP_FAILED"})


def _fill_complete(st: dict) -> bool:
    """F268 / CL-1331: whether the fill a status carries is the order's WHOLE
    fill, i.e. the order will not trade again. The venue's own branch decides
    where it gives one (IBKR's `lifecycle`); else its word: a WORKING word
    (`_WORKING`: each adapter's own words for an order that may still trade,
    and UNKNOWN) is not final, and any other word is (FILLED, CLOSED, an end
    word with part filled), as every fill was read before CL-1331. With no
    word, a status that says `filled` (a submit result the adapter polled to
    Filled, or a row written before CL-1331) is final; a bare quantity is not,
    so it is read again rather than closed on a guess."""
    life = st.get("lifecycle")
    if life == "terminal":
        return True
    if life == "live":
        return False
    word = str(st.get("status") or "").strip().upper()
    if word in _WORKING:
        return False
    if word:
        return True
    return bool(st.get("filled"))


def _fill_block(st: dict):
    """The fill a venue status carries, or None when it carries none.
    F268 / CL-1331: `complete` says whether it is the order's whole fill
    (`_fill_complete`); a partial is kept, and read again until it is."""
    filled = bool(st.get("filled")) or float(st.get("filled_quantity") or 0) > 0
    if not filled:
        return None
    blk = {"filled": True, "avg_fill_price": st.get("avg_fill_price"),
           "filled_quantity": st.get("filled_quantity"),
           "fee": st.get("fee"), "status": st.get("status"),
           "complete": _fill_complete(st)}
    # F132 / CL-524: the VENUE's fill time where its status carries one
    # (Kraken `closetm` as `close_time`; IBKR's last execution as `close_time`
    # or `fill_ts`), kept for the order journal's FILL row. Absent, nothing
    # is added: an untimed fill is recorded as untimed, never stamped.
    for k in ("close_time", "fill_ts", "fill_time_basis"):
        if st.get(k) not in (None, ""):
            blk[k] = st.get(k)
    # CL-277 (2026-11-13): the fee's provenance travels with it — the venue's
    # own sum in money and the unit scale where read, the reason where
    # withheld — so the cost reader's count names why a fill has no cost.
    for k in ("fee_money", "fee_price_units_per_money_unit", "fee_basis", "fee_why"):
        if st.get(k) not in (None, ""):
            blk[k] = st.get(k)
    return blk


# ---- F132 / CL-524: the order-event journal, written by THIS path too ------

def _epoch(value):
    """A venue or bar time as epoch seconds, or None — the SAME reading as
    `runtime/live_bot.LiveBot._epoch`, so the two journal writers agree:
    float seconds as given, an IBKR epoch-millisecond value divided by 1000,
    an ISO string read as UTC, anything else None (unknown, never a guess).
    Restated rather than imported: importing the live bot brings its
    `RuntimePipeline` into the tester loop's import closure, which the
    store-write census then reads as the tester's own (measured 2026-11-04,
    `tests/test_f98_store_writes.py`). `tests/test_f132_t2_reads_and_journal.py`
    pins the two readings equal."""
    if value is None or value == "":
        return None
    try:
        v = float(value)
        return v / 1000.0 if v > 1e11 else v
    except (TypeError, ValueError):
        pass
    import datetime as _d
    try:
        dt = _d.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_d.timezone.utc)
    return dt.timestamp()


def _decision_bar(instrument: str, on, at_epoch=None) -> tuple:
    """(day, close, close_epoch) of the newest cached daily bar on or before
    `on` that had CLOSED by `at_epoch` (the send time): the bar the promotion
    decision read, the Perold decision price and the bar close
    `runtime/execution_delay` measures to the fill from. A row dated today on
    a 24/7 or still-open venue is a bar still forming (CL-482), so it is never
    the decision's bar; its close comes from `series_clock.anchor_close_utc`,
    the series' ruled close. (None, None, None) where no closed bar is cached:
    the intent then records no bar, and the delay reader counts the order as
    decision-to-fill only.

    F57 / CL-1343 (R-CL1343-1, PROVISIONAL): the bar is the HELD series'
    (`t0_parity.held_series`: ISUS -> ISUS.LSE), on that series' own clock, and
    its price stays in the venue's unit (pence on an LSE line), the unit the
    venue journals the fill in, so the Perold shortfall compares like with
    like."""
    from adaptive_apex.testing.t0_parity import held_series
    instrument = held_series(instrument)[0]
    safe = instrument.replace("/", "-").replace(".", "_")
    path = _cache_dir() / f"{safe}_daily.csv"
    if not path.exists():
        return None, None, None
    day = str(on)[:10]
    cands = []
    from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
    for line in read_shared_text(path, encoding="utf-8").splitlines()[1:]:
        d, _, v = line.partition(",")
        if d[:10] <= day:
            try:
                px = float(v)
            except ValueError:
                continue
            if px > 0:
                cands.append((d[:10], px))
    import datetime as _d
    from adaptive_apex.series.series_clock import anchor_close_utc
    for d, px in reversed(cands[-5:]):
        close = anchor_close_utc(instrument, _d.date.fromisoformat(d)).timestamp()
        if at_epoch is None or close <= float(at_epoch):
            return d, px, close
    return None, None, None


#: F14 / CL-979, R-CL979-1 option (o1r), BUILT PROVISIONAL 2026-12-02 (session
#: A9; research/R-CL979-fx-decision-stamp.md sections 5-7). When True, the
#: order intent carries the time its decision price is FROM (`price_from`, the
#: symbol's own measured clock) beside the ruled close it is filed under
#: (`bar_close`, unchanged: admission and the order identity keep it), and the
#: delay reader measures from `price_from`. HELD False: this is the live order
#: path's journal, which waits for Hussain's yes on R-CL979-1. On his yes, set
#: True and retire `tests/test_cl979_price_from.py::test_the_live_act_is_held_until_the_ruling`.
#: RULED 2026-12-02 (Hussain, ledger addendum 1542 item 18, "(o1r) as built;
#: t2_live_run.DECISION_PRICE_TIME turns on. It reaches the live path only through
#: an adopted release"): ON, session A9. The 17:00 NY benchmark question is NOT ruled.
DECISION_PRICE_TIME = True


def _decision_price_time(instrument: str, bar_day) -> dict:
    """{} while (o1r) is held; else {"price_from": epoch or None, "price_clock":
    how}. No decision bar -> NO_DECISION_BAR; a clock that cannot be read ->
    UNMEASURED with its reason, never a guessed instant. Never raises: the
    intent is journaled whether or not the reading could be taken."""
    if not DECISION_PRICE_TIME:
        return {}
    if not bar_day:
        return {"price_from": None, "price_clock": "NO_DECISION_BAR"}
    import datetime as _d
    from adaptive_apex.series import series_clock as _sc
    try:
        when, how = _sc.price_from_utc(instrument, _d.date.fromisoformat(str(bar_day)[:10]))
    except Exception as exc:                                # noqa: BLE001
        return {"price_from": None,
                "price_clock": f"{_sc.UNMEASURED}: {type(exc).__name__}: {str(exc)[:80]}"}
    return {"price_from": when.timestamp() if when is not None else None,
            "price_clock": how}


def _order_identity(strategy_id: str, signal_epoch, send_epoch) -> tuple:
    """(AMOS1 tag, venue client id), as `runtime/live_bot` makes them. The tag
    carries the strategy id verbatim (CL-538: the grammar admits a registered
    id). ~~a registered id holds the tag's own separator, so it falls back to
    the bot's APEX tag~~ (struck 2026-11-12, CL-680: since CL-538 that
    fallback could not fire for a registered id, and for an id the contract
    still refuses it named APEX in the strategy's place; that id now raises
    `OrderTagMisuse` and the order is refused, never sent). The venue id digests the
    tag, the strategy and the send time, so two strategies sent in one T2 run
    at one bar close cannot share it (FIX's ClOrdID: unique per trading day)."""
    import time as _t
    from adaptive_apex.contracts.order_tagging import make_client_order_id
    from adaptive_apex.execution.venue_errors import venue_client_order_id
    at = signal_epoch if signal_epoch is not None else send_epoch
    compact = _t.strftime("%Y%m%dT%H%M%S", _t.gmtime(float(at or 0)))
    tag = make_client_order_id(strategy_id=strategy_id, signal_at_compact=compact)
    return tag, venue_client_order_id(f"{tag}|{strategy_id}|{send_epoch}")


def _journal_fill(journal, blk: dict, *, venue_order_id, client_order_id,
                  venue, strategy_id) -> None:
    """One FILL row for a fill this path found, the venue's own time as origin.
    Never raises: the order and its fill exist whether or not the row lands."""
    if journal is None or not blk:
        return
    try:
        when = _epoch(blk.get("close_time") or blk.get("fill_ts"))
        _append_fill(journal, blk, when, venue_order_id, client_order_id, venue,
                     strategy_id)
    except Exception:                                       # noqa: BLE001
        pass


def _append_fill(journal, blk, when, venue_order_id, client_order_id, venue,
                 strategy_id) -> None:
    journal.append("FILL", ts_origin=when, durable=False,
                   venue_order_id=str(venue_order_id) if venue_order_id else None,
                   client_order_id=client_order_id, venue=venue, path="ENTRY",
                   quantity=blk.get("filled_quantity"), price=blk.get("avg_fill_price"),
                   fill_clock="venue",
                   fill_time_basis=blk.get("fill_time_basis") or
                   ("close_time" if when is not None else "absent"),
                   status=str(blk.get("status")), strategy_id=strategy_id,
                   sender="t2_live_run")


def _await_fill(adapter, result: dict, *, wait_s: float = FILL_WAIT_S,
                poll_s: float = FILL_POLL_S, sleep=None, clock=None) -> tuple:
    """CL-276: (fill block or None, reason). Reads the fill from the submit
    result when the adapter already polled (IBKR), else from the adapter's
    own `get_order_status` for a bounded time (Kraken). Never raises: a
    lookup failure is a reason on the row."""
    import time as _t
    sleep = sleep or _t.sleep
    clock = clock or _t.monotonic
    _block = _fill_block
    blk = _block(result or {})
    if blk and _settled_fill(blk):
        return blk, "from the submit result"
    oid = (result or {}).get("order_id")
    if not oid or not hasattr(adapter, "get_order_status"):
        if blk:
            return blk, _partial_why(blk, "the submit result")
        return None, "no order id or no status read to find the fill with"
    deadline = clock() + wait_s
    last = "not looked up"
    # F268 / CL-1331: a PART fill does not end the wait. The latest part read
    # is kept, so a wait that ends on one records what the venue has filled,
    # says it is partial, and leaves the rest to `_settle_held`'s re-read.
    part = blk
    while True:
        try:
            st = adapter.get_order_status(oid)
            blk = _block(st)
            if blk and _settled_fill(blk):
                return blk, "from the venue's order status"
            if blk:
                part = blk
            last = str(st.get("status") or "no status")
        except Exception as exc:                            # noqa: BLE001
            last = f"status read failed: {type(exc).__name__}"
        if clock() >= deadline:
            if part:
                return part, _partial_why(part, f"the venue's order status at {wait_s:.0f} s")
            return None, f"no fill within {wait_s:.0f} s (last: {last})"
        sleep(poll_s)


def _partial_why(blk: dict, where: str) -> str:
    """F268 / CL-1331: the reason a row carries for a fill that is not yet the
    order's whole fill — the rest is read by `_settle_held`, never assumed."""
    return (f"partial fill from {where}: {blk.get('filled_quantity')} filled while the "
            f"venue still holds the order ({blk.get('status') or 'no status'}); "
            "the rest is read again by the settlement pass")


def _venue_clock(adapter, clock) -> tuple:
    """F135 / CL-536: (verified, skew_s) of OUR clock against the venue's, by
    `runtime/venue_guard.ClockCheck`, the live bot's own rule. A venue with no
    clock read is unverified, which leaves `submit_resolution` its
    confirmations and never its deadline proof."""
    from adaptive_apex.runtime.venue_guard import ClockCheck
    read = getattr(adapter, "server_time", None)
    if read is None or clock is None:
        return False, None
    try:
        venue_s = float(read())
    except Exception:                                       # noqa: BLE001
        return False, None
    chk = ClockCheck()
    chk.observe(venue_s, float(clock()))
    return chk.verified, chk.last_skew_s


def _book_adopted(outcome, as_of: str) -> "dict | None":
    """F135 / CL-536: an unknown T2 order the venue turned out to hold goes
    into `live_orders.jsonl` as the order row it would have been, marked
    `adopted`, so settlement reads its fill and the cost reader its cost. Once
    per venue order id: a run that died between this row and the journal's
    RESOLVED row finds the row here and writes no second one."""
    oid = outcome.venue_order_id
    if not oid:
        return None
    if LIVE_ORDERS.exists():
        for line in _jsonl_lines_mod.lines(LIVE_ORDERS.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            res = r.get("result") if isinstance(r.get("result"), dict) else {}
            if str(res.get("order_id")) == str(oid):
                return r
    it = outcome.intent
    found = outcome.found or {}
    fill = _fill_block(found)
    row = {"as_of": as_of,
           "order": {"symbol": it.get("symbol"), "venue": it.get("venue"),
                     "side": "BUY", "quantity": it.get("quantity"),
                     "session": it.get("session"),
                     "client_order_id": outcome.client_order_id},
           "result": {"order_id": str(oid), "status": found.get("status")},
           "strategy_id": outcome.strategy_id, "side": "buy",
           "notional_gbp": it.get("notional_gbp"),
           "reference_px": it.get("reference_px"),
           "reference_basis": it.get("reference_basis"),
           "fill": fill,
           "fill_why": ("from the venue's answer to the client-id lookup" if fill
                        else None),
           "adopted": {"client_order_id": outcome.client_order_id,
                       "decision_id": it.get("decision_id"),
                       "basis": outcome.basis}}
    LIVE_ORDERS.parent.mkdir(parents=True, exist_ok=True)
    with open_append(LIVE_ORDERS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, default=str) + "\n")
    return row


def _resolve_unknown(adapter, journal, as_of: str, *, clock, strategy_id=None,
                     venue=None) -> list:
    """F135 / CL-536: ask the venue, by client id, for every T2 order whose
    existence is unknown (`runtime/t2_unknown_orders`), book what it holds,
    journal the rest. Runs under the venue account's lock, which the caller
    holds. Never raises: a failure leaves the orders unknown, which holds."""
    from adaptive_apex.runtime import order_event_log as oel
    from adaptive_apex.runtime import t2_unknown_orders as tuo
    path = getattr(journal, "path", None)
    if journal is None or not path:
        return []
    try:
        rows = oel.read(path).rows
        if not tuo.pending(rows, strategy_id=strategy_id, venue=venue):
            return []
        verified, _skew = _venue_clock(adapter, clock)
        outcomes = tuo.resolve_all(
            rows, finder=getattr(adapter, "find_order_by_client_id", None),
            journal=journal, run_id=getattr(journal, "run_id", None) or f"t2-{as_of}",
            now=float(clock()) if clock is not None else None,
            clock_verified=verified, strategy_id=strategy_id, venue=venue)
    except Exception:                                       # noqa: BLE001
        return []
    for o in outcomes:
        if o.adopted:
            try:
                _book_adopted(o, as_of)
            except Exception:                               # noqa: BLE001
                pass    # the journal says ADOPTED; the next run re-books it
    return outcomes


def _resolve_queued(as_of: str) -> dict:
    """F135 / CL-536: `_resolve_unknown` at each venue that has an unknown T2
    order, every live cycle, whether or not its strategy sends again: an order
    that reached the venue is a position, and it is booked even when its
    strategy has since stopped passing. Under each venue account's lock (F105);
    read-only at the venue. Returns each venue's outcomes or its refusal."""
    from adaptive_apex.execution.live_factory import (  # F268 / CL-1117: the system config's section
        build_configured_adapter as build_live_adapter)
    from adaptive_apex.runtime import account_lock, money_path
    from adaptive_apex.runtime import order_event_log as oel
    from adaptive_apex.runtime import t2_unknown_orders as tuo
    import time as _t
    out = {"resolved": [], "held": []}
    gate = money_path.live_root_verdict()
    if not gate["ok"]:
        out["refused"] = f"F105: {gate['reason']}"
        return out
    jpath = str(money_path.paths("live").journal)
    try:
        todo = tuo.pending(oel.read(jpath).rows)
    except Exception as exc:                                # noqa: BLE001
        out["refused"] = f"the order journal could not be read: {type(exc).__name__}"
        return out
    for venue in sorted({r.get("venue") for r in todo} - {None, ""}):
        lock = account_lock.AccountLock(venue, lock_dir=str(money_path.paths("live").lock_dir))
        try:
            lock.acquire(started=as_of, entry_point="t2_live_run.resolve")
        except account_lock.AccountLockHeld as exc:
            out.setdefault("refused_venues", {})[venue] = str(exc)[:160]
            continue
        try:
            adapter = build_live_adapter(venue, {})
            adapter.connect()
            journal = oel.OrderEventLog(jpath, clock=_t.time, run_id=f"t2-resolve-{as_of}")
            for o in _resolve_unknown(adapter, journal, as_of, clock=_t.time, venue=venue):
                (out["held"] if o.holds else out["resolved"]).append(
                    (o.client_order_id, o.verdict, o.basis))
        except Exception as exc:                            # noqa: BLE001
            out.setdefault("refused_venues", {})[venue] = f"{type(exc).__name__}: {str(exc)[:160]}"
        finally:
            lock.release()
    return out


def _live_order(instrument: str, cls: str, notional_gbp: float,
                strategy_id: str, as_of: str, *, stop_bps=None, stop_switch=None) -> dict:
    """The wired order edge: existing factory -> adapter -> submit_order.
    Fail-closed at every step — missing venue, credentials or price
    REFUSES with the reason; nothing simulates a fill. A submitted
    order's raw result is appended to live_orders.jsonl (append-only)
    and starts the twin-vs-live Perold comparison."""
    from adaptive_apex.execution.live_factory import (  # F268 / CL-1117: the system config's section
        build_configured_adapter as build_live_adapter)
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    from adaptive_apex.runtime import account_lock, money_path
    venue = VENUE_BY_CLASS.get(cls)
    if venue is None:
        return {"state": "REFUSED", "why": f"no execution venue ruled "
                                           f"for class {cls!r}"}
    # F105 (CL-369): an order goes out only from code anchored at the
    # machine's REGISTERED live root, holding the venue account's lock in that
    # root for the order and its fill wait — the lock every other order sender
    # takes (CL-122), so a T2 order never lands beside a live runner's book.
    gate = money_path.live_root_verdict()
    if not gate["ok"]:
        return {"state": "REFUSED", "why": f"F105: {gate['reason']}"}
    # F204 / CL-885 (session A9, 2026-11-19; research/R-CL796-kill-scope-consumers.md):
    # the kill switch, read for THIS order before anything is opened or sent:
    # the anchored GLOBAL switch and the order's VENUE, INSTRUMENT and STRATEGY
    # switches beside it. Before, T2's daily edge read no switch at all, so a
    # stop did not hold a `--live` T2 order. An unreadable switch refuses.
    from adaptive_apex.runtime import kill_switch as _ks
    try:
        ks = _ks.order_reading(money_path.paths("live").kill_switch, venue=venue,
                               instrument=instrument, strategy_id=strategy_id)
    except Exception as exc:                                # noqa: BLE001
        ks = {"enabled": False, "status": "UNREAD", "scope": "GLOBAL",
              "reason": f"{type(exc).__name__}: {exc}"[:160]}
    if not (ks.get("enabled") is True and not ks.get("fail_closed")):
        return {"state": "REFUSED",
                "why": f"kill switch ({ks.get('scope', 'GLOBAL')}, {ks.get('status')}): "
                       f"{str(ks.get('reason', ''))[:160]}"}
    # F28 / CL-1085 (R-CL1085-1 A3 + A1 and F1, ledger addendum 1911): a T2 live entry needs T2's
    # live stop switch ON (config/live_stops.yaml, OFF by default) and the strategy's own stop rule
    # (its `stop_bps`), before anything is opened or sent. The stop placed after a T2 fill is its
    # own row: no T2 strategy declares a stop today, so that path is unreachable until one does.
    from adaptive_apex.runtime import live_stops as _ls
    _ok, _why = _ls.entry_gate(_ls.T2, stop_bps, switch=stop_switch)
    if not _ok:
        return {"state": "REFUSED", "why": f"live stop: {_why}"}
    lock = account_lock.AccountLock(
        venue, lock_dir=str(money_path.paths("live").lock_dir))
    try:
        lock.acquire(started=as_of, entry_point="t2_live_run")
    except account_lock.AccountLockHeld as exc:
        return {"state": "REFUSED", "why": str(exc)}
    try:
        # CL-479: the order's session is read at the moment of sending. This
        # entry edge is where the clock is read; the body below is given it.
        from datetime import datetime, timezone
        # F132 / CL-524: the one order-event journal every order path writes,
        # in the live root this order is anchored to (F105). Opened before the
        # order; an unopenable journal refuses the order (write-ahead or not
        # at all, CL-70).
        import time as _t
        from adaptive_apex.runtime import order_event_log as oel
        try:
            journal = oel.OrderEventLog(str(money_path.paths("live").journal),
                                        clock=_t.time, run_id=f"t2-{as_of}")
        except Exception as exc:                            # noqa: BLE001
            return {"state": "REFUSED", "why": "CL-524: the order journal could not be "
                                               f"opened: {type(exc).__name__}: {str(exc)[:120]}"}
        return _live_order_held(build_live_adapter, LiveOrderRouter, venue,
                                instrument, notional_gbp, strategy_id, as_of,
                                send_time=datetime.now(timezone.utc),
                                journal=journal, clock=_t.time)
    finally:
        lock.release()


def _live_order_held(build_live_adapter, LiveOrderRouter, venue, instrument,
                     notional_gbp, strategy_id, as_of, send_time=None,
                     journal=None, clock=None) -> dict:
    """`_live_order`'s body, run while the account lock is held.

    F132 / CL-524 (2026-11-04): with a `journal` (an `OrderEventLog`, which
    `_live_order` always passes), every order event goes on the ONE order-event
    journal the live bot writes and `runtime/execution_delay` reads, in the
    section 23 order: SUBMIT_INTENT, fsynced, BEFORE the order is sent, with
    the decision bar's close and price (Perold's decision price), the arrival
    quote and the client id; then SUBMIT_ACK, SUBMIT_REFUSED or SUBMIT_UNKNOWN
    by the venue's refusal class; then FILL with the venue's own time where
    the fill is found. An intent that cannot be written refuses the order.

    F135 / CL-536: `clock` (epoch seconds, read at `_live_order`'s edge) is
    the time the client-id lookup is judged at and the engine deadline is
    sent from. Without it no deadline is sent and an unknown order's absence
    is taken only on confirmations, never proven.
    `live_orders.jsonl` keeps its row: it is the cost reader's input."""
    from adaptive_apex.execution import auction_capacity, order_session
    # R-CL479-2 (addendum 1028): an after-close order to an opening auction
    # goes only within the auction size cap; over it, or unsized, REFUSED
    # with the figures named, and re-decided at the next cycle.
    session = auction_capacity.resolve(instrument, venue, send_time, notional_gbp)
    if session.session == order_session.REFUSED:
        return {"state": "REFUSED", "why": f"CL-479 order session: {session.reason}"}
    # F268 / CL-1166, CL-1330: the adapter is asked in the VENUE's name for the
    # instrument (`BTC-USD.CC` -> `BTC-USD`); every record keeps the vendor name.
    from adaptive_apex.execution.venue_symbol import VenueSymbolAbsent, venue_symbol
    try:
        vsym = venue_symbol(instrument, venue)
    except VenueSymbolAbsent as exc:
        return {"state": "REFUSED", "why": str(exc)}
    try:
        adapter = build_live_adapter(venue, {})
        adapter.connect()
        event = adapter.get_latest_market_event(vsym)
        # CL-1330 (Kraken names its last trade `price`) and CL-1375 (a two-sided
        # IBKR quote with no last trade): the last trade, else the quote's mid
        quote_px, _px_basis = _sizing_price(event)
        if quote_px <= 0:
            return {"state": "REFUSED",
                    "why": f"{venue}: no live price for {instrument}"}
        ref_px, ref_basis = _reference_quote(event)
        send_epoch = send_time.timestamp() if send_time is not None else None
        # F268 / CL-1202: the quote's grade and age travel on every record of
        # this order; CL-1372: the decision bar is read BEFORE sizing, and the
        # pilot is sized by the higher of the quote and the decision price.
        quote = _quote_read(event, venue, send_epoch)
        bar_day, bar_px, bar_close = _decision_bar(instrument, as_of, at_epoch=send_epoch)
        # F268 / CL-1510 (RULED R-CL1510-1): the order edge refuses before sizing
        _edge_why = _edge_refusal(venue, quote_px, bar_px, quote)
        if _edge_why:
            return {"state": "REFUSED", "why": _edge_why}
        price, sizing_basis = _bounded_sizing(quote_px, _px_basis, bar_px)
        # ~~qty = notional_gbp / price  # GBP~USD 1:1 a priori, conservative~~
        # F268 / CL-1118 (research/R-F268-pilot-quantity.md): the GBP pilot in the
        # listing's currency and the venue's price unit (pence), rounded to the
        # venue's declared volume increment; refused by name where any is missing.
        from adaptive_apex.runtime.pilot_quantity import pilot_quantity
        _pq = pilot_quantity(instrument=instrument, venue=venue, notional_gbp=notional_gbp,
                             price=price, decision_day=as_of, cache_dir=_cache_dir(),
                             adapter=adapter, vsym=vsym)
        if _pq.refused:
            return {"state": "REFUSED", "why": _pq.refused}
        qty = _pq.quantity
        order = LiveOrderRouter().build_entry_order(
            instrument, venue, qty,
            intent={"strategy_id": strategy_id, "stage": "T2-pilot",
                    "label": "IMPACT-FREE pilot (envelope v1)"},
            session=session)
        # F268 / CL-1501 (research/R-F268-account-cash.md): T-R9 on the BOOK,
        # before anything is journalled or sent: the account's available cash
        # in the quote currency and its holdings, read from the venue; an
        # entry it cannot pay for, or an account that cannot be read, refused.
        from adaptive_apex.runtime.account_cash import entry_refusals
        _cash_why = entry_refusals(adapter, venue, [("t2", vsym, qty, _pq.cash_price)]).get("t2")  # CL-1118: in the cash's own currency
        if _cash_why:
            return {"state": "REFUSED", "why": _cash_why}
        tag = client_id = None
        if journal is not None:
            # An earlier T2 order of this strategy whose existence is UNKNOWN (a
            # lost answer, or a death between the intent and the send) holds the
            # next one: sending again could double it. F135 / CL-536: it is
            # first asked for at the venue by client id; what is still unknown
            # after that holds, refused by name with the lookup's reason.
            _jp = getattr(journal, "path", None)
            if _jp:
                from adaptive_apex.runtime import order_event_log as _oel
                from adaptive_apex.runtime import t2_unknown_orders as _tuo
                _outs = _resolve_unknown(adapter, journal, as_of, clock=clock,
                                         strategy_id=strategy_id)
                _stuck = _tuo.pending(_oel.read(_jp).rows, strategy_id=strategy_id)
                if _stuck:
                    _cid = _stuck[-1].get("client_order_id")
                    _why = next((o.basis for o in _outs if o.client_order_id == _cid),
                                "not asked in this run")
                    return {"state": "REFUSED",
                            "why": "CL-524: an earlier order of this strategy may exist "
                                   f"at the venue (client id {_cid}, unanswered on the "
                                   "order journal), so no second order is sent; "
                                   f"CL-536 lookup: {_why}",
                            "unknown_orders": [[o.client_order_id, o.verdict, o.basis]
                                               for o in _outs]}
                # F268 / CL-1187, CL-1168 (research/R-F268-pilot-book.md): the
                # live pilot book on the ONE journal, both senders' rows. A
                # strategy that holds or works a pilot gets no second entry, and
                # the ruled envelope's 40 pilots and GBP 1,000 cap the book. An
                # unreadable envelope refuses: never an uncapped send.
                from adaptive_apex.runtime import pilot_book as _pb
                try:
                    _book_why = _pb.refusal(_oel.read(_jp).rows, strategy_id,
                                            caps=_pb.envelope_caps(ENVELOPE),
                                            notional_gbp=notional_gbp)
                except _pb.EnvelopeUnreadable as exc:
                    _book_why = ("CL-1168: the ruled pilot envelope cannot be read, so "
                                 f"no entry is sent uncapped: {exc}")
                if _book_why:
                    return {"state": "REFUSED", "why": _book_why}
            try:
                tag, client_id = _order_identity(strategy_id, bar_close, send_epoch)
            except Exception as exc:         # CL-680: refused, never re-tagged
                return {"state": "REFUSED",
                        "why": f"CL-680: the order tag refuses strategy id "
                               f"{strategy_id!r}: {str(exc)[:160]}"}
            order["client_order_id"] = client_id
            # F135 / CL-536: the engine deadline that turns a lost answer into a
            # PROVEN absence (`runtime/submit_resolution`), sent only where the
            # venue has a clock to verify ours against and ours agrees with it,
            # as the live bot does; otherwise none, and absence is taken only
            # on confirmations.
            deadline = None
            if clock is not None and getattr(adapter, "server_time", None) is not None:
                from adaptive_apex.runtime import submit_resolution as _sr
                _ok, _ = _venue_clock(adapter, clock)
                if _ok:
                    deadline = float(clock()) + _sr.DEADLINE_SECONDS
                    order["deadline_epoch"] = deadline
            try:
                journal.append("SUBMIT_INTENT", ts_origin=send_epoch, durable=True,
                               deadline=deadline,
                               decision_id=f"t2:{strategy_id}:{as_of}", tag=tag,
                               client_order_id=client_id, symbol=instrument,
                               quantity=qty, venue=venue, path="ENTRY", side="BUY",
                               session=session.session, bar_close=bar_close,
                               decision_bar=bar_day, decision_price=bar_px,
                               reference_px=ref_px, reference_basis=ref_basis,
                               quote_price=quote_px, sizing_price=price,
                               sizing_basis=sizing_basis, **quote,
                               clock_skew_s=None, strategy_id=strategy_id,
                               notional_gbp=notional_gbp, sender="t2_live_run",
                               sizing=_pq.record,  # F268 / CL-1118
                               **_decision_price_time(instrument, bar_day))
            except Exception as exc:                        # noqa: BLE001
                return {"state": "REFUSED",
                        "why": "CL-524: the order intent could not be journaled, "
                               f"so nothing was sent: {type(exc).__name__}: {str(exc)[:120]}"}
        try:
            # CL-1166: the venue gets its own name; the recorded order keeps the vendor's
            result = adapter.submit_order(dict(order, symbol=vsym))
        except Exception as exc:
            if journal is not None:
                from adaptive_apex.execution.venue_errors import (
                    RejectionClass, refusal_of)
                ref = refusal_of(exc)
                decided = ref.rejection_class in (RejectionClass.PERMANENT,
                                                  RejectionClass.TRANSIENT)
                try:
                    journal.append("SUBMIT_REFUSED" if decided else "SUBMIT_UNKNOWN",
                                   durable=False, decision_id=f"t2:{strategy_id}:{as_of}",
                                   tag=tag, client_order_id=client_id, symbol=instrument,
                                   venue=venue, rejection_class=ref.rejection_class.value,
                                   reason=ref.detail, strategy_id=strategy_id,
                                   sender="t2_live_run")
                except Exception:                           # noqa: BLE001
                    pass
                if not decided:
                    return {"state": "REFUSED",
                            "why": f"SUBMIT_UNKNOWN ({ref.rejection_class.value}): the "
                                   "order MAY exist at the venue; its intent is on the "
                                   f"order journal under client id {client_id}: "
                                   f"{type(exc).__name__}: {str(exc)[:120]}"}
            raise
        # From here the order EXISTS: a journal row that fails to write is
        # lost to the journal, never turned into a refusal of a sent order.
        try:
            if journal is not None:
                journal.append("SUBMIT_ACK", durable=False,
                               decision_id=f"t2:{strategy_id}:{as_of}", tag=tag,
                               client_order_id=client_id, symbol=instrument, venue=venue,
                               venue_order_id=str((result or {}).get("order_id")),
                               status=str((result or {}).get("status")),
                               strategy_id=strategy_id, sender="t2_live_run")
        except Exception:                                   # noqa: BLE001
            pass
        # CL-276 (2026-10-15): the row carries what its realised cost needs —
        # the strategy, the side, the quote at submission and the fill, read
        # from the venue's own status — so `exchange_rate_wire.live_costs`
        # can compute it. A fill not found in the bounded wait is SAID, and
        # is counted by the reader, never read as zero.
        fill, fill_why = _await_fill(adapter, result)
        if fill:
            _journal_fill(journal, fill, venue_order_id=(result or {}).get("order_id"),
                          client_order_id=client_id, venue=venue,
                          strategy_id=strategy_id)
        with open_append(LIVE_ORDERS, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"as_of": as_of, "order": order,
                                 "result": result,
                                 "strategy_id": strategy_id, "side": "buy",
                                 "notional_gbp": notional_gbp,
                                 "reference_px": ref_px,
                                 "reference_basis": ref_basis,
                                 **_graded(quote),
                                 "fill": fill, "fill_why": fill_why},
                                default=str) + "\n")
        return {"state": "LIVE_ORDER_SUBMITTED", "order": order,
                "result_ref": "data/tester/live_orders.jsonl"}
    except Exception as exc:  # credentials, connectivity, venue rejects
        return {"state": "REFUSED",
                "why": f"{venue} transport: {type(exc).__name__}: "
                       f"{str(exc)[:160]}"}
#: The venue words that END an order unfilled, read by the re-read below.
_ENDED_UNFILLED = frozenset({"CANCELLED", "CANCELED", "INACTIVE", "REJECTED",
                             "EXPIRED", "NOT_FOUND"})


def _unsettled(rows: list) -> list:
    """The order rows whose outcome is not yet known: submitted, carrying a
    venue order id, with no fill on the row and no SETTLEMENT row naming it
    (CL-493). A settlement row names the order it settles in `settles`.
    F268 / CL-1331: a fill that is only PART of the order's (`complete`
    False) does not settle it."""
    settled = {str(r["settles"]) for r in rows if r.get("settles")}
    out = []
    for r in rows:
        # F268 / CL-1331: a row carrying a PART fill is not settled: the order
        # may still trade, so it is read again until the venue ends it
        if r.get("settles") or (r.get("fill") and _settled_fill(r["fill"])):
            continue
        res = r.get("result") if isinstance(r.get("result"), dict) else {}
        oid = res.get("order_id")
        if oid and str(oid) not in settled:
            out.append(r)
    return out


def _ended_part_filled(st: dict, word: str) -> bool:
    """F268 / CL-1331: an ended order whose fill is less than the order: an
    end word, an IBKR terminal word other than Filled, or (Kraken's 'closed',
    which its QueryOrders page defines only as "closed order", with `misc`
    able to say "partial fill") an executed volume below the requested one."""
    w = str(word or "").upper()
    if w in _ENDED_UNFILLED or (st.get("lifecycle") == "terminal" and w != "FILLED"):
        return True
    try:
        req, got = float(st.get("requested_quantity")), float(st.get("filled_quantity"))
    except (TypeError, ValueError):
        return False
    return got < req


def _settled_fill(fill) -> bool:
    """F268 / CL-1331: whether a recorded fill block is the order's whole
    fill. A block written since carries `complete`; one written before is read
    by the same rule from the status it kept (`_fill_complete`)."""
    if not isinstance(fill, dict):
        return bool(fill)
    if "complete" in fill:
        return bool(fill["complete"])
    return _fill_complete(fill)


def _settle_held(adapter, rows: list, as_of: str, journal=None) -> dict:
    """CL-493 (ruled in ledger addendum 1028, R-CL479-2 item iii): re-read
    every unsettled order at its venue and APPEND one settlement row per
    order whose outcome the venue now knows: its fill, or its end unfilled
    with the venue's word. An order the venue still holds, or a read that
    failed, writes nothing and is read again next cycle. The order row
    itself is never rewritten; `exchange_rate_wire.live_costs` folds a
    settlement onto the row it settles."""
    written, pending = [], []
    for r in _unsettled(rows):
        oid = str(r["result"]["order_id"])
        try:
            st = adapter.get_order_status(oid) or {}
        except Exception as exc:                            # noqa: BLE001
            pending.append((oid, f"status read failed: {type(exc).__name__}"))
            continue
        blk = _fill_block(st)
        word = str(st.get("status") or "")
        if blk and not _settled_fill(blk):
            # F268 / CL-1331: the venue still holds an order it has PART filled:
            # nothing is booked, and it is read again next cycle
            pending.append((oid, f"partial fill {blk.get('filled_quantity')}, the venue "
                                 f"still holds the rest: {word or 'no status'}"))
            continue
        if blk:
            why = ("from the venue's order status, re-read after the wait "
                   f"(the order's session: {(r.get('order') or {}).get('session') or 'unstated'})")
            if _ended_part_filled(st, word):
                # F268 / CL-1331: ended with part filled: the part is the fill
                why = (f"the venue ended the order with part filled: {word or st.get('lifecycle')}"
                       f" ({blk.get('filled_quantity')} filled); " + why)
            outcome = "FILLED"
        elif st.get("lifecycle") in ("terminal", "never_existed") or word.upper() in _ENDED_UNFILLED:
            why = f"the venue ended the order unfilled: {word or st.get('lifecycle')}"
            outcome = "MISS"
        else:
            pending.append((oid, f"the venue still holds it: {word or 'no status'}"))
            continue
        ref_px, ref_basis = r.get("reference_px"), r.get("reference_basis")
        # F268 / CL-1202: the reference's grade travels with it; a print is
        # the venue's own trade, not a graded quote, so it carries none
        ref_grade = r.get("reference_grade")
        if blk and (r.get("order") or {}).get("session") == "NEXT_OPEN_AUCTION":
            ref_grade = None
            # A market-on-open order fills at the opening cross's ONE price,
            # so it pays no spread: its benchmark is that print and its cost
            # is its fee. The quote recorded before the close is kept beside
            # it and not charged: the move from it to the open is delay, which
            # the cost reader's own rule excludes (`realised_fill_cost`).
            ref_px = blk.get("avg_fill_price")
            ref_basis = ("the opening cross's print (a market-on-open fill pays "
                         "no spread; the pre-close quote is kept, not charged)")
        row = {"as_of": as_of, "settles": oid, "outcome": outcome,
               "strategy_id": r.get("strategy_id"), "side": r.get("side"),
               "order": r.get("order"), "notional_gbp": r.get("notional_gbp"),
               "reference_px": ref_px, "reference_basis": ref_basis,
               "reference_grade": ref_grade,
               "submission_reference_px": r.get("reference_px"),
               "settled_of": r.get("as_of"), "fill": blk, "fill_why": why}
        with open_append(LIVE_ORDERS, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, default=str) + "\n")
        written.append(row)
        # F132 / CL-524: the settlement on the order journal too, joined by
        # the venue order id (and the client id where the order carried one):
        # a fill as FILL at the venue's time, an unfilled end as ORDER_STATUS,
        # which `runtime/execution_delay` reads as a right-censored order.
        _cid = (r.get("order") or {}).get("client_order_id")
        _ven = (r.get("order") or {}).get("venue")
        if blk:
            _journal_fill(journal, blk, venue_order_id=oid, client_order_id=_cid,
                          venue=_ven, strategy_id=r.get("strategy_id"))
        elif journal is not None:
            try:
                journal.append("ORDER_STATUS", ts_origin=None, durable=False,
                               venue_order_id=oid, client_order_id=_cid, venue=_ven,
                               path="ENTRY", status=word or str(st.get("lifecycle")),
                               filled_quantity=0.0, strategy_id=r.get("strategy_id"),
                               sender="t2_live_run")
            except Exception:                               # noqa: BLE001
                pass
    return {"settled": [(w["settles"], w["outcome"]) for w in written],
            "pending": pending}


def _settle_queued(rows: list, as_of: str) -> dict:
    """`_settle_held` at each venue that has an unsettled order, under that
    venue account's lock, as an order is sent (F105). Read-only at the
    venue; a refusal at any step is returned with its reason, and the
    orders stay unsettled for the next cycle."""
    from adaptive_apex.execution.live_factory import (  # F268 / CL-1117: the system config's section
        build_configured_adapter as build_live_adapter)
    from adaptive_apex.runtime import account_lock, money_path
    todo = _unsettled(rows)
    out = {"settled": [], "pending": []}
    if not todo:
        return out
    gate = money_path.live_root_verdict()
    if not gate["ok"]:
        out["refused"] = f"F105: {gate['reason']}"
        return out
    for r in todo:
        if not (r.get("order") or {}).get("venue"):
            out["pending"].append((str(r["result"]["order_id"]), "no venue on the order row"))
    for venue in sorted({(r.get("order") or {}).get("venue") for r in todo} - {None, ""}):
        lock = account_lock.AccountLock(venue, lock_dir=str(money_path.paths("live").lock_dir))
        try:
            lock.acquire(started=as_of, entry_point="t2_live_run.settle")
        except account_lock.AccountLockHeld as exc:
            out.setdefault("refused_venues", {})[venue] = str(exc)[:160]
            continue
        try:
            adapter = build_live_adapter(venue, {})
            adapter.connect()
            import time as _t
            from adaptive_apex.runtime import order_event_log as oel
            try:
                journal = oel.OrderEventLog(str(money_path.paths("live").journal),
                                            clock=_t.time, run_id=f"t2-settle-{as_of}")
            except Exception:                               # noqa: BLE001
                journal = None      # settlement is read-only at the venue; it proceeds
            got = _settle_held(adapter, [r for r in rows if r.get("settles")
                                         or (r.get("order") or {}).get("venue") == venue], as_of,
                               journal=journal)
            out["settled"] += got["settled"]
            out["pending"] += got["pending"]
        except Exception as exc:                            # noqa: BLE001
            out.setdefault("refused_venues", {})[venue] = f"{type(exc).__name__}: {str(exc)[:160]}"
        finally:
            lock.release()
    return out


PARITY = REPO / "data" / "tester" / "t0_parity.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
ENVELOPE = REPO / "data" / "tester" / "t2_envelope_v1.json"
OUT = REPO / "data" / "tester" / "t2_status.json"
T1_STATE = REPO / "data" / "tester" / "t1_state.jsonl"
#: F50: the forward judge's append-only stage record (testing/forward_judge).
STAGE_EVENTS = REPO / "data" / "tester" / "stage_events.jsonl"

#: The dossier-class name the sign-off record uses, per asset class.
#: spot_forex signed 2026-09-17 (addendum 290's dated note).
SIGNOFF_CLASS = {"equity": "spot_equity", "crypto": "spot_crypto",
                 "fx": "spot_forex"}

# R-B RULED 2026-09-17 (addendum 291's dated note), built 2026-09-19
# (build order line 11, item 2): the per-class COST_DIAL_BPS table that
# stood here — {"equity": 2 * 5.51, "crypto": 2 * 80.0}, a second cost
# source beside the registry — is DELETED. Each strategy's dial is now
# resolved from `execution/cost_registry.py` as of the cycle day, round
# trip, by `testing/cost_dial.py`; an instrument the registry cannot
# price is REFUSED with the registry's own reason and the unblock named.
from adaptive_apex.testing.cost_dial import (           # noqa: E402
    margin_bps, pool_dial, resolve_book)
from adaptive_apex.governance import jsonl_rows as _jsonl_lines_mod  # CL-672 (t2 defines its own _jsonl_rows)

#: Notional the size-dependent registry terms (flat commission, impact)
#: are priced at for the status row: the envelope's pilot notional, GBP
#: read as USD at the same "GBP~USD 1:1 a priori, conservative" the live
#: order path below already states. The gate reads the RATE dial, which
#: this does not touch (see cost_dial's module note).
GBP_USD_A_PRIORI = 1.0
#: *(F68 / CL-1185, session A2, 2026-12-21: no longer the rate the status row is
#: priced at. It priced each deployed GBP notional as a USD order, so every flat
#: fee at the deployed size read about 30% high (GBPUSD cached at 1.2983 on
#: 2026-12-08). `_gbp_usd` reads the cached cross on or before the cycle day and
#: records it, dated, on the status file; this 1:1 stands in ONLY where no cross is
#: cached, and the record then says so. The live order path's own 1:1 (`qty =
#: notional_gbp / price` above) is a venue-order line, outside this build.)*


def _gbp_usd(as_of) -> tuple:
    """(USD per GBP, record) on or before `as_of`, from the daily fx cache
    (`budget_estimator.cached_gbp_rate`); the a-priori 1:1 only where no cross is
    cached, NAMED on the record (F68 / CL-1185)."""
    from adaptive_apex.testing.budget_estimator import cached_gbp_rate
    day = str(as_of or READING_DAY)[:10]
    fx, why = cached_gbp_rate("USD", on=day, cache_dir=_cache_dir())
    if fx is None:
        return GBP_USD_A_PRIORI, {"usd_per_gbp": GBP_USD_A_PRIORI, "as_of": None,
                                  "basis": (f"UNMEASURED: {why}; the a-priori 1:1 stands in "
                                            "(F68 / CL-1185)")}
    rate = 1.0 / fx.rate
    return rate, {"usd_per_gbp": rate, "as_of": fx.as_of,
                  "basis": f"cached GBPUSD on or before {day}: {why} (F68 / CL-1185)"}
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"

#: F132 / CL-522 (2026-11-04): the parsed rows of each strict JSONL store,
#: keyed by path and held with the file's (size, mtime_ns) at the parse.
_ROWS: dict = {}


def _jsonl_rows(path) -> list:
    """Every row of the append-only JSONL store at `path`, PARSED ONCE while
    the file is unchanged (F132 / CL-522).

    Before this, each per-strategy reader re-read and re-parsed the whole
    telemetry store: two full parses per registered strategy and up to two
    more per budgeted one, so a T2 run on the store of 2026-11-04 took 49.9 s
    and took 4.8 s after, its status byte-for-byte equal (measured back to back;
    `research/R-F132-t2-reads-and-journal.md`). Every call still stats the
    file, and any change of size or mtime re-parses it, so a reader sees
    exactly the rows a fresh read would see, appends included: only the
    parse is shared, never a snapshot older than the file. The limit, stated:
    a rewrite to the SAME size inside the same mtime tick would be missed
    (git's "racily clean" entry); these stores are append-only, so their size
    only grows. Rows are shared between callers and never mutated by them.
    Blank lines are skipped and a malformed line raises, as each reader did."""
    p = pathlib.Path(path)
    try:
        st = p.stat()
    except OSError:
        return []
    key = (st.st_size, st.st_mtime_ns)
    hit = _ROWS.get(str(p))
    if hit is not None and hit[0] == key:
        return hit[1]
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    rows = _jr.rows_from_text(p.read_text(encoding="utf-8"), str(p))
    _ROWS[str(p)] = (key, rows)
    return rows


def _f28_breakeven_bps(sid: str) -> float | None:
    """The strategy's F28 cost dial from its creation pass row — gross
    capture per round trip, the cost at which net capture is zero
    (`creation_feedback.f28_block`). None where no pass row carries one:
    a gap, never a zero. F153 / CL-520: a T1 re-entrant's row is its re-run's,
    on the failures ledger, read through `testing/reentry.reentrant_row`."""
    row = None
    for line in (_jsonl_lines_mod.lines(PASSES.read_text(encoding="utf-8").splitlines()
                 if PASSES.exists() else ())):
        if not line.strip():
            continue
        try:
            got = json.loads(line)
        except json.JSONDecodeError:
            continue
        if got.get("strategy_id") == sid:
            row = got
            break
    if row is None:
        from adaptive_apex.testing.reentry import reentrant_row
        row = reentrant_row(REPO, sid)
    if row is None:
        return None
    v = (row.get("f28") or {}).get("cost_dial_bps")
    return float(v) if v is not None else None


#: F235 / CL-869: the day the execution-delay reading is taken as of, set once
#: by `main` from --as-of (the runner's clock carve-out, S8). None: the
#: journal's own newest stamp dates it.
READING_DAY = None


def batch_control_hold(sid: str, passes_path=None):
    """F176 / CL-1184 (R-CL1184-1, PROVISIONAL): the hold reason for a strategy whose creation
    pass no weekly batch control judged (`batch_control.hold_reason`), or None: a controlled
    pass, or no pass row at all (a hand-admitted strategy is not a creation pass). A T1
    re-entrant's re-run row is not read here: the hold keys on the admitting pass."""
    from adaptive_apex.research import batch_control as _bcx
    p = pathlib.Path(passes_path) if passes_path is not None else PASSES
    if not p.exists():
        return None
    row = None
    for line in _jsonl_lines_mod.lines(p.read_text(encoding="utf-8").splitlines()):
        if f'"{sid}"' not in line:
            continue
        try:
            got = json.loads(line)
        except json.JSONDecodeError:
            continue
        if got.get("strategy_id") == sid:
            row = got
    return None if row is None else _bcx.hold_reason(row)


def _pass_row_and_delay_record(sid: str):
    """The strategy's creation pass row (or its T1 re-entrant's, F153 / CL-520)
    and the venue execution-delay record, each None where absent: what
    `_delay_wait_reason` and `_horizon_wait_reason` both read."""
    row = None
    for line in (_jsonl_lines_mod.lines(PASSES.read_text(encoding="utf-8").splitlines()
                 if PASSES.exists() else ())):
        if f'"{sid}"' not in line:
            continue
        try:
            got = json.loads(line)
        except json.JSONDecodeError:
            continue
        if got.get("strategy_id") == sid:
            row = got
    if row is None:
        # F153 / CL-520: a T1 re-entrant's judged row is its re-run's
        from adaptive_apex.testing.reentry import reentrant_row
        row = reentrant_row(REPO, sid)
    rec = None
    if row is not None:
        # F235 / CL-869: derived from the order journal at this read, as of
        # the run's --as-of (`READING_DAY`); never the hand-run snapshot
        from adaptive_apex.runtime import execution_delay as _ed
        try:
            rec = _ed.reading(_live_dir(), as_of=READING_DAY)
        except (OSError, ValueError):
            rec = None
    return row, rec


def _delay_wait_reason(sid: str) -> "str | None":
    """R-CL517-2 (iii), ledger addendum 1057: the strategy's creation pass
    row, read against the venue's execution-delay record. A verdict priced
    on the DECLARED delay bound WAITS ON A MEASURED DELAY before T2
    (`fill_convention.delay_wait_reason`); None where it was not, or where
    the venue's delay is now measured, or where no pass row exists."""
    from adaptive_apex.research import fill_convention as fc
    row, rec = _pass_row_and_delay_record(sid)
    return None if row is None else fc.delay_wait_reason(row, rec)


def _horizon_wait_reason(sid: str) -> "str | None":
    """CL-815, ledger addendum 665: the strategy's creation pass row read
    against the venue's declared-horizon verdict
    (`fill_convention.horizon_wait_reason`). A cell on bars of an hour or less
    waits on faster execution, or on finer data, as the verdict says; None for
    a longer bar, a verdict judged at the measured delay, or no pass row."""
    from adaptive_apex.research import fill_convention as fc
    row, rec = _pass_row_and_delay_record(sid)
    return None if row is None else fc.horizon_wait_reason(row, rec)


def _parity_streak_unbroken(sid: str) -> bool:
    if not PARITY.exists():
        return False
    rows = _jsonl_rows(PARITY)
    mine = [r for r in rows if r["strategy_id"] == sid]
    return bool(mine) and all(r["verdict"] == "PARITY_OK" for r in mine)


def _paper_fills_bps(sid: str, since: "str | None" = None,
                     as_of: "str | None" = None) -> list:
    """Per-fill paper shortfall vs decision price, bps, from telemetry
    trade rows (the twin's own record). Paper charges the declared cost
    by construction, so these cluster at the interim — the CI gate is
    measuring the RULER until live fills arrive, which is the point.

    `since` (F50, R-F50-1): after a demotion is lifted the gate's evidence
    clock restarts, so only trades decided on or after the reinstatement
    day count — "promote only on the full gate" (T-R7) on evidence the
    demoting cause did not touch.

    `as_of` (F95 / CL-801, R-CL801-1 option T-prime, ledger addendum 1538):
    the judge day. A fill recorded UNPRICED (no schedule known on its bar
    date) is priced here at the registry as of the judge day
    (`paper_rate.judge_side_rate`), never read as zero. Where the judge day
    has no rate either, the fill is left out and the strategy has no dial
    on the judge day, so T2 gives it no verdict (`restate` is None without
    a deployed dial): it reads UNMEASURED, never at a number."""
    if not TELEMETRY.exists():
        return []
    out = []
    # F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): a re-based leg's
    # superseded-series trades are history, not this twin's fills.
    from adaptive_apex.testing.series_seam import on_current as _on_current
    for row in _on_current(_jsonl_rows(TELEMETRY)):
        if row.get("strategy_id") != sid or row.get("shape") != "trade":
            continue
        if since and str(row.get("decided_on") or "")[:10] < since:
            continue
        if (row.get("cost") or {}).get("status") == "UNPRICED":
            from adaptive_apex.testing import paper_rate as _pr
            if as_of is None or not row.get("fills"):
                continue
            _jr = _pr.judge_side_rate(
                _pr.fill_instrument(row) or "", str(row.get("decided_on"))[:10],
                as_of, _pr.fill_price(row))
            if _jr.rate is not None:
                out.append(_jr.rate * 1e4)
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


def _paper_fill_qtys(sid: str, since: "str | None" = None) -> list:
    """Each paper order's size as a fraction of the deployed unit, in the
    order and under the filter `_paper_fills_bps` uses, one per entry it
    returns (F102, fault CL-348). A 0/1 strategy's orders are all 1.0; an
    averaged strategy's carry `qty` on their fill (`t1_paper.
    step_paper_averaged`). A row without one is a full order, as every row
    before F102 was."""
    if not TELEMETRY.exists():
        return []
    out = []
    # F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): a re-based leg's
    # superseded-series trades are history, not this twin's fills.
    from adaptive_apex.testing.series_seam import on_current as _on_current
    for row in _on_current(_jsonl_rows(TELEMETRY)):
        if row.get("strategy_id") != sid or row.get("shape") != "trade":
            continue
        if since and str(row.get("decided_on") or "")[:10] < since:
            continue
        if row.get("fills"):
            out.append(float(sum(float(f.get("qty", 1.0)) for f in row["fills"])))
    return out


def _price_of(instrument: str, on) -> "float | None":
    """2026-09-22: the share price a per-share cost schedule needs — the
    last cached daily close on or before the cycle day (data/cache/
    <sym>_daily.csv, the same cache the loops read). None when there is
    no cache row, so the dial reads ABSENT with the reason rather than
    pricing at a guess.

    F57 / CL-1343 (R-CL1343-1, PROVISIONAL): read on the HELD series
    (`t0_parity.held_series`) and returned in the ACCOUNT's unit (pence ->
    pounds), the unit the cost dial's notional is in."""
    from adaptive_apex.testing.t0_parity import held_series
    symbol, to_account = held_series(instrument)
    safe = symbol.replace("/", "-").replace(".", "_")
    path = _cache_dir() / f"{safe}_daily.csv"
    if not path.exists():
        return None
    day = str(on)[:10]
    last = None
    from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
    for line in read_shared_text(path, encoding="utf-8").splitlines()[1:]:
        d, _, v = line.partition(",")
        if d[:10] <= day:
            try:
                last = float(v)
            except ValueError:
                continue
    return last * to_account if last and last > 0 else None


def _median_dollar_volume(instrument: str, as_of: "str | None" = None,
                          window: "int | None" = None,
                          basis_out: "list | None" = None) -> "float | None":
    """The median daily close x volume from the stage-8 OHLCV cache, in the
    ACCOUNT's unit; None where the instrument has no OHLCV cache.

    F57 / CL-1343 (R-CL1343-1, PROVISIONAL): lifted out of `main` unchanged
    but for the series (the HELD one, `t0_parity.held_series`) and the unit
    (an LSE close is in pence, so x 1/100: read in pence it would floor the
    capacity ceiling a hundred times too high).

    F68 / CL-1192: the median is `budget_estimator.median_daily_notional`, which
    reads crypto's quote-currency volume as the notional it is (never x price a
    second time) and, given `as_of` and `window`, only the last `window` bars on
    or before `as_of`. With neither it is the whole history, as before; the
    capacity ceiling reads `_adv_gbp`, not this."""
    from adaptive_apex.testing.t0_parity import held_series
    symbol, to_account = held_series(instrument)
    safe = symbol.replace("/", "-").replace(".", "_")
    ohlcv = _cache_dir() / f"{safe}_ohlcv.csv"
    if not ohlcv.exists():
        return None
    import csv as _csv
    from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
    from adaptive_apex.testing.budget_estimator import median_daily_notional
    # F68 / CL-1192 (2026-12-22): volume is split-adjusted and the close is raw (EODHD's
    # methodology), so the close goes into post-split units by the vendor's own split
    # records; a symbol that carries no splits (fx, crypto) reads none, and an equity whose
    # records are not cached is read on the raw close with that said on the basis.
    from adaptive_apex.data_vendors import split_records as _sr
    if not _sr.applies_to(symbol):
        splits = []
    else:
        _state, _recs = _sr.records_for(symbol)
        splits = _recs if _state == _sr.PRESENT else None
    med, _why = median_daily_notional(
        _csv.DictReader(read_shared_text(ohlcv, encoding="utf-8").splitlines()),
        symbol=symbol, to_account=to_account, on=as_of, window=window, splits=splits)
    if basis_out is not None:
        basis_out.append(_why)
    return med


def _adv_gbp(instrument: str, as_of) -> tuple:
    """(ADV in GBP or None, basis) for the capacity ceiling: the median daily
    notional over the last `ADV_WINDOW_BARS` bars on or before `as_of`, on the
    HELD series, converted to GBP at the cached cross on or before `as_of`.
    None with the reason where no cache, no usable bar or no cross exists, so
    the ceiling reads UNMEASURED, never a figure in the wrong currency.
    F68 / CL-1192, R-CL1192-1 W20 x C1, RULED (addendum 1809)."""
    from adaptive_apex.testing.budget_estimator import ADV_WINDOW_BARS, cached_gbp_rate
    from adaptive_apex.testing.t0_parity import held_series
    from adaptive_apex.research.cell_cost import listing_currency
    day = str(as_of or READING_DAY)[:10]
    symbol, to_account = held_series(instrument)
    _med_basis: list = []
    med = _median_dollar_volume(instrument, as_of=day, window=ADV_WINDOW_BARS,
                                basis_out=_med_basis)
    if med is None:
        return None, "no OHLCV cache or no usable bar on or before " + day
    ccy, ccy_basis = (("GBP", "the held series in pence, to pounds") if to_account != 1.0
                      else listing_currency(symbol))
    fx, why = cached_gbp_rate(ccy, on=day, cache_dir=_cache_dir())
    if fx is None:
        return None, f"ADV {med:.6g} {ccy or '?'} not converted: {why}; ceiling UNMEASURED"
    return med * fx.rate, (f"median daily notional of the last {ADV_WINDOW_BARS} bars to {day} "
                           f"on {symbol}, {med:.6g} {ccy} ({ccy_basis}) x {fx.rate:.6g} "
                           f"{fx.pair} as of {fx.as_of} (R-CL1192-1, RULED addendum 1809); "
                           + (_med_basis[0] if _med_basis else ""))


def _budget_for(s: dict, cls: str, dial_bps: float,
                framework: "dict | None" = None,
                as_of: "str | None" = None,
                deployment: "dict | None" = None,
                book_es: "tuple | None" = None) -> dict:
    """The per-strategy recommended budget range, from what is measured
    today: forward returns from the T1 equity path, ADV from the OHLCV
    cache, sizing via the ruled machinery. Every gap declared."""
    from dataclasses import asdict
    sid = s["strategy_id"]
    inst = legs_of(s)[0]
    # `L12 CR-FORWARD-EXPOSURE` (2026-10-07, faults CL-08 / CL-63). This
    # read "forward per-step returns from the twin's equity snapshots" —
    # one per T1 CYCLE, ~46 a data day, and only rows keyed exactly `sid`,
    # so a multi-leg strategy (keys `sid|leg`) read NO returns at all. The
    # zeros between copies were dropped by `evidence_sizing` as flat steps,
    # which hid the first defect; the second was silent. Now: one return
    # per BAR over every leg (R-CL-26), and the latest exposure, so the
    # evidence block can say whether evidence is accruing.
    from adaptive_apex.testing.forward_exposure import (
        bar_path, latest_exposure)
    state_rows = []
    state_path = T1_STATE
    if state_path.exists():
        state_rows = list(_jsonl_rows(state_path))
    # CL-244, addendum 717 ruling 3: the window starts at its newest restart
    from adaptive_apex.testing.window_restart import windowed as _windowed
    state_rows = _windowed(REPO, state_rows)
    # F95 / CL-801 (R-CL801-1 option T-prime item 4, ledger addendum 1538): the
    # sizer reads the paper path REPLAYED EXACTLY at the judge day, each fill
    # at its own bar date's registry rate (an UNPRICED or pre-build fill
    # restated), never an additive per-fill netting, which the gate measured
    # up to about 2 bps a step off (`scripts/mc_cl801_paper_rate.py`, I1).
    # A path that cannot be restated is UNMEASURED and sizes nothing.
    from adaptive_apex.testing.paper_rate import restated_bar_path
    from adaptive_apex.testing.series_seam import on_current as _on_current
    _trades = ([r for r in _on_current(_jsonl_rows(TELEMETRY))
                if r.get("shape") in ("trade", "bucket_fields", "series_rebase")]
               if TELEMETRY.exists() else [])
    # F101 / CL-1039: the deployed flat is replayed INTO each fill's charge
    # (rate + flat a side), the path the engine makes charging both; it is
    # not subtracted from a step afterwards, which is first order only and
    # measured up to 4.80 bps a step off at the live flats of 2026-12-04.
    _dial = (deployment or {}).get("dial_at_deployed") or {}
    _flat = (float(_dial["flat_round_trip_bps"]) / 2.0 / 1e4
             if _dial.get("flat_round_trip_bps") is not None else 0.0)
    path = restated_bar_path(state_rows, _trades, sid,
                             judge_day=str(as_of or READING_DAY)[:10],
                             default_instrument=inst, flat_per_side=_flat)
    if not isinstance(path, list):
        return {"floor_gbp": None, "viable": None,
                "basis": ("paper path UNMEASURED at the judge day: "
                          + path.why[:200] + " (F95 / CL-801, ledger addendum "
                          "1538): no number stands in")}
    eq = [e for _, e in path]
    rets = [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]
    # F101 / CL-346 (RULED by Hussain, addendum 837, "yees"): the sizer nets
    # the deployed size's per-fill FIXED fee from the returns before sizing -
    # the flat part of what `framework_deployment.restate` adds to each paper
    # fill, on the step each fill is on. Passed only where T2 restates (the
    # framework in force and a deployed dial), so the two readers of one fill
    # carry the same fixed fee or neither does. Built over the SAME steps as
    # `rets` (the a > 0 filter), so a dropped step cannot shift a fee.
    # F101 / CL-1039: the per-step series is now the RECORD of the flat the
    # path already carries (`fees_in_path=True`), never netted a second time.
    fixed_fees, fee_basis = None, None
    if _dial.get("flat_round_trip_bps") is not None:
        from adaptive_apex.testing.evidence_sizing import fixed_fee_series
        _legs = legs_of(s)
        _keys = {leg_key(sid, inst, _legs) for inst in _legs}
        _fills = []
        if TELEMETRY.exists():
            for _r in _on_current(_jsonl_rows(TELEMETRY)):    # F57 / CL-813
                if (_r.get("shape") == "trade" and _r.get("stage") == "T1"
                        and _r.get("strategy_id") in _keys and _r.get("fills")):
                    _fills.append(str(_r.get("decided_on") or "")[:10])
        _dates = [d for d, _ in path]
        _all = fixed_fee_series(_dates, _fills, flat_per_side=_flat,
                                n_legs=len(_legs))
        fixed_fees = [f for (a, _b), f in zip(zip(eq, eq[1:]), _all) if a > 0]
        fee_basis = (f"flat {_flat * 1e4:.4f} bps a side at the deployed USD "
                     f"{_dial.get('notional_usd')} on {len(_fills)} paper fill(s), "
                     "replayed into each fill's charge (CL-1039)")
    peak = max(eq) if eq else 1.0
    dd = (peak - eq[-1]) / peak if eq else 0.0
    tel_rows = []
    if TELEMETRY.exists():
        tel_rows = _jsonl_rows(TELEMETRY)
    exposure_now = latest_exposure(tel_rows, sid)
    # ADV from the stage-8 OHLCV cache, if this instrument has one (F57 /
    # CL-1343: on the HELD series, in the account's unit)
    # F68 / CL-1192 (R-CL1192-1 W20 x C1, RULED addendum 1809): the last 20 bars to the
    # cycle day, in GBP; the whole-history median in the quote currency is gone.
    adv, adv_basis = _adv_gbp(inst, as_of)
    _usd_per_gbp, _ = _gbp_usd(as_of)
    # F68 / CL-209 (2026-10-13): the floor from the REGISTRY at each size, as
    # of the cycle day (`budget_estimator.registry_cost_floor_gbp`), never the
    # undated flat-fee table, which floored AMD at GBP 33,626 that morning.
    venue = VENUE_BY_CLASS.get(cls, "ibkr")
    from adaptive_apex.testing.budget_estimator import registry_cost_floor_gbp
    floor = (registry_cost_floor_gbp(instrument=inst, on=as_of, venue=venue,
                                     gbp_usd=_usd_per_gbp,    # F68 / CL-1185
                                     share_price_usd=_price_of(inst, as_of))
             if as_of is not None else None)
    if floor is not None and floor.get("floor_gbp") is None:
        return {"floor_gbp": None, "viable": None,
                "basis": ("cost floor UNMEASURED from the registry: "
                          + str(floor.get("why"))[:200]
                          + " — no flat-fee constant stands in (CL-209)")}
    # F284 / CL-1135 (R-CL1135-1, RULED by Hussain, ledger addendum 1834): a TIMING route (every family but
    # buy_and_hold, the HOLD route of addendum 533 R4) is sized on its exposure-matched intercept over its own
    # instruments HELD, read from the series the leg is priced on (`t0_parity.held_series`, the cache file
    # `_price_of` reads) on the path's own bar dates and over the SAME steps as `rets` (the a > 0 filter). Never
    # `consumed_bars.jsonl`, whose closed bars the vendor restates (CL-1500). A hole in any leg's closes leaves the
    # benchmark UNMEASURED: no number stands in, and `evidence_sizing._against_the_hold` KEEPS the record as sized
    # against cash, its basis saying "timing edge UNMEASURED" (addendum 1844; a hole never sizes zero). CL-1554,
    # 2026-12-23: this line said a hole sized the record ZERO, the opposite of what the owner does.
    _timing = str(s.get("family") or "") != "buy_and_hold"
    _bench = None
    if _timing:
        import csv as _csv
        from adaptive_apex.testing.evidence_sizing import benchmark_over_bars
        from adaptive_apex.testing.t0_parity import held_series
        _closes = {}
        for _leg in legs_of(s):
            _sym, _ = held_series(_leg)
            _f = _cache_dir() / f"{_sym.replace('/', '-').replace('.', '_')}_daily.csv"
            _cl = {}
            if _f.exists():
                # CL-351: through the shared-read door `_price_of` uses on this same file, never a plain open
                from adaptive_apex.runtime.durable_replace import read_shared_text
                for _r in _csv.DictReader(read_shared_text(_f, encoding="utf-8").splitlines()):
                    try:
                        _cl[str(_r.get("date"))[:10]] = float(_r.get("value") or _r.get("close"))
                    except (TypeError, ValueError):
                        pass
            _closes[_leg] = _cl
        _all = benchmark_over_bars([d for d, _ in path], _closes)
        if _all is not None:
            _bench = [bv for (a, _b), bv in zip(zip(eq, eq[1:]), _all) if a > 0]
    est = estimate_budget(
        strategy_id=sid, venue=venue, floor=floor,
        declared_side_cost_bps=dial_bps / 2,  # dial is round-trip
        # F02 (2026-10-12, CL-65 decision 1): the capital is the VENUE'S
        # ruled bankroll from config/capital_framework.yaml, not the literal
        # 1000.0 that stood here. Where no framework reading exists the
        # record SAYS so (below) rather than passing the literal off as one.
        median_dollar_volume=adv,
        capital_gbp=(framework or {}).get("capital_gbp") or 1000.0,
        forward_returns=rets, current_drawdown=dd,
        exposure_now=exposure_now,
        fixed_fees=fixed_fees,
        fees_in_path=fixed_fees is not None,
        # F101 / CL-1183 (R-CL1183-1, PROVISIONAL): the book-level ES budget on the paper book, computed once
        # by main over the budgeted strategies (budget_estimator.paper_book_es); None leaves the record saying
        # that no tail clamp applies, never claiming one.
        book_es_fraction=(book_es or (None, None))[0],
        book_es_basis=(book_es or (None, None))[1],
        benchmark_returns=_bench, timing_route=_timing,
        # R-CL-16's calculated limit needs forward history this book
        # does not have yet; path_risk's stated 30% ruin floor stands
        # in, declared provisional. This is addendum 151's LAYER-2 melt,
        # per strategy — NOT the retired layer-3 rungs: CL-172's ruling
        # named the rungs and its evidence never measured this melt, so it
        # is kept (research/R-F02-gates-wiring.md).
        ruled_dd_limit=0.30,
        kelly_cap=(framework or {}).get("kelly_cap"),
        framework_notional_gbp=(framework or {}).get("deployed_gbp"),
        book_multiplier=(framework or {}).get("book_multiplier"))
    rec = asdict(est)
    rec["adv_basis"] = adv_basis    # F68 / CL-1192: which bars, which currency, which rate
    #: the flat per side the sizer netted, bps, as a NUMBER beside the words:
    #: `health.cost_parity` compares it with this row's own restatement
    #: (None where nothing was netted, never 0.0, which would read "no fee").
    rec["fixed_fee_per_side_bps"] = (
        float(_dial["flat_round_trip_bps"]) / 2.0 if fee_basis is not None else None)
    rec["fixed_fee"] = (fee_basis if fee_basis is not None else
                        "not netted: T2 restates no deployed fixed fee for "
                        "this row (framework not in force, or no deployed "
                        "dial), so the sizer nets none either")
    if framework is None:
        rec["framework"] = ("BLANK or unsized: capital fell back to the "
                            "pre-framework GBP 1,000 and no framework bound "
                            "applies; read this row's deployment for why")
    # F304 / CL-1312: the CAPACITY READING beside the budget, RECORD ONLY (no door reads it, the ceiling is
    # unchanged): the notional at which the evidence's own mean step return is eaten by modelled impact.
    rec["capacity"] = _capacity_for(sid, legs_of(s), path, rec, as_of,
                                    pilot_gbp=(deployment or {}).get("deployed_gbp"))
    return rec


def _capacity_for(sid: str, legs: list, path: list, rec: dict, as_of, *, pilot_gbp=None) -> dict:
    """F304 / CL-1312 (research/R-CL1312-capacity-sweep.md): `testing.capacity_sweep.capacity_reading` on this
    row's evidence. The fills are the T1 trade rows with fills for this strategy's legs dated inside the path,
    the steps the evidence's own n; each leg's ADV is the ruled `_adv_gbp` and its volatility the same 20 bars
    of the held daily series `_price_of` reads. A failure is recorded, never raised: the budget row stands."""
    try:
        from adaptive_apex.testing.capacity_sweep import capacity_reading, daily_vol_from_closes
        from adaptive_apex.testing.t0_parity import held_series
        from adaptive_apex.testing.series_seam import on_current as _on_current
        from adaptive_apex.execution.cost_registry import build_default_registry
        from adaptive_apex.runtime.durable_replace import read_shared_text
        import csv as _csv
        ev = rec.get("evidence") or {}
        day = str(as_of or READING_DAY or "")[:10] or None
        dates = [d for d, _ in path]
        lo_d, hi_d = (str(dates[0])[:10], str(dates[-1])[:10]) if dates else ("", "")
        keys = {leg_key(sid, inst, legs) for inst in legs}
        fill_days = set()                       # (leg key, day): one fill step per leg per day
        if TELEMETRY.exists():
            for r in _on_current(_jsonl_rows(TELEMETRY)):
                if (r.get("shape") == "trade" and r.get("stage") == "T1" and r.get("strategy_id") in keys
                        and r.get("fills")):
                    d = str(r.get("decided_on") or "")[:10]
                    if lo_d <= d <= hi_d:
                        fill_days.add((r.get("strategy_id"), d))
        priced = {x.instrument_id for x in build_default_registry().schedules
                  if x.impact_profile or x.impact_coefficient}
        leg_rows = []
        for inst in legs:
            sym, _ = held_series(inst)
            adv, adv_basis = _adv_gbp(inst, day)
            f = _cache_dir() / f"{sym.replace('/', '-').replace('.', '_')}_daily.csv"
            vol, vol_basis = (daily_vol_from_closes(
                _csv.DictReader(read_shared_text(f, encoding="utf-8").splitlines()), on=day)
                if f.exists() else (None, f"no daily cache {f.name}"))
            leg_rows.append({"instrument": inst, "adv_gbp": adv, "adv_basis": adv_basis,
                             "daily_vol": vol, "vol_basis": vol_basis,
                             "registry_prices_impact": inst in priced or sym in priced})
        # a 0/1 path alternates entry and exit fills on each leg, so an ODD count leaves that leg open at the
        # path's end with its exit fill owed: charged, never left out (an averaged leg reads the same rule)
        from collections import Counter as _Counter
        owed = sum(1 for _k, _n in _Counter(k for k, _d in fill_days).items() if _n % 2)
        return capacity_reading(mean_step=ev.get("mean"), lower_95_step=ev.get("edge_lower_95"),
                                # the mean is over the INFORMATIVE steps (`evidence_sizing`: a flat step is no
                                # evidence), so the fill rate is fills per informative step: m = f * I(N) at
                                # breakeven is then the all-steps identity m * n_inf / n = (fills / n) * I(N)
                                n_steps=int(ev.get("n_informative") or 0), fills=len(fill_days), legs=leg_rows,
                                pilot_gbp=pilot_gbp, ceiling_gbp=rec.get("ceiling_gbp"), owed_exits=owed)
    except Exception as exc:                    # noqa: BLE001 - a record, never a refusal of the budget row
        return {"status": "UNMEASURED", "gates": False,
                "why": f"capacity reading raised {type(exc).__name__}: {str(exc)[:200]}"}


def refuse_before_pooling(strategies: list, stages: dict, void_ids) -> dict:
    """The refusals T2 makes before anything is pooled, sized or deployed;
    REMOVES each refused row from `strategies` in place and returns
    {strategy_id: status row}.

    F50 (CL-150, R-F50-2) first: a strategy the stage record holds DEMOTED
    to T0 or RETIRED. CL-395 second: a ruled-void id (addendum 665 section
    1) reads VOID; a void id the stage record already refused keeps its
    stage state, so promotion_judge_check X3 still agrees, and carries the
    void beside it."""
    from adaptive_apex.testing.forward_registry import void_reason
    status = {}
    for s in list(strategies):
        st = stages.get(s["strategy_id"])
        if st is not None and (st.retired or st.stage == "T0"):
            status[s["strategy_id"]] = {
                "state": "RETIRED" if st.retired else "DEMOTED",
                "why": (f"forward judge: {st.stage} since {st.since} "
                        f"({st.open_cause}); see data/tester/"
                        "stage_events.jsonl"),
                "stage": {"stage": st.stage, "since": st.since,
                          "cause": st.open_cause}}
            strategies.remove(s)
    # CL-395: a VOID id is not evidence and is out of the forward book — no
    # fills, no dial, no pool, no deployment. A stage-refused void id keeps
    # its stage state and carries the void beside it.
    for s in list(strategies):
        if s["strategy_id"] in void_ids:
            status[s["strategy_id"]] = {
                "state": "VOID", "why": void_reason(s["strategy_id"])}
            strategies.remove(s)
    for sid in set(void_ids) & set(status):
        status[sid].setdefault("void", void_reason(sid))
    return status


#: F305 / CL-1314: a T2 state that makes a strategy an INCUMBENT for the champion-challenger record — it holds,
#: or is ready for, a live pilot this cycle. Read by `_champion_challenger` only; it gates nothing.
INCUMBENT_STATES = ("LIVE_ORDER_SUBMITTED", "READY_AWAITING_LIVE_FLAG")


def _champion_challenger(strategies, status, live_rows, t1_rows) -> dict:
    """F305 / CL-1314: each incumbent paired with every other strategy on its instrument, compared over the same
    days by `testing/champion_challenger` (record only: it allocates, gates and moves nothing). An incumbent is
    a strategy in INCUMBENT_STATES this cycle or with a live fill on record. Fail-open: a failure costs the
    record, never the run, and is said on the record."""
    try:
        from adaptive_apex.testing import champion_challenger as _cc
        inc = {sid for sid, st in status.items() if (st or {}).get("state") in INCUMBENT_STATES}
        inc |= {r.get("strategy_id") for r in (live_rows or []) if r.get("fill") and r.get("strategy_id")}
        return _cc.station_record(registry=strategies, incumbents=sorted(inc), t1_rows=t1_rows)
    except Exception as exc:                                    # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {str(exc)[:200]}",
                "basis": "F305 / CL-1314; the record failed this cycle, the run did not"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--live", action="store_true",
                    help="require a wired transport; without one this "
                         "flag refuses rather than pretends")
    args = ap.parse_args()
    global READING_DAY
    READING_DAY = args.as_of
    # F68 / CL-1185: the cycle's GBPUSD, read once and recorded on the status file
    GBP_USD, _gbp_usd_rec = _gbp_usd(args.as_of)

    envelope = json.loads(ENVELOPE.read_text(encoding="utf-8"))
    # CL-395: the registry through its one reader, the ruled void list
    # applied (addendum 665 section 1). Void rows are refused by name below,
    # AFTER the stage record's refusal so the stage record still governs a
    # demoted or retired id's state (promotion_judge_check X3).
    from adaptive_apex.testing.forward_registry import read as read_registry
    _view = read_registry(VOID_ROOT, path=str(REG))
    strategies = _view.live + _view.void
    status = {}
    # T-R12: pool per (family, venue) BEFORE the gate — the assembly the
    # gate's own docstring asks its caller for and nobody did. Each pool
    # carries who is in it and each member's own n (item 1, addendum 303).
    class_of = {s["strategy_id"]: asset_class_of(legs_of(s)[0])
                for s in strategies}
    # F50 (CL-150, addendum 651): the forward judge's stage record. A
    # strategy DEMOTED to T0 or RETIRED is refused here with its event named
    # (R-F50-2) and contributes nothing to its pool; T1 paper keeps stepping
    # as an observation. Absent record = every strategy at T1 (T-R15).
    from adaptive_apex.testing.forward_judge import fold_stages, _jsonl
    stages = fold_stages(_jsonl(STAGE_EVENTS))
    status.update(refuse_before_pooling(strategies, stages, _view.void_ids))
    fills_by_sid = {s["strategy_id"]: _paper_fills_bps(
        s["strategy_id"],
        since=getattr(stages.get(s["strategy_id"]), "evidence_since", None),
        as_of=args.as_of)
        for s in strategies}
    qtys_by_sid = {s["strategy_id"]: _paper_fill_qtys(
        s["strategy_id"],
        since=getattr(stages.get(s["strategy_id"]), "evidence_since", None))
        for s in strategies}
    # R-B (line 11): the dial per strategy from the registry, as of the
    # cycle day, BEFORE pooling — a member the registry cannot price has
    # no budget to be contained within, so it is refused here and keyed
    # to no pool (before this, a strategy refused for "no cost dial"
    # still contributed its fills to its pool's n).
    dials, dial_absent = resolve_book(
        strategies, on=args.as_of,
        notional_usd=float(envelope["pilot_notional_gbp"]) * GBP_USD,   # F68 / CL-1185
        legs_of=legs_of, price_of=_price_of)
    for sid, gap in dial_absent.items():
        status[sid] = {"state": "REFUSED",
                       "why": f"cost dial ABSENT: {gap.reason[:160]}",
                       "cost_dial": gap.as_record()}
    priceable = [s for s in strategies if s["strategy_id"] in dials]
    pools, key_of, pool_refused = pool_shortfalls(
        priceable, fills_by_sid, class_of=class_of,
        venue_by_class=VENUE_BY_CLASS)
    # T-R8 wired (item 14 S2, 2026-09-18): the measured paper/live
    # exchange rate per pool, both sides T-R3-gated; recorded beside the
    # status so T1 reads the rate it weights by. Live rows without a
    # shortfall number are counted, never read as zero.
    from adaptive_apex.testing.exchange_rate_wire import (
        live_costs, live_shortfalls, measure as measure_exchange_rates)
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    _live_rows = _jr.rows(LIVE_ORDERS)
    # CL-493: a queued order's outcome, re-read at its venue in live mode
    # (the dry run sends nothing and reads nothing), appended, then read.
    _settlement = None
    # F135 / CL-536: every T2 order whose existence is unknown is asked for at
    # its venue first, so an order that reached the venue is booked (and then
    # settled below) whether or not its strategy sends again.
    _resolution = _resolve_queued(args.as_of) if args.live else None
    if _resolution and _resolution.get("resolved"):
        _live_rows = _jr.rows(LIVE_ORDERS)
    if args.live and _unsettled(_live_rows):
        _settlement = _settle_queued(_live_rows, args.as_of)
        if not LIVE_ORDERS.exists():        # read_text raised here before; keep that
            raise FileNotFoundError(2, "No such file or directory", str(LIVE_ORDERS))
        _live_rows = _jr.rows(LIVE_ORDERS)
    _live_by_sid, _live_without = live_shortfalls(_live_rows)
    # CL-276 (2026-10-15): the same costs with each missing one's reason, for
    # T2's venue fidelity reading below — one input, never a second parse.
    _live_costs_by_sid, _live_cost_gaps = live_costs(_live_rows)
    # F01 / CL-1294 build 3: T-R2, each live fill against its paper twin's trade in
    # the four Perold parts, or the stated reason none is formed. Recorded beside
    # the status only (twin_shortfall.GATES False): no verdict, dial or demotion reads it.
    try:
        from adaptive_apex.testing import twin_shortfall as _ts
        from adaptive_apex.testing.exchange_rate_wire import fold_settlements as _fold
        from adaptive_apex.testing.series_seam import on_current as _on_cur
        from adaptive_apex.runtime import money_path as _mp
        from adaptive_apex.runtime import order_event_log as _oel
        # the decision bar and price are the journal's SUBMIT_INTENT's (keyed by the
        # order's client id); the live row does not carry them (F132's J6 pins it)
        _twin_shortfall = _ts.decompose(
            _fold(_live_rows),
            _on_cur(_jsonl_rows(TELEMETRY)) if TELEMETRY.exists() else [],
            intents=_oel.read(str(_mp.paths("live").journal)).rows)
    except Exception as exc:                                # a record, never a stop
        _twin_shortfall = {"error": f"{type(exc).__name__}: {exc}"[:300], "gates": False}
    # ONE dial per pool for the pooled CI: the tightest member's (cost_dial.
    # pool_dial — min over members, a priori, UNRULED, conservative), with
    # every member's own dial recorded beside it.
    _members_by_key = {}
    for _sid, _key in key_of.items():
        _members_by_key.setdefault(tuple(_key), {})[_sid] = dials[_sid]
    _pool_dial_by_key = {k: pool_dial(m) for k, m in _members_by_key.items()}
    _dial_by_key = {k: v["dial_bps"] for k, v in _pool_dial_by_key.items()
                    if v is not None}
    exchange_rates = measure_exchange_rates(
        pools=pools, key_of=key_of, live_by_sid=_live_by_sid,
        dial_by_key=_dial_by_key, on=args.as_of)
    # F02 (2026-10-12, CL-65 decisions 1-3 and CL-172; addendum 665): the
    # framework's deployed size per strategy and the venue BOOK ladder.
    # `testing/framework_deployment.py` sizes each venue's book risk-only and
    # resolves the dial AT that size; `testing/venue_book.py` reads the book's
    # drawdown from its high point, UNMEASURED while the fill capture does
    # not cover the day. Nothing here places an order: the pilot path below
    # is unchanged and the T-R6 ramp stands as ruled.
    from adaptive_apex.testing.capital_framework import (
        book_tier, econ_rule, framework_in_force, limits_for)
    #: Before the first framework version the forward stage judged on the
    #: RATE dial at the pilot with raw fills — the basis in force then.
    _in_force = framework_in_force(args.as_of)
    from adaptive_apex.testing.framework_deployment import (
        BARS_PER_YEAR, deploy, restate)
    from adaptive_apex.testing.venue_book import read_book
    from adaptive_apex.research.sesoi import label, power_at, sesoi_record
    deployment = deploy(
        priceable, as_of=args.as_of,
        venue_of=lambda s: VENUE_BY_CLASS.get(class_of[s["strategy_id"]]),
        instrument_of=lambda s: legs_of(s)[0], f28_of=_f28_breakeven_bps,
        price_of=_price_of, gbp_usd=GBP_USD)    # F68 / CL-1185
    book = {}
    # R-F02-1's band needs the multiplier in force: last cycle's, from the
    # status this run is about to replace (None on a first run).
    try:
        _prev_book = (json.loads(OUT.read_text(encoding="utf-8"))
                      .get("framework") or {}).get("book") or {}
    except (OSError, ValueError):
        _prev_book = {}
    # F101 / CL-1183 (R-CL1183-1, PROVISIONAL): the ladder's ES arm (risk_switches: "ES budget used ...:
    # budget halved until inside") read a constant 0.0. It now reads the ES budget USED: the previous cycle's
    # recommended points on the venue over that cycle's book ES budget (fraction x capital). The ladder runs
    # before this cycle's budgets exist, so it reads the last cycle's, one cycle late, and says so.
    try:
        _prev_doc = json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        _prev_doc = {}
    _prev_es = ((_prev_doc.get("framework") or {}).get("book_es") or {})
    def _es_used(venue):
        frac = _prev_es.get("fraction")
        cap = ((((_prev_doc.get("framework") or {}).get("venues") or {}).get(venue) or {})
               .get("limits") or {}).get("capital_gbp")
        pts = [float((r.get("budget") or {}).get("point_gbp") or 0.0)
               for r in (_prev_doc.get("status") or {}).values()
               if (r.get("budget") or {}).get("recommended_gbp")
               and (r.get("budget") or {}).get("venue") == venue]
        if not frac or not cap:
            return 0.0, ("no ES budget used: the last cycle had no book ES budget above zero, so no range "
                         "was recommended (R-CL1183-1)")
        used = sum(pts) / (float(frac) * float(cap))
        return used, (f"last cycle: {len(pts)} recommended point(s) GBP{sum(pts):,.0f} over the book ES "
                      f"budget {float(frac):.4f} x GBP{float(cap):,.0f} (one cycle late, R-CL1183-1)")
    for venue, vrec in deployment["venues"].items():
        if vrec.get("state") != "SIZED":
            book[venue] = {"reading": None, "why": vrec.get("why")}
            continue
        reading = read_book(venue, args.as_of)
        _used, _used_why = _es_used(venue)
        book[venue] = {"reading": reading.as_record(),
                       "tier": book_tier(
                           limits_for(venue, args.as_of), reading.drawdown,
                           es_used_fraction=_used,
                           previous_multiplier=((_prev_book.get(venue) or {})
                                                .get("tier") or {}).get("multiplier")),
                       "es_used": {"fraction": round(_used, 4), "basis": _used_why}}
    deployed_by_sid = deployment["strategies"]
    # F102 (CL-348): each order restated at its own size — the flat fee is
    # per order, so a partial order of an averaged strategy pays it in full.
    restated_by_sid = {sid: restate(fills_by_sid[sid], deployed_by_sid.get(sid),
                                    qtys_by_sid.get(sid))
                       for sid in fills_by_sid}
    # The pools the GATE reads are built from the restated fills (decision
    # 3); T-R8's exchange rates above keep the rate pools, which decision 3
    # does not name.
    pools_allin, key_allin, _ = pool_shortfalls(
        [s for s in priceable
         if restated_by_sid.get(s["strategy_id"]) is not None],
        {k: v for k, v in restated_by_sid.items() if v is not None},
        class_of=class_of, venue_by_class=VENUE_BY_CLASS)
    _rule = econ_rule()
    # F03 / CL-847: sub-ruling 2's testing column (addendum 665) covers T2,
    # not the intake alone. A strategy whose instrument (or basket member)
    # reads a screening status that does not allow testing HOLDS AT T1 by
    # name below, and is gated again the cycle the register reads PASS. Its
    # fills stay in its pool: a screening hold says nothing about what the
    # venue charged. Read once; an unreadable register raises.
    from adaptive_apex.testing.forward_holds import (
        screening_held as _screening_held, _members as _members_of)
    _scr_held = _screening_held(strategies, root=str(SCREENING_ROOT))
    # F03 / CL-814 part 1, (h): addendum 665's ratified proposal 1, a
    # measured spread before promotion. The newest dated MEASURED spread per
    # instrument, read once; a delayed quote is never one, a missing one is
    # never a zero (`quote_coverage.measured_spreads`).
    from adaptive_apex.execution.quote_coverage import (
        measured_spreads as _measured_spreads,
        spread_wait_reason as _spread_wait_reason)
    _spreads = _measured_spreads(str(SPREAD_ROOT))
    # F03 / CL-814 (i), R-CL814-1 RULED (A), ledger note fbdf37fe: a legacy
    # single-rule pass (judged at the decision close before R-CL476-1) waits
    # ON FINER DATA until its one counted re-check at the worst executable
    # convention holds. Read once: the passes ledger, the re-check store and
    # what is owed now (a missing reading is never a pass).
    from adaptive_apex.research import convention_recheck as _cr
    _cr_passes = _cr.first_rows(_cr._jsonl(pathlib.Path(RECHECK_ROOT) / "data"
                                           / "loop_state" / "bg_passes.jsonl"))
    _cr_rows = _cr.rechecks_at(RECHECK_ROOT)
    _cr_owed = {o["strategy_id"]: o for o in _cr.owed_at(
        RECHECK_ROOT, passes=list(_cr_passes.values()),
        live_ids=[str(s.get("strategy_id")) for s in strategies],
        rechecks=_cr_rows, as_of=args.as_of)}
    #: hypotheses tested together at T2 — every priceable strategy, a
    #: priori: each is its own forward test (Bonferroni, sesoi.power_at).
    _k = len(priceable)
    sesoi_by_sid = {}
    # F101 / CL-1183 (R-CL1183-1, PROVISIONAL): the book-level ES budget, computed ONCE over the strategies
    # this loop budgets (priceable, less the screen-held), on the paper book (budget_estimator.paper_book_es).
    from adaptive_apex.testing.budget_estimator import paper_book_es
    from adaptive_apex.testing.paper_rate import restated_bar_path as _rbp  # noqa: F401 (the helper's reader)
    from adaptive_apex.testing.series_seam import on_current as _oc
    from adaptive_apex.testing.window_restart import windowed as _win
    _es_state = _win(REPO, list(_jsonl_rows(T1_STATE))) if T1_STATE.exists() else []
    _es_trades = ([r for r in _oc(_jsonl_rows(TELEMETRY))
                   if r.get("shape") in ("trade", "bucket_fields", "series_rebase")]
                  if TELEMETRY.exists() else [])
    _book_es = paper_book_es(_es_state, _es_trades,
                             [s["strategy_id"] for s in priceable if s["strategy_id"] not in _scr_held],
                             judge_day=str(args.as_of)[:10])
    # F277 / CL-1086 (R-CL1086-2, RULED addendum 1654; numbers PROVISIONAL,
    # research/R-CL1086-2-eb-width-build.md): each venue's declared per-fill range for (d),
    # [0, the largest (c) contain limit over the strategies priced on it], read from the
    # models (the all-in dial the loop below gates on) before any fill is judged.
    from adaptive_apex.testing.eb_width import declared_ranges as _declared_ranges
    _d_ranges = _declared_ranges(
        {s["strategy_id"]: ((deployed_by_sid.get(s["strategy_id"]) or {}).get(
            "dial_at_deployed") or {}).get("all_in_round_trip_bps")
         if _in_force else dials[s["strategy_id"]].dial_bps for s in priceable},
        {s["strategy_id"]: VENUE_BY_CLASS.get(class_of[s["strategy_id"]]) for s in priceable})
    for s in priceable:
        sid = s["strategy_id"]
        if sid in _scr_held:
            status[sid] = {"state": "HOLDING_AT_T1",
                           "why": _scr_held[sid][:300],
                           "n_fills": len(fills_by_sid.get(sid) or [])}
            continue
        cls = class_of[sid] or "unknown"
        dial_rec = dials[sid]
        dial = dial_rec.dial_bps
        dep = deployed_by_sid.get(sid) or {"why": "not in the deployment"}
        allin = (dep.get("dial_at_deployed") or {}).get("all_in_round_trip_bps")
        if not _in_force:
            allin = dial
            restated_by_sid[sid] = list(fills_by_sid[sid])
        _venue = VENUE_BY_CLASS.get(cls)
        _vlim = (deployment["venues"].get(_venue) or {}).get("limits") or {}
        _tier = (book.get(_venue) or {}).get("tier") or {}
        framework = ({"capital_gbp": _vlim["capital_gbp"],
                      "kelly_cap": _vlim["kelly_cap"],
                      "deployed_gbp": dep.get("deployed_gbp"),
                      "book_multiplier": _tier.get("multiplier")}
                     if _vlim and dep.get("state") == "SIZED" else None)
        sesoi = sesoi_record(
            family=str(s.get("family")), instrument=legs_of(s)[0],
            c_all_in_bps=allin, deployed_gbp=dep.get("deployed_gbp"),
            sigma_bar=dep.get("vol_bar"),
            bars_per_year=BARS_PER_YEAR.get(cls, 252),
            planned_years=None, pre_registered=True, hypotheses=_k,
            rule=_rule)
        if sesoi.get("N"):
            # The evidence the T2 gate PLANS: its 30-fill floor, one fill a
            # side, is 15 round trips at the family's measured N. The block is
            # judged by a gate fixed in code before it began: pre-registered.
            # F102 (CL-348, 2026-10-22): true of a 0/1 rule only. An averaged
            # (station) strategy's 30 orders are partial steps — measured in
            # zero-edge worlds, a median 28 orders a year against 3.5 round-trip
            # equivalents (scripts/mc_f102_averaged_trading.py E4) — so this
            # plan overstates a station's planned years; stated, not re-planned.
            yrs = 15.0 / float(sesoi["N"])
            pw = power_at(float(sesoi["sesoi_annual_sharpe"]), yrs, _k)
            sesoi.update({"planned_years": round(yrs, 3),
                          "planned_basis": ("T2's 30-fill floor = 15 round "
                                            "trips at the family's N"),
                          "power_at_sesoi": round(pw, 4),
                          "label": label(True, pw)})
        sesoi_by_sid[sid] = sesoi
        cost_report = {
            "dial": dial_rec.as_record(),
            "pool_dial": _pool_dial_by_key.get(tuple(key_of[sid]))
            if sid in key_of else None,
            "margin": margin_bps(_f28_breakeven_bps(sid), dial_rec),
            "pilot_label": (("the dial above is the RATE at the GBP 25 "
                             "pilot: a LABEL that never decides (addendum "
                             "665, decision 3)") if _in_force else
                            ("PRE-FRAMEWORK day: the rate dial at the pilot "
                             "decides, the basis in force before 2026-10-09")),
            "deployed": dep,
            # CL-258 / CL-276 (2026-10-15): the venue reading. The live order is
            # placed at the PILOT size, so its realised costs are read against
            # the registry's all-in at the pilot (`dial_rec.at_notional`); a
            # strategy with no live cost carries the declared absence, its
            # rows without a cost counted with their reasons, never zero.
            "fidelity_venue": _venue_fidelity(
                _live_costs_by_sid.get(sid, []),
                [w for s2, w in _live_cost_gaps if s2 == sid], dial_rec),
        }
        budget = _budget_for(s, cls, dial, framework, as_of=args.as_of,
                             deployment=dep if _in_force else None,
                             book_es=_book_es)
        if isinstance(budget, dict):
            budget["venue"] = VENUE_BY_CLASS.get(cls)    # CL-1183: the ladder's ES-used reads it next cycle
        if allin is None:
            status[sid] = {
                "state": "HOLDING_AT_T1",
                "why": ("cost at the DEPLOYED size is UNMEASURED ("
                        + str(dep.get("why", ""))[:160] + "): the forward "
                        "stage judges all-in at the deployed size and the "
                        "GBP 25 pilot cost never decides (addendum 665, "
                        "decision 3)"),
                "n_fills": len(fills_by_sid[sid]), "budget": budget,
                "cost": cost_report, "sesoi": sesoi}
            continue
        fills = restated_by_sid[sid]
        _pools, _keys = (pools_allin, key_allin) if _in_force else (pools, key_of)
        pool = _pools.get(_keys.get(sid))
        pooled = list(pool.values) if pool is not None else fills
        het = pool.heterogeneity if pool is not None else None
        _d_range = _d_ranges.get(_keys[sid][1] if sid in _keys else _venue)
        # F03 / CL-1171 (O4r): the family plan's rate over the paper span, as
        # INFORMATION for (b) (never a gate). The span runs from the strategy's
        # T1 admission (`verified_on`) to the judge day; a row without either
        # carries no plan.
        _b_plan = None
        try:
            import datetime as _bdt
            _b_from = str(s.get("verified_on") or "")[:10]
            if sesoi.get("N") and _b_from:
                _b_plan = {"N_rt_per_yr": float(sesoi["N"]),
                           "years": max((_bdt.date.fromisoformat(str(args.as_of)[:10])
                                         - _bdt.date.fromisoformat(_b_from)).days, 1) / 365.25,
                           "source": f"sesoi.N ({sesoi.get('profile_source', '')}) "
                                     f"from verified_on {_b_from}"}
        except (TypeError, ValueError):
            _b_plan = None
        gate = t2_promotion_gate(
            parity_streak_unbroken=_parity_streak_unbroken(sid),
            paper_trade_count=len(fills),
            # F03 / CL-1171 (O4r, addendum 1863): no range is passed; (b) reads
            # NOT CHECKED and carries the family plan's departure as information
            trade_count_plan=_b_plan,
            paper_shortfall_mean_bps=(sum(fills) / len(fills)
                                      if fills else None),
            cost_dial_bps=allin,
            pooled_shortfalls_bps=pooled,
            # Item 12 (line 14): the strategy's OWN fills, so condition
            # (c) is containment with the anytime-valid width; the record
            # (both widths, the point test beside) lands on `pool.own`.
            own_shortfalls_bps=fills,
            # CL-225 (2026-10-14): the record's two-sided fidelity reading,
            # never (c)'s verdict. These fills are the twin's telemetry rows
            # (`_paper_fills_bps`), so the source is paper; the flat split is
            # the deployed size's, and absent on a pre-framework day, whose
            # rate dial carries no flat term to separate.
            own_flat_round_trip_bps=((dep.get("dial_at_deployed") or {}).get(
                "flat_round_trip_bps") if _in_force else None),
            own_sample_source="paper",
            # (e) `G26 CP-FX-VENUE`, Hussain 2026-10-01: a RESEARCH-ONLY
            # instrument may never be promoted to live. CHFSGD and MXNZAR have
            # no IBKR contract in any ordering and a synthetic would cost ~USD
            # 16,000 a trade against a GBP 1,000 ceiling. Paper is unaffected -
            # the strategies keep running and keep producing evidence.
            live_route_absent_reason=live_route_absent_reason(
                str(s.get("instrument") or "")),
            # (f) R-CL517-2: a verdict priced on the declared delay bound
            # waits on the venue's MEASURED delay before T2
            measured_delay_absent_reason=_delay_wait_reason(sid),
            # (g) CL-815, addendum 665: the declared-horizon rule at bar
            # sizes of an hour or less, read from the delay record's verdict
            horizon_wait_reason=_horizon_wait_reason(sid),
            # (h) CL-814, addendum 665 proposal 1: every instrument the
            # strategy trades carries a dated measured spread, or it waits
            measured_spread_absent_reason=_spread_wait_reason(
                _members_of(s), measured=_spreads),
            # (i) CL-814, R-CL814-1: a legacy pass re-checked at its first
            # tradable price, or it waits on finer data
            first_tradable_wait_reason=_cr.wait_reason(
                _cr_passes.get(sid), _cr_rows, owed=_cr_owed.get(sid)),
            # (d) on the venue's declared range (R-CL1086-2); None only where no strategy on
            # the venue carries an all-in dial, and then (d) keeps the plug-in stop
            shortfall_range_bps=_d_range)
        pool_report = {
            "pool_key": list(_keys[sid]) if sid in _keys else None,
            "cost_basis": (("ALL-IN at the deployed size, each fill restated "
                            "(addendum 665, decision 3)") if _in_force else
                           "PRE-FRAMEWORK: the rate dial at the pilot"),
            "pooled_n": len(pooled),
            # F277 / CL-1086 (R-CL1086-2): the range (d) read and the width it stopped on
            "d_range_bps": list(_d_range) if _d_range is not None else None,
            "d_stop_basis": gate.d_stop_basis,
            "pool_members": dict(pool.members) if pool is not None else {},
            "heterogeneity": (
                {"computable": het.computable, "members_used": het.members_used,
                 "q": het.q, "df": het.df, "i2": het.i2,
                 "tau2_bps2": het.tau2_bps2, "exceeds_95": het.exceeds_95,
                 "note": het.note} if het is not None else None),
            "own": gate.containment,
            "pool_refused_reason": pool_refused.get(sid),
        }
        if not gate.passed:
            status[sid] = {"state": "HOLDING_AT_T1", "why": gate.reason,
                           "n_fills": len(fills), "budget": budget,
                           "pool": pool_report, "cost": cost_report,
                           "sesoi": sesoi, "b_trade_count": gate.b_trade_count}
            continue
        # F176 / CL-1184 (R-CL1184-1, PROVISIONAL): a creation pass no weekly batch control
        # judged is REFUSED as creation evidence; it holds at T1 and stays in the paper book.
        _bc_hold = batch_control_hold(sid)
        if _bc_hold:
            status[sid] = {"state": "HOLDING_AT_T1", "why": _bc_hold,
                           "n_fills": len(fills), "budget": budget,
                           "pool": pool_report, "cost": cost_report,
                           "sesoi": sesoi, "batch_control": "PRE_CONTROL"}
            continue
        try:
            require_authority(SIGNOFF_CLASS.get(cls, cls))
        except LiveGateClosed as exc:
            status[sid] = {"state": "REFUSED", "why": str(exc)[:200],
                           "cost": cost_report}
            continue
        # F181 / CL-716 (RULED, addendum 1231): the order's notional is decided
        # through the G6-2 guard. T2 requests the pilot (G5, t2-envelope-v1);
        # anything above it is a scale increase and needs ARCH-06 section 43 G6-2
        # met. The bar loop sends `dry_order`'s notional, so it is covered too.
        try:
            notional_gbp = order_notional_gbp(
                requested_gbp=envelope["pilot_notional_gbp"],
                pilot_notional_gbp=envelope["pilot_notional_gbp"],
                evidence=budget.get("evidence") if isinstance(budget, dict) else None)
        except LiveGateClosed as exc:
            status[sid] = {"state": "REFUSED", "why": str(exc)[:200],
                           "pool": pool_report, "cost": cost_report}
            continue
        order = {"strategy_id": sid, "instrument": legs_of(s)[0],
                 "notional_gbp": notional_gbp,
                 "label": "IMPACT-FREE pilot (envelope v1)"}
        if args.live and (s.get("interval") or "1d") != "1d":
            # F153 / CL-521 (RULED, note under addendum 1065) and R-CL521-1 (vi):
            # a SUB-DAY strategy's orders are the bar loop's order module's
            # (`adaptive_apex/runtime/bar_orders.py`, IOC with a 10 s deadline,
            # sent at its bar close plus its broker feed's measured lag). T2's
            # hourly --live is retired for them; daily strategies are unchanged
            # (R-CL629-1). An order T2 sent before this still resolves above.
            status[sid] = {"state": "REFUSED",
                           "why": "sub-day orders are the bar loop's order module "
                                  "(R-CL521-1 (vi), CL-521 ruled; "
                                  "adaptive_apex/runtime/bar_orders.py)",
                           "pool": pool_report, "cost": cost_report}
        elif args.live:
            status[sid] = _live_order(legs_of(s)[0], cls,
                                      notional_gbp,
                                      sid, args.as_of,
                                      stop_bps=s.get("stop_bps"))   # F28 / CL-1085, F1
            status[sid]["pool"] = pool_report
            status[sid]["cost"] = cost_report
        else:
            status[sid] = {"state": "READY_AWAITING_LIVE_FLAG",
                           "dry_order": order, "pool": pool_report,
                           "cost": cost_report,
                           "note": "transport wired (live_factory -> "
                                   "submit_order); --live is the "
                                   "operator's act, never the loop's"}
    for sid, st in status.items():
        if sid in deployed_by_sid:
            st.setdefault("deployment", deployed_by_sid[sid])
        if sid in sesoi_by_sid:
            st.setdefault("sesoi", sesoi_by_sid[sid])
    # ~~write_text(json.dumps(...))~~ in place — R-F97-3, RULED by Hussain (ledger addendum
    # 816): temp-then-replace, so a restart's tree-kill leaves the old store or the new
    # one, never a torn one. The sorted round-trip keeps the bytes identical.
    from adaptive_apex.runtime.durable_replace import write_json as _write_json
    _write_json(str(OUT), json.loads(json.dumps({"as_of": args.as_of, "status": status,
                               "framework": {"venues": deployment["venues"],
                                             "book": book,
                                             # F101 / CL-1183: this cycle's book ES budget, read by the
                                             # next cycle's ladder (ES used)
                                             "book_es": {"fraction": _book_es[0],
                                                         "basis": _book_es[1]}},
                               "exchange_rates": exchange_rates,
                               "gbp_usd": _gbp_usd_rec,    # F68 / CL-1185
                               "live_rows_without_shortfall": _live_without,
                               "twin_shortfall": _twin_shortfall,   # F01 / CL-1294 (T-R2)
                               "live_settlement": _settlement,
                               # F305 / CL-1314: incumbent vs challenger, same days, fixed horizon
                               "champion_challenger": _champion_challenger(
                                   strategies, status, _live_rows,
                                   list(_jsonl_rows(T1_STATE)) if T1_STATE.exists() else []),
                               # F135 / CL-536: what the client-id lookups found
                               "unknown_order_resolution": _resolution},
                              sort_keys=True)), indent=2)
    # F357 / CL-1502: the books' equity, DATED and appended (testing/venue_equity_record), so S1-6 can price a
    # past window at its own capital; the status above is overwritten each run. After the run's own write and
    # fail-open (amos-assistant, 2026-12-24): a failed append costs the record one day, never the run.
    from adaptive_apex.testing.venue_equity_record import record_book_guarded
    _n_eq, _eq_why = record_book_guarded(str(REPO), args.as_of, book,
                                         path=str(OUT.parent / "venue_equity.jsonl"))
    if _eq_why:
        print(_eq_why)
    for sid, st in status.items():
        print(f"{sid:<14} {st['state']}: {st.get('why', st.get('dry_order'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

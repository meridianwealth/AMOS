"""F72 / CL-992: a live fill reaches the execution record E2-4 reads, with the
quote its order was placed against, and the quote survives a restart.

Plants are RED on HEAD 62034ac0 (the bot took no record path, journaled no
quote, and snapshotted orders without their quote); each twin walks the same
path with a healthy input.
"""
from __future__ import annotations

import datetime as dt
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.runtime import execution_record as er  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime.live_order_state import LiveOrder  # noqa: E402

T0 = 1_788_000_000.0                       # 2026-08-29T10:40:00Z
DAY = dt.datetime.fromtimestamp(T0, dt.timezone.utc).date().isoformat()


def _bot(tmp_path, *, record=True, **kw):
    import mc_f23_testing_engine as f23
    clock = iter(T0 + x for x in range(1_000_000))
    tick = lambda: next(clock)             # noqa: E731
    log = oel.OrderEventLog(str(tmp_path / "events.jsonl"), clock=tick)
    if record:
        kw["execution_record"] = tmp_path / "execution_quotes.jsonl"
    bot = f23._bot(f23.KrakenVenue(), event_log=log, clock=tick, **kw)
    return bot, tmp_path / "events.jsonl", tmp_path / "execution_quotes.jsonl"


def _order(order_id="V1", *, quote=True):
    return LiveOrder(order_id=order_id, symbol="BTC-USD", venue="kraken", side="BUY",
                     quantity=0.001, status="FILLED", submitted_ts="2026-08-29T10:39:58Z",
                     avg_fill_price=100.05, filled_quantity=0.001, fill_ts="2026-08-29T10:40:01Z",
                     quote_bid=99.9 if quote else None, quote_ask=100.1 if quote else None,
                     quote_ts="2026-08-29T10:39:58Z" if quote else None)


STATUS = {"status": "FILLED", "close_time": T0 + 1.0, "symbol": "BTC-USD"}


# ------------------------------------------------------------ the record write

def test_plant_a_live_fill_is_appended_to_the_execution_record_with_its_quote(tmp_path):
    """RED on HEAD: the bot measured the fill against its quote in memory only;
    nothing appended it to the store E2-4 reads."""
    bot, _j, rec = _bot(tmp_path)
    bot.order_book.upsert(_order())
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    rows = er.read_rows(rec)
    assert len(rows) == 1, rows
    r = rows[0]
    assert r["source"] == "live" and r["order_id"] == "V1" and r["side"] == "BUY"
    assert r["quote"] == {"bid": 99.9, "ask": 100.1, "ts": "2026-08-29T10:39:58Z"}
    assert r["price"] == 100.05 and r["quantity"] == 0.001
    assert r["recorded_on"] == DAY
    assert r["contemporaneous"] is False      # quote at decision, fill a second later
    ex = [e for e, _src in er.read_executions(rec) if e.order_id == "V1"]
    assert len(ex) == 1 and ex[0].measurable


def test_twin_no_record_path_writes_no_store(tmp_path):
    """Same path, the record unwired (a test, a harness): nothing is written,
    as with the order journal (CL-70)."""
    bot, _j, rec = _bot(tmp_path, record=False)
    bot.order_book.upsert(_order())
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    assert not rec.exists()


def test_twin_a_fill_without_a_quote_is_recorded_unmeasurable_not_clean(tmp_path):
    bot, _j, rec = _bot(tmp_path)
    bot.order_book.upsert(_order(quote=False))
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    rows = er.read_rows(rec)
    assert len(rows) == 1 and rows[0]["quote"] is None
    ex = [e for e, _src in er.read_executions(rec) if e.order_id == "V1"]
    assert not ex[0].measurable


def test_twin_an_unfilled_end_writes_no_execution(tmp_path):
    bot, _j, rec = _bot(tmp_path)
    bot.order_book.upsert(_order())
    bot._journal_fill("V1", "ENTRY", {"status": "CANCELLED"}, 0.0, None)
    assert er.read_rows(rec) == []


def test_twin_the_same_fill_twice_is_recorded_once(tmp_path):
    bot, _j, rec = _bot(tmp_path)
    bot.order_book.upsert(_order())
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    bot._fills_journaled.clear()           # a second reading of the same fill
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    assert len(er.read_rows(rec)) == 1


# ------------------------------------------------------------ the journal row

def test_plant_the_fill_journal_row_carries_the_quote(tmp_path):
    """RED on HEAD: the FILL row carried price and quantity and no quote, so the
    journal alone could never be measured as an effective spread."""
    bot, journal, _rec = _bot(tmp_path)
    bot.order_book.upsert(_order())
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    row = next(r for r in oel.read(str(journal)).rows if r["kind"] == "FILL")
    assert row["quote_bid"] == 99.9 and row["quote_ask"] == 100.1
    assert row["quote_ts"] == "2026-08-29T10:39:58Z"


def test_twin_the_fill_journal_row_without_a_quote_says_none(tmp_path):
    bot, journal, _rec = _bot(tmp_path)
    bot.order_book.upsert(_order(quote=False))
    bot._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    row = next(r for r in oel.read(str(journal)).rows if r["kind"] == "FILL")
    assert row["quote_bid"] is None and row["quote_ask"] is None


# ---------------------------------------------------------------- the restart

def test_plant_a_restart_between_submit_and_fill_keeps_the_quote(tmp_path):
    """RED on HEAD: `_snapshot_orders` dropped quote_bid/ask/ts, so an order
    restored after a restart was a dict with no quote and its fill was
    recorded unmeasurable."""
    bot, _j, rec = _bot(tmp_path)
    bot.order_book.upsert(_order())
    snap = bot._snapshot_orders()
    assert snap["V1"]["quote_bid"] == 99.9 and snap["V1"]["quote_ask"] == 100.1
    bot2, _j2, rec2 = _bot(tmp_path / "after")
    bot2._restore_orders(snap)
    bot2._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    rows = er.read_rows(rec2)
    assert len(rows) == 1 and rows[0]["quote"] is not None, rows


def test_twin_a_restored_order_with_no_quote_is_recorded_unmeasurable(tmp_path):
    bot, _j, _rec = _bot(tmp_path)
    bot.order_book.upsert(_order(quote=False))
    snap = bot._snapshot_orders()
    bot2, _j2, rec2 = _bot(tmp_path / "after")
    bot2._restore_orders(snap)
    bot2._journal_fill("V1", "ENTRY", STATUS, 0.001, 100.05)
    rows = er.read_rows(rec2)
    assert len(rows) == 1 and rows[0]["quote"] is None


# ----------------------------------------------------------------- the wiring

def test_the_live_loop_wires_the_record_under_the_money_path_root():
    """The runner passes the record, as it passes the journal (CL-70): a bot
    built by `run_live_loop._run` writes the live store, nothing else does."""
    src = open(os.path.join(REPO, "adaptive_apex", "run_live_loop.py"), encoding="utf-8").read()
    assert "execution_record=execution_record.default_path(mp.root)" in src

"""CL-785 (register row D10, HC-DQ-DECISION-KEY): a runtime decision record
carries a key and its DATA time, a count over records without one is refused,
and the old id-less rows are declared unkeyable by name.

Plants (RED on the code before the build) and their green twins. The research
is `research/R-CL785-decision-key.md`.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.runtime import trade_recorder as TR
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder

from tests.test_paper_bot_scenarios import StubTradePipeline, build_instrument

EVENT = {
    "ts": "2026-04-19T08:00:00Z", "symbol": "BTC-USD", "venue": "kraken",
    "fees_bps": 10.0, "close_d": 105.0, "close_4h": 105.0, "spread_bps": 4.0,
    "slippage_bps": 2.0,
}

UNKEYED = {"symbol": "BTC-USD", "venue": "kraken", "status": "PROCESSED",
           "stage": "COMPLETE", "decision": {"action": "NO_TRADE"}, "intent": None}


def _rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def _keyed(ts, symbol="BTC-USD"):
    return {"decision_id": f"{symbol}@{ts}", "ts_origin": ts, "symbol": symbol,
            "venue": "kraken", "status": "PROCESSED", "stage": "COMPLETE"}


# --- the writer ------------------------------------------------------------

def test_plant_paper_decision_row_carries_its_key_and_data_time(tmp_path):
    """PLANT: the paper path wrote symbol, venue, status ... and no key."""
    bot = PaperBot(pipeline=StubTradePipeline(), quantity=1.0,
                   recorder=TradeRecorder(output_dir=str(tmp_path)))
    bot.on_market_event(build_instrument(), dict(EVENT))
    rows = _rows(tmp_path / "decisions.jsonl")
    assert len(rows) == 1
    assert rows[0]["decision_id"] == "BTC-USD@2026-04-19T08:00:00Z"
    assert rows[0]["ts_origin"] == "2026-04-19T08:00:00Z"
    assert rows[0]["v"] == TR.DECISION_SCHEMA_VERSION


def test_plant_recorder_refuses_a_decision_with_no_data_time(tmp_path):
    """PLANT: record_decision appended any payload, key or not."""
    rec = TradeRecorder(output_dir=str(tmp_path))
    with pytest.raises(TR.DecisionKeyAbsent):
        rec.record_decision(dict(UNKEYED))
    assert not (tmp_path / "decisions.jsonl").exists()


def test_recorder_derives_the_key_from_symbol_and_data_time(tmp_path):
    """The key is the estate's one convention, `pipeline._open_decision`'s
    symbol@ts, derived from the row's own fields, never the wall clock."""
    rec = TradeRecorder(output_dir=str(tmp_path))
    rec.record_decision({"symbol": "ETH-USD", "ts_origin": "2026-05-01T00:00:00Z"})
    (row,) = _rows(tmp_path / "decisions.jsonl")
    assert row["decision_id"] == "ETH-USD@2026-05-01T00:00:00Z"


def test_recorder_refuses_a_key_that_disagrees_with_its_own_fields(tmp_path):
    rec = TradeRecorder(output_dir=str(tmp_path))
    with pytest.raises(TR.DecisionKeyAbsent):
        rec.record_decision({"symbol": "ETH-USD", "ts_origin": "2026-05-01T00:00:00Z",
                             "decision_id": "BTC-USD@2026-05-01T00:00:00Z"})


def test_twin_a_keyed_payload_is_written_whole(tmp_path):
    """GREEN TWIN: the live bot's keyed payload (CL-70) goes through unchanged."""
    rec = TradeRecorder(output_dir=str(tmp_path))
    rec.record_decision(_keyed("2026-04-19T08:00:00Z"))
    (row,) = _rows(tmp_path / "decisions.jsonl")
    assert row["decision_id"] == "BTC-USD@2026-04-19T08:00:00Z"
    assert row["v"] == TR.DECISION_SCHEMA_VERSION


# --- the reader --------------------------------------------------------------

def _write(path, rows, raw_tail=""):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
        f.write(raw_tail)


def test_plant_a_count_over_an_unkeyed_row_is_refused(tmp_path):
    """PLANT: nothing refused a count; the D10 row asks that it be refused."""
    p = tmp_path / "decisions.jsonl"
    _write(p, [_keyed("2026-04-19T08:00:00Z"), dict(UNKEYED)])
    with pytest.raises(TR.DecisionKeyAbsent) as e:
        TR.count_decisions(p)
    assert "1 of 2" in str(e.value)


def test_twin_a_keyed_store_counts_distinct_decisions(tmp_path):
    """GREEN TWIN: same path, every row keyed; a duplicate key counts once
    and is reported."""
    p = tmp_path / "decisions.jsonl"
    _write(p, [_keyed("2026-04-19T08:00:00Z"), _keyed("2026-04-20T08:00:00Z"),
               _keyed("2026-04-19T08:00:00Z")])
    assert TR.count_decisions(p) == 2
    read = TR.read_decisions(p)
    assert read.duplicates == 1 and read.unkeyed == 0 and read.unreadable == 0


def test_declared_prefix_is_reported_not_counted_and_new_rows_count(tmp_path, monkeypatch):
    """The old id-less rows are DECLARED by name and boundary; rows appended
    after the boundary are read and counted, and are held to the key."""
    p = tmp_path / "artifacts" / "live" / "decisions.jsonl"
    p.parent.mkdir(parents=True)
    _write(p, [dict(UNKEYED), dict(UNKEYED)])
    boundary = p.stat().st_size
    monkeypatch.setitem(TR.UNKEYABLE_DECLARED, "artifacts/live/decisions.jsonl",
                        TR.Unkeyable(rows=2, bytes=boundary, measured_on="2026-12-02",
                                     why="test"))
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(_keyed("2026-12-03T00:00:00Z")) + "\n")
    read = TR.read_decisions(p)
    assert read.declared_unkeyable == 2 and read.unkeyed == 0
    assert TR.count_decisions(p) == 1
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(UNKEYED)) + "\n")
    with pytest.raises(TR.DecisionKeyAbsent):
        TR.count_decisions(p)


def test_a_declared_store_that_shrank_is_refused(tmp_path, monkeypatch):
    """A declaration names rows that must still be there: a store now shorter
    than its declared boundary was rewritten, which S6 forbids."""
    p = tmp_path / "artifacts" / "paper" / "decisions.jsonl"
    p.parent.mkdir(parents=True)
    _write(p, [dict(UNKEYED)])
    monkeypatch.setitem(TR.UNKEYABLE_DECLARED, "artifacts/paper/decisions.jsonl",
                        TR.Unkeyable(rows=5, bytes=10_000, measured_on="2026-12-02", why="test"))
    with pytest.raises(TR.DecisionKeyAbsent):
        TR.read_decisions(p)


def test_an_unreadable_line_is_counted_apart(tmp_path):
    p = tmp_path / "decisions.jsonl"
    _write(p, [_keyed("2026-04-19T08:00:00Z")], raw_tail='{"symbol": "BTC-\n')
    read = TR.read_decisions(p)
    assert read.unreadable == 1
    with pytest.raises(TR.DecisionKeyAbsent):
        TR.count_decisions(p)


def test_the_three_stores_are_declared_as_measured():
    """The declaration is the measurement of 2026-12-02 on the live tree, by
    name: rows and bytes, never re-derived at read time."""
    d = TR.UNKEYABLE_DECLARED
    assert d["artifacts/live/decisions.jsonl"].rows == 12_513
    assert d["artifacts/live/decisions.jsonl"].bytes == 11_704_868
    assert d["artifacts/paper/decisions.jsonl"].rows == 129
    assert d["artifacts/paper/decisions.jsonl"].bytes == 131_145
    assert d["artifacts/paper_test/decisions.jsonl"].rows == 1_529_463
    assert d["artifacts/paper_test/decisions.jsonl"].bytes == 4_405_447_413

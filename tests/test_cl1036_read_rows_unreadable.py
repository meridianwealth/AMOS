"""F72 / CL-1036: `execution_record.read_rows` says UNREADABLE, never [], for a store it cannot read.

The defect (vault `05-build/open-items.md` CL-1036, logged under addendum 1524): `read_rows` returned `[]`
for any path that is not a regular file, so a store that EXISTS and cannot be read (a directory at the
store path) read as an empty store. Its own docstring promised "[] when the store is absent". E2-4 then
scored the two historical legs only, and the live bot's journal reported the next layer's error instead.

RED plants fail on the HEAD before the fix; the GREEN twins walk the same path with a healthy store.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.runtime import execution_record as ER
from adaptive_apex.runtime.execution_quality import Execution, Quote


def _ex(i: int = 1, quoted: bool = True) -> Execution:
    q = Quote(bid=100.0, ask=100.2, ts="2026-12-04T10:00:00Z") if quoted else None
    return Execution(order_id=f"K-{i}", symbol="BTC-USD", venue="kraken", side="BUY", price=100.15,
                     quantity=0.01, ts="2026-12-04T10:00:00Z", quote=q, contemporaneous=quoted)


def _store(tmp_path):
    return tmp_path / "data" / "forward" / "execution_quotes.jsonl"


# ---- RED plants: an existing store that cannot be read ----

def test_plant_a_directory_at_the_store_path_reads_unreadable_not_empty(tmp_path):
    p = _store(tmp_path)
    p.mkdir(parents=True)
    with pytest.raises(ER.ExecutionRecordUnreadable):
        ER.read_rows(p)


def test_plant_read_executions_does_not_fall_back_to_history_on_an_unreadable_store(tmp_path):
    p = _store(tmp_path)
    p.mkdir(parents=True)
    with pytest.raises(ER.ExecutionRecordUnreadable):
        ER.read_executions(p)


def test_plant_undecodable_bytes_read_unreadable(tmp_path):
    p = _store(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_bytes(b"\xff\xfe\x00not utf-8\n")
    with pytest.raises(ER.ExecutionRecordUnreadable):
        ER.read_rows(p)


def test_plant_append_on_an_unreadable_store_refuses_before_writing(tmp_path):
    p = _store(tmp_path)
    p.mkdir(parents=True)
    with pytest.raises(ER.ExecutionRecordUnreadable):
        ER.append_executions(p, [_ex()], source="probe", recorded_on="2026-12-04")
    assert list(p.iterdir()) == []


# ---- GREEN twins: the same calls on a healthy store ----

def test_twin_an_absent_store_still_reads_empty(tmp_path):
    p = _store(tmp_path)
    assert ER.read_rows(p) == []
    assert [s for _, s in ER.read_executions(p)] == [ER.HISTORICAL_SOURCE] * len(ER.HISTORICAL)


def test_twin_a_readable_store_reads_its_rows(tmp_path):
    p = _store(tmp_path)
    assert ER.append_executions(p, [_ex(1), _ex(2)], source="probe", recorded_on="2026-12-04") == 2
    rows = ER.read_rows(p)
    assert [r["order_id"] for r in rows] == ["K-1", "K-2"]
    assert len(ER.read_executions(p)) == len(ER.HISTORICAL) + 2


def test_twin_a_malformed_line_still_raises_invalid(tmp_path):
    p = _store(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"venue": "kraken"}) + "\n[1, 2]\n", encoding="utf-8")
    with pytest.raises(ER.ExecutionRecordInvalid):
        ER.read_rows(p)


def test_plant_unreadable_is_an_invalid_so_old_catchers_still_catch_it():
    assert issubclass(ER.ExecutionRecordUnreadable, ER.ExecutionRecordInvalid)


def test_the_occasion_reader_reads_a_directory_store_unreadable_through_read_rows(tmp_path):
    """The reader carried its own directory guard because `read_rows` could not say it (addendum 1524);
    the owner now says it, and the reader's UNREADABLE comes from the owner."""
    from adaptive_apex.governance import occasion_readers as OR
    p = _store(tmp_path)
    p.mkdir(parents=True)
    got = OR.read_execution_record(p)
    assert got.state == OR.UNREADABLE and got.count is None
    assert "ExecutionRecordUnreadable" in got.evidence

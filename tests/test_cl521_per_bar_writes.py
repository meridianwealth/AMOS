"""R-CL521-1 (viii), per-bar writes: T1 appends a row only when it says something
new, and no reader of the forward record can tell. The gate is
`scripts/mc_cl521_per_bar_writes.py`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.testing import forward_exposure as fe
from adaptive_apex.testing import per_bar_writes as pbw
from adaptive_apex.testing import t1_paper as tp
from adaptive_apex.testing import telemetry_store as ts

REPO = Path(__file__).resolve().parents[1]
SERIES = [(f"2026-01-{i:02d}", 100.0 + i) for i in range(1, 29)]


def _rows(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def _step(st, tel, n, monkeypatch, signals=None):
    monkeypatch.setattr(tp, "_rule_signals", lambda f, p, s: signals or {d: 1 for d, _ in SERIES})
    return tp.step_paper(st, tel, strategy_id="S", family="planted", instrument="X", params={},
                         series=SERIES[:n], cost_side=0.001, start_after=SERIES[9][0])


def _period(tel, word, as_of, prior):
    return ts.write_period(tel, strategy_id="S", period_end="2026-01-20", stage="T1",
                           running_score={"not_applicable": "t"},
                           cusum_state={"not_applicable": "t"},
                           dials_vs_f28={"not_applicable": "t"}, capacity_signal="t",
                           exposure=fe.period_exposure([("S", word, "why")], as_of=as_of),
                           prior=prior)


def test_a_cycle_with_no_bar_appends_no_state_row_and_returns_the_same_step(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    first = _step(st, tel, 20, monkeypatch)
    n = len(_rows(st))
    again = _step(st, tel, 20, monkeypatch)
    assert len(_rows(st)) == n
    assert again["equity"] == first["equity"] and again["last_date"] == first["last_date"]
    assert again["bars_this_step"] == 0


def test_a_new_bar_always_writes(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch)
    n = len(_rows(st))
    _step(st, tel, 21, monkeypatch)
    assert len(_rows(st)) == n + 1 and _rows(st)[-1]["bars_this_step"] == 1


def test_a_word_change_with_no_bar_writes_so_a_stale_is_never_hidden(tmp_path):
    """prod-8a's warning, F132 and CL-545: a period goes WAITING to STALE with no bar."""
    tel = tmp_path / "t.jsonl"
    _period(tel, fe.WAITING, "2026-01-21", None)
    _period(tel, fe.WAITING, "2026-01-21", pbw.last_written(tel)[(pbw.PERIOD, "S")])
    assert len(_rows(tel)) == 1
    _period(tel, fe.STALE, "2026-01-21", pbw.last_written(tel)[(pbw.PERIOD, "S")])
    rows = _rows(tel)
    assert len(rows) == 2 and fe.latest_exposure(rows, "S") == fe.STALE
    assert fe.one_per_period(rows)[0]["exposure"]["status"] == fe.STALE


def test_a_new_data_day_writes_one_row_so_the_store_still_moves_each_day(tmp_path):
    """The period's `exposure.as_of` is part of the row, which is the daily write the
    store-age monitors read. The cost is one row per strategy per day, deliberately."""
    tel = tmp_path / "t.jsonl"
    _period(tel, fe.WAITING, "2026-01-21", None)
    _period(tel, fe.WAITING, "2026-01-22", pbw.last_written(tel)[(pbw.PERIOD, "S")])
    assert len(_rows(tel)) == 2


def test_omitting_prior_always_writes_so_no_other_caller_changes(tmp_path):
    tel = tmp_path / "t.jsonl"
    _period(tel, fe.WAITING, "2026-01-21", None)
    _period(tel, fe.WAITING, "2026-01-21", None)
    assert len(_rows(tel)) == 2


def test_every_row_that_cannot_be_compared_is_written(tmp_path):
    row = {"strategy_id": "S", "x": 1}
    assert not pbw.repeats_last(None, row, pbw.PERIOD)
    assert not pbw.repeats_last("not a row", row, pbw.PERIOD)
    assert not pbw.repeats_last(row, {**row, "x": object()}, pbw.PERIOD)
    assert pbw.last_written(tmp_path / "absent.jsonl") == {}
    torn = tmp_path / "torn.jsonl"
    torn.write_text('{"shape": "period", "strategy_id": "S", "x"\n', encoding="utf-8")
    assert pbw.last_written(torn) == {}


def test_a_row_with_a_bar_trade_or_dropped_order_is_never_suppressed():
    base = {"strategy_id": "S", "equity": 1.0}
    for extra in ({"bars_this_step": 1}, {"trades_this_step": 1},
                  {"pending_expired": {"reason": "stale"}}):
        assert not pbw.repeats_last(base, {**base, **extra}, pbw.STATE)
    assert pbw.repeats_last(base, {**base, "bars_this_step": 0, "trades_this_step": 0,
                                   "bar_equity": []}, pbw.STATE)


def test_the_release_stamp_alone_does_not_write_a_row():
    a = {"strategy_id": "S", "equity": 1.0, "release": "r1"}
    assert pbw.repeats_last(a, {**a, "release": "r2"}, pbw.STATE)


def test_a_tuple_compares_as_the_list_the_store_hands_back():
    assert pbw.repeats_last({"strategy_id": "S", "p": [1, 2]},
                            {"strategy_id": "S", "p": (1, 2)}, pbw.STATE)


def test_one_word_reverts_it(tmp_path, monkeypatch):
    monkeypatch.setattr(pbw, "PER_BAR_WRITES", pbw.EVERY_CYCLE)
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch)
    n = len(_rows(st))
    _step(st, tel, 20, monkeypatch)
    assert len(_rows(st)) == n + 1


def test_last_written_keeps_the_last_row_per_shape_and_strategy(tmp_path):
    p = tmp_path / "t.jsonl"
    rows = [{"shape": "period", "strategy_id": "S", "n": 1},
            {"shape": "bucket_fields", "strategy_id": "S", "n": 2},
            {"shape": "period", "strategy_id": "S", "n": 3}]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    got = pbw.last_written(p)
    assert got[(pbw.PERIOD, "S")]["n"] == 3 and got[(pbw.BUCKET, "S")]["n"] == 2


@pytest.mark.parametrize("needle", [
    "written = pbw.last_written(TELEMETRY)",
    "prior=written.get((pbw.PERIOD, sid))",
    "pbw.repeats_last(written.get((pbw.BUCKET, key)), bucket_row, pbw.BUCKET)"])
def test_the_runner_wires_all_three_shapes(needle):
    """A statement about the runner's source, because `main` needs a registry and the
    vendor cache. It proves the wire exists, not what a real cycle wrote."""
    assert needle in (REPO / "scripts" / "t1_paper_run.py").read_text(encoding="utf-8")

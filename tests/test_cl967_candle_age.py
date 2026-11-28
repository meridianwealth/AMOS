"""F14 / CL-967: the FX candle reader tells its caller the store's age.

Nothing schedules `scripts/build_fx_candles.py`, and on 2026-11-20 the 8 stored
pairs ended 2026-10-16 while `fx_candle.read` said nothing about it. `read` keeps
returning a list, so no caller changes, and the list now carries `newest` (the
store's newest COMPLETE candle day) and `source` (the file read).

PLANT: a store whose newest complete candle is 2026-10-16 must say so. TWIN: an
empty store says None, and the candles themselves are unchanged.
"""

from adaptive_apex.series import fx_candle as FC


def _store(tmp_path, monkeypatch, rows):
    monkeypatch.setattr(FC, "_read_cached_rows", None, raising=False)
    from adaptive_apex.data_vendors import market_data as md

    def fake_read(path, parse):
        return parse(rows)
    monkeypatch.setattr(md, "_read_cached", fake_read)
    p = FC.path_for("EURUSD.FOREX", tmp_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x\n", encoding="utf-8")
    return p


def _row(day, state):
    return {"date": day, "open": "1.1", "high": "1.2", "low": "1.0", "close": "1.15",
            "minutes": "1440", "expected": "1440", "coverage": "1.0", "max_gap_min": "1",
            "first": "", "last": "", "state": state, "reasons": ""}


def _complete_state():
    return next(s for s in ("COMPLETE", "complete", "OK") if FC.Candle(
        "2026-01-01", None, None, None, None, 0, 0, 0.0, 0, None, None, s, (), {}).complete)


def test_plant_the_reader_says_how_far_the_store_reaches(tmp_path, monkeypatch):
    ok = _complete_state()
    p = _store(tmp_path, monkeypatch, [_row("2026-10-15", ok), _row("2026-10-16", ok),
                                       _row("2026-10-19", "HOLE")])
    got = FC.read("EURUSD.FOREX", tmp_path)
    assert got.newest == "2026-10-16"               # the newest COMPLETE day, not the hole
    assert got.source == str(p)
    assert [c.date for c in got] == ["2026-10-15", "2026-10-16"]
    assert isinstance(got, list)


def test_twin_an_empty_store_says_none(tmp_path):
    got = FC.read("NOPE.FOREX", tmp_path)
    assert got == [] and got.newest is None and got.source

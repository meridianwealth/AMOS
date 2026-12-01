"""F14 / CL-327: the estate's own FX daily candle (`adaptive_apex/series/
fx_candle.py`) — the builder, its hole rules, the splice refusal, and the
own store nothing else reads."""

from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib

import pytest

from adaptive_apex.series import fx_candle as FC
from adaptive_apex.series import fx_day as FD

OBS = "2026-12-01T00:00:00+00:00"
DAY = dt.date(2026, 7, 1)          # a Wednesday, New York on daylight time


def _bounds(d=DAY):
    s, e = FD.bounds_utc(d)
    return int(s.timestamp()), int(e.timestamp())


def _rows(d=DAY, drop=lambda i: False, base=1.0):
    s0, _ = _bounds(d)
    return [{"timestamp": s0 + 60 * i, "open": base + i * 1e-6,
             "high": base + i * 1e-6 + 2e-6, "low": base + i * 1e-6 - 2e-6,
             "close": base + i * 1e-6 + 1e-6}
            for i in range(1440) if not drop(i)]


def _one(rows, d=DAY):
    out = FC.build_candles(rows, observed_at=OBS, window=_bounds(d))
    assert len(out) == 1
    return out[0]


def test_a_whole_day_is_one_complete_candle_with_its_ohlc():
    c = _one(_rows())
    assert c.state == FC.COMPLETE and c.reasons == ()
    assert (c.minutes, c.expected, c.coverage, c.max_gap_min) == (1440, 1440, 1.0, 0)
    assert c.open == 1.0
    assert c.close == pytest.approx(1.0 + 1439e-6 + 1e-6)
    assert c.high == pytest.approx(1.0 + 1439e-6 + 2e-6)
    assert c.low == pytest.approx(1.0 - 2e-6)
    assert (c.first, c.last) == ("2026-06-30T21:00Z", "2026-07-01T20:59Z")


@pytest.mark.parametrize("drop,reason", [
    (lambda i: 300 <= i < 540, FC.R_GAP),          # a 4-hour hole
    (lambda i: i % 3 != 0, FC.R_COVERAGE),         # a third of the day
    (lambda i: i < 90, FC.R_HEAD),                 # opens 90 minutes late
    (lambda i: i >= 1350, FC.R_TAIL),              # a close 90 minutes stale
])
def test_each_hole_rule_labels_the_day_and_never_publishes_it_complete(drop, reason):
    c = _one(_rows(drop=drop))
    assert c.state == FC.HOLE and reason in c.reasons


def test_a_short_gap_is_not_a_hole():
    assert _one(_rows(drop=lambda i: 300 <= i < 470)).complete     # 170 minutes


def test_the_hole_plant_publishes_a_gapped_day_and_its_twin_does_not(monkeypatch):
    gapped = _rows(drop=lambda i: 300 <= i < 540)
    assert not _one(gapped).complete
    monkeypatch.setattr(FC, "HOLE_RULE_PLANT", True)
    assert _one(gapped).complete                                   # RED


def test_a_conflicting_second_feed_makes_the_day_a_hole_and_the_plant_absorbs_it(monkeypatch):
    rows = _rows()
    s0, _ = _bounds()
    rows.append({"timestamp": s0 + 3600, "open": 2.0, "high": 2.0, "low": 2.0, "close": 2.0})
    c = _one(rows)
    assert c.state == FC.HOLE and FC.R_SPLICE in c.reasons
    rows.append(dict(rows[5]))                       # an identical duplicate is harmless
    monkeypatch.setattr(FC, "SPLICE_PLANT", True)
    assert _one(rows).complete and _one(rows).high == 2.0          # RED


def test_rows_declared_as_another_feed_are_refused():
    with pytest.raises(FC.FeedRefused):
        FC.build_candles(_rows(), observed_at=OBS, interval="1h")


def test_a_day_not_wholly_inside_the_window_or_not_closed_is_no_candle():
    s0, s1 = _bounds()
    assert FC.build_candles(_rows(), observed_at=OBS, window=(s0 + 60, s1)) == []
    assert FC.build_candles(_rows(), observed_at="2026-07-01T20:00:00+00:00",
                            window=(s0, s1)) == []


def test_an_empty_day_inside_the_window_is_a_hole_not_a_silence():
    s0, s1 = _bounds()
    c = FC.build_candles([], observed_at=OBS, window=(s0, s1))
    assert [x.reasons for x in c] == [(FC.R_EMPTY,)]


def test_weekend_minutes_make_no_candle():
    sat = int(dt.datetime(2026, 7, 4, 12, tzinfo=dt.timezone.utc).timestamp())
    rows = [{"timestamp": sat + 60 * i, "open": 1, "high": 1, "low": 1, "close": 1}
            for i in range(600)]
    assert FC.build_candles(rows, observed_at=OBS) == []


def test_the_comparison_closes_are_read_at_their_own_clocks():
    rows = _rows() + _rows(dt.date(2026, 7, 2), base=2.0)
    s0, _ = _bounds()
    _, e2 = _bounds(dt.date(2026, 7, 2))
    cs = FC.build_candles(rows, observed_at=OBS, window=(s0, e2))
    first = cs[0]
    # 16:00 NY = 20:00 UTC: minute index 1380 - 60 - 1 = 1379 of day 1
    assert first.clocks["NY1600"] == pytest.approx(1.0 + 1379e-6 + 1e-6)
    # 00:00 UTC at the end of July 1 = 03:00 into July 2's day (21:00 UTC start)
    assert first.clocks["UTC0000"] == pytest.approx(2.0 + 179e-6 + 1e-6)
    assert "UTC0000" not in cs[1].clocks             # its window never saw it


def test_merge_keeps_a_comparison_close_and_replaces_a_refilled_hole():
    old = _one(_rows(drop=lambda i: i >= 1350))
    old.clocks = {"UTC0000": 9.0}
    new = _one(_rows())
    merged = FC.merge([old], [new])
    assert merged[0].complete and merged[0].clocks["UTC0000"] == 9.0


def test_the_store_round_trips_holes_and_clocks_and_reads_complete_by_default(tmp_path):
    good = _one(_rows())
    good.clocks = {"NY1600": 1.1, "UTC0000": 1.2}
    hole = _one(_rows(dt.date(2026, 7, 2), drop=lambda i: i % 3 != 0), dt.date(2026, 7, 2))
    p = FC.publish("CHFZAR.FOREX", [good, hole], observed_at=OBS,
                   fetched_on="2026-12-01", cache=tmp_path)
    assert p == tmp_path / "fx_candles" / "CHFZAR_FOREX_daily.csv"
    side = FC.read_sidecar("CHFZAR.FOREX", tmp_path)
    assert side["convention"] == "FX-NY1700" and side["source_interval"] == "1m"
    assert side["complete"] == 1 and side["holes"] == 1
    assert side["holes_by_reason"] == {"coverage": 1}
    assert "read by no loop" in side["role"]
    back = FC.read("CHFZAR.FOREX", tmp_path)
    assert [c.date for c in back] == ["2026-07-01"] and back[0].clocks == good.clocks
    assert back[0].close == good.close
    allc = FC.read("CHFZAR.FOREX", tmp_path, include_holes=True)
    assert [c.state for c in allc] == [FC.COMPLETE, FC.HOLE]
    assert allc[1].reasons == (FC.R_COVERAGE,)


def test_labelled_closes_label_the_vendor_before_the_build_and_never_fill_a_hole(tmp_path):
    good = _one(_rows())
    hole = _one(_rows(dt.date(2026, 7, 2), drop=lambda i: i % 3 != 0), dt.date(2026, 7, 2))
    FC.publish("X.FOREX", [good, hole], observed_at=OBS, fetched_on="2026-12-01",
               cache=tmp_path)
    vendor = [("2026-06-27", 0.9), ("2026-06-29", 0.95), ("2026-06-30", 0.97),
              ("2026-07-01", 5.0), ("2026-07-02", 6.0)]
    out = FC.labelled_closes("X.FOREX", tmp_path, vendor_rows=vendor)
    assert out[0] == ("2026-06-29", 0.95, FC.VENDOR_LABEL)          # Saturday 06-27 dropped
    assert out[1] == ("2026-06-30", 0.97, FC.VENDOR_LABEL)
    assert out[2][0] == "2026-07-01" and out[2][2] == "FX-NY1700"
    assert [d for d, _, _ in out] == ["2026-06-29", "2026-06-30", "2026-07-01"]   # 07-02 stays a gap


def test_nothing_outside_the_build_reads_the_store():
    """By IMPORT, read from the tree: a module that imports the builder is a
    reader of the own store, and a reader needs a ruling (addendum 797)."""
    import ast
    repo = pathlib.Path(__file__).resolve().parents[1]
    allowed = {"adaptive_apex/series/fx_candle.py", "adaptive_apex/series/fx_drift.py",
               "adaptive_apex/series/fx_vendor_compare.py",
               "adaptive_apex/data_vendors/fx_minute_budget.py",
               "scripts/build_fx_candles.py", "scripts/mc_f14_fx_candle.py",
               # F03 / CL-962, K3R: the FX basket's calendar reads the own candle. Admitted
               # PROVISIONALLY on R-CL962-1 (Hussain's direction, ledger 0766b79b), not ruled;
               # if he rules no, this line and basket_lane.fx_member_series go together.
               "adaptive_apex/research/basket_lane.py"}
    hits = []
    for root in ("adaptive_apex", "scripts"):
        for p in (repo / root).rglob("*.py"):
            rel = p.relative_to(repo).as_posix()
            if rel in allowed or "__pycache__" in p.parts:
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
            except SyntaxError:
                continue
            for n in ast.walk(tree):
                names = []
                if isinstance(n, ast.Import):
                    names = [a.name for a in n.names]
                elif isinstance(n, ast.ImportFrom):
                    names = [f"{n.module}.{a.name}" for a in n.names]
                if any(x.endswith("series.fx_candle") or x.endswith("fx_candle.fx_candle")
                       or x.startswith("adaptive_apex.series.fx_candle") for x in names):
                    hits.append(rel)
    assert hits == [], "a reader of the own store needs a ruling (addendum 797)"


def _runner():
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "build_fx_candles.py"
    spec = importlib.util.spec_from_file_location("build_fx_candles", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_runner_builds_incrementally_within_its_budget_and_resumes(tmp_path):
    from adaptive_apex.data_vendors import fx_minute_budget as FB
    from adaptive_apex.data_vendors import market_data as md
    run = _runner()
    calls = []

    def fetch(symbol, w):
        calls.append(w)
        out = []
        for d in FD.trading_days(w.first, w.last):
            s0, _ = _bounds(d)
            out += [{"timestamp": s0 + 60 * i, "open": 1, "high": 1, "low": 1,
                     "close": 1 + i * 1e-6} for i in range(1440)]
        return out

    store = tmp_path / FC.STORE_DIR
    store.mkdir()
    mem = FB.memory(store)
    obs = "2026-10-19T12:00:00+00:00"
    r = run.build_pair("EURUSD.FOREX", cache=tmp_path, observed_at=obs,
                       budget=FB.Budget(1), mem=mem, since=dt.date(2026, 3, 2),
                       fetch=fetch)
    assert r["asked"] == 1 and r.get("stopped") and len(calls) == 1
    built = FC.read("EURUSD.FOREX", tmp_path)
    assert built and built[-1].date == calls[-1].last.isoformat()
    # the next run resumes where the store ends and finishes
    r2 = run.build_pair("EURUSD.FOREX", cache=tmp_path, observed_at=obs,
                        budget=FB.Budget(10), mem=mem, fetch=fetch)
    assert r2["asked"] >= 1
    assert calls[1].first == next(FD.trading_days(calls[0].last + dt.timedelta(days=1),
                                                  calls[0].last + dt.timedelta(days=7)))
    assert FC.read("EURUSD.FOREX", tmp_path)[-1].date == "2026-10-16"
    assert run.build_pair("EURUSD.FOREX", cache=tmp_path, observed_at=obs,
                          budget=FB.Budget(10), mem=mem, fetch=fetch)["windows_planned"] == 0

    def refuse(symbol, w):
        err = md.IntradayUnavailable("X: EODHD intraday 1m refused with HTTP 404")
        err.code, err.headers = 404, {}
        raise err
    r3 = run.build_pair("NOPE.FOREX", cache=tmp_path, observed_at=obs,
                        budget=FB.Budget(10), mem=mem, since=dt.date(2026, 9, 1),
                        fetch=refuse)
    assert r3["refused"] and not FC.read("NOPE.FOREX", tmp_path)
    r4 = run.build_pair("NOPE.FOREX", cache=tmp_path, observed_at=obs,
                        budget=FB.Budget(10), mem=mem, since=dt.date(2026, 9, 1),
                        fetch=refuse)
    assert r4["deferred"] == 1 and r4["asked"] == 0              # remembered, not re-asked

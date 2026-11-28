"""F43 / CL-864: R-TB-4's trusted prefix on a 4h or 8h series, placed by STAMP.

`get_bars` cuts 4h and 8h from the 1h file BY THE CLOCK since CL-518
(`market_data._clock_cut_hours`, `series/clock_bars.py`). `trusted_series`
translated the 1h record by POSITION (`n // k`) until 2026-11-19, so on a
series with any gap the counts disagreed and the rule stood down
(LENGTH_DISAGREES, every bar consumed): 1,120 of the sweep's 2,518 cells on
2026-11-19 (`data/loop_state/bg_trusted_prefix.json`).

Every world here is resampled through the SHIPPED cut, never a restatement
of it, so a later change of resample that breaks the rule turns these red.
The truth is read by INDEX: a resampled bar is complete iff the 1h bar whose
stamp it carries lies inside the record's trusted prefix.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import random

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series import provenance as pv
from adaptive_apex.series import trusted_series as tsx

SYM = "TEST.CC"            # a .CC symbol: the UTC-day clock, no session
T0 = dt.datetime(2026, 3, 2, 0, 0, tzinfo=dt.timezone.utc)


def _stamp(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M")


def _hours(n: int, gaps=()) -> list:
    """`n` hourly bars from T0, skipping the hour offsets in `gaps`."""
    out, h = [], 0
    while len(out) < n:
        if h not in gaps:
            out.append((_stamp(T0 + dt.timedelta(hours=h)), 100.0 + h))
        h += 1
    return out


def _write(tmp_path, hourly, trusted, *, origin_close="auto",
           basis="VENDOR_CLOSE_TIME"):
    """The 1h cache file and its sidecar, in the fetcher's own shape."""
    path = tmp_path / "TEST_CC_1h.csv"
    path.write_text("date,value\n" + "\n".join(f"{d},{v}" for d, v in hourly),
                    encoding="utf-8")
    if origin_close == "auto":
        origin_close = None
        if trusted:
            t = dt.datetime.strptime(hourly[trusted - 1][0], "%Y-%m-%d %H:%M")
            origin_close = (t.replace(tzinfo=dt.timezone.utc)
                            + dt.timedelta(hours=1)).isoformat()
    side = {
        "schema_version": pv.SCHEMA_VERSION, "series_id": f"{SYM}@1h",
        "bar_interval_seconds": 3600, "timestamp_unit": "seconds",
        "timestamp_convention": "open",
        "interval_declared_by": "VENDOR_DOCUMENTED", "symbol": SYM,
        "venue": "kraken", "source": "binance-public-klines",
        "trusted_bars": trusted, "bars": len(hourly),
        "first": hourly[0][0], "last": hourly[-1][0],
        "completeness_basis": basis, "origin_close": origin_close,
    }
    assert not [k for k in pv._REQUIRED if k not in side]
    path.with_suffix(pv.SIDECAR_SUFFIX).write_text(json.dumps(side),
                                                   encoding="utf-8")
    return path


def _cut(hourly, interval):
    return md._clock_cut_hours(SYM, hourly, interval)


def _truth(hourly, cut, trusted) -> int:
    index_of = {s: i for i, (s, _v) in enumerate(hourly)}
    return sum(1 for s, _v in cut if index_of[s] < trusted)


# ─────────────────────────────────────────────── the plant and its twin

def test_cl864_plant_an_untrusted_hour_closing_a_clock_slot_is_excluded(
        tmp_path):
    """RED on the `// k` translation: one missing hour makes the clock cut
    and `n // 4` disagree, the rule stands down, and the 4h bar whose closing
    hour had not closed is fitted as a close."""
    hourly = _hours(96, gaps=(5,))            # last bar stamped day 4 00:00
    hourly = hourly[:-1]                      # end on 23:00, a slot's last hour
    assert hourly[-1][0].endswith("23:00")
    cut = _cut(hourly, "4h")
    assert len(hourly) // 4 != len(cut), "the plant needs a disagreeing count"
    assert cut[-1][0] == hourly[-1][0], "the untrusted hour must close a slot"
    _write(tmp_path, hourly, trusted=len(hourly) - 1)

    r = tsx.trusted_reading(cut, SYM, "4h", cache_dir=tmp_path)
    assert r.state == "OK", r.note()
    assert r.bars_excluded == 1
    assert r.kept == list(cut[:-1])
    assert r.exclusion is not None and r.record_read == "separate"


def test_cl864_twin_a_fully_trusted_record_excludes_nothing(tmp_path):
    """The same path, healthy: every hour trusted, nothing excluded, and the
    rule REACHED the cell rather than standing down."""
    hourly = _hours(96, gaps=(5,))[:-1]
    cut = _cut(hourly, "4h")
    _write(tmp_path, hourly, trusted=len(hourly))
    r = tsx.trusted_reading(cut, SYM, "4h", cache_dir=tmp_path)
    assert r.state == "OK", r.note()
    assert r.bars_excluded == 0 and r.kept == list(cut)


# ─────────────────────────────────── the rule against the truth, by index

@pytest.mark.parametrize("interval,k", [("4h", 4), ("8h", 8)])
@pytest.mark.parametrize("seed", [7, 11, 864])
def test_cl864_the_stamp_rule_equals_the_truth_through_the_shipped_cut(
        tmp_path, interval, k, seed):
    """Random gaps, random lengths, every trusted shape the fetcher writes
    (all trusted; one untrusted with `origin_close`; one untrusted with
    `origin_close` null, as UNDETERMINED writes; two untrusted). The kept
    count equals the index truth on every world."""
    rng = random.Random(seed)
    for world in range(40):
        n = rng.randrange(60, 400)
        gaps = set(rng.sample(range(n + 40), rng.randrange(0, 12)))
        hourly = _hours(n, gaps=gaps)
        untrusted = rng.choice((0, 1, 1, 2))
        trusted = n - untrusted
        oc = "auto" if (untrusted != 1 or rng.random() < 0.5) else None
        sub = tmp_path / f"w{world}"
        sub.mkdir()
        _write(sub, hourly, trusted, origin_close=oc,
               basis="UNDETERMINED" if oc is None else "VENDOR_CLOSE_TIME")
        cut = _cut(hourly, interval)
        r = tsx.trusted_reading(cut, SYM, interval, cache_dir=sub)
        assert r.state == "OK", (world, r.note())
        assert len(r.kept) == _truth(hourly, cut, trusted), (world, r.note())
        assert r.kept == list(cut[:len(r.kept)])


# ──────────────────────────────── where the record cannot place the prefix

def test_cl864_a_series_ending_after_its_record_is_refused_by_name(tmp_path):
    hourly = _hours(80)
    _write(tmp_path, hourly[:-8], trusted=len(hourly) - 9)
    cut = _cut(hourly, "4h")
    r = tsx.trusted_reading(cut, SYM, "4h", cache_dir=tmp_path)
    assert r.state == "RECORD_PREDATES_SERIES"
    assert r.kept == list(cut) and not r.rule_reached


def test_cl864_a_record_stating_no_boundary_is_named_not_guessed(tmp_path):
    hourly = _hours(80)
    _write(tmp_path, hourly, trusted=len(hourly) - 2, origin_close=None,
           basis="UNDETERMINED")
    cut = _cut(hourly, "4h")
    r = tsx.trusted_reading(cut, SYM, "4h", cache_dir=tmp_path)
    assert r.state == "BOUNDARY_UNSTATED"
    assert r.kept == list(cut) and "BOUNDARY_UNSTATED" in tsx.UNREACHED_STATES


def test_cl864_the_native_path_is_untouched(tmp_path):
    """A 1h cell still reads by COUNT from the start, with its length check;
    only the resampled path moved."""
    hourly = _hours(50)
    _write(tmp_path, hourly, trusted=49)
    r = tsx.trusted_reading(hourly, SYM, "1h", cache_dir=tmp_path)
    assert r.state == "OK" and r.bars_excluded == 1
    r = tsx.trusted_reading(hourly[:-1], SYM, "1h", cache_dir=tmp_path)
    assert r.state == "LENGTH_DISAGREES"


# ───────────────────────── CL-83: the Binance companion declares its tail

def _fake_klines(n: int, open_last: bool):
    """`n` 1h klines from T0, in Binance's documented shape: index 0 "Open
    time", 1-5 open/high/low/close/volume, 6 "Close time" (ms)."""
    out = []
    for i in range(n):
        o = int((T0 + dt.timedelta(hours=i)).timestamp() * 1000)
        out.append([o, "1.0", "2.0", "0.5", str(1.5 + i), "10.0",
                    o + 3_600_000 - 1])
    return out


@pytest.mark.parametrize("open_last", [True, False])
def test_cl83_the_companion_carries_the_close_files_declaration(
        tmp_path, monkeypatch, open_last):
    """PLANT (open_last): the newest kline closes after the fetch, so the
    close file withholds it; the companion must withhold the same row by its
    OWN record, readable by `provenance`. TWIN: every kline closed, nothing
    withheld, the same fields present."""
    import io
    import urllib.request
    n = 30
    batch = _fake_klines(n, open_last)
    last_close_ms = batch[-1][6]
    observed = dt.datetime.fromtimestamp(
        (last_close_ms - 600_000 if open_last else last_close_ms + 1) / 1000,
        dt.timezone.utc).isoformat()

    def _urlopen(req, timeout=None):
        return io.BytesIO(json.dumps(batch).encode())

    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "COMPANION_DIR", tmp_path / "binance_ohlcv")
    monkeypatch.setattr(urllib.request, "urlopen", _urlopen)
    monkeypatch.setattr("time.sleep", lambda s: None)
    md.get_bars({"symbol": SYM, "source": "binance"}, interval="1h",
                fetched_on="2026-03-03", refresh=True, observed_at=observed)

    close_side = json.loads((tmp_path / "TEST_CC_1h.provenance.json")
                            .read_text(encoding="utf-8-sig"))
    comp = md.companion_path(SYM, "1h")
    comp_text = comp.with_suffix(".provenance.json").read_text(
        encoding="utf-8-sig")
    comp_side = json.loads(comp_text)
    prov = pv.provenance_from_text(comp_text, comp)       # readable at all
    want = n - 1 if open_last else n
    assert close_side["trusted_bars"] == want
    assert prov.trusted_bars == comp_side["trusted_bars"] == want
    assert comp_side["completeness_basis"] == close_side[
        "completeness_basis"] == "VENDOR_CLOSE_TIME"
    assert comp_side["series_id"] == f"{SYM}@1h:ohlcv"
    assert comp_side["bars"] == n and comp_side["fields"] == (
        "open,high,low,close,volume")

"""F70 `DATA-GAP-OPEN-ITEMS` — the data acts behind CL-212 and CL-213.

Pins `data_vendors/split_records.py`, `series/split_adjust.py`, the data-layer
read `market_data._split_adjusted`, and `series/presample.py`. Every world is
built here, seeded; no test reads the live cache or calls the vendor.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import random

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import split_records as srec
from adaptive_apex.series import presample as ps
from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import MATCH_TOL, Record


def _walk(n=900, sd=0.01, seed=3, intraday=False):
    rng = random.Random(seed)
    d0, lp, dates, px = dt.date(2010, 1, 4), math.log(50.0), [], []
    for i in range(n):
        if intraday:
            day, h = divmod(i, 7)
            dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
            lp += rng.gauss(0, sd * (3.0 if h == 0 else 1.0))
        else:
            dates.append((d0 + dt.timedelta(days=i)).isoformat())
            lp += rng.gauss(0, sd)
        px.append(math.exp(lp))
    return dates, px


def _rec(date, ratio, sym="X.LSE"):
    return Record(sym, date[:10], "2026-10-13", 1.0 / ratio, "split", "test", "B")


# ------------------------------------------------------------ split records

def test_a_vendor_ratio_is_new_per_old_and_the_record_is_crsp_form():
    recs = srec.to_records("AAPL.US", [{"date": "2020-08-31", "split": "4.000000/1.000000"}],
                           recorded_at="2026-10-13")
    assert recs[0].factor == pytest.approx(0.25)
    assert recs[0].effective_date == "2020-08-31" and recs[0].recorded_at == "2026-10-13"
    assert recs[0].grade == "B" and recs[0].kind == "split"


def test_an_unparseable_vendor_row_raises_rather_than_dropping_the_event():
    with pytest.raises(srec.SplitRecordError):
        srec.to_records("X.US", [{"date": "2020-01-02", "split": "four/one"}], recorded_at="d")
    with pytest.raises(srec.SplitRecordError):
        srec.to_records("X.US", [{"date": "", "split": "2/1"}], recorded_at="d")


def test_fx_crypto_and_indices_carry_no_split_records():
    for s in ("EURUSD.FOREX", "BTC-USD.CC", "GSPC.INDX"):
        assert not srec.applies_to(s)
    assert srec.applies_to("CTAS.US") and srec.applies_to("ISUS.LSE")


def test_the_read_is_cache_only_and_absent_is_not_no_splits(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(srec, "SPLITS_DIR", tmp_path / "splits")
    calls = []
    monkeypatch.setattr(srec, "_eodhd_fetch", lambda s: calls.append(s) or [])
    assert srec.records_for("CTAS.US") == (srec.ABSENT, [])
    assert calls == []                                # never asks the vendor
    srec.fetch_and_store("CTAS.US", fetched_on="2026-10-13", fetch=lambda s: [])
    assert srec.records_for("CTAS.US") == (srec.PRESENT, [])   # a real "none"
    side = json.loads(srec.path_for("CTAS.US").with_suffix(".provenance.json").read_text())
    assert side["records"] == 0 and side["fetched_on"] == "2026-10-13"


# --------------------------------------------------------- split adjustment

def test_a_raw_split_on_a_daily_noise_path_series_is_repaired_exactly():
    dates, clean = _walk()
    raw = [p * 4.0 if i < 500 else p for i, p in enumerate(clean)]
    a = sa.adjust("X.LSE", list(zip(dates, raw)), [_rec(dates[500], 4.0)])
    assert a.applied == 1 and a.readings[0].by == "noise"
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_an_already_adjusted_series_is_never_touched_even_by_a_confirming_tolerance():
    """THE REASON FOR THE BUILD'S EXTRA CONDITIONS: a small ratio sits inside the
    ruled 0.223 log tolerance of NO jump, so the ruled match alone would apply it."""
    dates, clean = _walk()
    rec = _rec(dates[500], 1.1)
    assert abs(math.log(rec.factor)) < MATCH_TOL
    a = sa.adjust("X.LSE", list(zip(dates, clean)), [rec])
    assert a.applied == 0 and a.series == list(zip(dates, clean))


def test_a_record_outside_the_ruled_window_is_never_applied():
    dates, clean = _walk()
    raw = [p * 4.0 if i < 500 else p for i, p in enumerate(clean)]
    a = sa.adjust("X.LSE", list(zip(dates, raw)), [_rec(dates[505], 4.0)])
    assert a.applied == 0


def test_the_witness_confirms_an_intraday_split_the_noise_rule_could_not():
    dates, clean = _walk(n=1400, sd=0.004, seed=9, intraday=True)
    e = 7 * 100
    raw = [p * 1.5 if i < e else p for i, p in enumerate(clean)]
    witness = {}
    for d, p in zip(dates, clean):
        witness[d[:10]] = p
    a = sa.adjust("X.US", list(zip(dates, raw)), [_rec(dates[e], 1.5, "X.US")], witness=witness)
    assert a.applied == 1 and a.readings[0].by == "witness"
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9
    # the same series already adjusted: nothing is applied — the ruled match
    # finds no bar near the ratio (DISAGREES) or the witness reads it flat
    b = sa.adjust("X.US", list(zip(dates, clean)), [_rec(dates[e], 1.5, "X.US")], witness=witness)
    assert b.applied == 0
    assert b.readings[0].verdict in (sa.DISAGREES, sa.ALREADY_ADJUSTED)


def test_a_witness_built_from_the_raw_series_cannot_confirm():
    dates, clean = _walk(n=1400, sd=0.004, seed=9, intraday=True)
    e = 7 * 100
    raw = [p * 1.5 if i < e else p for i, p in enumerate(clean)]
    bad = {d[:10]: p for d, p in zip(dates, raw)}
    a = sa.adjust("X.US", list(zip(dates, raw)), [_rec(dates[e], 1.5, "X.US")], witness=bad)
    assert a.readings[0].by != "witness" or a.readings[0].verdict != sa.APPLIED


def test_the_after_hours_bar_carrying_the_post_split_price_is_the_one_adjusted():
    """SMERY.US 2026-06-23, 5:1: the 20:00 bar of the day BEFORE the ex-date
    already carried the post-split price; that bar, not the ex-date's first,
    is where the jump is."""
    dates, clean = _walk(n=1400, sd=0.003, seed=11, intraday=True)
    e = 7 * 120 - 1                         # the last bar of a day
    raw = [p * 5.0 if i < e else p for i, p in enumerate(clean)]
    witness = {d[:10]: p for d, p in zip(dates, clean)}
    a = sa.adjust("X.US", list(zip(dates, raw)), [_rec(dates[e + 1], 5.0, "X.US")],
                  witness=witness)
    assert a.applied == 1 and a.readings[0].bar == dates[e]
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_records_apply_oldest_first_and_compose():
    dates, clean = _walk(n=1200)
    raw = [p * (2.0 if i < 800 else 1.0) * (3.0 if i < 400 else 1.0) for i, p in enumerate(clean)]
    a = sa.adjust("X.LSE", list(zip(dates, raw)),
                  [_rec(dates[800], 2.0), _rec(dates[400], 3.0)])
    assert a.applied == 2
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


# ------------------------------------------------------------- data layer

def test_the_data_layer_reads_records_from_the_cache_and_never_raises(tmp_path, monkeypatch):
    # Dated 2026-12-03 (F14 / CL-984 (c1), RULED ledger addendum 1542, session A9):
    # a non-US daily series is now the vendor's adjusted close and is never touched
    # (`test_a_non_us_daily_series_is_the_adjusted_close_and_is_never_touched`).
    # This test keeps the RAW-close path (the revert, and any reader on `close`)
    # by pinning the declaration off. Its assertions are unchanged.
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(srec, "SPLITS_DIR", tmp_path / "splits")
    dates, clean = _walk()
    raw = [p * 4.0 if i < 500 else p for i, p in enumerate(clean)]
    series = list(zip(dates, raw))
    assert md._split_adjusted("X.LSE", series) == series            # no file
    (tmp_path / "splits").mkdir()
    srec.path_for("X.LSE").write_text("date,split\nbad,x/y\n", encoding="utf-8")
    assert md._split_adjusted("X.LSE", series) == series            # corrupt: raw
    md._publish(srec.path_for("X.LSE"), f"date,split\n{dates[500]},4/1", {"fetched_on": "d"})
    got = md._split_adjusted("X.LSE", series)
    assert max(abs(math.log(p / c)) for (_, p), c in zip(got, clean)) < 1e-9


def test_a_us_daily_series_is_the_vendors_adjusted_close_and_is_never_touched(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(srec, "SPLITS_DIR", tmp_path / "splits")
    (tmp_path / "splits").mkdir()
    dates, clean = _walk()
    raw = [p * 4.0 if i < 500 else p for i, p in enumerate(clean)]
    md._publish(srec.path_for("X.US"), f"date,split\n{dates[500]},4/1", {"fetched_on": "d"})
    assert md._split_adjusted("X.US", list(zip(dates, raw))) == list(zip(dates, raw))


def test_a_non_us_daily_series_is_the_adjusted_close_and_is_never_touched(tmp_path, monkeypatch):
    """F14 / CL-984 (c1), RULED ledger addendum 1542: the twin of the .US test
    above, for a non-US equity with the declaration on as committed."""
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(srec, "SPLITS_DIR", tmp_path / "splits")
    (tmp_path / "splits").mkdir()
    dates, clean = _walk()
    raw = [p * 4.0 if i < 500 else p for i, p in enumerate(clean)]
    md._publish(srec.path_for("X.LSE"), f"date,split\n{dates[500]},4/1", {"fetched_on": "d"})
    assert md.NON_US_ADJUSTED_DEFAULT is True
    assert md._split_adjusted("X.LSE", list(zip(dates, raw))) == list(zip(dates, raw))


def test_the_daily_field_has_one_declaration(monkeypatch):
    # Dated 2026-12-03 (F14 / CL-984 (c1), RULED ledger addendum 1542, session A9):
    # a non-US equity now resolves adjusted_close; close only with the declaration off.
    assert md.default_field("CTAS.US") == "adjusted_close"
    assert md.default_field("ISUS.LSE") == "adjusted_close"
    assert md.default_field("CHFZAR.FOREX") == "close"
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)
    assert md.default_field("ISUS.LSE") == "close"


# --------------------------------------------------------------- pre-sample

def _vendor_rows(first_year, boundary):
    out, d = [], dt.date(first_year, 1, 2)
    end = dt.date.fromisoformat(boundary)
    v = 1.0
    while d <= end:
        if d.weekday() < 5:
            out.append({"date": d.isoformat(), "adjusted_close": v, "close": v * 2})
            v *= 1.0003
        d += dt.timedelta(days=1)
    return out


def test_a_block_is_cut_strictly_before_the_boundary_and_never_writes_the_loop_file(tmp_path):
    loop = tmp_path / "X_US_daily.csv"
    loop.write_text("date,value\n1990-01-02,1.0\n", encoding="utf-8")
    before = loop.read_bytes()
    rows = _vendor_rows(1983, "1990-01-02")
    blk = ps.fetch_block("X.US", boundary="1990-01-02", fetched_on="2026-10-13",
                         cache=tmp_path, fetch=lambda s, a, b: rows,
                         loop_first_value=rows[-1]["adjusted_close"])
    assert loop.read_bytes() == before
    assert blk.last < "1990-01-02" and blk.state == ps.ELIGIBLE
    assert blk.years >= 2.71 and blk.basis_check == pytest.approx(0.0)
    again = ps.read_block("X.US", cache=tmp_path)
    assert again.boundary == "1990-01-02" and again.series == blk.series


def test_a_short_an_empty_and_a_rebased_block_say_so(tmp_path):
    short = ps.fetch_block("S.US", boundary="1990-01-02", fetched_on="d", cache=tmp_path,
                           fetch=lambda s, a, b: _vendor_rows(1989, "1990-01-02"))
    assert short.state == ps.SHORT_BLOCK
    none = ps.fetch_block("N.US", boundary="1990-01-02", fetched_on="d", cache=tmp_path,
                          fetch=lambda s, a, b: [])
    assert none.state == ps.EXHAUSTED
    rows = _vendor_rows(1983, "1990-01-02")
    rebased = ps.fetch_block("R.US", boundary="1990-01-02", fetched_on="d", cache=tmp_path,
                             fetch=lambda s, a, b: rows,
                             loop_first_value=rows[-1]["adjusted_close"] * 1.05)
    assert rebased.state == ps.BASIS_MISMATCH


def test_the_loop_boundary_is_read_from_the_loops_own_file(tmp_path):
    (tmp_path / "X_US_daily.csv").write_text("date,value\n1990-01-02,1.0\n1990-01-03,1.1\n",
                                             encoding="utf-8")
    assert ps.loop_boundary("X.US", cache=tmp_path) == "1990-01-02"
    assert ps.loop_boundary("Y.US", cache=tmp_path) is None


# ------------------------------------------------ the pre-sample re-judgement

def _fresh_loop():
    import importlib.util
    import sys
    root = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    spec = importlib.util.spec_from_file_location("loop_background",
                                                  root / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _daily(start, n, sd, seed, base=50.0):
    rng = random.Random(seed)
    d0, lp, out = dt.date.fromisoformat(start), math.log(base), []
    i = 0
    while len(out) < n:
        d = d0 + dt.timedelta(days=i)
        i += 1
        if d.weekday() < 5:
            lp += rng.gauss(0, sd)
            out.append((d.isoformat(), math.exp(lp)))
    return out


def test_the_presample_rejudge_runs_the_loops_judge_counted_and_writes_where_it_writes(tmp_path, monkeypatch):
    """End to end through the REAL loop module, every store in tmp: one look,
    registered in the pool before the judge reads the block, PRESAMPLE_RETRY on
    the row and never clamped, and a second look at the same block refused."""
    import sys
    import tempfile
    from adaptive_apex.research import holdout_discipline as hd
    from adaptive_apex.research import presample_rejudge as pr
    from adaptive_apex.research.trial_registry import read as read_pool
    root = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    import run_presample_rejudge as drv

    from adaptive_apex.governance import suite_store_guard as guard
    from adaptive_apex.research import write_fence

    # CL-566 (F106): the run's writes are proved by THIS process's own audited
    # writes, never by a live store's mtime. A standing loop appending to the
    # pool moved the mtime with no write of ours (a false red), and in a
    # worktree the three paths did not exist, so None == None proved nothing.
    # Two claims, two owners. NO LIVE WRITE is the store guard's (CL-378, the
    # ruled owner; conftest arms it over the main tree's stores too, F119).
    # EVERY STORE IN TMP, this docstring's claim, is the write fence's: it
    # refuses and records any write outside the run's root, the system temp
    # folder included. The driver's own scratch (`tempfile.mkdtemp`) is part
    # of the run, so it lands under this root.
    assert guard.armed()
    guard_refusals = guard.refused_count()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    write_fence.arm([tmp_path])
    try:
        lb = _fresh_loop()
        loop_series = [b for b in _daily("2024-03-04", 700, 0.012, 21) if b[0] <= "2026-10-09"]
        block_series = _daily("1992-01-02", 2000, 0.012, 22)
        lb.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: loop_series
        lb.cost_blocks_for = lambda on: {}
        lb.cost_blocks_error = lambda on: None
        lb._reference_prices = lambda: {}
        blk = ps.Block("PLANT.LSE", loop_series[0][0], block_series, "2026-10-13",
                       "close", ps.ELIGIBLE, 7.9, 0.0)
        prior = [{"instrument": "PLANT.LSE", "family": "stoch_rsi", "interval": "1d",
                  "run_on": "2026-09-18", "final_pass": False, "strategy_id": "S-T-1"}]
        t = {"strategy_id": "S-T-1", "instrument": "PLANT.LSE", "family": "stoch_rsi",
             "near_miss": True, "calendar_multiple": 1.2, "block": blk,
             "prior_rows": prior, "skip": None}
        pool = tmp_path / "pool.jsonl"
        passes, fails = tmp_path / "passes.jsonl", tmp_path / "fails.jsonl"
        res = drv.run("2026-10-13", targets=[t], pool=str(pool), passes=str(passes),
                      failures=str(fails), state_dir=str(tmp_path), progress=[],
                      universe={"PLANT.LSE": ("equities_singles", {"symbol": "PLANT.LSE"})},
                      lb=lb)
    finally:
        fenced = write_fence.disarm()
    assert len(res) == 1 and res[0]["result"] in ("PASS", "FAIL"), res[0].get("why")
    ids = {tr.trial_id for tr in read_pool(str(pool))}
    assert "S-T-1-PRE" in ids and "BG-S-T-1-PRE" in ids          # counted, twice over
    written = [json.loads(l) for f in (passes, fails) if f.exists()
               for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(written) == 1
    row = written[0]
    assert row["holdout_discipline"]["decision"] == hd.PRESAMPLE_RETRY
    assert row["holdout_discipline"]["clamped"] is False
    assert row["presample"]["rejudge_of"] == "S-T-1" and row["presample"]["last"] < loop_series[0][0]
    assert row["cost"]["source"] and row["cost"]["round_trip_bps"] > 0
    # one look per cell per block
    assert pr.already_presampled(prior + written)
    # no live write: the guard refused nothing in this run (CL-378, CL-566)
    assert guard.refused_count() == guard_refusals
    # every store in tmp: nothing written outside the run's own root, and no
    # child process the fence cannot see into (CL-566)
    assert fenced["refused"] == [] and fenced["unmediated"] == [], fenced
    assert fenced["allowed"] > 0          # the fence saw the run's own writes


def test_a_pass_of_record_and_a_block_reaching_the_boundary_are_refused():
    from adaptive_apex.research import holdout_discipline as hd
    passed = [hd.PriorRead("2026-09-18", True)]
    d = hd.presample_decision(passed, block_first="1983-01-03", block_last="1989-12-29",
                              boundary="1990-01-02")
    assert d.decision == hd.PASS_STANDS and not d.may_judge
    d = hd.presample_decision([hd.PriorRead("2026-09-18", False)], block_first="1983-01-03",
                              block_last="1990-01-02", boundary="1990-01-02")
    assert d.decision == hd.UNDECIDABLE
    d = hd.presample_decision([hd.PriorRead("2026-09-18", False)], block_first="1983-01-03",
                              block_last="1989-12-29", boundary="1990-01-02")
    assert d.decision == hd.PRESAMPLE_RETRY and d.may_judge
    final, note = hd.clamp(d, True)
    assert final is True and note == ""
    assert hd.clamp(hd.HoldoutDecision(hd.RETRY_ALLOWED, "", verdict_of_record=False), True)[0] is False

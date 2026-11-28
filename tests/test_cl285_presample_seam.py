"""CL-285 (cluster F70) — the SEAM between a pre-sample block and the loop
series it precedes, re-read against the series as it is NOW.

Written BEFORE the mechanism (FIX_DRILL step 12): the RED plants below are
the fault as logged and as station 1 restated it, and each has a GREEN twin
on the same path with nothing wrong. Run on HEAD (69de33b) in a throwaway
worktree, the plants FAIL and the twins that need no new API pass; see the
addendum for the run.

The research is `research/R-CL285-presample-seam.md`; the gate is
`scripts/mc_cl285_presample_seam.py`.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import random

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series import presample as ps


# ---------------------------------------------------------------- fixtures

def _walk(start: str, n: int, seed: int, base: float = 40.0, sd: float = 0.012):
    rng = random.Random(seed)
    d0, lp, out = dt.date.fromisoformat(start), math.log(base), []
    i = 0
    while len(out) < n:
        d = d0 + dt.timedelta(days=i)
        i += 1
        if d.weekday() < 5:
            lp += rng.gauss(0, sd)
            out.append((d.isoformat(), round(math.exp(lp), 4)))
    return out


def _vendor_rows(series, field="adjusted_close"):
    """The vendor's rows for `eod_rows`: `adjusted_close` is the series,
    `close` is the series on another basis (x2), so a block cut on the wrong
    field is visibly another quantity."""
    return [{"date": d, "adjusted_close": v, "close": round(v * 2, 4)} for d, v in series]


def _write_loop(cache: pathlib.Path, symbol: str, series, *, field="adjusted_close",
                fetched_on="2026-10-15"):
    """Publish a loop series exactly as the data layer does (CSV + sidecar
    with F29's content digest), into `cache`."""
    safe = symbol.replace("/", "-").replace(".", "_")
    p = cache / f"{safe}_daily.csv"
    text = "date,value\n" + "\n".join(f"{d},{v}" for d, v in series)
    md._publish(p, text, {"symbol": symbol, "vendor": "EODHD", "field": field,
                          "interval": "1d", "first": series[0][0], "last": series[-1][0],
                          "fetched_on": fetched_on, "bars": len(series)}, indent=1)
    return p


@pytest.fixture
def cache(tmp_path, monkeypatch):
    c = tmp_path / "cache"
    c.mkdir()
    monkeypatch.setattr(md, "CACHE", c, raising=False)
    monkeypatch.setattr(md, "VINTAGES", c / "vintages", raising=False)
    return c


def _world(cache, symbol="W.US", *, hist_n=1500, loop_from=900, seed=285, field="adjusted_close"):
    """A vendor history and a loop series beginning at bar `loop_from` of it;
    the block cut against that loop series. Returns (history, loop, block)."""
    hist = _walk("1984-01-02", hist_n, seed)
    loop = hist[loop_from:]
    _write_loop(cache, symbol, loop, field=field)
    rows = _vendor_rows(hist)
    blk = ps.fetch_block(symbol, boundary=loop[0][0], fetched_on="2026-10-13", cache=cache,
                         fetch=lambda s, a, b: [r for r in rows if r["date"] <= b],
                         loop_first_value=loop[0][1])
    return hist, loop, blk


# ------------------------------------------------------------ RED plants

def test_PLANT_respanned_earlier_series_is_refused_and_its_overlap_counted(cache):
    """THE FAULT (TELWY.US): the vendor prepended history to the loop series
    after the block was cut, so block bars now sit inside the series the loop
    reads. On HEAD nothing re-reads the seam: `presample_decision` is asked
    with the block's OWN boundary and says PRESAMPLE_RETRY."""
    from adaptive_apex.research import holdout_discipline as hd
    hist, loop, blk = _world(cache)
    assert blk.state == ps.ELIGIBLE
    # the respan: the series now begins 250 bars earlier
    _write_loop(cache, "W.US", hist[650:], fetched_on="2026-10-16")
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_RESPANNED_EARLIER
    assert seam.overlap_bars == 250 and not seam.may_judge and seam.needs_recut
    assert seam.effective_boundary == hist[650][0]
    d = hd.presample_decision([hd.PriorRead("2026-09-18", False)], block_first=blk.first,
                              block_last=blk.last, boundary=blk.boundary, seam=seam)
    assert d.decision == hd.UNDECIDABLE and "RESPANNED_EARLIER" in d.reason


def test_PLANT_block_cut_on_the_suffix_field_against_a_series_on_another(cache):
    """THE FAULT for 7 of the 8 (RO.SW ...): the universe entry names
    `adjusted_close` for a non-US symbol, the loop series is on it, and the
    block reads `default_field` = `close`. On HEAD `fetch_block` has no way
    to read the series' field, so the block is another quantity."""
    hist = _walk("1984-01-02", 1500, 7)
    loop = hist[900:]
    _write_loop(cache, "R.SW", loop, field="adjusted_close")      # as the universe names it
    rows = _vendor_rows(hist)
    blk = ps.fetch_block("R.SW", boundary=loop[0][0], fetched_on="2026-10-13", cache=cache,
                         fetch=lambda s, a, b: [r for r in rows if r["date"] <= b],
                         loop_first_value=loop[0][1])
    assert blk.field == "adjusted_close" and blk.field_basis == "loop sidecar"
    assert blk.state == ps.ELIGIBLE and blk.basis_check == pytest.approx(0.0)
    # and a block that WAS cut on the suffix field reads FIELD_CHANGED now
    stale = ps.Block("R.SW", loop[0][0], [(d, round(v * 2, 4)) for d, v in hist[:900]],
                     "2026-10-13", "close", ps.ELIGIBLE, 3.5, None)
    seam = ps.seam_for(stale, cache=cache)
    assert seam.verdict == ps.SEAM_FIELD_CHANGED and not seam.may_judge and seam.needs_recut


def test_PLANT_a_series_that_lost_early_history_does_not_grow_the_block(cache):
    """FIXED BY DATE (CL-41 (i)): when the vendor DROPS the loop series' first
    bars, those bars were development data and may never enter the block. On
    HEAD `act` re-cuts whenever the boundary string differs, with the NEW,
    later boundary — the block grows into former development data."""
    hist, loop, blk = _world(cache)
    _write_loop(cache, "W.US", hist[1100:], fetched_on="2026-10-16")   # lost 200 bars
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_RESPANNED_LATER
    assert seam.effective_boundary == blk.boundary and seam.may_judge and not seam.needs_recut
    assert ps.effective_boundary(blk.boundary, hist[1100][0]) == blk.boundary


def test_PLANT_a_rebased_series_on_a_matched_field_is_recorded_never_refused(cache):
    """REBASED: every dividend after the block's end re-scales the whole
    history (the vendor's documented behaviour). Measured on the real rules,
    a constant factor moves no verdict (research note §8.1), so the seam is
    RECORDED with its factor and the block stays judgeable. On HEAD the
    boundary-bar value is not stored, so this cannot be read at all."""
    hist, loop, blk = _world(cache)
    assert blk.boundary_value == pytest.approx(loop[0][1])
    _write_loop(cache, "W.US", [(d, round(v / 72.0, 6)) for d, v in loop], fetched_on="2026-10-16")
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_REBASED and seam.may_judge and not seam.needs_recut
    assert seam.rebase_factor == pytest.approx(1 / 72.0, rel=1e-4)
    assert seam.basis == "measured"


def test_PLANT_a_block_without_the_seam_record_says_so_and_is_recut_by_the_act(cache):
    """Every block cut before this fold carries no `cut_against` and no
    boundary value: its basis is UNRECORDED (never read as intact), its span
    and field are still checked, and the act re-cuts it once."""
    hist, loop, blk = _world(cache)
    old = ps.Block("W.US", blk.boundary, blk.series, "2026-10-13", "adjusted_close",
                   ps.ELIGIBLE, blk.years, 0.0)             # the pre-fold shape
    seam = ps.seam_for(old, cache=cache)
    assert seam.basis == "unrecorded" and seam.verdict == ps.SEAM_INTACT
    assert seam.may_judge and seam.needs_recut and not seam.recorded


# ----------------------------------------------------------- GREEN twins

def test_TWIN_a_healthy_daily_extension_reads_intact_and_is_never_recut(cache):
    """The liveness twin: the loop refreshes the series every trading day,
    the digest moves, nothing else does. The seam is INTACT, may judge, and
    the act does not touch the block — refusing on a moved digest would
    refuse 76 of 76 blocks today (research note §1)."""
    hist, loop, blk = _world(cache)
    ext = loop + _walk("2026-10-16", 5, 9, base=loop[-1][1])
    _write_loop(cache, "W.US", ext, fetched_on="2026-10-16")
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_INTACT and seam.may_judge and not seam.needs_recut
    assert seam.digest_moved is True and seam.basis == "measured"


def test_TWIN_a_fresh_cut_is_intact_against_the_series_it_was_cut_against(cache):
    hist, loop, blk = _world(cache)
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_INTACT and seam.recorded and seam.digest_moved is False
    assert seam.effective_boundary == blk.boundary and seam.overlap_bars == 0
    again = ps.read_block("W.US", cache=cache)
    assert again.cut_against["digest"] == blk.cut_against["digest"]
    assert again.boundary_value == blk.boundary_value and again.field_basis == "loop sidecar"


def test_TWIN_the_rounding_of_a_low_priced_series_is_not_a_rebasing(cache):
    """R-CL285-2: half a unit in the stored text's last place is the largest
    gap a rounding can make (CNQ.TO at 0.0312: 1.6e-3, sixteen times
    BASIS_TOL). The tolerance is read from the text, per series."""
    hist = [(d, round(v / 1000.0, 4)) for d, v in _walk("1984-01-02", 1500, 3, base=30.0)]
    loop = hist[900:]
    _write_loop(cache, "L.TO", loop)                      # stored to 4 decimals
    v0 = loop[0][1]
    rows = _vendor_rows(hist)
    # the vendor serves the boundary bar to FIVE decimals with the block —
    # 0.4 of a 4-decimal unit away from the loop's stored print
    rows[900] = dict(rows[900], adjusted_close=round(v0 + 0.00004, 5))
    blk = ps.fetch_block("L.TO", boundary=loop[0][0], fetched_on="2026-10-13", cache=cache,
                         fetch=lambda s, a, b: [r for r in rows if r["date"] <= b])
    assert blk.state == ps.ELIGIBLE and blk.basis_check > ps.BASIS_TOL
    seam = ps.seam_for(blk, cache=cache)
    assert seam.verdict == ps.SEAM_INTACT, seam.as_dict()
    assert seam.tolerance == pytest.approx(0.5e-4 / v0) and seam.tolerance > ps.BASIS_TOL
    # the same world under the fixed tolerance alone reads REBASED: the plant
    old = ps.ROUNDING_AWARE_TOL
    ps.ROUNDING_AWARE_TOL = False
    try:
        assert ps.seam_for(blk, cache=cache).verdict == ps.SEAM_REBASED
    finally:
        ps.ROUNDING_AWARE_TOL = old


def test_TWIN_the_decision_without_a_seam_is_the_old_self_check_and_says_so():
    from adaptive_apex.research import holdout_discipline as hd
    d = hd.presample_decision([hd.PriorRead("2026-09-18", False)], block_first="1983-01-03",
                              block_last="1989-12-29", boundary="1990-01-02")
    assert d.decision == hd.PRESAMPLE_RETRY and "no seam" in d.reason


def test_TWIN_the_block_is_read_through_the_loops_split_adjustment(cache, monkeypatch):
    """The block is the quantity the loop judges: `read_block` applies the
    same on-read split adjustment `get_daily` applies to the series."""
    hist, loop, blk = _world(cache)
    calls = []

    def fake_adjust(symbol, series):
        calls.append(symbol)
        return [(d, v * 0.5) for d, v in series]
    monkeypatch.setattr(md, "_split_adjusted", fake_adjust)
    again = ps.read_block("W.US", cache=cache)
    assert calls == ["W.US"] and again.series[0][1] == pytest.approx(blk.series[0][1] * 0.5)
    assert again.split_adjusted_on_read is True


def test_TWIN_the_act_recuts_on_the_seam_not_on_the_digest(cache, monkeypatch):
    """`act` on three instruments: one respanned earlier (re-cut at the new
    boundary, now EXHAUSTED since the vendor holds nothing before it), one
    extended (untouched), one pre-fold block (re-cut once, then untouched)."""
    hist_a, loop_a, blk_a = _world(cache, "A.US", seed=1)
    hist_b, loop_b, blk_b = _world(cache, "B.US", seed=2)
    hist_c, loop_c, blk_c = _world(cache, "C.US", seed=3)
    _write_loop(cache, "A.US", hist_a[:], fetched_on="2026-10-16")        # respanned to the start
    _write_loop(cache, "B.US", loop_b + _walk("2026-10-16", 3, 5, base=loop_b[-1][1]),
                fetched_on="2026-10-16")                                   # extended
    side = ps.path_for("C.US", cache).with_suffix(".provenance.json")      # pre-fold record
    sc = json.loads(side.read_text(encoding="utf-8"))
    for k in ("cut_against", "boundary_value", "field_basis"):
        sc.pop(k, None)
    side.write_text(json.dumps(sc), encoding="utf-8")
    vendor = {"A.US": _vendor_rows(hist_a), "B.US": _vendor_rows(hist_b), "C.US": _vendor_rows(hist_c)}
    fetched = []

    def fetch(symbol, start, end):
        fetched.append(symbol)
        return [r for r in vendor[symbol] if r["date"] <= end]
    monkeypatch.setattr(md, "eod_rows", fetch)
    monkeypatch.setattr(ps, "wanted", lambda root=".": [
        {"instrument": s, "cells": 1, "near_miss": 1, "min_multiple": 1.0}
        for s in ("A.US", "B.US", "C.US")])
    rep = ps.act("2026-10-16", fetch=True, sleep=0)
    assert sorted(fetched) == ["A.US", "C.US"]
    by = {r["instrument"]: r for r in rep["rows"]}
    assert by["A.US"]["state"] == ps.EXHAUSTED and by["A.US"]["recut"] is True
    assert by["A.US"]["seam_before_recut"]["verdict"] == ps.SEAM_RESPANNED_EARLIER
    assert by["A.US"]["seam"]["verdict"] == ps.SEAM_INTACT      # the re-cut block, now
    assert by["B.US"]["seam"]["verdict"] == ps.SEAM_INTACT and by["B.US"]["state"] == ps.ELIGIBLE
    assert by["C.US"]["seam_before_recut"]["recorded"] is False and by["C.US"]["recut"] is True
    assert by["C.US"]["seam"]["recorded"] is True and ps.read_block("C.US", cache).cut_against
    fetched.clear()
    rep2 = ps.act("2026-10-16", fetch=True, sleep=0)
    assert fetched == [] and {r["seam"]["verdict"] for r in rep2["rows"]} == {ps.SEAM_INTACT}
    assert "seams" in rep2 and rep2["seams"][ps.SEAM_INTACT] == 3


def test_TWIN_targets_carry_the_seam_and_skip_by_its_name(cache):
    from adaptive_apex.research import presample_rejudge as pr
    hist, loop, blk = _world(cache)
    _write_loop(cache, "W.US", hist[650:], fetched_on="2026-10-16")
    fails = [{"strategy_id": "S-1", "instrument": "W.US", "family": "stoch_rsi", "interval": "1d",
              "run_on": "2026-09-18", "final_pass": False}]
    short = [{"instrument": "W.US", "family": "stoch_rsi", "interval": "1d",
              "strategy_id": "S-1", "calendar_multiple": 1.5, "near_miss": True}]
    seam = ps.seam_for(blk, cache=cache)
    out = pr.targets_from_rows(short, fails, blocks={"W.US": blk}, seams={"W.US": seam},
                               tier1_only=False)
    assert len(out) == 1 and out[0]["seam"] is seam
    assert out[0]["skip"] and "RESPANNED_EARLIER" in out[0]["skip"]
    dec = pr.decision_for(out[0])
    assert not dec.may_judge

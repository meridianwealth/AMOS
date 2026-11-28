"""F94 / CL-331 (R-F94-1, PROVISIONAL under ledger note 0766b79b): a non-US name's quote record
replaces Roll as the spread witness, in the venue's continuous session only.

Research note `research/R-F94-1-roll-print-bounce-four-steps.md` (READY: prereg 7367afdf, gate
f25b802b, results 827cc66a). The RED plant is the fault: a series carrying per-bar vendor error
and a quote record of a 6 bps spread is charged Roll's ~100 bps. Its GREEN twins are the same
series with no counted witness, which must keep the as-built charge (fail closed).
"""
from __future__ import annotations

import json
import math
import random
from datetime import date, datetime, timedelta

import pytest

from adaptive_apex.research import cell_cost as CC

AS_OF = date(2026, 11, 20)
CONST = 2 * 5.51 / 1e4


def _write_series(tmp_path, sym="PLNT.CO", spread_bps=5.0, err_bps=43.2, seed=331):
    """A planted Copenhagen series: 30 bars a day from 08:10 UTC (09:10 CET), 90 weekdays,
    efficient walk sd 40 bps a bar, bounce s, and iid vendor error; daily ohlcv from the
    efficient path's own range widened by the bounce (the 'official' range)."""
    rng = random.Random(seed)
    stem = sym.replace(".", "_")
    rows15, rowsd = [], []
    p = 0.0
    d = AS_OF - timedelta(days=130)
    days = 0
    while days < 90:
        d += timedelta(days=1)
        if d.weekday() >= 5:
            continue
        days += 1
        effs = []
        for i in range(30):
            p += rng.gauss(0.0, 0.004)
            eff = 1000.0 * math.exp(p)
            effs.append(eff)
            obs = eff * (1 + (spread_bps / 1e4 / 2) * (1 if rng.random() < 0.5 else -1))
            obs *= 1 + rng.gauss(0.0, err_bps / 1e4)
            t = datetime(d.year, d.month, d.day, 8, 10) + timedelta(minutes=15 * i)
            rows15.append(f"{t:%Y-%m-%d %H:%M},{obs:.4f}")
        lo = min(effs) * (1 - spread_bps / 2e4)
        hi = max(effs) * (1 + spread_bps / 2e4)
        rowsd.append(f"{d.isoformat()},{effs[0]:.4f},{hi:.4f},{lo:.4f},{effs[-1]:.4f},{effs[-1]:.4f},1000")
    (tmp_path / f"{stem}_15m.csv").write_text("date,value\n" + "\n".join(rows15) + "\n", encoding="utf-8")
    (tmp_path / f"{stem}_ohlcv.csv").write_text(
        "date,open,high,low,close,adjusted_close,volume\n" + "\n".join(rowsd) + "\n", encoding="utf-8")
    return str(tmp_path)


def _ledger(tmp_path, sym="PLNT.CO", stamps=(), spread=6.0, grade="D", run_on="2026-11-02"):
    series = [{"stamp": s, "md_grade": grade, "two_sided": True, "spread_bps": spread} for s in stamps]
    p = tmp_path / "quotes.jsonl"
    p.write_text(json.dumps({"symbol": sym, "run_on": run_on, "series": series}) + "\n", encoding="utf-8")
    return str(p)


# 2026-11-02 is a Monday in CET (UTC+1): 10:15 UTC stamp -> 10:00 UTC quote -> 11:00 CET.
IN_SESSION = tuple(f"2026-11-02 10:{m:02d}:00" for m in (15, 20, 25, 30, 35, 40))


def _derive(cache, ledger, sym="PLNT.CO"):
    return CC.derive_non_us_equity(sym, as_of=AS_OF, equity_rt=CONST, cache_dir=cache, quote_ledger=ledger)


def test_red_a_counted_quote_record_replaces_rolls_vendor_error(tmp_path):
    """RED on HEAD: the planted error series is charged THIN_ROLL near 100 bps although six
    in-session quotes say the spread is 6 bps."""
    cache = _write_series(tmp_path)
    d = _derive(cache, _ledger(tmp_path, stamps=IN_SESSION))
    assert d.case == "QUOTE_P90", d.basis[:300]
    assert d.round_trip * 1e4 == pytest.approx(10.0 + 6.0, abs=0.01)
    assert "replacing Roll" in d.basis


def test_green_no_record_keeps_the_as_built_roll_charge(tmp_path):
    cache = _write_series(tmp_path)
    d = _derive(cache, str(tmp_path / "absent.jsonl"))
    assert d.case == "THIN_ROLL"
    assert d.round_trip * 1e4 > 60.0


def test_green_too_few_samples_keeps_roll(tmp_path):
    cache = _write_series(tmp_path)
    d = _derive(cache, _ledger(tmp_path, stamps=IN_SESSION[:CC.MIN_QUOTE_SAMPLES - 1]))
    assert d.case == "THIN_ROLL"


def test_green_out_of_session_quotes_are_not_a_witness(tmp_path):
    """18:00 UTC = 19:00 CET, after the close: closed-market quotes never replace Roll."""
    cache = _write_series(tmp_path)
    stamps = tuple(f"2026-11-02 18:{m:02d}:00" for m in (15, 20, 25, 30, 35, 40))
    d = _derive(cache, _ledger(tmp_path, stamps=stamps))
    assert d.case == "THIN_ROLL"


def test_the_close_is_read_under_both_ends_of_ibkrs_delay_range():
    """16:40 CET + 15 min delay: a stamp at 16:54 CET (15:54 UTC) has its quote at 16:39 under a
    15-minute delay and 16:44 under 10 - inside [09:10, 16:45) either way; one at 16:56 CET would
    be 16:46 under a 10-minute delay, outside - so the reader's close is 16:40."""
    kw = CC.non_us_quote_session("GMAB.CO")
    assert kw == {"tz_name": "Europe/Copenhagen", "session": ((9, 10), (16, 40)), "delay_minutes": 15}
    assert CC.IBKR_DELAY_RANGE_MINUTES == (10, 15)


def test_lse_session_is_read_from_the_registered_calendar_not_restated():
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    vc = build_default_session_calendar().for_venue("lse")
    kw = CC.non_us_quote_session("SGLN.LSE")
    assert kw["tz_name"] == vc.timezone
    assert kw["session"][0] == (vc.open_time.hour, vc.open_time.minute)
    assert kw["session"][1] == (vc.close_time.hour, vc.close_time.minute - 5)


def test_a_venue_with_no_stated_session_reads_no_quotes(tmp_path):
    assert CC.non_us_quote_session("0700.HK") is None


def test_cl62_withhold_is_not_reopened():
    """CL-62 (ledger note fe8a297e): `.CO` keeps the UNDETERMINED withhold for daily-bar completeness."""
    from adaptive_apex.data_vendors.bar_completeness import venue_for
    assert venue_for("GMAB.CO") is None


def test_thin_roll_basis_states_containment(tmp_path):
    cache = _write_series(tmp_path)
    d = _derive(cache, str(tmp_path / "absent.jsonl"))
    assert "containment STATED, deciding nothing" in d.basis
    out, n = CC.containment("PLNT.CO", AS_OF, cache)
    assert n == 2700 and out > 0


def test_us_quote_record_is_unchanged_without_a_session(tmp_path):
    """The US reader's defaults: session_kw None reads the US regular session as before."""
    p = tmp_path / "q.jsonl"
    stamps = [f"2026-11-02 15:{m:02d}:00" for m in (15, 20, 25, 30, 35)]  # 10:00 ET minus 15 -> in RTH
    p.write_text(json.dumps({"symbol": "AMD.US", "run_on": "2026-11-02", "series": [
        {"stamp": s, "md_grade": "D", "two_sided": True, "spread_bps": 9.0} for s in stamps]}) + "\n",
        encoding="utf-8")
    q = CC.quote_record("AMD.US", AS_OF, str(p))
    assert q is not None and q.n == 5 and q.p90_bps == 9.0

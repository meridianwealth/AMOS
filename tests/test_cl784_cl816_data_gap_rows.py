"""F70 / CL-784 and CL-816 (i): a holed 24/7 series is REFUSED by name, and an
intraday tier-1 cell is NAMED by the pre-sample re-judgement rather than dropped.

Research note `research/R-F70-CL784-CL816-data-gap-rows.md`. The plants were
written before the fix and run on HEAD 55acf8da, where each RED plant fails.

CL-784. `data/BTCUSDT_1d_full.csv` has no bar for 2025-11 (one run of 30
bars, at index 2997 of 3180). Its sidecar says so and
`series.provenance.load_and_verify` reports it (`multiples_seen` (1, 31)),
but `scripts/loop_first_pass._load_btc` opened the CSV directly, so six loop
scripts read a month-holed series as whole. On a CONTINUOUS (24/7) calendar
every multiple above one is a run of missing bars, so the loader refuses and
names each run; a session calendar (weekends) is never put through this
refusal, which is why it is opt-in by the caller and not a change to
`verify_spacing`.

CL-816 (i). The ruled re-judgement is tier 1 only (R-F70-4), and
`presample_rejudge.targets_from_rows` dropped every non-1d failure with a bare
`continue`: an intraday near-miss would vanish from the list without a word,
and, if it were let through, it would be served the DAILY block of the same
instrument. It is now listed, never run, its skip naming the missing intraday
pre-sample.
"""
from __future__ import annotations

import csv
import importlib
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import provenance as pv  # noqa: E402

DAY = 86400
T0 = 1_700_000_000 - (1_700_000_000 % DAY)          # a UTC midnight


def _write_daily(tmp_path, days, name="X_1d.csv"):
    path = tmp_path / name
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ts", "open", "high", "low", "close", "volume"])
        for i in days:
            px = 100.0 + i
            w.writerow([T0 + i * DAY, px, px, px, px, 1.0])
    side = pv.sidecar_path_for(path)
    side.write_text(json.dumps({
        "schema_version": 2, "series_id": "PLANT_1D",
        "bar_interval_seconds": DAY, "timestamp_unit": "seconds",
        "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED",
        "symbol": "BTC-USD", "venue": "kraken", "source": "plant",
        "trusted_bars": len(list(days)),
    }), encoding="utf-8")
    return path


def _fp():
    return importlib.import_module("scripts.loop_first_pass")


# ═══════════════════════════════ CL-784: the holed 24/7 series

def test_RED_a_holed_continuous_series_is_refused_and_each_run_named(tmp_path):
    """THE PLANT. Days 0..19, then 25..39: one run of five missing bars."""
    path = _write_daily(tmp_path, list(range(20)) + list(range(25, 40)))
    with pytest.raises(pv.SeriesHoled) as exc:
        _fp()._load_btc(path)
    msg = str(exc.value)
    assert "5 bar(s) missing" in msg
    runs = exc.value.runs
    assert len(runs) == 1 and runs[0].bars_missing == 5
    assert runs[0].after == pv.iso_utc(T0 + 19 * DAY)
    assert runs[0].before == pv.iso_utc(T0 + 25 * DAY)


def test_TWIN_a_whole_continuous_series_loads_exactly_as_before(tmp_path):
    """Same path, no hole: the loader returns (date, close) for every bar."""
    path = _write_daily(tmp_path, list(range(40)))
    series = _fp()._load_btc(path)
    assert len(series) == 40
    assert series[0] == (pv.iso_utc(T0)[:10], 100.0)
    assert series[-1][1] == 139.0


def test_missing_runs_counts_every_run_and_nothing_else(tmp_path):
    path = _write_daily(tmp_path, [0, 1, 2, 5, 6, 10])
    prov = pv.load_provenance(path)
    runs = pv.missing_runs(pv.read_timestamps(path), prov)
    assert [r.bars_missing for r in runs] == [2, 3]
    assert pv.missing_runs(pv.read_timestamps(_write_daily(
        tmp_path, list(range(10)), name="W_1d.csv")), prov) == ()


def test_the_check_stays_opt_in_a_session_calendar_still_loads(tmp_path):
    """`load_and_verify` is unchanged: a weekend is three daily bars, never a
    defect (verify_spacing's own docstring). Only a caller that declares a
    continuous calendar refuses a multiple above one."""
    weekdays = [d for d in range(30) if (d % 7) not in (5, 6)]
    path = _write_daily(tmp_path, weekdays)
    _prov, ver = pv.load_and_verify(path)
    assert ver.multiples_seen == (1, 3)
    with pytest.raises(pv.SeriesHoled):
        pv.require_continuous(path)


def test_the_real_archive_as_held_before_the_repair_is_refused_naming_november_2025(tmp_path):
    """The archive's bytes before 2026-12-02 (2025-11 dropped from a copy): one
    run, 2025-10-31 to 2025-12-01, 30 bars, and the whole series NAMED."""
    full = _fp().BTC_ARCHIVE
    lines = full.read_text(encoding="utf-8").splitlines()
    nov = (1761955200, 1764460800)
    holed = tmp_path / full.name
    holed.write_text("\n".join([lines[0]] + [ln for ln in lines[1:]
                                             if not nov[0] <= int(ln.split(",")[0]) <= nov[1]]) + "\n",
                     encoding="utf-8")
    (tmp_path / (full.name + ".provenance.json")).write_text(
        (full.parent / (full.name + ".provenance.json")).read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(pv.SeriesHoled) as exc:
        _fp()._load_btc(holed)
    (run,) = exc.value.runs
    assert run.after.startswith("2025-10-31") and run.before.startswith("2025-12-01")
    assert run.bars_missing == 30
    assert "BTC-USD_CC_daily.csv" in str(exc.value)     # names the whole series, never splices it


def test_the_repaired_archive_loads_whole_with_november_2025():
    """D9's done-when: 2025-11 carries 30 bars from the vendor and the integrity
    check passes on the repaired series."""
    series = _fp()._load_btc()
    assert len(series) == 3210
    assert sum(1 for d, _ in series if d.startswith("2025-11-")) == 30


# ═══════════════════════════════ CL-816 (i): an intraday tier-1 cell is named

def _short(interval, near_miss=True, inst="W.US"):
    return {"instrument": inst, "family": "stoch_rsi", "interval": interval,
            "strategy_id": f"S-{interval}", "calendar_multiple": 1.5,
            "near_miss": near_miss}


class _Blk:
    state = "ELIGIBLE"
    years = 5.0


def test_RED_an_intraday_tier1_cell_is_listed_with_its_skip_named():
    from adaptive_apex.research import presample_rejudge as pr
    out = pr.targets_from_rows([_short("1h")], [], blocks={"W.US": _Blk()})
    assert len(out) == 1
    t = out[0]
    assert t["skip"] and "intraday pre-sample" in t["skip"] and "CL-816" in t["skip"]
    assert t["block"] is None          # never handed the instrument's DAILY block


def test_TWIN_a_daily_tier1_cell_is_served_as_before():
    from adaptive_apex.research import presample_rejudge as pr
    blk = _Blk()
    out = pr.targets_from_rows([_short("1d")], [], blocks={"W.US": blk})
    assert len(out) == 1 and out[0]["skip"] is None and out[0]["block"] is blk


def test_an_intraday_cell_below_tier1_stays_out_under_the_ruled_tier1_policy():
    from adaptive_apex.research import presample_rejudge as pr
    out = pr.targets_from_rows([_short("4h", near_miss=False)], [],
                               blocks={"W.US": _Blk()})
    assert out == []

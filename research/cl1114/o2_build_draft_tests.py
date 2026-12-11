"""F70 / CL-1114 (R-CL1114-1, PROVISIONAL): a corporate-action record HEAD's
readings serve RAW on an intraday series is decided by the witness's
one-session step (`split_adjust.witness_step`), placed by date; and two
latent field gaps (L1, L2). research/R-CL1114-1-located-witness.md.

Plants (RED on the base 3844c205): a raw 1.1 bonus issue on an intraday
series with a witness is applied; the seam is gone; a daily series read on
`close` gets a split reading; a `close` daily file is refused as witness.
Twins (GREEN on both): an adjusted series is not touched; a series HEAD reads
split-adjusted is never re-read; a record HEAD decides keeps its verdict; a
dividend on the record date that moves the step off the split stays raw; the
default daily path stays untouched; an `adjusted_close` witness is read."""
import json
import math
import random
from datetime import date, timedelta

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import Record

DAYS, BARS, EVENT = 160, 7, 120


def _days(n):
    d, out = date(2025, 1, 6), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _world(ratio=1.1, *, adjusted=False, hybrid=False, div_on_event=0.0, seed=7,
           second=None):
    """Raw (or adjusted; or `hybrid`: adjusted for the splits only) 7-bar
    sessions, the event at its first bar, the witness = the official close
    adjusted backward for every event after it."""
    rng = random.Random(seed)
    days = _days(DAYS)
    f = 1.0 / ratio
    ev = {EVENT: [f] + ([1.0 - div_on_event] if div_on_event else [])}
    splits = {EVENT: [f]}
    if second:
        ev.setdefault(second[0], []).append(1.0 / second[1])
        splits[second[0]] = [1.0 / second[1]]
    p, raw, close = 100.0, [], {}
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0, 0.008))
        for fac in ev.get(k, []):
            p *= fac
        for b in range(BARS):
            if b:
                p *= math.exp(rng.gauss(0, 0.004))
            raw.append((k, f"{d} {13 + b:02d}:30", p))
        close[k] = p

    def after(k, table=None):
        out = 1.0
        for kk, facs in (table or ev).items():
            if kk > k:
                for x in facs:
                    out *= x
        return out
    witness = {days[k]: close[k] * after(k) for k in range(DAYS)}
    bars = [(t, v * (after(k, splits) if hybrid else after(k) if adjusted else 1.0))
            for k, t, v in raw]
    recs = [Record("PLANT.PA", days[EVENT], "2026-12-11", f, "split", "plant", "B")]
    if second:
        recs.append(Record("PLANT.PA", days[second[0]], "2026-12-11", 1.0 / second[1],
                           "split", "plant", "B"))
    return bars, witness, recs, f"{days[EVENT]} 13:30"


def _reading(a, rec):
    return next(r for r in a.readings if r.effective_date == rec.effective_date)


def _move(series, bar):
    i = [t for t, _ in series].index(bar)
    return math.log(series[i][1] / series[i - 1][1])


# ------------------------------------------------------------------ plants (RED on base)
def test_plant_a_raw_small_bonus_issue_is_applied_at_the_event_bar():
    bars, w, recs, ev = _world(1.1)
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    r = _reading(a, recs[0])
    assert (r.verdict, r.by, r.bar) == (sa.APPLIED, sa.BY_WITNESS_STEP, ev)


def test_plant_the_seam_is_gone_from_the_served_series():
    bars, w, recs, ev = _world(1.05)
    raw_move = _move(bars, ev)
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    assert abs(raw_move - math.log(1 / 1.05)) < 0.03
    assert abs(_move(a.series, ev)) < 0.03 and abs(_move(a.series, ev)) < abs(raw_move)


def test_plant_a_daily_series_read_on_close_gets_a_split_reading(monkeypatch):
    days = _days(300)
    rng = random.Random(3)
    p, series = 50.0, []
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0, 0.01))
        if k == 250:
            p *= 0.5
        series.append((d, p))
    rec = Record("PLANT.PA", days[250], "2026-12-11", 0.5, "split", "plant", "B")
    monkeypatch.setattr(sr, "records_for", lambda s: (sr.PRESENT, [rec]))
    assert md.default_field("PLANT.PA") == "adjusted_close"
    a = md.split_adjustment("PLANT.PA", series, field="close")
    assert a is not None and a.readings[0].verdict == sa.APPLIED


def test_plant_a_close_daily_file_is_refused_as_the_witness(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "PLANT_PA_daily.csv").write_text("date,value\n2025-01-06,10.0\n", encoding="utf-8")
    (tmp_path / "PLANT_PA_daily.provenance.json").write_text(
        json.dumps({"symbol": "PLANT.PA", "field": "close"}), encoding="utf-8")
    assert sr.adjusted_daily_witness("PLANT.PA", [("2025-01-06 13:30", 10.0)]) is None


# ------------------------------------------------------------------ twins (GREEN on both)
def test_twin_an_adjusted_series_is_not_touched():
    bars, w, recs, ev = _world(1.1, adjusted=True)
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    r = _reading(a, recs[0])
    assert r.verdict != sa.APPLIED
    assert a.series == [(t, float(v)) for t, v in bars] or a.applied == 0


def test_twin_a_split_adjusted_series_with_a_second_record_is_never_re_read():
    # hybrid: adjusted for both splits, not for the dividend of |e| on the
    # event date - the step reads like a raw split; the 1.5 record, which
    # neither series moved on, reads ADJUSTED by the step and guards it
    e = abs(math.log(1 / 1.1))
    bars, w, recs, ev = _world(1.1, hybrid=True, div_on_event=1 - math.exp(-e),
                               second=(60, 1.5))
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    assert all(r.by != "witness_step" or r.verdict != sa.APPLIED for r in a.readings)


def test_stated_limit_a_single_record_hybrid_with_a_dividend_of_e_is_read_raw():
    # R-CL1114-1's stated cost (note sections 10-12): with ONE record no
    # reading separates this from a raw split. Pinned so a change to it is seen.
    e = abs(math.log(1 / 1.1))
    bars, w, recs, ev = _world(1.1, hybrid=True, div_on_event=1 - math.exp(-e))
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    r = _reading(a, recs[0])
    assert (r.verdict, r.by) == (sa.APPLIED, "witness_step")


def test_twin_a_record_head_decides_keeps_its_verdict():
    bars, w, recs, ev = _world(2.0)
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    r = _reading(a, recs[0])
    assert (r.verdict, r.by) == (sa.APPLIED, sa.BY_WITNESS)


def test_twin_a_dividend_moving_the_step_off_the_split_stays_as_head_serves_it():
    bars, w, recs, ev = _world(1.02, div_on_event=0.02)
    a = sa.adjust("PLANT.PA", bars, recs, witness=w)
    r = _reading(a, recs[0])
    assert r.by != "witness_step" or r.verdict != sa.APPLIED


def test_twin_the_default_daily_path_is_still_never_touched(monkeypatch):
    rec = Record("PLANT.PA", "2025-03-03", "2026-12-11", 0.5, "split", "plant", "B")
    monkeypatch.setattr(sr, "records_for", lambda s: (sr.PRESENT, [rec]))
    series = [(d, 10.0) for d in _days(60)]
    assert md.split_adjustment("PLANT.PA", series) is None


def test_the_adjusted_close_field_named_is_never_touched_either(monkeypatch):
    rec = Record("PLANT.PA", "2025-03-03", "2026-12-11", 0.5, "split", "plant", "B")
    monkeypatch.setattr(sr, "records_for", lambda s: (sr.PRESENT, [rec]))
    series = [(d, 10.0) for d in _days(60)]
    assert md.split_adjustment("PLANT.PA", series, field="adjusted_close") is None


def test_twin_an_adjusted_close_daily_file_is_read_as_the_witness(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "PLANT_PA_daily.csv").write_text("date,value\n2025-01-06,10.0\n", encoding="utf-8")
    (tmp_path / "PLANT_PA_daily.provenance.json").write_text(
        json.dumps({"symbol": "PLANT.PA", "field": "adjusted_close"}), encoding="utf-8")
    assert sr.adjusted_daily_witness("PLANT.PA", [("2025-01-06 13:30", 10.0)]) == {"2025-01-06": 10.0}


def test_the_step_reading_is_a_decided_by_value_and_exported():
    assert sa.BY_WITNESS_STEP in sa.DECIDED_BY
    assert "witness_step" in sa.__all__ and "BY_WITNESS_STEP" in sa.__all__

"""F70 / CL-1114, the two latent field gaps beside it (L1, L2;
research/R-CL1114-1-located-witness.md sections 4, 5 and 8). No number moves.

L1: `market_data.split_adjustment` keyed its "a daily series read on the
adjusted close is never touched" guard on the DECLARED field, so a non-US
daily series read on `close` (`get_daily`'s `foreign` path) was served raw
with no split reading at all. L2: `split_records.adjusted_daily_witness`
read the daily file without its sidecar, so a file holding `close` would be
taken as the ADJUSTED witness (HSBA.LSE, ISDE.LSE, SGLN.LSE hold one beside
an intraday series, measured 2026-12-11).

Plants (RED on the base 3844c205) and twins (GREEN on both)."""
import json
import math
import random
from datetime import date, timedelta

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.data_vendors import split_records as sr
from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import Record


def _days(n):
    d, out = date(2025, 1, 6), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _records(monkeypatch, rec):
    monkeypatch.setattr(sr, "records_for", lambda s: (sr.PRESENT, [rec]))


def test_plant_a_daily_series_read_on_close_gets_a_split_reading(monkeypatch):
    days = _days(300)
    rng = random.Random(3)
    p, series = 50.0, []
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0, 0.01))
        if k == 250:
            p *= 0.5
        series.append((d, p))
    _records(monkeypatch, Record("PLANT.PA", days[250], "2026-12-11", 0.5, "split", "plant", "B"))
    assert md.default_field("PLANT.PA") == "adjusted_close"
    a = md.split_adjustment("PLANT.PA", series, field="close")
    assert a is not None and a.readings[0].verdict == sa.APPLIED
    served = md._split_adjusted_as("PLANT.PA", series, "close")
    assert abs(math.log(served[250][1] / served[249][1])) < 0.1


def test_plant_a_close_daily_file_is_refused_as_the_witness(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "PLANT_PA_daily.csv").write_text("date,value\n2025-01-06,10.0\n", encoding="utf-8")
    (tmp_path / "PLANT_PA_daily.provenance.json").write_text(
        json.dumps({"symbol": "PLANT.PA", "field": "close"}), encoding="utf-8")
    assert sr.adjusted_daily_witness("PLANT.PA", [("2025-01-06 13:30", 10.0)]) is None


def test_twin_the_default_daily_path_is_still_never_touched(monkeypatch):
    _records(monkeypatch, Record("PLANT.PA", "2025-03-03", "2026-12-11", 0.5, "split", "plant", "B"))
    assert md.split_adjustment("PLANT.PA", [(d, 10.0) for d in _days(60)]) is None


def test_twin_the_adjusted_close_field_named_is_never_touched_either(monkeypatch):
    _records(monkeypatch, Record("PLANT.PA", "2025-03-03", "2026-12-11", 0.5, "split", "plant", "B"))
    assert md.split_adjustment("PLANT.PA", [(d, 10.0) for d in _days(60)],
                               field="adjusted_close") is None


def test_twin_an_adjusted_close_daily_file_is_read_as_the_witness(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "PLANT_PA_daily.csv").write_text("date,value\n2025-01-06,10.0\n", encoding="utf-8")
    (tmp_path / "PLANT_PA_daily.provenance.json").write_text(
        json.dumps({"symbol": "PLANT.PA", "field": "adjusted_close"}), encoding="utf-8")
    assert sr.adjusted_daily_witness("PLANT.PA", [("2025-01-06 13:30", 10.0)]) == {"2025-01-06": 10.0}


def test_twin_a_sidecar_absent_reads_as_before(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    (tmp_path / "PLANT_PA_daily.csv").write_text("date,value\n2025-01-06,10.0\n", encoding="utf-8")
    assert sr.adjusted_daily_witness("PLANT.PA", [("2025-01-06 13:30", 10.0)]) == {"2025-01-06": 10.0}

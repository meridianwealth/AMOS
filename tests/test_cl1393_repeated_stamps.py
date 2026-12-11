"""F319 / CL-1393: rows the vendor serves twice at one bar stamp.

PLANTS (RED on the writer before the build): an identical repeat is published once and counted; a
conflicting repeat publishes neither row and is listed with both values; a 5m repeat at a 15m slot's
end no longer yields two 15m bars; the declared trusted count is computed over the collapsed rows.
TWIN (GREEN before and after): a series with no repeat is published exactly as served.
"""

import json
import urllib.request

from adaptive_apex.data_vendors import market_data as md
from tests.test_market_data_eodhd_intraday import _canned

OPEN = 1789651800          # 2026-09-17 13:30 UTC, a US session open
HOUR = 3600


def _wire(tmp_path, monkeypatch, rows):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-09-16")
    monkeypatch.setattr(md, "_split_adjusted", lambda symbol, series: series)
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _canned(rows))


def _published(tmp_path, stem):
    csv_p = tmp_path / f"{stem}.csv"
    rows = [ln.split(",") for ln in csv_p.read_text(encoding="utf-8").splitlines()[1:]]
    side = json.loads(csv_p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    return rows, side


def _fetch(interval):
    return md.get_bars({"symbol": "EURGBP.FOREX"}, interval=interval, fetched_on="2026-09-17",
                       refresh=True, observed_at="2026-09-18T00:00:00Z")


def test_plant_an_identical_repeat_is_published_once_and_counted(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, [(OPEN, 1.0), (OPEN + HOUR, 2.0), (OPEN + HOUR, 2.0),
                                  (OPEN + 2 * HOUR, 3.0)])
    bars = _fetch("1h")
    rows, side = _published(tmp_path, "EURGBP_FOREX_1h")
    assert [v for _, v in bars] == [1.0, 2.0, 3.0]
    assert [r[0] for r in rows] == ["2026-09-17 13:30", "2026-09-17 14:30", "2026-09-17 15:30"]
    rep = side["repeated_stamps"]
    assert rep["identical_dropped"] == 1 and rep["conflicting_stamps"] == 0
    assert side["bars"] == 3


def test_plant_a_conflicting_repeat_keeps_neither_row_and_lists_both_values(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, [(OPEN, 1.0), (OPEN + HOUR, 2.0), (OPEN + HOUR, 2.5),
                                  (OPEN + 2 * HOUR, 3.0)])
    bars = _fetch("1h")
    rows, side = _published(tmp_path, "EURGBP_FOREX_1h")
    assert [v for _, v in bars] == [1.0, 3.0]                    # a hole, never a pick
    rep = side["repeated_stamps"]
    assert rep["conflicting_stamps"] == 1
    assert rep["conflicts"] == [["2026-09-17 14:30", [2.0, 2.5]]]


def test_plant_a_5m_repeat_at_a_slot_end_yields_one_15m_bar(tmp_path, monkeypatch):
    five = [(OPEN + 300 * i, float(i)) for i in range(9)]
    five.insert(3, five[2])                                      # 13:40, the first slot's last 5m bar
    _wire(tmp_path, monkeypatch, five)
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-09-16")
    bars = md.get_bars({"symbol": "AMD.US"}, interval="15m", fetched_on="2026-09-17",
                       refresh=True, observed_at="2026-09-18T00:00:00Z")
    stamps = [s for s, _ in bars]
    assert len(stamps) == len(set(stamps)) == 3
    _, side = _published(tmp_path, "AMD_US_15m")
    assert side["repeated_stamps"]["identical_dropped"] == 1


def test_plant_the_declared_trusted_count_is_over_the_collapsed_rows(tmp_path, monkeypatch):
    _wire(tmp_path, monkeypatch, [(OPEN, 1.0), (OPEN, 1.0), (OPEN + HOUR, 2.0)])
    _fetch("1h")
    rows, side = _published(tmp_path, "EURGBP_FOREX_1h")
    assert len(rows) == 2 and side.get("trusted_bars") == 2


def test_twin_a_series_with_no_repeat_is_published_as_served(tmp_path, monkeypatch):
    served = [(OPEN + HOUR * i, float(i)) for i in range(4)]
    _wire(tmp_path, monkeypatch, served)
    bars = _fetch("1h")
    rows, _side = _published(tmp_path, "EURGBP_FOREX_1h")
    assert [v for _, v in bars] == [0.0, 1.0, 2.0, 3.0]
    assert len(rows) == 4


def test_collapse_rule_units():
    from adaptive_apex.series import repeated_stamps as rs
    c = rs.collapse([("a", 1.0), ("a", 1.0), ("a", 1.0), ("b", 2.0), ("c", 3.0), ("c", 3.1),
                     ("d", 4.0)])
    assert c.bars == (("a", 1.0), ("b", 2.0), ("d", 4.0))
    assert (c.identical, c.conflicting) == (2, 1)
    assert c.conflicts == (("c", (3.0, 3.1)),)
    # a stamp repeated after a later one is a chronology fault (CL-1267's), not collapsed here
    c2 = rs.collapse([("a", 1.0), ("b", 2.0), ("a", 1.0)])
    assert len(c2.bars) == 3 and c2.identical == 0
    big = rs.collapse([(str(i), 0.0) for i in range(30) for _ in (0,)] +
                      [(f"x{i}", v) for i in range(30) for v in (1.0, 2.0)])
    assert big.conflicting == 30
    assert len(big.sidecar_fields()["repeated_stamps"]["conflicts"]) == rs.LISTED_CONFLICTS

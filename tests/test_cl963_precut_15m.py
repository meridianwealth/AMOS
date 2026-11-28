"""F14 / CL-963: an EODHD 15m cache written before the clock cut (CL-518) is read
as a cache MISS, re-fetched and cut by the clock, never served as if it were cut.

PLANT: a positional 15m file with an eodhd-intraday sidecar and no cut mark (the
shape of the 287 live files fetched 2026-11-10). TWIN: the same file carrying the
cut mark is served from the cache with no fetch; a 1h file (never cut) is too.
"""

import json
import urllib.request

from adaptive_apex.data_vendors import market_data as md
from tests.test_market_data_eodhd_intraday import _canned

OPEN = 1789651800          # 2026-09-17 13:30 UTC, a US session open


def _cache(tmp_path, interval, cut: bool):
    safe = "AMD_US"
    rows = ["2026-09-17 13:30,0.0", "2026-09-17 13:45,1.0", "2026-09-17 14:00,2.0"]
    path = tmp_path / f"{safe}_{interval}.csv"
    path.write_text("date,value\n" + "\n".join(rows) + "\n", encoding="utf-8")
    side = {"symbol": "AMD.US", "vendor": "eodhd-intraday", "interval": interval,
            "native_interval": "5m" if interval == "15m" else "1h", "fetched_on": "2026-09-17"}
    if cut:
        side["cut"] = "clock-v1"
    path.with_suffix(".provenance.json").write_text(json.dumps(side), encoding="utf-8")
    return path


def _wire(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "_EODHD_INTRADAY_START", "2026-09-16")
    monkeypatch.setattr(md, "_read_cached", lambda path, parse: parse(
        [dict(zip(("date", "value"), ln.split(","))) for ln in
         path.read_text(encoding="utf-8").splitlines()[1:]]))
    monkeypatch.setattr(md, "_split_adjusted", lambda symbol, series: series)
    seen = []

    def fake_urlopen(req, timeout=0):
        seen.append(req.full_url)
        return _canned([(OPEN + 300 * i, float(i)) for i in range(9)])
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return seen


def test_plant_a_precut_15m_cache_is_refetched_and_cut_by_the_clock(tmp_path, monkeypatch):
    seen = _wire(tmp_path, monkeypatch)
    path = _cache(tmp_path, "15m", cut=False)
    bars = md.get_bars({"symbol": "AMD.US", "source": "eodhd"}, interval="15m",
                       fetched_on="2026-09-17")
    assert seen and "interval=5m" in seen[0]                     # re-fetched
    assert [v for _, v in bars] == [2.0, 5.0, 8.0]               # cut by the clock
    side = json.loads(path.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    assert side.get("cut") == "clock-v1"


def test_twin_a_cut_15m_cache_is_served_from_the_cache(tmp_path, monkeypatch):
    seen = _wire(tmp_path, monkeypatch)
    _cache(tmp_path, "15m", cut=True)
    bars = md.get_bars({"symbol": "AMD.US", "source": "eodhd"}, interval="15m",
                       fetched_on="2026-09-17")
    assert seen == [] and [v for _, v in bars] == [0.0, 1.0, 2.0]


def test_a_1h_cache_is_never_judged_precut(tmp_path):
    path = _cache(tmp_path, "1h", cut=False)
    assert md._precut_15m(path, "1h") is False
    assert md._precut_15m(_cache(tmp_path, "15m", cut=False), "15m") is True
    (tmp_path / "AMD_US_15m.provenance.json").unlink()
    assert md._precut_15m(tmp_path / "AMD_US_15m.csv", "15m") is False   # no sidecar: not judged here

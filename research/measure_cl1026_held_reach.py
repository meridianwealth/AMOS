"""F03 / CL-1026 (session A1, 2026-12-02): the second reader of `_ohlcv`
closes. `series/adjusted_source.resolve` (the held book's reader, CL-279)
picks the newest adjusted file and on a tie the `_ohlcv` one. For each series
measure_cl1026_reach.py finds, which file does it choose on the live cache?
Read-only. Usage: py -3.14 research/measure_cl1026_held_reach.py <root>"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from adaptive_apex.series import adjusted_source as a
cache = pathlib.Path(sys.argv[1]) / "data" / "cache"
for stem in ["ARB-USD_CC", "ATLCY_US", "DNPLY_US", "DOGE-USD_CC", "FERG_US",
             "IMPUY_US", "LTC-USD_CC", "NOVO-B_CO", "XRP-USD_CC"]:
    r = a.resolve(stem, cache)
    c = r.chosen
    print(stem, "->", pathlib.Path(c.path).name if c else None, "|", r.state, "|", len(r.rows), "rows |", r.reason[:110])

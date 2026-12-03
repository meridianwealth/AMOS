"""F103 / CL-807 (session A9, 2026-12-03; PROVISIONAL on R-CL807 O5):
plants (RED on the code before the build) and their twins (GREEN on both).

(c) the staleness reading at the JUDGING day, threaded to the gate, its
    promotion to GATING HELD for the ruling;
(a) the gate's sidecar is the one served WITH the series (CL-359's joint
    read), and the census names every sidecar reader outside the door;
(b) data_vendors/storage.py is declared dormant and a new importer fails.

Research: research/R-CL807-cache-readers-and-staleness.md (sections 5, 10-16).
"""
from __future__ import annotations

import ast
import json
import pathlib

import pytest

from adaptive_apex.research import data_defects as dd

J = "2026-11-25"                      # a Wednesday, US venues open


def _sidecar(fetched_on: str, last: str, symbol: str = "AAA.US") -> dict:
    return {"symbol": symbol, "vendor": "eodhd", "interval": "1d",
            "fetched_on": fetched_on, "last": last}


# ---------------------------------------------------------------- (c)

def test_a_never_refetched_cache_is_stale_at_the_judging_day():
    """PLANT: fetched 40 days before J with its last bar that day. At fetch it
    reads fresh (O4's break, note section 8); at J it is refused."""
    sc = _sidecar("2026-10-16", "2026-10-16")
    assert dd.staleness(sc).value == 0.0                     # the defect, kept as the default
    got = dd.staleness(sc, as_of=J)
    assert got.value is not None and got.value > 0, got
    assert f"at {J}" in got.detail


def test_a_fresh_cache_is_fresh_at_the_judging_day():
    """TWIN: fetched on J with the previous session's bar: no excess."""
    got = dd.staleness(_sidecar(J, "2026-11-24"), as_of=J)
    assert got.value == 0.0, got


def test_a_judging_day_before_the_fetch_is_unmeasurable_never_fresh():
    got = dd.staleness(_sidecar("2026-11-27", "2026-11-26"), as_of=J)
    assert got.value is None and "UNMEASURABLE" in got.why


# Dated edit, 2026-12-03 (session A9): `test_the_gate_reads_staleness_at_the_day_it_is_given_and_stays_shadow`
# RETIRED by function identity. It pinned the promotion HELD while R-CL807-1 was unruled; Hussain
# ruled "yes" (ledger addendum 1590) and the config flip landed with this edit. Its successor
# below proves the same reading GATES.
_CLOSES = [(f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", 100.0 + i) for i in range(280)]


def _decide(sidecar, as_of=None):
    from adaptive_apex.research import data_gate as dg
    from adaptive_apex.research import gate_authority as ga
    return dg.decide(instrument="AAA@1d", symbol="AAA.US", interval="1d",
                     dated_closes=_CLOSES, window_bars=60, interval_seconds=86400,
                     registry=ga.load("."), sidecar=sidecar, as_of=as_of)


def test_the_ruled_staleness_check_gates_at_every_interval_beside_the_30_day_backstop():
    from adaptive_apex.research import gate_authority as ga
    reg = ga.load(".")
    for iv in ("15m", "1h", "4h", "8h", "1d"):
        assert reg.spec("stale_missing_bars").state_at(iv)[0] == ga.GATING, iv
        assert reg.spec("stale_age_days").state_at(iv)[0] == ga.GATING, iv


def test_a_never_refetched_series_is_refused_at_the_judging_day():
    """PLANT (RED before the flip: the reading only recorded): the gate
    REFUSES on the missing-bars check at J."""
    d = _decide(_sidecar("2026-10-16", "2026-10-16"), as_of=J)
    assert d.refused_by is not None, [f.check for f in d.findings if f.breach]
    assert d.refused_by.check in ("stale_missing_bars", "stale_age_days")
    assert any(f.check == "stale_missing_bars" and f.breach and f.state == "GATING"
               for f in d.findings)


def test_a_fresh_series_is_not_refused_by_the_staleness_check():
    """TWIN: fetched on J with the previous session's bar."""
    d = _decide(_sidecar(J, "2026-11-24"), as_of=J)
    f = next(x for x in d.findings if x.check == "stale_missing_bars")
    assert f.breach is False
    assert d.refused_by is None or d.refused_by.check != "stale_missing_bars"


def test_the_creation_gate_threads_its_run_day_into_the_gate():
    src = pathlib.Path("adaptive_apex/research/creation_gate.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "_gate_instrument")
    call = next(n for n in ast.walk(fn) if isinstance(n, ast.Call)
                and getattr(n.func, "attr", None) == "decide")
    kw = {k.arg: ast.unparse(k.value) for k in call.keywords}
    assert kw.get("as_of") == "run_on", kw


# ---------------------------------------------------------------- (a)

@pytest.fixture
def _cache(tmp_path):
    from adaptive_apex.data_vendors import market_data as md
    cache = tmp_path / "data" / "cache"
    cache.mkdir(parents=True)
    csv = cache / "AAA_US_daily.csv"
    csv.write_text("date,value\n2026-11-24,1\n", encoding="utf-8")
    csv.with_suffix(".provenance.json").write_text(
        json.dumps(_sidecar("2026-11-27", "2026-11-26")), encoding="utf-8")
    keys = [str(csv), str(csv.resolve())]
    yield tmp_path, csv, md
    for k in keys:
        md._SERVED_SIDECAR.pop(k, None)


def test_the_gate_reads_the_record_served_with_its_series(_cache):
    """PLANT: the door served the series with a record fetched 11-24; a later
    publish left 11-27 on disk. The gate judges the served series, so it owes
    the served record (CL-359), not whatever is on disk now."""
    from adaptive_apex.research import creation_gate as cg
    root, csv, md = _cache
    md._SERVED_SIDECAR[str(csv.resolve())] = json.dumps(_sidecar("2026-11-24", "2026-11-21"))
    got = cg._sidecar(str(root), csv.name)
    assert got["fetched_on"] == "2026-11-24", got


def test_a_series_not_served_here_reads_the_pair_on_disk(_cache):
    """TWIN: nothing served in this process: the record on disk, read under
    the pair lock."""
    from adaptive_apex.research import creation_gate as cg
    root, csv, _md = _cache
    assert cg._sidecar(str(root), csv.name)["fetched_on"] == "2026-11-27"


@pytest.mark.parametrize("src,joint,n", [
    ('def f(p):\n    sc, _ = pv.resolve_sidecar(p)\n    return read_shared_text(sc)\n', False, 1),  # plant
    ('def f(p):\n    ok, t = md.served_sidecar(p)\n    sc, _ = pv.resolve_sidecar(p)\n'
     '    return t or read_shared_text(sc)\n', True, 1),                                           # twin
    ('def f(p):\n    with pair_lock(p):\n        return load_provenance(p)\n', True, 1),
    ('def f(p):\n    side = p.with_suffix(".provenance.json")\n    return read_shared_text(side)\n', False, 1),
    ('def f(p):\n    return read_shared_text(p)\n', None, 0),                                      # no sidecar
])
def test_the_pair_axis_on_plants_and_twins(src, joint, n):
    from adaptive_apex.governance import cache_reader_census as C
    got = C.pair_sites(src, "m.py")
    assert len(got) == n, got
    if n:
        assert got[0]["joint"] is joint
    assert C.pair_sites(src, C._DOOR_FILE) == []                  # the door is never a site


def test_a_plain_open_of_a_resolved_sidecar_is_a_cache_read():
    """PLANT for the CL-351 census: a sidecar resolved through resolve_sidecar
    names no cache token; before CL-807 it was invisible (adjusted_source)."""
    from adaptive_apex.governance import cache_reader_census as C
    plant = 'def f(path):\n    side, _ = pv.resolve_sidecar(path)\n    with open(side) as fh:\n        return fh.read()\n'
    twin = 'def f(path):\n    side, _ = pv.resolve_sidecar(path)\n    return read_shared_text(side)\n'
    assert [s["kind"] for s in C.read_sites(plant, "m.py")] == ["PLAIN"]
    assert [s["kind"] for s in C.read_sites(twin, "m.py")] == ["SHARED"]


def test_no_standing_loop_reads_a_sidecar_apart_from_its_pair_undeclared():
    from adaptive_apex.governance import cache_reader_census as C
    r = C.census()
    assert r["findings"] == [], [(s["file"], s["line"], s["text"]) for s in r["findings"]]
    assert r["pair_findings"] == [], [(s["file"], s["fn"], s["line"]) for s in r["pair_findings"]]
    assert r["pair_stale"] == [], r["pair_stale"]
    assert any(s["joint"] for s in r["pair_sites"])


# ---------------------------------------------------------------- (b)

def test_a_new_importer_of_the_dormant_store_is_named(tmp_path):
    """PLANT: a script imports storage; TWIN: tests may, and the module may
    import its own package."""
    from adaptive_apex.governance import cache_reader_census as C
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "x.py").write_text(
        "from adaptive_apex.data_vendors.storage import store_bars\n", encoding="utf-8")
    pkg = tmp_path / "adaptive_apex" / "data_vendors"
    pkg.mkdir(parents=True)
    (pkg / "y.py").write_text("from . import storage\n", encoding="utf-8")
    (pkg / "z.py").write_text("from .base import CanonicalBar\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "t.py").write_text(
        "from adaptive_apex.data_vendors import storage\n", encoding="utf-8")
    got = sorted(f["file"] for f in C.dormant_importers(tmp_path))
    assert got == ["adaptive_apex/data_vendors/y.py", "scripts/x.py"], got


def test_the_dormant_store_has_no_importer_in_the_code():
    from adaptive_apex.governance import cache_reader_census as C
    assert C.dormant_importers() == []
    doc = __import__("adaptive_apex.data_vendors.storage", fromlist=["x"]).__doc__
    assert "DORMANT" in doc

"""F355 / CL-1481, CL-1482: the per-scope verification gate reaches every adapter handle, not only market_data.

The planted run of research/R-CL1481-CL1482-verification-gate-reach.md ("Simulation"). P1-P7 are written
before the fix and run RED on HEAD 392e9afe: the four hand-run scripts pass the bypass, the aux producers
hold an adapter the per-scope gate never sees, so `aux` is neither recorded nor enforceable, and no aux
vintage row carries a state. Twins T1-T3 are the same paths, healthy. The vendor is stubbed; nothing is
fetched, and every write goes to a temporary root.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import pathlib
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FOUR = ("scripts/fetch_and_screen_named_instruments.py", "scripts/fetch_constituent_volume.py",
        "scripts/fetch_crypto_universe.py", "scripts/fetch_extended_panel.py")
NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)

# Dated 2026-12-21 (session A5, at amos-assistant's word): b6d71064 landed these plants before their fix,
# which waits on the F355 claim (aux_feeds.py and breadth_pit_feed.py are held by A15/F47). Each node RED on
# HEAD code is xfail(strict=True) until the fix lands; the fix commit removes these marks.
_AWAITS = pytest.mark.xfail(strict=True, reason="fix awaits F355 claim (aux_feeds/breadth_pit_feed held by A15/F47)")


class _Bar:
    def __init__(self, d, v):
        self.date, self.close, self.adjusted_close = d, v, v
        self.open = self.high = self.low = v
        self.volume = 1000.0


class _FakeAdapter:
    built = []
    asked = []

    def __init__(self, api_key=None, verification_registry=None, bypass_verification_gate=False, **_):
        _FakeAdapter.built.append((verification_registry is not None, bypass_verification_gate))

    def fetch_ohlcv(self, symbol, start, end, interval="d", expect_delisting=False):
        _FakeAdapter.asked.append(symbol)
        n = max(0, min((end - start).days + 1, 700))      # the newest 700 days of the window
        first = end - timedelta(days=n - 1)
        return [_Bar(first + timedelta(days=i), 100.0 + i * 0.01) for i in range(n)]

    def vendor_name(self):
        return "fake"


@pytest.fixture
def fake_vendor(monkeypatch):
    import adaptive_apex.data_vendors.eodhd_adapter as ea
    monkeypatch.setattr(ea, "EodhdAdapter", _FakeAdapter)
    monkeypatch.setenv("EODHD_API_KEY", "test-key")
    _FakeAdapter.built, _FakeAdapter.asked = [], []
    return _FakeAdapter


def _keyword_true(rel, name):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    return [n.value.lineno for n in ast.walk(tree)
            if isinstance(n, ast.keyword) and n.arg == name
            and isinstance(n.value, ast.Constant) and n.value.value is True]


def _breadth_root(tmp_path):
    """A temporary root holding a two-name constituent file and a stub TRIN builder."""
    aux = tmp_path / "data" / "aux"
    aux.mkdir(parents=True)
    (aux / "constituent_volume.csv").write_text(
        "symbol,date,volume,adjusted_close\nAAA,2026-12-17,10,1.0\nBBB,2026-12-17,20,2.0\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "build_breadth_series.py").write_text(
        "def main(volume=None, out=None, **_):\n    return 0\n", encoding="utf-8")
    return tmp_path


# -- CL-1481: the hand-run scripts -------------------------------------------------------------------

@_AWAITS
def test_plant_p1_no_script_but_the_sample_pull_passes_the_bypass():
    hits = []
    for p in sorted((ROOT / "scripts").glob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        if rel == "scripts/eodhd_sample_pull_verification.py":
            continue                                    # the sanctioned use: this run IS the verification
        hits += [f"{rel}:{ln}" for ln in _keyword_true(rel, "bypass_verification_gate")]
    assert hits == [], hits


@_AWAITS
def test_plant_p2_every_adapter_is_built_on_the_logged_record():
    """Every `EodhdAdapter(` call outside the sample pull is the production builder's or the scoped
    script builder's; the four scripts and the breadth rebuild reach the vendor through `script_adapter`."""
    allowed = {"scripts/eodhd_sample_pull_verification.py", "adaptive_apex/data_vendors/market_data.py",
               "adaptive_apex/data_vendors/verification_gate.py",
               # no production caller; its empty registry refuses every fetch (`build_default_vendor_registry`)
               "adaptive_apex/data_vendors/default_registry.py"}
    hits = []
    for base in ("scripts", "adaptive_apex", "tools"):
        for p in sorted((ROOT / base).rglob("*.py")):
            rel = p.relative_to(ROOT).as_posix()
            if rel in allowed or "__pycache__" in rel:
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "EodhdAdapter":
                    hits.append(f"{rel}:{n.lineno}")
    assert hits == [], hits
    for rel in FOUR + ("scripts/rebuild_breadth_pit.py",):
        assert "script_adapter(" in (ROOT / rel).read_text(encoding="utf-8"), rel


def _load_script(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@_AWAITS
def test_plant_p5_the_extended_panel_sidecar_names_its_scope(fake_vendor, tmp_path, monkeypatch):
    mod = _load_script("scripts/fetch_extended_panel.py", "_f355_fetch_extended_panel")
    start = date(2024, 1, 1)
    panel = [(str(start + timedelta(days=i)), 100.0 + i * 0.01) for i in range(700)]

    class _RS:
        @staticmethod
        def load_prices():
            return None

        @staticmethod
        def series_for(_panel, tickers):
            return {tickers[0]: panel}
    monkeypatch.setattr(mod, "rs", _RS)
    monkeypatch.setattr(mod, "OUTDIR", tmp_path)
    monkeypatch.setattr(mod, "STARTS", {"SPY": start})
    monkeypatch.setattr(mod, "END", start + timedelta(days=699))
    monkeypatch.setattr(mod, "_env_key", lambda: "test-key")
    monkeypatch.setattr(sys, "argv", ["fetch_extended_panel.py", "--fetched-on", "2026-12-21"])
    mod.main()
    side = json.loads((tmp_path / "SPY_eod_adjusted.provenance.json").read_text(encoding="utf-8"))
    v = side["verification"]
    assert v["state"] == "VERIFIED", v
    (only,) = v["scopes"]
    assert only["scope"] == "us_eod" and "eodhd_sample_pull_verification_2026-08-21.md" in only["log_ref"]
    assert fake_vendor.built and all(reg and not byp for reg, byp in fake_vendor.built)


# -- CL-1482: the aux feeds ---------------------------------------------------------------------------

@_AWAITS
def test_plant_p3_a_breadth_refresh_records_the_aux_scope(fake_vendor, tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import aux_feeds as AF
    root = _breadth_root(tmp_path)
    res = AF.produce_breadth(str(root), NOW)
    assert res["rows_added"] + res.get("restated", 0) > 0, res
    v = res["verification"]
    assert v["state"] == "UNVERIFIED" and [s["scope"] for s in v["scopes"]] == ["aux"], v
    # and the vintage row refresh_due writes carries it (a fresh root: the first is already current)
    root = _breadth_root(tmp_path / "second")
    (root / "data" / "aux" / "breadth_series.csv").write_text("date,x\n2026-12-18,1\n", encoding="utf-8")
    monkeypatch.setattr(AF, "FEEDS", (AF.Feed("breadth", AF.FILES["breadth"][0], AF.produce_breadth, 4),))
    monkeypatch.setattr(AF, "due", lambda feed, r, now: (True, "planted"))
    AF.refresh_due(str(root), NOW)
    rows = [json.loads(x) for x in (root / AF.VINTAGES).read_text(encoding="utf-8").splitlines() if x.strip()]
    assert rows and rows[-1]["verification"]["scopes"][0]["scope"] == "aux", rows[-1]


@_AWAITS
def test_plant_p4_an_enforced_aux_scope_refuses_the_breadth_fetch(fake_vendor, tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import aux_feeds as AF
    from adaptive_apex.data_vendors import verification_gate as vg
    monkeypatch.setattr(vg, "ENFORCED_SCOPES", frozenset({"aux"}))
    root = _breadth_root(tmp_path)
    res = AF.produce_breadth(str(root), NOW)
    assert res["rows_added"] == 0 and res["failed"] == 2, res
    assert all("VendorVerificationAbsent" in why for why in res["failed_sample"].values()), res
    assert fake_vendor.asked == []                      # refused before the vendor is asked


@_AWAITS
def test_plant_p6_a_reader_gets_the_newest_vintage_state(tmp_path):
    from adaptive_apex.data_vendors import aux_feeds as AF
    p = tmp_path / AF.VINTAGES
    p.parent.mkdir(parents=True)
    old = {"t": "2026-12-20T00:00:00+00:00", "feed": "breadth", "digest": "a"}
    p.write_text(json.dumps(old) + "\n", encoding="utf-8")
    state, why = AF.verification_of(str(tmp_path), "breadth")
    assert state is None and "before F355" in why
    new = dict(old, t="2026-12-21T00:00:00+00:00", digest="b",
               verification={"state": "UNVERIFIED", "scopes": [{"scope": "aux", "state": "UNVERIFIED"}]})
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(new) + "\n")
    state, why = AF.verification_of(str(tmp_path), "breadth")
    assert state["state"] == "UNVERIFIED" and "b" in why
    assert AF.verification_of(str(tmp_path), "onchain")[0] is None


@_AWAITS
def test_plant_p7_etf_and_leaders_record_every_input_scope(tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import aux_feeds as AF
    from adaptive_apex.data_vendors import market_data as md
    monkeypatch.setattr(md, "get_daily_ohlcv", lambda spec, **k: [("2026-12-18", 1, 1, 1, 1, 1, 10.0)])
    monkeypatch.setattr(md, "get_daily", lambda spec, **k: [("2026-12-18", 1.0)])
    (tmp_path / "data" / "aux").mkdir(parents=True)
    res = AF.produce_etf_and_leaders(str(tmp_path), NOW)
    v = res["verification"]
    scopes = {s["scope"]: s["state"] for s in v["scopes"]}
    assert scopes.get("us_eod") == "VERIFIED" and scopes.get("crypto") == "UNVERIFIED", scopes
    assert v["state"] == "UNVERIFIED"                   # the weakest input, never a collapsed VERIFIED


# -- twins ------------------------------------------------------------------------------------------

def test_twin_t1_with_nothing_enforced_breadth_writes_its_rows(fake_vendor, tmp_path):
    from adaptive_apex.data_vendors import aux_feeds as AF
    from adaptive_apex.data_vendors import verification_gate as vg
    assert vg.ENFORCED_SCOPES == frozenset()
    root = _breadth_root(tmp_path)
    res = AF.produce_breadth(str(root), NOW)
    assert res["failed"] == 0, res
    assert sorted(set(fake_vendor.asked)) == ["AAA", "BBB"]
    # both names are written through 2026-12-21, whether appended or read whole (F47 / CL-1499's policy)
    held = (root / "data" / "aux" / "constituent_volume.csv").read_text(encoding="utf-8").splitlines()[1:]
    newest = {}
    for line in held:
        sym, d = line.split(",")[:2]
        newest[sym] = max(newest.get(sym, ""), d)
    assert newest == {"AAA": "2026-12-21", "BBB": "2026-12-21"}, newest


@_AWAITS
def test_twin_t2_an_unfixed_scope_reads_the_symbol_and_an_enforced_verified_scope_fetches(fake_vendor, monkeypatch):
    from adaptive_apex.data_vendors import verification_gate as vg
    monkeypatch.setattr(vg, "ENFORCED_SCOPES", frozenset({"us_eod"}))
    ad = vg.script_adapter("test-key")
    bars = ad.fetch_ohlcv("NVDA.US", date(2026, 12, 1), date(2026, 12, 3))
    assert len(bars) == 3
    rec = ad.verification()
    assert rec["state"] == "VERIFIED" and rec["scopes"][0]["scope"] == "us_eod", rec


@_AWAITS
def test_twin_t3_other_attributes_pass_through(fake_vendor):
    from adaptive_apex.data_vendors import verification_gate as vg
    ad = vg.script_adapter("test-key", scope="aux")
    assert ad.vendor_name() == "fake"
    assert ad.verification() == {"vendor": "eodhd", "state": None, "scopes": [],
                                 "why": "no fetch made through this handle"}

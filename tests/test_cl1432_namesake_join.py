"""F336 / CL-1432 — the three table joins outside `attention_order` key a
fabric row by the creation symbol exactly, never by a base cut at the last
".". PLANTS are RED on the pre-build joins (each `_bare` cut made
"ASML.US" and "ASML.AS" one key) and GREEN after; TWINS walk the same path
with a healthy spelling and pass on both.

World chosen a priori (R1): the seven cross-exchange namesakes in the live
universe snapshot of 2026-12-11 (ASML, AZN, BHP, RIO, ROP, SAP, SU; research
note R-CL1432-namesake-join.md) are represented here by ASML.US / ASML.AS.
"""

from __future__ import annotations

import json

from adaptive_apex.prospecting import creation_universe_sync as cus
from adaptive_apex.prospecting import handoff as ho
from adaptive_apex.prospecting import vindication_arms as va
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.research import creation_feedback as cf
from adaptive_apex.research import trial_registry as tr

BASIS = "CL-1432 plant world, chosen a priori"
NL = chr(10)


def _stamps(label, liq="tier1", spread="tight"):
    return {"timeframe_labels": {"1d": {"label": label}},
            "liquidity_tier": liq, "spread_tier": spread}


def _pool(tmp_path, spawns):
    pool = tmp_path / "pool.jsonl"
    pool.write_text("".join(json.dumps(tr.Trial(
        trial_id=f"EP-{sid}", date="2026-12-01",
        trial_type=tr.TrialType.EPISODE, basis=BASIS, strategy_id=sid,
        instrument_bar_size=f"{inst} 1d").as_row(tr.TrialEvent.REGISTERED)) + NL
        for sid, inst in spawns), encoding="utf-8")
    return pool


def _handoffs(tmp_path, spawns, rows, nodes):
    led = FabricLedger(tmp_path / "led.jsonl")
    rep = ho.sync(ledger=led, on="2026-12-02", tick="t1",
                  pool_path=_pool(tmp_path, spawns), table_rows=rows,
                  snapshot_nodes=nodes)
    got = {e.strategy_id: e for e in FabricLedger.read_all(led.path)
           if e.stage == "hand_off"}
    return rep, got


# ------------------------------------------------------------ prior_order

def test_plant_prior_order_namesakes_read_their_own_stamps():
    rows = [{"instrument": "ASML.US", "venue": "ibkr",
             "stamps": _stamps("SUITABLE")},
            {"instrument": "ASML.AS", "venue": "ibkr",
             "stamps": _stamps("UNSUITABLE")}]
    cells = [{"symbol": "ASML.AS"}, {"symbol": "ASML.US"}]
    ordered, moved, _ = cf.prior_order(cells, rows)
    assert [c["symbol"] for c in ordered] == ["ASML.US", "ASML.AS"]
    assert moved == 2


def test_plant_prior_order_off_table_listing_stays_unmeasured():
    rows = [{"instrument": "ASML.US", "venue": "ibkr",
             "stamps": _stamps("SUITABLE")}]
    _, moved, labels = cf.prior_order([{"symbol": "ASML.AS"}], rows)
    assert moved == 0
    assert any(k.startswith("no stamps") for k in labels)


def test_twin_prior_order_exact_and_crypto_spellings_match():
    rows = [{"instrument": "SONY.US", "venue": "ibkr",
             "stamps": _stamps("SUITABLE")},
            {"instrument": "BTC-USD", "venue": "kraken",
             "stamps": _stamps("SUITABLE")}]
    cells = [{"symbol": "SONY.US"}, {"symbol": "BTC-USD.CC"},
             {"symbol": "BTC-USD"}]
    _, moved, _ = cf.prior_order(cells, rows)
    assert moved == 3


# ---------------------------------------------------------------- handoff

def test_plant_handoff_off_table_namesake_is_not_handed_down(tmp_path):
    rep, got = _handoffs(
        tmp_path, [("S1", "ASML.AS")],
        [{"instrument": "ASML.US", "venue": "ibkr", "stamps": _stamps("SUITABLE")}],
        [{"instrument": "ASML.US", "venue": "ibkr", "patch_id": "eq/US/semis"},
         {"instrument": "ASML.AS", "venue": "ibkr", "patch_id": "eq/NL/semis"}])
    assert got == {}
    assert rep["not_on_table"] == 1


def test_plant_handoff_namesake_carries_its_own_class_and_patch(tmp_path):
    rows = [{"instrument": "ASML.US", "venue": "ibkr",
             "stamps": _stamps("SUITABLE", "tier1", "tight")},
            {"instrument": "ASML.AS", "venue": "ibkr",
             "stamps": _stamps("SUITABLE", "tier3", "wide")}]
    nodes = [{"instrument": "ASML.US", "venue": "ibkr", "patch_id": "eq/US/semis"},
             {"instrument": "ASML.AS", "venue": "ibkr", "patch_id": "eq/NL/semis"}]
    _, got = _handoffs(tmp_path, [("S1", "ASML.AS"), ("S2", "ASML.US")],
                       rows, nodes)
    assert va.class_at_handdown(got["S1"].findings) == "tier3|wide"
    assert va.class_at_handdown(got["S2"].findings) == "tier1|tight"
    assert got["S1"].patch_id == "eq/NL/semis"
    assert got["S2"].patch_id == "eq/US/semis"


def test_twin_handoff_exact_and_legacy_crypto_spellings(tmp_path):
    rows = [{"instrument": "SONY.US", "venue": "ibkr", "stamps": _stamps("SUITABLE")},
            {"instrument": "BTC-USD", "venue": "kraken", "stamps": _stamps("SUITABLE")}]
    nodes = [{"instrument": "SONY.US", "venue": "ibkr", "patch_id": "eq/JP/tech"},
             {"instrument": "BTC-USD", "venue": "kraken", "patch_id": "crypto/spot/l1"}]
    rep, got = _handoffs(tmp_path, [("S1", "SONY.US"), ("S2", "BTC-USD.CC"),
                                    ("S3", "BTC-USD")], rows, nodes)
    assert set(got) == {"S1", "S2", "S3"}
    assert got["S2"].patch_id == got["S3"].patch_id == "crypto/spot/l1"


# ------------------------------------------------------- vindication_arms

def _snapshot(tmp_path, nodes):
    d = tmp_path / "prospecting"
    d.mkdir()
    (d / "universe_u-2026-12-01.json").write_text(json.dumps({"nodes": nodes}),
                                                  encoding="utf-8")
    return va._Patches(d)


def test_plant_vindication_patch_is_not_read_across_namesakes(tmp_path):
    p = _snapshot(tmp_path, [{"instrument": "ASML.US", "venue": "ibkr",
                              "asset_class": "equity", "market": "US",
                              "segment": "semis"}])
    assert p.of("ASML.AS", "2026-12-02") is None


def test_twin_vindication_patch_exact_and_crypto(tmp_path):
    p = _snapshot(tmp_path, [
        {"instrument": "ASML.US", "venue": "ibkr", "asset_class": "equity",
         "market": "US", "segment": "semis"},
        {"instrument": "BTC-USD", "venue": "kraken", "asset_class": "crypto",
         "market": "spot", "segment": "l1"}])
    assert p.of("ASML.US", "2026-12-02") == "equity/US/semis"
    assert p.of("BTC-USD.CC", "2026-12-02") == "crypto/spot/l1"
    assert p.of("BTC-USD", "2026-12-02") == "crypto/spot/l1"


# -------------------------------------------------- the one spelling rule

def test_twin_row_symbols_never_cut_to_a_base():
    assert cus.row_symbols("ASML.US", "ibkr") == ["ASML.US"]
    assert cus.row_symbols("BTC-USD", "kraken") == ["BTC-USD.CC"]
    assert cus.row_symbols("TAB.US", None) == ["TAB.US", "TAB.US.CC"]
    assert cus.spawn_symbols("ASML.AS") == ["ASML.AS"]
    assert cus.spawn_symbols("BTC-USD") == ["BTC-USD", "BTC-USD.CC"]
    assert cus.lookup({"ASML.US": 1}, "ASML.AS") is None


def test_no_base_cut_left_in_the_three_joins():
    import inspect
    for mod in (cf, ho, va):
        assert "def _bare" not in inspect.getsource(mod), mod.__name__

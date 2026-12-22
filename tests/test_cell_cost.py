"""F10 `LOOP-COST-INPUT` (fault rows CL-17 and CL-06): what a creation cell is
charged, and whether the order edge can price it.

`adaptive_apex/research/cell_cost.py` carries the rules and
`research/R-F10-loop-cost-input.md` the evidence. The MC gate is
`scripts/mc_f10_cost_input.py`; these tests pin the behaviour, the gate
measures it on the estate's own stores and on planted worlds.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.research import cell_cost as cc
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
ON = "2026-10-12"


def _loop_unregistered():
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if "data" in _SANDBOX:          # F166: the stage's stores, inside this test's scratch
        from adaptive_apex.research.loop_sandbox import redirect_loop_paths
        redirect_loop_paths(mod, _SANDBOX["data"])
    return mod


_SANDBOX: dict = {}


@pytest.fixture(autouse=True)
def _stage_sandbox(tmp_path_factory):
    """F166 (CL-387, CL-389): every test here that drives `prepare_instrument`
    does so with the loop module's stores AND station 1's own stores moved into
    a scratch of its own, and the gate's cached context dropped, so no test writes the
    live `data/loop_state` and no earlier test decides where a later one writes."""
    from adaptive_apex.research.loop_sandbox import station_one_stores
    _SANDBOX["data"] = tmp_path_factory.mktemp("stage") / "data"   # never the test's own tmp_path
    try:
        with station_one_stores(_SANDBOX["data"]):
            yield
    finally:
        _SANDBOX.clear()


# ───────────────────────────────────────── the registry leg IS T2's oracle

@pytest.mark.parametrize("sym,price", [
    ("AMD.US", 160.0), ("CHFZAR.FOREX", None), ("BTC-USD.CC", None)])
def test_a_registered_instrument_is_priced_exactly_as_T2_prices_it(sym, price):
    """One oracle: creation's figure and T2's all-in figure are the same
    number at the same notional, because creation asks T2's function."""
    got = cc.registry_cost(sym, as_of=ON, share_price_usd=price)
    d = resolve_cost_dial(instrument=sym, on=ON,
                          notional_usd=cc.CREATION_NOTIONAL_USD,
                          share_price_usd=price)
    assert isinstance(d, CostDial)
    assert got.priced
    assert got.round_trip * 1e4 == pytest.approx(d.at_notional["total_round_trip_bps"])
    assert got.schedule and got.reason == "" and got.absence_note == ""


def test_an_unregistered_instrument_is_NOT_priced_and_says_T2_will_refuse_it():
    got = cc.registry_cost("ABBN.SW", as_of=ON)
    assert not got.priced and got.round_trip is None
    assert "ABBN.SW" in got.reason
    assert "T2 CANNOT PRICE" in got.absence_note


def test_a_per_share_schedule_without_a_price_is_not_priced_and_never_zero():
    got = cc.registry_cost("AMD.US", as_of=ON, share_price_usd=None)
    assert not got.priced and got.round_trip is None
    assert "PER SHARE" in got.reason


def test_the_creation_notional_is_the_one_the_gate_adopted():
    """The figure is DERIVED by the gate's pre-registered rule; if the gate's
    adopted option moves, this constant must be re-derived, not edited."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_f10_cost_input as gate
    assert gate.ADOPTED_NOTIONAL_OPTION == "usd_5000"
    assert cc.CREATION_NOTIONAL_USD == 5000.0


# ───────────────────────────────────────── the asset class, never the bucket

@pytest.mark.parametrize("sym,via,want", [
    ("AUDCAD.FOREX", None, "fx"),            # 125 fx pairs sit in equities_singles
    ("DOGE-USD.CC", None, "crypto"),          # Group B crypto sits in research_only
    ("XAUUSD.FOREX", "GLD.US / SGLN.L / PHYS.US", "equity"),   # held as an ETP
    ("BTC-USD.CC", "BTC-USD @ kraken", "crypto"),               # a venue, not a route
    ("ISUS", None, "equity"),                # unsuffixed: its schedule says so
    ("SAP.US", None, "equity"),
])
def test_the_fallback_kind_is_what_the_instrument_IS(sym, via, want):
    assert cc.cost_kind(sym, trade_via=via) == want


# ───────────────────────────────────────── the interim

def test_the_fx_floor_is_IBKRs_published_commission_from_the_registrys_own_builder():
    """0.20 bps with a USD 2.00 MINIMUM a side, at USD 5,000: 2 x max(0.20, 4.00) = 8.0.
    Re-pointed 2026-10-19 (CL-329): this pin read 8.4, the ADD form 2 x (0.20 + 4.00),
    and so encoded the defect the registry corrected in CL-300."""
    ki = cc.kind_interim("fx", symbol="AUDCAD.FOREX", as_of=ON,
                         crypto_rt=0.016, equity_rt=0.001102)
    assert ki.round_trip * 1e4 == pytest.approx(8.0, abs=1e-6)
    assert "FLOOR" in ki.basis and "LOWER BOUND" in ki.basis


def test_the_fx_floor_equals_the_registrys_own_minimum_form_at_every_notional():
    """TWIN (CL-329): the floor IS the registry's minimum-form resolution of its own
    builder, at every notional, both legs — no figure re-typed in cell_cost."""
    from datetime import date
    from adaptive_apex.execution.cost_registry import CostRegistry, fx_cross_ibkr_interim, minimum_form
    day = date(2026, 10, 19)
    for n in (1_000.0, 5_000.0, 20_000.0, 100_000.0, 1_000_000.0):
        reg = CostRegistry()
        reg.register(minimum_form(fx_cross_ibkr_interim("AUDCAD.FOREX", 0.0, effective_from=day, recorded_at=day)))
        want = sum(reg.resolve(instrument_id="AUDCAD.FOREX", venue_id="ibkr", account_class="retail_spot", side=s,
                               size_usd=n, as_of_timestamp=day, known_by=day).total_bps
                   for s in ("BUY", "SELL_TO_CLOSE"))
        assert cc._fx_commission_floor_bps("AUDCAD.FOREX", day, n) == pytest.approx(want, abs=1e-9)


def test_PLANT_the_add_form_floor_over_states_by_the_rate_twice():
    """PLANT (CL-329): the builder's default ADD form, the defect — RED against the floor by
    exactly 2 x 0.20 bps wherever the minimum binds."""
    from datetime import date
    from adaptive_apex.execution.cost_registry import CostRegistry, fx_cross_ibkr_interim
    day = date(2026, 10, 19)
    reg = CostRegistry()
    reg.register(fx_cross_ibkr_interim("AUDCAD.FOREX", 0.0, effective_from=day, recorded_at=day))
    add = sum(reg.resolve(instrument_id="AUDCAD.FOREX", venue_id="ibkr", account_class="retail_spot", side=s,
                          size_usd=5_000.0, as_of_timestamp=day, known_by=day).total_bps
              for s in ("BUY", "SELL_TO_CLOSE"))
    assert add == pytest.approx(8.4, abs=1e-6)
    assert add - cc._fx_commission_floor_bps("AUDCAD.FOREX", day, 5_000.0) == pytest.approx(0.4, abs=1e-6)


def test_with_enough_peers_the_interim_is_their_MEDIAN_never_below_the_floor():
    peers = [0.020, 0.024, 0.025, 0.030, 0.090]
    ki = cc.kind_interim("crypto", symbol="X.CC", as_of=ON, crypto_rt=0.016,
                         equity_rt=0.001102, peers=peers)
    assert ki.round_trip == pytest.approx(0.025)
    assert "MATCHED" in ki.basis
    low = [0.001] * cc.PEER_MIN
    assert cc.kind_interim("crypto", symbol="X.CC", as_of=ON, crypto_rt=0.016,
                           equity_rt=0.001102, peers=low).round_trip == 0.016


def test_with_too_few_peers_the_interim_is_the_floor_and_says_so():
    ki = cc.kind_interim("crypto", symbol="X.CC", as_of=ON, crypto_rt=0.016,
                         equity_rt=0.001102, peers=[0.03] * (cc.PEER_MIN - 1))
    assert ki.round_trip == 0.016 and "fewer than" in ki.basis


def test_an_equity_with_no_peers_keeps_the_declared_figure_and_states_R4c():
    ki = cc.kind_interim("equity", symbol="SAP.US", as_of=ON, crypto_rt=0.016,
                         equity_rt=0.001102)
    assert ki.round_trip == 0.001102 and "R4 (c)" in ki.basis


def test_an_fx_block_is_carried_to_the_creation_notional_keeping_its_spread():
    """USDMXN's measured row: commission 40.40 + spread 3.22 at USD 1,000."""
    blk = {"instrument": "USDMXN.FOREX", "round_trip": 0.0043623,
           "notional_usd": 1000.0, "asset_class": "forex",
           "source": "venue_measurement"}
    rt, note = cc.block_round_trip(blk, "fx", as_of=ON)
    # NOT re-pointed by CL-329 (2026-10-19), and measured before saying so: the carry subtracts
    # the floor at the measured size and adds it at the new one, and the form's 0.40 cancels
    # between two sizes below the crossover. This block was MEASURED under the ADD form (its
    # 43.623 embeds commission 40.40), so the minimum-form floor reads its spread part as
    # 3.623 and the carried total is the same 11.623: 8.0 + 3.623 == 8.4 + 3.223
    assert rt * 1e4 == pytest.approx(8.4 + 3.2230, abs=1e-3)
    assert rt * 1e4 == pytest.approx(8.0 + 3.6230, abs=1e-3)
    assert "rebased" in note
    crypto = dict(blk, instrument="HMSTR-USD", asset_class="crypto")
    assert cc.block_round_trip(crypto, "crypto", as_of=ON)[0] == blk["round_trip"]


def test_peers_exclude_registry_blocks_and_the_error_sentinel():
    blocks = {"__error__": {"reason": "x"},
              "A": {"source": "venue_measurement", "round_trip": 0.02, "asset_class": "crypto"},
              "B": {"source": "registry", "round_trip": 0.01, "asset_class": "crypto"},
              "C": {"source": "venue_measurement", "round_trip": None, "asset_class": "crypto"}}
    assert cc.peer_round_trips(blocks, "crypto") == [0.02]


# ───────────────────────────────────────── CL-06: the record and the unblock

def test_the_judged_row_record_says_whether_T2_can_price_it():
    assert cc.cost_record(cost=0.001, source=cc.REGISTRY, basis="b")["t2_priceable"]
    assert not cc.cost_record(cost=0.001, source="class_interim", basis="b")["t2_priceable"]


def test_a_priceable_pass_writes_no_need_and_an_unpriceable_one_names_the_act():
    kw = dict(run_on=ON, instrument="ABBN.SW", interval="1d", strategy_id="S-1",
              family="ma_cross", basis="b")
    assert cc.registration_need(source=cc.REGISTRY, **kw) is None
    need = cc.registration_need(source="class_interim", **kw)
    assert need["instrument"] == "ABBN.SW" and "register a dated cost schedule" in need["act"]


def test_open_needs_are_ONE_per_instrument_from_both_records(tmp_path):
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    (tmp_path / "data" / "tester").mkdir(parents=True)
    rows = [{"run_on": ON, "instrument": "ABBN.SW", "strategy_id": "S-1"},
            {"run_on": ON, "instrument": "ABBN.SW", "strategy_id": "S-2"},
            {"run_on": ON, "instrument": "AMD.US", "strategy_id": "S-3"}]
    (tmp_path / "data" / "loop_state" / cc.REGISTRATION_NEEDS_BASENAME).write_text(
        "\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    t2 = {"status": {"S-9": {"state": "REFUSED", "why": "cost dial ABSENT: no cost "
                             "schedule for 'MCK.US' on any venue; ..."}}}
    (tmp_path / "data" / "tester" / "t2_status.json").write_text(json.dumps(t2), encoding="utf-8")
    got = cc.open_registration_needs(on=ON, root=str(tmp_path),
                                     share_prices={"AMD.US": 160.0})
    by = {e["instrument"]: e for e in got}
    assert set(by) == {"ABBN.SW", "MCK.US"}, "AMD.US is registered and drops out"
    assert by["ABBN.SW"]["strategies"] == ["S-1", "S-2"]
    assert by["MCK.US"]["origins"] == ["T2 refusal"]


# ───────────────────────────────────────── wired: the loop's own stage

def _prepare(mod, symbol, cls, *, blocks=None):
    import datetime as dt
    end = dt.date.fromisoformat("2026-09-30")
    # F03 / CL-1483 (2026-12-22): WEEKDAY dates; creation drops an FX weekend bar.
    days, d = [], end
    while len(days) < 600:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    series = [(day.isoformat(), 100.0 + i * 0.01) for i, day in enumerate(reversed(days))]
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: series
    mod.cost_blocks_for = lambda on: dict(blocks or {})
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    return mod.prepare_instrument({"symbol": symbol, "screening": "test"}, cls=cls,
                                  args=_Args(), run_on="2026-09-30", hunt_ivs={})


def test_the_loop_prices_a_REGISTERED_instrument_from_the_registry_whatever_its_bucket():
    """CHFZAR.FOREX sits in `equities_singles`; before F10 it was charged the
    equity figure, 11.02 bps, against its registered round trip."""
    got = _prepare(_loop_unregistered(), "CHFZAR.FOREX", "equities_singles")
    want = cc.registry_cost("CHFZAR.FOREX", as_of="2026-09-30").round_trip
    assert got.cost_source == cc.REGISTRY
    assert got.cost == pytest.approx(want)
    assert "T2 prices this instrument" in got.cost_basis


def test_the_loop_charges_an_unregistered_fx_pair_its_KIND_not_its_bucket():
    got = _prepare(_loop_unregistered(), "AUDCAD.FOREX", "equities_singles")
    assert got.cost_source == "class_interim"
    # re-pointed 2026-10-19 (CL-329): the minimum form's 8.0 (was 8.4, the ADD form)
    assert got.cost * 1e4 == pytest.approx(8.0, abs=1e-6)
    assert "'fx'" in got.cost_basis and "equities_singles" in got.cost_basis
    assert "NOT a measurement of this instrument" in got.cost_basis
    assert "T2 CANNOT PRICE" in got.cost_basis


def test_a_creation_pass_need_alerts_once_and_a_T2_refusal_is_not_alerted_twice(tmp_path):
    """`alerts/rules.cost_registration_needs`: one P1 per instrument a creation
    pass needs registered; an instrument only T2 refused is `t2_verdicts`'."""
    from adaptive_apex.alerts import rules
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "loop_state" / cc.REGISTRATION_NEEDS_BASENAME).write_text(
        json.dumps({"run_on": ON, "instrument": "ABBN.SW", "strategy_id": "S-1"}) + "\n"
        + json.dumps({"run_on": ON, "instrument": "ABBN.SW", "strategy_id": "S-2"}) + "\n",
        encoding="utf-8")
    t2 = {"status": {"S-9": {"state": "REFUSED", "why": "cost dial ABSENT: no cost "
                             "schedule for 'MCK.US' on any venue"}}}
    (tmp_path / "data" / "tester" / "t2_status.json").write_text(json.dumps(t2), encoding="utf-8")
    cands, diags = rules.cost_registration_needs(str(tmp_path), day=ON)
    assert diags == []
    assert [c.key for c in cands] == ["cost:REGISTER:ABBN.SW"]
    assert cands[0].tier == rules.P1 and "S-1, S-2" in cands[0].lines[2]

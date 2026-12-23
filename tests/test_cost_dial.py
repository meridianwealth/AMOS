"""Build order line 11 (item 2), R-B: the T2 cost dial resolved from the
cost registry — `testing/cost_dial.py` and its wiring in
`scripts/t2_live_run.py`. Pins written 2026-09-19.

The planted pass at the bottom runs the T2 runner END TO END against a
planted book (temp registry rows, telemetry, envelope, output) and the
REAL cost registry, which is deterministic: ISUS resolves, a fx cross
resolves, a US equity is ABSENT. The loosening plant is the one this
build's own break-test found: a dial priced at the £25 pilot would carry
IBKR's USD 2 fx minimum (1,600 bps round trip) and make the containment
gate trivially true; the gate must read the RATE dial.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import cost_dial as cd            # noqa: E402
from adaptive_apex.testing.asset_access import legs_of       # noqa: E402

ON = "2026-09-19"


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "t2_live_run_under_test", REPO / "scripts" / "t2_live_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------- resolving

def test_isus_resolves_from_the_registry_with_its_own_venue_and_schedule():
    d = cd.resolve_cost_dial(instrument="ISUS", on=ON, notional_usd=25.0,
                             strategy_id="BH-ISUS-001")
    assert isinstance(d, cd.CostDial)
    assert d.venue == "ibkr" and d.account_class == "retail_spot"
    assert d.schedule_id == "ISUS_IBKR_INTERIM_UNMEASURED"
    # `G22 CP-HALFSPREAD` (2026-10-01): 5 commission + 10 HALF-spread per
    # side, both legs priced separately. The round trip pays ONE full 20
    # bps spread (30 = 2x5 + 20), where it used to pay two.
    assert d.buy_rate_bps == pytest.approx(15.0)
    assert d.sell_rate_bps == pytest.approx(15.0)
    assert d.dial_bps == pytest.approx(30.0)
    assert d.as_of == ON and d.known_by == ON
    assert "cost_registry" in d.basis and "R-B" in d.basis
    assert d.stated_gaps  # the interim's declared gaps ride on the dial


def test_the_dial_is_bitemporal_a_june_cycle_reads_junes_kraken_fee():
    june = cd.resolve_cost_dial(instrument="BTC-USD.CC", on="2026-06-15",
                                notional_usd=1000.0)
    sept = cd.resolve_cost_dial(instrument="BTC-USD.CC", on=ON,
                                notional_usd=1000.0)
    assert isinstance(june, cd.CostDial) and isinstance(sept, cd.CostDial)
    assert june.dial_bps == pytest.approx(80.0)     # 40/side, v1
    assert sept.dial_bps == pytest.approx(160.0)    # 80/side, v2
    assert june.schedule_version == "1" and sept.schedule_version == "2"
    # The crypto vendor suffix is an identity alias, recorded as such.
    assert june.matched_as == "BTC-USD" and june.instrument == "BTC-USD.CC"


def test_a_day_before_any_schedule_is_absent_not_nearest():
    out = cd.resolve_cost_dial(instrument="BTC-USD.CC", on="2026-05-01",
                               notional_usd=1000.0)
    assert isinstance(out, cd.CostDialAbsent)
    assert "none covers 2026-05-01" in out.reason
    assert "BTC-USD" in out.registry_holds


def test_an_unregistered_equity_is_absent_with_the_unblock_named():
    # 2026-09-22: AMD.US, this pin's original example, is now REGISTERED
    # (the US tiered schedules); the pin keeps its meaning on an instrument
    # the registry still does not hold — by function identity.
    out = cd.resolve_cost_dial(instrument="ZZZZ.US", on=ON, notional_usd=25.0,
                               strategy_id="S-BG-0238")
    assert isinstance(out, cd.CostDialAbsent)
    assert "no cost schedule for 'ZZZZ.US'" in out.reason
    assert "no default" in out.reason and "nearest match" in out.reason
    rec = out.as_record()
    assert rec["resolved"] is False
    assert "register a dated cost schedule" in rec["unblock"]
    assert "no interim is accepted" in rec["unblock"]
    assert "ISUS" in rec["registry_holds"]


def test_the_rate_dial_is_exactly_size_invariant_and_the_flat_share_is_not():
    small = cd.resolve_cost_dial(instrument="CHFSGD.FOREX", on=ON,
                                 notional_usd=25.0)
    big = cd.resolve_cost_dial(instrument="CHFSGD.FOREX", on=ON,
                               notional_usd=10_000.0)
    assert small.dial_bps == big.dial_bps            # exact, not approx
    # `G22`: 11.51 is CHFSGD's FULL registered spread; a side pays half.
    # Written as the relationship so a re-registration cannot strand it.
    assert small.dial_bps == pytest.approx(2 * (0.20 + 11.51 / 2))
    # USD 2 minimum per side at USD 25: 800 bps a side, 1,600 round trip.
    assert small.at_notional["flat_round_trip_bps"] == pytest.approx(1600.0)
    assert big.at_notional["flat_round_trip_bps"] == pytest.approx(4.0)
    assert small.at_notional["total_round_trip_bps"] == pytest.approx(
        small.dial_bps + 1600.0)
    assert small.at_notional["notional_usd"] == 25.0


def test_misuse_is_raised_never_defaulted():
    with pytest.raises(cd.CostDialMisuse):
        cd.resolve_cost_dial(instrument="ISUS", on=ON, notional_usd=0.0)
    with pytest.raises(cd.CostDialMisuse):
        cd.resolve_cost_dial(instrument="ISUS", on="not-a-day",
                             notional_usd=25.0)


def test_resolve_book_splits_the_live_registry_rows_honestly():
    rows = [json.loads(l) for l in
            (REPO / "data" / "tester" / "registry.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    dials, absent = cd.resolve_book(rows, on=ON, notional_usd=25.0,
                                    legs_of=legs_of)
    assert set(dials) | set(absent) == {r["strategy_id"] for r in rows}
    assert not (set(dials) & set(absent))
    # Every absent row says why and what would unblock it; no zero dial.
    for gap in absent.values():
        assert gap.reason and gap.as_record()["unblock"]
    for d in dials.values():
        assert d.dial_bps > 0


def test_pool_dial_is_the_tightest_member_and_empty_is_none():
    a = cd.resolve_cost_dial(instrument="CHFSGD.FOREX", on=ON, notional_usd=25.0,
                             strategy_id="A")
    b = cd.resolve_cost_dial(instrument="MXNZAR.FOREX", on=ON, notional_usd=25.0,
                             strategy_id="B")
    p = cd.pool_dial({"A": a, "B": b})
    assert p["tightest_member"] == "A"
    assert p["dial_bps"] == a.dial_bps < b.dial_bps
    assert set(p["member_dials_bps"]) == {"A", "B"}
    assert "UNRULED" in p["rule"]
    assert cd.pool_dial({}) is None


def test_margin_carries_the_f28_breakeven_beside_the_dial_or_is_none():
    d = cd.resolve_cost_dial(instrument="ISUS", on=ON, notional_usd=25.0)
    assert cd.margin_bps(None, d) is None
    # `G22 CP-HALFSPREAD`: ISUS's round trip is 30 (2 x (5 + 10)), not 50.
    # **The margin lands on exactly 0.0, and that is ARITHMETIC, not a
    # clamp** — `margin_bps` is a plain subtraction whose own note says a
    # negative means cost moved past the strategy. Zero here is the
    # coincidence of this test's chosen F28 figure (30.0) equalling the new
    # round trip, so the dial is asserted too and the zero cannot be
    # vacuous.
    m = cd.margin_bps(30.0, d)
    assert d.dial_bps == pytest.approx(30.0)
    assert m["margin_bps"] == pytest.approx(30.0 - 30.0)
    assert m["registry_round_trip_bps"] == d.dial_bps


# --------------------------------------------------------------- wiring

def test_the_hard_coded_table_is_deleted_from_the_runner():
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "COST_DIAL_BPS = {" not in src
    assert "resolve_book" in src and "pool_dial" in src
    mod = _load_runner()
    assert not hasattr(mod, "COST_DIAL_BPS")
    assert mod.VENUE_BY_CLASS["fx"] == "ibkr"
    assert mod.SIGNOFF_CLASS["fx"] == "spot_forex"


def _trade(sid, bps, day):
    return {"strategy_id": sid, "shape": "trade", "fills": [{"qty": 1}],
            "shortfall": {"explicit": bps, "implicit": 0.0}, "run_on": day}


def test_planted_pass_the_runner_resolves_refuses_and_reads_the_rate_dial(
        tmp_path, monkeypatch, capsys):
    mod = _load_runner()
    reg = tmp_path / "registry.jsonl"
    reg.write_text("\n".join(json.dumps(r) for r in [
        {"strategy_id": "P-ISUS", "family": "buy_and_hold",
         "instrument": "ISUS", "interval": "1d"},
        {"strategy_id": "P-FX", "family": "stretch_reversion",
         "instrument": "CHFSGD.FOREX", "interval": "1d"},
        {"strategy_id": "P-FX2", "family": "stretch_reversion",
         "instrument": "MXNZAR.FOREX", "interval": "1d"},
        {"strategy_id": "P-AMD", "family": "breakout",
         "instrument": "AMD.US", "interval": "1d"},
    ]) + "\n", encoding="utf-8")
    # 30 paper fills for the fx cross at 30 bps: OUTSIDE the 23.42 rate
    # dial, INSIDE the 1,623 all-in figure at the pilot. Condition (c)
    # must fail — the loosening plant.
    tele = tmp_path / "telemetry.jsonl"
    rows = [_trade("P-FX", 30.0, ON) for _ in range(30)]
    rows += [_trade("P-AMD", 5.0, ON) for _ in range(30)]
    tele.write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                    encoding="utf-8")
    parity = tmp_path / "parity.jsonl"
    parity.write_text("\n".join(json.dumps(
        {"strategy_id": s, "verdict": "PARITY_OK"})
        for s in ("P-ISUS", "P-FX", "P-FX2", "P-AMD")) + "\n",
        encoding="utf-8")
    env = tmp_path / "envelope.json"
    env.write_text(json.dumps({"pilot_notional_gbp": 25.0}),
                   encoding="utf-8")
    passes = tmp_path / "bg_passes.jsonl"
    passes.write_text(json.dumps({"strategy_id": "P-FX",
                                  "f28": {"cost_dial_bps": 40.0}}) + "\n",
                      encoding="utf-8")
    out = tmp_path / "t2_status.json"
    monkeypatch.setattr(mod, "REG", reg)
    from tests.t2_screened_world import screened_world  # F03: CL-847, CL-814 (h)
    screened_world(monkeypatch, mod, tmp_path, reg)
    monkeypatch.setattr(mod, "TELEMETRY", tele)
    monkeypatch.setattr(mod, "PARITY", parity)
    monkeypatch.setattr(mod, "ENVELOPE", env)
    monkeypatch.setattr(mod, "PASSES", passes)
    monkeypatch.setattr(mod, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    monkeypatch.setattr(mod, "OUT", out)
    monkeypatch.setattr(sys, "argv", ["t2_live_run.py", "--as-of", ON])
    assert mod.main() == 0
    st = json.loads(out.read_text(encoding="utf-8"))
    status = st["status"]
    # The unregistered equity is REFUSED with the registry's reason, its
    # fills reach no pool, and the unblock is on the row.
    assert status["P-AMD"]["state"] == "REFUSED"
    assert "cost dial ABSENT" in status["P-AMD"]["why"]
    assert status["P-AMD"]["cost_dial"]["resolved"] is False
    assert "breakout|ibkr" not in st["exchange_rates"]
    # ISUS and the fx crosses are no longer refused for want of a dial.
    for sid in ("P-ISUS", "P-FX", "P-FX2"):
        assert status[sid]["state"] != "REFUSED", status[sid]
        assert status[sid]["cost"]["dial"]["resolved"] is True
        assert status[sid]["cost"]["dial"]["as_of"] == ON
    assert status["P-ISUS"]["cost"]["dial"]["schedule"].startswith("ISUS_IBKR")
    assert status["P-FX"]["cost"]["dial"]["venue"] == "ibkr"
    # The gate read the RATE dial: 30 bps mean is outside 11.91.
    # `G22 CP-HALFSPREAD`: 2 x (0.20 + 11.51/2) = 11.91, was 23.42. The
    # gate's verdict is UNCHANGED — 30 is outside both — so this moved the
    # figure and not the finding.
    fx = status["P-FX"]
    assert fx["state"] == "HOLDING_AT_T1"
    assert "c_shortfall_contained_in_dial" in fx["why"]
    assert fx["cost"]["dial"]["dial_bps"] == pytest.approx(11.91)
    assert fx["cost"]["dial"]["at_notional"]["flat_round_trip_bps"] == \
        pytest.approx(1600.0)
    # The pool's dial is the tightest member's, members listed beside.
    assert fx["cost"]["pool_dial"]["tightest_member"] == "P-FX"
    assert set(fx["cost"]["pool_dial"]["member_dials_bps"]) == {"P-FX", "P-FX2"}
    # The F28 break-even rides beside the dial as a margin; absent -> None.
    # `G22 CP-HALFSPREAD`: the dial is 11.91, so the margin widens to 28.09.
    # The SIGN is what this asserts and it is unchanged — a positive margin
    # means the strategy still clears the venue round trip.
    assert fx["cost"]["margin"]["margin_bps"] == pytest.approx(40.0 - 11.91)
    assert status["P-ISUS"]["cost"]["margin"] is None
    # The exchange-rate measure received the pool dial (no "no cost dial").
    er = st["exchange_rates"]["stretch_reversion|ibkr"]
    assert "no cost dial" not in er["basis"]
    assert er["paper_n"] == 30
    capsys.readouterr()


# ------------------------------------------- F74 / CL-1600: a sealed world

def _runner_in_a_tree(tmp_path, monkeypatch, gbpusd=None):
    """The runner as the close queue's LINKED tree loads it: its REPO holds a
    data/cache, carrying a GBPUSD cross when `gbpusd` is given (the live one
    read 1.3395 on 2026-12-23). The planted pass below is then run unchanged."""
    tree = tmp_path / "linked_tree"
    (tree / "data" / "cache").mkdir(parents=True)
    if gbpusd is not None:
        (tree / "data" / "cache" / "GBPUSD_FOREX_daily.csv").write_text(
            f"date,close\n2026-09-01,{gbpusd}\n", encoding="utf-8")
    mod = _load_runner()
    monkeypatch.setattr(mod, "REPO", tree)
    monkeypatch.setattr(sys.modules[__name__], "_load_runner", lambda: mod)
    return mod


def test_planted_a_tree_whose_cache_holds_gbpusd_does_not_reach_the_planted_pass(
        tmp_path, monkeypatch, capsys):
    """RED plant (CL-1600): the planted pass in a tree whose cache holds
    GBPUSD 1.25. Before the seam the runner read it through the literal
    `REPO / "data" / "cache"` and priced the £25 pilot at USD 31.25, so the
    flat round trip read 1280.0, not 1600.0: the test's verdict depended on
    the tree it ran in. The planted world now carries its own cache."""
    _runner_in_a_tree(tmp_path, monkeypatch, gbpusd=1.25)
    test_planted_pass_the_runner_resolves_refuses_and_reads_the_rate_dial(
        tmp_path, monkeypatch, capsys)


def test_planted_twin_a_tree_with_no_cross_cached_gives_the_same_pass(
        tmp_path, monkeypatch, capsys):
    """GREEN twin, same path: a tree with an empty cache (an unlinked
    worktree) gives the planted pass's 1600.0, on HEAD as after the seam."""
    _runner_in_a_tree(tmp_path, monkeypatch, gbpusd=None)
    test_planted_pass_the_runner_resolves_refuses_and_reads_the_rate_dial(
        tmp_path, monkeypatch, capsys)


def test_the_gbp_usd_conversion_reads_the_cache_seam_and_names_its_basis(
        tmp_path, monkeypatch):
    """The seam is the read, not a bypass: a cross in CACHE_DIR is used and
    dated; an empty CACHE_DIR gives the a-priori 1:1 NAMED UNMEASURED."""
    mod = _load_runner()
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setattr(mod, "CACHE_DIR", cache)
    rate, rec = mod._gbp_usd(ON)
    assert rate == 1.0 and rec["basis"].startswith("UNMEASURED")
    (cache / "GBPUSD_FOREX_daily.csv").write_text(
        "date,close\n2026-09-01,1.25\n", encoding="utf-8")
    rate, rec = mod._gbp_usd(ON)
    assert rate == pytest.approx(1.25) and rec["as_of"] == "2026-09-01"

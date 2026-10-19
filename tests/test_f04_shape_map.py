"""F04 `SHAPE-MAP-COVERAGE` — the map files the rule, the cap counts the
theme, the scope keeps each family to its mechanism (CL-11, CL-23, CL-30,
CL-31, CL-44)."""

from __future__ import annotations

import math
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.research import data_gaps as gaps
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import known_knowns as kk
from adaptive_apex.research import shape_family_map as sfm
from adaptive_apex.research import theme_variants as tv
from adaptive_apex.research.spawn import respawn, spawn
from adaptive_apex.research.trial_registry import read

E = {k: "x" for k in ("E9_entry", "E10_exit", "E11_holding", "E12_lookback",
                      "E13_sizing", "E14_benchmark")}


def _spawn(pool, sid, shape, family=None):
    return spawn(pool, strategy_id=sid, spawned_on="2026-10-13", shape=shape,
                 convention_cutoff="2026-08-25", instrument="X", bar_size="1d",
                 origin="lab-found", origin_reference="t",
                 mechanism_stated=True, e_fields=E, family=family,
                 route="harness")


# ---------------------------------------------------------------- the map
def test_map_version_is_two_and_one_is_recorded_as_previous():
    assert sfm.MAP_VERSION == "shape-family-map-2"
    assert "shape-family-map-1" in sfm.PREVIOUS_MAP_VERSIONS


def test_the_ten_widened_families_carry_the_ruled_shapes():
    """Addendum 665, 2026-10-09 and 2026-10-12: KU_HYPS' shapes, martingale
    as stretch."""
    ruled = {"ma_crossover": "ma_cross", "macd": "ma_cross",
             "hull_ma": "ma_cross", "stoch_rsi": "oscillator_extreme",
             "bollinger_squeeze": "breakout", "vcp": "breakout",
             "log_corridor": "stretch", "divergence": "stretch",
             "dead_cat": "stretch", "martingale_dca": "stretch"}
    for fam, shape in ruled.items():
        assert sfm.FAMILY_SHAPE[fam] == shape
        assert fam not in sfm.PROVISIONAL_SHAPES


def test_bind_rule_files_the_rule_not_the_shapes_canonical_family():
    b = sfm.bind_rule("ma_cross", family="macd", convention_cutoff="2026-08-25")
    assert (b.family, b.map_version) == ("macd", "shape-family-map-2")
    assert sfm.bind("ma_cross", convention_cutoff="2026-08-25").family == "ma_cross"


def test_a_rule_screened_under_another_shape_is_spec_silent():
    with pytest.raises(sfm.SpecSilent, match="disagree"):
        sfm.bind_rule("stretch", family="macd", convention_cutoff="x")


def test_an_unmapped_rule_is_spec_silent_never_its_shapes_family():
    with pytest.raises(sfm.SpecSilent, match="CL-30"):
        sfm.bind_rule("ma_cross", family="new_ma_variant", convention_cutoff="x")


def test_vrp_binds_as_a_rule_while_the_bare_threshold_shape_stays_silent():
    assert sfm.bind_rule("threshold", family="vrp_timing",
                         convention_cutoff="x").family == "vrp_timing"
    with pytest.raises(sfm.SpecSilent, match="NO convention"):
        sfm.bind("threshold", convention_cutoff="x")


def test_every_family_has_a_theme_and_a_resolved_bias():
    assert set(sfm.FAMILY_SHAPE) == set(sfm.FAMILY_THEME)
    for fam in sfm.FAMILY_SHAPE:
        assert sfm.bias_of(fam)
    assert sfm.bias_of("low_vol_rank") == "defensive"
    assert sfm.bias_of("macd") == sfm.CONTINUATION
    assert set(sfm.SHAPE_BIAS) == set(sfm.SHAPE_TO_FAMILY)


def test_the_theme_vocabulary_is_533s_seven():
    assert sfm.THEMES == ("momentum", "short_term_reversal", "seasonality",
                          "low_risk", "skewness", "liquidity",
                          "regime_fragility")
    assert "carry" in sfm.OUT_OF_MANDATE_THEMES


# ---------------------------------------------------------------- the spawn
def test_spawn_with_the_family_registers_the_rules_family(tmp_path):
    pool = tmp_path / "p.jsonl"
    s = _spawn(pool, "A1", "ma_cross", family="macd")
    (t,) = read(pool)
    assert s.binding.family == t.family == "macd"
    assert "shape-family-map-2" in t.basis


def test_spawn_without_the_family_keeps_version_ones_filing(tmp_path):
    s = _spawn(tmp_path / "p.jsonl", "A1", "ma_cross")
    assert s.binding.family == "ma_cross"


def test_a_respawn_carries_the_rules_family(tmp_path):
    pool = tmp_path / "p.jsonl"
    s = _spawn(pool, "A1", "stretch", family="divergence")
    r = respawn(pool, predecessor=s, new_strategy_id="A2",
                spawned_on="2026-10-13")
    assert r.binding.family == "divergence"
    assert [t.family for t in read(pool)] == ["divergence", "divergence"]


# ---------------------------------------------------------------- the cap
def test_the_shipped_plan_runs_at_most_the_ruled_cap_per_theme_beyond_dated_admissions():
    """Renamed 2026-10-15 from the two-per-theme pin: CL-254 RULED the cap 8
    (ledger addendum 723). Every hunted price variant of momentum and
    short-term reversal runs; a themed family the loop never spawns stays
    withheld with the ruling's reason."""
    plan = tv.load(REPO)
    assert plan.cap == tv.RULED_CAP == 8
    for theme, pair in plan.first_pass.items():
        assert len(pair) <= 8
    assert len(plan.first_pass["momentum"]) == 8
    # 7 -> 6, 2026-10-19: martingale_dca PARKED by R-F67-1 (ledger addendum
    # 797, Hussain "yes for both"), withheld with its own reason; the cap and
    # the criterion are unchanged (tests/test_f67_park.py pins the park).
    assert len(plan.first_pass["short_term_reversal"]) == 6
    assert plan.first_pass["momentum"][:2] == ("ts_momentum", "breakout")
    assert plan.allowed("macd").allowed
    assert plan.allowed("xs_momentum").allowed is False
    assert "533 R3" in plan.allowed("xs_momentum").reason
    assert "723" in plan.allowed("xs_momentum").reason
    assert plan.allowed("ts_momentum").allowed
    adm = plan.allowed("lead_lag")
    assert adm.allowed and adm.admission.ruled == "2026-10-12"


def test_the_cap_of_eight_holds_only_while_the_cross_rule_door_gates():
    """Addendum 723: the cap's measurement assumes the cross-rule KC4 door
    counts every variant. Reverting the door to RECORD must not leave the
    widened cap standing silently; the cap returns to Hussain."""
    from adaptive_apex.research import cross_rule_door as xrd
    assert tv.RULED_CAP <= 2 or xrd.CROSS_RULE_POLICY == xrd.POLICY_GATE, (
        "the theme cap of 8 (addendum 723) was measured with the cross-rule "
        "door GATING; with RECORD it is unmeasured and the cap is Hussain's")
    with open(os.path.join(REPO, "config", "theme_variants.yaml"), encoding="utf-8") as fh:
        src = fh.read()
    assert "addendum 723" in src and "cap_admission:" in src


def test_the_cap_counts_the_theme_of_the_rule_not_its_shape():
    """cross_sectional carries momentum (xs_momentum) and low risk."""
    assert sfm.theme_of("low_vol_rank") == "low_risk"
    assert sfm.theme_of("xs_momentum") == "momentum"


@pytest.mark.parametrize("doc,why", [
    # 2026-10-15: the ruled cap is 8 (CL-254, addendum 723); the retired 2 is
    # now refused as not the ruled number, and the over-cap case is a ninth
    ({"cap": 3, "first_pass": {}}, "ruled"),
    ({"cap": 2, "first_pass": {}}, "ruled"),
    ({"cap": 8, "first_pass": {"momentum": [
        "ts_momentum", "breakout", "ma_cross", "ma_crossover", "macd",
        "hull_ma", "bollinger_squeeze", "vcp", "xs_momentum"]}},
     "over the ruled cap"),
    ({"cap": 8, "first_pass": {}, "admissions": [
        {"family": "macd", "theme": "momentum", "ruling": "r", "tests": "t"}]},
     "DATED"),
    ({"cap": 8, "first_pass": {"momentum": ["stretch_reversion"]}},
     "its theme"),
])
def test_the_loader_refuses_a_declaration_that_breaks_the_ruling(doc, why):
    with pytest.raises(tv.ThemeCapMisuse, match=why):
        tv.from_mapping(doc)


# ---------------------------------------------------------------- the scope
def _ctx(**kw):
    base = dict(root=REPO, pass_equities=tuple(f"S{i}.US" for i in range(12)),
                aux={"hash-rate": {"2026-10-10": 1.0},
                     "trin": {"2026-08-24": 1.0}},
                vix={"2026-10-09": 20.0})
    base.update(kw)
    return fs.ScopeContext(**base)


def test_nothing_f04_runs_intraday():
    c = _ctx()
    for fam in fs.F04_FAMILIES:
        assert not c.decide(fam, "ETH-USD.CC", "1h", "2026-10-12").applies


def test_each_family_keeps_to_its_mechanism():
    c = _ctx()
    d = lambda f, s: c.decide(f, s, "1d", "2026-10-12")
    assert d("aux_trend", "BTC-USD.CC").applies
    assert not d("aux_trend", "ETH-USD.CC").applies
    assert not d("lead_lag", "BTC-USD.CC").applies
    assert not d("lead_lag", "EURUSD.FOREX").applies
    assert not d("aux_extreme", "ISUS.LSE").applies
    assert not d("vrp_timing", "AMD.US").applies
    assert d("vrp_timing", "SPUS.US").applies
    assert d("low_vol_rank", "S3.US").applies
    assert not d("low_vol_rank", "GLD.US").applies


def test_a_stale_feed_is_named_never_run():
    sc = _ctx().decide("aux_extreme", "AAPL.US", "1d", "2026-10-12")
    assert not sc.applies and sc.stale_feed[0] == "trin"
    assert sc.stale_feed[1] == "2026-08-24"


def test_low_vol_membership_is_causal_and_ranks_the_quietest():
    import random
    rng = random.Random(7)
    days = [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(300)]
    series = {}
    for k in range(12):
        v, s = 100.0, []
        for d in days:
            v *= math.exp(rng.gauss(0, 0.005 * (k + 1)))
            s.append((d, v))
        series[f"S{k}"] = s
    m0 = fs.low_vol_membership(series, n=60, q=0.2)
    assert m0["S0"][days[-1]] == 1 and m0["S11"][days[-1]] == 0
    cut = days[200]
    pert = {k: [(d, x * (3.0 if d > cut else 1.0)) for d, x in v]
            for k, v in series.items()}
    m1 = fs.low_vol_membership(pert, n=60, q=0.2)
    assert all(m0[k].get(d) == m1[k].get(d) for k in m0 for d in m0[k] if d <= cut)


def test_apply_grid_scopes_every_point_and_restores_the_library(monkeypatch):
    import run_specifications as rs
    lib = rs.GRIDS["volume_spike"]
    try:
        fs.apply_grid(rs, "volume_spike", {"ticker": "AMD.US"})
        grid, cand = rs.GRIDS["volume_spike"]
        assert cand["ticker"] == "AMD.US" and all(g["ticker"] == "AMD.US" for g in grid)
        fs.apply_grid(rs, "volume_spike", None)
        assert rs.GRIDS["volume_spike"][1]["ticker"] == "SPY"
    finally:
        rs.GRIDS["volume_spike"] = lib


def test_vrp_reads_the_previous_days_vix():
    import run_specifications as rs
    s = [(f"2020-01-{d:02d}", 100.0 * (1.001 ** d)) for d in range(1, 29)]
    rs.register_aux("vix_t", {s[-1][0]: 99.0, s[-2][0]: 10.0})
    path = rs._vrp_path(s, {"vix": "vix_t"})
    assert path[-1] is not None and path[-1] < 99.0 ** 2 / 12 - 1


def test_prior_library_looks_are_counted_where_the_library_looked():
    t = fs.prior_library_looks(REPO)
    assert fs.prior_looks_for(t, "lead_lag", "ETH-USD.CC") >= 1
    assert fs.prior_looks_for(t, "lead_lag", "SOL-USD.CC") == 0


# ---------------------------------------------------------------- inventory
def test_the_kk_tier_reads_seven_huntable_and_carry_excluded_with_its_reason():
    names = [e.name for e in kk.huntable()]
    assert "carry" not in names and len(names) == 7
    carry = kk.by_name("carry")
    assert "137" in carry.excluded and carry.family is None
    for e in kk.huntable():
        assert sfm.FAMILY_SHAPE[e.family] == e.shape


def test_aux_feed_is_a_kind_with_a_source():
    assert gaps.AUX_FEED in gaps.KINDS and gaps.AUX_FEED in gaps.WHERE_FROM


def test_the_gate_fails_open_to_the_pre_f04_behaviour(monkeypatch):
    import loop_background as lb
    monkeypatch.setattr(tv, "PATH", "config/absent_theme_variants.yaml")
    monkeypatch.setattr(lb, "_F04_STATE", {})
    monkeypatch.setattr(lb, "log", lambda m: None)
    kw = dict(run_on="1999-01-01", sym="ETH-USD.CC", interval="1d",
              data_date="2026-10-12", cell="c")
    assert lb.f04_gate(eff_name="macd", family="macd", **kw) is None
    assert lb.f04_gate(eff_name="lead_lag", family="lead_lag", **kw)


def test_aux_extreme_is_a_market_state_read_not_a_reversal_variant():
    """The pre-registered break test (`scripts/mc_f04_provisional.py` B1):
    it enters after rises 361 vs 277 (p 0.001) and its positions correlate
    with no reversal anchor, so R-F04-2/3's first reading was CONTRADICTED."""
    assert sfm.FAMILY_SHAPE["aux_extreme"] == "threshold"
    assert sfm.theme_of("aux_extreme") == "regime_fragility"
    plan = tv.load(REPO)
    v = plan.allowed("aux_extreme")
    assert v.allowed and v.admission is None
    assert "aux_extreme" in plan.first_pass["regime_fragility"]

"""F13 `BREADTH-AND-THEME` — CL-18, CL-32, CL-33, CL-35, CL-98.

Every state a test pins is PLANTED (worlds, permissions, pool rows, park rows);
the only two reads of the live estate are the ones whose whole point is the
live estate: the admission register must cover `EFFECTS` exactly, and no
hunted family may carry a theme outside the ruled vocabulary.
"""
from __future__ import annotations

import json
import math
import os
from types import SimpleNamespace

import numpy as np
import pytest

from adaptive_apex.research import breadth_admission as ba
from adaptive_apex.research import family_collinearity as fc
from adaptive_apex.research import look_ledger as LL
from adaptive_apex.research import shape_family_map as sfm
from adaptive_apex.research import theme_coverage as tc

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = 800


def _world(seed=1, sizes=(4, 3, 3, 2, 2, 2), within=0.85, across=0.35, n=T):
    rng = np.random.default_rng(seed)
    market = rng.standard_normal(n)
    a, b, c = math.sqrt(across), math.sqrt(within - across), math.sqrt(1 - within)
    out, i = {}, 0
    for size in sizes:
        theme = rng.standard_normal(n)
        for _ in range(size):
            out[f"f{i:02d}"] = (a * market + b * theme + c * rng.standard_normal(n)).tolist()
            i += 1
    return out, market, rng


# ---- the ruled numbers -------------------------------------------------------
def test_the_ruled_bar_and_window_are_pinned_to_addendum_533_r2():
    assert ba.ADMISSION_BAR == 0.5
    assert ba.RULED_WINDOW == 3300
    assert ba.R2_RULED == "2026-10-03"


def test_the_fall_floor_is_r5s_own_stated_sd():
    assert ba.FALL_FLOOR == 0.10


# ---- D5: a stream with no exposure is not a bet --------------------------------
def test_a_constant_stream_is_excluded_and_named_not_read_as_independent():
    w, _m, _r = _world()
    plain = ba.prepare(w, window=T)
    flat = ba.prepare(dict(w, dead=[0.0] * T), window=T)
    assert "dead" in flat.excluded and "dead" not in flat.streams
    assert flat.exposure["dead"] == 0.0
    assert ba.effective_rank(plain.streams) == ba.effective_rank(flat.streams)


def test_family_collinearitys_zero_convention_would_have_inflated_the_rank():
    """The defect D5 exists for, measured: entered with correlation 0, a
    constant stream adds close to a whole unit of eigenvalue."""
    w, _m, _r = _world()
    _n, m, _l = fc.correlation_matrix(dict(w, dead=[0.0] * T))
    inflated = fc.effective_number_of_bets(fc.eigenvalues(m, sweeps=ba._sweeps(len(m))))
    assert inflated - ba.effective_rank(w) > 0.5


def test_correlation_refuses_a_constant_stream():
    w, _m, _r = _world()
    with pytest.raises(ba.BreadthMisuse):
        ba.correlation(dict(w, dead=[1.0] * T))


def test_the_window_is_the_newest_bars_of_the_common_prefix():
    p = ba.prepare({"a": list(range(10)), "b": [x * x for x in range(12)]}, window=4)
    assert p.bars == 4
    assert p.streams["a"] == (6.0, 7.0, 8.0, 9.0)
    assert p.streams["b"] == (36.0, 49.0, 64.0, 81.0)


# ---- the spectrum ---------------------------------------------------------------
def test_the_rank_converges_above_eighteen_streams():
    rng = np.random.default_rng(7)
    x = rng.standard_normal((22, 600)) + 0.6 * rng.standard_normal(600)
    streams = {f"s{i:02d}": x[i].tolist() for i in range(22)}
    lam = np.clip(np.linalg.eigvalsh(np.corrcoef(x)), 0, None)
    p = lam / lam.sum()
    truth = math.exp(-sum(v * math.log(v) for v in p if v > 1e-9))
    assert abs(ba.effective_rank(streams) - truth) < 1e-6


# ---- clusters and representatives (D7 / D8) -------------------------------------
def test_clusters_recover_the_planted_blocks():
    w, _m, _r = _world()
    assert [len(c) for c in ba.clusters(w)] == [4, 3, 3, 2, 2, 2]


def test_pruning_a_duplicate_holds_and_losing_a_distinct_source_falls():
    w, market, rng = _world(seed=3)
    solo = (math.sqrt(0.35) * market + math.sqrt(0.65) * rng.standard_normal(T)).tolist()
    streams = dict(w, solo=solo)
    names = sorted(w)
    prune = ba.never_fall(streams, names, [n for n in names if n != "f00"],
                          label="prune", seed=1, draws=30)
    lose = ba.never_fall(streams, names + ["solo"], names, label="lose", seed=1, draws=30)
    assert prune.state == ba.HOLDS
    assert prune.raw.delta < 0, "the full-spectrum rank does fall: the R3/R5 collision"
    assert lose.state == ba.FALL


def test_an_immaterial_but_significant_drop_is_not_a_fall():
    """D7 refuted: a rho-0.999 copy's removal is statistically real and
    immaterial; the floor keeps it a HOLD."""
    w, _m, rng = _world(seed=5)
    base = np.asarray(w["f00"])
    z = (base - base.mean()) / base.std()
    dup = (0.999 * z + math.sqrt(1 - 0.999 ** 2) * rng.standard_normal(T)).tolist()
    streams = dict(w, dup=dup)
    names = sorted(w)
    act = ba.never_fall(streams, names + ["dup"], names, label="dup", seed=2, draws=30)
    assert act.state == ba.HOLDS
    assert abs(act.representative.delta) < ba.FALL_FLOOR


def _bridge_world(seed=1, w=0.9, n=T):
    """CL-266's shape: three independent sources, A and B loading 0.67 on a
    shared factor (two clusters at the 0.50 cut), and C loading `w` on it,
    which bridges them (`artifacts/breaktest_rf77_2_2026-10-15/repcut/`)."""
    rng = np.random.default_rng(seed)
    f = rng.standard_normal(n)
    mix = lambda a: (a * f + math.sqrt(1 - a * a) * rng.standard_normal(n)).tolist()
    s = {f"I{i}": rng.standard_normal(n).tolist() for i in range(3)}
    s.update(A=mix(0.67), B=mix(0.67), C=mix(w))
    return s, ["I0", "I1", "I2", "A", "B"]


def test_an_addition_only_act_is_never_a_fall_and_records_what_the_statistic_read():
    """CL-266 PLANT (ruled "adopt", addendum 729): adding a bridging family
    merges two clusters, so the statistic alone reads FALL while the raw rank
    rises; the addition-only rule holds it, and both readings stay recorded."""
    s, base = _bridge_world()
    act = ba.never_fall(s, base, base + ["C"], label="bridge added", seed=1, draws=30)
    assert act.statistic_state == ba.FALL, "the plant must be the statistic's false FALL"
    assert act.representative.delta < -0.5 and act.raw.delta > 0
    assert act.addition_only and act.state == ba.HOLDS
    d = act.as_dict()
    assert d["statistic_state"] == ba.FALL and d["state"] == ba.HOLDS and d["addition_only"]
    assert d["raw_effective_rank"]["delta"] > 0


def test_an_act_that_drops_anything_still_reads_by_the_statistic():
    """CL-266 TWIN: a pure drop and a MIXED act (the bridge added AND a source
    dropped) are not addition-only, so each reads exactly as the statistic does
    — the stated gap: a mixed act can still carry the false alarm."""
    s, base = _bridge_world()
    drop = ba.never_fall(s, base, ["I0", "I1", "A", "B"], label="drop", seed=1, draws=30)
    mixed = ba.never_fall(s, base, ["I0", "I1", "A", "B", "C"], label="mixed", seed=1, draws=30)
    same = ba.never_fall(s, base, list(base), label="no change", seed=1, draws=30)
    for act in (drop, mixed, same):
        assert not act.addition_only and act.state == act.statistic_state
    assert drop.state == ba.FALL and mixed.state == ba.FALL


def test_bridge_then_drop_reads_as_the_statistic_always_did():
    """CL-266's attack, kept as a test (addendum 729's known gap): once the
    bridge is in, dropping the source it merged reads HOLDS, where with no
    bridge the same drop is a FALL. The rule does not cause it — the act drops
    a family, so the statistic decides — and this pins it as R-F13-2's own
    property, so a change to it is seen."""
    s, base = _bridge_world()
    no_bridge = ba.never_fall(s, base, ["I0", "I1", "I2", "A"], label="drop B", seed=1, draws=30)
    after = ba.never_fall(s, base + ["C"], ["I0", "I1", "I2", "A", "C"],
                          label="drop B after the bridge", seed=1, draws=30)
    assert no_bridge.state == ba.FALL
    assert not after.addition_only and after.state == after.statistic_state == ba.HOLDS
    assert abs(after.representative.delta) < ba.FALL_FLOOR


def test_paired_is_seeded():
    w, _m, _r = _world()
    names = sorted(w)
    a = ba.paired(w, names, names[1:], seed=9, draws=10)
    b = ba.paired(w, names, names[1:], seed=9, draws=10)
    assert a == b


# ---- D1: the screen conjunct ------------------------------------------------------
def _looks(ps):
    return [LL.Look(trial_id=f"t{i}", p_value=p) for i, p in enumerate(ps)]


def test_the_screen_leg_is_the_ruled_reading_and_bhy_is_reported_beside_it():
    strong = ba.screen_leg(_looks([1e-4] + [0.5] * 19), family="x")
    assert strong.state == "PASSED" and strong.bhy_state == "PASSED"
    lucky = ba.screen_leg(_looks([0.04] + [0.5] * 59), family="x")
    # CL-246 (ruled 2026-11-16, note under addendum 1232): the ruled reading is now BH at
    # q 0.15, read weekly; the literal any-look 5% this test pinned is REPORTED beside it.
    assert lucky.state == "NOT_PASSED", "BH 0.15: a lone 0.04 among 60 is not a discovery"
    assert lucky.literal_state == "PASSED", "the old words: one cell at its own 5%, reported"
    assert lucky.bhy_state == "NOT_PASSED", "BHY reports the multiplicity, deciding nothing"
    none = ba.screen_leg(_looks([0.5] * 10), family="x")
    assert none.state == "NOT_PASSED"


def test_every_verdict_carries_the_measured_weakness_of_the_screen_leg():
    v = ba.assess("x", [_delta(i, 0.8) for i in "abcde"], PASS)
    assert v.as_dict()["screen"]["finding"] == ba.SCREEN_LEG_FINDING
    assert "not load-bearing" in ba.SCREEN_LEG_FINDING.lower()


def test_looks_without_a_p_value_are_unmeasured_never_passed():
    leg = ba.screen_leg([LL.Look(trial_id=f"a{i}", p_value=None) for i in range(3)],
                        family="x")
    assert leg.state == "UNMEASURED"
    assert ba.screen_leg([], family="x").state == "UNMEASURED"


def test_family_looks_reads_the_rule_token_and_never_guesses_old_ids():
    rows = [SimpleNamespace(trial_id="SCREEN-AMD.US 1D-BREAKOUT-VCP-2026-10-08-01",
                            result_summary="p=0.0100 edge present", instrument_bar_size="AMD"),
            SimpleNamespace(trial_id="SCREEN-AMD.US 1D-BREAKOUT-2026-09-08-01",
                            result_summary="edge present", instrument_bar_size="AMD"),
            SimpleNamespace(trial_id="SCREEN-BTC-USD 1D-BREAKOUT-VCP-2026-10-09-01",
                            result_summary=None, instrument_bar_size="BTC")]
    got = ba.family_looks(rows, "vcp")
    assert [lk.trial_id for lk in got] == [rows[0].trial_id, rows[2].trial_id]
    assert got[0].p_value == 0.01 and got[1].p_value is None


# ---- D4 and the verdict ------------------------------------------------------------
def _delta(inst, d, bars=3300):
    return ba.InstrumentDelta(instrument=inst, bars=bars, book=("a", "b"),
                              before=4.0, after=4.0 + d)


PASS = ba.ScreenLeg("PASSED", 10, 10, ("t0",), "1 of 10")


def test_the_median_aggregation_refuses_an_instrument_specific_candidate():
    v = ba.assess("x", [_delta("a", 0.9)] + [_delta(i, 0.02) for i in "bcde"], PASS)
    assert v.state == ba.REFUSE_BREADTH


def test_admit_needs_both_conjuncts():
    deltas = [_delta(i, 0.8) for i in "abcde"]
    assert ba.assess("x", deltas, PASS).state == ba.ADMIT
    assert ba.assess("x", deltas, ba.ScreenLeg("NOT_PASSED", 9, 9, (), "")).state == ba.REFUSE_SCREEN
    assert ba.assess("x", deltas, ba.ScreenLeg("UNMEASURED", 9, 0, (), "")).state == ba.UNMEASURED


def test_a_short_window_cannot_admit():
    v = ba.assess("x", [_delta(i, 0.8, bars=1200) for i in "abc"], PASS)
    assert v.state == ba.UNMEASURED


def test_instrument_delta_refuses_a_candidate_with_no_exposure():
    w, _m, _r = _world()
    with pytest.raises(ba.BreadthMisuse):
        ba.instrument_delta("i", w, "dead", [0.0] * T, window=T)


def test_a_new_theme_clears_the_bar_and_a_variant_does_not():
    w, market, rng = _world(seed=11, n=3300)
    new = (math.sqrt(0.10) * market + math.sqrt(0.90) * rng.standard_normal(3300)).tolist()
    base = np.asarray(w["f00"])
    var = (0.92 * (base - base.mean()) / base.std()
           + math.sqrt(1 - 0.92 ** 2) * rng.standard_normal(3300)).tolist()
    assert ba.instrument_delta("i", w, "new", new).delta >= ba.ADMISSION_BAR
    assert ba.instrument_delta("i", w, "var", var).delta < ba.ADMISSION_BAR


# ---- the register -------------------------------------------------------------------
def test_the_register_refuses_an_undated_or_unevidenced_admission():
    ok = {"family": "x", "basis": "ruling", "dated": "2026-10-12", "authority": "CL-11"}
    assert "x" in ba.admissions_from({"admissions": [ok]})
    for bad in (dict(ok, dated=""), dict(ok, authority=""), dict(ok, basis="edit"),
                dict(ok, basis="pre_ruling", dated="2026-10-05"),
                dict(ok, basis="r2")):
        with pytest.raises(ba.BreadthMisuse):
            ba.admissions_from({"admissions": [bad]})
    with pytest.raises(ba.BreadthMisuse):
        ba.admissions_from({"admissions": [ok, ok]})


def test_every_hunted_family_is_admitted_and_no_admission_is_stale():
    """CL-35's enforcement at the act: a family enters EFFECTS by edit, and
    this is the edit's check — the R2 basis or a later ruling naming it."""
    from scripts.loop_background import EFFECTS
    gap = ba.unadmitted([f for _e, f in EFFECTS], ba.load_admissions(REPO))
    assert gap == {"unadmitted": [], "stale": []}, gap


def test_a_family_added_after_r2_needs_a_ruling_or_a_measurement():
    reg = ba.load_admissions(REPO)
    for fam, adm in reg.items():
        if adm.dated >= ba.R2_RULED:
            assert adm.basis in ("ruling", "r2"), fam


# ---- the theme coverage map ------------------------------------------------------------
def _perm(**kw):
    base = dict(instruments=frozenset({tc.SPOT}),
                data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX}),
                cross_section_width=100)
    base.update(kw)
    return tc.Permissions(**base)


class _Plan:
    def __init__(self, run):
        self.run = set(run)

    def allowed(self, fam):
        return SimpleNamespace(allowed=fam in self.run)


def test_every_vocabulary_name_carries_its_requirements():
    names = set(sfm.THEMES) | set(sfm.OUT_OF_MANDATE_THEMES)
    assert names == set(tc.THEME_REQUIREMENTS)
    for req in tc.THEME_REQUIREMENTS.values():
        assert req.routes and req.existence
        for r in req.routes:
            assert r.source and r.long_leg


def test_no_hunted_family_carries_a_theme_outside_the_vocabulary():
    from scripts.loop_background import EFFECTS
    for _e, fam in EFFECTS:
        assert sfm.FAMILY_THEME[fam] in set(sfm.THEMES) | {None}, fam


def test_the_four_states_on_planted_permissions():
    hunted = ["ts_momentum", "breakout", "volume_spike", "low_vol_rank"]
    cov = tc.coverage(_perm(), hunted, _Plan(["ts_momentum", "volume_spike", "low_vol_rank"]),
                      parked=["volume_spike"])
    assert cov["momentum"].state == tc.LIVE
    assert cov["momentum"].families_withheld == ("breakout",)
    assert cov["liquidity"].state == tc.LIVE_PARKED
    assert cov["skewness"].state == tc.REACHABLE_NO_FAMILY
    assert cov["value"].state == tc.OUT_OF_MANDATE and not cov["value"].vocabulary_act_owed
    novol = tc.coverage(_perm(data=frozenset({tc.PRICE})), hunted, None)
    assert novol["liquidity"].state == tc.UNREACHABLE


def test_a_futures_permission_lights_basis_carry_as_a_vocabulary_act_never_live():
    types, _u = tc.instrument_types(["spot_equity", "commodity_futures"],
                                    ["option", "cfd"])
    cov = tc.coverage(_perm(instruments=types,
                            data=frozenset({tc.PRICE, tc.FUTURES_CURVE})), [], None)
    assert cov["carry"].state == tc.OUT_OF_MANDATE
    assert cov["carry"].vocabulary_act_owed
    assert cov["carry"].reachable_routes == ("commodity basis carry",)


def test_a_futures_class_signed_but_refused_by_the_gate_is_not_permitted():
    types, _u = tc.instrument_types(["commodity_futures"], ["future", "option"])
    assert tc.FUTURE not in types


def test_rates_carry_stays_closed_under_every_permission():
    every = _perm(instruments=frozenset({tc.SPOT, tc.FUTURE, tc.OPTION}),
                  data=frozenset({tc.PRICE, tc.VOLUME, tc.INTEREST, tc.FUTURES_CURVE,
                                  tc.ACCOUNTING_PIT, tc.OPTIONS_INDEX}),
                  accounting_width=500, short=True, leverage=True)
    cov = tc.coverage(every, [], None)
    assert "rates / FX carry" in cov["carry"].blocked_routes
    assert cov["carry"].blocked_routes["rates / FX carry"][0].startswith("SHARIA")


def test_an_accounting_route_ranks_the_accounting_panel():
    acc = _perm(data=frozenset({tc.PRICE, tc.ACCOUNTING_PIT}), accounting_width=12)
    assert not tc.coverage(acc, [], None)["value"].vocabulary_act_owed
    wide = _perm(data=frozenset({tc.PRICE, tc.ACCOUNTING_PIT}), accounting_width=60)
    assert tc.coverage(wide, [], None)["value"].vocabulary_act_owed


def test_long_only_is_recorded_not_gated():
    """Skewness is reachable long-only, and its long_leg says the premium
    lives in the short leg — a degradation, recorded."""
    cov = tc.coverage(_perm(), [], None)
    assert cov["skewness"].state == tc.REACHABLE_NO_FAMILY
    assert "short leg" in cov["skewness"].long_leg["avoid the lottery names"]


def test_an_unknown_signed_class_is_named_not_guessed():
    types, unmapped = tc.instrument_types(["spot_equity", "mystery_class"], [])
    assert types == frozenset({tc.SPOT}) and unmapped == ("mystery_class",)


def test_parked_families_reads_the_newest_park_date(tmp_path):
    d = tmp_path / "data" / "loop_state"
    d.mkdir(parents=True)
    rows = [{"kind": "AUX_FEED", "family": "old_one", "run_on": "2026-10-10"},
            {"kind": "AUX_FEED", "family": "volume_spike", "run_on": "2026-10-13"},
            {"kind": "MORE_HISTORY", "family": "ts_momentum", "run_on": "2026-10-13"}]
    (d / "bg_parked.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert tc.parked_families(str(tmp_path)) == frozenset({"volume_spike"})
    assert tc.parked_families(str(tmp_path / "nowhere")) == frozenset()


def test_held_data_measures_volume_and_point_in_time_accounting(tmp_path):
    cache = tmp_path / "data" / "cache"
    (cache / "fundamentals").mkdir(parents=True)
    (cache / "AAA_US_ohlcv.csv").write_text("date,close,volume\n", encoding="utf-8")
    (cache / "BBB_daily.csv").write_text("date,value\n", encoding="utf-8")
    pit = {"fundamentals": {"Financials": {"Balance_Sheet": {"quarterly": {
        "2026-06-30": {"filing_date": "2026-08-01"}}}}}}
    snap = {"fundamentals": {"Financials": {"Balance_Sheet": {"quarterly": {
        "2026-06-30": {"filing_date": None}}}}}}
    (cache / "fundamentals" / "A.json").write_text(json.dumps(pit), encoding="utf-8")
    (cache / "fundamentals" / "B.json").write_text(json.dumps(snap), encoding="utf-8")
    marks, width, _ev, acc = tc.held_data(str(tmp_path))
    assert {tc.PRICE, tc.VOLUME, tc.ACCOUNTING_PIT} <= marks
    assert width == 1 and acc == 1


def test_the_coverage_map_is_versioned_with_the_vocabulary():
    assert tc.COVERAGE_VERSION == "theme-coverage-1"
    assert sfm.THEME_VOCABULARY_VERSION == "theme-vocabulary-1"

"""F05 `SPAWN-ROUTE-AND-EDGE-MAP` (faults CL-42, CL-43, CL-47, CL-56, CL-143):
how a strategy was born is a closed, versioned ROUTE the spawn door reads
and every record carries; F20's regime weight VALUES ride on the birth
record; the ruled mechanism table covers every spawned family; and the
three senses of "mechanism" are stated once.

The PLANTS (RED on HEAD ce143ca before the fix, run in a throwaway worktree;
recorded in the addendum) and their GREEN twins (the same path, healthy,
green before and after). The twins call `spawn()` through `_call`, which
drops a keyword HEAD's signature does not know, so a twin reads the SAME
unchanged behaviour on both sides of the fold:

  * plant A: `spawn()` without a route is REFUSED; twin: a complete spawn
    still registers exactly one EPISODE trial whose basis carries origin and
    tier (L07's contract, unchanged).
  * plant B: a SHUT route is refused BY NAME quoting addendum 533; twin: an
    origin outside the spec's two literals is still refused.
  * plant C: the frozen record carries the regime weight VALUES passed; twin:
    a w-form outside R-CL-09's cases is still refused.
  * plant D: `stoch_rsi` and `vcp` have a RULED mechanism, `mech-v3`; twin:
    v1's seventeen and v2's one entry are unchanged.
  * plant L (the loop): the creation loop passes the route and the F20 values
    to the door and writes the route and the mechanism on the judged row;
    twin: the loop still derives the origin from the screen record (L07).

Everything else pins the vocabulary's own contract (`creation_route`), the
pool's second record version, the respawn rule, and that nothing here gates.
"""
from __future__ import annotations

import ast
import inspect
import json
import os
import pathlib

import pytest

from adaptive_apex.research import family_mechanism as fm
from adaptive_apex.research import spawn as sp
from adaptive_apex.research import trial_registry as tr

try:                                   # absent on HEAD before the fold: the
    from adaptive_apex.research import creation_route as cr   # plants go RED
except ImportError:                    # by AttributeError, the twins stay green
    cr = None

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")

E = {"E9_entry": "x", "E10_exit": "y", "E11_holding": "n", "E12_lookback": "20",
     "E13_sizing": "full notional long/flat (w_form flat)", "E14_benchmark": "hold"}

#: v1's seventeen time-series entries and v2's cs_momentum — pinned so a
#: later version can only ADD (the module's own rule: a change is a new
#: version, never an edit).
V1_V2 = {
    "trend": "time_series", "breakout": "time_series",
    "ma_cross": "time_series", "ma_crossover": "time_series",
    "faber_sma": "time_series", "macd": "time_series",
    "hull_ma": "time_series", "bollinger_squeeze": "time_series",
    "log_corridor": "time_series", "dead_cat": "time_series",
    "short_term_reversal": "time_series", "seasonality": "time_series",
    "value": "time_series", "low_volatility": "time_series",
    "martingale_dca": "time_series", "divergence": "time_series",
    "buy_and_hold": "time_series", "cs_momentum": "cross_sectional",
}


def _kw(**over):
    kw = dict(strategy_id="S1", spawned_on="2026-10-17", shape="breakout",
              convention_cutoff="2026-08-25", instrument="SPY", bar_size="1d",
              origin="mechanism-cited", origin_reference="Dennis & Eckhardt (1983)",
              mechanism_stated=True, e_fields=dict(E), route="harness")
    kw.update(over)
    return kw


def _call(pool, **kw):
    """The TWINS' door: drop a keyword HEAD's `spawn()` does not take."""
    params = inspect.signature(sp.spawn).parameters
    return sp.spawn(pool, **{k: v for k, v in kw.items() if k in params})


def _effects_pairs() -> list:
    """(effect, family) pairs the loop spawns, read from `EFFECTS` in its source."""
    tree = ast.parse(LOOP_SRC)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "EFFECTS" for t in node.targets):
            return [ast.literal_eval(elt) for elt in node.value.elts]
    raise AssertionError("EFFECTS not found in the loop's source")


# --------------------------------------------------------------------------
# PLANT A and its twin — the door needs a route
# --------------------------------------------------------------------------

def test_plant_a_a_spawn_without_a_route_is_refused(tmp_path):
    """RED on HEAD: `spawn()` had no notion of a route and froze anything."""
    kw = _kw()
    kw.pop("route")
    with pytest.raises((sp.SpawnRefused, TypeError)):
        sp.spawn(tmp_path / "p.jsonl", **kw)
    with pytest.raises(sp.SpawnRefused, match="without a route"):
        sp.spawn(tmp_path / "p.jsonl", **_kw(route=""))


def test_twin_a_a_complete_spawn_registers_one_episode_trial_with_its_provenance(tmp_path):
    pool = tmp_path / "p.jsonl"
    s = _call(pool, **_kw())
    trials = tr.read(pool)
    assert len(trials) == 1 and trials[0].trial_type is tr.TrialType.EPISODE
    assert "origin mechanism-cited: Dennis" in trials[0].basis
    assert "tier known_known" in trials[0].basis and s.tier == "known_known"


# --------------------------------------------------------------------------
# PLANT B and its twin — SHUT and UNRULED routes are refused by name
# --------------------------------------------------------------------------

@pytest.mark.parametrize("route, status, cite", [
    ("regime-conditioned", "SHUT", "addendum 533"),
    ("re-entry", "SHUT", "addendum 533"),
    ("pooled-fit", "UNRULED", "CL-45"),
    ("ensemble", "UNRULED", "CL-51"),
    ("risk-reward-variant", "UNRULED", "triple_barrier_exit"),
])
def test_plant_b_a_shut_or_unruled_route_is_refused_quoting_its_ruling(tmp_path, route, status, cite):
    """RED on HEAD: nothing at the door read the ruling of addendum 533 R4."""
    with pytest.raises(sp.SpawnRefused) as exc:
        sp.spawn(tmp_path / "p.jsonl", **_kw(route=route))
    msg = str(exc.value)
    assert route in msg and status in msg and cite in msg
    assert not (tmp_path / "p.jsonl").exists(), "a refused route registers nothing"


def test_plant_b_an_unlisted_route_is_refused_naming_the_version(tmp_path):
    with pytest.raises(sp.SpawnRefused, match="route-v1"):
        sp.spawn(tmp_path / "p.jsonl", **_kw(route="telepathy"))
    with pytest.raises(sp.SpawnRefused):
        sp.spawn(tmp_path / "p.jsonl", **_kw(route=cr.UNRECORDED))


def test_twin_b_an_origin_outside_the_two_literals_is_still_refused(tmp_path):
    with pytest.raises(sp.SpawnRefused):
        _call(tmp_path / "p.jsonl", **_kw(origin="made-up"))


def test_the_open_routes_are_admitted_and_frozen_on_the_record_and_the_row(tmp_path):
    pool = tmp_path / "p.jsonl"
    for i, route in enumerate((cr.SWEEP, cr.UU_LEAD, cr.HOLD_PREMIUM,
                               cr.BUCKET_VERDICT, cr.HARNESS)):
        s = sp.spawn(pool, **_kw(strategy_id=f"S{i}", route=route))
        assert s.route == route
    rows = [json.loads(l) for l in pool.read_text(encoding="utf-8").splitlines()]
    assert [r["route"] for r in rows] == [cr.SWEEP, cr.UU_LEAD, cr.HOLD_PREMIUM,
                                          cr.BUCKET_VERDICT, cr.HARNESS]
    assert {t.trial_id: t.route for t in tr.read(pool)}["S0"] == cr.SWEEP


def test_cross_sectional_reads_r_cl_27s_first_condition_from_the_ruled_table(tmp_path):
    pool = tmp_path / "p.jsonl"
    with pytest.raises(sp.SpawnRefused, match="needs the family"):
        sp.spawn(pool, **_kw(route=cr.CROSS_SECTIONAL))
    with pytest.raises(sp.SpawnRefused, match="basket wearing a strategy"):
        sp.spawn(pool, **_kw(route=cr.CROSS_SECTIONAL, shape="ma_cross", family="ma_cross"))
    # cs_momentum is the one ratified cross_sectional family (mech-v2)
    assert cr.admit(cr.CROSS_SECTIONAL, family="cs_momentum").status == cr.OPEN


def test_the_vocabulary_is_closed_versioned_and_every_entry_names_its_ruling():
    assert cr.ROUTE_VERSION == "route-v1"
    assert set(cr.statuses().values()) <= set(cr.STATUSES)
    for r in cr.ROUTES.values():
        assert len(r.basis) >= 40, r.name
        if r.status != cr.OPEN:
            assert ("addendum 533" in r.basis or "CL-" in r.basis), r.name
    assert cr.HARNESS not in cr.CREATION_ROUTES and cr.SWEEP in cr.CREATION_ROUTES
    assert {r for r, s in cr.statuses().items() if s == cr.OPEN} == {
        cr.SWEEP, cr.UU_LEAD, cr.HOLD_PREMIUM, cr.BUCKET_VERDICT, cr.CROSS_SECTIONAL, cr.HARNESS}
    assert {r for r, s in cr.statuses().items() if s == cr.SHUT} == {cr.REGIME_CONDITIONED, cr.RE_ENTRY}


def test_route_has_no_default_in_the_door_signature():
    """L07's lesson as a pin: a default here would stamp every caller alike."""
    p = inspect.signature(sp.spawn).parameters["route"]
    assert p.default is inspect.Parameter.empty and p.kind is inspect.Parameter.KEYWORD_ONLY
    assert "tier" not in inspect.signature(sp.spawn).parameters   # R-CL-05, unchanged


# --------------------------------------------------------------------------
# the pool's second record version (CL-43)
# --------------------------------------------------------------------------

def test_a_version_one_row_reads_with_route_none_and_folds_as_unrecorded(tmp_path):
    pool = tmp_path / "p.jsonl"
    v1 = {k: None for k in tr.RECORD_FIELDS}
    v1.update(event="REGISTERED", trial_id="OLD", date="2026-09-01", trial_type="episode",
              basis="spawned from shape 'trend' via shape-family-map-1 (cutoff x); "
                    "origin mechanism-cited: background sweep; screen S; tier known_known",
              retrospective=False)
    pool.write_text(json.dumps(v1) + "\n", encoding="utf-8")
    sp.spawn(pool, **_kw(strategy_id="NEW", route=cr.SWEEP))
    trials = {t.trial_id: t for t in tr.read(pool)}
    assert trials["OLD"].route is None and trials["NEW"].route == cr.SWEEP
    fold = cr.fold_pool(pool)
    assert fold["spawn_rows"] == 2 and fold[cr.UNRECORDED] == 1
    assert fold["by_route"] == {cr.SWEEP: 1} and fold["creation_routes"][cr.SWEEP] == 1
    # a row missing one of version 1's fields is still refused
    pool.write_text('{"trial_id": "T", "date": "2026-10-17"}\n', encoding="utf-8")
    with pytest.raises(tr.TrialRegistryMisuse, match="is missing"):
        tr.read(pool)


def test_fold_judged_keeps_unrecorded_apart_and_counts_passes_by_route():
    rows = [{"route": cr.SWEEP, "final_pass": True}, {"route": cr.SWEEP, "final_pass": False},
            {"final_pass": True}, {"route": None, "final_pass": False}]
    f = cr.fold_judged(rows)["by_route"]
    assert f[cr.SWEEP] == {"judged": 2, "passed": 1}
    assert f[cr.UNRECORDED] == {"judged": 2, "passed": 1}


def test_a_respawn_carries_its_route_and_refuses_to_change_it(tmp_path):
    pool = tmp_path / "p.jsonl"
    s = sp.spawn(pool, **_kw(route=cr.SWEEP, regime_weight_values={"weights": {"a": 0.6}}))
    r = sp.respawn(pool, predecessor=s, new_strategy_id="S2", spawned_on="2026-10-18")
    assert r.route == cr.SWEEP and r.regime_weight_values == {"weights": {"a": 0.6}}
    with pytest.raises(sp.SpawnRefused, match="cannot change its route"):
        sp.respawn(pool, predecessor=s, new_strategy_id="S3", spawned_on="2026-10-18",
                   route=cr.HOLD_PREMIUM)
    # a predecessor constructed before route-v1 must be given its route
    pre = sp.SpawnedStrategy(strategy_id="P", spawned_on="2026-09-01", binding=s.binding,
                             instrument="SPY", bar_size="1d", origin="mechanism-cited",
                             origin_reference="see the P row", tier="known_known",
                             w_form="flat", e_fields=dict(E), has_silent_e_field=False)
    assert pre.route is None
    with pytest.raises((sp.SpawnRefused, TypeError)):
        sp.respawn(pool, predecessor=pre, new_strategy_id="P2", spawned_on="2026-10-18")
    assert sp.respawn(pool, predecessor=pre, new_strategy_id="P3", spawned_on="2026-10-18",
                      route=cr.SWEEP).route == cr.SWEEP


# --------------------------------------------------------------------------
# PLANT C and its twin — F20's values ride on the birth record (CL-56)
# --------------------------------------------------------------------------

def test_plant_c_the_frozen_record_carries_the_regime_weight_values_passed(tmp_path):
    """RED on HEAD: the record carried the WORD flat and no values."""
    values = {"window_kind": "in_sample", "weights": {"calm": 0.71, "volatile": 0.44},
              "cells": {"calm": {"observations": 120}}, "use": "F20: recorded, not acted on"}
    s = sp.spawn(tmp_path / "p.jsonl", **_kw(regime_weight_values=values))
    assert s.regime_weight_values == values and s.w_form == "flat"
    none = sp.spawn(tmp_path / "q.jsonl", **_kw())
    assert none.regime_weight_values is None, "no estimate supplied is a stated absence, never a flat map"


def test_twin_c_a_w_form_outside_r_cl_09s_cases_is_still_refused(tmp_path):
    with pytest.raises(sp.SpawnRefused):
        _call(tmp_path / "p.jsonl", **_kw(w_form="whatever-fits"))


def test_nothing_here_acts_on_the_weights():
    """The nested test applies weights; spawn records. Pinned on the source."""
    src = inspect.getsource(sp)
    assert "regime_weight_test" not in src.split('"""', 2)[2]   # outside the docstring
    assert "probabilistic_sharpe" not in src


# --------------------------------------------------------------------------
# PLANT D and its twin — mech-v3 (CL-143, ruled addendum 759)
# --------------------------------------------------------------------------

def test_plant_d_stoch_rsi_and_vcp_have_a_ruled_mechanism_under_mech_v3():
    """RED on HEAD: `mechanism_of` raised MechanismMisuse on both."""
    assert fm.mechanism_of("stoch_rsi") == ("time_series", fm.MECHANISM_VERSION)
    assert fm.mechanism_of("vcp") == ("time_series", fm.MECHANISM_VERSION)
    # mech-v3 entered them (addendum 759); mech-v4 (addendum 779) came the next
    # day and is a later version, never an edit of v3's two.
    assert "mech-v3" in fm.PREVIOUS_MECHANISM_VERSIONS
    assert fm.PREVIOUS_MECHANISM_VERSIONS[:2] == ("mech-v1", "mech-v2")


def test_twin_d_v1_and_v2_entries_are_unchanged():
    for fam, mech in V1_V2.items():
        assert fm.FAMILY_MECHANISM[fam] == mech, fam


def test_cl143s_sixteen_are_ruled_and_the_judge_keys_by_the_rules_family():
    """CL-143 measured sixteen EFFECTS entries against the table by EFFECT
    name and found two unlisted; both are ruled now, so all sixteen effect
    names resolve. The judge, though, reads `mechanism_of(family)` with the
    RULE's family (`G5Annotation(edge_class=family)`), under which several
    effects spawn as a differently named rule — found by this build's gate
    on its first run and logged through the fault door (see the F05 addendum),
    a ruling Hussain owns. This test pins what IS ruled and does not paper
    over the key gap: the gate's real leg reports it by name."""
    effects = {e for e, _ in _effects_pairs()}
    sixteen = {"trend", "value", "seasonality", "short_term_reversal", "breakout",
               "faber_sma", "ma_crossover", "stoch_rsi", "bollinger_squeeze", "macd",
               "hull_ma", "log_corridor", "vcp", "divergence", "dead_cat", "martingale_dca"}
    assert sixteen <= effects
    assert all(e in fm.FAMILY_MECHANISM for e in sixteen)
    assert 'G5Annotation(edge_class=family' in LOOP_SRC   # the judge's key is the rule's family


# --------------------------------------------------------------------------
# PLANT L and its twin — the loop's call site
# --------------------------------------------------------------------------

def test_plant_l_the_loop_names_its_route_passes_f20_and_writes_both_on_the_row():
    """RED on HEAD: the loop passed no route and no values, and the judged row
    carried neither the route nor the mechanism the judge had read."""
    assert "route=_rt.SWEEP" in LOOP_SRC
    assert "regime_weight_values=_f20_values" in LOOP_SRC
    assert 'row["route"] = strategy.route' in LOOP_SRC
    assert '"mechanism": ({"mechanism": verdict.mechanism' in LOOP_SRC
    # the F20 values are fitted BEFORE the spawn call, on the development window
    assert LOOP_SRC.index("_f20_values = cf.regime_weights(") < LOOP_SRC.index("route=_rt.SWEEP")
    assert 'cf.regime_returns_from(labels, dated[:dev_n]),\n            window_kind="in_sample")' in LOOP_SRC


def test_twin_l_the_loop_still_derives_the_origin_from_the_screen_record():
    assert 'origin = ("mechanism-cited" if srec.tier == "known_known"' in LOOP_SRC


# --------------------------------------------------------------------------
# F17's word (CL-47)
# --------------------------------------------------------------------------

def test_the_three_senses_of_mechanism_are_stated_once_on_the_spec_literals():
    assert set(sp.ORIGINS) == {"mechanism-cited", "lab-found"}
    assert "PUBLISHED EFFECT" in sp.ORIGINS["mechanism-cited"]
    assert "family_mechanism" in sp.ORIGINS["mechanism-cited"]
    assert "edge_screen.hypothesis" in sp.ORIGINS["mechanism-cited"]
    spec = (REPO / "amos_creation_loop_v21.yaml").read_text(encoding="utf-8")
    assert "origin (mechanism-cited | lab-found)" in spec, "the literals are the spec's; renaming is a §51 act"


def test_the_vault_glossary_carries_the_creation_terms():
    from adaptive_apex.governance.vault_path import vault_root
    vault = vault_root()
    g = vault / "06-reference" / "glossary.md"
    if not g.exists():
        pytest.skip("vault not granted to this run")
    text = g.read_text(encoding="utf-8")
    assert "Creation terms" in text
    for term in ("**Effect**", "**Mechanism (causal)**", "**Mechanism (structural)**",
                 "**Shape**", "**Family**", "**Convention**", "**Strategy**", "**Route**"):
        assert term in text, term


# --------------------------------------------------------------------------
# PLANT E and its twin — the CHECK repair (CL-143's engineering half; its own
# act, committed separately per R3)
# --------------------------------------------------------------------------

def test_plant_e_an_unlisted_family_is_refused_not_raised_by_the_permission():
    """RED on HEAD e23404c: `multi_spawn_permitted` propagated MechanismMisuse
    where the module's docstring promised a refusal."""
    ok, why = fm.multi_spawn_permitted("mystery_family", pooled_conventions_ruled=True)
    assert ok is False and "no mechanism ruled" in why and "never guessed" in why


def test_twin_e_mechanism_of_still_raises_so_the_judge_can_record_the_gap():
    with pytest.raises(fm.MechanismMisuse, match="no mechanism ruled"):
        fm.mechanism_of("mystery_family")
    # and the ruled cases are unchanged: single-first for time series
    ok, why = fm.multi_spawn_permitted("ma_cross", pooled_conventions_ruled=True)
    assert not ok and "single-first" in why


# --------------------------------------------------------------------------
# PLANT F and its twin — mech-v4 (CL-310, RULED addendum 779)
# --------------------------------------------------------------------------

MECH_V4 = {"ts_momentum": "time_series", "stretch_reversion": "time_series",
           "rsi_reversion": "time_series", "vrp_timing": "time_series",
           "aux_trend": "time_series", "lead_lag": "time_series",
           "aux_extreme": "time_series", "volume_spike": "time_series",
           "low_vol_rank": "cross_sectional"}


def test_plant_f_every_family_the_loop_spawns_resolves_under_the_judges_key():
    """RED on HEAD d032adc: nine of twenty-two families read no mechanism under
    the key the judge uses. mech-v4 (Hussain, "accepted", addendum 779)."""
    # mech-v5 (CL-473, 2026-11-02) added the two swing families and changed no
    # v4 entry; the version pin moved with it, the resolution check did not.
    # mech-v6 (CL-517, 2026-11-03) added the sub-day family and changed no v4
    # or v5 entry; the pin moved again, the resolution check did not.
    # ~~assert fm.MECHANISM_VERSION == "mech-v7"~~  # v7 2026-11-06 (CL-577) changed no v4 entry either
    # mech-v8 (CL-777, 2026-11-18) added abnormal_fall_fx and changed no earlier entry; the pin moves, the
    # resolution check below does not.
    # ~~assert fm.MECHANISM_VERSION == "mech-v8"~~
    # mech-v9 (CL-777 wave 4, 2026-11-20) added abnormal_rise_fx and abnormal_day_momentum and changed no
    # earlier entry; the pin moves, the resolution check below does not.
    assert fm.MECHANISM_VERSION == "mech-v9"
    assert "mech-v8" in fm.PREVIOUS_MECHANISM_VERSIONS
    assert "mech-v7" in fm.PREVIOUS_MECHANISM_VERSIONS
    assert "mech-v4" in fm.PREVIOUS_MECHANISM_VERSIONS
    assert "mech-v5" in fm.PREVIOUS_MECHANISM_VERSIONS
    for fam, mech in MECH_V4.items():
        assert fm.mechanism_of(fam) == (mech, fm.MECHANISM_VERSION), fam
        assert fm.FAMILY_MECHANISM[fam] == mech, fam
    unresolved = [f for _, f in _effects_pairs() if f not in fm.FAMILY_MECHANISM]
    assert unresolved == [], unresolved
    # (iii): a ranking rule is cross_sectional, and R-CL-27's second condition
    # still refuses its multi until pooled conventions are ruled
    ok, why = fm.multi_spawn_permitted("low_vol_rank", pooled_conventions_ruled=False)
    assert not ok and "second condition" in why
    assert fm.multi_spawn_permitted("low_vol_rank", pooled_conventions_ruled=True)[0]


def test_twin_f_v1_to_v3_entries_are_unchanged_by_v4():
    for fam, mech in {**V1_V2, "stoch_rsi": "time_series", "vcp": "time_series"}.items():
        assert fm.FAMILY_MECHANISM[fam] == mech, fam
    assert fm.PREVIOUS_MECHANISM_VERSIONS[:3] == ("mech-v1", "mech-v2", "mech-v3")

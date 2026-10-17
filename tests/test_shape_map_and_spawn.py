"""The map that refuses to guess, and the freeze that costs a trial to undo."""

from __future__ import annotations

import pytest

from adaptive_apex.research.shape_family_map import (
    MAP_VERSION, NO_CONVENTION_FAMILIES, SHAPE_TO_FAMILY, SpecSilent, bind)
from adaptive_apex.research.spawn import (
    SPEC_SILENT, SpawnRefused, respawn, spawn)
from adaptive_apex.research.trial_registry import count, read

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _spawn(pool, **overrides):
    kw = dict(strategy_id="NEW1", spawned_on="2026-08-28", shape="breakout",
              convention_cutoff="2026-08-25", instrument="SPY",
              bar_size="1d", origin="mechanism-cited",
              origin_reference="Dennis & Eckhardt (1983), Turtle System 1",
              mechanism_stated=True, e_fields=dict(E_FIELDS),
              route="harness")
    kw.update(overrides)
    return spawn(pool, **kw)


# ------------------------------------------------------------------- the map

def test_the_eleven_targets_are_exactly_the_checklists_families():
    targets = set(SHAPE_TO_FAMILY.values())
    assert targets == {
        "breakout", "ma_cross", "ts_momentum", "xs_momentum",
        "stretch_reversion", "rsi_reversion", "vol_target", "seasonality",
        "ratio", "threshold_macro", "event"}, (
        "the map's range must be E15a's eleven — no more, no fewer")


def test_an_unknown_shape_is_spec_silent_never_nearest_neighbour():
    """Wedging an unknown shape into the nearest family is the documented
    cause of the 74-collapse."""
    with pytest.raises(SpecSilent, match="74-collapse"):
        bind("index_add_frontrun", convention_cutoff="2026-08-25")


def test_a_dated_event_shape_binds_to_event_not_breakout():
    """THE 74-collapse case, by name: the shape that was wedged now has its
    own slot."""
    b = bind("dated_event", convention_cutoff="2026-08-26")
    assert b.family == "event"


def test_a_shape_landing_on_a_no_convention_family_is_spec_silent():
    assert "threshold_macro" in NO_CONVENTION_FAMILIES
    with pytest.raises(SpecSilent, match="NO convention"):
        bind("threshold", convention_cutoff="2026-08-25")


def test_the_binding_carries_the_map_version_and_cutoff():
    b = bind("calendar", convention_cutoff="2026-08-25")
    assert b.map_version == MAP_VERSION
    assert b.convention_cutoff == "2026-08-25"
    assert b.family == "seasonality"


def test_a_binding_without_a_cutoff_is_refused():
    """F19 records the cutoff; a binding without one cannot be checked against
    pre-cutoff validation later (R-CL-18)."""
    with pytest.raises(SpecSilent, match="cutoff"):
        bind("breakout", convention_cutoff="  ")


def test_the_lookup_takes_nothing_but_the_shape():
    """Mechanism decides — never score, never regime. The temptation is
    unrepresentable: bind() has no score or regime parameter."""
    import inspect
    params = set(inspect.signature(bind).parameters)
    assert params == {"shape", "convention_cutoff"}


# ------------------------------------------------------------------ the spawn

def test_spawn_registers_exactly_one_prospective_trial(tmp_path):
    pool = tmp_path / "pool.jsonl"
    _spawn(pool)
    assert count(pool) == 1
    (trial,) = read(pool)
    assert trial.trial_id == "NEW1"
    assert trial.retrospective is False, "a spawn's trial is PROSPECTIVE"
    assert trial.result_summary is None, "registered before any result exists"


def test_the_tier_is_derived_and_cannot_be_supplied():
    """A caller who could pass tier= would upgrade its own deflation hurdle."""
    import inspect
    from adaptive_apex.research.spawn import spawn as fn
    assert "tier" not in inspect.signature(fn).parameters


@pytest.mark.parametrize("origin,mech,expected", [
    ("mechanism-cited", True, "known_known"),
    ("mechanism-cited", False, "known_known"),
    ("lab-found", True, "known_unknown"),
    ("lab-found", False, "unknown_unknown"),
])
def test_the_tier_derivation_is_the_specs(tmp_path, origin, mech, expected):
    pool = tmp_path / "pool.jsonl"
    s = _spawn(pool, origin=origin, mechanism_stated=mech,
               origin_reference="trial T99" if origin == "lab-found"
               else "Jegadeesh & Titman (1993)")
    assert s.tier == expected


def test_a_blank_e_field_is_refused_but_spec_silent_is_a_value(tmp_path):
    """R-CL-24: blanks block; SPEC SILENT advances but is flagged."""
    pool = tmp_path / "pool.jsonl"
    broken = dict(E_FIELDS, E10_exit="")
    with pytest.raises(SpawnRefused, match="refuses to advance on a blank"):
        _spawn(pool, e_fields=broken)

    silent = dict(E_FIELDS, E10_exit=SPEC_SILENT)
    s = _spawn(pool, e_fields=silent)
    assert s.has_silent_e_field is True, (
        "the flag that bars `passed` at the scorecard must be set")


def test_the_frozen_strategy_cannot_be_amended(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _spawn(pool)
    with pytest.raises(Exception):
        s.instrument = "QQQ"


def test_a_respawn_needs_a_new_id_and_costs_a_second_trial(tmp_path):
    pool = tmp_path / "pool.jsonl"
    first = _spawn(pool)
    with pytest.raises(SpawnRefused, match="SAME id"):
        respawn(pool, predecessor=first, new_strategy_id="NEW1",
                spawned_on="2026-08-29")
    second = respawn(pool, predecessor=first, new_strategy_id="NEW2",
                     spawned_on="2026-08-29", bar_size="4h")
    assert second.respawn_of == "NEW1"
    assert second.bar_size == "4h"
    assert count(pool) == 2, "the change cost a trial"
    assert "respawn of NEW1" in [t for t in read(pool)
                                 if t.trial_id == "NEW2"][0].basis


def test_spawning_a_silent_shape_fails_before_any_trial_is_written(tmp_path):
    """SPEC SILENT propagates from the map THROUGH spawn, and the pool must
    not carry a trial for a strategy that was never admitted."""
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(SpecSilent):
        _spawn(pool, shape="threshold")
    assert count(pool) == 0


@pytest.mark.parametrize("field,value,match", [
    ("origin", "found-somewhere", "neither mechanism-cited nor lab-found"),
    ("origin_reference", " ", "never blank"),
    ("w_form", "adaptive", "nobody pre-registered"),
    ("instrument", "", "blank is not a binding"),
])
def test_the_station_refusals(tmp_path, field, value, match):
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(SpawnRefused, match=match):
        _spawn(pool, **{field: value})


def test_w_is_recorded_not_acted_on(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _spawn(pool, w_form="extremes-only")
    assert s.w_form == "extremes-only"
    # nothing in the spawned record carries an APPLIED weight
    assert not hasattr(s, "weighted_returns")

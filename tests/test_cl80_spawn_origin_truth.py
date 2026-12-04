"""F05 / CL-80 — a spawn's ORIGIN is checked against the inventory at its one owner.

THE GAP (R3). `spawn.ORIGINS` defines `mechanism-cited` as *"the strategy cites
a PUBLISHED EFFECT from the known-knowns inventory"*, and `_derive_tier` turns it
into `known_known` (R-CL-05, the tier derived and unsuppliable). But nothing
CHECKED the claim: `spawn()` accepted `mechanism-cited` for any shape and family,
so every caller restated the origin itself. L07 (addendum 595) fixed the
creation loop's call; the side loops still passed the literal, and the live
re-checks (`run_convention_recheck` -CC/-CR, `run_bound_rejudge` -RB,
`run_presample_rejudge` -PRE) INHERITED the origin from the original's pre-L07
pool record, so new live registrations kept reading `tier known_known` on
known-unknown families (measured 2026-12-04 on `data/trials/kc4_pool.jsonl`).

PLANTS fail on HEAD 1eb1feb7; TWINS pass on HEAD and after.
"""

from __future__ import annotations

import ast
import os

import pytest

from adaptive_apex.research import spawn as sp
from adaptive_apex.research.trial_registry import read as read_pool

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

E = {"E9_entry": "x", "E10_exit": "x", "E11_holding": "x",
     "E12_lookback": "x", "E13_sizing": "x", "E14_benchmark": "x"}


def _spawn(tmp_path, *, shape, family, origin, sid="S-T-1", mech=True):
    return sp.spawn(tmp_path / "pool.jsonl", strategy_id=sid,
                    spawned_on="2026-12-04", shape=shape,
                    convention_cutoff="2026-08-25", instrument="SPY",
                    bar_size="1d", origin=origin,
                    origin_reference="a reference", mechanism_stated=mech,
                    e_fields=E, route="sweep", family=family)


# ---------------------------------------------------------------- plants

def test_plant_mechanism_cited_on_a_family_the_inventory_does_not_carry_is_refused(tmp_path):
    """Faber's moving-average filter is a KNOWN-UNKNOWN (grade B), not an
    inventory effect. HEAD registers it as `tier known_known`."""
    with pytest.raises(sp.SpawnRefused, match="inventory"):
        _spawn(tmp_path, shape="ma_cross", family="ma_cross",
               origin="mechanism-cited")
    assert not os.path.exists(tmp_path / "pool.jsonl") or not list(
        read_pool(tmp_path / "pool.jsonl"))


def test_plant_an_inventory_shape_under_another_rules_family_is_refused(tmp_path):
    """`bollinger_squeeze` shares the breakout SHAPE but is not the breakout
    effect's family; citing the effect for it claims what it cannot cite."""
    with pytest.raises(sp.SpawnRefused, match="inventory"):
        _spawn(tmp_path, shape="breakout", family="bollinger_squeeze",
               origin="mechanism-cited")


def test_plant_origin_for_derives_the_origin_from_the_inventory():
    assert sp.origin_for("ma_cross", "ma_cross") == "lab-found"
    assert sp.origin_for("breakout", "bollinger_squeeze") == "lab-found"
    assert sp.origin_for("trend", "ts_momentum") == "mechanism-cited"
    assert sp.origin_for("trend") == "mechanism-cited"       # canonical family
    assert sp.origin_for("ratio") == "mechanism-cited"       # carry: family None
    assert sp.origin_for("stretch", "divergence") == "lab-found"


def test_plant_a_frozen_strategy_cannot_carry_an_origin_its_tier_contradicts():
    """The side loops built `SpawnedStrategy` directly with
    `origin="mechanism-cited"` and `tier="known_unknown"`: one record, two
    answers."""
    from adaptive_apex.research.shape_family_map import bind
    with pytest.raises(sp.SpawnRefused, match="tier"):
        sp.SpawnedStrategy(
            strategy_id="S-X", spawned_on="2026-12-04",
            binding=bind("ma_cross", convention_cutoff="2026-08-25"),
            instrument="ISUS", bar_size="1d", origin="mechanism-cited",
            origin_reference="r", tier="known_unknown", w_form="flat",
            e_fields=E, has_silent_e_field=False)


def _origin_args():
    """Every `origin=` keyword handed to spawn/respawn/SpawnedStrategy by a
    production script (simulations `mc_*` and measurers `measure_*` excepted:
    they plant the defect on purpose)."""
    out = []
    sdir = os.path.join(REPO, "scripts")
    for name in sorted(os.listdir(sdir)):
        if not name.endswith(".py") or name.startswith(("mc_", "measure_")):
            continue
        path = os.path.join(sdir, name)
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read(), filename=path)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            fname = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if fname not in ("spawn", "SpawnedStrategy"):
                continue
            for kw in node.keywords:
                if kw.arg == "origin":
                    out.append((name, node.lineno, kw.value))
    return out


def test_plant_no_production_script_states_or_inherits_an_origin():
    """An origin is DERIVED (`spawn.origin_for`) or taken from the screen
    record that owns it — never a string literal, and never lifted out of an
    older record (`ident[1]`), which carried the pre-L07 literal forward."""
    bad = [(n, ln, ast.dump(v)[:60]) for n, ln, v in _origin_args()
           if isinstance(v, (ast.Constant, ast.Subscript))]
    assert bad == [], bad


# ---------------------------------------------------------------- twins

def test_twin_a_cited_inventory_effect_registers_known_known(tmp_path):
    s = _spawn(tmp_path, shape="trend", family="ts_momentum",
               origin="mechanism-cited")
    assert s.tier == "known_known"
    (t,) = list(read_pool(tmp_path / "pool.jsonl"))
    assert "origin mechanism-cited" in t.basis and "tier known_known" in t.basis


def test_twin_lab_found_with_a_mechanism_registers_known_unknown(tmp_path):
    s = _spawn(tmp_path, shape="ma_cross", family="ma_cross",
               origin="lab-found")
    assert s.tier == "known_unknown"


def test_twin_a_truthful_predecessor_respawns_with_its_origin(tmp_path):
    p = _spawn(tmp_path, shape="stretch", family="stretch_reversion",
               origin="mechanism-cited")
    s = sp.respawn(tmp_path / "pool.jsonl", predecessor=p,
                   new_strategy_id="S-T-2", spawned_on="2026-12-04")
    assert (s.origin, s.tier) == ("mechanism-cited", "known_known")


def test_twin_the_creation_loop_derives_its_origin_from_the_screen_record():
    """L07's call stays as it was: a Name bound from `srec.tier`, not a literal."""
    hits = [(n, v) for n, _ln, v in _origin_args() if n == "loop_background.py"]
    assert hits and all(isinstance(v, ast.Name) for _n, v in hits)

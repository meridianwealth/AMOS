"""F74 / CL-512 and CL-757: the spawn-provenance gate drives the SHIPPED binding,
and its plants can all run.

THE GAP THESE TESTS PIN (`research/R-CL512-spawn-provenance-i7.md`). The gate
`scripts/mc_spawn_provenance.py` says its target is "the shipped path", but its
`spawn_one` passed no `family=`, so it bound by SHAPE (map version 1) while the
loop binds by RULE (map version 2, addendum 694). The three rule-convention
families (`shape_family_map.RULE_CONVENTIONS`) were refused as SPEC SILENT and
the gate read FAILED on I7 on every close. Separately, since F98 / CL-544 the
trial registry's reader refuses a row missing a `RECORD_FIELDS` member, and
`--plant-new-field` crashed the gate instead of reading I6 RED (CL-757).

The pin that the LOOP passes `family=` reads the loop's own source, never a
copy of it: the gate is right only while the loop keeps binding by rule.
"""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "mc_spawn_provenance.py"
LOOP = REPO / "scripts" / "loop_background.py"


def _gate():
    # The gate rewraps sys.stdout at import (a UTF-8 TextIOWrapper over the
    # buffer); left in place it would close the capture stream when collected.
    # Detach the gate's wrapper (which leaves the buffer open) and restore.
    saved = sys.stdout
    spec = importlib.util.spec_from_file_location("mc_spawn_provenance_t", GATE)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    finally:
        if sys.stdout is not saved:
            sys.stdout.detach()
        sys.stdout = saved
    return mod


def _rule_convention_effects(g):
    from adaptive_apex.research.shape_family_map import RULE_CONVENTIONS
    return [(e, f) for e, f in g.TABLES["EFFECTS"] if f in RULE_CONVENTIONS]


# ------------------------------------------------- the plant and its twin
def test_plant_a_shape_only_drive_refuses_the_rule_convention_families(monkeypatch):
    """RED plant: the gate's drive with `family=` stripped is HEAD's defect —
    every rule-convention family breaches I7 as SPEC SILENT."""
    g = _gate()
    expected = _rule_convention_effects(g)
    assert expected, "no rule-convention family in the loop's EFFECTS"
    real = g.sp.spawn

    def shape_only(pool_path, **kw):
        kw.pop("family", None)
        # F05 / CL-1090 (session A1, 2026-12-05): a shape-only caller derives
        # its origin from what it passes, as CL-80 requires of every caller.
        # Without this the kept 'mechanism-cited' origin was refused by CL-80
        # BEFORE the spec check, so this plant read SpawnRefused, not the
        # SpecSilent defect it plants. A test-side repair of the plant only:
        # what the gate requires is unchanged.
        kw["origin"] = g.sp.origin_for(kw["shape"], None)
        return real(pool_path, **kw)

    monkeypatch.setattr(g.sp, "spawn", shape_only)
    r = g.run()
    assert "I7" in r["breaches"]
    assert "SpecSilent" in r["breaches"]["I7"]
    assert r["families"] == len(g.TABLES["EFFECTS"]) - len(expected)


def test_twin_the_shipped_drive_spawns_every_family_clean():
    """GREEN twin: the same path, binding by rule, spawns all of EFFECTS with
    no breach."""
    g = _gate()
    r = g.run()
    assert r["breaches"] == {}
    assert r["families"] == len(g.TABLES["EFFECTS"])
    spawned = {row["eff_name"] for row in r["rows"]}
    for eff, _fam in _rule_convention_effects(g):
        assert eff in spawned


# ------------------------------------------- the loop binds by rule (its source)
def test_the_loops_own_spawn_call_passes_the_rules_family():
    """Read from `scripts/loop_background.py` itself: its `spawn(` call carries
    `family=`. If this fails, the gate's drive is no longer the shipped path."""
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call)
             and getattr(n.func, "id", getattr(n.func, "attr", None)) == "spawn"
             and any(k.arg == "shape" for k in n.keywords)]
    assert calls, "the loop's spawn call was not found"
    for c in calls:
        assert any(k.arg == "family" for k in c.keywords), (
            f"loop_background.py:{c.lineno} spawns without family=")


# ---------------------------------------------- CL-757: the reader guard
def test_new_field_plant_runs_and_reads_i6_red():
    g = _gate()
    r = g.run("new-field")
    assert "I6" in r["breaches"]


def test_a_reader_refusal_with_no_plant_still_fails_loudly(monkeypatch):
    """The guard cannot hide a real refusal: on the clean arm it re-raises."""
    from adaptive_apex.research.trial_registry import TrialRegistryMisuse
    g = _gate()

    def refuse(_pool):
        raise TrialRegistryMisuse("planted refusal")

    monkeypatch.setattr(g, "read", refuse)
    with pytest.raises(TrialRegistryMisuse):
        g.run()


def test_a_reader_refusal_under_a_plant_is_that_runs_breach(monkeypatch):
    from adaptive_apex.research.trial_registry import TrialRegistryMisuse
    g = _gate()

    def refuse(_pool):
        raise TrialRegistryMisuse("planted refusal")

    monkeypatch.setattr(g, "read", refuse)
    r = g.run("faber-everywhere")
    assert "planted refusal" in r["breaches"].get("I7", "")

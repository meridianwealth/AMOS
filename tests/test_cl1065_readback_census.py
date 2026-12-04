"""F217 / CL-1065, R-CL1065-2 (research/R-CL1065-2-readback-audit-four-steps.md, READY):
the read-back census (R-1) and the allocator's find_instruments record (R-2).

Plants are RED on the commit before the build (the module and the function did not exist);
twins hold the healthy path. Pure: the census runs over in-memory sources.
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import readback_census as rc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def sources():
    return rc.load(ROOT)


def _plant(fn: str, field: str) -> str:
    return f"\n\ndef {fn}(row):\n    return row.get(\"{field}\")\n"


def test_the_tree_reads_clean(sources):
    r = rc.check(sources)
    assert (r["undeclared"], r["forbidden"], r["stale"]) == ([], [], [])
    assert r["readers"] == sum(len(d) for p, d in rc.DECLARED.items() if p in sources)


@pytest.mark.parametrize("chooser", rc.RULE_CHOOSERS)
def test_plant_a_held_out_read_in_a_rule_chooser_is_forbidden(sources, chooser):
    s = dict(sources)
    s[chooser] += _plant("planted_reader", "final_pass")
    r = rc.check(s)
    assert r["forbidden"] == [(chooser, "planted_reader")]


@pytest.mark.parametrize("chooser", rc.RULE_CHOOSERS)
def test_twin_a_development_read_on_the_same_path_is_silent(sources, chooser):
    s = dict(sources)
    s[chooser] += _plant("planted_reader", "stage")
    r = rc.check(s)
    assert (r["undeclared"], r["forbidden"], r["stale"]) == ([], [], [])


def test_plant_an_undeclared_reader_is_named(sources):
    path = "adaptive_apex/research/trial_registry.py"
    assert path in sources and path not in rc.DECLARED
    s = dict(sources)
    s[path] += _plant("planted_reader", "g1_state")
    assert rc.check(s)["undeclared"] == [(path, "planted_reader")]


def test_plant_a_store_read_by_its_bound_name_is_seen(sources):
    # loop_background binds PASSES to bg_passes.jsonl; a rule chooser importing that name
    # and reading it is a held-out read under another word
    chooser = rc.RULE_CHOOSERS[0]
    s = dict(sources)
    s[chooser] += ("\nfrom scripts.loop_background import PASSES\n\n"
                   "def planted_reader():\n    return PASSES.read_text()\n")
    assert (chooser, "planted_reader") in rc.check(s)["forbidden"]


def test_plant_a_declaration_that_no_longer_reads_is_stale(sources):
    path, name = "adaptive_apex/research/hunt_allocation.py", "fold_arms"
    s = dict(sources)
    text = dict(rc.definitions(s[path]))[name]
    s[path] = s[path].replace(text, rc.TERMS.sub("ELIDED", text), 1)
    assert (path, name) in rc.check(s)["stale"]


def test_every_declared_role_is_known_and_no_rule_chooser_is_declared():
    assert all(role in rc.ROLES for d in rc.DECLARED.values() for role in d.values())
    assert not set(rc.DECLARED) & set(rc.RULE_CHOOSERS)


def test_the_census_reads_its_scope_minus_itself(sources):
    assert rc.SELF not in sources
    assert "scripts/loop_background.py" in sources
    assert all(p in sources for p in rc.RULE_CHOOSERS)


# ------------------------------------------------------------------ R-2

_ROWS = [
    {"cell": "AMD.US|breakout|2026-08-28", "outcome": "judged: FINAL PASS"},
    {"cell": "AMD.US|breakout|2026-08-30", "outcome": "judged: FINAL PASS"},
    {"cell": "AMD.US|ma_cross|2026-08-31", "outcome": "judged: FINAL PASS"},
    {"cell": "ABBN.SW|ma_cross|2026-09-01", "outcome": "judged: FINAL PASS"},
    {"cell": "ABBN.SW|trend|2026-09-01", "outcome": "toll gate: 3.1bps"},
    {"cell": "XOM.US|value|2026-10-01",
     "outcome": "seeded: legacy cell credited at this data date, not re-asked"},
    {"cell": "XOM.US|trend|relook-2026-11-14~2026-10-03|2026-11-20",
     "outcome": "judged: FINAL PASS (x)", "kind": "relook"},
]


def test_plant_finds_on_one_instrument_count_as_one_instrument():
    fold = ha.fold_arms(_ROWS)
    assert fold["equity@1d"]["finds"] == 4
    assert ha.find_instruments(_ROWS) == {"equity@1d": 2}


def test_twin_the_plan_keeps_finds_yield_and_index_and_records_the_count():
    p = ha.build_plan(progress_rows=_ROWS, cells_by_arm={"equity@1d": 10},
                      n_effects=16, tick_ordinal=0, on="2026-12-04",
                      phase="phase1", density_gate=(True, "ok"), quota=([], {}))
    a = p["arms"]["equity@1d"]
    fold = ha.fold_arms(_ROWS)["equity@1d"]
    assert (a["looks"], a["finds"]) == (fold["looks"], fold["finds"])
    assert a["yield_per_cell"] == fold["finds"] / fold["looks"]
    assert a["find_instruments"] == 2

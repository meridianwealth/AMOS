"""F141 / CL-575: the library is retired, its earlier looks stay counted, and a
lost record never reads as zero looks. `scripts/mc_cl575_library_looks.py` is the
gate; these are its plants and twins by name.
"""
from __future__ import annotations

import pytest

import scripts.mc_cl575_library_looks as gate
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import library_retired as lr
from adaptive_apex.research import strategy_library as sl


def test_twin_the_table_is_the_pinned_one_for_every_family():
    assert gate.table_checks() == {}
    assert gate.every_family_check() == {}


@pytest.mark.parametrize("mutate", [gate._delete, gate._empty, gate._edit_row, gate._truncate])
def test_plant_a_damaged_record_raises_and_never_reads_as_no_looks(mutate):
    assert gate.raises_lost(mutate)


def test_plant_the_old_habit_of_reading_a_lost_record_as_empty_loses_the_looks():
    with gate.planted_root(gate._delete) as tmp:
        assert gate.old_habit(tmp) == {}


def test_the_loop_withholds_an_f04_family_and_leaves_the_others():
    assert gate.loop_checks() == {}


def test_a_family_admitted_later_keeps_what_the_library_compared():
    rows = lr.read_rows(gate.ROOT)
    outside = sorted({r["family"] for r in rows if r["family"]} - set(fs.F04_FAMILIES))
    assert outside
    saved = fs.F04_FAMILIES
    fs.F04_FAMILIES = saved + (outside[0],)
    try:
        table = fs.prior_library_looks(gate.ROOT)
    finally:
        fs.F04_FAMILIES = saved
    assert any(k[0] == outside[0] for k in table)


def test_the_library_module_refuses_by_name_wherever_the_file_sits():
    assert sl.available() is False
    with pytest.raises(sl.StrategyLibraryRetired, match="R-CL575-1"):
        sl.strategies()


@pytest.mark.parametrize("modname", [
    "scripts.run_specifications", "scripts.audit_data_blockers",
    "scripts.reclassify_misfamilied", "scripts.record_kc4_decomposition",
    "tools.scorecard_rank"])
def test_a_retired_runner_refuses_before_it_reads_anything(modname):
    import importlib
    mod = importlib.import_module(modname)
    with pytest.raises(SystemExit, match="R-CL575-1"):
        mod.main()


def test_no_live_reader_names_the_retired_specification_file():
    """A later reader of the JSON would bring the old silent zero back."""
    import pathlib
    src = pathlib.Path(gate.ROOT, "adaptive_apex", "research", "family_scope.py").read_text(encoding="utf-8")
    assert "section_e_library" not in src

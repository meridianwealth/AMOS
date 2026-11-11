"""F142 / CL-662 — the breadth tool's theme map and admission book read the hunt pause; R5's record does not move.

`tools/breadth.py` built its hunted book from EFFECTS and the theme plan, so the theme map listed nr7_close, paused
from data day 2026-11-10 (R-CL614-1), among momentum's running families. The plant is that reading; the twins are
a map with no pause given (unchanged) and R5's yearly record book (unchanged, by route (a)).
`scripts/mc_cl662_breadth_pause.py` checks the same over seeded worlds.
"""

from __future__ import annotations

import os
import sys

from adaptive_apex.research import theme_coverage as tc

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import breadth  # noqa: E402

_PERM = tc.Permissions(instruments=frozenset({tc.SPOT}), data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX}),
                       cross_section_width=100)


def _momentum_families():
    return [f for f in tc.sfm.FAMILY_THEME if tc.sfm.FAMILY_THEME[f] == "momentum"]


def test_plant_a_paused_family_is_not_run_and_is_listed_paused():
    fams = _momentum_families()
    victim = fams[0]
    cov = tc.coverage(_PERM, fams, None, (), paused={victim: "paused (planted)"})["momentum"]
    assert victim not in cov.families_live and victim not in cov.families_parked
    assert cov.families_paused == ((victim, "paused (planted)"),)


def test_a_theme_whose_running_families_are_all_paused_reads_live_paused():
    fams = _momentum_families()
    cov = tc.coverage(_PERM, fams, None, (), paused={f: "p" for f in fams})["momentum"]
    assert cov.state == tc.LIVE_PAUSED and cov.families_live == ()


def test_twin_no_pause_reads_as_before():
    fams = _momentum_families()
    a = tc.coverage(_PERM, fams, None, ())
    b = tc.coverage(_PERM, fams, None, (), paused={})
    assert {k: v.as_dict() for k, v in a.items()} == {k: v.as_dict() for k, v in b.items()}
    assert all(v.families_paused == () for v in a.values())


def test_the_shipped_pause_reads_on_the_map_from_its_day():
    after = breadth.paused_as_of("2026-11-11")
    before = breadth.paused_as_of("2026-11-06")
    assert "nr7_close" in after and "R-CL614-1" in after["nr7_close"] and "nr7_close" not in before


def test_the_admission_book_leaves_a_paused_family_out():
    book = breadth._hunted_book(paused=breadth.paused_as_of("2026-11-11"))
    assert "nr7_close" not in book
    assert "nr7_close" in breadth._hunted_book()


def test_twin_r5s_record_book_is_unmoved_by_the_pause():
    """Route (a): R5's yearly record keeps its population as ruled, paused families included."""
    import inspect
    src = inspect.getsource(breadth.measure_record)
    assert "hunted = _hunted_book()" in src
    assert "nr7_close" in breadth._hunted_book()


def test_summary_lines_name_the_paused_family():
    fams = _momentum_families()
    cov = tc.coverage(_PERM, fams, None, (), paused={fams[0]: "p"})
    line = [l for l in tc.summary_lines(cov) if l.startswith("momentum")][0]
    assert f"paused ['{fams[0]}']" in line

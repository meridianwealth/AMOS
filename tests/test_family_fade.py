"""Whole-family fade (item 14 S1, addendum 308).

Pins: a family whose members all fall together is a whole-family fade
and a family where one falls while siblings hold is not; declared
absences and pre-13A zeros are excluded and counted, never read as a fall
to zero; too few scored members yields None, not False; the margin and
fraction are stated as unruled on every report.
"""

from __future__ import annotations

from adaptive_apex.research.family_fade import (
    member_trends,
    whole_family_fade,
)


def _rows(sid, scores, start=1):
    return [{"shape": "period", "strategy_id": sid,
             "period_end": f"2026-09-{start + i:02d}", "running_score": s}
            for i, s in enumerate(scores)]


def test_whole_family_fade_vs_a_single_member_fade():
    fading = (_rows("A", [1.0] * 5 + [0.5] * 5) + _rows("B", [0.9] * 5 + [0.4] * 5)
              + _rows("C", [1.1] * 5 + [0.6] * 5))
    one_off = (_rows("D", [1.0] * 5 + [0.2] * 5) + _rows("E", [1.0] * 10)
               + _rows("F", [1.0] * 10))
    fam = {"A": "f1", "B": "f1", "C": "f1", "D": "f2", "E": "f2", "F": "f2"}
    r = whole_family_fade(fading + one_off, fam)
    assert r["f1"].whole_family_fade is True and r["f1"].fell == 3
    assert r["f2"].whole_family_fade is False and r["f2"].fell == 1
    assert "UNRULED" in r["f1"].basis and "REPORT ONLY" in r["f1"].basis


def test_absences_and_ambiguous_zeros_are_excluded_and_counted():
    rows = (_rows("A", [1.0] * 5 + [0.5] * 5)
            + _rows("B", [{"not_applicable": "fewer than 20 points"}] * 10)
            + _rows("C", [0.0] * 10)
            + _rows("D", [1.0] * 5 + [0.4] * 5))
    r = whole_family_fade(rows, {"A": "f", "B": "f", "C": "f", "D": "f"})
    f = r["f"]
    assert f.scored == 2 and f.fell == 2 and f.whole_family_fade is True
    assert f.excluded_absent == 1 and f.excluded_ambiguous_zero == 1
    t = member_trends(rows)
    assert t["B"].fell is None and "absence" in t["B"].excluded_reason
    assert t["C"].fell is None and "ambiguous zero" in t["C"].excluded_reason


def test_too_few_scored_members_is_none_not_false():
    r = whole_family_fade(_rows("A", [1.0] * 5 + [0.2] * 5), {"A": "solo"})
    assert r["solo"].whole_family_fade is None and r["solo"].scored == 1
    short = whole_family_fade(_rows("A", [1.0, 0.5]) + _rows("B", [1.0, 0.5]),
                              {"A": "f", "B": "f"})
    assert short["f"].scored == 0 and short["f"].whole_family_fade is None


def test_the_margin_is_applied_as_given():
    rows = _rows("A", [1.0] * 5 + [0.95] * 5) + _rows("B", [1.0] * 5 + [0.95] * 5)
    fam = {"A": "f", "B": "f"}
    assert whole_family_fade(rows, fam, fall_pp=0.10)["f"].fell == 0
    assert whole_family_fade(rows, fam, fall_pp=0.01)["f"].fell == 2

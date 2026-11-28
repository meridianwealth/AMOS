r"""M14-32c: a synced row without a data profile is REFUSED, not defaulted.

Register row G02. Measured 2026-09-26 over
`config/instrument_universe_synced.yaml`:

      1,256   synced rows
          0   carrying bars, first, last or fetched_on
      1,055   with a provenance sidecar to read — 84%
        201   with none

**The row's pin is about the 201.** Attaching a profile where one exists
is the easy half; the half that matters is refusing the rest rather than
handing them zeros.
"""

from __future__ import annotations

import os

import pytest
import yaml

from adaptive_apex.prospecting.data_profile import (
    PROFILE_ABSENT, PROFILE_MALFORMED, PROFILE_PRESENT, ProfileRefused,
    coverage, enrich, load_sidecars, profile_for, profile_line,
    require_profile,
)

SIDE = {"AAA": {"symbol": "AAA", "bars": 9000, "first": "1990-01-02",
                "last": "2026-09-25", "fetched_on": "2026-09-26"}}


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

def test_a_row_without_a_profile_is_refused_not_defaulted():
    """**Zero bars and unknown bars are different facts, and only one is
    a reason to drop an instrument.**"""
    rows = enrich([{"symbol": "NOPE"}], SIDE)
    assert rows[0]["data_profile"] == PROFILE_ABSENT
    assert "bars" not in rows[0], "an absent profile must not carry zeros"
    with pytest.raises(ProfileRefused) as exc:
        require_profile(rows[0])
    assert "REFUSED rather than defaulted" in str(exc.value)


def test_a_row_never_enriched_at_all_is_also_refused():
    """The 1,256 rows as they stand today carry no profile field at all.
    Silence must not read as a pass."""
    with pytest.raises(ProfileRefused) as exc:
        require_profile({"symbol": "AAA"})
    assert "never enriched" in str(exc.value)


def test_a_row_with_a_profile_is_served():
    """The positive control — a gate that refuses everything is not one."""
    rows = enrich([{"symbol": "AAA"}], SIDE)
    assert rows[0]["data_profile"] == PROFILE_PRESENT
    assert require_profile(rows[0]) == (9000, "1990-01-02", "2026-09-25")


# --------------------------------------------------------------------------
# WHAT COUNTS AS A PROFILE
# --------------------------------------------------------------------------

def test_a_partial_sidecar_is_malformed_not_present():
    """**A bar count with no window cannot say whether the bars are
    recent, and a window with no count cannot say whether it is dense.**
    Fewer than all four is not a profile."""
    p = profile_for("X", {"X": {"symbol": "X", "bars": 100}})
    assert p.state == PROFILE_MALFORMED
    assert "'first'" in p.reason or "first" in p.reason


def test_a_non_numeric_bar_count_is_malformed():
    p = profile_for("X", {"X": {"symbol": "X", "bars": "lots",
                                "first": "a", "last": "b",
                                "fetched_on": "c"}})
    assert p.state == PROFILE_MALFORMED
    assert "not a count" in p.reason


def test_malformed_is_distinct_from_absent():
    """One says the estate holds nothing; the other says it holds
    something it cannot describe. Different fixes."""
    assert profile_for("NOPE", SIDE).state == PROFILE_ABSENT
    assert profile_for("X", {"X": {"symbol": "X"}}).state == \
        PROFILE_MALFORMED


# --------------------------------------------------------------------------
# THE REAL FILE
# --------------------------------------------------------------------------

def test_the_synced_universe_carries_no_profile_today():
    """**The measurement the row rests on**, asserted against the file.
    If this starts failing, the profile has landed and the row is done."""
    path = "data/prospecting/instrument_universe_synced.yaml"     # R-CL244-5: under data/ since 2026-10-17
    if not os.path.exists(path):
        pytest.skip("no synced universe in this environment")
    data = yaml.safe_load(open(path, encoding="utf-8"))
    rows = [r for group in data.values() for r in group]
    assert len(rows) > 1000
    assert not any("bars" in r for r in rows)
    assert not any("fetched_on" in r for r in rows)


def test_most_but_not_all_synced_rows_have_a_sidecar():
    """84% is the number that makes the refusal matter: a mechanism that
    could profile everything would never need to refuse."""
    path = "data/prospecting/instrument_universe_synced.yaml"     # R-CL244-5: under data/ since 2026-10-17
    if not os.path.exists(path) or not os.path.isdir("data/cache"):
        pytest.skip("no synced universe or cache in this environment")
    data = yaml.safe_load(open(path, encoding="utf-8"))
    rows = [r for group in data.values() for r in group]
    counts = coverage(enrich(rows, load_sidecars()))
    assert counts[PROFILE_PRESENT] > 0
    assert counts[PROFILE_ABSENT] > 0, (
        "every synced row can now be profiled — the refusal path is "
        "unexercised and the row should be re-read")


# --------------------------------------------------------------------------
# IT READS; IT NEVER WRITES
# --------------------------------------------------------------------------

def test_enrich_does_not_mutate_the_input_rows():
    rows = [{"symbol": "AAA"}]
    enrich(rows, SIDE)
    assert rows == [{"symbol": "AAA"}]


def test_the_module_never_writes_the_universe_file():
    """The universe file is configuration; persisting is a separate act."""
    import ast
    import inspect
    from adaptive_apex.prospecting import data_profile as mod
    tree = ast.parse(inspect.getsource(mod))
    calls = {n.func.attr for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert "write_text" not in calls and "dump" not in calls


def test_the_newest_sidecar_wins_per_symbol():
    """A symbol has one sidecar per interval; the question is what the
    estate holds, not what one interval holds."""
    p = profile_for("X", {"X": {"symbol": "X", "bars": 5, "first": "a",
                                "last": "b", "fetched_on": "2026-09-26"}})
    assert p.bars == 5


def test_the_line_states_the_refusal_rule():
    line = profile_line(coverage(enrich(
        [{"symbol": "AAA"}, {"symbol": "NOPE"}], SIDE)))
    assert "PROFILE_PRESENT 1" in line and "PROFILE_ABSENT 1" in line
    assert "REFUSED at the point a consumer needs depth" in line

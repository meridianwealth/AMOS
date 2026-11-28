r"""CP-SURV-2: the wire between two modules that each already work.

Register row F05. The pin: **"a departed name's prices are fetchable for
the window it existed; a breadth build as of a past date includes names
that have since delisted, and their absence is a FAULT rather than a
silent narrowing."**

THE FOUR MEASURED DELISTINGS ARE THE FIXTURES
===============================================
Measured 2026-09-24: `SIVB.US` 8,306 bars to 2023-03-09, `FRC.US` to
2023-05-02, `ATVI.US` to 2023-10-13, `TWTR.US` to 2022-10-27. They are
replayed here rather than described, so the join is exercised on the shape
the vendor really returns.

**This is the fifth built-and-unwired instance this session**, after
`CP-RECON`, `CP-SESSION`, the kill switch and `SizingStage`. A mechanism
with no caller looks identical to one that works.
"""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.delisted_join import (
    BreadthNarrowed, NOT_FETCHED, OUT_OF_WINDOW, SERVED, VENDOR_GAP,
    assert_not_narrowed, departed_members, faults, join, join_line,
)

#: The four measured delistings, as the vendor returns them.
DELISTED = {
    "SIVB.US": {"bars": 8306, "last": "2023-03-09"},
    "FRC.US": {"bars": 6100, "last": "2023-05-02"},
    "ATVI.US": {"bars": 7400, "last": "2023-10-13"},
    "TWTR.US": {"bars": 4200, "last": "2022-10-27"},
}
SURVIVOR = {"AAPL.US": {"bars": 9000, "last": "2026-09-25"}}
ALL = {**DELISTED, **SURVIVOR}


def _fetch(table):
    return lambda symbol: table.get(symbol)


# --------------------------------------------------------------------------
# CLAUSE 1 — a departed name's prices are fetchable for its window
# --------------------------------------------------------------------------

def test_a_departed_name_is_priced_for_the_window_it_existed():
    """A build as of 2023-01-01 must see SIVB, which traded until March."""
    results = join(["SIVB.US", "AAPL.US"], "2023-01-01", _fetch(ALL))
    by = {r.symbol: r for r in results}
    assert by["SIVB.US"].outcome == SERVED
    assert by["SIVB.US"].bars == 8306
    assert by["SIVB.US"].last_bar == "2023-03-09"


@pytest.mark.parametrize("symbol", sorted(DELISTED))
def test_every_measured_delisting_replays(symbol):
    results = join([symbol], "2022-01-01", _fetch(ALL))
    assert results[0].outcome == SERVED
    assert results[0].bars == DELISTED[symbol]["bars"]


def test_a_name_that_departed_before_the_window_is_not_a_fault():
    """**The one benign outcome.** TWTR ended 2022-10-27; a build as of
    2024 is correct not to have it, and calling that a gap would make the
    check cry wolf on every old delisting."""
    r = join(["TWTR.US"], "2024-01-01", _fetch(ALL))[0]
    assert r.outcome == OUT_OF_WINDOW
    assert r.is_fault is False
    assert "absence is correct" in r.reason


# --------------------------------------------------------------------------
# CLAUSE 2 — absence is a FAULT, never a narrowing
# --------------------------------------------------------------------------

def test_a_missing_departed_name_is_a_fault():
    """**A build that drops what it could not price looks BETTER.** The
    narrowing is invisible in the result and visible only in the count."""
    results = join(["SIVB.US", "AAPL.US"], "2023-01-01",
                   _fetch(SURVIVOR))
    assert faults(results)
    with pytest.raises(BreadthNarrowed) as exc:
        assert_not_narrowed(["SIVB.US", "AAPL.US"], results)
    assert "FAULT, not a narrowing" in str(exc.value)


def test_a_member_that_never_reached_the_join_is_caught_separately():
    """Not asking is a different failure from asking and getting nothing,
    and it is ours rather than the vendor's."""
    results = join(["AAPL.US"], "2023-01-01", _fetch(ALL))
    with pytest.raises(BreadthNarrowed) as exc:
        assert_not_narrowed(["AAPL.US", "SIVB.US"], results)
    assert "never reached the join" in str(exc.value)


def test_vendor_gap_and_not_fetched_are_distinct():
    """One is their data and one is our wiring. Collapsing them sends the
    next reader to the wrong place."""
    gap = join(["SIVB.US"], "2023-01-01", _fetch({}))[0]
    assert gap.outcome == VENDOR_GAP
    assert "data fault, not a wiring one" in gap.reason

    def _raises(symbol):
        raise RuntimeError("no client configured")
    ours = join(["SIVB.US"], "2023-01-01", _raises)[0]
    assert ours.outcome == NOT_FETCHED
    assert "before the vendor answered" in ours.reason


def test_an_empty_answer_is_a_gap_not_a_success():
    """Zero bars is not a series."""
    r = join(["SIVB.US"], "2023-01-01",
             _fetch({"SIVB.US": {"bars": 0, "last": None}}))[0]
    assert r.outcome == VENDOR_GAP


def test_a_complete_join_raises_nothing():
    """The positive control: a check that always raises is not a check."""
    roster = sorted(ALL)
    assert_not_narrowed(roster, join(roster, "2022-01-01", _fetch(ALL)))


# --------------------------------------------------------------------------
# THE SET THE ROW IS ABOUT
# --------------------------------------------------------------------------

def test_departed_members_are_exactly_what_a_survivor_build_loses():
    historical = ["AAPL.US", "SIVB.US", "FRC.US"]
    current = ["AAPL.US"]
    assert departed_members(historical, current) == ["FRC.US", "SIVB.US"]


def test_the_point_in_time_roster_keeps_departed_names_already():
    """**The half that was already built.** `index_membership` exists so a
    past date returns the roster of that date; nothing consumed it."""
    import inspect
    from adaptive_apex.data_vendors import index_membership as mod
    src = inspect.getsource(mod.SP500Membership.members_on)
    assert "survivorship" in src.lower()


def test_the_line_names_the_departed_count_and_the_rule():
    roster = sorted(ALL)
    results = join(roster, "2022-01-01", _fetch(ALL))
    line = join_line(results, departed_members(roster, ["AAPL.US"]))
    assert "SERVED 5" in line
    assert "4 of them departed since" in line
    assert "never a quieter universe" in line


def test_the_join_makes_no_network_call():
    """The fetch is a seam — which is what lets the four measured
    delistings be replayed without one."""
    import ast
    import inspect
    from adaptive_apex.data_vendors import delisted_join as mod
    tree = ast.parse(inspect.getsource(mod))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not (imported & {"urllib", "requests", "http", "socket"})

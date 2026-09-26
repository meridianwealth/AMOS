r"""M14-22opp: targeted or ruled out BY NAME — never a count.

Register row G03. The pin: **"the 22 are targeted or ruled out BY NAME."**

WHAT THE MEASUREMENT CORRECTED IN THE ROW
===========================================
The row says *"22 ruled opportunities lost at DETECTION"*. Measured
2026-09-26 on the newest replay: **15 at detection, 6 at regime, 1 at
universe.** Three different problems with three different owners, which a
single "lost at detection" framing merges into one — and the row's
conclusion, *"candidate generation IS M14's bottleneck"*, stands for the
fifteen rather than the twenty-two.

WHY A COUNT IS THE FAILURE MODE
=================================
*"22 lost, open 15 nights"* is a number that can be reported indefinitely
without any of the 22 being resolved — which is what has happened for
fifteen nights. Naming forces each one to be targeted or argued away.
"""

from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.health.opportunity_disposition import (
    DISPOSITIONS, Disposition, DispositionMalformed, OPEN, RULED_OUT,
    TARGETED, disposition_line, dispose, lost_at, newest_traces,
    undisposed,
)

TRACES = [
    {"opportunity_id": "OPP-1", "run_on": "2026-09-26",
     "first_lost": "detection"},
    {"opportunity_id": "OPP-2", "run_on": "2026-09-26",
     "first_lost": "regime"},
    {"opportunity_id": "OPP-3", "run_on": "2026-09-26",
     "first_lost": "universe"},
]
IDS = ["OPP-1", "OPP-2", "OPP-3"]


# --------------------------------------------------------------------------
# THE PIN — BY NAME
# --------------------------------------------------------------------------

def test_undisposed_returns_names_never_a_count():
    """**A count lets the set stay abstract.**"""
    names = undisposed(dispose(IDS, TRACES))
    assert names == IDS
    assert all(isinstance(n, str) for n in names)


def test_every_ruled_opportunity_gets_a_disposition_always():
    """Never omitted. An omitted row is how a set stays abstract."""
    out = dispose(IDS, TRACES)
    assert len(out) == 3
    assert {d.opportunity_id for d in out} == set(IDS)


def test_an_opportunity_with_no_decision_is_open_and_says_where_it_died():
    d = dispose(["OPP-1"], TRACES)[0]
    assert d.state == OPEN
    assert d.first_lost == "detection"
    assert "no decision on record" in d.reason


def test_a_targeted_opportunity_leaves_the_open_list():
    decided = {"OPP-1": Disposition("OPP-1", TARGETED, None, "in the "
                                    "targeting table since 2026-09-26")}
    assert undisposed(dispose(IDS, TRACES, decided)) == ["OPP-2", "OPP-3"]


# --------------------------------------------------------------------------
# RULING ONE OUT IS A DECISION AND CARRIES ITS GROUNDS
# --------------------------------------------------------------------------

def test_ruling_out_without_a_reason_is_refused():
    """**Without grounds it is indistinguishable from dropping it.**"""
    with pytest.raises(DispositionMalformed) as exc:
        Disposition("OPP-1", RULED_OUT, "detection", "no", "2026-09-26")
    assert "carries its grounds" in str(exc.value)


def test_ruling_out_without_a_date_is_refused():
    """An undated decision cannot be audited or revisited."""
    with pytest.raises(DispositionMalformed):
        Disposition("OPP-1", RULED_OUT, "detection",
                    "the asset is research-only under the screen", None)


def test_a_well_formed_ruling_out_is_accepted():
    """The positive control — without it both refusals are vacuous."""
    d = Disposition("OPP-1", RULED_OUT, "detection",
                    "research-only under the Sharia screen; no spot route",
                    "2026-09-26")
    assert d.state == RULED_OUT


def test_an_open_disposition_needs_no_grounds():
    """OPEN is the absence of a decision, not a decision. Requiring a
    reason for it would make "nobody has looked" indistinguishable from a
    considered hold."""
    assert dispose(["OPP-1"], TRACES)[0].state == OPEN


# --------------------------------------------------------------------------
# THE THREE STAGES ARE KEPT APART
# --------------------------------------------------------------------------

def test_the_stages_are_counted_separately_not_merged():
    """Three different problems with three different owners."""
    assert lost_at(TRACES) == {"detection": 1, "regime": 1, "universe": 1}


def test_the_live_replay_shows_fifteen_at_detection_not_twenty_two():
    """**The row's own figure, checked.** If this changes, the row's
    conclusion about the bottleneck should be re-read."""
    path = "data/health/opportunity_traces.jsonl"
    if not os.path.exists(path):
        pytest.skip("no replay traces in this environment")
    stages = lost_at(newest_traces(path))
    assert sum(stages.values()) == 22
    assert stages.get("detection") == 15, stages
    assert stages.get("regime") == 6, stages
    assert stages.get("universe") == 1, stages


def test_all_twenty_two_ruled_opportunities_are_traced():
    """A disposition over a partial replay would leave some silently
    undisposed AND unlisted — the worst combination."""
    lst = "data/health/opportunity_list.json"
    trc = "data/health/opportunity_traces.jsonl"
    if not (os.path.exists(lst) and os.path.exists(trc)):
        pytest.skip("no opportunity records in this environment")
    ids = [o["opportunity_id"] for o in
           json.loads(open(lst, encoding="utf-8").read())["opportunities"]]
    out = dispose(ids, newest_traces(trc))
    assert len(out) == 22
    assert all(d.first_lost for d in out), (
        "an opportunity with no trace would be OPEN with no stage — "
        "undisposed and unexplained")


# --------------------------------------------------------------------------
# THE LINE
# --------------------------------------------------------------------------

def test_the_line_names_the_open_ones_and_the_stages():
    line = disposition_line(dispose(IDS, TRACES), lost_at(TRACES))
    assert "3 open" in line
    assert "OPP-1" in line and "OPP-3" in line
    assert "detection 1" in line


def test_the_line_says_none_open_when_all_are_disposed():
    decided = {oid: Disposition(oid, TARGETED, None, "targeted")
               for oid in IDS}
    line = disposition_line(dispose(IDS, TRACES, decided), lost_at(TRACES))
    assert "none open" in line and "3 targeted" in line


def test_every_declared_state_is_reachable():
    decided = {"OPP-1": Disposition("OPP-1", TARGETED, None, "targeted"),
               "OPP-2": Disposition("OPP-2", RULED_OUT, None,
                                    "research-only under the screen",
                                    "2026-09-26")}
    assert {d.state for d in dispose(IDS, TRACES, decided)} == set(
        DISPOSITIONS)

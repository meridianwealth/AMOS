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
    BACKWARD, DISPOSITIONS, Disposition, DispositionMalformed, FORWARD,
    G03_BOTTLENECK, OPEN, RULED_OUT, SETTLE_NIGHTS, TARGETED, _read_rows,
    bottleneck, disposition_line, dispose, lost_at, newest_traces, nights,
    settled_backward, stage_moves, stage_of, undisposed,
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


def test_the_replay_g03_measured_shows_fifteen_at_detection_not_twenty_two():
    """**The row's own figure, checked** — on the night the row measured it.

    *(Re-pointed 2026-10-08, F54 / CL-157. This was*
    ``test_the_live_replay_shows_fifteen_at_detection_not_twenty_two`` *and
    read the NEWEST night. The store moves nightly at the targeting table's
    margin, so it failed on 22 of 29 nights, was listed as a known failure,
    and the one move that mattered went unread. Its figure and its
    assertions are unchanged; its input is now the 2026-09-26 night register
    G03 and addendum 427 cite, which an append-only store keeps frozen — the
    condition under which an exact pin is the right test. The re-read it
    asked for is now nightly: ``REPLAY.moves`` and ``REPLAY.bottleneck``.)*
    """
    path = "data/health/opportunity_traces.jsonl"
    if not os.path.exists(path):
        pytest.skip("no replay traces in this environment")
    stages = lost_at(nights(_read_rows(path))["2026-09-26"])
    assert sum(stages.values()) == 22
    assert stages.get("detection") == 15, stages
    assert stages.get("regime") == 6, stages
    assert stages.get("universe") == 1, stages


def test_the_live_replay_still_supports_g03s_conclusion():
    """**What the figure was FOR.** G03 concluded detection is the
    bottleneck; tonight's stops must still say so. Off this conclusion the
    real store measured 0 of 29 nights failing — so this fails only when
    the conclusion does, which is when a re-read is owed."""
    path = "data/health/opportunity_traces.jsonl"
    if not os.path.exists(path):
        pytest.skip("no replay traces in this environment")
    tonight = newest_traces(path)
    assert len(tonight) == 22, "one row per ruled opportunity per night"
    assert bottleneck(lost_at(tonight)) == G03_BOTTLENECK, lost_at(tonight)


# --------------------------------------------------------------------------
# F54 / CL-157 — ONE ROW A NIGHT, NAMED STOPS, AND MOVES READ BY NAME
# --------------------------------------------------------------------------

def _night(day, stops):
    rows = []
    for oid, stop in stops.items():
        un = stop.split(":", 1)[1] if stop.startswith("unmeasured:") else None
        rows.append({"opportunity_id": oid, "run_on": day,
                     "first_lost": None if un or stop == "carried" else stop,
                     "unmeasured_from": un})
    return rows


def test_a_night_the_replay_ran_twice_counts_each_opportunity_once():
    """2026-09-09 read 134 at detection out of 22 — two runs appended."""
    rows = _night("2026-10-01", {"A": "detection", "B": "regime"}) * 2
    assert lost_at(nights(rows)["2026-10-01"]) == {"detection": 1,
                                                    "regime": 1}


def test_the_last_row_of_a_night_is_its_reading():
    rows = (_night("2026-10-01", {"A": "detection"})
            + _night("2026-10-01", {"A": "universe"}))
    assert stage_of(nights(rows)["2026-10-01"][0]) == "universe"


def test_an_unmeasured_stop_is_named_never_unknown_and_never_a_loss():
    rows = _night("2026-10-01", {"A": "unmeasured:regime", "B": "carried"})
    assert lost_at(rows) == {"unmeasured:regime": 1, "carried": 1}
    assert bottleneck(lost_at(rows)) is None


def test_the_bottleneck_is_the_sole_leader_and_none_on_a_tie():
    assert bottleneck({"detection": 17, "unmeasured:regime": 4,
                       "universe": 1}) == "detection"
    assert bottleneck({"detection": 3, "universe": 3}) is None


def _history(seq_by_oid):
    days = [f"2026-10-{i + 1:02d}" for i in range(len(
        next(iter(seq_by_oid.values()))))]
    rows = []
    for i, d in enumerate(days):
        rows += _night(d, {o: s[i] for o, s in seq_by_oid.items()})
    return nights(rows)


def test_a_backward_move_settles_once_on_its_third_night():
    """The CL-157 shape: regime-or-later, then detection, and it stays."""
    stay = ["unmeasured:regime"] * 2 + ["detection"] * 3
    for k in range(3, 6):
        moves = stage_moves(_history({"X": stay[:k]}))
        assert [m.direction for m in moves] == [BACKWARD]
        assert bool(settled_backward(moves)) is (k - 2 == SETTLE_NIGHTS)
    moves = stage_moves(_history({"X": stay + ["detection"]}))
    assert settled_backward(moves) == [], "once, not every night after"


def test_a_flapping_opportunity_is_listed_and_never_settles():
    flap = ["detection", "regime"] * 4
    for k in range(2, len(flap) + 1):
        moves = stage_moves(_history({"X": flap[:k]}))
        assert moves and moves[0].held == 1
        assert settled_backward(moves) == []


def test_a_forward_move_is_named_and_never_settles_as_lost_ground():
    moves = stage_moves(_history({"X": ["detection"] + ["backtest"] * 4}))
    assert moves[0].direction == FORWARD and settled_backward(moves) == []


def test_an_old_regime_conviction_then_unmeasured_regime_is_not_a_move():
    """The prober's F54 change rewrites no history: a stop at regime and an
    unmeasured stop from regime are the same place in the pipeline."""
    assert stage_moves(_history({"X": ["regime"] * 3
                                 + ["unmeasured:regime"] * 2})) == []


def test_the_frozen_history_names_the_two_that_fell_out_of_the_table():
    """**The re-read CL-157 asked for, done on frozen nights.** Through
    2026-10-08 the settle rule fires three times, each a real loss of
    ground: BLZ (09-04-2) on 09-20, and the two the row's 17-vs-15 is made
    of — HNT (09-03-3) and RAY (09-06-2) — on 10-06 and 10-07, after the
    targeting table's K was re-ruled 120 -> 82 on 2026-10-05. Detection got
    WORSE; no regime fix moved anything forward."""
    path = "data/health/opportunity_traces.jsonl"
    if not os.path.exists(path):
        pytest.skip("no replay traces in this environment")
    by = {d: v for d, v in nights(_read_rows(path)).items()
          if d <= "2026-10-08"}
    days = sorted(by)
    fired = {}
    for k in range(1, len(days)):
        for m in settled_backward(stage_moves(
                {d: by[d] for d in days[:k + 1]})):
            fired[m.opportunity_id] = (days[k], m.was, m.now)
    assert fired == {
        "OPP-2026-09-04-2": ("2026-09-20", "regime", "detection"),
        "OPP-2026-09-03-3": ("2026-10-06", "regime", "detection"),
        "OPP-2026-09-06-2": ("2026-10-07", "regime", "detection")}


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

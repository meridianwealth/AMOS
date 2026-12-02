"""F160 / CL-1025 (session A5, 2026-12-02; research/R-CL1025-ruling-hold-words.md).

The dispatcher told a session handed a ruling-held cluster "RESEARCH ONLY to station 3 (ruling-blocked)", at the
hand and again at its start hook. Hussain ruled the opposite: such a cluster is built on PROVISIONAL rulings by
the four steps (ledger note 0766b79b), "a ruling never parks a build" (2026-12-01, addendum 1483). Two owners
gave a session opposite instructions for the same hand (R4 clause (a)).

The fix: the words a ruling hold is WRITTEN with name the ruled route (four steps, then a provisional build through
`fold_claim --provisional`, a kept kind waits at the ask), and a hand row written before carries the old words,
which every reader still parses and prints in the new words. The board is append-only and is never rewritten.

Plants: RED on HEAD = the words still say research only to station 3; GREEN twins = an old row's hold is still
read, still released by a recorded ruling, and an order hold (not a ruling) keeps its own words.
"""
from __future__ import annotations

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import dispatcher as D

OLD = "RESEARCH ONLY to station 3 (ruling-blocked)"     # the words hand rows before CL-1025 carry, verbatim
ONE = {"F217-TIMING": 1, "C-2": 1}


def _batch(keys):
    return D.Batch("B-2026-12-02", "2026-12-02", tuple(keys), "yes", D.BATCH_WRITER)


def _pick(blocked):
    return D.pick_next(_batch(["F217-TIMING"]), [], blocked=blocked, finished=set(), held={},
                       known=set(ONE), tiers=ONE, alone=set(), building=set(), gate={3: (1, 2)})


def _says_the_ruled_route(words: str) -> bool:
    w = words.lower()
    return "provisional" in w and "four steps" in w and "station 3" not in w and "research only" not in w


# ---- the plant: the words written for a ruling hold --------------------------------------------------------------

def test_the_ruling_hold_words_say_the_ruled_route():
    assert _says_the_ruled_route(D.RESEARCH_ONLY)
    assert "kept kind" in D.RESEARCH_ONLY.lower()
    assert ";" not in D.RESEARCH_ONLY            # the hand line and the start line split on ';'


def test_the_pick_and_the_hand_line_carry_the_ruled_route():
    p = _pick({"F217-TIMING": ["CL-702"]})
    assert p.cluster == "F217-TIMING" and p.research_only
    assert _says_the_ruled_route(D.hold_words(p))
    assert OLD not in p.why and D.RESEARCH_ONLY in p.why
    assert D.RESEARCH_ONLY + " by CL-702" in p.why


def test_the_order_hold_keeps_its_own_words():
    """Not a ruling: an ALONE wave holds the build, and research while it waits is right (CL-681, CL-822)."""
    class P:
        hold = "order"
    assert D.hold_words(P()) == D.ORDER_HOLD
    assert "build order" in D.ORDER_HOLD


def test_a_proposed_batch_names_the_ruled_route_for_a_ruling_held_cluster():
    prop = D.propose_batch(["F217-TIMING"], [], blocked={"F217-TIMING": ["CL-702"]}, finished=set(), held={})
    (key, kind, words), = prop.available
    assert key == "F217-TIMING" and kind == "RESEARCH"
    assert "provisional" in words.lower() and "research only" not in words.lower()


# ---- the twins: a row written before is still read, in the new words ---------------------------------------------

def _row(words, on="2026-12-02"):
    return {"cluster": "F217-TIMING", "on": on, "rows": ["CL-702"],
            "why": f"{D.DISPATCH_TAG} B-2026-12-02, no approved cluster is ready; {words} by CL-702; {words}"}


def test_an_old_row_is_still_read_as_a_ruling_hold_in_the_new_words():
    words, note = D.hold_reading(_row(OLD), {}, {}, {})
    assert words == D.RESEARCH_ONLY
    assert "CL-702" in note


def test_an_old_row_is_still_released_by_a_recorded_ruling():
    ruled = {AS._norm("CL-702"): {"on": "2026-12-03", "addendum": 1539}}
    words, note = D.hold_reading(_row(OLD), {}, {}, ruled)
    assert words == "" and "NO LONGER STANDS" in note


def test_a_new_row_reads_the_same_as_an_old_one():
    assert D.hold_reading(_row(D.RESEARCH_ONLY), {}, {}, {}) == D.hold_reading(_row(OLD), {}, {}, {})


def test_the_start_line_without_jobs_prints_an_old_row_in_the_new_words():
    ev = [{"event": "handed", "cluster": "F217-TIMING", "session": "A10", "on": "2026-12-02",
           "by": "dispatcher at A10's close submit X", "rows": ["CL-702"], "why": _row(OLD)["why"],
           "tree": "C:/dev/AdaptiveApex/wt-A10"}]
    lines = D.start_lines(ev, "A10", [], jobs=None)
    assert lines and D.RESEARCH_ONLY in lines[0]
    assert OLD not in lines[0] and "station 3" not in lines[0]

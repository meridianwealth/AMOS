"""F233 / CL-1015, R-CL1015-1 option R (PROVISIONAL): an earlier close's turn is not re-used when the suite's own record
shows the node GREEN after it; the search then runs over the states after the hint only (arm S).

Plants RED on the code before the build, twins GREEN on it. Note: research/R-CL1015-1-hint-four-steps.md; gate
scripts/mc_rcl1015_1_record_check.py (its --shipped leg D5 checks the shipped find_turn against arm R).
"""
from __future__ import annotations

from adaptive_apex.governance import red_cause as RC


def colours(*red_runs):
    def red_at(i):
        return any(a <= i and (b is None or i < b) for a, b in red_runs)
    return red_at


RETURN = colours((20, 40), (90, None))       # F122's shape: proved at 20, cleared at 40, red again at 90


# ------------------------------------------------------------------ find_turn's stale branch
def test_plant_a_stale_hint_on_a_red_green_red_history_names_the_later_turn():
    r = RC.find_turn(100, RETURN, hint=20, hint_stale=True)
    assert r.get("turn") == 90, r


def test_plant_a_stale_hint_is_not_re_proved_as_a_pair():
    r = RC.find_turn(100, colours((20, None)), hint=20, hint_stale=True)
    assert r.get("turn") == 20 and r["probes"][:3] == ["100:red", "0:green", "19:green"], r
    assert r["probes"].count("20:red") <= 2, r          # bisection's own confirming pair, not the 4-probe re-proof


def test_twin_a_hint_with_no_green_since_is_today_s_six_probe_re_proof():
    r = RC.find_turn(600, colours((337, None)), hint=337)
    assert r["turn"] == 337 and len(r["probes"]) == 6 and r.get("hinted"), r


def test_twin_a_fresh_hint_on_a_return_history_still_names_the_old_turn():
    """Stated limit, pinned: with no green on record, R is T, and T names the old turn (the gate's q = 0 cells)."""
    r = RC.find_turn(100, RETURN, hint=20)
    assert r.get("turn") == 20, r


def test_plant_a_stale_hint_over_the_budget_reads_unknown_not_the_old_turn():
    r = RC.find_turn(5000, colours((10, 40), (4990, None)), hint=10, hint_stale=True)
    assert r.get("label") == RC.UNKNOWN and r.get("turn") is None, r


# ------------------------------------------------------------------ the record reading (pure)
def row(t, node_file, failed=(), clean=True, whole=True, cut=False):
    return {"t": t, "files": {node_file: {"n": 1, "s": 1.0}}, "failed": list(failed), "clean": clean,
            "whole_files": whole, "failed_cut": cut}


NODE = "tests/test_x.py::test_y"


def test_plant_a_clean_whole_file_green_after_the_hint_makes_it_stale():
    why = RC.stale_hint(NODE, 1000.0, [row(900, "tests/test_x.py"), row(1500, "tests/test_x.py")])
    assert why and "1 clean whole-file run" in why, why


def test_twin_reds_dirty_partial_cut_or_earlier_runs_do_not():
    rows = [row(900, "tests/test_x.py"),                                   # before the hint
            row(1100, "tests/test_x.py", failed=[NODE]),                   # red
            row(1200, "tests/test_x.py", clean=False),                     # dirty tree
            row(1300, "tests/test_x.py", whole=False),                     # a partial file run
            row(1400, "tests/test_x.py", cut=True),                        # failed list truncated
            row(1500, "tests/test_other.py")]                              # the node's file not run
    assert RC.stale_hint(NODE, 1000.0, rows) is None


def test_hint_time_comes_from_the_hint_event_and_an_unknown_hint_is_never_stale():
    ev = [RC.Event("code", "a" * 40, 1000, "S"), RC.Event("vault", "b" * 40, 2000, "S")]
    rows = [row(1500, "tests/test_x.py")]
    assert RC.hint_is_stale(NODE, "a" * 40, ev, rows)
    assert not RC.hint_is_stale(NODE, "b" * 40, ev, rows)          # the green is before this hint
    assert not RC.hint_is_stale(NODE, "c" * 40, ev, rows)          # not in the window
    assert not RC.hint_is_stale(NODE, None, ev, rows)


def test_locate_names_the_later_commit_with_the_record_s_reason():
    events = [RC.Event("code", f"{i:040x}", i, "S-old" if i < 50 else "S-new") for i in range(1, 101)]
    c = RC.locate_test_red("t::x", closer="S-me", before=("c0", "v0"), events=events,
                           probe=lambda node, code, vault: RETURN(0 if code == "c0" else int(code, 16)),
                           cluster_of=lambda s, t: None, hint_sha=events[19].sha, hint_stale=True)
    assert c.commit == events[89].sha and c.session == "S-new", c
    assert "GREEN since" in c.evidence and "re-proved here" not in c.evidence, c.evidence

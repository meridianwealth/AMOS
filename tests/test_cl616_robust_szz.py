"""F149 / CL-616: the robust SZZ (research/R-CL616-robust-szz.md). Each rule has a planted fault and its twin, in a
scratch repository built by the gate's own planter, so the test and the gate read one world."""
from __future__ import annotations

import importlib.util
import random
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import role_cases as RC          # noqa: E402


def _gate():
    spec = importlib.util.spec_from_file_location("_mc_robust_szz", REPO / "scripts" / "mc_cl616_robust_szz.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def world():
    g = _gate()
    tmp = Path(tempfile.mkdtemp(prefix="szz_t_"))
    w = g.World(tmp / "r")
    rng = random.Random(7)
    cases = {k: g.plant(w, k, i, rng) for i, k in enumerate(g.KINDS)}
    yield g, w, cases
    shutil.rmtree(tmp, ignore_errors=True)


def _robust(w, c):
    return RC.szz_robust(c["cl"], c["fix"], c["loci"], w.git, logged_at=c["logged_at"], row_text=c["row_text"], version=1)


def _as_built(w, c):
    parent = w.git(["rev-parse", c["fix"] + "^"])[1].strip()
    hc = RC.HistoryCase(cl=c["cl"], klass="K00", fix_commit=c["fix"], parent=parent, where_module=c["loci"][0],
                        loci=tuple(c["loci"]), pack="")
    return RC.szz(hc, w.git)


# --- the predicates --------------------------------------------------------------------------------------

def test_a_quote_swap_is_cosmetic_only_where_the_line_holds_one_kind_of_quote():
    assert RC.cosmetic_pair("x = 'a'", 'x = "a"')
    assert RC.cosmetic_pair("b = a  # note", "b = a")
    assert not RC.cosmetic_pair("""m = 'say "1"'""", """m = "say '1'" """)     # the near-miss
    assert not RC.cosmetic_pair("y = x * 3", "y = (x * 3)")


def test_a_deferral_must_name_this_fault_beside_a_deferral_word():
    assert RC.defers("keep the scaling, pending CL-403", "CL-403")
    assert not RC.defers("keep the scaling, pending CL-4031", "CL-403")
    assert not RC.defers("fix CL-403", "CL-403")
    assert not RC.defers("pending review", "CL-403")


# --- each kind: the as-built reading (the plant) and the robust one (the twin) ----------------------------

def test_clean_both_attribute_the_introducer(world):
    g, w, c = world
    r = _robust(w, c["CLEAN"])
    assert r.status == "SINGLE" and r.attributed == c["CLEAN"]["truth"]


def test_bulk_plant_the_as_built_filter_hides_the_introducer_twin_blocks_on_it(world):
    g, w, c = world
    assert _as_built(w, c["BULK"]).status == "NONE"
    r = _robust(w, c["BULK"])
    assert r.status == "BULK_BLOCKED" and r.attributed is None
    assert r.candidates[0]["sha"] == c["BULK"]["truth"] and r.candidates[0]["line_match"]


def test_defer_plant_attributes_the_deferral_twin_walks_back_to_the_author(world):
    g, w, c = world
    ab = _as_built(w, c["DEFER"])
    assert ab.status == "SINGLE" and ab.candidates[0][0] != c["DEFER"]["truth"]
    r = _robust(w, c["DEFER"])
    assert r.attributed == c["DEFER"]["truth"]
    assert [e["reason"] for e in r.excluded] in (["LATE"], ["DEFERRED"])


def test_late_partial_fix_is_walked_past(world):
    g, w, c = world
    assert _as_built(w, c["LATE"]).candidates[0][0] != c["LATE"]["truth"]
    r = _robust(w, c["LATE"])
    assert r.attributed == c["LATE"]["truth"] and r.excluded[0]["reason"] == "LATE"


def test_cosmetic_retouch_is_walked_past(world):
    g, w, c = world
    assert _as_built(w, c["COSMETIC"]).candidates[0][0] != c["COSMETIC"]["truth"]
    r = _robust(w, c["COSMETIC"])
    assert r.attributed == c["COSMETIC"]["truth"] and r.walked >= 1 and not r.excluded


def test_near_miss_quote_swap_stays_the_introducer(world):
    g, w, c = world
    r = _robust(w, c["NEAR_MISS"])
    assert r.attributed == c["NEAR_MISS"]["truth"]


def test_move_is_seen_through(world):
    g, w, c = world
    assert _as_built(w, c["MOVE"]).candidates[0][0] != c["MOVE"]["truth"]
    r = _robust(w, c["MOVE"])
    assert r.attributed == c["MOVE"]["truth"]


def test_two_authors_never_attribute_automatically_and_a_named_commit_does(world):
    g, w, c = world
    two = _robust(w, c["TWO_AUTHOR"])
    assert two.status == "HAND_CHECK" and two.attributed is None and len(two.candidates) == 2
    # amendment A1: a commit the row names ranks first and never attributes on its own authority
    named = _robust(w, c["NAMED"])
    assert named.status == "HAND_CHECK" and named.attributed is None
    assert named.candidates[0]["sha"] == c["NAMED"]["truth"] and named.candidates[0]["named"]


def test_defer_and_add_attributes_the_author_and_says_the_added_line_has_none(world):
    g, w, c = world
    r = _robust(w, c["DEFER_AND_ADD"])
    assert r.attributed == c["DEFER_AND_ADD"]["truth"] and r.excluded


def test_no_logging_date_means_no_late_exclusion(world):
    g, w, c = world
    x = dict(c["LATE"], logged_at=None)
    r = _robust(w, x)
    assert r.attributed != c["LATE"]["truth"] and not r.excluded


def test_the_gate_holds_on_a_small_world():
    g = _gate()
    s0, s1, excl, statuses = g.simulate(616, 2)
    assert s1["TWO_AUTHOR"]["auto"] == 0
    for k in g.KINDS:
        if k != "TWO_AUTHOR":
            assert s1[k]["correct"] == s1[k]["auto"] == 2 or k in ("BULK", "NAMED"), (k, s1[k], statuses.get(k))
    assert all(v == 0 for k, v in excl.items() if k != "DEFER_AND_ADD"), excl


def test_amendment_a2_a_fix_removing_nothing_in_the_named_module_abstains(world):
    g, w, c = world
    x = c["CLEAN"]
    off = RC.szz_robust(x["cl"], x["fix"], x["loci"], w.git, logged_at=x["logged_at"], where=("elsewhere.py",), version=1)
    assert off.status == "NO_REMOVAL" and "the row names" in off.why
    on = RC.szz_robust(x["cl"], x["fix"], x["loci"], w.git, logged_at=x["logged_at"], where=tuple(x["loci"]), version=1)
    assert on.attributed == x["truth"]


# --- the re-derivation (step 5): a prior hand-check is never trusted against the robust reading -----------

def _rc(cl, status, attributed=None, top=None, line_match=True):
    cands = ({"sha": top or attributed, "lines": 1, "line_match": line_match, "bulk": status == "BULK_BLOCKED",
              "named": False},) if (top or attributed) else ()
    return RC.RobustCase(cl=cl, fix_commit="f", parent="p", status=status, attributed=attributed, candidates=cands)


def test_rederive_admits_auto_and_agreeing_hand_checks_and_holds_the_rest():
    cases = [_rc("CL-1", "SINGLE", "aaaa1111"), _rc("CL-2", "SINGLE", "bbbb2222"),
             _rc("CL-3", "BULK_BLOCKED", top="cccc3333"), _rc("CL-4", "BULK_BLOCKED", top="dddd4444"),
             _rc("CL-5", "HAND_CHECK", top="eeee5555"), _rc("CL-6", "NONE"),
             _rc("CL-7", "HAND_CHECK", top="ffff6666", line_match=False)]
    hand = {"CL-2": None, "CL-3": "cccc3333", "CL-4": "edd65fbd", "CL-7": "ffff6666"}
    got = RC.robust_reviewer_set(cases, hand)
    assert got["CL-1"] == {"state": "ADMITTED", "how": "auto", "commit": "aaaa1111"}
    assert got["CL-2"]["state"] == "HELD" and "rejected" in got["CL-2"]["why"]
    assert got["CL-3"]["state"] == "ADMITTED" and got["CL-3"]["how"] == "hand_agrees"
    assert got["CL-4"]["state"] == "HELD" and "edd65fbd" in got["CL-4"]["why"]     # the CL-403 shape
    assert got["CL-5"]["state"] == "HELD" and "never hand-checked" in got["CL-5"]["why"]
    assert got["CL-6"]["state"] == "OUT"
    assert got["CL-7"]["state"] == "HELD"                                          # no line-match, no entry

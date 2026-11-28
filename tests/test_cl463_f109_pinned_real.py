"""CL-463 (F109): the adopt-authority gate's REAL arm judges the ledger it was
hand-read against, LISTS what moved since, and never reads GREEN on a pin the
repository cannot show. Research note `research/R-CL463-f109-pinned-real-arm.md`.

Plants (RED on the base code 7c635cb4's shape) and their twins (GREEN, the
same path, healthy):

* a pin commit the repository cannot show: the base raised CalledProcessError
  and the gate produced no verdict at all; now `arm_real` reads UNMEASURED with
  its reason and `verdict_for` reads UNMEASURED, exit 2, never GREEN;
* the five negatives RATIFIED after the hand-reading (addenda 893, 898 to 901):
  the base said nothing about them; now each is LISTED as moved, pinned
  UNRESOLVED against its reading on the committed HEAD ledger, and the listing
  is never scored: M4 holds on the pinned text whatever the listing says.

The arm is read through the gate's own `arm_real` on this repository's git, so
the twin is the real committed record, not a fixture.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "mc_f109_adopt_authority.py"


def _load():
    spec = importlib.util.spec_from_file_location("mc_f109_cl463", GATE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mc_f109_cl463"] = mod
    spec.loader.exec_module(mod)
    return mod


G = _load()


def _has_commit(sha: str) -> bool:
    r = subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True)
    return r.returncode == 0


needs_pin = pytest.mark.skipif(not _has_commit(G.REAL_LEDGER_AT),
                               reason="this checkout carries no history to the pinned ledger commit")

#: the ids ratified after the hand-reading, and where (the F118 prediction file, 2026-11-04)
RATIFIED_LATER = ("R-CL378-1", "R-CL378-2", "R-CL378-3", "R-CL378-4", "R-F108-1")

#: F74 / CL-855, 2026-11-19 (session A6): the live adopt history's FIRST act, copied verbatim from
#: LR.release_state(LR.live_root(REPO))["history"][0] on the live root that day. The pin and moved-since
#: tests below read the live history only to pass arm_real's early return; in a sealed export no adopt is
#: recorded and they read UNMEASURED (KeyError 'moved_since'; seq 14 and the A6 sealed run of 43ed874f).
#: They plant this one act, so they test the pinned reading wherever they run. The live history ITSELF is
#: still read, through the one resolver, by test_twin_the_live_root_is_read_through_the_one_resolver.
LIVE_FIRST_ACT = {"act": "adopt", "by": "Hussain", "commit": "556c49d72b5084446814bcba7b092ae9798f8400",
                  "on": "2026-10-19", "previous": None, "release_id": "r20261017-556c49d",
                  "why": "R-CL244-10 go now, 2026-10-18"}


def _plant_one_adopt(monkeypatch):
    monkeypatch.setattr(G.LR, "release_state", lambda root: {"history": [dict(LIVE_FIRST_ACT)]})


# ----------------------------------------------------------------- plants
def test_plant_a_pin_the_repository_cannot_show_reads_unmeasured_not_a_crash():
    real = G.arm_real(ledger_at="0" * 40)
    assert "unmeasured" in real
    assert "0000000000" in real["unmeasured"]
    assert real["ledger_at"] == "0" * 40


def test_plant_an_unmeasured_real_arm_is_never_green_and_exits_two():
    inv = {"M1": True, "M2": True, "M3": True, "M4": True, "M5": True}
    v = G.verdict_for(inv, {"unmeasured": "the repository cannot show 000000000000"}, worlds=400, seeds=2)
    assert v.startswith("UNMEASURED")
    assert G.exit_code(v) == 2


@needs_pin
def test_plant_the_ratified_negatives_are_listed_as_moved(monkeypatch):
    _plant_one_adopt(monkeypatch)
    real = G.arm_real()
    moved = real["moved_since"]
    for rid in RATIFIED_LATER:
        assert moved[rid]["pinned"] == "UNRESOLVED"
        assert moved[rid]["head"] == "UNBOUND"


# ----------------------------------------------------------------- twins
@needs_pin
def test_twin_the_pinned_text_still_reads_every_negative_unresolved(monkeypatch):
    _plant_one_adopt(monkeypatch)
    real = G.arm_real()
    assert real["live_first_act"] == "AUTHORISED"      # the planted act is the live one: R-CL244-10 binds it
    assert "unmeasured" not in real
    assert real["ledger_at"] == G.REAL_LEDGER_AT
    assert set(real["negatives"]) == set(G.NEGATIVES)
    assert all(v == "UNRESOLVED" for v in real["negatives"].values())
    assert real["r_cl244_10"]["status"] == "AUTHORISED" and real["r_cl244_10"]["addendum"] == 791
    assert real["ruled_ids"] >= G.HAND_READ_IDS


def _healthy_real(**kw):
    real = {"ledger_at": G.REAL_LEDGER_AT, "ruled_ids": G.HAND_READ_IDS, "negatives": {k: "UNRESOLVED" for k in G.NEGATIVES},
            "r_cl244_10": {"status": "AUTHORISED", "addendum": 791, "bound_by": "release id r20261017-556c49d"},
            "live_first_act": "AUTHORISED", "moved_since": {}}
    real.update(kw)
    return real


def test_twin_the_listing_is_never_scored():
    assert G.m4_holds(_healthy_real())
    moved = {k: {"pinned": "UNRESOLVED", "head": "UNBOUND"} for k in RATIFIED_LATER}
    assert G.m4_holds(_healthy_real(moved_since=moved))
    assert not G.m4_holds(_healthy_real(negatives={**{k: "UNRESOLVED" for k in G.NEGATIVES}, "R-F42-3": "UNBOUND"}))


def test_twin_a_measured_real_arm_with_every_invariant_true_reads_green():
    inv = {"M1": True, "M2": True, "M3": True, "M4": True, "M5": True}
    v = G.verdict_for(inv, {"negatives": {}}, worlds=400, seeds=2)
    assert v.startswith("GREEN (5 of 5 invariants; 400 worlds over 2 seeds)")
    assert G.exit_code(v) == 0


def test_twin_a_false_invariant_reads_red_and_exits_one():
    inv = {"M1": True, "M2": True, "M3": True, "M4": False, "M5": True}
    v = G.verdict_for(inv, {"negatives": {}}, worlds=400, seeds=2)
    assert v.startswith("RED (4 of 5")
    assert G.exit_code(v) == 1


@needs_pin
def test_an_unreadable_head_ledger_is_said_and_scores_nothing(monkeypatch):
    monkeypatch.setattr(G.AA, "committed_ledger", lambda root: None)
    _plant_one_adopt(monkeypatch)
    real = G.arm_real()
    assert real["moved_since"] == {} and real["head_ledger"] == "unreadable"
    assert real["negatives"] == {k: "UNRESOLVED" for k in G.NEGATIVES}     # the pin decides; HEAD is only listed


@needs_pin
def test_plant_a_live_root_with_no_adopt_history_reads_unmeasured(monkeypatch, tmp_path):
    # the base read LR.release_state(REPO): from a worktree that is an empty history, and M4 read RED
    monkeypatch.setattr(G.LR, "live_root", lambda root=None: tmp_path)
    real = G.arm_real()
    assert "unmeasured" in real and "records no adopt" in real["unmeasured"]
    assert not G.m4_holds(real)


@needs_pin
@pytest.mark.skipif(not (G.LR.release_state(G.LR.live_root(REPO)).get("history")),
                    reason="no live release state on this machine")
def test_twin_the_live_root_is_read_through_the_one_resolver():
    real = G.arm_real()
    assert real["live_root"] == str(G.LR.live_root(REPO))
    assert real["live_first_act"] == "AUTHORISED"
    assert G.m4_holds(real)

"""F140 / CL-676 step 4 — the close runner's declared name, `close-runner`, the one amendment to 28.F's binding as
ruled (ledger 1493bd2b; `research/R-CL676-close-does-the-fold.md`, pre-registration of steps 3 and 4)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from adaptive_apex.governance import fold_runner as FR
from adaptive_apex.governance import session_binding as SB

REPO = Path(__file__).resolve().parents[1]
STAMP = {"pid": 4242, "create_time": 1000.0}
BORN = {4242: 1000, 77: 5}.get


def _admit(paths=FR.FOLD_PATHS, stamp=STAMP, chain=(9001, 4242, 1), creation=BORN):
    return SB.runner_refusal(paths, stamp=stamp, chain=chain, creation=creation)


# ------------------------------------------------------------------ 6: only the process the runner stamped
def _assert_refused(why):
    assert why and why.startswith("REFUSED") and "close-runner" in why, why


def test_plant_a_name_check_alone_admits_any_process():
    with pytest.raises(AssertionError):                   # admitting by the name alone, as a declared name is
        _assert_refused((lambda paths, **k: None)(FR.FOLD_PATHS, stamp=STAMP, chain=(9001, 1), creation=BORN))


@pytest.mark.parametrize("stamp, chain, creation", [
    (STAMP, (9001, 77, 1), BORN),                          # a process the runner did not start
    (None, (9001, 4242, 1), BORN),                         # no runner has stamped
    ({"pid": 4242, "create_time": 1000.0}, (9001, 4242), {4242: 2000}.get),   # the pid was reused
    ({"pid": 4242, "create_time": 1000.0}, (9001, 4242), {}.get),             # the runner has ended
])
def test_twin_close_runner_is_refused_from_any_process_the_stamp_does_not_name(stamp, chain, creation):
    _assert_refused(_admit(stamp=stamp, chain=chain, creation=creation))


def test_the_runner_itself_and_its_children_are_admitted_for_the_fold_files_and_for_a_claim():
    assert _admit() is None                                # a child of the runner (safe_commit it started)
    assert _admit(chain=(4242,)) is None                   # the runner itself
    assert _admit(paths=None) is None                      # a claim lands no path


# ------------------------------------------------------------------ 7: the fold's two files only
def test_plant_and_twin_a_path_outside_the_fold_is_refused():
    with pytest.raises(AssertionError):                   # a path check that admits anything under the name
        _assert_refused((lambda paths, **k: None)(["tools/close_queue.py"], stamp=STAMP, chain=(4242,),
                                                  creation=BORN))
    why = _admit(paths=list(FR.FOLD_PATHS) + ["tools/close_queue.py"])
    _assert_refused(why)
    assert "tools/close_queue.py" in why
    assert _admit(paths=["adaptive_apex\\governance\\id_registry.py"]) is None   # a Windows spelling of one


def test_route_refusal_sends_the_runners_name_to_its_own_reading_and_every_other_name_unchanged(monkeypatch):
    seen = []
    monkeypatch.setattr(SB, "_runner_reading", lambda est, paths: seen.append(paths) or "REFUSED: runner")
    assert SB.route_refusal(FR.RUNNER_NAME, REPO, paths=["x"]) == "REFUSED: runner" and seen == [["x"]]
    # another name never reaches the runner's reading: the session's own route answers it, as before
    SB.route_refusal("A9-not-a-session", REPO, paths=["x"], events=[],
                     identity=type("R", (), {"refusal": None, "detections": []})())
    assert seen == [["x"]]


def test_the_live_reading_refuses_this_test_process_which_no_runner_stamped(tmp_path, monkeypatch):
    why = SB._runner_reading(tmp_path, list(FR.FOLD_PATHS))          # no stamp under tmp_path
    _assert_refused(why)
    (tmp_path / "data" / "governance").mkdir(parents=True)
    (tmp_path / SB.RUNNER_STAMP_REL).write_text('{"pid": 1, "create_time": 0}', encoding="utf-8")
    _assert_refused(SB._runner_reading(tmp_path, list(FR.FOLD_PATHS)))
    assert os.getpid() != 1

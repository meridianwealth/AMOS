"""CL-159 — the suite's known failures: a declared attribution, a computed state.

`tools/known_failures.py` replaces the literal list `fold_clusters --status`
printed, one entry of which had been passing since five hours after it was
written. The first test here is the loud half: when a declared failure turns
green, THIS test goes red in the same run, so the session that turned it
retires the entry in the same act — `xfail(strict=True)`'s contract, kept out
of the failing tests themselves.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools import known_failures as KF  # noqa: E402


# ---- the live list --------------------------------------------------------

def test_every_declared_known_failure_still_fails():
    res = KF.verify()
    wrong = [(e.nodeid, s, d) for e, s, d in res if s != "FAILS"]
    assert not wrong, (
        "a declared known failure is no longer failing — RETIRE it in "
        "tools/known_failures.py (move it to RETIRED with the date and the "
        f"commit that turned it) in the same act: {wrong}")


def test_every_entry_is_owned_by_an_issued_fault_id():
    from adaptive_apex.governance.id_registry import build_index
    issued = {f"CL-{i.local}" for i in build_index().issuances
              if i.prefix == "CL"}
    for e in KF.KNOWN_FAILURES:
        assert e.owner in issued, (e.nodeid, e.owner)


def test_entries_are_well_formed_and_never_both_known_and_retired():
    known = {e.nodeid for e in KF.KNOWN_FAILURES}
    retired = {r.nodeid for r in KF.RETIRED}
    assert not known & retired
    assert len(known) == len(KF.KNOWN_FAILURES), "a node id is declared twice"
    for e in KF.KNOWN_FAILURES:
        dt.date.fromisoformat(e.recorded)
        assert e.source.strip() and e.cause.strip()
        assert e.signature.strip(), (
            f"{e.nodeid} has no signature, so a NEW failure in that test "
            "would read as the known one")
    for r in KF.RETIRED:
        dt.date.fromisoformat(r.retired)
        assert r.why.strip()


def test_the_retired_entry_is_the_one_cl159_found_passing():
    assert any("test_the_fault_log_parses_as_an_issuance_site" in r.nodeid
               for r in KF.RETIRED)


# ---- the classifier, on planted tests -------------------------------------

PLANTS = '''
import os, pathlib, time
COUNTER = pathlib.Path(__file__).with_name("counter.txt")

def test_red():
    assert False, "the declared reason"

def test_red_for_another_reason():
    assert False, "a new regression"

def test_green():
    assert True

def test_green_then_red():
    n = int(COUNTER.read_text()) if COUNTER.exists() else 0
    COUNTER.write_text(str(n + 1))
    assert n == 0          # passes on the first run only

def test_hangs():
    time.sleep(4)

class TestGroup:
    def test_in_class(self):
        assert False
'''


def _plant(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_plants.py").write_text(PLANTS, encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    return tmp_path


def _kf(name, signature=""):
    return KF.KnownFailure(f"tests/test_plants.py::{name}", "2026-10-01",
                           "plant", "plant", "CL-1", signature)


def test_verify_tells_each_state_apart(tmp_path):
    root = _plant(tmp_path)
    entries = [_kf("test_red"), _kf("test_green"), _kf("test_green_then_red"),
               _kf("test_renamed_away"), _kf("TestGroup::test_in_class")]
    got = {e.nodeid.split("::", 1)[1]: s
           for e, s, _ in KF.verify(entries, root=root, reruns=3, timeout=60)}
    assert got == {
        "test_red": "FAILS",
        "test_green": "PASSES",
        "test_green_then_red": "FLAKY",       # one green is not retirement
        "test_renamed_away": "NOT_COLLECTED",  # and it did not abort the run
        "TestGroup::test_in_class": "FAILS",
    }


def test_a_known_id_failing_for_a_new_reason_reads_changed(tmp_path):
    root = _plant(tmp_path)
    res = KF.verify([_kf("test_red", "the declared reason"),
                     _kf("test_red_for_another_reason", "the declared reason")],
                    root=root, reruns=1, timeout=60)
    got = {e.nodeid.split("::", 1)[1]: s for e, s, _ in res}
    assert got == {"test_red": "FAILS",
                   "test_red_for_another_reason": "CHANGED"}
    assert "a new regression" in res[1][2]
    out = "\n".join(KF.render(res, dt.date(2026, 10, 8)))
    assert "DIFFERENT reason" in out


def test_a_run_that_cannot_answer_reads_unverified_never_a_guess(tmp_path):
    root = _plant(tmp_path)
    [(_, state, _)] = KF.verify([_kf("test_hangs")], root=root, reruns=1,
                                timeout=1)
    assert state == "UNVERIFIED"


def test_exists_reads_classes_and_parametrised_ids(tmp_path):
    root = _plant(tmp_path)
    assert KF.exists("tests/test_plants.py::TestGroup::test_in_class", root)
    assert KF.exists("tests/test_plants.py::test_red[case-1]", root)
    assert not KF.exists("tests/test_plants.py::TestGroup::test_red", root)
    assert not KF.exists("tests/test_missing.py::test_red", root)


def test_render_says_retire_on_a_pass_and_aged_past_the_limit():
    old = KF.KnownFailure("tests/t.py::test_a", "2026-09-01", "s", "c", "CL-1")
    today = dt.date(2026, 10, 8)            # threaded, never read
    out = "\n".join(KF.render([(old, "FAILS", "")], today))
    assert "AGED" in out and "RETIRE" not in out
    out = "\n".join(KF.render([(old, "PASSES", "green on 3 of 3 runs")], today))
    assert "RETIRE" in out and "AGED" not in out
    fresh = KF.KnownFailure("tests/t.py::test_a", "2026-10-07", "s", "c", "CL-1")
    assert "AGED" not in "\n".join(KF.render([(fresh, "FAILS", "")], today))

"""CL-370 (F22): the regression-only gate compares base and candidate in ONE
run, item by item — `adaptive_apex/governance/suite_compare.py`.

Each plant is one of prod-18's measured failure classes (research/SPLIT-
breaktest.md section 4) and must read as the rule says; each twin must not.
The end-to-end cases run real pytest on two tiny trees in one call.
"""
from __future__ import annotations

import sys
from pathlib import Path

from adaptive_apex.governance import suite_compare as SC

FP = {"python": "3.14", "packages": "p", "data_root": "d", "vault": "v"}


def _cmp(base, cand, **kw):
    kw.setdefault("base_fp", FP)
    kw.setdefault("cand_fp", FP)
    return SC.compare(base, cand, **kw)


def test_twin_identical_outcomes_pass_with_the_blind_spot_named():
    base = {"t::a": "passed", "t::b": "failed", "t::c": "skipped"}
    r = _cmp(base, dict(base), base_retry={}, cand_retry={})
    assert r["status"] == "PASS" and r["regressions"] == []
    assert r["blind_spot"] == ["t::b", "t::c"]                    # named, never just PASS
    assert "invisible: 2" in r["note"]
    assert r["collected"] == {"base": 3, "candidate": 3}


def test_plant_green_to_fail_skip_error_and_missing_each_count():
    base = {"t::f": "passed", "t::s": "passed", "t::e": "passed", "t::m": "passed", "t::ok": "passed"}
    cand = {"t::f": "failed", "t::s": "skipped", "t::e": "error", "t::ok": "passed"}
    r = _cmp(base, cand, base_retry={k: "passed" for k in base}, cand_retry=cand)
    assert r["status"] == "FAIL"
    assert {x["item"]: x["candidate"] for x in r["regressions"]} == {
        "t::f": "failed", "t::s": "skipped", "t::e": "error", "t::m": "missing"}


def test_plant_an_environment_mismatch_reads_incomparable_never_fail():
    """prod-18's B vs A: identical code, two data roots, 121 'regressions'."""
    base = {f"t::{i}": "passed" for i in range(10)}
    cand = {f"t::{i}": ("skipped" if i < 6 else "passed") for i in range(10)}
    r = SC.compare(base, cand, base_fp=FP, cand_fp=dict(FP, data_root="other"))
    assert r["status"] == "INCOMPARABLE" and r["regressions"] == []
    assert "data_root" in r["note"]


def test_plant_a_flip_that_passes_its_candidate_retry_is_flaky_and_not_counted():
    """prod-18's B vs RB: three wall-clock flips an hour apart."""
    base = {"t::clock": "passed", "t::real": "passed"}
    cand = {"t::clock": "failed", "t::real": "failed"}
    r = _cmp(base, cand, base_retry={"t::clock": "passed", "t::real": "passed"},
             cand_retry={"t::clock": "passed", "t::real": "failed"})
    assert [x["item"] for x in r["flaky"]] == ["t::clock"]
    assert [x["item"] for x in r["regressions"]] == ["t::real"] and r["status"] == "FAIL"


def test_plant_a_base_that_fails_its_own_retry_is_unstable_and_not_counted():
    base = {"t::u": "passed"}
    r = _cmp(base, {"t::u": "failed"}, base_retry={"t::u": "failed"}, cand_retry={"t::u": "failed"})
    assert r["status"] == "FLAKY" and [x["item"] for x in r["unstable"]] == ["t::u"]   # surfaced
    assert r["regressions"] == []                                                      # never counted


def test_plant_a_regression_inside_a_base_failure_is_in_the_blind_spot_by_name():
    """prod-18's P2: the fee-ladder test already failed at base."""
    base = {"t::ladder": "failed", "t::other": "passed"}
    r = _cmp(base, {"t::ladder": "failed", "t::other": "passed"}, base_retry={}, cand_retry={})
    assert r["status"] == "PASS" and r["blind_spot"] == ["t::ladder"]
    assert r["blind_by_outcome"]["failed"] == 1


def test_a_side_with_no_results_is_incomplete():
    assert SC.compare(None, {"t::a": "passed"})["status"] == "INCOMPLETE"
    assert SC.compare({"t::a": "passed"}, None)["status"] == "INCOMPLETE"


def test_an_unretried_suspect_still_counts_and_says_so():
    r = _cmp({"t::a": "passed"}, {"t::a": "failed"})
    assert r["status"] == "FAIL" and r["regressions"][0]["retried"] is False


def test_retry_argv_keeps_options_and_drops_paths():
    argv = ["-m", "pytest", "tests/", "-q", "-n", "16", "--dist", "worksteal", "-rfE",
            "--deselect", "tests/x.py::y", "-p", "no:cacheprovider"]
    assert SC._retry_argv(argv) == ["-m", "pytest", "-q", "-n", "16", "--dist", "worksteal", "-rfE",
                                    "--deselect", "tests/x.py::y", "-p", "no:cacheprovider"]


def _tree(root: Path, body: str):
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_x.py").write_text(body, encoding="utf-8")
    return root


BASE = ("import pytest\n"
        "def test_kept(): assert True\n"
        "def test_broken(): assert True\n"
        "def test_skipped(): assert True\n"
        "def test_gone(): assert True\n"
        "def test_already_red(): assert False\n"
        "class TestK:\n    def test_m(self): assert True\n")
CAND = ("import pytest\n"
        "def test_kept(): assert True\n"
        "def test_broken(): assert False\n"
        "@pytest.mark.skip(reason='planted')\n"
        "def test_skipped(): assert True\n"
        "def test_already_red(): assert False\n"
        "class TestK:\n    def test_m(self): assert True\n")


def test_end_to_end_one_run_reads_every_class_by_name(tmp_path):
    b, c = _tree(tmp_path / "b", BASE), _tree(tmp_path / "c", CAND)
    argv = ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"]
    r = SC.run_compared(b, c, sys.executable, argv, data_root=str(tmp_path))
    assert r["collected"] == {"base": 6, "candidate": 5}
    assert {x["item"]: x["candidate"] for x in r["regressions"]} == {
        "tests/test_x.py::test_broken": "failed", "tests/test_x.py::test_skipped": "skipped",
        "tests/test_x.py::test_gone": "missing"}
    # a MISSING item cannot be retried (asking pytest for it voids the batch); it counts unretried
    assert {x["item"]: x["retried"] for x in r["regressions"]} == {
        "tests/test_x.py::test_broken": True, "tests/test_x.py::test_skipped": True,
        "tests/test_x.py::test_gone": False}
    assert r["blind_spot"] == ["tests/test_x.py::test_already_red"]
    assert r["status"] == "FAIL" and r["runs"]["retried"] == 3


def test_end_to_end_twin_identical_trees_pass(tmp_path):
    b, c = _tree(tmp_path / "b", BASE), _tree(tmp_path / "c", BASE)
    r = SC.run_compared(b, c, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path))
    assert r["status"] == "PASS" and r["regressions"] == [] and r["runs"]["suspects"] == 0
    assert "tests/test_x.py::TestK::test_m" not in r["blind_spot"]


def test_end_to_end_a_flip_is_retried_in_the_same_run_and_named_flaky(tmp_path):
    flip = ("import pathlib\n"
            "def test_flip():\n"
            "    p = pathlib.Path(__file__).with_name('seen')\n"
            "    first = not p.exists()\n"
            "    p.write_text('x')\n"
            "    assert not first\n")
    b = _tree(tmp_path / "b", "def test_flip(): assert True\n")
    c = _tree(tmp_path / "c", flip)
    r = SC.run_compared(b, c, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path))
    assert r["status"] == "FLAKY" and [x["item"] for x in r["flaky"]] == ["tests/test_x.py::test_flip"]
    assert r["regressions"] == []


def test_the_release_gate_carries_the_comparison_up_by_its_own_word(tmp_path, monkeypatch):
    """The build gate reads the one-run comparison: regressions FAIL and are
    named; INCOMPARABLE and INCOMPLETE are carried up as themselves (a plain
    adopt then refuses them); the base is the previous release's COMMIT."""
    import importlib.util
    here = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("release_tool_cl370", here / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {"current": "r-old"})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "old" if "r-old" in str(p) else "new"})
    from adaptive_apex.governance import release_gates as RG
    monkeypatch.setattr(RG, "gate_release", lambda *a, **k: {"status": "PASS"})
    monkeypatch.setattr(rt, "_hermetic_release", lambda commit, on, with_artifacts=False: tmp_path)
    # F118 / CL-425's suite half (2026-10-28): a proven twin, so this test stays
    # about how the comparison's OWN word is carried up
    monkeypatch.setattr(rt, "_twin_identity", lambda live, root, on: (
        {"root": tmp_path, "manifest_digest": "d", "release_manifest_digest": "d",
         "equal_to_release": True}, None))
    asked = {}

    def fake(word, regs=()):
        def _c(live, root, base, python, on):
            asked["base"] = base
            return {"status": word, "regressions": [{"item": r, "candidate": "failed"} for r in regs],
                    "collected": {"base": 2, "candidate": 2}, "runs": {"candidate": {"exit": 1}},
                    "candidate_outcomes": {"t::a": "passed", "t::b": "failed"},
                    "blind_spot": ["t::z"]}
        return _c
    for word in ("INCOMPARABLE", "INCOMPLETE", "NONE", "FLAKY", "UNGATED"):
        monkeypatch.setattr(rt, "_compared_suite", fake(word))
        g = rt.gate(tmp_path, tmp_path / "cand", python="py", run_tests=True)
        assert g["status"] == word and g["new_failures"] == []
    monkeypatch.setattr(rt, "_compared_suite", fake("FAIL", ["t::b"]))
    g = rt.gate(tmp_path, tmp_path / "cand", python="py", run_tests=True)
    assert g["status"] == "FAIL" and g["new_failures"] == ["t::b"] and asked["base"] == "old"
    assert g["suite"]["collected"] == 2 and g["suite"]["blind_spot"] == {"count": 1, "names": ["t::z"]}
    monkeypatch.setattr(rt, "_compared_suite", fake("PASS"))
    assert rt.gate(tmp_path, tmp_path / "cand", python="py", run_tests=True)["status"] == "PASS"


def test_end_to_end_a_retry_reaches_parametrised_ids_with_quotes_and_brackets(tmp_path):
    """Found 2026-10-23 re-verifying prod-c5's R-CL244-12 runs: a retry passed
    through bash and the Windows command line lost the quotes in ids such as
    `[\"x\"]`, pytest matched NOTHING (tests=0) and all 29 suspects lost their
    retry. This module passes a list argv straight to python: every id must
    come back, on both sides."""
    base = ('import pytest\n'
            '@pytest.mark.parametrize("v", ["x", 3, [], "a b", "q\'s"])\n'
            'def test_p(v): assert True\n')
    cand = ('import pytest\n'
            '@pytest.mark.parametrize("v", ["x", 3, [], "a b", "q\'s"])\n'
            'def test_p(v): assert False\n')
    b, c = _tree(tmp_path / "b", base), _tree(tmp_path / "c", cand)
    r = SC.run_compared(b, c, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path))
    assert r["runs"]["suspects"] == 5 and r["runs"]["retried"] == 5
    assert len(r["regressions"]) == 5
    assert all(x["retried"] and x["candidate_retry"] == "failed" for x in r["regressions"])


def test_plant_a_void_retry_never_turns_regressions_into_unstable():
    """Adversarial, 2026-10-23: a retry that matched nothing returns an EMPTY
    result. Read as "base retry missing" it made every suspect UNSTABLE, which
    is not counted, and the gate read PASS on a real regression. An item a
    retry did not report is NOT RETRIED, and counts."""
    base = {"t::a": "passed", "t::b": "passed"}
    cand = {"t::a": "failed", "t::b": "skipped"}
    r = _cmp(base, cand, base_retry={}, cand_retry={})
    assert r["status"] == "FAIL" and r["unstable"] == []
    assert sorted(x["item"] for x in r["regressions"]) == ["t::a", "t::b"]
    assert all(x["retried"] is False for x in r["regressions"])
    # twin: a base retry that REPORTS the item red is unstable, as before
    r2 = _cmp({"t::a": "passed"}, {"t::a": "failed"}, base_retry={"t::a": "failed"}, cand_retry={"t::a": "failed"})
    assert [x["item"] for x in r2["unstable"]] == ["t::a"]


def test_plant_a_flake_the_retry_clears_reads_flaky_never_pass_unless_quarantined():
    """R-CL244-12 revised (break-tested 2026-10-23): an intermittent regression
    failing with probability p per run is COUNTED only p^2 of the time but
    SURFACED p of the time, as FLAKY, which is never PASS. Only an item named
    on the quarantine list reads PASS, and it is still named."""
    base, cand = {"t::a": "passed", "t::b": "passed"}, {"t::a": "failed", "t::b": "passed"}
    fk = dict(base_retry={"t::a": "passed"}, cand_retry={"t::a": "passed"})
    assert _cmp(base, cand, **fk)["status"] == "FLAKY"
    r = _cmp(base, cand, quarantine={"t::a"}, **fk)
    assert r["status"] == "PASS" and [x["item"] for x in r["flaky"]] == ["t::a"]
    # an UNSTABLE item (base retry red) is the same: surfaced unless named
    assert _cmp({"t::u": "passed"}, {"t::u": "failed"}, base_retry={"t::u": "failed"},
                cand_retry={"t::u": "failed"})["status"] == "FLAKY"


def test_plant_an_empty_selection_reads_none_and_nothing_green_at_base_reads_ungated():
    assert _cmp({}, {})["status"] == "NONE"
    r = _cmp({"t::a": "failed", "t::b": "skipped"}, {"t::a": "failed", "t::b": "skipped"})
    assert r["status"] == "UNGATED" and r["blind_spot"] == ["t::a", "t::b"]
    # twin: one GREEN at base, unchanged -> PASS with the blind spot named
    assert _cmp({"t::a": "passed", "t::b": "failed"}, {"t::a": "passed", "t::b": "failed"})["status"] == "PASS"


def test_plant_the_network_is_denied_on_both_sides_and_loopback_is_not(tmp_path):
    """The twin's base read RED on HTTP 429 from a public page while the
    candidate read GREEN (2026-10-23). The GATE arms the guard on both sides
    as a plugin of its own; neither tree carries anything (the base is an
    older commit that may not), and the same test fails the SAME way on both
    sides: no flip, a named blind spot."""
    body =("import socket, threading\n"
            "def test_outside():\n"
            "    s = socket.socket(); s.settimeout(2)\n"
            "    try:\n"
            "        s.connect(('203.0.113.1', 80))\n"
            "    except PermissionError:\n"
            "        raise\n"
            "    except OSError:\n"
            "        pass\n"
            "def test_loopback():\n"
            "    srv = socket.socket(); srv.bind(('127.0.0.1', 0)); srv.listen(1)\n"
            "    c = socket.socket(); c.connect(srv.getsockname()); c.close(); srv.close()\n")
    trees = [_tree(tmp_path / side, body) for side in ("b", "c")]
    r = SC.run_compared(*trees, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path))
    assert r["fingerprint"]["base"]["network"] == "denied"
    assert r["status"] == "PASS" and r["regressions"] == []
    assert r["blind_spot"] == ["tests/test_x.py::test_outside"]            # refused on both sides, named
    assert r["candidate_outcomes"]["tests/test_x.py::test_loopback"] == "passed"


def test_twin_with_the_network_open_the_outside_test_is_not_refused(tmp_path):
    """Twin of the guard plant: the same tree, `deny_network=False`, and the
    outside connection is not refused (it times out to an OSError the test
    tolerates), so the item is GREEN and not in the blind spot."""
    body = ("import socket\n"
            "def test_outside():\n"
            "    s = socket.socket(); s.settimeout(1)\n"
            "    try:\n"
            "        s.connect(('203.0.113.1', 80))\n"
            "    except PermissionError:\n"
            "        raise\n"
            "    except OSError:\n"
            "        pass\n")
    trees = [_tree(tmp_path / side, body) for side in ("b", "c")]
    r = SC.run_compared(*trees, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path), deny_network=False)
    assert r["fingerprint"]["base"]["network"] == "open" and r["blind_spot"] == []


def test_the_quarantine_is_read_from_the_committed_file_and_needs_a_named_reason(tmp_path):
    """R-CL244-12's quarantine rule (ruled 2026-10-23, addendum 869): any
    session may add a test WITH A NAMED REASON, in a committed file the gate
    reads. An entry without a reason is refused and named, never honoured."""
    import json
    gov = tmp_path / "adaptive_apex" / "governance"
    gov.mkdir(parents=True)
    (gov / "suite_quarantine.json").write_text(json.dumps({
        "t::ok": {"reason": "reads the wall clock (CL-371 class)", "added": "2026-10-23", "by": "prod-2f"},
        "t::bare": {"added": "2026-10-23"},
        "t::blank": {"reason": "  "}}), encoding="utf-8")
    q = SC.load_quarantine(tmp_path)
    assert q["accepted"] == ["t::ok"] and q["refused"] == ["t::bare", "t::blank"]
    assert SC.load_quarantine(tmp_path / "absent") == {"accepted": [], "refused": [], "file": None}


def test_the_shipped_quarantine_file_is_valid_and_starts_empty():
    q = SC.load_quarantine(Path(__file__).resolve().parents[1])
    assert q["file"] and q["refused"] == []


# ---------------------------------------------------------------- CL-378 (F106)
_STORE_WRITER = ("import os\n"
                 "def test_writes_a_live_store():\n"
                 "    os.makedirs('data', exist_ok=True)\n"
                 "    try:\n"
                 "        open(os.path.join('data', 'loop_state.jsonl'), 'a').write('planted')\n"
                 "    except Exception:\n"
                 "        pass                                   # the estate's own swallowing idiom\n"
                 "def test_writes_its_own_tmp(tmp_path):\n"
                 "    (tmp_path / 'x.jsonl').write_text('ok')\n")


def test_plant_the_gate_guards_the_live_stores_on_both_sides_even_an_old_base(tmp_path):
    """CL-378: neither tree carries the store guard (the base is an OLDER
    commit, its conftest predates it); the GATE arms it on both sides as a
    plugin of its own. The planted test writes a store and SWALLOWS the
    refusal: the file is never created on either side and the test fails the
    SAME way on both, a named blind spot, never a flip; the honest test passes."""
    trees = [_tree(tmp_path / side, _STORE_WRITER) for side in ("b", "c")]
    for t in trees:
        (t / "data").mkdir()
    r = SC.run_compared(*trees, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path))
    assert r["fingerprint"]["base"]["stores"] == "guarded" == r["fingerprint"]["candidate"]["stores"]
    assert all(not (t / "data" / "loop_state.jsonl").exists() for t in trees)
    assert r["blind_spot"] == ["tests/test_x.py::test_writes_a_live_store"]
    assert r["candidate_outcomes"]["tests/test_x.py::test_writes_its_own_tmp"] == "passed"


def test_twin_with_the_stores_open_the_write_lands(tmp_path):
    """Twin: `guard_stores=False`, and the same write lands on both sides."""
    trees = [_tree(tmp_path / side, _STORE_WRITER) for side in ("b", "c")]
    for t in trees:
        (t / "data").mkdir()
    r = SC.run_compared(*trees, sys.executable, ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                        data_root=str(tmp_path), guard_stores=False)
    assert r["fingerprint"]["base"]["stores"] == "open"
    assert all((t / "data" / "loop_state.jsonl").read_text() == "planted" for t in trees)
    assert r["blind_spot"] == []


def test_with_plugin_inserts_every_plugin_after_pytest():
    argv = SC._with_plugin(["-m", "pytest", "tests/"], [SC.GUARD_PLUGIN, SC.STORE_GUARD_PLUGIN])
    assert argv == ["-m", "pytest", "-p", SC.GUARD_PLUGIN, "-p", SC.STORE_GUARD_PLUGIN, "tests/"]
    assert SC._with_plugin(["-m", "pytest"]) == ["-m", "pytest", "-p", SC.GUARD_PLUGIN]

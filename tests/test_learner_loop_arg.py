"""F19 (charter build order addendum 41, 2026-09-28): the learner measurement
takes a BOUNDED per-loop argument, and its witness names the loop.

Why the argument exists: an on-demand measurement is almost always about the one
loop whose behaviour just changed. Running all four re-files every other loop's
answers and supersedes them by ledger order for no reason.

Why the witness names the loop: a one-loop run that wrote the full run's summary
filename would witness a measurement that did not happen.

The map is the contract and the runner is the implementation, so the test that
matters most here is the one that pins the map's rule against the runner's own
derived bound — if an analyzer is added and the rule is not widened, the new
learner is unreachable from the run room, and nothing else would say so.
"""
from __future__ import annotations

import importlib.util
import os

from adaptive_apex.runtime import command_executor as ce

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _runner_module():
    path = os.path.join(_HERE, "scripts", "run_learner_measurement.py")
    spec = importlib.util.spec_from_file_location("rlm_f19", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_maps_rule_and_the_runners_own_bound_are_the_same_set():
    m = _runner_module()
    rule = ce.COMMAND_MAP["CMD-009"].arg_rules["loop"]
    from_rule = set(rule.split("|"))
    assert from_rule == set(m.loop_names()), (
        "the map offers a different set of loops than the runner accepts; add the "
        "analyzer's name to CMD-009's rule or it cannot be reached from the run room")


def test_the_rule_refuses_anything_outside_the_set():
    r = ce.COMMAND_MAP["CMD-009"]
    for good in ("creation", "fabric", "tester", "allocator", "all"):
        vals, why = ce.resolve_args(r, {"loop": good})
        assert vals == {"loop": good} and why is None
    for bad in ("", "everything", "creation fabric", "../etc", "ALL", "creation;rm"):
        vals, why = ce.resolve_args(r, {"loop": bad})
        assert vals is None and "does not match its rule" in why, bad
    vals, why = ce.resolve_args(r, {})
    assert vals is None and "missing" in why
    vals, why = ce.resolve_args(r, {"loop": "all", "root": "/"})
    assert vals is None and "not declared" in why, "nothing rides along an envelope"


def test_the_witness_names_the_loop_so_one_run_cannot_witness_four():
    r = ce.COMMAND_MAP["CMD-009"]
    assert r.artefact == ("data/health/learner_measurements/"
                          "learners_<today>_<arg:loop>.json")
    one = ce._resolve(r.artefact, ".", "charter", "2026-09-28", {"loop": "creation"})
    every = ce._resolve(r.artefact, ".", "charter", "2026-09-28", {"loop": "all"})
    assert one != every
    assert one.endswith(os.path.join("learners_2026-09-28_creation.json"))
    assert every.endswith(os.path.join("learners_2026-09-28_all.json"))


def test_argv_passes_the_loop_as_one_argv_element():
    r = ce.COMMAND_MAP["CMD-009"]
    assert "--loop" in r.argv and "<arg:loop>" in r.argv
    # a value is one element: never a shell string, never two
    assert r.argv.count("<arg:loop>") == 1
    assert r.argv[r.argv.index("--loop") + 1] == "<arg:loop>"


def test_one_loop_measures_only_that_loop_and_names_what_it_skipped(tmp_path):
    m = _runner_module()
    s = m.measure("2026-09-28", loop="creation", root=_HERE,
                  health_root=str(tmp_path), dry_run=True)
    assert s["loop"] == "creation"
    assert s["measured"] == ["creation"]
    assert set(s["not_measured"]) == {"fabric", "tester", "allocator"}
    assert list(s["groups"]) == ["creation"], "no other analyzer's answers are re-filed"


def test_all_measures_every_analyzer_and_skips_none(tmp_path):
    m = _runner_module()
    s = m.measure("2026-09-28", loop="all", root=_HERE,
                  health_root=str(tmp_path), dry_run=True)
    assert s["not_measured"] == []
    assert set(s["measured"]) == {k for k, _ in m.ANALYZERS}


def test_an_unknown_loop_is_refused_by_the_runner_too(tmp_path):
    m = _runner_module()
    try:
        m.measure("2026-09-28", loop="everything", root=_HERE,
                  health_root=str(tmp_path), dry_run=True)
    except ValueError as exc:
        assert "--loop must be one of" in str(exc)
    else:
        raise AssertionError("the runner accepted a loop outside its own bound")


def test_the_summary_path_carries_the_loop_for_all_too(tmp_path):
    m = _runner_module()
    for loop in m.loop_names():
        p = m.summary_path(str(tmp_path), "2026-09-28", loop)
        assert p.endswith("learners_2026-09-28_" + loop + ".json")

"""CL-244, ruling 1's owed clause (R-CL244-7, sent back 2026-10-20): a release
is adoptable only with each CHANGED module's simulation gate passing.

Plants: a changed module whose gate is RED fails the release; a timeout or a
gate that cannot start fails it; an unchanged module's gate never runs; a
changed module no gate imports is NAMED; a gate that cannot signal is named
and never counted as a pass. Twins: a changed module with a GREEN gate passes;
the harness module changing alone selects nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import release_gates as G  # noqa: E402

GATE_OK = '''import sys, argparse
from adaptive_apex.alpha import beta
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", default=1); ap.parse_args()
    return 0 if True else 1
if __name__ == "__main__":
    sys.exit(main())
'''


def _tree(tmp_path, gates: dict) -> Path:
    root = tmp_path / "rel"
    for mod in ("alpha/beta.py", "alpha/gamma.py", "alpha/__init__.py", "delta.py", "__init__.py",
                "governance/gate_report.py", "governance/__init__.py"):
        f = root / "adaptive_apex" / mod
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("X = 1\n", encoding="utf-8")
    (root / "scripts").mkdir(parents=True)
    for name, src in gates.items():
        (root / "scripts" / name).write_text(src, encoding="utf-8")
    return root


def _runner(verdicts: dict):
    calls = []

    def run(argv, cwd, timeout):
        calls.append(argv)
        rc = verdicts.get(argv[1], 0)
        return {"rc": rc, "seconds": 0.1, "tail": "x"}
    run.calls = calls
    return run


def _gate(root, changed, runner):
    sel = G.select(changed, G.gate_index(root))
    res = G.run_gates(root, sel, python="py", on="2026-10-20", runner=runner)
    return sel, res, G.reading(sel, res)


def test_the_import_forms_a_gate_can_use_are_all_read(tmp_path):
    root = _tree(tmp_path, {})
    src = ("import adaptive_apex.delta\nfrom adaptive_apex.alpha import beta\n"
           "from adaptive_apex.alpha.gamma import X\nimport importlib\n"
           "m = importlib.import_module('adaptive_apex.alpha.gamma')\n"
           "from adaptive_apex.governance import gate_report\n")
    # 2026-10-23 (CL-365): the two package __init__.py files are added - Python
    # RUNS adaptive_apex/alpha/__init__.py and governance/__init__.py for these
    # imports, and the closure that omitted them read a changed __init__ as
    # reached by no gate
    assert G.gate_modules(root, src) == {"adaptive_apex/delta.py", "adaptive_apex/alpha/beta.py",
                                         "adaptive_apex/alpha/gamma.py",
                                         "adaptive_apex/governance/gate_report.py",
                                         "adaptive_apex/alpha/__init__.py",
                                         "adaptive_apex/governance/__init__.py"}


def test_plant_a_changed_module_whose_gate_is_red_fails_the_release(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    run = _runner({"scripts/mc_beta.py": 1})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], run)
    assert r["status"] == "FAIL" and r["failing"] == ["scripts/mc_beta.py"]
    assert res["scripts/mc_beta.py"]["selected_for"] == ["adaptive_apex/alpha/beta.py"]


def test_twin_a_changed_module_whose_gate_is_green_passes(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], _runner({}))
    assert r["status"] == "PASS" and r["green"] == ["scripts/mc_beta.py"]


def test_plant_an_unchanged_modules_gate_never_runs(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK,
                            "mc_gamma.py": GATE_OK.replace("alpha import beta", "alpha import gamma")})
    run = _runner({"scripts/mc_beta.py": 1})          # beta's gate is RED, but beta did not change
    sel, res, r = _gate(root, ["adaptive_apex/alpha/gamma.py"], run)
    assert [c[1] for c in run.calls] == ["scripts/mc_gamma.py"]
    assert r["status"] == "PASS"


def test_plant_a_changed_module_no_gate_imports_is_named_not_passed_silently(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/delta.py"], _runner({}))
    assert r["ungated"] == ["adaptive_apex/delta.py"] and r["selected"] == 0


def test_twin_the_harness_changing_alone_selects_nothing_and_says_so(tmp_path):
    root = _tree(tmp_path, {"mc_h.py": GATE_OK.replace("from adaptive_apex.alpha import beta",
                                                       "from adaptive_apex.governance import gate_report")})
    run = _runner({})
    sel, res, r = _gate(root, ["adaptive_apex/governance/gate_report.py"], run)
    assert run.calls == [] and r["harness_changed"] == ["adaptive_apex/governance/gate_report.py"]
    assert r["ungated"] == []


def test_a_gate_whose_own_file_changed_is_selected(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["scripts/mc_beta.py"], _runner({"scripts/mc_beta.py": 1}))
    assert r["status"] == "FAIL" and res["scripts/mc_beta.py"]["selected_for"][0] == "(the gate itself changed)"


def test_plant_a_timeout_or_a_gate_that_cannot_start_fails_the_release(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    for rc in (None, "error"):
        def run(argv, cwd, timeout, rc=rc):
            return {"rc": rc, "seconds": 1, "tail": "t"}
        sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], run)
        assert r["status"] == "FAIL", rc


def test_plant_a_gate_that_cannot_signal_is_named_and_never_a_pass(tmp_path):
    always_zero = GATE_OK.replace("return 0 if True else 1", "return 0")
    no_exit = GATE_OK.replace("sys.exit(main())", "main()")
    root = _tree(tmp_path, {"mc_zero.py": always_zero, "mc_noexit.py": no_exit})
    run = _runner({})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], run)
    assert run.calls == [] and r["no_signal"] == ["scripts/mc_noexit.py", "scripts/mc_zero.py"]
    # 2026-10-23 (CL-365, R-SP-5 criterion 3 ruled in addendum 853): was
    # `r["status"] == "PASS"` - the vacuous pass CL-365 names: two gates
    # selected, neither able to signal, nothing checked the change
    assert r["green"] == [] and r["status"] == "UNGATED"


def test_date_arguments_are_supplied_and_other_required_ones_are_named(tmp_path):
    dated = GATE_OK.replace('ap.add_argument("--seed", default=1)',
                            'ap.add_argument("--run-on", required=True)')
    parted = GATE_OK.replace('ap.add_argument("--seed", default=1)',
                             'ap.add_argument("--part", required=True)')
    root = _tree(tmp_path, {"mc_dated.py": dated, "mc_parted.py": parted})
    run = _runner({})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], run)
    assert run.calls == [["py", "scripts/mc_dated.py", "--run-on", "2026-10-20"]]
    assert r["needs_args"] == ["scripts/mc_parted.py"]


def test_the_first_release_has_no_base_and_reads_none(tmp_path):
    out = G.gate_release(tmp_path, tmp_path, base_commit=None, head_commit="abc", python="py", on="2026-10-20")
    assert out["status"] == "NONE"


def test_the_build_gate_fails_on_a_red_mc_gate_and_unruns_without_them(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_tool", HERE / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    monkeypatch.setattr(rt, "run_suite", lambda root, python: {"failed_names": [], "exit": 0})
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "abc"})
    from adaptive_apex.governance import release_gates as RG
    monkeypatch.setattr(RG, "gate_release", lambda *a, **k: {"status": "FAIL", "failing": ["scripts/mc_x.py"]})
    assert rt.gate(tmp_path, tmp_path, python="py", run_tests=True)["status"] == "FAIL"
    monkeypatch.setattr(RG, "gate_release", lambda *a, **k: {"status": "PASS"})
    assert rt.gate(tmp_path, tmp_path, python="py", run_tests=True)["status"] == "PASS"
    assert rt.gate(tmp_path, tmp_path, python="py", run_tests=True, run_mc=False)["status"] == "UNRUN"


def test_plant_a_module_the_gate_reaches_only_through_another_still_selects_it(tmp_path):
    """Safe selection follows every dependency: the gate imports beta, beta
    imports delta; delta changing must run the gate."""
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    (root / "adaptive_apex" / "alpha" / "beta.py").write_text("from adaptive_apex import delta\n", encoding="utf-8")
    run = _runner({"scripts/mc_beta.py": 1})
    sel, res, r = _gate(root, ["adaptive_apex/delta.py"], run)
    assert r["status"] == "FAIL" and r["ungated"] == []


def test_plant_the_gates_never_run_inside_the_candidate_whose_artifacts_are_live(tmp_path, monkeypatch):
    """Inside a release `artifacts/` is a junction onto the live tree and many
    gates rewrite their record in place: the gates must run in the hermetic
    copy, never in the candidate."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_tool2", HERE / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    monkeypatch.setattr(rt, "run_suite", lambda root, python: {"failed_names": [], "exit": 0})
    # CL-370 (2026-10-23): with a previous release the suite runs through the
    # one-run comparison; stubbed like `run_suite`, this test is about where
    # the GATES run, not the suite
    monkeypatch.setattr(rt, "_compared_suite", lambda live, root, base, python, on: {
        "status": "PASS", "regressions": [], "collected": {"base": 0, "candidate": 0},
        "runs": {"candidate": {"exit": 0}}, "candidate_outcomes": {}})
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {"current": "r-old"})
    # F118 / CL-425's suite half (2026-10-28): the suite's twin is proven the
    # release's bytes by manifest digest; the stub stamp records the digest of
    # the (empty) twin so the twin reads proven and this test stays about GATES
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "old" if "r-old" in str(p) else "new",
                                                   "manifest_digest": rt.R.manifest_digest({})})
    herm = tmp_path / "hermetic"
    asked = {}
    monkeypatch.setattr(rt, "_hermetic_release", lambda commit, on, with_artifacts=False:
                        asked.update(commit=commit, with_artifacts=with_artifacts) or herm)
    from adaptive_apex.governance import release_gates as RG
    seen = {}
    monkeypatch.setattr(RG, "gate_release", lambda live, where, **k: seen.update(where=where, **k) or {"status": "PASS"})
    cand = tmp_path / "candidate"
    g = rt.gate(tmp_path, cand, python="py", run_tests=True)
    assert seen["where"] == herm and seen["where"] != cand
    assert asked == {"commit": "new", "with_artifacts": True}
    assert seen["base_commit"] == "old" and seen["head_commit"] == "new" and g["status"] == "PASS"


def test_plant_a_gate_whose_child_holds_its_output_times_out_and_leaves_no_survivor(tmp_path):
    """Measured 2026-10-20: a gate whose child kept its output pipe hung
    subprocess.run(timeout=...) for three days. The runner writes output to a
    file and kills the whole tree at the timeout."""
    import time as _t
    import subprocess as sp
    pidfile = tmp_path / "child.pid"
    gate = tmp_path / "mc_hang.py"
    gate.write_text(
        "import subprocess, sys, time\n"
        "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
        f"open(r'{pidfile}', 'w').write(str(c.pid))\n"
        "print('started', flush=True)\n"
        "time.sleep(120)\n", encoding="utf-8")
    t0 = _t.monotonic()
    r = G._default_runner([sys.executable, str(gate)], str(tmp_path), 3)
    took = _t.monotonic() - t0
    assert G.read_run(r) == G.TIMEOUT and took < 45, (r, took)
    assert "started" in r["tail"]
    child = int(pidfile.read_text())
    _t.sleep(1)
    if sys.platform == "win32":
        alive = str(child) in sp.run(["tasklist", "/FI", f"PID eq {child}"], capture_output=True, text=True).stdout
    else:
        import os
        try:
            os.kill(child, 0)
            alive = True
        except OSError:
            alive = False
    assert not alive, f"the gate's child {child} survived the timeout"


def test_twin_a_quick_gate_returns_its_own_exit_code_and_output(tmp_path):
    gate = tmp_path / "mc_quick.py"
    gate.write_text("import sys\nprint('VERDICT RED')\nsys.exit(1)\n", encoding="utf-8")
    r = G._default_runner([sys.executable, str(gate)], str(tmp_path), 60)
    assert r["rc"] == 1 and G.read_run(r) == G.RED and "VERDICT RED" in r["tail"]


def test_plant_a_date_flag_named_only_in_a_childs_argv_is_not_passed_to_the_gate(tmp_path):
    """Measured 2026-10-20 on the first real release: two gates name
    "--run-on" while building a CHILD's argv; passing it to the gate itself
    read RED on an argparse error, which is not the gate's verdict."""
    child_only = GATE_OK.replace('ap.parse_args()',
                                 'ap.parse_args(); tail = ["--run-on", "2026-10-13"]')
    root = _tree(tmp_path, {"mc_child.py": child_only})
    run = _runner({})
    _gate(root, ["adaptive_apex/alpha/beta.py"], run)
    assert run.calls == [["py", "scripts/mc_child.py"]]


# ---------------------------------------------------------------- CL-365 / CL-366
# (F22, 2026-10-23). The reading counted FAILURES, never completions: a
# selection with no results read PASS (CL-366), and a change no gate reaches
# read PASS with nothing named (CL-365). Each plant below read PASS on the
# pre-fold code; each twin is the same world with the one difference removed.

def test_plant_cl366_selected_gates_with_no_result_read_incomplete_and_are_named(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK, "mc_beta2.py": GATE_OK})
    sel = G.select(["adaptive_apex/alpha/beta.py"], G.gate_index(root))
    assert len(sel["gates"]) == 2
    r = G.reading(sel, {})
    assert r["status"] == "INCOMPLETE" and r["missing"] == ["scripts/mc_beta.py", "scripts/mc_beta2.py"]
    one = G.reading(sel, {"scripts/mc_beta.py": {"verdict": "GREEN"}})
    assert one["status"] == "INCOMPLETE" and one["missing"] == ["scripts/mc_beta2.py"]


def test_twin_cl366_every_selected_gate_green_passes(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK, "mc_beta2.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py"], _runner({}))
    assert r["status"] == "PASS" and r["missing"] == [] and len(r["green"]) == 2


def test_plant_cl366_an_unknown_verdict_is_not_a_result(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel = G.select(["adaptive_apex/alpha/beta.py"], G.gate_index(root))
    r = G.reading(sel, {"scripts/mc_beta.py": {"verdict": "OK"}})
    assert r["status"] == "INCOMPLETE" and r["missing"] == ["scripts/mc_beta.py"]


def test_a_result_for_a_gate_the_selection_did_not_plan_is_named_never_counted(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel = G.select(["adaptive_apex/delta.py"], G.gate_index(root))
    r = G.reading(sel, {"scripts/mc_beta.py": {"verdict": "GREEN"}})
    assert r["status"] == "UNGATED" and r["unplanned"] == ["scripts/mc_beta.py"] and r["green"] == []


def test_plant_cl365_a_change_no_gate_reaches_reads_ungated_not_pass(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/delta.py"], _runner({}))
    assert r["status"] == "UNGATED" and r["ungated"] == ["adaptive_apex/delta.py"]


def test_plant_cl365_a_changed_package_init_is_named_when_no_gate_reaches_it(tmp_path):
    """The row's own case: contracts/__init__.py changed, gates [] and
    ungated [] - the __init__ was dropped from the list."""
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    (root / "adaptive_apex" / "contracts").mkdir()
    (root / "adaptive_apex" / "contracts" / "__init__.py").write_text("X = 1\n", encoding="utf-8")
    sel, res, r = _gate(root, ["adaptive_apex/contracts/__init__.py"], _runner({}))
    assert r["status"] == "UNGATED" and r["ungated"] == ["adaptive_apex/contracts/__init__.py"]


def test_twin_cl365_a_changed_package_init_a_gate_runs_is_gated(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/__init__.py"], _runner({}))
    assert r["status"] == "PASS" and r["ungated"] == [] and r["green"] == ["scripts/mc_beta.py"]


def test_cl365_changed_loop_code_under_scripts_is_counted_and_named(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    (root / "scripts" / "loop_x.py").write_text("from adaptive_apex import delta\n", encoding="utf-8")
    sel, res, r = _gate(root, ["scripts/loop_x.py"], _runner({}))
    assert r["status"] == "UNGATED" and r["ungated"] == ["scripts/loop_x.py"]
    # a gate that imports it by its top-level name reaches it
    reaching = GATE_OK.replace("from adaptive_apex.alpha import beta", "import loop_x")
    (root / "scripts" / "mc_loop.py").write_text(reaching, encoding="utf-8")
    sel, res, r = _gate(root, ["scripts/loop_x.py"], _runner({}))
    assert r["status"] == "PASS" and r["green"] == ["scripts/mc_loop.py"] and r["ungated"] == []


def test_partial_coverage_passes_with_the_uncovered_change_named(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    sel, res, r = _gate(root, ["adaptive_apex/alpha/beta.py", "adaptive_apex/delta.py"], _runner({}))
    assert r["status"] == "PASS" and r["ungated"] == ["adaptive_apex/delta.py"]
    assert r["coverage"] == {"gated": 1, "ungated": 1}


def test_nothing_owed_a_gate_reads_none_not_pass(tmp_path):
    root = _tree(tmp_path, {"mc_beta.py": GATE_OK})
    for changed in (["README.md"], ["config/system.yaml"], ["adaptive_apex/governance/gate_report.py"]):
        sel, res, r = _gate(root, changed, _runner({}))
        assert r["status"] == "NONE", changed


def test_the_build_gate_carries_ungated_and_incomplete_up_and_adopt_needs_interim(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_tool3", HERE / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    monkeypatch.setattr(rt, "run_suite", lambda root, python: {"failed_names": [], "exit": 0})
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "abc"})
    from adaptive_apex.governance import release_gates as RG
    for word in ("UNGATED", "INCOMPLETE"):
        monkeypatch.setattr(RG, "gate_release", lambda *a, word=word, **k: {"status": word})
        assert rt.gate(tmp_path, tmp_path, python="py", run_tests=True)["status"] == word
    monkeypatch.setattr(RG, "gate_release", lambda *a, **k: {"status": "NONE"})
    assert rt.gate(tmp_path, tmp_path, python="py", run_tests=True)["status"] == "PASS"


def test_plant_a_gate_exiting_the_harness_code_reads_error_and_any_other_failure_still_red(tmp_path):
    """F118 / CL-449: only `HARNESS_ERROR_RC` reads ERROR; a crash (exit 1)
    and every other non-zero code keep reading RED."""
    for code, want in ((G.HARNESS_ERROR_RC, G.ERROR), (1, G.RED), (2, G.RED), (128, G.RED)):
        gate = tmp_path / f"mc_exit_{code}.py"
        gate.write_text(f"import sys\nprint('cause here')\nsys.exit({code})\n", encoding="utf-8")
        r = G._default_runner([sys.executable, str(gate)], str(tmp_path), 60)
        assert r["rc"] == code and G.read_run(r) == want and "cause here" in r["tail"], (code, r)
    assert G.ERROR in G.FAILING

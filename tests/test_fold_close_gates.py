"""F118 / CL-421 (RULED by Hussain, ledger addendum 937): the fold's close
reruns the gates its changed paths select, at the fold's head and at its base.

RED on both sides is NAMED with the fault that owns it and never blocks; RED at
the head and GREEN at the base blocks the close as the fold's own regression.
G runs at `--close` only, and reads None ("not run", never a pass) elsewhere.
`research/R-CL421-fold-close-gates.md` carries the design; D1-D4 and P1-P3
below are its refutation thresholds and plants. Every git process goes through
`git_env` (CL-358).
"""
from __future__ import annotations

import subprocess
from types import SimpleNamespace

from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG

G1, G2, G3 = "scripts/mc_one.py", "scripts/mc_two.py", "scripts/mc_three.py"
ROWS = {"CL-990": "| **CL-990** | `scripts/mc_two.py` reads a live store | ... |"}
A = SimpleNamespace(session="s1", handed_on="2026-10-28")


def _v(verdict, why=""):
    return {"verdict": verdict, "why": why}


def _check(head, base, selected=(G1, G2)):
    rng = {"commits": ["c2", "c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}
    index = {g: {"adaptive_apex/x.py"} for g in selected}
    return HC.check_gates(A, range_f=lambda s, d: rng, index_f=lambda: index,
                          gates_f=lambda r, s, d: (head, base), rows_f=lambda: ROWS, on="2026-10-28")


def test_d1_gates_green_on_both_sides_pass():
    ok, why, d = _check({G1: _v(RG.GREEN), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert ok and d["green"] == [G1, G2] and not d["blocks"] and not d["named"], why


def test_d2_red_at_base_and_head_is_named_with_its_fault_and_never_blocks():
    ok, why, d = _check({G1: _v(RG.GREEN), G2: _v(RG.RED)}, {G1: _v(RG.GREEN), G2: _v(RG.RED)})
    assert ok and d["named"] == [f"{G2} (RED at base and head; CL-990)"], why


def test_d2_a_red_no_fault_row_names_is_said_so():
    ok, why, d = _check({G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.TIMEOUT), G2: _v(RG.GREEN)})
    assert ok and "NO fault row names it" in d["named"][0]


def test_d3_red_at_head_and_green_at_base_blocks_as_the_folds_own_regression():
    ok, why, d = _check({G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert not ok and d["blocks"] == [f"{G1}: RED at the fold's head, GREEN at its base"]
    assert "FOLD'S OWN regression" in why


def test_a_gate_new_in_the_fold_is_read_at_head_alone():
    absent = _v(RG.ERROR, "selected but absent from the release")
    ok, _, d = _check({G1: _v(RG.GREEN), G3: _v(RG.RED)}, {G1: _v(RG.GREEN), G3: absent},
                      selected=(G1, G3))
    assert not ok and d["blocks"] == [f"{G3}: RED at the fold's head, new in the fold at its base"]
    ok2, _, _ = _check({G1: _v(RG.GREEN), G3: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G3: absent},
                       selected=(G1, G3))
    assert ok2


def test_plant_p2_reading_one_side_twice_is_caught():
    """P2: an implementation that read the base side for both would pass a fold
    whose head broke a gate; the reading takes the two sides apart."""
    head, base = {G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)}
    assert _check(base, base)[0] and not _check(head, base)[0]


def test_plant_p3_a_selected_gate_missing_from_the_head_run_blocks():
    ok, _, d = _check({G1: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert not ok and d["blocks"] == [f"{G2}: no result at the fold's head"]


def test_no_fold_commit_reads_false_and_no_selected_gate_reads_nothing_to_rerun():
    empty = {"commits": [], "changed": [], "base": None, "head": "h"}
    ok, why, _ = HC.check_gates(A, range_f=lambda s, d: empty, index_f=lambda: {},
                                gates_f=lambda *a: ({}, {}), rows_f=lambda: {})
    assert not ok and "no commit" in why
    rng = {"commits": ["c1"], "changed": ["README.md"], "base": "b", "head": "h"}
    ok, why, _ = HC.check_gates(A, range_f=lambda s, d: rng, index_f=lambda: {G1: {"adaptive_apex/x.py"}},
                                gates_f=lambda *a: ({}, {}), rows_f=lambda: {})
    assert ok and "nothing to rerun" in why


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env=git_env.scratch_env(cwd), check=True).stdout


def test_the_folds_commits_are_read_by_the_commit_routes_session_trailer(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    for i, (who, path) in enumerate([("other", "a.py"), ("s1", "b.py"), ("other", "c.py"),
                                     ("s1", "d.py")]):
        (repo / path).write_text(f"{i}\n", encoding="utf-8")
        _git(repo, "add", path)
        _git(repo, "commit", "-q", "-m", f"c{i}\n\nCommit-Session: {who}")
    first = _git(repo, "rev-list", "--max-parents=0", "HEAD").strip()
    rng = HC.fold_range("s1", "2000-01-01", repo)
    assert rng["changed"] == ["b.py", "d.py"] and len(rng["commits"]) == 2
    assert rng["base"] == first, "the base is the first parent of the fold's OLDEST commit"


def test_d4_verify_never_runs_the_gates_unless_asked(tmp_path, monkeypatch):
    """The nightly and `--closed` call verify for every cluster: G reads None
    there and is not counted missing; `run_gates` is the --close flag's."""
    called = []
    monkeypatch.setattr(HC, "check_gates", lambda *a, **k: called.append(1) or (False, "x", {}))
    from adaptive_apex.governance import assignments as AS
    key = "F118-X"
    AS.hand(key, "s1", by="a", on="2026-10-28", rows=[], root=tmp_path)
    clusters = {key: SimpleNamespace(key=key, rows=(), files=("adaptive_apex/x.py",))}
    kw = dict(state=AS.load(tmp_path), clusters=clusters, open_rows=set(), ledger="",
              handoff_rows=[], known_cl=lambda i: False, is_commit_f=lambda t: False,
              is_ancestor_f=lambda t: False, head="h", run_tests=False)
    v = HC.verify(key, **kw)
    assert not called and "G" not in v["checks"] and set(v["checks"]) == set(HC.CHECKS)
    assert not any(m.startswith("G:") for m in v["missing"])
    assert "G" not in HC.CHECKS and HC.CLOSE_CHECKS == HC.CHECKS + ("G",)
    import inspect
    assert inspect.signature(HC.verify).parameters["run_gates"].default is False
    # F140 / CL-592 (e), 2026-11-09: every other check fails in this world, and fail-fast skips G then
    # (`tests/test_cl591_cl592_close_cost.py` pins that); this half pins only that asking runs G
    monkeypatch.setattr(HC, "FAIL_FAST", False)
    v = HC.verify(key, run_gates=True, **kw)
    assert called and v["checks"]["G"] == (False, "x") and "G: x" in v["missing"]
    assert list(v["checks"]) == list(HC.CLOSE_CHECKS)


# ---- CL-444 (RULED by Hussain, "yes", option (A), ledger addendum 979)
def _accept(head, base, accepted):
    rng = {"commits": ["c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}
    return HC.check_gates(A, range_f=lambda s, d: rng, index_f=lambda: {G1: {"adaptive_apex/x.py"}},
                          gates_f=lambda r, s, d: (head, base), rows_f=lambda: {},
                          accepted_f=lambda: accepted, on="2026-10-28")


def test_plant_a_red_under_a_ratified_ruling_is_named_by_its_id_and_does_not_block():
    ok, why, d = _accept({G1: _v(RG.RED)}, {G1: _v(RG.GREEN)}, {G1: ("R-ZZ-1", 962)})
    assert ok and d["accepted"] == [f"{G1} (RED at the fold's head; accepted under R-ZZ-1, addendum 962)"]
    assert not d["blocks"] and "R-ZZ-1" in why


def test_plant_a_red_under_a_provisional_still_blocks():
    """The entry names an id the committed ledger does not record RULED or
    RATIFIED by Hussain (a self-resolved provisional): read as no entry."""
    ok, why, d = _accept({G1: _v(RG.RED)}, {G1: _v(RG.GREEN)}, {G1: ("R-ZZ-2", None)})
    assert not ok and d["blocks"] == [f"{G1}: RED at the fold's head, GREEN at its base"]
    assert d["unresolved_accepted"] and "NOT accepted" in why and not d["accepted"]


def test_plant_a_red_with_no_ruling_still_blocks():
    ok, _, d = _accept({G1: _v(RG.RED)}, {G1: _v(RG.GREEN)}, {})
    assert not ok and not d["accepted"] and not d["unresolved_accepted"]


def test_an_accepted_gate_green_again_is_named_stale():
    ok, why, d = _accept({G1: _v(RG.GREEN)}, {G1: _v(RG.GREEN)}, {G1: ("R-ZZ-1", 962)})
    assert ok and d["green"] == [G1] and "to be removed" in d["stale_accepted"][0] and "STALE" in why


def test_the_resolver_admits_a_ratified_id_and_refuses_a_provisional_and_an_absent_one():
    ledger = ("## Addendum 901 — R-ZZ-1 RATIFIED by Hussain: a plant (session s; 2026-10-28)\n\n"
              "**His ruling, verbatim:** *\"yes\"*.\n\n"
              "RULINGS: R-ZZ-1 RATIFIED by Hussain, *\"yes\"* (the plant's gate stands RED); "
              "none self-resolved.\nFILES: MILESTONE_LEDGER.md (this addendum).\n\n"
              "## Addendum 902 — R-ZZ-2 self-resolved (session s; 2026-10-28)\n\n"
              "RULINGS: none by Hussain; R-ZZ-2 self-resolved, IN FORCE, AWAITING PRESENTATION.\n"
              "FILES: MILESTONE_LEDGER.md (this addendum).\n")
    got = HC.accepted_reds(ledger, {G1: ("R-ZZ-1", "2026-10-28"), G2: ("R-ZZ-2", "2026-10-28"),
                                    G3: ("R-ZZ-3", "2026-10-28")})
    assert got == {G1: ("R-ZZ-1", 901), G2: ("R-ZZ-2", None), G3: ("R-ZZ-3", None)}


def test_every_declared_entry_resolves_on_the_committed_ledger():
    """The declared list's own guard: an entry only with a ruling id the
    ledger this commit carries records RULED or RATIFIED by Hussain."""
    from pathlib import Path
    text = (Path(HC.__file__).resolve().parents[2] / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    got = HC.accepted_reds(text)
    assert got and all(add is not None for _, add in got.values()), got
    for g, (rid, on) in HC.ACCEPTED_REDS.items():
        assert g.startswith("scripts/mc_") and rid and len(on) == 10


def test_f75s_gate_is_accepted_only_under_its_ratification():
    """~~not accepted under its provisional~~ (dated 2026-10-29, session
    prod-07: R-CL245-1 RATIFIED by Hussain, "yes", ledger addendum 981, so the
    entry is listed; the pin now holds that it resolves to that addendum)."""
    import pathlib
    assert HC.ACCEPTED_REDS["scripts/mc_cl245_weekly_cadence.py"][0] == "R-CL245-1"
    ledger = (pathlib.Path(__file__).resolve().parents[1] / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    got = HC.accepted_reds(ledger, {"scripts/mc_cl245_weekly_cadence.py": ("R-CL245-1", "2026-10-29")})
    assert got["scripts/mc_cl245_weekly_cadence.py"] == ("R-CL245-1", 981)


def test_plant_a_timeout_under_an_accepted_entry_still_blocks():
    """The ruling accepts a RED on a stated criterion; a TIMEOUT or an ERROR
    says nothing of which criterion failed, so it is read as if no entry."""
    for verdict in (RG.TIMEOUT, RG.ERROR):
        ok, _, d = _accept({G1: _v(verdict)}, {G1: _v(RG.GREEN)}, {G1: ("R-ZZ-1", 962)})
        assert not ok and not d["accepted"], verdict
        assert d["blocks"] == [f"{G1}: {verdict} at the fold's head, GREEN at its base"]


def test_plant_a_timeout_line_names_the_limit_it_ran_out_and_the_runs_are_kept():
    """F118 / CL-450: a TIMEOUT that ran out its declared budget and one that
    ran out the default are told apart on the close's own line, and every
    selected gate's run survives in the detail."""
    run = lambda v, budget, s, rc: {"verdict": v, "budget_s": budget, "seconds": s, "rc": rc,
                                    "tail": "x" * 2000 + "TIMEOUT;"}
    head = {G1: run(RG.TIMEOUT, 8670, 8670.6, None), G2: run(RG.GREEN, 900, 3.0, 0)}
    base = {G1: run(RG.GREEN, 8670, 4100.0, 0), G2: run(RG.GREEN, 900, 2.9, 0)}
    ok, why, d = _check(head, base)
    assert not ok
    assert "[head: budget 8670 s, ran 8670.6 s, rc None; base: budget 8670 s, ran 4100.0 s, rc 0]" in why, why
    assert set(d["runs"]) == {G1, G2}
    assert d["runs"][G1]["head"]["budget_s"] == 8670 and d["runs"][G2]["base"]["rc"] == 0
    assert d["runs"][G1]["head"]["tail"].endswith("TIMEOUT;")
    assert len(d["runs"][G1]["head"]["tail"]) == HC.RUN_TAIL_CHARS


def test_twin_a_run_without_a_budget_leaves_the_line_as_it_was():
    """The note is read from the run's own dict: a result that carries no
    budget (an ERROR for an absent gate, a stub) adds nothing to the line."""
    ok, why, d = _check({G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert not ok and "[head:" not in why and "budget" not in why, why
    assert d["runs"][G1]["head"] == {"verdict": RG.RED, "why": ""}


# ---- F118 / CL-441 (2026-10-29, session prod-07): who turned a gate failing
def test_plant_a_peer_regression_in_the_window_is_named_not_blocked():
    """At 77ae5af5 the window's base read GREEN where a PEER's commit made the
    gate RED, so the close blocked as the fold's own regression. Attributed,
    no fold commit turns it failing: named under `peer`, the close passes."""
    head, base = {G1: _v(RG.RED)}, {G1: _v(RG.GREEN)}
    att = {G1: {"verdict": HC.NOT_FOLD, "pairs": [
        {"commit": "c1aaaaaaaa", "parent": "p", "at_parent": RG.GREEN, "at_commit": RG.GREEN}]}}
    rng = {"commits": ["c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}
    ok, why, d = HC.check_gates(A, range_f=lambda s, dd: rng, index_f=lambda: {G1: {"adaptive_apex/x.py"}},
                                gates_f=lambda r, s, dd: (head, base), rows_f=lambda: {},
                                accepted_f=lambda: {}, attr_f=lambda r, gs, dd: att, on="2026-10-29")
    assert ok and not d["blocks"] and d["peer"][0].startswith(G1), why
    assert "c1aaaaaa GREEN->GREEN" in d["peer"][0] and "NOT the fold's" in why


def test_twin_a_fold_commit_turning_the_gate_red_still_blocks_and_says_which():
    head, base = {G1: _v(RG.RED)}, {G1: _v(RG.GREEN)}
    att = {G1: {"verdict": HC.FOLD, "pairs": [
        {"commit": "c1bbbbbbbb", "parent": "p", "at_parent": RG.GREEN, "at_commit": RG.RED}]}}
    rng = {"commits": ["c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}
    seen = []
    ok, why, d = HC.check_gates(A, range_f=lambda s, dd: rng, index_f=lambda: {G1: {"adaptive_apex/x.py"}},
                                gates_f=lambda r, s, dd: (head, base), rows_f=lambda: {},
                                accepted_f=lambda: {}, attr_f=lambda r, gs, dd: seen.append(gs) or att,
                                on="2026-10-29")
    assert not ok and d["blocks"][0].startswith(G1) and "FOLD: c1bbbbbb GREEN->RED" in d["blocks"][0]
    assert seen == [[G1]], "only the window's BAD gates are attributed"


def test_d5_attribution_reads_fold_not_fold_and_unattributed():
    P = lambda a, b: {"commit": "c", "parent": "p", "at_parent": a, "at_commit": b}  # noqa: E731
    assert HC.attribution_of([P(RG.GREEN, RG.RED)]) == HC.FOLD
    assert HC.attribution_of([P(RG.GREEN, RG.GREEN), P(RG.GREEN, RG.TIMEOUT)]) == HC.FOLD
    assert HC.attribution_of([P(RG.GREEN, RG.GREEN), P(RG.RED, RG.RED)]) == HC.NOT_FOLD
    assert HC.attribution_of([P(RG.TIMEOUT, RG.RED)]) == HC.UNATTRIBUTED, "a parent that timed out says nothing"
    assert HC.attribution_of([P(RG.GREEN, RG.GREEN), P(RG.ERROR, RG.GREEN)]) == HC.UNATTRIBUTED
    assert HC.attribution_of([]) == HC.UNATTRIBUTED


def test_d6_each_gate_is_rerun_only_on_the_fold_commits_that_select_it(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / "adaptive_apex").mkdir()
    for who, path in [("other", "adaptive_apex/x.py"), ("s1", "adaptive_apex/x.py"),
                      ("other", "adaptive_apex/y.py"), ("s1", "adaptive_apex/y.py")]:
        with open(repo / path, "a", encoding="utf-8") as fh:
            fh.write(f"# {who}\n")
        _git(repo, "add", path)
        _git(repo, "commit", "-q", "-m", f"c\n\nCommit-Session: {who}")
    rng = HC.fold_range("s1", "2000-01-01", repo)
    index = {G1: {"adaptive_apex/x.py"}, G2: {"adaptive_apex/y.py"}}
    ran = []

    def run_f(commit, gs):
        ran.append((commit, tuple(gs)))
        # G2 is RED from the peer's y.py commit onward: on the fold's commit AND its parent
        return {g: _v(RG.RED if (g == G2) else RG.GREEN) for g in gs}
    got = HC.attribute_fold_gates(rng, [G1, G2], "2026-10-29", repo, index=index, run_f=run_f)
    assert [gs for _c, gs in ran] == [(G1,), (G1,), (G2,), (G2,)], ran
    assert got[G1]["verdict"] == HC.NOT_FOLD and got[G2]["verdict"] == HC.NOT_FOLD
    assert [p["commit"] for p in got[G2]["pairs"]] == [rng["commits"][0]]

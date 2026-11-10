"""F140 / CL-599: a finished close reaches someone, each red carries its cause, a close reads its pinned commit,
and a new session learns the route from the system. Every store is a temporary one; nothing reads the live
estate, and no git command runs against the live repository."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.alerts import rules as R
from adaptive_apex.alerts import wording as W
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import red_cause as RC
from adaptive_apex.governance import git_env
from tools import close_queue as TCQ

NODE = "tests/test_register_schema_conformance.py::test_every_row_built_today_is_one_line"
BOARD = {"adaptive-apex-oneclick-prod-53": "F142-RULE-BREADTH", "adaptive-apex-oneclick-prod-8a": "F10-LOOP-COST-INPUT"}


def cluster_of(session, t):
    return BOARD.get(session)


def world(red_from_vault_sha):
    """A probe whose node reads red exactly when the vault state is at or past `red_from_vault_sha` (a register row
    turned it red, as on 2026-11-09)."""
    order = ["v0", "v1", "v2", "v3"]

    def probe(node, code, vsha):
        return order.index(vsha) >= order.index(red_from_vault_sha)
    return probe


def timeline(row_author):
    code = [RC.Event("code", "c1", 100, "adaptive-apex-oneclick-prod-8a"),
            RC.Event("code", "c2", 300, "adaptive-apex-oneclick-prod-8a")]
    vault = [RC.Event("vault", "v1", 150, "adaptive-apex-oneclick-prod-8a"),
             RC.Event("vault", "v2", 200, row_author),
             RC.Event("vault", "v3", 400, "adaptive-apex-oneclick-prod-8a")]
    return code, vault


# ------------------------------------------------------------------ the search
def test_the_bisection_finds_the_first_red_state_and_confirms_it():
    reds = [False, False, False, True, True, True]
    r = RC.find_turn(5, lambda i: reds[i])
    assert r["turn"] == 3 and r["probes"][-2:] == ["2:green", "3:red"]


def test_a_red_that_is_green_on_a_clean_probe_at_the_head_reads_ENV():
    r = RC.find_turn(5, lambda i: False)
    assert r["label"] == RC.ENV and r["probes"] == ["5:green"]


def test_a_red_already_red_at_the_start_reads_UNKNOWN_and_is_never_a_peer():
    r = RC.find_turn(5, lambda i: True)
    assert r["label"] == RC.UNKNOWN and "already red" in r["why"]


def test_a_turn_that_does_not_reproduce_on_the_confirming_rerun_reads_UNKNOWN():
    seen = {}

    def flaky(i):                          # state 3 reads red the first time only
        seen[i] = seen.get(i, 0) + 1
        return i >= 4 or (i == 3 and seen[i] == 1)
    r = RC.find_turn(5, flaky)
    assert r["label"] == RC.UNKNOWN and "did not reproduce" in r["why"]


def test_a_window_over_the_probe_budget_reads_UNKNOWN_without_bisecting():
    calls = []
    r = RC.find_turn(100_000, lambda i: calls.append(i) or True, max_probes=RC.MAX_PROBES)
    assert r["label"] == RC.UNKNOWN and "budget" in r["why"] and calls == [100_000]


def test_a_probe_that_cannot_run_reads_UNKNOWN_with_where():
    r = RC.find_turn(4, lambda i: None if i == 0 else True)
    assert r["label"] == RC.UNKNOWN and "start" in r["why"]


# ------------------------------------------------------------------ the plants (2026-11-09 record)
def test_plant_F142_its_own_register_row_reads_OWN():
    code, vault = timeline("adaptive-apex-oneclick-prod-53")
    c = RC.locate_test_red(NODE, closer="adaptive-apex-oneclick-prod-53", before=("c0", "v0"),
                           events=RC.merge_timeline(code, vault), probe=world("v2"), cluster_of=cluster_of)
    assert (c.label, c.commit, c.repo) == (RC.OWN, "v2", "vault")


def test_plant_F10_the_same_red_reads_PEER_naming_the_commit_session_and_cluster():
    code, vault = timeline("adaptive-apex-oneclick-prod-53")
    c = RC.locate_test_red(NODE, closer="adaptive-apex-oneclick-prod-8a", before=("c0", "v0"),
                           events=RC.merge_timeline(code, vault), probe=world("v2"), cluster_of=cluster_of)
    assert (c.label, c.commit, c.session, c.cluster) == (RC.PEER, "v2", "adaptive-apex-oneclick-prod-53",
                                                         "F142-RULE-BREADTH")


def test_plant_F102_gates_red_at_base_and_head_read_UNKNOWN():
    detail = {"named": ["scripts/mc_cl307_ruling_record.py (RED at base and head; CL-510) [head: ...]",
                        "scripts/mc_f04_shape_map.py (RED at base and head; CL-579) [head: ...]"]}
    cs = RC.gate_causes(detail, closer="adaptive-apex-oneclick-prod-2f", commits=[], selects=lambda p, g: True,
                        cluster_of=cluster_of)
    assert [(c.red, c.label) for c in cs] == [("scripts/mc_cl307_ruling_record.py", RC.UNKNOWN),
                                              ("scripts/mc_f04_shape_map.py", RC.UNKNOWN)]


def test_twin_a_code_only_timeline_cannot_see_a_vault_turn():
    """Why the timeline merges the vault: the same red over code commits alone never moves the vault state, so the
    clean probe at the head is green and the red reads ENV, naming no one."""
    code, _vault = timeline("adaptive-apex-oneclick-prod-53")
    c = RC.locate_test_red(NODE, closer="adaptive-apex-oneclick-prod-8a", before=("c0", "v0"),
                           events=RC.merge_timeline(code, []), probe=world("v2"), cluster_of=cluster_of)
    assert c.label == RC.ENV and c.commit is None


def test_a_turning_commit_without_a_session_trailer_reads_UNKNOWN():
    code, vault = timeline(None)
    c = RC.locate_test_red(NODE, closer="x", before=("c0", "v0"), events=RC.merge_timeline(code, vault),
                           probe=world("v2"), cluster_of=cluster_of)
    assert c.label == RC.UNKNOWN and "names no Commit-Session" in c.evidence


def test_gate_causes_read_own_peer_env_and_mixed():
    commits = [{"sha": "a" * 40, "session": "S-P", "t": 1, "paths": ["x.py"]},
               {"sha": "b" * 40, "session": "S-Q", "t": 2, "paths": ["y.py"]}]
    detail = {"blocks": ["g/own.py: RED at the fold's head, GREEN at its base"],
              "peer": ["g/peer.py (NOT the fold's)", "g/env.py (NOT the fold's)", "g/mixed.py (NOT the fold's)"]}
    sel = {"g/peer.py": {"x.py"}, "g/env.py": set(), "g/mixed.py": {"x.py", "y.py"}}
    cs = {c.red: c for c in RC.gate_causes(detail, closer="S-ME", commits=commits, cluster_of=lambda s, t: "F-P",
                                          selects=lambda paths, g: bool(set(paths) & sel.get(g, set())))}
    assert cs["g/own.py"].label == RC.OWN
    assert (cs["g/peer.py"].label, cs["g/peer.py"].session, cs["g/peer.py"].cluster) == (RC.PEER, "S-P", "F-P")
    assert cs["g/env.py"].label == RC.ENV
    assert cs["g/mixed.py"].label == RC.UNKNOWN and len(cs["g/mixed.py"].candidates) == 2


def test_cause_lines_round_trip_and_a_torn_line_is_skipped():
    c = RC.Cause(NODE, "test", RC.PEER, "e", commit="v2", session="S", cluster="F")
    text = "noise\n" + RC.line(c) + "\n" + RC.CAUSE_PREFIX + "{torn\n"
    got = RC.parse(text)
    assert len(got) == 1 and got[0]["label"] == RC.PEER and got[0]["red"] == NODE


def test_a_peer_draft_names_the_node_exactly_and_leaves_the_invokers_cells_to_decide():
    d = RC.peer_draft({"red": NODE, "repo": "vault", "commit": "v2abcdef0123", "session": "S-P", "cluster": "F-P",
                       "evidence": "e", "probes": ["5:red"]}, closer_cluster="F10-LOOP-COST-INPUT")
    assert f"`{NODE}`" in d["fault"] and d["cluster"] == "F-P" and d["owner_module"] == "<decide>"


# ------------------------------------------------------------------ the queue
def _rec(tmp_path):
    return tmp_path / CQ.RECORD_REL


def _submitted(path, jid="F1-x-1", cluster="F1-X"):
    CQ.write(path, {"event": "submitted", "id": jid, "cluster": cluster, "session": "S", "at_head": "abc",
                    "t": "2026-11-10T00:00:00Z"})


def test_tick_records_causes_from_the_output_and_removes_the_clean_tree(tmp_path):
    path = _rec(tmp_path)
    _submitted(path)
    CQ.write(path, {"event": "started", "id": "F1-x-1", "pid": 1, "create_time": 1.0, "output": "o",
                    "tree": "T", "t": "2026-11-10T00:01:00Z"})
    out = ("HANDOFF CHECK F1-X (session S, HEAD abc): FAIL\n  BAD T  1 failing test(s)\n"
           + RC.line(RC.Cause(NODE, "test", RC.OWN, "own")) + "\nNOT CLOSED: F1-X stays OPEN\n")
    dropped = []
    CQ.tick(path, alive=lambda j: False, start=lambda j: {}, read_output=lambda j: out,
            now=lambda: "2026-11-10T02:00:00Z", cleanup=dropped.append)
    j = CQ.fold(CQ.read(path))["F1-x-1"]
    assert j.outcome == CQ.NOT_CLOSED and j.causes[0]["label"] == RC.OWN and j.tree == "T"
    assert [d.id for d in dropped] == ["F1-x-1"]
    assert any(ln.startswith("  cause [OWN]") for ln in CQ.report_lines(j))


def test_a_clean_tree_that_cannot_be_made_reads_DIED_and_never_runs_in_the_shared_tree(tmp_path, monkeypatch):
    path = _rec(tmp_path)
    _submitted(path)
    monkeypatch.setattr(TCQ, "clean_tree", lambda commit: None)
    spawned = []
    monkeypatch.setattr(TCQ.subprocess, "Popen", lambda *a, **k: spawned.append(a))
    assert TCQ.run_runner(tmp_path, poll=0) == 0
    j = CQ.fold(CQ.read(path))["F1-x-1"]
    closes = [a for a in spawned if any("handoff_check" in str(x) for x in (a[0] if a else []))]
    assert (j.state, j.outcome, j.attempts) == (CQ.DONE, CQ.DIED, CQ.MAX_ATTEMPTS) and closes == []
    assert "could not be made" in Path(j.output).read_text(encoding="utf-8")


def _done(path, jid, outcome, finished="2026-11-10T00:00:00Z", causes=()):
    _submitted(path, jid)
    CQ.write(path, {"event": "started", "id": jid, "pid": 1, "output": "o", "t": "2026-11-09T23:00:00Z"})
    CQ.write(path, {"event": "finished", "id": jid, "outcome": outcome, "lines": [], "causes": list(causes),
                    "attempt": 1, "t": finished})


def test_wait_prints_an_unnoticed_close_records_noticed_and_does_not_fire_twice(tmp_path, monkeypatch, capsys):
    path = _rec(tmp_path)
    _done(path, "F1-a-1", CQ.NOT_CLOSED, causes=[{"label": "PEER", "red": NODE, "evidence": "e", "session": "S-P"}])
    monkeypatch.setattr(TCQ, "_live", lambda: tmp_path)
    monkeypatch.setattr(TCQ, "ensure_runner", lambda live=None: False)
    args = type("A", (), {"by": "amos-assistant"})()
    assert TCQ.cmd_wait(args, poll=0, max_polls=1) == 0
    out = capsys.readouterr().out
    assert "NOT_CLOSED F1-X" in out and "PEER draft for" in out and "report --ack" in out
    assert CQ.fold(CQ.read(path))["F1-a-1"].noticed
    assert list(tmp_path.joinpath(CQ.RUNS_REL).glob("F1-a-1-peer1.json"))
    assert TCQ.cmd_wait(args, poll=0, max_polls=2) == 3            # nothing new: it keeps waiting
    assert not CQ.fold(CQ.read(path))["F1-a-1"].reported           # noticing is not relaying


def test_a_second_waiter_refuses_while_one_holds_the_lock(tmp_path, monkeypatch):
    from adaptive_apex.governance.locked_append import _lock
    lp = tmp_path / CQ.WAITER_LOCK_REL
    lp.parent.mkdir(parents=True)
    fh = open(lp, "a+b")
    _lock(fh)
    try:
        assert CQ.waiter_alive(tmp_path)
        monkeypatch.setattr(TCQ, "_live", lambda: tmp_path)
        assert TCQ.cmd_wait(type("A", (), {"by": "x"})(), poll=0, max_polls=1) == 1
    finally:
        fh.close()
    assert not CQ.waiter_alive(tmp_path)


# ------------------------------------------------------------------ the backstop page and the digest
def test_an_unrelayed_red_close_pages_after_an_hour_and_not_before(tmp_path):
    path = _rec(tmp_path)
    _done(path, "F1-a-1", CQ.NOT_CLOSED, causes=[{"label": "OWN"}])
    _done(path, "F2-b-2", CQ.CLOSED)
    t0 = R._iso_epoch("2026-11-10T00:00:00Z")
    assert R.close_results(str(tmp_path), now=t0 + R.CLOSE_UNRELAYED_PAGE_S - 1) == ([], [])
    cands, _ = R.close_results(str(tmp_path), now=t0 + R.CLOSE_UNRELAYED_PAGE_S)
    assert [c.key for c in cands] == ["close_result:F1-a-1"] and "OWN 1" in cands[0].lines[1]
    CQ.write(path, {"event": "reported", "id": "F1-a-1", "by": "x", "t": "2026-11-10T02:00:00Z"})
    assert R.close_results(str(tmp_path), now=t0 + 99999)[0] == []
    lines, _ = R.digest(str(tmp_path), day="2026-11-10")
    assert any("CLOSED, not yet relayed: F1-X" in ln for ln in lines)


def test_the_close_result_page_is_worded_for_the_phone():
    c = R.Candidate(R.P1, "close_result:F1-a-1", "F1-X", "T", ("a", "b", "c"), CQ.RECORD_REL, 50)
    what, means, act = W.plain(c)
    assert "F1-X" in what and act.startswith("Yours:") and "close_queue" not in " ".join((what, means, act))


# ------------------------------------------------------------------ the route a new session reads
def test_an_engineering_session_is_told_the_route_and_the_assistant_whether_a_notice_is_armed(tmp_path):
    eng = CQ.route_lines("adaptive-apex-oneclick-prod-6c", tmp_path)
    assert eng[0] == CQ.ROUTE_LINE and any("OWN is yours" in ln for ln in eng) and any("CL-593" in ln for ln in eng)
    asst = CQ.route_lines(CQ.ASSISTANT_SESSION, tmp_path)
    assert len(asst) == 1 and "NO finish notice is armed" in asst[0] and "wait --by amos-assistant" in asst[0]


def test_the_session_start_hook_prints_the_route():
    from tools.hooks import session_start as S
    text = S.compose({"cwd": "."}, project=".", env={"AMOS_SESSION": "adaptive-apex-oneclick-prod-6c"})
    for ln in CQ.ENGINEERING_ROUTE:
        assert ln in text
    assert len(text) <= S.CAP


# ------------------------------------------------------------------ a clean tree at a pinned commit
def _g(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_a_head_worktree_reads_the_pinned_commit_and_is_removed_from_its_recorded_path(tmp_path, monkeypatch):
    from adaptive_apex.governance import handoff_check as HC
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(k, raising=False)
    repo = tmp_path / "r"
    repo.mkdir()
    _g(repo, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(repo, "config", k, v)
    (repo / "f.txt").write_text("first\n", encoding="utf-8", newline="\n")
    _g(repo, "add", ".")
    _g(repo, "commit", "-q", "-m", "one")
    pin = _g(repo, "rev-parse", "HEAD")
    (repo / "f.txt").write_text("second\n", encoding="utf-8", newline="\n")
    _g(repo, "commit", "-qam", "two")
    wt = HC.HeadWorktree(repo, pin).__enter__()
    assert wt is not None and (wt / "f.txt").read_text(encoding="utf-8") == "first\n"
    assert HC.remove_head_worktree(repo, wt) is None
    assert not wt.exists() and not wt.parent.exists()
    assert HC.remove_head_worktree(repo, tmp_path / "elsewhere" / "wt") is None and tmp_path.exists()


# ------------------------------------------------------------------ CL-600: the static half only when asked
def _verify_calls_static(monkeypatch, **kw):
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import handoff_check as HC
    calls = []
    monkeypatch.setattr(HC, "_tests_static", lambda *a, **k: calls.append(1) or (None, {}))
    a = AS.Assignment(cluster="F1-X", session="S", handed_on="2026-11-01", handed_by="t", rows=[], number=1)
    c = type("C", (), {"rows": [], "files": ["adaptive_apex/governance/red_cause.py"]})()
    v = HC.verify("F1-X", state={"F1-X": [a]}, clusters={"F1-X": c}, open_rows=set(), known_cl=lambda x: True,
                  ledger="", head="h", handoff_rows=[], select_f=lambda f, extra=(): ["tests/test_x.py"], **kw)
    return calls, v


def test_cl600_a_board_wide_verify_without_tests_never_runs_the_static_half(monkeypatch):
    """The F91 gate verifies every cluster this way; the static half made it time out (77.7 s against 2.9 s)."""
    calls, v = _verify_calls_static(monkeypatch, run_tests=False)
    assert calls == [] and "NOT RUN" in v["checks"]["T"][1]


def test_cl600_twin_the_submit_asks_for_the_static_half_and_gets_it(monkeypatch):
    calls, _v = _verify_calls_static(monkeypatch, run_tests=False, static_tests=True)
    assert calls == [1]

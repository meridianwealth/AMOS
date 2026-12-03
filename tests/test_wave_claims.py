"""Wave claims — two-layer waves, the claims ledger, and the safe commit route.

Break test 2026-10-09 (`scripts/mc_wave_claims.py`, `research/R-WAVE-CLAIMS.md`).
Every rule is planted BOTH ways: the case it must catch and the twin it must
leave alone. Nothing here reads the live register or the live claims ledger:
the cluster map is swapped for a synthetic one, the ledger lives in a temp
dir, and every git case runs in a THROWAWAY repository removed afterwards even
though git writes its objects read-only.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import fold_claims as FCL  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from tools import fold_clusters as FC  # noqa: E402

C = FC.Cluster
HUB = "scripts/loop_background.py"


# --------------------------------------------------------------------------
# a synthetic cluster world
# --------------------------------------------------------------------------

def _world(monkeypatch, clusters, mods, hub_claims=None, live=None):
    """`mods` row -> module basename; every row open unless `live` says."""
    live = set(live if live is not None else
               [r for c in clusters for r in c.rows])
    monkeypatch.setattr(FC, "CLUSTERS", tuple(clusters))
    monkeypatch.setattr(FC, "open_rows", lambda: set(live))

    def row_modules(c, open_only=False):
        rows = [r for r in c.rows if (r in live or not open_only)]
        return {mods[r] for r in rows if r in mods}

    monkeypatch.setattr(FC, "row_modules", row_modules)
    monkeypatch.setattr(FC, "HUB_CLAIMS", dict(hub_claims or {}))


def _keys(waves):
    return [[c.key for c in w] for w in waves]


def test_a_ruling_blocked_cluster_is_researched_but_never_packed_to_build(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1",), (), 1), C("B", "m", ("2",), (), 1)],
           mods={"1": "a.py", "2": "b.py"})
    blocked = FC.ruling_blocked({"CL-2"})
    assert blocked == {"B": ["CL-2"]}
    assert _keys(FC.build_waves(set(blocked))) == [["A"]]
    layer = {c.key: (st, hits) for c, st, hits in FC.research_layer(blocked)}
    assert layer["B"] == (FC.BLOCKED_STATIONS, ["CL-2"])
    assert layer["A"] == (FC.READY_STATIONS, [])
    # twin: the ruling lands, the cluster re-packs into the build layer
    assert _keys(FC.build_waves(set(FC.ruling_blocked(set())))) == [["A", "B"]]


def test_a_folded_rows_ruling_does_not_block(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1", "2"), (), 1)],
           mods={"1": "a.py"}, live={"1"})
    assert FC.ruling_blocked({"CL-2"}) == {}


def test_disjoint_hub_functions_share_a_build_wave(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1",), (), 2), C("B", "m", ("2",), (), 2)],
           mods={"1": "loop_background.py", "2": "loop_background.py"},
           hub_claims={"A": ("judge_survivor",), "B": ("_forward_regime",)})
    assert _keys(FC.build_waves(set())) == [["A", "B"]]
    # the legacy view is untouched: the hub is still one file there
    assert _keys(FC.waves()) == [["A"], ["B"]]


def test_the_same_hub_function_splits_the_wave(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1",), (), 2), C("B", "m", ("2",), (), 2)],
           mods={"1": "loop_background.py", "2": "loop_background.py"},
           hub_claims={"A": ("judge_survivor",), "B": ("judge_survivor", "log")})
    assert _keys(FC.build_waves(set())) == [["A"], ["B"]]


def test_a_hub_cluster_with_no_declared_functions_claims_the_whole_hub(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1",), (), 2), C("B", "m", ("2",), (), 2)],
           mods={"1": "loop_background.py", "2": "loop_background.py"},
           hub_claims={"A": ("judge_survivor",)})
    assert FC.claim_units(FC.CLUSTERS[1]) == {"loop_background.py"}
    assert _keys(FC.build_waves(set())) == [["A"], ["B"]]


def test_the_tier_gate_holds_tier_three_builds_back(monkeypatch):
    _world(monkeypatch, [C("T1", "m", ("1",), (), 1), C("T3", "m", ("2",), (), 3)],
           mods={"1": "a.py", "2": "b.py"})
    assert _keys(FC.build_waves(set())) == [["T1"], ["T3"]]
    assert _keys(FC.build_waves(set(), gate_tiers=False)) == [["T1", "T3"]]
    # research is NOT gated: the tier-3 cluster is in the research layer now
    assert "T3" in [c.key for c, _, _ in FC.research_layer({})]


def test_an_alone_cluster_builds_by_itself(monkeypatch):
    _world(monkeypatch, [C("A", "m", ("1",), (), 1, alone=True),
                         C("B", "m", ("2",), (), 1)],
           mods={"1": "a.py", "2": "b.py"})
    assert _keys(FC.build_waves(set())) == [["B"], ["A"]]


def test_the_waves_view_prints_both_layers_and_the_legacy_view_survives(monkeypatch, capsys):
    _world(monkeypatch, [C("A", "m", ("1",), (), 1), C("B", "m", ("2",), (), 1)],
           mods={"1": "a.py", "2": "b.py"})
    monkeypatch.setattr(FC, "ruling_queue_ids", lambda: {"CL-2"})
    FC.main(["--waves"])
    out = capsys.readouterr().out
    assert "RESEARCH LAYER" in out and "BUILD WAVE 1" in out
    # F160 / CL-1025 (4f07718c, ledger 0766b79b): a ruling hold prints "ruling-held by", then the ruled route;
    # this pin still read the old "ruling-blocked by" and went red at 4f07718c (corrected under CL-1046)
    assert "ruling-held by CL-2" in out
    build = out.split("BUILD WAVE 1", 1)[1]
    assert "A " in build and "\n    B " not in build
    FC.main(["--waves", "--legacy"])
    assert "PARALLEL-SAFE WAVES" in capsys.readouterr().out


# --------------------------------------------------------------------------
# the claims ledger
# --------------------------------------------------------------------------

LB = HUB


def _ledger(tmp_path):
    return str(tmp_path / "claims.jsonl")


def test_disjoint_function_claims_are_both_granted(tmp_path):
    L = _ledger(tmp_path)
    a = FCL.claim(L, "s1", "F06", [f"{LB}::judge_survivor"], on="d")
    b = FCL.claim(L, "s2", "F60", [f"{LB}::_forward_regime"], on="d")
    assert (a.verb, b.verb) == ("claim", "claim")


def test_an_overlapping_claim_waits_and_a_whole_file_overlaps_its_functions(tmp_path):
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "F06", [f"{LB}::judge_survivor"], on="d")
    assert FCL.claim(L, "s2", "F09", [f"{LB}::judge_survivor"], on="d").verb == "wait"
    assert FCL.claim(L, "s3", "F21", [LB], on="d").verb == "wait"
    FCL.release(L, "s1", "F06", on="d")
    assert FCL.claim(L, "s2", "F09", [f"{LB}::judge_survivor"], on="d").verb == "claim"


def test_an_alone_claim_excludes_every_other(tmp_path):
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "F21", ["tools/x.py"], on="d", alone=True)
    assert FCL.claim(L, "s2", "F02", ["other.py"], on="d").verb == "wait"


def test_the_deadlock_rule_makes_the_second_waiter_yield(tmp_path):
    L = _ledger(tmp_path)
    FCL.claim(L, "s1", "A", [f"{LB}::f"], on="d")
    FCL.claim(L, "s2", "B", [f"{LB}::g"], on="d")
    # s1 extends onto g: s2 is not waiting, so s1 waits
    assert FCL.claim(L, "s1", "A", [f"{LB}::g"], on="d").verb == "wait"
    # s2 extends onto f: s1 IS waiting -> waiting would close a cycle -> yield
    d = FCL.claim(L, "s2", "B", [f"{LB}::f"], on="d")
    assert d.verb == "yield" and sorted(d.units) == [f"{LB}::f", f"{LB}::g"]
    st = FCL.fold(FCL.load(L))
    assert ("s2", "B") not in st.active
    # the cycle is broken: s1's extension is now granted
    assert FCL.claim(L, "s1", "A", [f"{LB}::g"], on="d").verb == "claim"


def test_the_import_block_cannot_be_claimed(tmp_path):
    with pytest.raises(ValueError):
        FCL.claim(_ledger(tmp_path), "s1", "A", [f"{LB}::<imports>"], on="d")


# --------------------------------------------------------------------------
# what an edit touches, and the commit-time check
# --------------------------------------------------------------------------

SRC = '''"""doc"""
import os

X = 1


def f():
    return 1


def g():
    return 2
'''


def test_a_comment_above_a_def_is_that_defs_and_an_import_is_the_shared_region():
    new = SRC.replace("import os\n", "import os\nimport sys\n").replace(
        "def g():", "# note\ndef g():")
    touched, fresh = FCL.touched_symbols(SRC, new)
    assert touched == {"<imports>", "g"} and fresh == set()


def test_a_blank_line_in_a_gap_is_charged_to_nothing():
    touched, _ = FCL.touched_symbols(SRC, SRC.replace("\n\ndef g", "\n\n\ndef g"))
    assert touched == set()


def test_a_constant_is_touched_by_name_and_a_new_helper_is_new():
    touched, fresh = FCL.touched_symbols(SRC, SRC.replace("X = 1", "X = 2")
                                         + "\n\ndef h():\n    return 3\n")
    assert touched == {"module::X", "h"} and fresh == {"h"}


def _state(tmp_path, *claims):
    L = _ledger(tmp_path)
    for s, c, units in claims:
        FCL.claim(L, s, c, units, on="d")
    return FCL.fold(FCL.load(L))


def test_commit_check_refuses_an_edit_outside_the_claim_and_passes_one_inside(tmp_path):
    st = _state(tmp_path, ("s1", "A", ["m.py::f"]))
    assert FCL.check_commit(st, "s1", "m.py", {"f", "<imports>"}) == []
    out = FCL.check_commit(st, "s1", "m.py", {"f", "g"})
    assert out and "OUTSIDE your claim" in out[0] and "g" in out[0]
    # a NEW helper is the session's own
    assert FCL.check_commit(st, "s1", "m.py", {"f", "h"}, new={"h"}) == []


def test_commit_check_refuses_another_sessions_function(tmp_path):
    st = _state(tmp_path, ("s1", "A", ["m.py::f"]), ("s2", "B", ["m.py::g"]))
    assert any("claimed by s1/A" in r for r in
               FCL.check_commit(st, "s2", "m.py", {"f", "g"}))
    assert FCL.check_commit(st, "s2", "m.py", {"g"}) == []


def test_a_claimed_file_needs_a_session_and_an_unclaimed_one_does_not(tmp_path):
    st = _state(tmp_path, ("s1", "A", ["m.py::f"]))
    assert FCL.check_commit(st, None, "m.py", {"g"})
    assert FCL.check_commit(st, None, "other.py", {"g"}) == []
    # an unmapped edit to a claimed file is refused unless claimed whole
    assert FCL.check_commit(st, "s1", "m.py", None)
    st2 = _state(tmp_path / "w", ("s1", "A", ["m.py"]))
    assert FCL.check_commit(st2, "s1", "m.py", None) == []


# --------------------------------------------------------------------------
# the safe commit route, in a throwaway repository
# --------------------------------------------------------------------------

def _rm(path):
    def onerr(fn, p, _exc):                 # git writes its objects read-only
        os.chmod(p, stat.S_IWRITE)
        fn(p)
    shutil.rmtree(path, onexc=onerr)


@pytest.fixture
def repo():
    d = tempfile.mkdtemp(prefix="wave_claims_test_")
    try:
        def g(*a):
            return subprocess.run(["git", *a], cwd=d, capture_output=True,
                                  text=True, check=True, env=git_env.scrubbed()).stdout.strip()
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t")
        g("config", "user.name", "t")
        g("config", "core.autocrlf", "false")
        g("config", "commit.gpgsign", "false")
        Path(d, "m.py").write_text(SRC, encoding="utf-8", newline="\n")
        Path(d, "other.txt").write_text("a\n", encoding="utf-8", newline="\n")
        g("add", "m.py", "other.txt")
        g("commit", "-q", "-m", "base")
        yield d, g
    finally:
        _rm(d)


def _write(d, name, text):
    Path(d, name).write_text(text, encoding="utf-8", newline="\n")


def test_a_safe_commit_lands_and_resyncs_only_its_own_paths(repo):
    d, g = repo
    _write(d, "m.py", SRC.replace("return 1", "return 10"))
    _write(d, "other.txt", "a\npeer\n")
    g("add", "other.txt")                     # a PEER's staged work
    p = SC.plan(d, ["m.py"])
    assert p.reasons == []
    new = SC.land(d, p, "mine")
    assert SC.sync_index(d, ["m.py"]) is None
    assert g("rev-parse", "HEAD") == new
    assert "return 10" in g("show", "HEAD:m.py")
    assert g("show", "HEAD:other.txt") == "a"            # peer not swept in
    assert g("diff", "--cached", "--name-only") == "other.txt"  # still staged


def test_a_moved_head_refuses_rather_than_reverts(repo):
    d, g = repo
    _write(d, "m.py", SRC.replace("return 1", "return 10"))
    p = SC.plan(d, ["m.py"])
    # a peer commits between this session's plan and its landing
    _write(d, "other.txt", "a\npeer\n")
    g("add", "other.txt")
    g("commit", "-q", "-m", "peer")
    peer = g("rev-parse", "HEAD")
    with pytest.raises(SC.Refused, match="MOVED"):
        SC.land(d, p, "mine")
    assert g("rev-parse", "HEAD") == peer
    assert g("show", "HEAD:other.txt") == "a\npeer"


def test_a_stale_blob_refuses_and_a_rebuilt_one_keeps_both_edits(repo):
    d, g = repo
    base = g("rev-parse", "HEAD")
    stale = os.path.join(d, ".mine_stale")
    _write(d, ".mine_stale", SRC.replace("return 2", "return 20"))   # built on base
    # a peer commits an edit to the same file first (case 2)
    _write(d, "m.py", SRC.replace("return 1", "return 10"))
    g("add", "m.py")
    g("commit", "-q", "-m", "peer")
    p = SC.plan(d, [], blobs={"m.py": stale}, base=base)
    assert p.reasons and "changed since your base" in p.reasons[0]
    # twin: the blob rebuilt on the current HEAD lands with both edits
    head = g("rev-parse", "HEAD")
    fresh = os.path.join(d, ".mine_fresh")
    mine = g("show", "HEAD:m.py").replace("return 2", "return 20") + "\n"
    _write(d, ".mine_fresh", mine)
    _write(d, "m.py", mine + "\n# a peer's uncommitted line\n")   # the tree
    p2 = SC.plan(d, [], blobs={"m.py": fresh}, base=head)
    assert p2.reasons == []
    SC.land(d, p2, "mine")
    final = g("show", "HEAD:m.py")
    assert "return 10" in final and "return 20" in final


def test_a_stale_blob_is_refused_even_under_a_wrong_base(repo):
    d, g = repo
    stale = os.path.join(d, ".mine_stale")
    _write(d, ".mine_stale", SRC.replace("return 2", "return 20"))   # built on base
    _write(d, "m.py", SRC.replace("return 1", "return 10"))
    g("add", "m.py")
    g("commit", "-q", "-m", "peer")            # the tree carries the peer's line
    wrong = g("rev-parse", "HEAD")             # the committer names the NEW head
    out = SC.plan(d, [], blobs={"m.py": stale}, base=wrong).reasons
    assert out and "HEAD AND the working tree both carry" in out[0]
    # twin: a blob that keeps every line the tree keeps passes on that base
    ok = SC.show(d, wrong, "m.py").replace("return 2", "return 20")
    _write(d, ".mine_ok", ok)
    _write(d, "m.py", ok + "\n# a peer's uncommitted line\n")      # the tree
    assert SC.plan(d, [], blobs={"m.py": os.path.join(d, ".mine_ok")},
                   base=wrong).reasons == []


def test_an_explicit_blob_without_a_base_is_refused(repo):
    d, g = repo
    _write(d, ".b", SRC + "\n# x\n")
    assert "needs --base" in SC.plan(d, [], blobs={"m.py": os.path.join(d, ".b")}).reasons[0]


def test_content_that_drops_a_line_committed_since_the_base_is_refused(repo):
    d, g = repo
    base = g("rev-parse", "HEAD")
    _write(d, "m.py", SRC + "\n\ndef peer():\n    return 9\n")
    g("add", "m.py")
    g("commit", "-q", "-m", "peer")
    _write(d, "m.py", SRC.replace("return 1", "return 10"))   # stale copy
    assert any("REVERT" in r for r in SC.plan(d, ["m.py"], base=base).reasons)
    # twin: a working copy that keeps the peer's lines passes
    _write(d, "m.py", SRC.replace("return 1", "return 10")
           + "\n\ndef peer():\n    return 9\n")
    assert SC.plan(d, ["m.py"], base=base).reasons == []


def test_the_commit_route_enforces_the_claim(repo, tmp_path):
    d, g = repo
    L = str(tmp_path / "claims.jsonl")
    FCL.claim(L, "s1", "A", ["m.py::f"], on="d")
    _write(d, "m.py", SRC.replace("return 2", "return 20"))      # edits g
    out = SC.plan(d, ["m.py"], session="s1", claims_ledger=L).reasons
    assert out and "OUTSIDE your claim" in out[0]
    _write(d, "m.py", SRC.replace("return 1", "return 10"))      # edits f
    assert SC.plan(d, ["m.py"], session="s1", claims_ledger=L).reasons == []


def test_a_present_hook_is_run_and_can_refuse(repo):
    d, g = repo
    hooks = Path(d, ".git", "hooks")
    hooks.mkdir(exist_ok=True)
    hook = hooks / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    os.chmod(hook, 0o755)
    assert "pre-commit" in SC.hooks_present(d)
    _write(d, "m.py", SRC.replace("return 1", "return 10"))
    before = g("rev-parse", "HEAD")
    with pytest.raises(SC.Refused, match="pre-commit"):
        SC.land(d, SC.plan(d, ["m.py"]), "mine")
    assert g("rev-parse", "HEAD") == before
    hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    SC.land(d, SC.plan(d, ["m.py"]), "mine")
    assert g("rev-parse", "HEAD") != before


def test_build_start_reverify_reads_the_whole_file_not_the_claim(repo):
    d, g = repo
    since = g("rev-parse", "HEAD")
    _write(d, "m.py", SRC.replace("return 2", "return 20"))
    g("add", "m.py")
    g("commit", "-q", "-m", "peer edits g")
    _write(d, "m.py", SRC.replace("return 2", "return 20").replace("X = 1", "X = 5"))
    ch = SC.changes_since(d, "m.py", since)
    assert ch["committed"] == ["g"] and len(ch["commits"]) == 1
    assert ch["uncommitted"] == ["module::X"]

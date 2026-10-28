"""The live-ready line (ARCH-06 §28.A–28.C v1.7; CL-426, F119): the pure
verdict, the lineage rule, the chain row before the tag and the ref, and the
`is_promoted` reading `tools/release.py build` asks. Every repository here is
a scratch one under pytest's tmp_path; the live repository is never touched."""
from __future__ import annotations

import json
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import promotion as P


def _g(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=git_env.scratch_env(repo)).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _g(r, "init", "-q", "-b", "work")
    _g(r, "config", "user.name", "t")
    _g(r, "config", "user.email", "t@example.invalid")
    _g(r, "config", "commit.gpgsign", "false")
    _g(r, "config", "tag.gpgsign", "false")
    (r / "a.txt").write_text("1\n", encoding="utf-8")
    _g(r, "add", "a.txt")
    _g(r, "commit", "-q", "-m", "c1")
    return r


def _commit(repo, text, carried=None):
    (repo / "a.txt").write_text(text, encoding="utf-8")
    paths = ["a.txt"]
    if carried is not None:
        (repo / "config").mkdir(exist_ok=True)
        (repo / P.CARRIED_REL).write_text(json.dumps({"carried": carried}), encoding="utf-8")
        paths.append(P.CARRIED_REL)
    _g(repo, "add", *paths)
    _g(repo, "commit", "-q", "-m", text.strip())
    return _g(repo, "rev-parse", "HEAD")


def _record(repo, commit, *, herm_fail=(), live_fail=(), mc="PASS", mc_failing=(), replay="RUN",
            carried=None, lanes=("hermetic", "live"), partition=True):
    def lane(fails):
        return {"status": "RAN", "counts": {"collected": 10},
                "not_passed": {n: {"outcome": "failed", "message": "boom"} for n in fails}}
    sealed = {"commit": commit, "lanes": {}, "partition": {"ok": partition}}
    if "hermetic" in lanes:
        sealed["lanes"]["hermetic"] = lane(herm_fail)
    if "live" in lanes:
        sealed["lanes"]["live"] = lane(live_fail)
    if carried is None:
        carried, _ = P.read_carried(repo, commit)
    return P.gate_record(commit=commit, tree=P.tree_of(repo, commit), base=None, sealed=sealed,
                         mc={"status": mc, "failing": list(mc_failing)},
                         replay={"status": replay}, carried=carried)


def _v(repo, commit, rec, **kw):
    return P.verdict(rec, commit=commit, tree=P.tree_of(repo, commit), **kw)


# ------------------------------------------------------------ the verdict (28.B)
def test_a_clean_record_passes(repo):
    c = _g(repo, "rev-parse", "HEAD")
    assert _v(repo, c, _record(repo, c)).ok


def test_a_record_for_other_bytes_refuses(repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    v = _v(repo, c2, _record(repo, c1))
    assert not v.ok and "other bytes" in " ".join(v.reasons)


@pytest.mark.parametrize("lanes", [("hermetic",), ("live",), ()])
def test_both_lanes_must_have_run(repo, lanes):
    c = _g(repo, "rev-parse", "HEAD")
    v = _v(repo, c, _record(repo, c, lanes=lanes))
    assert not v.ok and "lane reads ABSENT" in " ".join(v.reasons)


def test_a_broken_partition_refuses(repo):
    c = _g(repo, "rev-parse", "HEAD")
    assert not _v(repo, c, _record(repo, c, partition=False)).ok


@pytest.mark.parametrize("mc", ["UNGATED", "INCOMPLETE", "FAIL", None])
def test_mc_gates_must_read_pass_or_none(repo, mc):
    c = _g(repo, "rev-parse", "HEAD")
    assert not _v(repo, c, _record(repo, c, mc=mc)).ok


def test_mc_none_passes(repo):
    c = _g(repo, "rev-parse", "HEAD")
    assert _v(repo, c, _record(repo, c, mc="NONE")).ok


@pytest.mark.parametrize("replay", ["UNRUN", "FAILED", None])
def test_the_replay_must_be_recorded(repo, replay):
    c = _g(repo, "rev-parse", "HEAD")
    assert not _v(repo, c, _record(repo, c, replay=replay)).ok


def test_an_uncarried_failure_refuses_and_is_named(repo):
    c = _g(repo, "rev-parse", "HEAD")
    v = _v(repo, c, _record(repo, c, herm_fail=["tests/t.py::x"]))
    assert not v.ok and v.new_failures == ["tests/t.py::x"]


def test_a_failure_carried_by_name_with_a_fault_passes(repo):
    c = _commit(repo, "2\n", carried=[{"node": "tests/t.py::x", "fault": "CL-1"}])
    assert _v(repo, c, _record(repo, c, live_fail=["tests/t.py::x"])).ok


def test_a_carried_entry_without_a_fault_id_refuses(repo):
    c = _commit(repo, "2\n", carried=[{"node": "tests/t.py::x", "fault": "soon"}])
    assert not _v(repo, c, _record(repo, c, live_fail=["tests/t.py::x"])).ok


def test_a_carried_fault_that_is_not_open_refuses(repo):
    c = _commit(repo, "2\n", carried=[{"node": "tests/t.py::x", "fault": "CL-1"}])
    v = _v(repo, c, _record(repo, c, live_fail=["tests/t.py::x"]), open_faults={"CL-2"})
    assert not v.ok and "not an open fault" in " ".join(v.reasons)


def test_a_failing_gate_is_carried_by_its_gate_name(repo):
    c = _commit(repo, "2\n", carried=[{"node": "gate:scripts/mc_x.py", "fault": "CL-1"}])
    assert _v(repo, c, _record(repo, c, mc="FAIL", mc_failing=["scripts/mc_x.py"])).ok
    assert not _v(repo, c, _record(repo, c, mc="FAIL", mc_failing=["scripts/mc_y.py"])).ok


def test_the_carried_set_may_only_shrink(repo):
    carried = [{"node": "a", "fault": "CL-1"}, {"node": "b", "fault": "CL-2"}]
    c = _commit(repo, "2\n", carried=carried)
    rec = _record(repo, c, herm_fail=["a", "b"])
    assert _v(repo, c, rec, previous_carried=["a", "b", "z"]).ok          # shrank
    v = _v(repo, c, rec, previous_carried=["a"])                          # grew
    assert not v.ok and v.grown == ["b"]


def test_a_carried_node_that_now_passes_is_named_stale(repo):
    c = _commit(repo, "2\n", carried=[{"node": "a", "fault": "CL-1"}])
    v = _v(repo, c, _record(repo, c))
    assert v.ok and v.stale_carried == ["a"]


def test_the_carried_set_is_read_from_the_commit_not_the_tree(repo):
    c = _commit(repo, "2\n", carried=[{"node": "a", "fault": "CL-1"}])
    (repo / P.CARRIED_REL).write_text(json.dumps({"carried": []}), encoding="utf-8")
    entries, problem = P.read_carried(repo, c)
    assert problem == "" and [e["node"] for e in entries] == ["a"]


def test_the_digest_moves_with_any_field(repo):
    c = _g(repo, "rev-parse", "HEAD")
    a, b = _record(repo, c), _record(repo, c, replay="NONE")
    assert P.record_digest(a) != P.record_digest(b)


# ------------------------------------------------------------ the act
def test_a_pass_writes_the_row_then_the_tag_then_the_ref(repo):
    c = _g(repo, "rev-parse", "HEAD")
    out = P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    assert out.status == P.PROMOTE and out.tag == "live/r20261028-" + c[:7]
    assert P.live_ready_tip(repo) == c
    assert P.tags(repo)[out.tag] == c
    assert P.record_digest(_record(repo, c)) in P.tag_message(repo, out.tag)
    rows, post = P.read_acts(repo)
    assert post["posture"] == "VALID" and rows[-1]["kind"] == P.PROMOTE
    assert rows[-1]["event"]["record_digest"] == P.record_digest(_record(repo, c))


def test_a_fail_is_recorded_and_moves_nothing(repo):
    c = _g(repo, "rev-parse", "HEAD")
    out = P.promote(repo, repo, c, _record(repo, c, herm_fail=["t::x"]), on="2026-10-28", session="s")
    assert out.status == P.FAIL and P.live_ready_tip(repo) is None and not P.tags(repo)
    assert all(r.startswith("REFUSED under ARCH-06 §28.A") for r in out.reasons)
    rows, _ = P.read_acts(repo)
    assert rows[-1]["kind"] == P.FAIL and rows[-1]["event"]["new_failures"] == ["t::x"]


def test_the_line_never_rewinds(repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    assert P.promote(repo, repo, c2, _record(repo, c2), on="2026-10-28", session="s").status == P.PROMOTE
    out = P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-29", session="s")
    assert out.status == P.REFUSED and "does not descend" in out.reasons[0]
    assert P.live_ready_tip(repo) == c2


def test_a_side_branch_is_refused(repo):
    base = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    P.promote(repo, repo, c2, _record(repo, c2), on="2026-10-28", session="s")
    _g(repo, "checkout", "-q", "-b", "side", base)
    c3 = _commit(repo, "side\n")
    out = P.promote(repo, repo, c3, _record(repo, c3), on="2026-10-28", session="s")
    assert out.status == P.REFUSED and P.live_ready_tip(repo) == c2


def test_promoting_the_tip_again_is_refused(repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    out = P.promote(repo, repo, c, _record(repo, c), on="2026-10-29", session="s")
    assert out.status == P.REFUSED and "nothing to promote" in out.reasons[0]


def test_an_existing_tag_name_is_never_re_made(repo):
    c = _g(repo, "rev-parse", "HEAD")
    _g(repo, "tag", "-a", "live/r20261028-" + c[:7], c, "-m", "planted")
    out = P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    assert out.status == P.REFUSED and P.live_ready_tip(repo) is None


def test_with_no_line_the_anchor_is_the_current_release(repo, tmp_path):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    rel = tmp_path / "releases" / "r20261017-x"
    rel.mkdir(parents=True)
    (rel / LR.STAMP).write_text(json.dumps({"commit": c2, "release_id": "r20261017-x"}), encoding="utf-8")
    LR.write_release_state(repo, {"current": "r20261017-x", "previous": None, "history": []})
    anc, src = P.anchor(repo, repo)
    assert anc == c2 and src.startswith("current release")
    out = P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-28", session="s")
    assert out.status == P.REFUSED                       # older than what the loops run


def test_a_moved_ref_between_read_and_write_fails_the_swap(repo, monkeypatch):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-27", session="s")
    real = P.live_ready_tip
    calls = {"n": 0}

    def stale(r):
        calls["n"] += 1
        return real(r) if calls["n"] == 1 else "0" * 40     # the second read (the CAS old) is stale
    monkeypatch.setattr(P, "live_ready_tip", stale)
    with pytest.raises(subprocess.CalledProcessError):
        P.promote(repo, repo, c2, _record(repo, c2), on="2026-10-28", session="s")
    monkeypatch.setattr(P, "live_ready_tip", real)
    assert P.live_ready_tip(repo) == c1


# ------------------------------------------------------------ is_promoted (the build's question)
def test_is_promoted_reads_the_row_and_the_tag(repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    assert not P.is_promoted(repo, repo, c1)[0]
    P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-27", session="s")
    P.promote(repo, repo, c2, _record(repo, c2), on="2026-10-28", session="s")
    assert P.is_promoted(repo, repo, c1)[0]               # an older promotion stays exportable
    assert P.is_promoted(repo, repo, c2)[0]


def test_a_deleted_tag_unpromotes(repo):
    c = _g(repo, "rev-parse", "HEAD")
    out = P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    _g(repo, "tag", "-d", out.tag)
    ok, why, _ = P.is_promoted(repo, repo, c)
    assert not ok and "does not peel" in why


def test_a_hand_moved_ref_is_not_a_promotion(repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-27", session="s")
    _g(repo, "update-ref", P.LIVE_READY_REF, c2)          # past the tool
    assert not P.is_promoted(repo, repo, c2)[0]


def test_attribution_names_only_changed_modules():
    out = P.attribute(["t::a", "t::b"], ["m1.py", "m2.py"],
                      lambda n: {"t::a": ["m1.py", "x.py"], "t::b": ["y.py"]}[n])
    assert out == {"t::a": ["m1.py"], "t::b": []}


# ------------------------------------------------------------ the export refusal (tools/release.py build)
def _release_tool():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "tools" / "release.py"
    spec = importlib.util.spec_from_file_location("amos_tools_release_under_test", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Exported(Exception):
    pass


@pytest.fixture
def tool(repo, monkeypatch):
    t = _release_tool()
    monkeypatch.setattr(t, "_live", lambda: repo)

    def export(*a, **k):
        raise _Exported()                    # past the refusal: the export would start here
    monkeypatch.setattr(t.R, "export", export)
    return t


def test_build_refuses_an_unpromoted_commit_before_exporting(tool, repo, capsys):
    c = _g(repo, "rev-parse", "HEAD")
    assert tool.main(["build", "--commit", c, "--on", "2026-10-28"]) == 2
    out = capsys.readouterr().out
    assert "REFUSED under ARCH-06 §28.A" in out and "--unpromoted" in out


def test_build_with_unpromoted_said_out_loud_proceeds(tool, repo):
    c = _g(repo, "rev-parse", "HEAD")
    with pytest.raises(_Exported):
        tool.main(["build", "--commit", c, "--on", "2026-10-28", "--unpromoted"])


def test_build_of_a_promoted_commit_proceeds(tool, repo):
    c = _g(repo, "rev-parse", "HEAD")
    P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    with pytest.raises(_Exported):
        tool.main(["build", "--commit", c, "--on", "2026-10-28"])


def test_build_refuses_a_commit_moved_onto_the_line_by_hand(tool, repo):
    c1 = _g(repo, "rev-parse", "HEAD")
    c2 = _commit(repo, "2\n")
    P.promote(repo, repo, c1, _record(repo, c1), on="2026-10-27", session="s")
    _g(repo, "update-ref", P.LIVE_READY_REF, c2)
    assert tool.main(["build", "--commit", c2, "--on", "2026-10-28"]) == 2


def test_the_tag_subject_is_exactly_promotion_of_the_full_sha(repo):
    """git's subject is the first PARAGRAPH; repo_watch recognises a promotion
    tag by it (CL-431). Without the blank line it read UNRECOGNISED."""
    c = _g(repo, "rev-parse", "HEAD")
    out = P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    assert _g(repo, "tag", "-l", "--format=%(contents:subject)", out.tag) == f"promotion of {c}"


def test_repo_watch_reads_a_real_promotion_as_expected(repo):
    from adaptive_apex.governance import repo_watch as W
    c = _g(repo, "rev-parse", "HEAD")
    before = W.fingerprint(repo)
    P.promote(repo, repo, c, _record(repo, c), on="2026-10-28", session="s")
    res = W.compare(before, W.fingerprint(repo))
    assert res["verdict"] == "CLEAN", res

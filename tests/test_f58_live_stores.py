"""F58 / CL-167 — the live stores out of git, their evidence snapshots and
the residual guard (ruled 2026-10-12 under ledger addendum 665).

Unit pins on throwaway repos; the end-to-end gate with its plants is
`scripts/mc_f58_live_stores.py`. Two tests read the REAL tree: the port
agreement with the census script the ruling was given on, and the act's
own regression (no live store tracked once it has landed).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import ledger_stage  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402
from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor  # noqa: E402

STORE = "data/trials/kc4_pool.jsonl"


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    (d / "data" / "trials").mkdir(parents=True)
    (d / "data" / "backtests").mkdir(parents=True)
    (d / STORE).write_bytes(b"".join(b'{"i":%d}\n' % i for i in range(10)))
    (d / "data/backtests/f.csv").write_text("a\n")
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "tracked era")
    return d


def grow(d, n=5, rel=STORE):
    with open(d / rel, "ab") as fh:
        fh.write(b"".join(b'{"g":%d}\n' % i for i in range(n)))


# ------------------------------------------------------------------ classes
def test_the_port_agrees_with_the_census_script_on_every_tracked_path():
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_cl167_live_stores as census
    paths = LS.tracked(str(REPO)) or []
    disk = LS.on_disk(str(REPO), set(LS.LEAVES) | set(LS.STAYS))
    for p in sorted(set(paths) | set(disk)):
        assert LS.census_class(p) == census.classify(p), p


def test_the_ruled_promotions_and_the_class_dispositions():
    assert LS.classify("data/tester/strategy_metrics.json") == LS.E
    assert LS.classify("data/tester/t2_status.json") == LS.E
    assert LS.classify("data/kill_switch.json") == LS.K and LS.leaves_git("data/kill_switch.json")
    assert LS.classify(STORE) == LS.D and LS.snapshotted(STORE)
    assert LS.classify("data/backtests/x.csv") == LS.F and not LS.leaves_git("data/backtests/x.csv")
    assert LS.classify("adaptive_apex/x.py") == LS.F
    assert LS.classify("data/odd/thing.bin") == LS.U          # never defaulted
    assert LS.SNAPSHOT <= LS.LEAVES and not (LS.LEAVES & LS.STAYS)


def test_no_live_store_is_tracked_once_the_act_has_landed():
    """The act's regression: a live store committed back in fails here."""
    assert LS.tracked_leaving(str(REPO)) == []


def test_the_gitignore_splice_keeps_every_line_outside_its_block():
    text = "a\n# keep\n*.pyc\n"
    once = LS.splice_gitignore(text, ["data/x.jsonl"])
    twice = LS.splice_gitignore(once, ["data/x.jsonl", "data/y.log"])
    for ln in text.splitlines():
        assert ln in twice.splitlines()
    assert LS.ignored_block_paths(twice) == ["data/x.jsonl", "data/y.log"]
    assert twice.count(LS.GITIGNORE_BEGIN) == 1


# ------------------------------------------------------------------ snapshots
def test_a_snapshot_cuts_at_the_last_complete_row_and_never_touches_the_tree(repo):
    with open(repo / STORE, "ab") as fh:
        fh.write(b'{"torn":')
    head = git(repo, "rev-parse", "HEAD").stdout
    s = ES.take(str(repo), "2026-10-12", paths=[STORE])
    data = git(repo, "show", f"{s.commit}:{ES.PREFIX}{STORE}").stdout
    assert data.endswith("\n") and '"torn"' not in data
    assert ES.manifest(str(repo), s.commit)[STORE]["rows"] == 10
    assert git(repo, "rev-parse", "HEAD").stdout == head
    assert git(repo, "status", "--porcelain").stdout.strip() == "?? data/trials/kc4_pool.jsonl" or \
        STORE in git(repo, "status", "--porcelain").stdout


def test_an_unchanged_store_is_carried_and_a_new_capture_chains(repo):
    s1 = ES.take(str(repo), "2026-10-12", paths=[STORE])
    assert ES.take(str(repo), "2026-10-12", paths=[STORE]).commit is None
    grow(repo)
    s2 = ES.take(str(repo), "2026-10-13", paths=[STORE])
    assert s2.parent == s1.commit and ES.newest(str(repo)) == s2.commit
    assert ES.manifest(str(repo), s2.commit)[STORE]["captured_on"] == "2026-10-13"


def test_only_a_snapshot_on_the_evidence_branch_counts(repo):
    s = ES.take(str(repo), "2026-10-12", paths=[STORE])
    assert ES.holds(str(repo), s.commit[:9], STORE)
    assert ES.holds(str(repo), git(repo, "rev-parse", "HEAD").stdout.strip(), STORE) is None
    assert ES.holds(str(repo), s.commit, "data/tester/telemetry.jsonl") is None


def test_restore_writes_beside_the_store_never_onto_it(repo, tmp_path):
    s = ES.take(str(repo), "2026-10-12", paths=[STORE])
    with pytest.raises(ES.SnapshotError):
        ES.restore_to(str(repo), s.commit, STORE, str(repo / STORE))
    e = ES.restore_to(str(repo), s.commit, STORE, str(tmp_path / "out.jsonl"))
    assert (tmp_path / "out.jsonl").read_bytes().count(b"\n") == e["rows"] == 10


def test_the_weekly_cadence_is_due_from_the_callers_date(repo):
    assert ES.weekly_due(str(repo), "2026-10-12")
    ES.take(str(repo), "2026-10-12", paths=[STORE])
    assert not ES.weekly_due(str(repo), "2026-10-18")
    assert ES.weekly_due(str(repo), "2026-10-19")


def test_a_non_snapshot_class_is_refused(repo):
    with pytest.raises(ES.SnapshotError):
        ES.take(str(repo), "2026-10-12", paths=["data/backtests/f.csv"])


def test_the_token_is_never_read_as_a_working_tree_path():
    text = "see `evidence@0123456789ab:data/trials/kc4_pool.jsonl` and `evidence@0123456789ab`"
    assert ledger_stage.CITED_PATH.findall(text) == []
    assert ES.TOKEN.findall(text) == [("0123456789ab", "data/trials/kc4_pool.jsonl"),
                                      ("0123456789ab", "")]


def _copy_env(repo, work):
    """The smoke test's and the benchmark's shape: an estate copy run with
    GIT_DIR pointed at the REAL git dir."""
    pt = git_env.pointed(repo / ".git", work)    # CL-358: refuses the live git dir
    return {k: pt[k] for k in git_env.SETTER_VARS}


def test_an_estate_copy_under_the_real_git_dir_is_not_the_live_tree(repo, tmp_path, monkeypatch):
    work = tmp_path / "copy"
    (work / "data" / "trials").mkdir(parents=True)
    (work / STORE).write_bytes(b'{"planted":1}\n')
    assert LS.is_live_tree(str(repo))
    for k, v in _copy_env(repo, work).items():
        monkeypatch.setenv(k, v)
    assert not LS.is_live_tree(str(work))
    with pytest.raises(ES.SnapshotError, match="not the live tree"):
        ES.take(str(work), "2026-10-03", paths=[STORE])
    monkeypatch.chdir(work)
    assert AppendOnlyMonitor._out_of_tree_baseline() is None
    for k in ("GIT_DIR", "GIT_WORK_TREE"):
        monkeypatch.delenv(k)
    assert ES.newest(str(repo)) is None          # the real branch was never written


def test_a_snapshot_date_never_goes_backwards(repo):
    ES.take(str(repo), "2026-10-12", paths=[STORE])
    grow(repo)
    with pytest.raises(ES.SnapshotError, match="earlier than"):
        ES.take(str(repo), "2026-10-03", paths=[STORE])


# ------------------------------------------------------------------ the stager
def test_the_stager_refuses_an_own_citation_without_a_holding_snapshot(repo):
    s = ES.take(str(repo), "2026-10-12", paths=[STORE])
    head = "# L\n\n## Addendum 1 — a\nx\n"
    def wt(n, extra=""):
        return head + f"\n## Addendum {n} — b\ncites `{STORE}`{extra}\n"
    assert ledger_stage.snapshot_citations(head, wt(2), repo, mine=[2])[0]
    assert not ledger_stage.snapshot_citations(head, wt(2, f" evidence@{s.commit[:12]}"),
                                               repo, mine=[2])[0]
    reasons, cites = ledger_stage.snapshot_citations(head, wt(3), repo, mine=[2])
    assert not reasons and cites[0].state == "NO_TOKEN" and not cites[0].mine
    # an existing addendum is never re-judged
    assert not ledger_stage.snapshot_citations(wt(2), wt(2), repo, mine=[2])[0]


# ------------------------------------------------------------------ the floor
def test_the_floor_reads_each_state_and_is_never_lowered(repo, tmp_path):
    f = SF.Floors(str(repo), str(tmp_path / "h"))
    assert f.observe([STORE])[0].state == "FIRST"
    grow(repo)
    assert f.observe([STORE])[0].state == "GROWN"
    assert f.observe([STORE])[0].state == "SAME"
    data = (repo / STORE).read_bytes()
    (repo / STORE).write_bytes(data[: len(data) // 2])
    assert f.observe([STORE])[0].state == "SHRUNK"
    assert SF.Floors(str(repo), str(tmp_path / "h")).observe([STORE])[0].state == "SHRUNK"
    (repo / STORE).write_bytes(data.replace(b'"g"', b'"h"'))
    assert f.observe([STORE])[0].state == "REWRITTEN"
    os.remove(repo / STORE)
    assert f.observe([STORE])[0].state == "DELETED"


def test_accept_is_a_logged_act_with_a_reason(repo, tmp_path):
    f = SF.Floors(str(repo), str(tmp_path / "h"))
    f.observe([STORE])
    (repo / STORE).write_bytes(b'{"i":0}\n')
    with pytest.raises(ValueError):
        f.accept(STORE, " ", "2026-10-12")
    f.accept(STORE, "restored from the snapshot", "2026-10-12")
    assert f.observe([STORE])[0].state == "SAME"
    log = (tmp_path / "h" / SF.ACCEPTS).read_text().splitlines()
    assert json.loads(log[-1])["reason"] == "restored from the snapshot"


def test_the_guard_refuses_a_store_below_the_newest_snapshot(repo, tmp_path):
    ES.take(str(repo), "2026-10-12", paths=[STORE])
    home = str(tmp_path / "h")
    assert SF.restart_guard(str(repo), "creation", root=home).ok
    # a floor file lost with the store's rows: the snapshot still stands
    os.remove(os.path.join(home, SF.FLOORS))
    (repo / STORE).write_bytes(b'{"i":0}\n')
    v = SF.restart_guard(str(repo), "creation", root=home)
    assert not v.ok and "evidence snapshot" in v.reason()
    assert SF.restart_guard(str(repo), "alerts", root=home).ok      # not guarded


def test_the_guard_fails_open_outside_a_git_tree(tmp_path):
    v = SF.restart_guard(str(tmp_path), "creation")
    assert v.ok and "not judged" in v.note


# ------------------------------------------------------------------ the monitor
def test_a_deleted_store_with_a_baseline_is_red_not_skipped(tmp_path):
    led = tmp_path / "s.jsonl"
    led.write_text('{"a":1}\n')
    mon = AppendOnlyMonitor(root=str(tmp_path / "h"))
    assert mon.check_and_update(str(led)) == "SKIPPED"
    led.unlink()
    assert AppendOnlyMonitor(root=str(tmp_path / "h")).check_and_update(str(led)) == "RED"
    assert AppendOnlyMonitor(root=str(tmp_path / "h")).check_and_update(str(tmp_path / "never")) == "SKIPPED"


def test_the_baseline_root_is_separate_and_seeded_once_from_the_old_copy(tmp_path):
    led = tmp_path / "s.jsonl"
    led.write_text('{"a":1}\n')
    old = tmp_path / "h"
    AppendOnlyMonitor(root=str(old)).check_and_update(str(led))
    new = tmp_path / "out_of_tree"
    mon = AppendOnlyMonitor(root=str(old), baseline_root=str(new))
    assert mon.check_and_update(str(led)) == "GREEN"            # not first sight again
    assert (new / "append_only_snapshots.json").exists()
    led.write_text('{"b":1}\n')
    assert AppendOnlyMonitor(root=str(old), baseline_root=str(new)).check_and_update(str(led)) == "RED"


def _expected_baseline(root) -> str:
    """Where the estate's default monitor must keep its baseline when it runs
    in `root`: under the git directory of the tree `root` ANSWERS FOR, one
    folder per tree (`live_tree.home`).

    CL-587 (F118, 2026-11-17): this test asked git about its own folder. In
    the sealed suite's live lane that folder is a release EXPORT, which has no
    `.git` and answers for the live tree its stamp names (CL-244), so the
    monitor rightly kept its baseline under the LIVE tree's git directory and
    the test read that as "in the tree". The expectation is now the same
    resolver's answer, so it holds in the live tree and in an export alike."""
    from adaptive_apex.governance import live_tree as LT
    return os.path.join(LT.home(str(root)), "append_only")


def test_the_estates_default_monitor_keeps_its_baseline_out_of_the_tree():
    mon = AppendOnlyMonitor()
    assert os.path.normcase(os.path.abspath(mon.base)) == \
        os.path.normcase(os.path.abspath(_expected_baseline(REPO)))
    common = git(LS._live_tree_of(str(REPO)), "rev-parse", "--git-common-dir").stdout.strip()
    assert os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(mon.base)))) \
        == "amos-live-stores"
    assert common, "the tree this one answers for must be a git working tree"


def test_cl587_plant_an_export_keeps_no_baseline_of_its_own(repo, tmp_path, monkeypatch):
    """RED plant (CL-587): run in a release export, the default monitor's
    baseline is the LIVE tree's, under the live tree's git directory, and
    never inside the export (which has no git directory to hold one)."""
    import json as _json
    export = tmp_path / "releases" / "r1"
    export.mkdir(parents=True)
    (export / "RELEASE.json").write_text(_json.dumps({"live_root": str(repo),
                                                      "excluded": ["data", "legend"]}),
                                         encoding="utf-8")
    monkeypatch.chdir(export)
    mon = AppendOnlyMonitor()
    base = os.path.normcase(os.path.abspath(mon.base))
    assert base == os.path.normcase(os.path.abspath(_expected_baseline(export)))
    assert base.startswith(os.path.normcase(str(repo / ".git")))
    assert not base.startswith(os.path.normcase(str(export)))


def test_cl587_twin_the_live_tree_keeps_its_baseline_under_its_own_git_dir(repo, monkeypatch):
    """GREEN twin: run in the live tree itself, the same expectation is the
    tree's own git directory, as before CL-587."""
    monkeypatch.chdir(repo)
    mon = AppendOnlyMonitor()
    base = os.path.normcase(os.path.abspath(mon.base))
    assert base == os.path.normcase(os.path.abspath(_expected_baseline(repo)))
    assert base.startswith(os.path.normcase(str(repo / ".git")))


# ------------------------------------------------------------------ the route
def test_safe_commit_untracks_a_live_store_and_keeps_the_file(repo):
    before = (repo / STORE).read_bytes()
    p = SC.plan(str(repo), [], untrack=[STORE])
    assert not p.reasons
    SC.land(str(repo), p, "untrack")
    SC.sync_index(str(repo), [STORE])
    assert git(repo, "ls-files", STORE).stdout == ""
    assert (repo / STORE).read_bytes() == before


def test_safe_commit_refuses_a_live_store_a_fixture_untrack_and_an_unclassified_path(repo):
    grow(repo)
    assert any("live store" in r for r in SC.plan(str(repo), [STORE]).reasons)
    assert any("--untrack is for" in r for r in
               SC.plan(str(repo), [], untrack=["data/backtests/f.csv"]).reasons)
    (repo / "data" / "odd").mkdir()
    (repo / "data/odd/thing.bin").write_bytes(b"x")
    assert any("no live_stores class rule" in r for r in
               SC.plan(str(repo), ["data/odd/thing.bin"]).reasons)


def test_daemon_manager_start_is_refused_by_the_guard(monkeypatch, repo, tmp_path):
    sys.path.insert(0, str(REPO / "scripts"))
    import daemon_manager as dm
    monkeypatch.setattr(dm, "ROOT", str(repo))
    monkeypatch.setattr(dm, "PID_DIR", str(tmp_path / "pids"))
    ES.take(str(repo), "2026-10-12", paths=[STORE])
    (repo / STORE).write_bytes(b'{"i":0}\n')
    spawned = []
    # a PROXY for daemon_manager's own `subprocess` name: patching Popen on
    # the real module broke the guard's git calls, and the guard (rightly)
    # failed open — found by this test's first run
    import types
    proxy = types.SimpleNamespace(**{k: getattr(subprocess, k) for k in dir(subprocess)
                                     if not k.startswith("__")})
    proxy.Popen = lambda *a, **k: spawned.append(a)
    monkeypatch.setattr(dm, "subprocess", proxy)
    out = dm.start("creation")
    assert "REFUSED by the live-store guard" in out and not spawned

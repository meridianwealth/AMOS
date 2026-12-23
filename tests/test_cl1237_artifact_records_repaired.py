"""F66 / CL-1237: a loss that git itself repaired is not a loss now, so one
repaired incident cannot hold `HC.arch.artifact_records` AMBER forever and
hide the genuine rewrites inside the same receipt. Planted on real throwaway
git repositories, as tests/test_artifact_records.py does.
"""

import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import artifact_records as AR


def _git(repo, *a):
    subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, env=git_env.scrubbed())


@pytest.fixture()
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "core.autocrlf", "false")
    (tmp_path / "artifacts").mkdir()
    return tmp_path


def _commit(repo, files, msg="c"):
    for rel, text in files.items():
        p = repo / rel
        if text is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True,
                          text=True, env=git_env.scrubbed()).stdout.strip()


REAL = {f"artifacts/r{i}.json": f'{{"verdict": "GREEN", "i": {i}}}' for i in range(4)}


def _incident_then_repair(repo):
    """fb81af0c's shape: one commit deletes records and adds junk; the next
    restores the records byte for byte and removes the junk."""
    _commit(repo, dict(REAL), "records")
    bad = {k: None for k in REAL}
    bad.update({"artifacts/junk/a.json": "{}", "artifacts/junk/b.json": "{}"})
    inc = _commit(repo, bad, "base")
    fix = dict(REAL)
    fix.update({"artifacts/junk/a.json": None, "artifacts/junk/b.json": None})
    rep = _commit(repo, fix, "repair")
    return inc, rep


def test_plant_a_repaired_incident_reads_green_not_amber_forever(repo):
    """RED before CL-1237: 4 deletions + 2 junk removals counted every night."""
    inc, rep = _incident_then_repair(repo)
    ch = AR.committed_changes(str(repo), cut=None)
    assert len(AR.losses(ch)) == 6
    r = AR.receipt_from("2026-12-23", ch, [])
    assert r.outcome == "GREEN", r.detail
    assert "6 after it REPAIRED" in r.detail
    assert all(c.repaired for c in AR.losses(ch))


def test_twin_a_genuine_rewrite_after_the_repair_is_still_raised_alone(repo):
    _incident_then_repair(repo)
    sha = _commit(repo, {"artifacts/r0.json": '{"verdict": "RED", "i": 0}'}, "rerun")
    ch = AR.committed_changes(str(repo), cut=None)
    r = AR.receipt_from("2026-12-23", ch, [])
    assert r.outcome == "AMBER"
    assert "1 committed record(s) rewritten or deleted after the census" in r.detail
    assert sha[:9] in r.detail


def test_twin_a_real_record_added_then_deleted_is_not_an_incidents_junk(repo):
    """Rule 3 needs the adding commit to be a REPAIRED incident: a record a
    normal commit added and a later commit deleted stays a loss."""
    _commit(repo, {"artifacts/keep.json": "1"})
    _commit(repo, {"artifacts/real.json": '{"v": 1}'}, "a real record")
    _commit(repo, {"artifacts/real.json": None}, "deleted")
    ch = AR.committed_changes(str(repo), cut=None)
    assert [c.verdict for c in AR.losses(ch)] == ["DELETED"]
    assert AR.losses(ch)[0].repaired == ""
    assert AR.receipt_from("2026-12-23", ch, []).outcome == "AMBER"


def test_twin_a_partial_repair_keeps_the_unrestored_record_and_the_junk_raised(repo):
    _commit(repo, dict(REAL), "records")
    bad = {k: None for k in REAL}
    bad["artifacts/junk/a.json"] = "{}"
    _commit(repo, bad, "base")
    fix = {k: v for k, v in REAL.items() if k != "artifacts/r3.json"}
    fix["artifacts/junk/a.json"] = None
    _commit(repo, fix, "half a repair")
    lost = {c.path: c.repaired for c in AR.losses(AR.committed_changes(str(repo), cut=None))}
    assert lost["artifacts/r3.json"] == ""
    assert lost["artifacts/junk/a.json"] == ""          # its adder was not wholly repaired here
    assert all(lost[k] for k in REAL if k != "artifacts/r3.json")


def test_a_rewrite_reverted_is_repaired_and_its_revert_is_not_a_second_loss(repo):
    _commit(repo, {"artifacts/mc_a.json": '{"v": "GREEN"}'})
    bad = _commit(repo, {"artifacts/mc_a.json": '{"v": "RED"}'}, "rerun")
    rev = _commit(repo, {"artifacts/mc_a.json": '{"v": "GREEN"}'}, "revert")
    lost = {c.where: c.repaired for c in AR.losses(AR.committed_changes(str(repo), cut=None))}
    assert set(lost) == {bad, rev}
    assert lost[bad].startswith("restored by " + rev[:9])
    assert lost[rev].startswith("restores the loss in " + bad[:9])
    assert AR.receipt_from("2026-12-23", AR.committed_changes(str(repo), cut=None), []).outcome == "GREEN"


def test_a_restored_record_lost_again_later_is_raised_for_the_later_loss(repo):
    _incident_then_repair(repo)
    later = _commit(repo, {"artifacts/r1.json": None}, "deleted again")
    ch = AR.committed_changes(str(repo), cut=None)
    unrep = [c for c in AR.losses(ch) if not c.repaired]
    assert [(c.where, c.path) for c in unrep] == [(later, "artifacts/r1.json")]


def test_the_repair_reading_can_be_switched_off_for_a_measurement(repo):
    _incident_then_repair(repo)
    raw = AR.committed_changes(str(repo), cut=None, repairs=False)
    assert len(AR.losses(raw)) == 6 and not any(c.repaired for c in raw)
    assert AR.receipt_from("2026-12-23", raw, []).outcome == "AMBER"

"""F280 / CL-1129 (R-CL1129-1, O3, PROVISIONAL): G4 refuses a push range that ADDS the live IBKR account id, in
a patch line or a commit message, and never prints it.

The row (vault `05-build/open-items.md`): the live account id sits in clear text in tracked files of a repository
whose GitHub mirror is public, and nothing in the estate notices. `backup.py` already refused to push the evidence
branch for holding account-number-shaped strings, while G4's rules matched none. Research and the four steps:
research/R-CL1129-account-id-public-tree.md. Every value here is SYNTHETIC; the live value is only ever read from
the config and compared, never written.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B
from adaptive_apex.governance import git_env

ROOT = Path(__file__).resolve().parents[1]
SYN = "U76543210"
OTHER = "U11223344"
MARK = B._COMMIT_MARK


def _patch(added=(), removed=(), path="notes/n.md"):
    lines = [f"{MARK}{'a' * 40}", f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}",
             f"@@ -1,{len(removed)} +1,{len(added)} @@"]
    return "\n".join(lines + ["-" + x for x in removed] + ["+" + x for x in added]) + "\n"


def _sha(v):
    return hashlib.sha256(v.encode()).hexdigest()


# ------------------------------------------------------------------ the plant and its twin
def test_plant_an_added_line_carrying_the_private_value_is_a_private_id_hit():
    """RED before the build: G4 had no rule that knew the account id, so this added line passed.
    F280 / CL-1638: the hit carries no digest ("") where it carried sha256(value), which is reversible."""
    hits = B.scan_patch_hits(_patch(added=[f'  account_id: "{SYN}"']), private=(SYN,))
    assert [(h.kind, h.path, h.line, h.value_sha256) for h in hits] == \
        [("private_id", "notes/n.md", 1, "")]


def test_twin_removed_masked_and_other_values_are_not_hits():
    """GREEN twin on the same path: a removal publishes nothing new, a masked form is the masking rule's own
    spelling, and a different value is not the armed one."""
    for text in (_patch(removed=[f"was {SYN}"], added=["now gone"]),
                 _patch(added=["account U****" + SYN[-4:]]),
                 _patch(added=[f"fixture {OTHER}"])):
        assert [h for h in B.scan_patch_hits(text, private=(SYN,)) if h.kind.startswith("private_id")] == []


def test_unarmed_scan_is_unchanged():
    """No `private` argument: the scan is the one before the build (the replays of other rows' gates)."""
    assert B.scan_patch_hits(_patch(added=[SYN])) == []
    assert B.scan_added_lines(_patch(added=[SYN])) == []
    assert B.scan_added_lines(_patch(added=[SYN]), private=(SYN,)) == [("private_id", "notes/n.md")]


def test_a_commit_message_carrying_the_value_is_a_message_hit():
    text = f"{MARK}{'b' * 40}\nprobe on {SYN} recorded\n\n{MARK}{'c' * 40}\nclean message\n"
    hits = B.scan_message_hits(text, private=(SYN,))
    # F280 / CL-1638: no digest of the value ("" where sha256(value) stood; reversible at 10^8 candidates)
    assert [(h.commit, h.kind, h.value_sha256) for h in hits] == [("b" * 40, "private_id_message", "")]
    assert B.scan_message_hits(text) == []


# ------------------------------------------------------------------ where the value is read
def test_private_values_reads_the_config_and_the_environment(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "system.yaml").write_text(f'ibkr:\n  account_id: "{SYN}"\n', encoding="utf-8")
    assert B.private_values(str(tmp_path), env={}) == (SYN,)
    assert B.private_values(str(tmp_path), env={"IBKR_ACCOUNT_ID": OTHER}) == (SYN, OTHER)
    assert B.private_values(str(tmp_path), env={"IBKR_ACCOUNT_ID": SYN}) == (SYN,)


def test_private_values_arms_nothing_on_null_short_or_unreadable(tmp_path):
    assert B.private_values(str(tmp_path), env={}) == ()
    (tmp_path / "config").mkdir()
    cfg = tmp_path / "config" / "system.yaml"
    cfg.write_text("ibkr:\n  account_id: null\n", encoding="utf-8")
    assert B.private_values(str(tmp_path), env={}) == ()
    cfg.write_text('ibkr:\n  account_id: "U1"\n', encoding="utf-8")
    assert B.private_values(str(tmp_path), env={"IBKR_ACCOUNT_ID": "  "}) == ()
    cfg.write_text("ibkr: [unclosed\n", encoding="utf-8")
    assert B.private_values(str(tmp_path), env={"IBKR_ACCOUNT_ID": SYN}) == (SYN,)


# ------------------------------------------------------------------ the guard, end to end
def _git(d, *a):
    return git_env.run_scratch(["git", "-C", str(d), *a], env=git_env.scrubbed(), text=True)


def _rm(p):
    def onerr(func, q, _exc):
        os.chmod(q, stat.S_IWRITE)
        func(q)
    shutil.rmtree(p, onerror=onerr)


@pytest.fixture
def world(tmp_path):
    d, bare = tmp_path / "w", tmp_path / "r.git"
    _git(tmp_path, "init", "-q", "--bare", str(bare))
    _git(tmp_path, "init", "-q", "-b", "main", str(d))
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(d, "config", k, v)
    (d / "config").mkdir()
    (d / "config" / "system.yaml").write_text(f'ibkr:\n  account_id: "{SYN}"\n', encoding="utf-8")
    _git(d, "add", "config/system.yaml")
    _git(d, "commit", "-qm", "init")
    _git(d, "remote", "add", "origin", str(bare))
    _git(d, "push", "-q", "origin", "main")
    rh = _git(d, "rev-parse", "HEAD").stdout.strip()
    yield d, bare, rh


def _commit(d, rel, body, msg):
    (d / rel).parent.mkdir(parents=True, exist_ok=True)
    (d / rel).write_text(body, encoding="utf-8")
    _git(d, "add", rel)
    _git(d, "commit", "-qm", msg)


def _guard(d, bare, rh, **kw):
    t = B.Target("w", str(d), "origin", str(bare), "refs/heads/main")
    return B.guard(str(d), t, rh, allowed=[t], fsck=False, **kw)


def test_guard_refuses_a_range_adding_the_value_in_a_file(world):
    d, bare, rh = world
    _commit(d, "notes/a.md", f"measured on account {SYN}\n", "a note")
    g = _guard(d, bare, rh, env={})
    assert g.private_ids_armed == 1
    assert g.secret and any("private_id" in f.why for f in g.findings)
    assert not any(SYN in f.why for f in g.findings)


def test_guard_refuses_a_range_carrying_the_value_only_in_a_message(world):
    d, bare, rh = world
    _commit(d, "notes/b.md", "nothing private\n", f"probe on {SYN}")
    g = _guard(d, bare, rh, env={})
    assert any("private_id_message" in f.why for f in g.findings)
    assert not any(SYN in f.why for f in g.findings)


def test_guard_passes_a_clean_range_and_reports_its_arming(world):
    d, bare, rh = world
    _commit(d, "notes/c.md", "masked U****" + SYN[-4:] + " only\n", "clean")
    g = _guard(d, bare, rh, env={})
    assert g.ok and g.private_ids_armed == 1


def test_guard_disarmed_is_the_mechanism_before_the_build(world):
    """The planted control: `private=()` passes the range the armed guard refuses, and reports 0 armed."""
    d, bare, rh = world
    _commit(d, "notes/a.md", f"measured on account {SYN}\n", "a note")
    g = _guard(d, bare, rh, private=())
    assert g.ok and g.private_ids_armed == 0


def test_guard_stays_armed_from_the_environment_when_the_config_holds_none(world):
    d, bare, rh = world
    (d / "config" / "system.yaml").write_text("ibkr:\n  account_id: null\n", encoding="utf-8")
    _commit(d, "notes/a.md", f"account {OTHER}\n", "a note")
    g = _guard(d, bare, rh, env={"IBKR_ACCOUNT_ID": OTHER})
    assert g.private_ids_armed == 1 and g.secret


def test_guard_range_is_opt_in(world):
    d, bare, rh = world
    _commit(d, "notes/a.md", f"account {SYN}\n", "a note")
    lh = _git(d, "rev-parse", "HEAD").stdout.strip()
    assert not any("private_id" in f.why for f in B.guard_range(str(d), rh, lh))
    assert any("private_id" in f.why for f in B.guard_range(str(d), rh, lh, private=(SYN,)))


# ------------------------------------------------------------------ the tree, as committed
def test_no_code_script_test_or_tool_file_carries_the_live_value():
    """The text-only occurrences were respelled masked (R-CL1129-1 3.1). The records (ledger, history,
    artifacts) are append-only and are not read here. The value is compared, never printed."""
    vals = B.private_values(str(ROOT), env={})
    if not vals:
        pytest.skip("no live value is held in config/system.yaml: nothing to compare")
    out = []
    for v in vals:
        r = subprocess.run(["git", "-C", str(ROOT), "grep", "-l", "-F", v, "--",
                            "adaptive_apex", "scripts", "tests", "tools"],
                           capture_output=True, text=True, env=git_env.scrubbed())
        out += r.stdout.split()
    assert out == [], f"{len(out)} tracked file(s) carry the live value (paths only): {out}"

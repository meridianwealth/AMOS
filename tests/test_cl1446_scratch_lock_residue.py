"""F118 / CL-1446: a scratch git retry that ran into the lock its OWN failed attempt left behind.

Measured 2026-12-11 on Git for Windows 2.53.0 (research/R-CL1446-scratch-lock-residue.md section 8): when
something holds `.git/config.lock` (or `.git/index.lock`) as git takes it, git fails with a held-file text
`run_scratch` retries ("Permission denied", "unable to write new index file"), cannot remove its own lock,
and says so: "warning: unable to unlink '<path>.lock': Invalid argument" (40 of 40 trials). The lock then
STAYS, so every retry fails "could not lock config file <path>: File exists" (or "Unable to create
'<path>.lock': File exists.") until it is removed (3 of 3 attempts over 2 s; removing it healed at once).
That is the crash of research/cl1423/gate_run_20261211_crash1.txt line 56: "after 2 attempt(s), not
transient".

The PLANTS drive `run_scratch` with a stand-in git (a short Python script) that prints exactly those texts,
because a real residue needs a thread racing git for the lock. The TWINS use real git where they can: a lock
git did NOT name as its own is never removed and never retried (CL-550's differential (b): a second git in
the same repository).
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env

FAKE_GIT = r'''
import os, sys
a = sys.argv[1:]
d = a[a.index("-C") + 1]
mode = os.environ["FAKE_MODE"]
calls = os.path.join(d, "calls")
n = int(open(calls).read()) if os.path.exists(calls) else 0
open(calls, "w").write(str(n + 1))
os.chdir(d)
name = "index.lock" if mode == "index" else "config.lock"
lock = os.path.join(d, ".git", name)
shown = (".git/" + name) if os.environ.get("FAKE_RELATIVE") else lock.replace(os.sep, "/")
if n == 0 and mode != "foreign":
    open(lock, "w").close()
    sys.stderr.write("warning: unable to unlink '%s': Invalid argument\n" % shown)
    if mode == "index":
        sys.stderr.write("fatal: unable to write new index file\n")
    else:
        sys.stderr.write("error: could not write config file %s: Permission denied\n" % shown[:-5])
        sys.stderr.write("fatal: could not set 'core.repositoryformatversion' to '0'\n")
    sys.exit(128)
if os.path.exists(lock):
    if mode == "index":
        sys.stderr.write("fatal: Unable to create '%s': File exists.\n" % shown)
    else:
        sys.stderr.write("error: could not lock config file %s: File exists\n" % shown[:-5])
        sys.stderr.write("fatal: could not set 'core.repositoryformatversion' to '0'\n")
    sys.exit(128)
sys.exit(0)
'''


@pytest.fixture()
def scratch():
    d = Path(tempfile.mkdtemp(prefix="c1446_"))
    (d / ".git").mkdir()
    fake = d.parent / f"{d.name}_fakegit.py"
    fake.write_text(FAKE_GIT, encoding="utf-8")
    yield d, fake
    shutil.rmtree(d, ignore_errors=True)
    fake.unlink(missing_ok=True)


def _run(d, fake, mode, *, relative=False, sleep=None, log=None):
    env = dict(os.environ, FAKE_MODE=mode)
    if relative:
        env["FAKE_RELATIVE"] = "1"
    return git_env.run_scratch([sys.executable, str(fake), "-C", str(d), "init"], env=env,
                               delays=(0.0, 0.0, 0.0, 0.0), sleep=sleep or (lambda s: None),
                               log=log or io.StringIO())


def _calls(d) -> int:
    return int((d / "calls").read_text())


# ---------------------------------------------------------------------------------------------- plants (RED)

def test_plant_config_lock_left_by_our_own_failed_attempt_is_removed_and_the_retry_lands(scratch):
    """CL-1446 as it crashed mc_cl1423: attempt 1 held-file, git names its own config.lock; the retry lands."""
    d, fake = scratch
    r = _run(d, fake, "config")
    assert r.returncode == 0
    assert _calls(d) == 2
    assert not (d / ".git" / "config.lock").exists()


def test_plant_index_lock_left_by_our_own_failed_attempt_is_removed_and_the_retry_lands(scratch):
    """The same residue behind CL-550's own retried text: "unable to write new index file", then
    "index.lock': File exists." -- the retry CL-550 built defeats itself without this."""
    d, fake = scratch
    r = _run(d, fake, "index")
    assert r.returncode == 0
    assert _calls(d) == 2
    assert not (d / ".git" / "index.lock").exists()


def test_plant_a_relative_lock_path_resolves_against_the_dash_C_directory(scratch):
    """git prints the path as it computed it; a relative one is relative to `-C`, not to our cwd."""
    d, fake = scratch
    r = _run(d, fake, "config", relative=True)
    assert r.returncode == 0
    assert not (d / ".git" / "config.lock").exists()


def test_plant_each_retry_and_each_removal_is_written_with_gits_own_text(scratch):
    """Never silent: the retry line carries git's stderr, and the removal names the lock it removed."""
    d, fake = scratch
    log = io.StringIO()
    _run(d, fake, "config", log=log)
    text = log.getvalue()
    assert "unable to unlink" in text
    assert "SCRATCH GIT RESIDUE" in text and "config.lock" in text


# ---------------------------------------------------------------------------------------------- twins (GREEN)

def test_twin_a_lock_git_did_not_name_as_its_own_is_never_removed_or_retried(scratch):
    """A lock present before the call (another git, or a crash) is CL-550's differential (b): refused at
    once, left in place."""
    d, fake = scratch
    lock = d / ".git" / "config.lock"
    lock.write_text("")
    with pytest.raises(git_env.ScratchGitError) as e:
        _run(d, fake, "foreign")
    assert e.value.attempts == 1 and not e.value.transient
    assert lock.exists()


def test_twin_real_git_with_a_foreign_index_lock_is_refused_at_once_and_the_lock_kept():
    d = Path(tempfile.mkdtemp(prefix="c1446r_"))
    try:
        subprocess.run(["git", "init", "-q", "-b", "main", str(d)], env=git_env.scratch_env(d), check=True, capture_output=True)
        (d / "f.txt").write_text("x\n")
        lock = d / ".git" / "index.lock"
        lock.write_text("")
        with pytest.raises(git_env.ScratchGitError) as e:
            git_env.run_scratch(["git", "-C", str(d), "add", "f.txt"], env=git_env.scratch_env(d), delays=(0.0,) * 4,
                                sleep=lambda s: None, log=io.StringIO())
        assert e.value.attempts == 1 and not e.value.transient
        assert "File exists" in str(e.value)
        assert lock.exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


@pytest.mark.skipif(os.name != "nt", reason="a held file refuses removal only on Windows")
def test_plant_a_residue_still_held_spends_the_retries_and_raises_transient(scratch):
    """If the holder keeps the lock, removal fails, every retry meets it, and the call raises TRANSIENT
    (read ERROR / ENV by a gate) with the lock left in place -- never a crash read "not transient"."""
    d, fake = scratch
    lock = d / ".git" / "config.lock"
    holder = {}

    def sleep(_s):
        if "h" not in holder and lock.exists():
            holder["h"] = open(lock, "rb")  # Python opens without FILE_SHARE_DELETE: removal is refused

    try:
        with pytest.raises(git_env.ScratchGitError) as e:
            _run(d, fake, "config", sleep=sleep)
        assert e.value.transient and e.value.attempts == 5
        assert lock.exists()
    finally:
        if "h" in holder:
            holder["h"].close()


def test_twin_only_a_dot_lock_path_named_in_an_unlink_warning_is_ever_removed(tmp_path):
    """The residue reader takes git's unlink warning for a `.lock` file and nothing else."""
    other = tmp_path / "code.py"
    other.write_text("x")
    text = (f"warning: unable to unlink '{other.as_posix()}': Invalid argument\n"
            f"warning: unable to unlink '{(tmp_path / '.git' / 'index.lock').as_posix()}': Invalid argument\n")
    got = git_env.own_lock_residue(text, None)
    assert got == [os.fspath(tmp_path / ".git" / "index.lock")]

"""F177 / CL-702: a store archived losslessly, published whole, never over an existing archive, and
proven against its source (adaptive_apex/governance/store_archive.py; PROVISIONAL, R-CL702-1 asked).

Plants are the gate's (scripts/mc_cl702_store_archive.py, pre-registered at 9032827f) on the shipped
module; the twin is a healthy store, byte-exact back. Each test fails on the commit before the build,
where the module does not exist."""
import hashlib
import os

import pytest

from adaptive_apex.governance import store_archive as SA


def _store(d, files):
    os.makedirs(d, exist_ok=True)
    for n, b in files.items():
        with open(os.path.join(d, n), "wb") as f:
            f.write(b)
    return str(d)


HEALTHY = {
    "decisions.jsonl": b'{"a": 1}\r\n' * 500 + b'{"b": 2}\n' * 300 + b'{"torn": ' + b'{"c": 3}\n' + b"tail-no-newline",
    "entries.jsonl": b'{"e": 1}\n' * 1900,
    "empty.jsonl": b"",
}


def _arch(src):
    return SA.archive(src, taken_on="2026-12-02", source_rel="artifacts/x", why="test")


def test_twin_a_healthy_store_comes_back_byte_exact_from_a_published_archive(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    dest = SA.publish(str(tmp_path / "arch"), frames, man)
    man2, fr2 = SA.load(dest)
    assert SA.verify(man2, fr2, source=src) == []
    for n, b in HEALTHY.items():
        assert man2["files"][n]["sha256_src"] == hashlib.sha256(b).hexdigest()
        assert man2["files"][n]["bytes"] == len(b)
    assert man2["taken_on"] == "2026-12-02" and man2["source"] == "artifacts/x"


def test_plant_p4_a_truncated_frame_is_caught(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    frames["decisions.jsonl"] = frames["decisions.jsonl"][:-7]
    assert SA.verify(man, frames, source=src)


def test_plant_p5_a_flipped_frame_byte_is_caught(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    b = bytearray(frames["entries.jsonl"]); b[len(b) // 2] ^= 0x10
    frames["entries.jsonl"] = bytes(b)
    assert SA.verify(man, frames, source=src)


def test_plant_p7_a_file_left_out_of_the_archive_is_caught_against_the_source(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    del frames["entries.jsonl"]; del man["files"]["entries.jsonl"]
    assert SA.verify(man, frames, source=src) == ["source and manifest name different files"]


def test_plant_p1_bytes_altered_before_hashing_are_caught_only_against_the_source(tmp_path):
    """An archiver that normalised CRLF agrees with its OWN manifest; only the source catches it."""
    src = _store(tmp_path / "src", HEALTHY)
    alt = _store(tmp_path / "alt", {n: b.replace(b"\r\n", b"\n") for n, b in HEALTHY.items()})
    frames, man = _arch(alt)
    assert SA.verify(man, frames) == []
    assert any("differ from the source" in w for w in SA.verify(man, frames, source=src))


def test_plant_p6_a_source_that_changes_while_read_is_refused(tmp_path, monkeypatch):
    src = _store(tmp_path / "src", HEALTHY)
    real = SA._stat
    calls = {"n": 0}

    def moving(p):
        calls["n"] += 1
        if calls["n"] == 2:
            with open(p, "ab") as f:
                f.write(b'{"late": 1}\n')
        return real(p)
    monkeypatch.setattr(SA, "_stat", moving)
    with pytest.raises(SA.Refused):
        _arch(src)


def test_plant_p8_an_archive_is_never_written_over(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    dest = SA.publish(str(tmp_path / "arch"), frames, man)
    before = {fn: open(os.path.join(dest, fn), "rb").read() for fn in os.listdir(dest)}
    with pytest.raises(SA.Refused):
        SA.publish(dest, frames, man)
    assert {fn: open(os.path.join(dest, fn), "rb").read() for fn in os.listdir(dest)} == before


def test_the_source_is_never_written(tmp_path):
    src = _store(tmp_path / "src", HEALTHY)
    stats = {n: os.stat(os.path.join(src, n)).st_mtime_ns for n in HEALTHY}
    frames, man = _arch(src)
    SA.publish(str(tmp_path / "arch"), frames, man)
    assert {n: os.stat(os.path.join(src, n)).st_mtime_ns for n in HEALTHY} == stats
    assert sorted(os.listdir(src)) == sorted(HEALTHY)


# --- R-CL702-1 RULED option (1), addendum 1539: the restore is proven from a fresh clone of the
# remote (tools/store_archive.py remote-verify over backup.remote_drill). A local bare repository
# stands in for the remote; the plants are a remote that holds altered archive bytes and a remote
# that never received the commit. Each fails before this build, where the verb does not exist.

import json
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _git(cwd, *args):
    from adaptive_apex.governance import git_env
    env = git_env.scratch_env(cwd, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                              GIT_COMMITTER_EMAIL="t@t")
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _remote_world(tmp_path, alter=None, push=True):
    """A source store, its archive committed in a work repo, pushed (or not) to a bare remote."""
    src = _store(tmp_path / "src", HEALTHY)
    frames, man = _arch(src)
    if alter:
        frames = dict(frames); frames[alter] = frames[alter][:-5]          # the remote's bytes are bad
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", str(remote))
    _git(tmp_path, "init", "-q", "-b", "trunk", str(work))
    _git(work, "config", "core.autocrlf", "false")
    _git(work, "commit", "-q", "--allow-empty", "-m", "base")
    SA.publish(str(work / "artifacts" / "arch"), frames, man)
    _git(work, "add", "artifacts")
    _git(work, "commit", "-q", "-m", "archive")
    commit = _git(work, "rev-parse", "HEAD")
    _git(work, "push", "-q", str(remote), "HEAD:refs/heads/trunk" if push else "HEAD~1:refs/heads/trunk")
    return src, str(remote), commit


def _remote_verify(tmp_path, src, remote, commit):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "store_archive.py"), "remote-verify",
                        remote, "refs/heads/trunk", commit, "artifacts/arch", "--source", src,
                        "--scratch", str(tmp_path / "scratch")],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT, timeout=300)
    return r.returncode, json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout + r.stderr


def test_twin_remote_restore_a_pushed_archive_restores_byte_exact_from_a_fresh_clone(tmp_path):
    src, remote, commit = _remote_world(tmp_path)
    rc, out = _remote_verify(tmp_path, src, remote, commit)
    assert rc == 0, out
    assert out["holds"] and out["clone_ok"] and out["files"] == len(HEALTHY)
    assert out["source_bytes"] == sum(len(b) for b in HEALTHY.values())


def test_plant_remote_restore_altered_bytes_on_the_remote_are_caught(tmp_path):
    src, remote, commit = _remote_world(tmp_path, alter="decisions.jsonl")
    rc, out = _remote_verify(tmp_path, src, remote, commit)
    assert rc == 1, out
    assert any("decisions.jsonl" in w for w in out["why"])


def test_plant_remote_restore_a_commit_the_remote_never_received_is_caught(tmp_path):
    src, remote, commit = _remote_world(tmp_path, push=False)
    rc, out = _remote_verify(tmp_path, src, remote, commit)
    assert rc == 1, out
    assert not out["clone_ok"] and not out["holds"]

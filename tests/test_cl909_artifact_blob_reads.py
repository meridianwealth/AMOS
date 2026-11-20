"""F118 / CL-909 — `HC.arch.artifact_records` reads its blobs through ONE git process.

THE GAP, NAMED (R3). The nightly's artifact-records question started one `git show`
per blob: two for every changed record in HEAD's history and one for every record
that differs on disk. Measured on this tree on 2026-11-20
(`research/R-CL909-nightly-smoke-budget.md`): 4,973 of the nightly's 5,072 process
starts, and 551 of a profiled run's 1,092 s. A process start on this machine costs
more the busier the machine is, so the nightly's run time, and the smoke test that
runs it under a budget, moved with load.

The plant: the number of git processes the question starts must not grow with the
number of records it reads. The twin: every verdict equals the one a per-blob
`git show` gives on the same repository.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import artifact_records as AR
from adaptive_apex.health.checkers.architecture import record_change


def _git(repo, *a):
    # the fixture's own scratch git: a held index under load is retried, never read as a verdict (CL-550)
    git_env.run_scratch(["git", *a], cwd=repo, env=git_env.scrubbed())


def _commit(repo, files, msg="c"):
    for rel, data in files.items():
        p = repo / rel
        if data is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data if isinstance(data, bytes) else data.encode())
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)


def _estate(tmp_path, n):
    """A repository whose history rewrites `n` records, deletes one, and whose working
    tree rewrites `n` more and deletes one."""
    repo = tmp_path / f"r{n}"
    repo.mkdir()
    _git(repo, "init", "-q")
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(repo, "config", k, v)
    first = {f"artifacts/g{i}/rec.json": f'{{"run": {i}}}\n' for i in range(n)}
    first.update({f"artifacts/w{i}.md": f"line {i}\n" for i in range(n)})
    first["artifacts/gone.json"] = "[1]\n"
    first["artifacts/gone_on_disk.json"] = "[2]\n"
    _commit(repo, first, "base")
    for i in range(n):
        _commit(repo, {f"artifacts/g{i}/rec.json": f'{{"run": "rewritten {i}"}}\n'}, f"rewrite {i}")
    _commit(repo, {"artifacts/gone.json": None}, "delete")
    for i in range(n):
        (repo / f"artifacts/w{i}.md").write_bytes(f"other {i}\n".encode())
    (repo / "artifacts/gone_on_disk.json").unlink()
    return repo


def _count_git_starts(monkeypatch, fn):
    started = []
    real_run, real_popen = subprocess.run, subprocess.Popen

    class CountingPopen(real_popen):
        def __init__(self, args, *a, **k):
            started.append(list(args))
            super().__init__(args, *a, **k)

    monkeypatch.setattr(AR.subprocess, "Popen", CountingPopen)
    try:
        out = fn()
    finally:
        monkeypatch.setattr(AR.subprocess, "Popen", real_popen)
    assert AR.subprocess.run is real_run
    return len(started), out


def test_the_question_starts_the_same_number_of_git_processes_however_many_records_it_reads(
        tmp_path, monkeypatch):
    def ask(repo):
        return _count_git_starts(
            monkeypatch, lambda: AR.artifact_records_receipt("2026-11-20", str(repo)))

    few, (receipt_few, changes_few) = ask(_estate(tmp_path, 3))
    many, (receipt_many, changes_many) = ask(_estate(tmp_path, 12))
    assert receipt_few.outcome == receipt_many.outcome == "AMBER"
    assert len(changes_many) - len(changes_few) == 18          # 9 more commits, 9 more on disk
    assert many == few, (f"{few} git processes for {len(changes_few)} changes and {many} for "
                         f"{len(changes_many)}: the question starts a process per record")


def _show(repo, rev, path):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=repo, capture_output=True,
                       env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else None


def test_every_verdict_equals_the_one_a_per_blob_git_show_gives(tmp_path):
    repo = _estate(tmp_path, 4)
    committed = AR.committed_changes(str(repo), cut=None)
    working = AR.working_changes(str(repo))
    assert len(committed) == 5 and len(working) == 5
    for c in committed:
        old = _show(repo, f"{c.where}^", c.path) or b""
        new = _show(repo, c.where, c.path)
        assert (c.verdict, c.detail) == record_change(old, new, c.path), c
    for c in working:
        disk = repo / c.path
        new = disk.read_bytes() if disk.exists() else None
        assert (c.verdict, c.detail) == record_change(_show(repo, "HEAD", c.path) or b"", new, c.path), c
    assert sorted(c.verdict for c in committed) == ["DELETED"] + ["REWRITE"] * 4
    assert sorted(c.verdict for c in working) == ["DELETED"] + ["REWRITE"] * 4


def test_a_large_record_an_empty_one_and_bytes_that_are_not_text_are_read_whole(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
        _git(repo, "config", k, v)
    big = (b"row of a record that is longer than one pipe buffer\n" * 60000)        # about 3 MB
    raw = bytes(range(256)) * 40 + b"\n\n\x00\n"
    _commit(repo, {"artifacts/big.jsonl": big, "artifacts/empty.json": b"", "artifacts/raw.bin": raw,
                   "artifacts/name with space.md": "a\n"}, "base")
    _commit(repo, {"artifacts/big.jsonl": big + b"one more row\n", "artifacts/empty.json": b"[]\n",
                   "artifacts/raw.bin": raw + b"\x01", "artifacts/name with space.md": "a\nb\n"}, "append")
    changes = {c.path: c for c in AR.committed_changes(str(repo), cut=None)}
    assert {p: c.verdict for p, c in changes.items()} == {
        "artifacts/big.jsonl": "APPEND", "artifacts/empty.json": "APPEND",
        "artifacts/raw.bin": "APPEND", "artifacts/name with space.md": "APPEND"}
    assert changes["artifacts/big.jsonl"].detail == f"+13 bytes after the committed {len(big)}"
    assert changes["artifacts/raw.bin"].detail == f"+1 bytes after the committed {len(raw)}"


def test_a_reader_whose_git_dies_is_an_error_and_never_an_empty_record(tmp_path, monkeypatch):
    repo = _estate(tmp_path, 2)
    real_popen = subprocess.Popen

    class DyingPopen(real_popen):
        def __init__(self, args, *a, **k):
            if list(args)[:3] == ["git", "cat-file", "--batch"]:
                args = ["git", "--version"]                      # answers one line and exits
            super().__init__(args, *a, **k)

    monkeypatch.setattr(AR.subprocess, "Popen", DyingPopen)
    receipt, changes = AR.artifact_records_receipt("2026-11-20", str(repo))
    assert receipt.outcome == "ERROR" and changes == []
    with pytest.raises((RuntimeError, OSError)):
        AR.committed_changes(str(repo), cut=None)

"""F118 / CL-449: the release-model gate's own scratch-repository failure
reads ERROR with git's message kept, never a RED release model."""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

from adaptive_apex.governance import release_gates as RG

GATE = Path(__file__).resolve().parents[1] / "scripts" / "mc_cl244_release_model.py"


def _gate():
    spec = importlib.util.spec_from_file_location("mc_cl244_under_test", GATE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plant_git_add_failing_in_the_scratch_repo_exits_the_harness_code_with_gits_message(tmp_path, monkeypatch, capsys):
    m = _gate()
    real = subprocess.run

    def run(cmd, *a, **k):
        if isinstance(cmd, list) and cmd[:1] == ["git"] and "add" in cmd:
            return subprocess.CompletedProcess(cmd, 128, "" if k.get("text") else b"",
                                               "fatal: planted index.lock" if k.get("text") else b"fatal: planted index.lock")
        return real(cmd, *a, **k)
    monkeypatch.setattr(m.subprocess, "run", run)
    record = tmp_path / "rec.json"
    rc = m.main(["--record", str(record)])
    out = capsys.readouterr().out
    assert rc == RG.HARNESS_ERROR_RC
    assert RG.read_run({"rc": rc}) == RG.ERROR
    assert "VERDICT ERROR" in out and "fatal: planted index.lock" in out and "exited 128" in out
    assert not record.exists()


def test_twin_a_failing_git_outside_the_harness_is_not_swallowed(tmp_path):
    """The helper raises only on a non-zero git; a zero exit returns stdout."""
    m = _gate()
    repo = tmp_path / "r"
    repo.mkdir()
    assert m._git(repo, "init", "-q") == ""
    try:
        m._git(repo, "rev-parse", "HEAD")
    except m.HarnessFailed as exc:
        assert "exited" in str(exc) and "rev-parse" in str(exc)
    else:
        raise AssertionError("rev-parse HEAD in an empty repo should fail")

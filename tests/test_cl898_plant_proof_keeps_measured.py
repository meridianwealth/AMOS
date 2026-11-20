"""CL-898 (F24): a gate's own proof run may not remove a measurement from its artifact.

THE GAP. `scripts/mc_family_collinearity.py` and `scripts/mc_fit_arms.py` each
write one artifact. The measured figures (the `real` block) are written only by
a run that passes `--real`. Every other run wrote the artifact WITHOUT the
block, over the top of one that had it, and `--all-plants` re-invoked the gate
without the caller's `--artifact`. Measured 2026-11-20 on bacf89ae: one plant
proof left four tracked artifacts modified, 412 deletions each.

What the mechanism does that these checks do not require: it says, in the
artifact, that the block was CARRIED and from which run, so a carried figure
is never read as one this run measured.

Every test plants its own artifact under `tmp_path`. None reads a live store.
"""
from __future__ import annotations

import json
import sys

import pytest

import scripts.mc_family_collinearity as mfc
import scripts.mc_fit_arms as mfa

MEASURED = {"cache_dir": "data/cache", "rows": [{"label": "AMD", "pr": 4.48}]}


def _stub_record() -> dict:
    return {"worlds": ["w"], "notes": {"I1": "stub"}, "failed": [],
            "null_pass_rates": {}, "edge_means": {}}


def _plant(path, *, with_real: bool) -> None:
    body = {"seed": 7, "planted": [], "invariants": {}}
    if with_real:
        body["real"] = MEASURED
    path.write_text(json.dumps(body), encoding="utf-8")


def _run(module, monkeypatch, argv) -> int:
    monkeypatch.setattr(sys, "argv", ["gate"] + argv)
    return module.main()


@pytest.fixture
def fast_collinearity(monkeypatch):
    monkeypatch.setattr(mfc, "run_invariants", lambda seed: _stub_record())


@pytest.fixture
def fast_arms(monkeypatch):
    monkeypatch.setattr(mfa, "run_invariants",
                        lambda seed, worlds, select_on: _stub_record())
    monkeypatch.setattr(mfa, "reservation_check", lambda run_on: {
        "wrote": True, "idempotent": True,
        "refused_a_moved_boundary": True, "detail": "stub"})


# ---- the plant: a run with no --real over an artifact that holds a measurement
def test_collinearity_run_without_real_keeps_the_measured_block(
        tmp_path, monkeypatch, fast_collinearity):
    art = tmp_path / "a.json"
    _plant(art, with_real=True)
    assert _run(mfc, monkeypatch, ["--artifact", str(art)]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert after["real"] == MEASURED
    assert after["real_carried"]["from_seed"] == 7
    assert "did not" in after["real_carried"]["why"]


def test_fit_arms_run_without_real_keeps_the_measured_block(
        tmp_path, monkeypatch, fast_arms):
    art = tmp_path / "b.json"
    _plant(art, with_real=True)
    assert _run(mfa, monkeypatch, ["--artifact", str(art)]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert after["real"] == MEASURED
    assert after["real_carried"]["from_seed"] == 7


# ---- the twin: the same path, healthy. Nothing measured, nothing invented.
def test_a_run_over_an_artifact_with_no_measurement_carries_nothing(
        tmp_path, monkeypatch, fast_collinearity):
    art = tmp_path / "c.json"
    _plant(art, with_real=False)
    assert _run(mfc, monkeypatch, ["--artifact", str(art)]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert "real" not in after and "real_carried" not in after


def test_a_first_run_with_no_artifact_carries_nothing(
        tmp_path, monkeypatch, fast_collinearity):
    art = tmp_path / "d.json"
    assert _run(mfc, monkeypatch, ["--artifact", str(art)]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert "real" not in after and "real_carried" not in after


def test_a_run_that_measures_replaces_the_block_and_is_not_marked_carried(
        tmp_path, monkeypatch, fast_collinearity):
    art = tmp_path / "e.json"
    _plant(art, with_real=True)
    fresh = {"cache_dir": "data/cache", "rows": [{"label": "AMD", "pr": 4.5}]}
    monkeypatch.setattr(mfc, "real_measurement", lambda seed: fresh)
    monkeypatch.setattr(mfc, "print_real", lambda real: None)
    assert _run(mfc, monkeypatch, ["--artifact", str(art), "--real"]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert after["real"] == fresh
    assert "real_carried" not in after


def test_a_carried_block_keeps_naming_the_run_that_measured_it(
        tmp_path, monkeypatch, fast_collinearity):
    """Two runs with no --real in a row: the note still names the measuring run."""
    art = tmp_path / "f.json"
    _plant(art, with_real=True)
    assert _run(mfc, monkeypatch, ["--artifact", str(art), "--seed", "11"]) == 0
    assert _run(mfc, monkeypatch, ["--artifact", str(art), "--seed", "12"]) == 0
    after = json.loads(art.read_text(encoding="utf-8"))
    assert after["seed"] == 12
    assert after["real_carried"]["from_seed"] == 7


def test_an_unreadable_artifact_is_not_read_as_no_measurement(
        tmp_path, monkeypatch, fast_collinearity):
    """A torn artifact cannot say whether it held a measurement: refuse, write nothing."""
    art = tmp_path / "g.json"
    art.write_text('{"real": {"rows": [', encoding="utf-8")
    with pytest.raises(mfc.ArtifactUnreadable):
        _run(mfc, monkeypatch, ["--artifact", str(art)])
    assert art.read_text(encoding="utf-8") == '{"real": {"rows": ['


# ---- the plant proof's child runs carry every option the caller gave
@pytest.mark.parametrize("module, extra", [
    (mfc, []), (mfa, ["--worlds", "9"])])
def test_plant_proof_children_write_where_the_caller_said(
        tmp_path, monkeypatch, module, extra):
    art = tmp_path / "proof.json"
    seen = []

    class _Done:
        def __init__(self, code):
            self.returncode = code

    def _fake_run(argv, cwd=None):
        seen.append(list(argv))
        return _Done(1 if any(x.startswith("--plant-") for x in argv) else 0)

    import subprocess
    monkeypatch.setattr(subprocess, "run", _fake_run)
    assert _run(module, monkeypatch,
                ["--all-plants", "--artifact", str(art), "--seed", "5"] + extra) == 0
    assert len(seen) == 4
    for argv in seen:
        assert argv[argv.index("--artifact") + 1] == str(art)
        assert argv[argv.index("--seed") + 1] == "5"
        assert "--all-plants" not in argv
    assert sum("--twice" in argv for argv in seen) == 1


def test_fit_arms_plant_proof_children_keep_run_on_and_station(
        tmp_path, monkeypatch):
    seen = []

    class _Done:
        returncode = 0

    import subprocess
    monkeypatch.setattr(subprocess, "run",
                        lambda argv, cwd=None: seen.append(list(argv)) or _Done())
    _run(mfa, monkeypatch, ["--all-plants", "--artifact", str(tmp_path / "x.json"),
                            "--run-on", "2026-11-20", "--station"])
    for argv in seen:
        assert argv[argv.index("--run-on") + 1] == "2026-11-20"
        assert "--station" in argv

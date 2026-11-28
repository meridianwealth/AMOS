"""F118 / CL-424 (RULED by Hussain, ledger addendum 951): the gate-state
manifest, the copier that carries it, and the release gate's STATE reading.

A gate failing while a live-state file it DECLARES is absent from the copy it
ran on reads STATE with the file named, never FAIL; the release reads STATE,
never PASS. The manifest is SHRINK-ONLY: its size is pinned here.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

from adaptive_apex.governance import git_env
from adaptive_apex.governance import release_gates as RG

REPO = Path(__file__).resolve().parents[1]
#: the measured set of 2026-10-28; lower it when an entry is removed, never raise it
#: (raised once, 2026-11-04, F118, session prod-f7: ruling 951's LEFTOVERS says "the manifest's first filling
#: measures the other eleven", and five entries were that filling's start. The six added were measured: the
#: gate RED on the copy, the two FX 15-minute files copied in, mc_joint_signal_replay running to its end.)
#: (raised once more, 2026-11-06, F131, addendum 1097, RULED by Hussain, "yes": three entries for
#: mc_cl517_intraday_family's 15m files, measured RED on the copy and GREEN with them. Any further growth is a
#: new question to him.)
MAX_ENTRIES = 14


def _manifest():
    return json.loads((REPO / RG.GATE_STATE_MANIFEST).read_text(encoding="utf-8"))


def test_the_manifest_is_shrink_only_and_every_entry_names_a_real_gate_and_its_fault():
    m = _manifest()
    assert len(m["entries"]) <= MAX_ENTRIES
    for e in m["entries"]:
        assert (REPO / e["gate"]).is_file() and e["gate"].startswith("scripts/mc_"), e
        assert e["path"].startswith("data/") and e["fault"].startswith("CL-") and e["why"], e
    assert len({(e["gate"], e["path"]) for e in m["entries"]}) == len(m["entries"])


SEL = {"gates": {"scripts/mc_a.py": "t", "scripts/mc_b.py": "t"}, "changed_modules": ["adaptive_apex/x.py"],
       "ungated": [], "gated": [], "harness_changed": False}


def test_a_failing_gate_missing_a_declared_file_reads_state_with_the_file_named():
    res = {"scripts/mc_a.py": {"verdict": RG.RED}, "scripts/mc_b.py": {"verdict": RG.GREEN}}
    r = RG.reading(SEL, res, {"scripts/mc_a.py": ["data/cache/x.csv"]})
    assert r["status"] == RG.STATE and r["state"] == {"scripts/mc_a.py": ["data/cache/x.csv"]}
    assert r["failing"] == []


def test_plant_a_failing_gate_with_its_declared_files_present_still_fails():
    """The twin: the declaration excuses only an ABSENT file, never a RED."""
    res = {"scripts/mc_a.py": {"verdict": RG.RED}, "scripts/mc_b.py": {"verdict": RG.GREEN}}
    for lacks in (None, {}, {"scripts/mc_b.py": ["data/cache/y.csv"]}):
        r = RG.reading(SEL, res, lacks)
        assert r["status"] == RG.FAIL and r["failing"] == ["scripts/mc_a.py"], lacks


def test_a_real_fail_outranks_state_and_a_green_gate_with_a_missing_file_is_green():
    res = {"scripts/mc_a.py": {"verdict": RG.RED}, "scripts/mc_b.py": {"verdict": RG.RED}}
    r = RG.reading(SEL, res, {"scripts/mc_a.py": ["data/cache/x.csv"]})
    assert r["status"] == RG.FAIL and r["failing"] == ["scripts/mc_b.py"]
    res = {"scripts/mc_a.py": {"verdict": RG.GREEN}, "scripts/mc_b.py": {"verdict": RG.GREEN}}
    assert RG.reading(SEL, res, {"scripts/mc_a.py": ["data/cache/x.csv"]})["status"] == RG.PASS


def test_state_missing_reads_the_copy_the_gates_ran_on(tmp_path):
    (tmp_path / "data" / "cache").mkdir(parents=True)
    (tmp_path / "data" / "cache" / "have.csv").write_text("x\n", encoding="utf-8")
    declared = {"scripts/mc_a.py": ["data/cache/have.csv", "data/cache/lack.csv"],
                "scripts/mc_b.py": ["data/cache/have.csv"]}
    assert RG.state_missing(tmp_path, declared) == {"scripts/mc_a.py": ["data/cache/lack.csv"]}
    assert RG.declared_state(tmp_path) == {}


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env=git_env.scratch_env(cwd), check=True).stdout


def test_the_copier_carries_every_declared_file_of_the_commit_and_names_the_absent(tmp_path):
    spec = importlib.util.spec_from_file_location("release_tool_cl424", REPO / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    live = tmp_path / "live"
    (live / "scripts").mkdir(parents=True)
    (live / "data" / "cache").mkdir(parents=True)
    (live / "data" / "cache" / "have.csv").write_text("bars\n", encoding="utf-8")
    (live / RG.GATE_STATE_MANIFEST).write_text(json.dumps({"entries": [
        {"gate": "scripts/mc_a.py", "path": "data/cache/have.csv", "fault": "CL-1", "why": "w"},
        {"gate": "scripts/mc_a.py", "path": "data/cache/lack.csv", "fault": "CL-1", "why": "w"}]}),
        encoding="utf-8")
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    _git(live, "add", RG.GATE_STATE_MANIFEST)
    _git(live, "commit", "-q", "-m", "m")
    head = _git(live, "rev-parse", "HEAD").strip()
    copy = tmp_path / "copy"
    carried, absent = rt._copy_declared(live, copy, commit=head)
    assert carried == ["data/cache/have.csv"] and absent == ["data/cache/lack.csv"]
    assert (copy / "data" / "cache" / "have.csv").read_text(encoding="utf-8") == "bars\n"

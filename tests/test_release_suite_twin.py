"""F118 / CL-425's suite half (RULED by Hussain, ledger addendum 956): the
release gate's compared suite runs in the history-carrying THROWAWAY export the
gates use (the twin), never in the adoptable release, which carries no `.git`;
the twin is proven the release's own bytes by its manifest digest, recorded on
the stamp with the verdict. A twin that is not the release's bytes reads
INCOMPARABLE, never PASS.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def _files(root: Path, files: dict):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))         # bytes: write_text writes CRLF on Windows


def test_the_twin_is_proven_by_its_manifest_digest_with_the_carried_git_left_out(tmp_path, monkeypatch):
    rt = _tool("release_tool_twin1")
    twin = tmp_path / "twin"
    _files(twin, {"a.py": "x\n", "pkg/b.py": "y\n", ".git/HEAD": "ref\n", ".git/objects/z": "o\n"})
    want = rt.R.manifest_digest({"a.py": rt.R.blob_id(b"x\n"), "pkg/b.py": rt.R.blob_id(b"y\n")})
    monkeypatch.setattr(rt, "_hermetic_release", lambda commit, on, with_artifacts=False: twin)
    from adaptive_apex.governance import sealed_suite as SS
    monkeypatch.setattr(SS, "carry_history", lambda live, root, commit: {"clean": True, "commit": commit})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "c1", "manifest_digest": want})
    t, h = rt._twin_identity(tmp_path, tmp_path / "release", None)
    assert t["equal_to_release"] and t["manifest_digest"] == want and h == {"clean": True, "commit": "c1"}
    _files(twin, {"extra.py": "z\n"})                # plant: bytes the release does not carry
    t, _ = rt._twin_identity(tmp_path, tmp_path / "release", None)
    assert not t["equal_to_release"]


def _gate(rt, monkeypatch, tmp_path, *, equal):
    monkeypatch.setattr(rt.LR, "release_state", lambda live: {"current": "r-old"})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "old" if "r-old" in str(p) else "new"})
    twin = tmp_path / "twin"
    monkeypatch.setattr(rt, "_twin_identity", lambda live, root, on: (
        {"root": twin, "manifest_digest": "d1", "release_manifest_digest": "d1" if equal else "d0",
         "equal_to_release": equal}, {"clean": True}))
    ran = {}

    def compared(live, root, base, python, on):
        ran["root"] = root
        return {"status": "PASS", "regressions": [], "collected": {"base": 1, "candidate": 1},
                "runs": {"candidate": {"exit": 0}}, "candidate_outcomes": {"t::a": "passed"}}
    monkeypatch.setattr(rt, "_compared_suite", compared)
    from adaptive_apex.governance import release_gates as RG
    seen = {}
    monkeypatch.setattr(RG, "gate_release", lambda live, where, **k: seen.update(where=where) or {"status": "PASS"})
    g = rt.gate(tmp_path, tmp_path / "candidate", python="py", run_tests=True)
    return g, ran, seen, twin


def test_the_compared_suite_and_the_gates_run_in_the_twin_and_the_stamp_names_its_digest(tmp_path, monkeypatch):
    rt = _tool("release_tool_twin2")
    g, ran, seen, twin = _gate(rt, monkeypatch, tmp_path, equal=True)
    assert ran["root"] == twin and seen["where"] == twin and ran["root"] != tmp_path / "candidate"
    assert g["comparison"]["twin"]["manifest_digest"] == "d1"
    assert g["comparison"]["twin"]["equal_to_release"] and g["status"] == "PASS"


def test_plant_a_twin_that_is_not_the_releases_bytes_reads_incomparable_never_pass(tmp_path, monkeypatch):
    rt = _tool("release_tool_twin3")
    g, _, _, _ = _gate(rt, monkeypatch, tmp_path, equal=False)
    assert g["comparison"]["status"] == "INCOMPARABLE" and g["status"] == "INCOMPARABLE"


def test_the_base_side_carries_its_own_commits_history_when_the_twin_has_one(tmp_path, monkeypatch):
    rt = _tool("release_tool_twin4")
    cand = tmp_path / "twin"
    (cand / ".git").mkdir(parents=True)
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "new", "live_root": str(tmp_path / "copy")})
    monkeypatch.setattr(rt.subprocess, "run", lambda *a, **k: type("P", (), {"stdout": "b" * 40 + "\n"})())
    exported = {}
    monkeypatch.setattr(rt.R, "export", lambda live, commit, dest, on, link_to: exported.update(
        commit=commit, link=link_to))
    from adaptive_apex.governance import sealed_suite as SS
    carried = {}
    monkeypatch.setattr(SS, "carry_history", lambda live, root, commit: carried.update(commit=commit) or {"clean": True})
    from adaptive_apex.governance import suite_compare as SC
    monkeypatch.setattr(SC, "load_quarantine", lambda root: {"accepted": []})
    monkeypatch.setattr(SC, "run_compared", lambda *a, **k: {"status": "PASS"})
    out = rt._compared_suite(tmp_path, cand, "oldsha", python="py", on=None)
    assert carried == {"commit": "oldsha"} and out["base_history"] == {"clean": True}
    assert exported["link"] == str(tmp_path / "copy"), "the base reads the twin's estate copy"

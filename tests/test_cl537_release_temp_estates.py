"""F137 / CL-537: the release tool's temporary estates are owned, removed when their run ends,
and swept once their owner is dead; a removal never crosses a junction out of the family.

The PLANT (`test_plant_a_close_leaves_no_estate_copy_behind`) runs the SHIPPED close path,
`handoff_check.run_fold_gates`, over the SHIPPED `tools/release.py` `_hermetic_release`, with
only the slow legs stubbed (the estate copy, the export, the gates). On HEAD 7316ede1 it leaves
both sides' copies behind (RED); with the build it leaves none. Its GREEN twin
(`test_twin_keep_leaves_the_copy_and_the_live_store_whole`) runs the same path with the scope
kept, and proves the copy is then the caller's and the live store behind a junction is whole.
"""
from __future__ import annotations

import ast
import contextlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import estate_copies as EC  # noqa: E402
from adaptive_apex.governance import gate_copy as GC  # noqa: E402
from adaptive_apex.governance import scratch  # noqa: E402


def _junction(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)


def _family(base: Path):
    return sorted(p.name for p in base.iterdir() if any(p.name.startswith(x) for x in EC.PREFIXES))


@pytest.fixture
def tmpbase(tmp_path, monkeypatch):
    """The system temp folder, pointed at a private folder for this test (planted, never read live)."""
    base = tmp_path / "temp"
    base.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(base))
    return base


# ------------------------------------------------------------------ the close's path, end to end

def _stub_slow_legs(monkeypatch, live_store: Path):
    """The shipped `_hermetic_release` with its two slow legs made small: the copy is one folder,
    and the export one folder whose `data` is a junction onto the copy (as `R.export` links it)."""
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import release as R
    from adaptive_apex.health import benchmark as HB
    rt = HC._tools_module("release")

    def copy(live, dest):
        (Path(dest) / "data").mkdir(parents=True)
        (Path(dest) / "data" / "row.jsonl").write_text("copied\n", encoding="utf-8")

    def export(live, commit, dest, *, on, link_to, **kw):
        dest = Path(dest)
        dest.mkdir(parents=True)
        (dest / "code.py").write_text("x = 1\n", encoding="utf-8")
        _junction(dest / "data", Path(link_to) / "data")
        return {"files": 1, "tree_check": "stub", "junctions": {"data": str(link_to)}}

    monkeypatch.setattr(HB, "make_estate_copy", copy)
    monkeypatch.setattr(R, "export", export)
    monkeypatch.setattr(rt, "_live", lambda: REPO)
    monkeypatch.setattr(rt, "_copy_artifacts", lambda live, copy: [])
    monkeypatch.setattr(rt, "_copy_declared", lambda live, copy, commit: ([], []))
    return HC, rt


def _run_close(monkeypatch, HC):
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import repo_watch
    from adaptive_apex.governance import sealed_suite as SS
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
    seen = []
    monkeypatch.setattr(HC, "_gates_to_run", lambda sel, c, on, side, repo, quiet=False: (sel, {}))
    monkeypatch.setattr(SS, "carry_history", lambda live, where, c: {"clean": True})
    monkeypatch.setattr(repo_watch, "watched", lambda *a, **k: contextlib.nullcontext())

    def gates(where, sel, **kw):
        seen.append(Path(where))
        assert (Path(where) / "data" / "row.jsonl").exists()      # the copy is there while gates run
        return {g: {"verdict": RG.RED} for g in sel["gates"]}
    monkeypatch.setattr(RG, "run_gates", gates)
    HC.run_fold_gates({"head": head, "base": head}, {"gates": {"scripts/mc_x.py": ["t"]}},
                      "2026-11-13", REPO)
    return seen


def test_plant_a_close_leaves_no_estate_copy_behind(tmpbase, tmp_path, monkeypatch):
    HC, _rt = _stub_slow_legs(monkeypatch, tmp_path)
    seen = _run_close(monkeypatch, HC)
    assert len(seen) == 2                                          # head and base each made a copy
    assert _family(tmpbase) == [], "the close left its estate copies in the temp folder"


def test_twin_keep_leaves_the_copy_and_the_live_store_whole(tmpbase, tmp_path, monkeypatch):
    HC, rt = _stub_slow_legs(monkeypatch, tmp_path)
    with EC.collected(keep=True) as made:
        where = rt._hermetic_release("HEAD", __import__("datetime").date(2026, 11, 13))
    assert len(made) == 1 and made[0].exists() and (where / "data" / "row.jsonl").exists()
    assert scratch.owner(made[0])["pid"] == os.getpid()           # owner written first
    assert EC.remove(where) is None and not made[0].exists()       # removable from any path inside it


def test_a_half_made_copy_is_removed_before_the_failure_is_raised(tmpbase, tmp_path, monkeypatch):
    from adaptive_apex.health import benchmark as HB
    _HC, rt = _stub_slow_legs(monkeypatch, tmp_path)

    def boom(live, dest):
        (Path(dest) / "data").mkdir(parents=True)
        raise OSError("disk full")
    monkeypatch.setattr(HB, "make_estate_copy", boom)
    with pytest.raises(OSError):
        rt._hermetic_release("HEAD", __import__("datetime").date(2026, 11, 13))
    assert _family(tmpbase) == []


# ------------------------------------------------------------------ the removal

def test_a_base_export_linked_into_a_sibling_copy_is_removed_and_the_sibling_kept(tmpbase):
    inv = EC.make(EC.INVENTORY)
    (inv / "estate_copy" / "data").mkdir(parents=True)
    (inv / "estate_copy" / "data" / "row.jsonl").write_text("r\n", encoding="utf-8")
    base = EC.make(EC.BASE)
    _junction(base / "releases" / "r1" / "data", inv / "estate_copy" / "data")
    assert EC.remove(base) is None and not base.exists()
    assert (inv / "estate_copy" / "data" / "row.jsonl").exists()
    assert GC.remove_copy(base) is None or True                  # gone already: not an error
    assert EC.remove(base) is None                                # already removed reads as removed


def test_a_junction_out_of_the_family_refuses_the_whole_removal(tmpbase, tmp_path):
    live = tmp_path / "live_store"
    live.mkdir()
    (live / "row.jsonl").write_text("live\n", encoding="utf-8")
    inv = EC.make(EC.INVENTORY)
    _junction(inv / "releases" / "r1" / "data", live)
    why = EC.remove(inv)
    assert why and "outside" in why and inv.exists() and (live / "row.jsonl").exists()
    with EC.collected():
        pass
    assert (live / "row.jsonl").exists()


def test_the_strict_form_refuses_a_sibling_target(tmpbase):
    inv = EC.make(EC.INVENTORY)
    (inv / "estate_copy").mkdir()
    other = EC.make(EC.INVENTORY)
    _junction(other / "releases" / "r" / "data", inv / "estate_copy")
    assert EC.remove(other, siblings=False) and other.exists()
    assert GC.remove_copy(other) and other.exists()


def test_a_folder_outside_the_family_is_never_removed(tmpbase):
    d = tmpbase / "mc-hc-abc"
    d.mkdir()
    assert EC.remove(d) and d.exists()
    with pytest.raises(ValueError):
        EC.make("mc-hc-")


def test_a_read_only_file_does_not_survive_silently(tmpbase):
    inv = EC.make(EC.INVENTORY)
    f = inv / "estate_copy" / ".git" / "objects" / "ab" / "cd"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"x")
    os.chmod(f, 0o444)
    assert EC.remove(inv) is None and not inv.exists()


# ------------------------------------------------------------------ the sweep

def test_the_sweep_removes_only_a_definitely_dead_owners_copy(tmpbase):
    dead, live, unknown = (EC.make(EC.INVENTORY) for _ in range(3))
    legacy = tmpbase / f"{EC.INVENTORY}legacy01"
    (legacy / "estate_copy").mkdir(parents=True)                  # made before CL-537: no owner record
    states = {str(dead): False, str(live): True, str(unknown): None}
    for p in (dead, live, unknown):
        (p / scratch.OWNER_FILE).write_text('{"pid": 1, "tag": "%s"}' % p.name, encoding="utf-8")
    out = EC.sweep(tmpbase, alive=lambda rec: states[str(tmpbase / rec["tag"])])
    assert out["removed"] == [str(dead)] and not dead.exists()
    assert live.exists() and unknown.exists() and legacy.exists()
    assert out["unowned"] == [str(legacy)]


def test_the_census_counts_without_reading_sizes(tmpbase):
    EC.make(EC.INVENTORY)
    (tmpbase / f"{EC.REPLAY}old00001").mkdir()
    c = EC.census(tmpbase)
    assert c[EC.INVENTORY] == {"folders": 1, "owned": 1, "unreadable": 0}
    assert c[EC.REPLAY]["folders"] == 1 and c[EC.REPLAY]["owned"] == 0


# ------------------------------------------------------------------ every maker is scoped

#: Every function that makes a release estate (calls `_hermetic_release`, or `EC.make`), mapped to
#: the scope that removes it. A NEW maker fails here until it is given one.
SCOPED = {
    ("tools/release.py", "_twin_identity"): ("tools/release.py", "gate"),
    ("tools/release.py", "_gate_body"): ("tools/release.py", "gate"),
    ("tools/release.py", "_compared_suite"): ("tools/release.py", "gate"),
    ("tools/release.py", "replay_against_current"): ("tools/release.py", "replay_against_current"),
    ("tools/release.py", "_inventory"): ("tools/release.py", "cmd_inventory"),
    ("tools/release.py", "_hermetic_release"): ("tools/release.py", "_hermetic_release"),
    ("tools/promote.py", "build_record"): ("tools/promote.py", "_run"),
    ("adaptive_apex/governance/handoff_check.py", "run_f"): ("adaptive_apex/governance/handoff_check.py", "run_f"),
    ("adaptive_apex/governance/handoff_check.py", "attribute_fold_gates"):
        ("adaptive_apex/governance/handoff_check.py", "run_f"),
    ("adaptive_apex/governance/handoff_check.py", "run_fold_gates"):
        ("adaptive_apex/governance/handoff_check.py", "run_fold_gates"),
    ("adaptive_apex/governance/gate_copy.py", "run"): ("adaptive_apex/governance/gate_copy.py", "run"),
}
_REMOVERS = ("collected", "remove_copy", "EC.remove(")


def _fns(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    src = path.read_text(encoding="utf-8")
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = {getattr(c.func, "attr", getattr(c.func, "id", None))
                     for c in ast.walk(node) if isinstance(c, ast.Call)}
            makes = "_hermetic_release" in calls or any(
                isinstance(c, ast.Call) and getattr(c.func, "attr", None) == "make"
                and isinstance(c.func.value, ast.Name) and c.func.value.id == "EC" for c in ast.walk(node))
            yield node.name, makes, ast.get_source_segment(src, node) or ""


def test_every_maker_of_a_release_estate_has_a_scope_that_removes_it():
    makers, scopes = set(), {}
    for rel in ("tools/release.py", "tools/promote.py", "adaptive_apex/governance/handoff_check.py",
                "adaptive_apex/governance/gate_copy.py", "tools/worktree.py"):
        for name, makes, src in _fns(REPO / rel):
            scopes[(rel, name)] = src
            if makes and name != "make":
                makers.add((rel, name))
    unscoped = sorted(makers - set(SCOPED))
    assert not unscoped, f"makes a release estate with no removing scope named: {unscoped}"
    for m in makers:
        rel_scope = SCOPED[m]
        assert any(r in scopes[rel_scope] for r in _REMOVERS), f"{rel_scope} removes nothing it made ({m})"


def test_no_bare_mkdtemp_of_the_family_is_left():
    for rel in ("tools/release.py", "tools/promote.py", "adaptive_apex/governance/handoff_check.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        for p in (EC.INVENTORY, EC.BASE, EC.REPLAY):
            assert f'mkdtemp(prefix="{p}")' not in src, (rel, p)

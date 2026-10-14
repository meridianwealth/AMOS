"""F58 second fold — CL-237 (the class table drifting from the tree) and
CL-240 (the store-floor file's lost update).

Unit pins on throwaway repos; the multi-process gate with its HEAD arm and
the opposing lock-free design is `scripts/mc_cl240_floor_lock.py`. Research:
`research/R-CL237-CL240-live-store-drift-and-floor-lock.md`.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import threading
from contextlib import redirect_stdout
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.governance import locked_append as LA  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false")):
        git(d, *a)
    (d / "data" / "trials").mkdir(parents=True)
    (d / "data" / "alerts").mkdir(parents=True)
    (d / "data" / "prospecting").mkdir(parents=True)
    (d / "data/trials/kc4_pool.jsonl").write_text('{"i":0}\n')
    (d / "data/prospecting/universe_u-2026-10-01.json").write_text("{}")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "base")
    return d


# ------------------------------------------------------------ CL-237 classes
def test_the_after_census_layer_classifies_and_leaves_the_census_untouched():
    # the census still says what the ruling was given on ...
    assert LS.census_class("data/alerts/ask_plants.jsonl") == LS.W
    # ... and the layer read from the writers is what `classify` returns
    assert LS.classify("data/alerts/ask_plants.jsonl") == LS.E
    assert LS.classify("data/alerts/ask_rung.json") == LS.K
    assert LS.classify("data/live/execution_delay.json") == LS.S
    assert LS.classify("data/loop_state/bg_trusted_prefix.json") == LS.M
    assert LS.classify("data/governance/register_snapshots/open-items/ab12.md.gz") == LS.M
    # every entry names a basis, and only ruled classes are used
    ruled = {LS.F, LS.W, LS.R, LS.L, LS.K, LS.M, LS.D, LS.E, LS.S}
    for p, (cls, basis) in LS.AFTER_CENSUS.items():
        assert cls in ruled and len(basis) > 40, p
    for prefix, cls, basis in LS.AFTER_CENSUS_PREFIX:
        assert cls in ruled and len(basis) > 40, prefix


def test_a_pair_lock_sidecar_is_not_walked_as_a_store(repo):
    (repo / "data/alerts/x.jsonl.rwlock").write_bytes(b"")
    (repo / "data/alerts/x.json.lock").write_bytes(b"")
    allc = frozenset({LS.F, LS.W, LS.R, LS.L, LS.K, LS.M, LS.D, LS.E, LS.S, LS.U})
    assert not [p for p in LS.on_disk(str(repo), allc) if "lock" in p]


# ------------------------------------------------------------ CL-237 drift
def test_drift_names_each_kind_and_reads_green_when_the_tree_agrees(repo):
    d = LS.drift(str(repo))
    assert d["tracked_leaving"] == ["data/trials/kc4_pool.jsonl"]   # tracked era
    git(repo, "rm", "-q", "--cached", "data/trials/kc4_pool.jsonl")
    (repo / ".gitignore").write_text("data/trials/kc4_pool.jsonl\n")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-qm", "untrack")
    assert not any(LS.drift(str(repo)).values())                      # GREEN

    (repo / "data/alerts/ask_rung.json").write_text("{}")             # born after: K
    (repo / "data/alerts/mystery.bin").write_text("?")                # no rule
    (repo / "data/prospecting/universe_u-2026-10-02.json").write_text("{}")  # W, new
    (repo / "data/prospecting/universe_u-2026-10-01.json").write_text('{"x":1}')  # W written
    d = LS.drift(str(repo))
    assert d["exposed"] == ["data/alerts/ask_rung.json"]
    assert d["unclassified"] == ["data/alerts/mystery.bin"]
    assert d["stays_uncommitted"] == ["data/prospecting/universe_u-2026-10-02.json"]
    assert d["tracked_written"] == ["data/prospecting/universe_u-2026-10-01.json"]
    assert d["tracked_leaving"] == []


def test_an_ignored_store_is_not_exposed_and_crlf_never_hides_a_path(repo):
    paths = [f"data/alerts/s{i}.jsonl" for i in range(300)]
    for p in paths:
        (repo / p).write_text("{}\n")
    (repo / ".gitignore").write_text("\n".join(paths[:200]) + "\n")
    exposed = LS.drift(str(repo))["exposed"]
    assert exposed == sorted(paths[200:])      # 100, not 300 and not 0


def test_the_gitignore_block_takes_a_store_born_after_the_act(repo, monkeypatch):
    import evidence_snapshot as tool
    (repo / "data/alerts/ask_rung.json").write_text("{}")
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert tool.main(["gitignore"], repo=str(repo)) == 0
    block = buf.getvalue()
    assert "data/alerts/ask_rung.json" in block           # born after, exposed
    assert "data/trials/kc4_pool.jsonl" in block          # tracked, leaving
    with redirect_stdout(io.StringIO()):
        assert tool.main(["gitignore", "--write"], repo=str(repo)) == 0
    assert LS.drift(str(repo))["exposed"] == []


# ------------------------------------------------------------ CL-240 floors
def _grow(repo, rel, n):
    with open(repo / rel, "ab") as fh:
        fh.write(b"".join(b'{"g":%d}\n' % i for i in range(n)))


def test_a_stale_writer_never_lowers_a_floor_another_raised(repo, tmp_path):
    root = str(tmp_path / "home")
    a, b = "data/trials/kc4_pool.jsonl", "data/alerts/b.jsonl"
    (repo / b).write_text('{"b":0}\n')
    SF.Floors(str(repo), root).observe([a, b])
    stale = SF.Floors(str(repo), root)          # constructed, then another writer acts
    _grow(repo, a, 5)
    raised = SF.Floors(str(repo), root).observe([a])[0]
    assert raised.state == "GROWN"
    _grow(repo, b, 3)
    stale.observe([b])                          # HEAD's code saved its old view of `a`
    assert SF.Floors(str(repo), root).floors[a]["bytes"] == raised.now_bytes


def test_an_accept_is_not_undone_by_a_stale_writer(repo, tmp_path):
    root = str(tmp_path / "home")
    a, b = "data/trials/kc4_pool.jsonl", "data/alerts/b.jsonl"
    (repo / b).write_text('{"b":0}\n')
    _grow(repo, a, 20)
    SF.Floors(str(repo), root).observe([a, b])
    stale = SF.Floors(str(repo), root)
    (repo / a).write_text('{"i":0}\n')          # rewound; a person accepts it
    row = SF.Floors(str(repo), root).accept(a, "restored by hand", "2026-10-14")
    _grow(repo, b, 2)
    stale.observe([b])
    assert SF.Floors(str(repo), root).floors[a] == row["new"]
    assert SF.Floors(str(repo), root).observe([a])[0].state == "SAME"   # no false refusal


def test_a_held_lock_times_out_and_the_guard_fails_open(repo, tmp_path, monkeypatch):
    root = str(tmp_path / "home")
    SF.Floors(str(repo), root).observe(["data/trials/kc4_pool.jsonl"])
    held, release = threading.Event(), threading.Event()

    def hold():
        with LA.pair_lock(str(Path(root) / SF.FLOORS)):
            held.set()
            release.wait(10)

    t = threading.Thread(target=hold)
    t.start()
    try:
        assert held.wait(10)
        monkeypatch.setattr(SF, "LOCK_TIMEOUT", 0.05)
        with pytest.raises(LA.AppendLockTimeout):
            SF.Floors(str(repo), root).observe(["data/trials/kc4_pool.jsonl"])
        v = SF.restart_guard(str(repo), "creation", root=root, check_snapshot=False)
        assert v.ok and "not judged" in v.note
    finally:
        release.set()
        t.join(10)


def test_the_floor_file_is_never_read_outside_its_lock():
    src = (REPO / "adaptive_apex/governance/store_floor.py").read_text(encoding="utf-8")
    body = src.split("class Floors", 1)[1].split("\ndef ", 1)[0]
    # the one open of the floor file for reading is in `_read`, and `_read` is
    # called from `_held` alone, inside its `pair_lock`
    assert body.count("open(self.path") == 1
    read = body.split("def _read", 1)[1].split("    def ", 1)[0]
    assert "open(self.path" in read
    held = body.split("def _held", 1)[1].split("    def ", 1)[0]
    assert "pair_lock" in held and "self._read()" in held
    assert body.count("self._read()") == 1

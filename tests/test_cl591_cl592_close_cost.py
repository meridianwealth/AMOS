"""F140 / CL-591, CL-592: what a gate reaches, when its verdict may be read instead of run, and when a close stops.

Each plant names what it would catch on the code before this fold; each twin says what must still hold.
"""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import gate_closure as GC
from adaptive_apex.governance import gate_verdicts as GV
from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG

REPO = Path(__file__).resolve().parents[1]


def _tree(root: Path, files: dict) -> Path:
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return root


ESTATE = {
    "adaptive_apex/__init__.py": "",
    "adaptive_apex/pkg/__init__.py": "",
    "adaptive_apex/pkg/leaf.py": "X = 1\n",
    "adaptive_apex/pkg/hub.py": "from .leaf import X\n",
    "adaptive_apex/plain.py": "Y = 2\n",
    "scripts/__init__.py": "",
    "scripts/run_thing.py": "import adaptive_apex.plain\n",
    "scripts/helper_b.py": "Z = 3\n",
    "tools/tool_c.py": "W = 4\n",
    "scripts/mc_dotted.py": "import scripts.run_thing\n",
    "scripts/mc_from_pkg.py": "from scripts import helper_b\n",
    "scripts/mc_from_mod.py": "from scripts.helper_b import Z\n",
    "scripts/mc_tool.py": "import tools.tool_c\n",
    "scripts/mc_relative.py": "from adaptive_apex.pkg import hub\n",
    "scripts/mc_sibling.py": "import mc_tool\n",
    "scripts/mc_string.py": "RUN = 'scripts/helper_b.py'\n",
}


# ------------------------------------------------------------------ CL-591: selection
@pytest.mark.parametrize("gate, changed", [
    ("scripts/mc_dotted.py", "scripts/run_thing.py"),           # `import scripts.x`
    ("scripts/mc_dotted.py", "adaptive_apex/plain.py"),         # ... and what scripts.x imports
    ("scripts/mc_from_pkg.py", "scripts/helper_b.py"),          # `from scripts import x`
    ("scripts/mc_from_mod.py", "scripts/helper_b.py"),          # `from scripts.x import y`
    ("scripts/mc_tool.py", "tools/tool_c.py"),                  # `tools.x`
    ("scripts/mc_relative.py", "adaptive_apex/pkg/leaf.py"),    # a relative import inside a package
    ("scripts/mc_sibling.py", "tools/tool_c.py"),               # through a sibling gate
])
def test_a_change_selects_every_gate_whose_imports_reach_it(tmp_path, monkeypatch, gate, changed):
    """PLANT: the legacy reader (F89's close at 1bfefe2c) does not select these."""
    root = _tree(tmp_path, ESTATE)
    monkeypatch.setattr(GC, "SELECTION", "imports")
    assert gate in RG.select([changed], RG.gate_index(root))["gates"]


def test_the_legacy_reader_misses_the_dotted_scripts_import(tmp_path, monkeypatch):
    """The plant's own proof: the reader before this fold reads none of `scripts.x`."""
    root = _tree(tmp_path, ESTATE)
    monkeypatch.setattr(GC, "SELECTION", "legacy")
    sel = RG.select(["scripts/run_thing.py", "adaptive_apex/plain.py"], RG.gate_index(root))["gates"]
    assert "scripts/mc_dotted.py" not in sel


def test_a_string_named_file_keys_reuse_but_does_not_select(tmp_path):
    """TWIN: selection is imports only (the measured arm); the reuse key is wider, so it never keys on less."""
    root = _tree(tmp_path, ESTATE)
    idx = GC.gate_indices(root)
    assert "scripts/helper_b.py" not in idx["imports"]["scripts/mc_string.py"]
    assert "scripts/helper_b.py" in idx["wide"]["scripts/mc_string.py"]
    for g in idx["imports"]:
        assert idx["imports"][g] <= idx["wide"][g]


def test_an_unrelated_change_selects_nothing(tmp_path):
    """TWIN: widening reads edges, it does not select everything."""
    root = _tree(tmp_path, {**ESTATE, "adaptive_apex/lonely.py": "Q = 0\n"})
    assert RG.select(["adaptive_apex/lonely.py"], RG.gate_index(root))["gates"] == {}


# ------------------------------------------------------------------ CL-592 (a): the closure key
def test_the_closure_digest_moves_with_any_closure_blob_or_global_input():
    blobs = {"scripts/mc_a.py": "1", "adaptive_apex/x.py": "2", "config/c.yaml": "3", "research/n.md": "4"}
    base = GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], blobs)
    assert base == GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], dict(blobs))
    assert base != GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], {**blobs, "adaptive_apex/x.py": "9"})
    assert base != GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], {**blobs, "scripts/mc_a.py": "9"})
    assert base != GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], {**blobs, "config/c.yaml": "9"})
    # outside every closure and not a global input: the age bound limits it, as the module says
    assert base == GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/x.py"], {**blobs, "research/n.md": "9"})
    # an untracked file cannot be keyed
    assert GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/y.py"], blobs) is None
    # Windows: a path the scan spelled in another case keys as the tracked one
    assert GC.closure_digest("scripts/mc_a.py", ["adaptive_apex/X.py"], blobs) == base


def _row(**kw):
    r = {"gate": "scripts/mc_a.py", "commit": "c1", "gate_digest": "g", "date": None, "python": "3.14.3",
         "on": "2026-11-09", "side": "head", "verdict": "GREEN", "seconds": 10, "closure_digest": "D"}
    r.update(kw)
    return r


def _split(rows, *, commit="c2", side="head", on="2026-11-09", keys=None, text=b"x = 1\n"):
    sel = {"gates": {"scripts/mc_a.py": ["m"]}}
    keys = keys if keys is not None else {"scripts/mc_a.py": {"digest": "D", "dated": False}}
    return GV.split(sel, commit=commit, on=on, side=side, read_blob=lambda c, g: text,
                    signal=lambda t: {"date_flags": ()}, declared=(), rows=rows, python="3.14.3", keys=keys)


def test_a_green_is_read_on_another_commit_with_the_same_closure():
    """PLANT: before this fold a GREEN was read on the same commit only."""
    todo, reused = _split([_row()])
    assert todo["gates"] == {} and reused["scripts/mc_a.py"]["reused"]["key"] == "closure"


def test_a_changed_closure_is_run_again():
    """TWIN, and the replay's 57 hidden failures: the gate script's own digest is never enough."""
    todo, reused = _split([_row(closure_digest="OTHER")])
    assert "scripts/mc_a.py" in todo["gates"] and not reused


def test_a_newer_failure_on_the_same_bytes_cancels_an_older_green():
    todo, _ = _split([_row(), _row(verdict="RED", on="2026-11-09")])
    assert "scripts/mc_a.py" in todo["gates"]


def test_a_green_past_its_bound_is_run_again():
    todo, _ = _split([_row(on="2026-11-06")])                   # head bound is 2 days
    assert "scripts/mc_a.py" in todo["gates"]


# ------------------------------------------------------------------ CL-592 (b): clock and live-store gates
@pytest.mark.parametrize("gate, flag", [("scripts/mc_f49_windowed_rho.py", GC.reads_clock),
                                        ("scripts/mc_tiered_cost_pass_rate.py", GC.reads_live)])
def test_the_named_break_cases_are_recognised(gate, flag):
    """The brief's named break cases: a clock reader and a live-store reader, read from their real text."""
    assert flag((REPO / gate).read_text(encoding="utf-8", errors="replace"))


def test_a_dated_gate_is_read_only_on_its_own_run_date():
    keys = {"scripts/mc_a.py": {"digest": "D", "dated": True}}
    same_day = _row(date="2026-11-09")
    assert _split([same_day], keys=keys)[0]["gates"] == {}
    yesterday = _row(date="2026-11-08", on="2026-11-08")
    assert "scripts/mc_a.py" in _split([yesterday], keys=keys)[0]["gates"]
    # and never through the commit key, which carries no date for it
    legacy = _row(commit="c2", closure_digest=None, date=None, on="2026-11-09")
    del legacy["closure_digest"]
    assert "scripts/mc_a.py" in _split([legacy], commit="c2", keys=keys)[0]["gates"]


# ------------------------------------------------------------------ CL-592 (d): a failing base
def test_a_base_red_is_read_only_on_the_same_base_commit():
    red = _row(verdict="RED", side="base", commit="b1")
    todo, reused = _split([red], commit="b1aaaa", side="base")
    assert todo["gates"] == {} and reused["scripts/mc_a.py"]["verdict"] == "RED"
    assert "scripts/mc_a.py" in _split([red], commit="b2", side="base")[0]["gates"]     # other base commit
    assert "scripts/mc_a.py" in _split([red], commit="b1", side="head")[0]["gates"]     # never at a head
    timeout = _row(verdict="TIMEOUT", side="base", commit="b1")
    assert "scripts/mc_a.py" in _split([timeout], commit="b1", side="base")[0]["gates"]  # load, not code


# ------------------------------------------------------------------ CL-592 (c): recorded and not run twice
def test_rows_carry_the_closure_key_and_their_writer():
    rows = GV.rows_for({"scripts/mc_a.py": {"verdict": "GREEN", "seconds": 3}}, commit="c1", on="2026-11-09",
                       side="head", read_blob=lambda c, g: b"x", signal=lambda t: {"date_flags": ()},
                       python="3.14.3", keys={"scripts/mc_a.py": {"digest": "D", "dated": True}},
                       source="promotion")
    assert rows[0]["closure_digest"] == "D" and rows[0]["date"] == "2026-11-09" and rows[0]["source"] == "promotion"


def test_a_gate_whose_bytes_finished_meanwhile_is_not_run(tmp_path):
    """PLANT: two closes on one head both ran the gate (13.8 h of duplicates in the record)."""
    root = _tree(tmp_path, {"scripts/mc_a.py": "import sys\ndef main():\n    return 1\nsys.exit(main())\n"})
    ran = []

    def runner(argv, cwd, timeout):
        ran.append(argv)
        return {"rc": 0, "seconds": 1.0}
    out = RG.run_gates(root, {"gates": {"scripts/mc_a.py": ["m"]}}, python="py", on="2026-11-09", runner=runner,
                       before=lambda g: {"verdict": "GREEN", "reused": {"key": "closure"}})
    assert not ran and out["scripts/mc_a.py"]["verdict"] == "GREEN"
    RG.run_gates(root, {"gates": {"scripts/mc_a.py": ["m"]}}, python="py", on="2026-11-09", runner=runner,
                 before=lambda g: None)
    assert len(ran) == 1                                          # TWIN: nothing on record, it runs


def test_one_closure_key_runs_one_at_a_time(tmp_path):
    order = []

    def hold(tag):
        with GV.in_flight("scripts/mc_a.py", "D", None, directory=tmp_path):
            order.append(f"{tag}+")
            time.sleep(0.6)
            order.append(f"{tag}-")
    a = threading.Thread(target=hold, args=("a",))
    a.start()
    time.sleep(0.2)
    hold("b")
    a.join()
    assert order == ["a+", "a-", "b+", "b-"]
    with GV.in_flight("scripts/mc_a.py", None, None, directory=tmp_path) as slot:     # key-less: not held
        assert slot is None


# ------------------------------------------------------------------ CL-592 (e), (f): the close stops early
def _verify_world(tmp_path, monkeypatch, *, fail_fast):
    called = []
    monkeypatch.setattr(HC, "check_gates", lambda *a, **k: called.append(1) or (True, "ok", {}))
    monkeypatch.setattr(HC, "FAIL_FAST", fail_fast)
    from adaptive_apex.governance import assignments as AS
    key = "F140-X"
    AS.hand(key, "s1", by="a", on="2026-11-09", rows=[], root=tmp_path)
    clusters = {key: SimpleNamespace(key=key, rows=(), files=("adaptive_apex/x.py",))}
    v = HC.verify(key, state=AS.load(tmp_path), clusters=clusters, open_rows=set(), ledger="", handoff_rows=[],
                  known_cl=lambda i: False, is_commit_f=lambda t: False, is_ancestor_f=lambda t: False,
                  head="h", run_tests=False, run_gates=True)
    return v, called


def test_g_is_not_run_once_another_check_failed(tmp_path, monkeypatch):
    """PLANT: 4 of 5 NOT CLOSED closes ran G to the end after T had failed (38.2 h, 14.9 h, 2.0 h, 1.1 h)."""
    v, called = _verify_world(tmp_path, monkeypatch, fail_fast=True)
    assert not called and v["checks"]["G"][0] is False and "NOT RUN" in v["checks"]["G"][1]
    assert not v["passed"]


def test_the_revert_word_runs_g_again(tmp_path, monkeypatch):
    v, called = _verify_world(tmp_path, monkeypatch, fail_fast=False)
    assert called and v["checks"]["G"] == (True, "ok")


def test_a_static_t_failure_is_seen_without_running_a_test(tmp_path):
    """PLANT: F04's close (test not at HEAD) and F89's (a cluster file differing from HEAD) were seen only
    after their gates. A twin with nothing static wrong reads None."""
    a = SimpleNamespace(session="s1")
    bad, _ = HC._tests_static(["adaptive_apex/x.py"], ["tests/test_x.py"], a, repo=tmp_path,
                              at_head_f=lambda fs: (True, []), exists_f=lambda t: False, with_head_blobs=False)
    assert bad and "do not exist" in bad[1]
    bad, _ = HC._tests_static(["adaptive_apex/x.py"], ["tests/test_x.py"], a, repo=tmp_path,
                              at_head_f=lambda fs: (False, ["adaptive_apex/x.py"]), exists_f=lambda t: True,
                              claims_f=lambda: HC.claims_state(tmp_path), head_text_f=lambda f: "a = 1\n", work_text_f=lambda f: "a = 2\n",
                              with_head_blobs=False)
    assert bad and "differ from HEAD" in bad[1]
    ok, _ = HC._tests_static(["adaptive_apex/x.py"], ["tests/test_x.py"], a, repo=tmp_path,
                             at_head_f=lambda fs: (True, []), exists_f=lambda t: True, with_head_blobs=False)
    assert ok is None


def test_the_queue_refuses_a_static_t_failure_and_not_a_not_run():
    from adaptive_apex.governance import close_queue as CQ
    assert CQ.preflight_failures({"checks": {"T": (False, "tests/t.py is not at HEAD at all (untracked or new)")}})
    assert not CQ.preflight_failures({"checks": {"T": (False, "3 test file(s) selected, NOT RUN")}})


# ------------------------------------------------------------------ a real commit's keys
def test_keys_at_a_real_commit_are_stable_and_name_the_dated_gates(tmp_path):
    env = git_env.scrubbed()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, env=env).stdout.strip()
    gates = ["scripts/mc_f49_windowed_rho.py", "scripts/mc_tiered_cost_pass_rate.py"]
    k1 = GC.keys_at(head, REPO, root=GC.tree_at(head, REPO, into=tmp_path), gates=gates)
    k2 = GC.keys_at(head, REPO, root=GC.tree_at(head, REPO, into=tmp_path), gates=gates)
    assert k1 == k2 and all(k1[g]["digest"] and k1[g]["dated"] for g in gates)


def test_the_tree_cache_keeps_only_the_newest_trees(tmp_path):
    """A tree is about 36 MB; without a bound the cache grows by two a close for ever."""
    import os
    for i in range(5):
        d = tmp_path / f"sha{i}"
        d.mkdir()
        (d / ".complete").touch()
        os.utime(d, (1000 + i, 1000 + i))
    (tmp_path / "x.123.partial").mkdir()
    os.utime(tmp_path / "x.123.partial", (1, 1))
    assert GC.prune(tmp_path, keep=tmp_path / "sha0", n=2) == 3
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sha0", "sha3", "sha4"]

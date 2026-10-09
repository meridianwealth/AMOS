"""I05 HC-CLOSURE-SCRIPTS — the walker follows first-party scripts, and the
nightly asks whether each running loop is on the code now on disk.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

from adaptive_apex.governance.import_closure import closure_relpaths, imports_of
from adaptive_apex.health.daemon_code import QUESTION_ID, daemon_code_receipt
from scripts import daemon_manager as dm

REPO = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------ the walker

def _tree(root: Path, files: dict):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def test_a_first_party_script_import_is_followed(tmp_path):
    _tree(tmp_path, {
        "scripts/loop.py": "import scripts.engine as rs\nimport json\n",
        "scripts/engine.py": "from adaptive_apex.rules import fire\nimport tools.helper\n",
        "adaptive_apex/__init__.py": "", "adaptive_apex/rules.py": "def fire(): pass\n",
        "tools/helper.py": "X = 1\n",
        "json.py": "",                       # a stdlib name at the repo root is not ours
    })
    # CL-86 (F22, 2026-10-09): ~~`["adaptive_apex/rules.py",
    # "scripts/engine.py", "scripts/loop.py", "tools/helper.py"]`~~ — the
    # list omitted `adaptive_apex/__init__.py`, which importing
    # `adaptive_apex.rules` RUNS (Language Reference §5.4.2); importing each
    # registered loop in a fresh process showed the omission missing real
    # code (`compliance/__init__.py` pulls in `sharia.py`). The file is ADDED
    # to what is required; nothing this test required before is removed.
    assert closure_relpaths(["scripts/loop.py"], tmp_path) == [
        "adaptive_apex/__init__.py",
        "adaptive_apex/rules.py", "scripts/engine.py", "scripts/loop.py",
        "tools/helper.py"]


def test_a_sibling_imported_by_its_bare_name_is_followed(tmp_path):
    _tree(tmp_path, {
        "scripts/loop.py": "import neighbour\nfrom other import thing\nimport os\n",
        "scripts/neighbour.py": "", "scripts/other.py": "thing = 1\n"})
    assert imports_of(tmp_path / "scripts" / "loop.py", tmp_path) == {
        "scripts.neighbour", "scripts.other"}
    assert closure_relpaths(["scripts/loop.py"], tmp_path) == [
        "scripts/loop.py", "scripts/neighbour.py", "scripts/other.py"]


def test_the_creation_loop_closure_holds_the_rule_engine_it_runs():
    """The estate-level pin for fault log CL-86. Before this build the
    closure was 89 files and did not contain it."""
    got = closure_relpaths(["scripts/loop_background.py"], REPO)
    assert "scripts/run_specifications.py" in got
    assert "scripts/run_specifications.py" in dm._watched("creation")


# ------------------------------------------------------------ the nightly question

class _Manager:
    """The manager's own surface, pointed at a temporary root."""

    def __init__(self, root: Path, loops):
        self.ROOT = str(root)
        self.LOOPS = {n: ([s], "log") for n, s in loops.items()}
        self._fp = {}

    def _watched(self, name):
        return closure_relpaths([self.LOOPS[name][0][0]], self.ROOT)

    def _source_fingerprint(self, name):
        import hashlib
        h = hashlib.sha256()
        for rel in self._watched(name):
            h.update(rel.encode())
            h.update((Path(self.ROOT) / rel).read_bytes())
        return h.hexdigest()[:16]

    def _read_pid(self, name):
        p = Path(self.ROOT) / "data" / "daemon" / f"{name}.pid.json"
        return json.loads(p.read_text()) if p.exists() else None

    def start(self, name, at):
        p = Path(self.ROOT) / "data" / "daemon" / f"{name}.pid.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"pid": 1, "started_at": at,
                                 "source_fp": self._source_fingerprint(name)}))


def _estate(tmp_path) -> _Manager:
    _tree(tmp_path, {
        "scripts/loop_a.py": "import scripts.engine\n",
        "scripts/engine.py": "RULE = 1\n",
        "scripts/loop_b.py": "X = 1\n"})
    for rel in ("scripts/loop_a.py", "scripts/engine.py", "scripts/loop_b.py"):
        os.utime(tmp_path / rel, (1.0e9, 1.0e9))
    return _Manager(tmp_path, {"alpha": "scripts/loop_a.py",
                               "beta": "scripts/loop_b.py"})


def test_loops_on_the_code_on_disk_read_green(tmp_path):
    m = _estate(tmp_path)
    m.start("alpha", 1.5e9)
    m.start("beta", 1.5e9)
    r = daemon_code_receipt("2026-10-02", m)
    assert r.outcome == "GREEN" and r.question_id == QUESTION_ID
    assert "2 running loops" in r.detail


def test_a_loop_started_before_its_rule_engine_changed_is_named_with_the_file(tmp_path):
    m = _estate(tmp_path)
    m.start("alpha", 1.5e9)
    m.start("beta", 1.5e9)
    engine = tmp_path / "scripts" / "engine.py"
    engine.write_text("RULE = 2\n", encoding="utf-8")
    os.utime(engine, (1.6e9, 1.6e9))
    r = daemon_code_receipt("2026-10-02", m)
    assert r.outcome == "AMBER"
    assert "1 of 2 running loop(s)" in r.detail
    assert "`alpha`" in r.detail and "scripts/engine.py" in r.detail
    assert "`beta`" not in r.detail


def test_a_changed_watch_set_with_no_newer_file_says_so(tmp_path):
    m = _estate(tmp_path)
    m.start("beta", 1.5e9)
    (tmp_path / "scripts" / "loop_b.py").write_text("import scripts.engine\n",
                                                    encoding="utf-8")
    os.utime(tmp_path / "scripts" / "loop_b.py", (1.0e9, 1.0e9))
    r = daemon_code_receipt("2026-10-02", m)
    assert r.outcome == "AMBER" and "different set of files" in r.detail


def test_no_start_record_is_unmeasured(tmp_path):
    r = daemon_code_receipt("2026-10-02", _estate(tmp_path))
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail


def test_the_question_uses_the_managers_own_fingerprint():
    src = (REPO / "adaptive_apex" / "health" / "daemon_code.py").read_text(
        encoding="utf-8")
    assert "hashlib" not in src, "a second fingerprint is the defect"
    assert "dm._source_fingerprint(name)" in src


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "daemon_code_receipt"]
    assert len(calls) == 1

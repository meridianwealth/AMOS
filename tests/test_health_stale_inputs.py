"""I03 HC-STALE-INPUT — a dated input named in code with a newer sibling.

Planted both ways: the rule must fire on a literal the estate has moved on
from and stay quiet on a pin, on a run-time date and on prose.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

from adaptive_apex.health.monitors import MonitorContext, _UNI
from adaptive_apex.health.stale_inputs import (
    QUESTION_ID, dated_literals, newer_siblings, stale_input_receipt)

REPO = Path(__file__).resolve().parents[1]


def _repo(tmp_path, source: str, files):
    (tmp_path / "adaptive_apex").mkdir()
    (tmp_path / "adaptive_apex" / "reader.py").write_text(source, encoding="utf-8")
    for rel in files:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    return tmp_path


def test_a_dated_literal_with_a_newer_sibling_is_named_with_its_file_and_line(tmp_path):
    repo = _repo(tmp_path,
                 'import json\n\nSRC = "data/fab/cut_v-2026-09-04.json"\n',
                 ["data/fab/cut_v-2026-09-04.json", "data/fab/cut_v-2026-09-20.json",
                  "data/fab/cut_v-2026-10-01.json", "data/fab/cut_v-2026-08-01.json"])
    receipt, stale = stale_input_receipt("2026-10-02", repo)
    assert receipt.outcome == "AMBER" and receipt.question_id == QUESTION_ID
    assert len(stale) == 1 and stale[0]["newer"] == 2
    assert stale[0]["newest"] == "cut_v-2026-10-01.json"
    assert "adaptive_apex/reader.py:3" in receipt.detail
    assert "cut_v-2026-10-01.json" in receipt.detail


def test_a_dated_file_with_no_later_sibling_is_a_pin_and_is_left_alone(tmp_path):
    repo = _repo(tmp_path, 'SRC = "data/fab/cut_v-2026-09-04.json"\n',
                 ["data/fab/cut_v-2026-09-04.json", "data/fab/cut_v-2026-08-01.json",
                  "data/fab/other-2026-10-01.json"])
    receipt, stale = stale_input_receipt("2026-10-02", repo)
    assert receipt.outcome == "GREEN" and stale == []
    assert "1 dated literal(s) in 1 files read" in receipt.detail


def test_a_run_time_date_and_a_path_inside_prose_are_not_literals(tmp_path):
    repo = _repo(tmp_path,
                 '"""Reads data/fab/cut_v-2026-09-04.json once, long ago."""\n'
                 'def src(day):\n    return f"data/fab/cut_v-{day}.json"\n',
                 ["data/fab/cut_v-2026-09-04.json", "data/fab/cut_v-2026-10-01.json"])
    literals, n_files = dated_literals(repo)
    assert literals == [] and n_files == 1
    assert stale_input_receipt("2026-10-02", repo)[0].outcome == "GREEN"


_FAMILY = ["data/fab/cut_v-2026-09-04.json", "data/fab/cut_v-2026-10-01.json"]


@pytest.mark.parametrize("code", [
    'from pathlib import Path\ndef plant(root):\n'
    '    (root / "data/fab/cut_v-2026-09-04.json").write_text("{}")\n',
    'from pathlib import Path\ndef plant(root):\n'
    '    Path(root, "data/fab/cut_v-2026-09-04.json").write_bytes(b"")\n',
    'def plant():\n    with open("data/fab/cut_v-2026-09-04.json", "w") as fh:\n'
    '        fh.write("{}")\n',
    'def plant():\n    open("data/fab/cut_v-2026-09-04.json", mode="a").close()\n',
], ids=["write_text", "Path-write_bytes", "open-w", "open-mode-a"])
def test_a_write_target_is_set_aside_and_named_not_read_as_stale(tmp_path, code):
    """THE TWIN (F74 / CL-321): a gate PLANTING a dated fixture reads nothing
    live, so it is no stale input — but it is named, never dropped quietly."""
    repo = _repo(tmp_path, code, _FAMILY)
    receipt, stale = stale_input_receipt("2026-10-02", repo)
    assert receipt.outcome == "GREEN" and stale == []
    assert "1 write target(s) set aside" in receipt.detail
    assert "adaptive_apex/reader.py:" in receipt.detail


@pytest.mark.parametrize("code", [
    'from pathlib import Path\ndef read(root):\n'
    '    return (root / "data/fab/cut_v-2026-09-04.json").read_text()\n',
    'import json\ndef read():\n    return json.load(open("data/fab/cut_v-2026-09-04.json"))\n',
    'def read():\n    return open("data/fab/cut_v-2026-09-04.json", "r").read()\n',
    'SRC = "data/fab/cut_v-2026-09-04.json"\ndef plant(root):\n    (root / SRC).write_text("{}")\n',
    'from pathlib import Path\ndef both(root):\n'
    '    (root / "data/fab/cut_v-2026-09-04.json").write_text("{}")\n'
    '    return Path("data/fab/cut_v-2026-09-04.json").read_text()\n',
], ids=["read_text", "json-open", "open-r", "via-a-name", "write-then-read"])
def test_a_read_of_the_same_literal_is_still_stale(tmp_path, code):
    """THE PLANT: every use that is not one of the named write shapes stays a
    read — a literal bound to a name, a read in the same file as a write, a
    plain `open` — so the narrowing cannot hide the defect the check is for."""
    repo = _repo(tmp_path, code, _FAMILY)
    receipt, stale = stale_input_receipt("2026-10-02", repo)
    assert receipt.outcome == "AMBER" and len(stale) == 1, receipt.detail


def test_a_family_member_is_matched_on_its_whole_name(tmp_path):
    _repo(tmp_path, "X = 1\n", ["data/fab/cut_v-2026-09-04.json",
                                 "data/fab/cut_v-2026-10-01.json.bak",
                                 "data/fab/cut_v-2026-10-01-draft.json",
                                 "data/fab/precut_v-2026-10-01.json"])
    assert newer_siblings(tmp_path, "data/fab/cut_v-2026-09-04.json") == []


def test_the_context_resolves_a_family_to_its_newest_member_by_name(tmp_path):
    folder = tmp_path / "data" / "prospecting"
    folder.mkdir(parents=True)
    old, new = folder / "universe_u-2026-09-04.json", folder / "universe_u-2026-10-02.json"
    new.write_text(json.dumps({"nodes": [1, 2, 3]}), encoding="utf-8")
    old.write_text(json.dumps({"nodes": [1]}), encoding="utf-8")
    os.utime(new, (1.0e9, 1.0e9))            # the OLDER name has the newer file time
    (folder / "universe_u-notes.json").write_text("{}", encoding="utf-8")
    ctx = MonitorContext("2026-10-02", 1.79e9, root=str(tmp_path))
    assert ctx.newest(_UNI) == "data/prospecting/universe_u-2026-10-02.json"
    assert ctx.json(_UNI) == {"nodes": [1, 2, 3]}
    assert ctx.exists(_UNI)


def test_an_empty_family_reads_as_absent_not_as_a_crash(tmp_path):
    ctx = MonitorContext("2026-10-02", 1.79e9, root=str(tmp_path))
    assert ctx.newest(_UNI) is None
    assert ctx.json(_UNI) is None and not ctx.exists(_UNI)
    assert ctx.age_days(_UNI) is None


def test_the_live_code_names_no_dated_input_the_estate_has_moved_on_from():
    """The estate-level pin. It failed on four literals in the monitors
    before this build (2026-10-02, 28 newer siblings each)."""
    receipt, stale = stale_input_receipt("2026-10-02", REPO)
    assert stale == [], receipt.detail


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "stale_input_receipt"]
    assert len(calls) == 1

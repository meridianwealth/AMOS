"""F241 / CL-900: a test that plants "no receipts" owns the estate it reads.

THE GAP. `tests/test_health_receipt_findings.py` ran the assurance over the
current directory (`root="."`) with only the HEALTH root planted. Since
52cb439c (F201 / CL-114) the proposals section and the size-by-evidence
section report under CORRECT, and both read `<root>/data/`. In a tree whose
`data/` is the live stores (every close's linked tree) the "no receipts" run
therefore graded the live records and read `fine`; in an unlinked tree the
same commits read `not graded`. The red belonged to no cluster's commits.

The plant is an estate that HOLDS a record (the run grades it: that is the
product working, and it is what the old test read by accident). The twin is
the same run over an estate of its own, from inside a tree that holds one.
"""

from __future__ import annotations

import os
from pathlib import Path

from adaptive_apex.health.full_assurance import (
    REPORT_PAGE_BASENAME, run_full_assurance)

ON = "2026-09-17"


def _planted_estate(tmp_path: Path) -> Path:
    """A tree shaped like a linked one: `data/loop_state/bg_proposals.jsonl`
    exists (empty: nothing raised, nothing late, which the section reads GREEN)."""
    est = tmp_path / "linked"
    (est / "data" / "loop_state").mkdir(parents=True)
    (est / "data" / "loop_state" / "bg_proposals.jsonl").write_bytes(b"")
    return est


def _health(tmp_path: Path) -> str:
    h = tmp_path / "health"
    h.mkdir()
    return str(h)


def test_an_estate_with_a_record_is_graded_from_it(tmp_path):
    """The plant: this is the reading every close's linked tree gave the old
    test. One CORRECT receipt, from the estate's own record, and no mechanical
    receipt at all."""
    report = run_full_assurance(ON, root=str(_planted_estate(tmp_path)),
                                health_root=_health(tmp_path))
    assert report["checker_words"]["CORRECT"] == "fine"
    assert report["mechanical_receipts"] == 0
    assert report["receipts_graded"] == report["receipts"] >= 1


def test_no_receipts_reads_not_graded_whatever_tree_the_test_runs_in(tmp_path, monkeypatch):
    """The twin: the working directory HOLDS a record, the run is handed an
    estate of its own, and "no receipts" reads `not graded` and says nothing
    ran. With `root="."` here the word is `fine` (the plant above)."""
    monkeypatch.chdir(_planted_estate(tmp_path))
    own = tmp_path / "own"
    own.mkdir()
    health = _health(tmp_path)
    report = run_full_assurance(ON, root=str(own), health_root=health)
    assert report["checker_words"]["CORRECT"] == "not graded"
    assert report["mechanical_receipts"] == 0
    assert report["assurance_limitations"] == ["none"], report["assurance_limitations"]
    page = Path(health, REPORT_PAGE_BASENAME).read_text(encoding="utf-8")
    assert "NOTHING RAN for it" in page


def test_the_receipt_findings_file_hands_every_run_its_own_estate():
    import ast
    tree = ast.parse(Path(__file__).with_name("test_health_receipt_findings.py").read_bytes())
    roots = [ast.unparse(k.value) for n in ast.walk(tree)
             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "run_full_assurance"
             for k in n.keywords if k.arg == "root"]
    assert len(roots) == 5 and set(roots) == {"_estate(tmp_path)"}, roots

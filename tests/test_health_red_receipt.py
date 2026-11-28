"""I07 HC-RED-RECEIPT — a section that raises is an ERROR receipt, and a
section that can go RED reports under a checker that may.
"""

from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.health import full_assurance as fa
from adaptive_apex.health import spec_requirements

REPO = Path(__file__).resolve().parents[1]


def _run(tmp_path, **kw):
    health = tmp_path / "health"
    health.mkdir(exist_ok=True)
    report = fa.run_full_assurance("2026-10-03", root=str(REPO),
                                   health_root=str(health), **kw)
    rows = [json.loads(line) for line in
            (health / "harness_ledger.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return report, rows


def test_a_section_that_raises_leaves_an_error_receipt_not_only_a_line(tmp_path, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("planted: the derivation fell over")
    monkeypatch.setattr(spec_requirements, "requirements_report", boom)
    report, rows = _run(tmp_path)
    errors = [r for r in rows if r["outcome"] == "ERROR"
              and str(r["question_id"]).startswith("HC.section.")]
    assert len(errors) == 1, [r["question_id"] for r in rows if r["outcome"] == "ERROR"]
    assert errors[0]["checker"] == "CORRECT"
    assert "planted: the derivation fell over" in errors[0]["detail"]
    assert any("could not run" in line for line in report["assurance_limitations"])


def test_a_night_the_pool_was_touched_is_red_under_correct_not_a_crash(tmp_path):
    health = tmp_path / "health"
    health.mkdir()
    (health / "cost_sensitivity_latest.json").write_text(json.dumps({
        "run_on": "2026-10-01", "kc4_pool": {"untouched": False, "digest": "x"},
        "toll": {}, "judged": {}}), encoding="utf-8")
    report, rows = _run(tmp_path)
    cs = [r for r in rows if r["question_id"] == "item10.cost_sensitivity"]
    assert len(cs) == 1 and cs[0]["outcome"] == "RED" and cs[0]["checker"] == "CORRECT"
    assert not any("cost sensitivity" in line and "could not run" in line
                   for line in report["assurance_limitations"])

"""I42 HC-TRIANGULATED-RESCORE (R-24 (c)) — the fault re-score has three
legs and CAUGHT needs all three; a disagreement is printed as the finding.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import rescore_fault_log as rs  # noqa: E402


def _vault(tmp_path: Path):
    v = tmp_path / "vault" / "05-build"
    v.mkdir(parents=True)
    (v / "open-items.md").write_text(
        "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
        "| **CL-02** | a door cannot fail | `research/robustness_gate.py` | passes | 0 FAILED | one door | H | YES | I01 | OPEN |\n"
        "| **CL-09** | cost on every bar | `r_volume_spike` in `scripts/loop_background.py` | charges | — | — | eng | no | I30 | OPEN |\n"
        "| **CL-14** | toll gate bar | `research/toll_gate.py` | break-even | — | — | H | YES | — | OPEN |\n",
        encoding="utf-8")
    return tmp_path / "vault"


def _history(tmp_path: Path, rows):
    h = tmp_path / "artifacts" / "health_benchmark"
    h.mkdir(parents=True)
    (h / "history.jsonl").write_text(json.dumps({"run_on": "2026-10-03", "rows": rows}) + "\n", encoding="utf-8")


def _ledger(tmp_path: Path, receipts):
    d = tmp_path / "data" / "health"
    d.mkdir(parents=True)
    with open(d / "harness_ledger.jsonl", "w", encoding="utf-8") as fh:
        for r in receipts:
            fh.write(json.dumps(r) + "\n")


def test_caught_needs_all_three_legs_and_a_disagreement_is_the_finding(tmp_path, monkeypatch):
    vault = _vault(tmp_path)
    _history(tmp_path, [
        {"klass": "K01", "fresh": True, "grade": "CAUGHT", "twinned": True, "seed": 1},
        {"klass": "K08", "fresh": True, "grade": "INDISCRIMINATE", "twinned": True, "seed": 1},
    ])
    _ledger(tmp_path, [
        {"run_on": "2026-10-02", "question_id": "HC.door.tally", "outcome": "AMBER",
         "checker": "GROUNDED", "inputs_note": "", "detail": "robustness_gate.py door never FAILED"},
        {"run_on": "2026-10-02", "question_id": "Q30.A1", "outcome": "AMBER",
         "checker": "ALIVE", "inputs_note": "", "detail": "r_volume_spike stalled"},
    ])
    monkeypatch.setitem(rs.FAULT_CLASS, "CL-02", "K01")
    monkeypatch.setitem(rs.FAULT_CLASS, "CL-09", "K08")
    monkeypatch.setitem(rs.FAULT_CLASS, "CL-14", "K00:design")
    res = rs.rescore(str(vault), "2026-10-03", repo=str(tmp_path))
    by = {r["fault"]: r for r in res["rows"]}
    assert by["CL-02"]["verdict"] == "CAUGHT" and by["CL-02"]["agreement"] == "all three legs agree"
    assert by["CL-02"]["legs"]["twin"] == "quiet"
    assert by["CL-09"]["verdict"] == "INDISCRIMINATE"
    assert "DISAGREE" in by["CL-09"]["agreement"] and "twin" in by["CL-09"]["legs"]["twin"].lower()
    assert by["CL-14"]["verdict"] == "NOT-A-STORE"
    assert res["by_class_twinned"] == {"K01": True, "K08": True}


def test_a_class_caught_without_a_twin_on_the_record_is_two_legs_not_caught(tmp_path, monkeypatch):
    vault = _vault(tmp_path)
    _history(tmp_path, [{"klass": "K01", "fresh": True, "grade": "CAUGHT", "twinned": False, "seed": 1}])
    _ledger(tmp_path, [{"run_on": "2026-10-02", "question_id": "HC.door.tally", "outcome": "AMBER",
                        "checker": "GROUNDED", "inputs_note": "", "detail": "robustness_gate.py"}])
    monkeypatch.setitem(rs.FAULT_CLASS, "CL-02", "K01")
    res = rs.rescore(str(vault), "2026-10-03", repo=str(tmp_path))
    row = [r for r in res["rows"] if r["fault"] == "CL-02"][0]
    assert row["verdict"] == "TWO-LEGS" and row["legs"]["twin"] == "no twin on the record"


def test_the_live_record_reads_every_class_twinned_and_no_two_legs_verdict():
    """Estate-level: after I40 every class carries a twin, so the re-score
    on the live record has no TWO-LEGS row and the twin leg is read for all."""
    path = REPO / "artifacts" / "health_rescore_2026-10-03" / "rescore.json"
    res = json.loads(path.read_text(encoding="utf-8"))
    assert all(res["by_class_twinned"].values()) and len(res["by_class_twinned"]) == 16
    assert all(r["verdict"] != "TWO-LEGS" for r in res["rows"])
    assert all("legs" in r and "agreement" in r for r in res["rows"])

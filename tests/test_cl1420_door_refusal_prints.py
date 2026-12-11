"""F27 / CL-1420: the fault door's SHARED_LOCUS_UNREASONED refusal ends in its own REFUSED line, never a
traceback.

Before the fix the dry run composed the preview row with the shared-locus relations BEFORE returning on the
refusal, and `row_relations.relation_text` indexed the draft's `related` by every shared row, so a draft
without `related` raised KeyError and the REFUSED line never printed (reproduced by A12 on 96c8d4ec).
Note: research/R-CL1420-door-refusal-crash.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance import row_relations as RR

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from tests.test_fault_intake import estate, healthy  # noqa: E402,F401  (the planted door estate)

SITE = "`scripts/loop_bars.py:207`"
OPEN_ROW = f"| **CL-1180** | exit sized by the decision {SITE} | `scripts/loop_bars.py` | t | 2026-12-10 | w | eng | no | — | OPEN |"
WHERE = "`adaptive_apex/governance/fault_intake.py` and `scripts/loop_bars.py` line 207"
REL = {"CL-1180": "this is the fill-state read, not the exit sizing"}


def _plant_open_row(estate):
    text = estate["vault"].read_text(encoding="utf-8")
    new, _ = FI.insert_row(text, OPEN_ROW)
    estate["vault"].write_text(new, encoding="utf-8")


def _door(estate, draft):
    import log_fault
    p = estate["dir"] / "draft_cl1420.json"
    p.write_text(json.dumps(draft), encoding="utf-8")
    return log_fault.run(p, False, vault=estate["vault"], benchmark=estate["benchmark"],
                         clusters=estate["clusters"], lock=estate["lock"], quiet=False, on="2026-12-11",
                         assign_root=estate["assign"])


def test_plant_a_draft_on_a_shared_site_without_related_is_refused_with_its_line(estate, capsys):
    _plant_open_row(estate)
    before = estate["vault"].read_bytes()
    assert _door(estate, healthy(where=WHERE)) == 1
    out = capsys.readouterr().out
    assert "SHARED_LOCUS_UNREASONED" in out and "REFUSED:" in out
    assert "CL-1180" in out and "relation owed" in out          # the preview names what is owed
    assert estate["vault"].read_bytes() == before


def test_twin_the_same_draft_with_related_conforms_and_previews_the_relation(estate, capsys):
    _plant_open_row(estate)
    assert _door(estate, healthy(where=WHERE, related=REL)) == 0
    out = capsys.readouterr().out
    assert "DRY RUN: conforms" in out and REL["CL-1180"] in out and "relation owed" not in out


def test_plant_a_landing_row_without_a_relation_is_a_named_refusal_not_a_keyerror():
    hits = {"CL-1180": ["line:loop_bars.py:207-207"]}
    with pytest.raises(FI.IntakeRefused, match="CL-1180"):
        FI.compose_row(7, FI.FaultDraft(**healthy(where=WHERE)), hits=hits)


def test_twin_the_preview_marks_the_owed_relation_and_a_given_one_lands():
    hits = {"CL-1180": ["line:loop_bars.py:207-207"]}
    owed = RR.relation_text(hits, {}, preview=True)
    assert "CL-1180" in owed and "relation owed" in owed
    assert REL["CL-1180"] in RR.relation_text(hits, REL)

"""F197 / CL-1701: a gate record's STATE NAMES were read as deciding inputs.

`prereg_feasibility._deciding_keys` and the legacy F1 reader matched any key containing "decid",
case-folded, so `UNDECIDED` (forward_edge_check's own ruled state), `NOT_DECIDING` (a key that says it
does not decide) or `decided_by` (provenance) read as a DECIDING input. RED plants: those shapes, on
synthetic records and on the committed bytes of A10's run-1 and run-2 records for R-CL1239-1. GREEN
twins: the shapes the rule was written for (a `deciding` map, a `deciding_input` key, R-CL803-2's
"NO DECISIONS" cells under `deciding`) still read as deciding. Research note:
research/R-CL1701-deciding-key-names.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import prereg_feasibility as PF

ROOT = Path(__file__).resolve().parents[1]
NO_DECL = "Leg 1 passes when the sequential reading is PRESENT.\n"

S1 = "## Step 1 — break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = ('## Step 2 — sources, graded\n| A | Claesen 2021 (full text) | *"Vague preregistration plans allow '
      'for too much wiggle room"* |\n')
S3 = "## Step 3 — refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = "## Step 4 — PRE-REGISTRATION\nGate: `scripts/mc_demo.py`. Leg 1 passes when the reading is PRESENT.\n"
GATE = "scripts/mc_demo.py"
PSHA, GSHA, RSHA = "5000000a", "6000000a", "7000000a"
REC = "artifacts/mc_demo/run1.json"
DAY = "2026-12-25T09:00:00+00:00"   # after ask_readiness.FEASIBILITY_FROM, so F2 is read


def _judge(record):
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, P),
             (RSHA, f"## Step 4 — RESULTS (pre-registration {PSHA}; gate `scripts/mc_demo.py`)\nFAIL.\n")]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text,
                                 date=DAY if sha in ("1000000a", PSHA) else ""))
    order = ["1000000a", "2000000a", "3000000a", PSHA, GSHA, RSHA]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=((GSHA, (GATE,)),) if path == GATE else ())

    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b],
                    records=lambda sha, text: {REC: record})


def _load(rel):
    p = ROOT / rel
    if not p.exists():
        pytest.skip(f"{rel} is not in this tree")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ RED plants (fail on b48a62ac9)
def test_red_a_state_named_undecided_is_not_a_deciding_key():
    rec = {"runs": [{"sequential": {"S-1@42": {"PRESENT": 2, "ABSENT": 1, "UNDECIDED": 7}}}]}
    assert PF.scope_findings(NO_DECL, {REC: rec}) == []


def test_red_a_key_that_says_it_does_not_decide_is_not_a_deciding_key():
    for k in ("C4_gross_minus_ioc_bps_not_deciding", "holds_R1_only_NOT_DECIDING", "nonDeciding"):
        assert PF.scope_findings(NO_DECL, {REC: {"cells": {k: 3}}}) == [], k


def test_red_the_legacy_f1_reader_does_not_read_an_undecided_count_as_an_empty_input():
    assert PF.empty_deciding({"share": {"UNDECIDED": {"n": 0}}}) == []
    assert PF.empty_deciding({"decided_by": {"n_decisions": 0}}) == []


def test_red_through_ask_readiness_an_undecided_share_block_reads_ready():
    v = _judge({"share": {"PRESENT": 0.4, "ABSENT": 0.1, "UNDECIDED": 0.5}, "plants": {"G1": True}})
    assert not any(f.startswith("F2:") for f in v.findings), v.findings


def test_red_on_the_committed_bytes_of_r_cl1239_1_runs_1_and_2():
    for rel in ("artifacts/mc_cl1239_forward_exit.json", "artifacts/mc_cl1239_forward_exit_run2.json"):
        assert PF.scope_findings(NO_DECL, {rel: _load(rel)}) == [], rel


# ------------------------------------------------------------------ GREEN twins (pass before and after)
def test_green_a_deciding_map_with_no_declaration_is_still_a_finding():
    rec = {"deciding": {"R2": "NO DECISIONS"}}
    assert PF.scope_findings(NO_DECL, {REC: rec}) == [
        f"the pre-registration declares no deciding input and {REC} carries deciding keys"]
    v = _judge({"deciding": {"R1": 4}})
    assert any(f.startswith("F2:") for f in v.findings), v.findings


def test_green_a_deciding_input_key_and_its_spellings_still_read_as_deciding():
    for k in ("deciding", "deciding_input", "store_and_deciding", "DECIDING", "decidingInputs"):
        assert PF.names_deciding(k), k
        assert PF.scope_findings(NO_DECL, {REC: {"x": {k: 1}}}) != [], k


def test_green_the_legacy_f1_reader_still_catches_r_cl803_2():
    rec = _load("artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json")
    got = PF.empty_deciding(rec)
    assert len(got) == 18 and all("/deciding/" in g and g.split("|")[0].endswith("R2") for g in got), got
    assert PF.empty_deciding({"deciding": {"R2": {"n_decisions": 0}}}) == ["deciding/R2/n_decisions"]


def test_green_a_forced_decision_plant_never_read_as_deciding():
    """The row attributes run 1's NOT READY to `--plant-forced-decision`; "decision" holds no "decid",
    so that key never tripped the reader, before or after. Pinned so the attribution stays corrected."""
    assert not PF.names_deciding("--plant-forced-decision")
    assert PF.scope_findings(NO_DECL, {REC: {"plants_red": {"--plant-forced-decision": True}}}) == []


def test_the_vocabulary_over_every_decid_key_on_the_stores():
    """Each key containing "decid" found in the 2026-12-25 census of artifacts/ and research/ JSON
    (research/R-CL1701-deciding-key-names.md, Measurement), with the reading the rule now gives it."""
    deciding = {"deciding", "deciding_input", "store_and_deciding"}
    not_deciding = {"C4_gross_minus_ioc_bps_not_deciding", "decided_any", "UNDECIDED", "decided_entries",
                    "holds_R1_only_NOT_DECIDING", "decided", "R1_only_NOT_DECIDING", "undecided_holds",
                    "--plant-undecided-is-absent", "seam_decided", "UNDECIDABLE",
                    "I2 a stated vendor close decides, over the grid", "why_it_decides_the_refactor",
                    "effective_from_decided_by", "decided_by"}
    assert {k for k in deciding | not_deciding if PF.names_deciding(k)} == deciding

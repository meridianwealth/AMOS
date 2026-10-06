"""Build order line 7 — requirements derived from the loop specs by node,
station and ruling id (item 7; 2026-09-18). Planted worlds in tmp_path;
one live smoke against the real specs (read-only, output to tmp).

Pins, built to REFUTE:
  * the id regex sees `T-R8_exchange_rates:` and `P-R37: {...}` and the
    v24 amendment's `- "R-CL-28 ..."` rows (the naive \\b pattern lost 13
    of 95 ids; the first probe lost 6 of 30 creation rulings);
  * a WITHDRAWN ruling is derived with its status and never filed;
  * a key with a trailing comment is still a key (stations, testing nodes);
  * a node cited only through its canonical mechanism id is PRESENT, not
    ABSENT; a node cited nowhere IS ABSENT and files G8 with a Locator
    whose files[] is the spec anchor;
  * an empty derivation REFUSES to report; the mirror guard is asserted;
  * the live run derives >= 120 requirements from 6 of 6 loop specs and
    names the register's missing creation rulings.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.health import spec_requirements as sr

REPO = pathlib.Path(__file__).resolve().parents[1]

CREATION = """meta:
  version: v21
checklist_fields_by_station:   # R-EST-3w — what each station writes
  data_gate: "[A1-A4 mandate]"
  judge: "[G1-G5]"
nodes:
  - id: data_gate
    label: Point-in-time gate
    grade: ""
  - id: judge
    label: The judge
    grade: A
edges:
  - [data_gate, judge, ready]
rulings_in_chat_running_list:
  - R-CL-01 (alias R-EST-3): three approaches
  - "R-CL-15 (alias R-EST-3n): gate 1 doors"
amendment:
  rulings_running_list:
    - "R-CL-28 simplicity gate via Ledoit-Wolf"
"""

TESTING = """meta:
  version: v3
stages:
  T0_shadow:
    canonical: Incubation status
post_test_outcomes:   # the sketch's box
  canonical: Execution telemetry store
self_resolved_rulings:
  T-R3_measurement_precision:
    value: "a stage gate needs the 95% CI"
  T-R5_old:   # REVISED after the Monte Carlo — v1 wording is withdrawn
    value: "old"
additional_rulings_from_monte_carlo:
  T-R17_hysteresis:
    value: "incumbent keeps its slot"
"""

PROSPECTING = """meta:
  version: v4
return_router:   # canonical: Matured attribution router
  what: routes outcomes
self_resolved_rulings:
  P-R2_index_policy:
    value: "Whittle-style index"
  P-R37: {value: "family-coverage quota", basis: "UCB"}
  P-R41: "WITHDRAWN — see credit_timing_note"
amendment:
  bucket_learning_loop:   # canonical: fabric.bucket_vindication (P-R39) -> return_router
    metric: "vindication"
"""


def test_derivation_sees_every_definition_form_and_reads_withdrawn():
    reqs, meta = sr.derive_from_text("amos_creation_loop_v21.yaml", CREATION, "creation")
    ids = {r.req_id for r in reqs}
    assert {"creation.ruling.R-CL-01", "creation.ruling.R-CL-15",
            "creation.ruling.R-CL-28"} <= ids
    assert {"creation.node.data_gate", "creation.node.judge",
            "creation.station.data_gate", "creation.station.judge"} <= ids
    assert meta["edges"] == 1
    judge = next(r for r in reqs if r.req_id == "creation.node.judge")
    assert judge.grade_hint == "A" and judge.spec_line == 10

    reqs, _ = sr.derive_from_text("amos_testing_loop_v3.yaml", TESTING, "testing")
    by = {r.req_id: r for r in reqs}
    assert by["testing.ruling.T-R5"].status == "WITHDRAWN"
    assert by["testing.ruling.T-R17"].status == "IN_FORCE"
    assert by["testing.node.T0_shadow"].label == "Incubation status"
    assert "testing.node.post_test_outcomes" in by          # trailing comment

    reqs, meta = sr.derive_from_text("amos_edge_prospecting_v4.yaml", PROSPECTING, "prospecting")
    by = {r.req_id: r for r in reqs}
    assert by["prospecting.ruling.P-R41"].status == "WITHDRAWN"
    assert by["prospecting.ruling.P-R37"].spec_anchor == "P-R37"
    assert by["prospecting.node.bucket_learning_loop"].label.startswith("fabric.bucket_vindication")
    assert meta["edges"] == 1


def test_a_node_is_cited_through_its_canonical_mechanism_id(tmp_path):
    reqs, _ = sr.derive_from_text("amos_edge_prospecting_v4.yaml", PROSPECTING, "prospecting")
    code = tmp_path / "adaptive_apex" / "x.py"
    code.parent.mkdir(parents=True)
    code.write_text('"""bucket_vindication lives here; see P-R37."""\n', encoding="utf-8")
    hits = sr.scan_citations([code], reqs, tmp_path)
    assert hits["prospecting.node.bucket_learning_loop"]        # via fabric.bucket_vindication
    assert hits["prospecting.ruling.P-R37"]
    assert not hits["prospecting.ruling.P-R2"]
    assert not hits["prospecting.node.return_router"]


def test_grades_and_that_a_withdrawn_ruling_is_never_a_gap():
    reqs, _ = sr.derive_from_text("amos_edge_prospecting_v4.yaml", PROSPECTING, "prospecting")
    rows = sr.grade_all(
        reqs,
        code_hits={"prospecting.ruling.P-R37": ["adaptive_apex/prospecting/x.py:3"],
                   "prospecting.node.return_router": ["scripts/run_prospecting.py:9"]},
        test_hits={"prospecting.ruling.P-R37": ["tests/t.py:1"]},
        closure={"adaptive_apex.prospecting.x"},
        ledger_rows={"prospecting": 5})
    g = {r["req_id"]: r["grade"] for r in rows}
    assert g["prospecting.ruling.P-R37"] == "MEASURED"
    assert g["prospecting.node.return_router"] == "MEASURED"     # scripts/ are the loops
    assert g["prospecting.ruling.P-R2"] == "ABSENT"
    assert g["prospecting.ruling.P-R41"] == "WITHDRAWN"
    rows = sr.grade_all(reqs, code_hits={"prospecting.ruling.P-R37": ["adaptive_apex/y.py:1"]},
                        test_hits={}, closure=set(), ledger_rows={"prospecting": 0})
    assert {r["req_id"]: r["grade"] for r in rows}["prospecting.ruling.P-R37"] == "PRESENT"


def _planted_repo(tmp_path, specs):
    for name, text in specs.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "adaptive_apex").mkdir()
    (tmp_path / "adaptive_apex" / "m.py").write_text(
        '"""R-CL-01 and data_gate and judge are here."""\n', encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "scripts").mkdir()
    return tmp_path


def test_the_report_files_g8_with_a_spec_anchor_locator_and_refuses_an_empty_derivation(tmp_path):
    repo = _planted_repo(tmp_path, {"amos_creation_loop_v21.yaml": CREATION,
                                    "amos_testing_loop_v3.yaml": TESTING})
    receipts, findings, meta = sr.requirements_report(
        "2026-09-18", repo, out_relpath="out/sr.json")
    assert receipts[0].question_id == "H35a.requirements" and receipts[0].outcome == "AMBER"
    ids = {f.finding_id for f in findings}
    # HC-39a, 2026-09-25: the run date has left the finding id. These two
    # assertions pinned `F-2026-09-18-CAP-spec-req-...`, which is the defect
    # that row exists to close — a date in the key keys the finding on the
    # defect AND THE DAY, so the same gap was reborn at age zero every night
    # and nothing could ever age or close. Updated by identity, not by range.
    assert "F-CAP-spec-req-creation.ruling.R-CL-15" in ids
    assert "F-CAP-spec-req-testing.ruling.T-R17" in ids
    assert not any("T-R5" in i for i in ids), "a withdrawn ruling was filed"
    f = next(f for f in findings if f.finding_id.endswith("R-CL-15"))
    assert f.gap_class == "G8" and f.locator is not None
    assert f.locator.files == ["amos_creation_loop_v21.yaml:17"]
    assert f.locator.spec_node == "R-CL-15 (alias R-EST-3n)"
    assert f.decision["choice"] == "create"
    out = json.loads((repo / "out" / "sr.json").read_text(encoding="utf-8"))
    assert out["meta"]["specs_in_force"] == 2
    assert len(out["requirements"]) == sum(out["meta"]["by_grade"].values())
    assert "requirements derived" in meta["line"]
    # silent-pass guard: a loop spec IN FORCE that yields nothing -> refuse,
    # never a clean GREEN; a root with no loop spec at all is 0 of 0 (scope)
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "amos_creation_loop_v99.yaml").write_text("meta: {}\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        sr.derive_requirements(empty)
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "amos_other.yaml").write_text("meta: {}\n", encoding="utf-8")
    reqs, meta = sr.derive_requirements(bare)
    assert reqs == [] and meta["specs_in_force"] == 0


def test_live_derivation_covers_the_six_loop_specs_and_names_the_register_gap(tmp_path):
    # The derivation READS the live repo; its table is written under tmp_path
    # (I02 HC-BOUNDARY — it used to be written into, and unlinked from, the
    # live health store).
    out = tmp_path / "sr.json"
    receipts, findings, meta = sr.requirements_report(
        "2026-09-18", REPO, out_path=out)
    assert out.exists()
    assert meta["specs_read"] == 6 and meta["specs_in_force"] == 6
    assert sum(meta["by_grade"].values()) >= 120
    assert meta["by_loop"]["creation"]["station"] >= 10
    assert meta["by_loop"]["creation"]["ruling"] >= 28
    # ~~== ["R-CL-27", "R-CL-29", "R-CL-30"]~~ — re-scored 2026-10-06 by F21 /
    # CL-12 (addendum 612): the three were registered, which is the closure
    # this detector's own finding declares ("next_test": rcl_missing == []).
    # The detector's power is now proven by a PLANT instead:
    # `tests/test_f21_governance_tooling.py` removes R-CL-27 from the register
    # and asserts it is named here again.
    assert meta["register_missing_rcl"] == []
    assert meta["scan"]["mirror_guard_fired"] == [1, 1]
    assert "prospecting.ruling.P-R41" not in meta["absent"]
    assert all(f.locator is not None for f in findings if f.gap_class == "G8")


def test_each_absent_requirement_writes_its_own_roster_receipt_after_the_aggregate(tmp_path):
    # I58 / CL-108 (2026-10-06): the fix loop reads a spec row's OWN nightly
    # receipt; a finding filed once under a stable id gave it none
    repo = _planted_repo(tmp_path, {"amos_creation_loop_v21.yaml": CREATION,
                                    "amos_testing_loop_v3.yaml": TESTING})
    receipts, findings, _meta = sr.requirements_report("2026-09-18", repo, out_relpath="out/sr.json")
    assert receipts[0].question_id == "H35a.requirements"          # the heartbeat stays first
    per_item = {r.finding_id: r for r in receipts[1:]}
    absent = {f.finding_id for f in findings if "spec-req-" in f.finding_id and "register-scope" not in f.finding_id}
    assert absent and set(per_item) == absent
    r = per_item["F-CAP-spec-req-testing.ruling.T-R17"]
    assert r.question_id == "CAP.G8.spec-req-testing.ruling.T-R17" and r.outcome == "AMBER"
    assert "F-CAP-spec-req-register-scope" not in per_item            # the G12 escalation is not an item

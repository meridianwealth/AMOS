"""I56 HC-COMPONENT-VET / CL-104 — every grade two-way on a planted tree
(R-24 (a)): a reached module named for a component reads IMPLEMENTED and its
unreached twin BUILT_UNREACHED; nothing anywhere reads ABSENT; a generic-word
collision or a one-word docstring mention reads UNVETTED, never a verdict."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import component_vetting as cv  # noqa: E402


def _tree(tmp_path, files, unreached=()):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (tmp_path / "data" / "health").mkdir(parents=True, exist_ok=True)
    # the census as it is written since F30 (CL-129): every planted file not
    # declared unreached is on the POSITIVE record, under the tree's digest
    from adaptive_apex.health import reach
    (tmp_path / "scripts").mkdir(exist_ok=True)
    (tmp_path / "data" / "health" / "reach.json").write_text(
        json.dumps({"run_on": "2026-10-05", "unreached": list(unreached),
                    "reached_files": sorted(r for r in files
                                            if r.endswith(".py") and r not in set(unreached)),
                    "tree_digest": reach.tree_digest(str(tmp_path))}), encoding="utf-8")
    return str(tmp_path)


def _grade(root, label, loop="CREATION LOOP"):
    g = cv.vet(root, components=[(1, label, loop)])
    return g["rows"][0]["grade"], g["rows"][0]["evidence"]


def test_the_first_part_is_the_anchor():
    assert cv.first_part("Frontier, fabric ledger, return router") == "Frontier"
    assert cv.first_part("Spawn (single-first)") == "Spawn"
    assert cv.anchor("Scorecard & forward lanes") == ["scorecard"]
    assert cv.anchor("Pilot test") == ["pilot", "test"]


def test_reached_named_module_implemented_and_its_unreached_twin_built_unreached(tmp_path):
    root = _tree(tmp_path / "a", {"adaptive_apex/research/pilot_test.py": '"""the pilot"""\n'})
    assert _grade(root, "Pilot test")[0] == "IMPLEMENTED"
    root = _tree(tmp_path / "b", {"adaptive_apex/research/pilot_test.py": '"""the pilot"""\n'},
                 unreached=["adaptive_apex/research/pilot_test.py"])
    g, ev = _grade(root, "Pilot test")
    assert g == "BUILT_UNREACHED" and ev == ["adaptive_apex/research/pilot_test.py"]


def test_nothing_anywhere_is_absent_and_a_mention_is_only_unvetted(tmp_path):
    root = _tree(tmp_path / "a", {"adaptive_apex/research/other.py": '"""unrelated"""\n'})
    assert _grade(root, "Quantum widget")[0] == "ABSENT"
    root = _tree(tmp_path / "b", {"adaptive_apex/research/other.py": '"""x"""\n# a quantum widget, someday\n'})
    assert _grade(root, "Quantum widget")[0] == "UNVETTED"
    # a mention by the checker or a register does not count — they DISCUSS
    root = _tree(tmp_path / "c", {"adaptive_apex/health/check_x.py": '"""the quantum widget check"""\n'})
    assert _grade(root, "Quantum widget")[0] == "ABSENT"


def test_a_generic_first_word_collision_is_unvetted_never_a_verdict(tmp_path):
    # "Per-instrument decay": a reached stem carries only "instrument" — weak
    root = _tree(tmp_path / "a", {"adaptive_apex/compliance/instrument_catalogue.py": '"""catalogue"""\n',
                                  "adaptive_apex/research/decay_x.py": '"""x"""\n'},
                 unreached=["adaptive_apex/research/decay_x.py"])
    g, _ = _grade(root, "Instrument decay")
    assert g == "UNVETTED"
    # weak evidence never supports BUILT_UNREACHED either
    root = _tree(tmp_path / "b", {"adaptive_apex/compliance/instrument_catalogue.py": '"""catalogue"""\n'},
                 unreached=["adaptive_apex/compliance/instrument_catalogue.py"])
    assert _grade(root, "Instrument decay")[0] == "UNVETTED"


def test_a_one_word_anchor_never_matches_by_docstring(tmp_path):
    # "Netting & exclusivity": a reached gate whose head says "netting" is NOT the implementation
    root = _tree(tmp_path / "a", {"adaptive_apex/testing/t2_gate.py": '"""netting is checked elsewhere"""\n'})
    assert _grade(root, "Netting & exclusivity")[0] != "IMPLEMENTED"


def test_a_two_word_phrase_with_a_compound_qualifier_matches_the_head(tmp_path):
    root = _tree(tmp_path / "a", {"adaptive_apex/testing/t1_paper.py":
                                  '"""T1 - the pessimistic-fill paper engine."""\n'})
    assert _grade(root, "Pessimistic paper engine")[0] == "IMPLEMENTED"


def test_the_harness_implements_cross_cutting_components_only(tmp_path):
    files = {"adaptive_apex/health/harness_core.py": '"""the harness core"""\n'}
    root = _tree(tmp_path / "a", files)
    assert _grade(root, "Harness core", loop="CROSS-CUTTING")[0] == "IMPLEMENTED"
    root = _tree(tmp_path / "b", files)
    assert _grade(root, "Harness core", loop="CREATION LOOP")[0] == "ABSENT"


def test_the_receipt_names_the_real_ones_and_the_shadow_cap(tmp_path, monkeypatch):
    root = _tree(tmp_path, {"adaptive_apex/research/pilot_test.py": '"""p"""\n',
                            "adaptive_apex/prospecting/crowding_meter.py": '"""c"""\n'},
                 unreached=["adaptive_apex/prospecting/crowding_meter.py"])
    comps = [(27, "Pilot test", "CREATION LOOP"), (10, "Crowding meter", "PROSPECTING LOOP"),
             (18, "Quantum widget", "CREATION LOOP")]
    monkeypatch.setattr(cv, "vet", lambda r=".", components=None, _v=cv.vet: _v(r, components=comps))
    rec, got = cv.vetting_receipt("2026-10-05", root)
    assert rec.outcome == "AMBER" and "10 Crowding meter BUILT_UNREACHED" in rec.detail
    assert "18 Quantum widget ABSENT" in rec.detail and "27" not in rec.detail.split("||")[0]
    assert "IMPLEMENTED 1, BUILT_UNREACHED 1, ABSENT 1, UNVETTED 0" in rec.detail
    rec, _ = cv.vetting_receipt("2026-10-05", root, shadow=True)
    assert rec.outcome == "SKIPPED" and rec.detail.startswith("SHADOW")
    line = cv.report_line(got)
    assert line.startswith("COMPONENT VETTING (I56)") and "absent 1" in line


def test_no_reach_census_is_unmeasured_never_a_guess(tmp_path):
    (tmp_path / "adaptive_apex").mkdir()
    got = cv.vet(str(tmp_path), components=[(1, "Pilot test", "CREATION LOOP")])
    assert got["measured"] is False and "REACH" in got["why"]

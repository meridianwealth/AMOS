"""F149 / CL-1373 and CL-1327: the verify record's source rule classes a note by its root form only, and a READ
of a verify or re-fetch record re-derives each verdict from the checker's own word and refuses a verdict no
checker run of the record wrote. Plants are RED on the code before this build; each has a GREEN twin on the
same path."""
from adaptive_apex.governance import refetch_record as RR
from adaptive_apex.governance import verify_record as VR

ASK = "## Step 3\n\nThe gate read 17 of 17 RED on head (CL-1153).\n"


def _record(said="VERIFIED", verdict=None, file="scripts/mc_x.py", run="sess-1", runs=("sess-1",)):
    item = VR.claims(ASK)[0]
    rec, _ = VR.apply_source_rule(said, file)
    return {"version": 1, "note": "research/R-X.md",
            "claims": [{"key": item["key"], "claim": item["claim"], "verdict": verdict or rec, "said": said,
                        "file": file, "why": "", "run": run}],
            "runs": [{"session_id": r} for r in runs]}


# ------------------------------------------------------------------ CL-1373: the class of a source
def test_plant_a_gate_output_under_a_research_folder_is_primary_evidence():
    for p in ("research/cl1057/gate_run_subday_cost.json", "research/R-CL1065-gate/step3_run.log",
              "research/f35_runs/mc_r_cl1082_1_run2.txt", "data/research/judged.jsonl",
              "adaptive_apex/research/judge.py", "research/R-CL1155.out.txt",
              r"C:\dev\AdaptiveApex\wt-A13\research\cl1080_runs\run.txt"):
        assert VR.source_class(p) == "primary", p


def test_twin_a_root_research_note_and_a_memory_file_are_notes():
    for p in ("research/R-CL616-6-verifier-four-steps.md", "./research/R-X.md", "research/R-X.md:12",
              "research/R-X.md#section-3", r"C:\dev\AdaptiveApex\wt-A13\research\R-X.md",
              "C:/Users/info/.claude/projects/p/memory/project_a13_resume.md"):
        assert VR.source_class(p) == "note", p
    assert VR.source_class("") == "none"


def test_plant_an_honest_wrong_against_a_gate_output_holds_the_ask():
    assert VR.apply_source_rule("WRONG", "research/cl1057/gate_run_subday_cost.json")[0] == "WRONG"
    assert VR.apply_source_rule("STALE", "research/cl1080_runs/mc_r_cl1080_run.txt")[0] == "STALE"


def test_twin_the_ruled_note_rule_stands_a_verdict_off_a_root_note_is_lead():
    assert VR.apply_source_rule("WRONG", "research/R-X.md")[0] == "LEAD"
    assert VR.apply_source_rule("VERIFIED", "research/R-X.md")[0] == "LEAD"


def test_the_legacy_class_is_kept_for_notes_begun_before_honest_from():
    assert VR.source_class("research/cl1057/gate.json", legacy=True) == "note"
    assert VR.apply_source_rule("WRONG", "research/cl1057/gate.json", legacy=True)[0] == "LEAD"


# ------------------------------------------------------------------ CL-1327: a record's own faults
def test_plant_an_edited_verdict_is_held_when_read_strict():
    rec = _record(said="WRONG", verdict="VERIFIED")             # the checker said WRONG; the file says VERIFIED
    found, _ = VR.owed(ASK, rec, strict=True)
    assert any("where the checker said WRONG" in f for f in found), found
    assert any("verifier read WRONG" in f for f in found), found  # and the re-derived WRONG holds too


def test_plant_a_hand_written_row_is_held_when_read_strict():
    rec = _record(run="typed-by-hand", runs=("sess-1",))
    found, _ = VR.owed(ASK, rec, strict=True)
    assert any("none of the record's checker runs" in f for f in found), found


def test_twin_an_honest_record_is_ready_strict_and_legacy():
    rec = _record()
    assert VR.owed(ASK, rec, strict=True)[0] == []
    assert VR.owed(ASK, rec)[0] == []


def test_the_legacy_read_is_unchanged():
    rec = _record(said="WRONG", verdict="VERIFIED")
    assert VR.owed(ASK, rec)[0] == []                           # what it read before; shown as a fact upstream


def test_plant_a_refetch_row_no_checker_run_wrote_is_held():
    step2 = "| S1 | x | B | https://example.org/a \"quoted\" |\n"
    rows = RR.source_rows(step2)
    assert rows, "the plant needs one source row"
    rec = {"rows": [{"key": rows[0][0], "url": rows[0][1], "verdict": "VERBATIM", "run": "typed"}],
           "runs": [{"session_id": "sess-1"}]}
    assert any("none of the record's checker runs" in f for f in RR.owed(step2, rec, strict=True)[0])
    rec["rows"][0]["run"] = "sess-1"
    assert not any("checker runs" in f for f in RR.owed(step2, rec, strict=True)[0])
    assert RR.run_faults({"rows": [], "runs": []}) == []

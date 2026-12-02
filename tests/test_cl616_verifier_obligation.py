"""F149 / CL-616 role 6 decision 1, V3'' (PROVISIONAL; R-CL616-6 asked, not ruled): an ask's INTERNAL claims
are re-derived from the primary stores by a checker that sees only the bare claims, before the ask is READY.

The RED plant is the gap: a note first committed on or after verify_record.OBLIGATION_FROM, whose step 3 and
results carry internal claims and which has no verify record, reads READY today. Its GREEN twin is the same
path with a record whose verdicts are current and clean. Research note:
research/R-CL616-6-verifier-four-steps.md (pilot RESTATED on (iv), 11e1b99f; parts (a) and (b) built here).
"""
from __future__ import annotations

import inspect
import json

import pytest

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import verify_record as VR

S1 = "## 1. Step 1: break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = ('## 2. Step 2: sources, graded\nThe audit standard says "the auditor shall evaluate the relevance and '
      'reliability of information".\n')
S3 = ("## 3. Step 3: refine\nThe recommendation is O2. The gate was committed alone at 3b2d3887. "
      "It read 17 of 20 claims alike.\n")
P = "## 4. Step 4: pre-registration\nGate: `scripts/mc_demo.py`. Seeds 1, 2.\n"
GATE = "scripts/mc_demo.py"
PSHA = "5000000a"


def _r(extra: str = "") -> str:
    return (f"## 5. Step 4 results, against the pre-registration at {PSHA}\nGate `scripts/mc_demo.py`: GREEN. "
            f"CL-989 is OPEN.{extra}\n")


def _ask(s3: str = S3, r: str = "") -> str:
    return s3 + _r(r)


def _judge(date: str, record, s3: str = S3, r_extra: str = ""):
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", s3), (PSHA, P), ("7000000a", _r(r_extra))]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text, date=date))
    order = ["1000000a", "2000000a", "3000000a", PSHA, "6000000a", "7000000a"]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=(("6000000a", (GATE,)),) if path == GATE else ())

    kw = {"refetch": lambda: None}
    if "verify" in inspect.signature(AR.judge).parameters:      # absent on the unfixed code: the plant reds there
        kw["verify"] = lambda: record
    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b], **kw)


def _record(verdicts, files=None, s3: str = S3, r_extra: str = ""):
    items = VR.claims(_ask(s3, r_extra))
    files = files or ["MILESTONE_LEDGER.md"] * len(items)
    v = {f"C{i:02d}": (verdicts[i - 1], files[i - 1], "why") for i in range(1, len(items) + 1)}
    return VR.build_record("research/R-DEMO.md", items, v, {"session_id": "s-1", "cost_usd": 0.5})


AFTER = VR.OBLIGATION_FROM + "T10:00:00+00:00"
N = len(VR.claims(_ask()))


def test_red_plant_no_verify_record_after_the_obligation_date_is_not_ready():
    v = _judge(AFTER, None)
    assert not v.ready, "an ask whose internal claims nobody re-derived reads READY"
    assert any(f.startswith("V1: no verify record") for f in v.findings), v.findings


def test_green_twin_current_clean_record_is_ready():
    v = _judge(AFTER, _record(["VERIFIED"] * N))
    assert v.ready, v.findings


def test_the_ask_text_yields_its_claims_and_a_pronoun_carries_its_referent():
    items = VR.claims(_ask())
    texts = [c["claim"] for c in items]
    assert "The recommendation is O2." not in texts                 # no marker: not an internal claim
    assert "The gate was committed alone at 3b2d3887." in texts     # a commit hash
    it = next(c for c in items if c["claim"].startswith("It read 17"))
    assert it["referent"] == "The gate was committed alone at 3b2d3887."     # part (b): V04's lesson
    assert any(t == "CL-989 is OPEN." for t in texts)               # a state word and an id
    assert N == 4


def test_structure_digits_alone_are_not_claims():
    assert not VR.is_claim("See step 3 and section 2.4, which D1 and M5 support.")
    assert VR.is_claim("The week had 731 verdict lines.")
    assert VR.is_claim("Hussain ruled it.")


def test_a_wrong_or_stale_verdict_holds_the_ask():
    v = _judge(AFTER, _record(["VERIFIED", "WRONG", "VERIFIED", "STALE"]))
    assert not v.ready
    assert sum("the verifier read" in f for f in v.findings) == 2, v.findings


def test_the_source_rule_is_code_a_note_sourced_verified_is_lead_and_listed_not_held():
    rec = _record(["VERIFIED"] * N, files=["research/R-X.md", "C:/Users/u/.claude/projects/p/memory/m.md",
                                           "", "data/governance/x.jsonl"])
    by = {r["claim"][:12]: r for r in rec["claims"]}
    assert [r["verdict"] for r in rec["claims"]].count("LEAD") == 3
    assert all(r["said"] == "VERIFIED" for r in rec["claims"])          # what the checker said is kept
    assert any("note-only" in (r.get("override") or "") for r in by.values())
    v = _judge(AFTER, rec)
    assert v.ready, v.findings                                          # LEAD is listed, never held
    assert "3 claim(s) rest only on a note" in v.facts["verify_lead"]


def test_a_wrong_read_off_a_note_is_lead_not_a_hold():
    assert VR.apply_source_rule("WRONG", "research/R-X.md")[0] == "LEAD"
    assert VR.apply_source_rule("WRONG", "MILESTONE_LEDGER.md")[0] == "WRONG"
    assert VR.apply_source_rule("UNVERIFIABLE", "")[0] == "UNVERIFIABLE"
    assert VR.apply_source_rule("STALE", "git:3b2d3887")[0] == "STALE"


def test_an_edited_claim_reopens_its_check():
    rec = _record(["VERIFIED"] * N)
    v = _judge(AFTER, rec, s3=S3.replace("17 of 20", "18 of 20"))
    assert not v.ready
    assert any("have no verdict for their current text" in f for f in v.findings), v.findings


def test_a_note_begun_before_the_obligation_date_is_unaffected():
    v = _judge("2026-12-02T10:00:00+00:00", None)
    assert v.ready, v.findings
    assert "verify" not in v.facts


def test_source_grade_tables_are_left_to_the_refetch_check():
    t = "| Grade | Source |\n|---|---|\n| A | Petrovic 2021, 14 projects |\n| x | y |\n"
    assert VR.claims(t) == []


def test_parse_takes_the_last_verdict_object_and_refuses_a_bad_verdict():
    text = 'C01 ok\n{"x": 1}\n{"C01": {"v": "VERIFIED", "file": "MILESTONE_LEDGER.md", "why": "add. 1442"}, ' \
           '"C02": "LEAD"}'
    assert VR.parse_verdicts(text, 2) == {"C01": ("VERIFIED", "MILESTONE_LEDGER.md", "add. 1442"),
                                          "C02": ("LEAD", "", "")}
    with pytest.raises(ValueError):
        VR.parse_verdicts('{"C01": "MAYBE"}', 1)
    with pytest.raises(ValueError):
        VR.parse_verdicts('{"C01": "VERIFIED"}', 2)


def test_the_prompt_carries_bare_claims_and_never_the_note():
    items = VR.claims(_ask())
    p = VR.checker_prompt(items, "2026-12-03")
    assert "C01 | as of 2026-12-03 | " in p
    assert "Step 3" not in p and "refine" not in p and "recommendation is O2" not in p
    assert "[refers back to: The gate was committed alone at 3b2d3887.]" in p


def test_the_record_writer_refuses_a_path_outside_research(tmp_path):
    with pytest.raises(ValueError):
        VR.write_record(tmp_path / "artifacts" / "x.verify.json", {"claims": []})
    with pytest.raises(ValueError):
        VR.write_record(tmp_path / "research" / "x.json", {"claims": []})


def _tool():
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "verify_claims_tool", pathlib.Path(__file__).resolve().parents[1] / "tools" / "verify_claims.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_the_tool_batches_and_writes_verdicts_only_from_the_checker_runs(tmp_path):
    tool = _tool()
    note = tmp_path / "research" / "R-DEMO.md"
    note.parent.mkdir()
    note.write_text("# R-DEMO\n" + S1 + S2 + S3 + P + _r(), encoding="utf-8")
    prompts = []

    def fake_run(prompt):
        prompts.append(prompt)
        n = prompt.count("\nC")
        body = {f"C{i:02d}": {"v": "VERIFIED", "file": "research/R-DEMO.md" if i == 1 else "MILESTONE_LEDGER.md",
                              "why": "w"} for i in range(1, n + 1)}
        if len(prompts) == 2:
            body["C01"] = {"v": "WRONG", "file": "data/governance/x.jsonl", "why": "w"}
        return {"text": json.dumps(body), "session_id": f"fake-{len(prompts)}", "cost_usd": 0.4, "model_ids": ["m"]}

    rc = tool.run_check(str(note), "research/R-DEMO.md", runner=fake_run, as_of="2026-12-03", batch=3)
    assert len(prompts) == 2                                # 4 claims in batches of 3
    assert rc == 1                                          # a WRONG: the exit code says so
    assert "READ-ONLY VERIFIER" in prompts[0] and "Step 3" not in prompts[0]
    rec = json.loads((tmp_path / "research" / "R-DEMO.verify.json").read_text(encoding="utf-8"))
    assert sorted(r["verdict"] for r in rec["claims"]) == ["LEAD", "VERIFIED", "VERIFIED", "WRONG"]
    assert [r["session_id"] for r in rec["runs"]] == ["fake-1", "fake-2"]


def test_the_checker_run_is_read_only_and_runs_in_the_live_tree():
    tool = _tool()
    allowed = tool.READ_ONLY.split(",")
    assert not any(t in allowed for t in ("Write", "Edit", "Bash", "WebFetch", "PowerShell"))
    assert all(t.startswith(("Read", "Grep", "Glob", "Bash(git ")) for t in allowed)
    assert {"Write", "Edit", "WebFetch", "WebSearch", "Agent"} <= set(tool.DENIED.split(","))
    src = inspect.getsource(tool.live_runner)
    assert "live_root" in src and "guarded_run" in src

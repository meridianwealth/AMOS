"""F149 / CL-616 role 4 decision 2, D2-g (PROVISIONAL; R-CL616-4 asked, not ruled): an ask's external sources
are re-read by a checker's own run before the ask is READY.

The RED plant is the gap: a note dated after OBLIGATION_FROM whose step 2 cites external sources and carries
no re-fetch record reads READY today. Its GREEN twin is the same path with a record whose verdicts are
current and clean. Research note: research/R-CL616-4-research-leg-four-steps.md (pilot STANDS, c52f8295).
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import refetch_record as RR

ROW_A = ('| A | Jergas and Baethge 2015, [PeerJ](https://example.org/peerj-1364) | PRIMARY | 25.4% | '
         '"one fourth of all references is wrong or problematic" | content errors |')
ROW_B = ('| B | Winters et al., [SWE at Google ch. 23](https://example.org/swe/ch23) | PRIMARY | none | '
         '"running tests is usually left to individual engineer discretion" | code tests |')
ROW_GONE = ('| E | Someone 2020, [abstract](https://example.org/abs) | ABSTRACT | x | "abstract-only, NOT USED" '
            '| x |')

S1 = "## 1. Step 1: break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = "## 2. Step 2: sources, graded\n| Grade | Source | Depth | Figure | Verbatim | Scope |\n|---|---|---|---|---|---|\n" \
     + ROW_A + "\n" + ROW_B + "\n" + ROW_GONE + "\n"
S3 = "## 3. Step 3: refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = "## 4. Step 4: pre-registration\nGate: `scripts/mc_demo.py`. Seeds 1, 2.\n"
GATE = "scripts/mc_demo.py"
PSHA = "5000000a"


def _r() -> str:
    return f"## 5. Step 4 results, against the pre-registration at {PSHA}\nGate `scripts/mc_demo.py`: GREEN.\n"


def _judge(date: str, record, s2: str = S2):
    steps = [("1000000a", S1), ("2000000a", s2), ("3000000a", S3), (PSHA, P), ("7000000a", _r())]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text, date=date))
    order = ["1000000a", "2000000a", "3000000a", PSHA, "6000000a", "7000000a"]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=(("6000000a", (GATE,)),) if path == GATE else ())

    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b],
                    refetch=lambda: record)


def _record(verdicts):
    rows = RR.source_rows(S2)
    v = {f"S{i:02d}": (verdicts[i - 1], "why") for i in range(1, len(rows) + 1)}
    return RR.build_record("research/R-DEMO.md", rows, v, {"session_id": "s-1", "cost_usd": 0.5})


AFTER = RR.OBLIGATION_FROM + "T10:00:00+00:00"


def test_red_plant_no_record_after_the_obligation_date_is_not_ready():
    v = _judge(AFTER, None)
    assert not v.ready
    assert any(f.startswith("R1: no re-fetch record") for f in v.findings), v.findings


def test_green_twin_current_clean_record_is_ready():
    v = _judge(AFTER, _record(["VERIFIED", "VERIFIED"]))
    assert v.ready, v.findings
    assert v.facts["refetch"] == "2/2 rows checked"


def test_a_defect_verdict_holds_the_ask():
    v = _judge(AFTER, _record(["VERIFIED", "PARTIAL"]))
    assert not v.ready
    assert any("re-fetch read PARTIAL" in f for f in v.findings), v.findings


def test_unreadable_rows_are_listed_never_held():
    v = _judge(AFTER, _record(["UNFETCHABLE", "SUMMARY-ONLY"]))
    assert v.ready, v.findings
    assert "2 row(s) nobody could read" in v.facts["refetch_unread"]


def test_an_edited_row_reopens_its_check():
    rec = _record(["VERIFIED", "VERIFIED"])
    edited = S2.replace("25.4%", "25.5%")
    v = _judge(AFTER, rec, s2=edited)
    assert not v.ready
    assert any("have no re-fetch verdict for their current text" in f for f in v.findings), v.findings


def test_a_note_begun_before_the_obligation_date_is_unaffected():
    v = _judge("2026-11-29T10:00:00+00:00", None)
    assert v.ready, v.findings
    assert "refetch" not in v.facts


def test_rows_marked_not_used_and_separators_are_not_owed():
    rows = RR.source_rows(S2)
    assert [u for _, u, _ in rows] == ["https://example.org/peerj-1364", "https://example.org/swe/ch23"]


def test_parse_takes_the_last_verdict_object_and_refuses_a_bad_verdict():
    text = 'S01 VERIFIED ok\n{"note": 1}\n{"S01": {"v": "VERIFIED", "why": "on page"}, "S02": "ABSENT"}'
    assert RR.parse_verdicts(text, 2) == {"S01": ("VERIFIED", "on page"), "S02": ("ABSENT", "")}
    with pytest.raises(ValueError):
        RR.parse_verdicts('{"S01": "MAYBE"}', 1)
    with pytest.raises(ValueError):
        RR.parse_verdicts('{"S01": "VERIFIED"}', 2)


def test_a_partial_rerun_keeps_current_verdicts_and_drops_stale_ones():
    rec = _record(["VERIFIED", "PARTIAL"])
    edited = S2.replace("25.4%", "25.5%")
    rows = RR.source_rows(edited)
    rerun = RR.build_record("research/R-DEMO.md", rows[:1], {"S01": ("VERIFIED", "fixed")},
                            {"session_id": "s-2"}, prior=rec, current=[k for k, _, _ in rows])
    keys = {r["key"]: r["verdict"] for r in rerun["rows"]}
    assert keys == {rows[0][0]: "VERIFIED", rows[1][0]: "PARTIAL"}      # the edited row's old key is gone
    assert len(rerun["runs"]) == 2


def test_the_record_writer_refuses_a_path_outside_research(tmp_path):
    with pytest.raises(ValueError):
        RR.write_record(tmp_path / "artifacts" / "gate" / "x.refetch.json", {"rows": []})
    with pytest.raises(ValueError):
        RR.write_record(tmp_path / "research" / "x.json", {"rows": []})


def test_the_tool_writes_verdicts_only_from_the_checker_run(tmp_path, monkeypatch):
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "refetch_check_tool", pathlib.Path(__file__).resolve().parents[1] / "tools" / "refetch_check.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    note = tmp_path / "research" / "R-DEMO.md"
    note.parent.mkdir()
    note.write_text("# R-DEMO\n" + S1 + S2, encoding="utf-8")
    seen = {}

    def fake_run(prompt):
        seen["prompt"] = prompt
        return {"text": 'S01 ok\n{"S01": {"v": "VERIFIED", "why": "on page"}, "S02": {"v": "PARTIAL", "why": '
                        '"drops usually"}}', "session_id": "fake-1", "cost_usd": 0.4, "model_ids": ["m"]}

    rc = tool.run_check(str(note), "research/R-DEMO.md", runner=fake_run)
    assert rc == 1                                    # a defect read: the tool says so in its exit code
    assert "web fetch and web search only" in seen["prompt"] and "S02 | " + ROW_B in seen["prompt"]
    rec = json.loads((tmp_path / "research" / "R-DEMO.refetch.json").read_text(encoding="utf-8"))
    assert sorted(r["verdict"] for r in rec["rows"]) == ["PARTIAL", "VERIFIED"]
    assert rec["runs"][0]["session_id"] == "fake-1"

"""F173 / CL-693: the cut-over measurement's reader, `scripts/measure_cutover.py`, against the rules
pre-registered in `research/R-F171-before-after-prereg.md` (834b3f07). Synthetic transcripts only: no
real session is read here."""
from __future__ import annotations

import json
import os
import random

import pytest

from scripts import measure_cutover as M

_n = [0]


def _uid():
    _n[0] += 1
    return f"u{_n[0]}"


def user(t, text, sid="s1", entry="cli"):
    return {"type": "user", "timestamp": t, "sessionId": sid, "entrypoint": entry,
            "message": {"role": "user", "content": text}}


def call(t, prompt, *, mid=None, tools=(), model="claude-opus-5-5", sid="s1", entry="cli", out=10):
    content = [{"type": "tool_use", "id": tid, "name": name, "input": inp} for tid, name, inp in tools]
    return {"type": "assistant", "timestamp": t, "sessionId": sid, "entrypoint": entry,
            "message": {"id": mid or _uid(), "model": model, "content": content,
                        "usage": {"input_tokens": 2, "cache_creation_input_tokens": prompt - 2,
                                  "cache_read_input_tokens": 0, "output_tokens": out}}}


def result(t, tid, text, sid="s1"):
    return {"type": "user", "timestamp": t, "sessionId": sid,
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": text}]}}


def bash(tid, cmd):
    return (tid, "Bash", {"command": cmd})


def compact(t, sid="s1"):
    return {"type": "system", "subtype": "compact_boundary", "timestamp": t, "sessionId": sid}


def inject(t, text, sid="s1"):
    return {"type": "attachment", "timestamp": t, "sessionId": sid,
            "attachment": {"type": "hook_success", "content": M.HOOK_HEAD + " (from POINTERS.md):\n" + text}}


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return str(path)


def builder(tmp_path, name, t, prompt, *, extra=(), sid=None, entry="cli", model="claude-opus-5-5"):
    sid = sid or name
    rows = [user(t, "go", sid=sid, entry=entry),
            call(t, prompt, sid=sid, entry=entry, model=model,
                 tools=[bash(name + "-c", "py -3.14 tools/fold_claim.py claim F1 --session A1")])]
    rows.extend(extra)
    return M.read_session(write(tmp_path / "proj" / f"{name}.jsonl", rows))


# ---------------------------------------------------------------- section 1: what a session loaded

def test_a_segment_is_classified_by_its_first_call_size_never_by_date_alone(tmp_path):
    after_big = builder(tmp_path, "a", "2026-11-14T09:00:00Z", 130_000)
    after_small = builder(tmp_path, "b", "2026-11-14T09:00:00Z", 96_000)
    before_small = builder(tmp_path, "c", "2026-11-10T09:00:00Z", 96_000)
    edge = builder(tmp_path, "d", "2026-11-10T09:00:00Z", M.OLD_MIN_PROMPT)
    assert after_big.kind == "OLD"            # a session after the landing that loaded the old file
    assert after_small.kind == "CORE"
    assert before_small.kind == "UNCLASSIFIED"
    assert edge.kind == "OLD"                 # "at or above"
    assert M.window_of(after_big) is None and M.window_of(after_small) == "after"
    assert M.window_of(before_small) is None and M.window_of(edge) == "before"


def test_clear_and_compaction_each_cut_a_segment_and_a_session_of_both_kinds_is_mixed(tmp_path):
    t = "2026-11-13T09:00:00Z"
    s = builder(tmp_path, "m", t, 130_000, extra=[
        call("2026-11-13T09:05:00Z", 140_000),               # same segment: no cut
        compact("2026-11-13T10:00:00Z"),
        call("2026-11-13T10:01:00Z", 50_000),                # before the landing and small: UNCLASSIFIED
        user("2026-11-13T10:30:00Z", "<command-name>/clear</command-name>"),
        call("2026-11-13T10:31:00Z", 95_000),                # after the landing: CORE
    ])
    assert [g.kind for g in s.segments] == ["OLD", "UNCLASSIFIED", "CORE"]
    assert s.compactions == 1 and s.kind == "UNCLASSIFIED"
    s2 = builder(tmp_path, "m2", t, 130_000, extra=[
        user("2026-11-13T10:30:00Z", "<command-name>/clear</command-name>"), call("2026-11-13T10:31:00Z", 95_000)])
    assert s2.kind == "MIXED" and M.window_of(s2) is None


# ------------------------------- CL-693 RULED 2026-11-13: the placebo's early half, widened and by DATE

def test_the_placebo_window_is_the_ruled_two_weeks():
    """Hussain, "recommendation taken" (ledger note under addendum 1208): 2026-10-23 to 11-05."""
    assert M.PLACEBO_EARLY == ("2026-10-23", "2026-11-05")


def test_in_the_placebo_window_a_session_is_classed_by_DATE_not_by_size(tmp_path):
    """RED plant: the old file was smaller then (first calls from 110,644), so section 1's size rule
    called these UNCLASSIFIED and the window held 10 sessions, under section 5's 20."""
    small = builder(tmp_path, "p1", "2026-10-25T09:00:00Z", 110_644)
    assert small.kind == "UNCLASSIFIED"                       # the size rule itself is unchanged
    assert M.window_of(small) == "placebo_early"
    widened = builder(tmp_path, "p2", "2026-10-23T00:00:01Z", 130_000)
    assert M.window_of(widened) == "placebo_early"            # inclusive, the new first day


def test_the_by_date_rule_holds_only_inside_the_placebo_window_and_only_before_the_landing(tmp_path):
    """GREEN twin: the same session shapes outside the window, and a placebo-dated session that ran
    past the landing into the core file, are not placebo sessions."""
    assert M.window_of(builder(tmp_path, "q1", "2026-10-31T09:00:00Z", 130_000)) == "placebo_early"
    assert M.window_of(builder(tmp_path, "q2", "2026-10-22T23:59:59Z", 130_000)) is None
    assert M.window_of(builder(tmp_path, "q3", "2026-11-08T09:00:00Z", 110_644)) is None   # before: size rules
    crossed = builder(tmp_path, "q4", "2026-11-05T09:00:00Z", 130_000, extra=[
        user("2026-11-13T11:00:00Z", "<command-name>/clear</command-name>"),
        call("2026-11-13T11:01:00Z", 95_000)])
    assert crossed.kind == "MIXED" and M.window_of(crossed) is None


def test_a_builder_is_an_interactive_session_that_RAN_the_commit_or_claim_route(tmp_path):
    mention = M.read_session(write(tmp_path / "p" / "x.jsonl", [
        user("2026-11-10T09:00:00Z", "run tools/safe_commit.py and tools/fold_claim.py claim later"),
        call("2026-11-10T09:00:01Z", 130_000)]))
    headless = builder(tmp_path, "h", "2026-11-10T09:00:00Z", 130_000, entry="sdk-cli")
    real = builder(tmp_path, "r", "2026-11-10T09:00:00Z", 130_000)
    assert not mention.builder and not headless.builder and real.builder


def test_usage_is_counted_once_per_message_id(tmp_path):
    s = builder(tmp_path, "u", "2026-11-10T09:00:00Z", 130_000, extra=[
        call("2026-11-10T09:01:00Z", 131_000, mid="same", out=5),
        call("2026-11-10T09:01:01Z", 131_000, mid="same", out=7)])   # a streamed message written twice
    v = M.measures(s, {}, {})
    assert v["m4_output"] == 10 + 7
    assert v["m4_cache_creation"] == (130_000 - 2) + (131_000 - 2)
    assert v["m4_first_prompt"] == 130_000


# ---------------------------------------------------------------- section 2: the measures

def test_m1_joins_a_close_by_the_job_id_its_submit_printed_and_reads_the_FIRST_run(tmp_path):
    jid, other = "F1-20261110T100000Z-7", "F2-20261110T110000Z-8"
    s = builder(tmp_path, "c", "2026-11-10T09:00:00Z", 130_000, extra=[
        call("2026-11-10T10:00:00Z", 131_000,
             tools=[bash("sub", "py -3.14 tools/close_queue.py submit F1-X --session A1")]),
        result("2026-11-10T10:00:01Z", "sub", f"QUEUED {jid}")])
    closes = M.closes_from([
        {"event": "submitted", "id": jid, "cluster": "F1-X", "session": "A1", "t": "2026-11-10T10:00:00Z"},
        {"event": "finished", "id": jid, "outcome": "DIED"},
        {"event": "finished", "id": jid, "outcome": "CLOSED"},
        {"event": "submitted", "id": other, "cluster": "F2", "session": "A2", "t": "2026-11-10T11:00:00Z"},
        {"event": "finished", "id": other, "outcome": "CLOSED"}])
    v = M.measures(s, closes, {})
    assert v["closes"] == 1 and v["m1_first_close_passed"] == 0.0   # the first run died: not a first-time pass


def test_m1_falls_back_to_cluster_name_and_time_and_never_counts_a_rerun(tmp_path):
    jid, rr = "F1-20261110T100000Z-7", "F1-20261110T120000Z-9"
    s = builder(tmp_path, "f", "2026-11-10T09:00:00Z", 130_000, extra=[
        call("2026-11-10T10:00:00Z", 131_000,
             tools=[bash("sub", "py -3.14 tools/close_queue.py submit F1-X --session A1")])])
    closes = M.closes_from([
        {"event": "submitted", "id": jid, "cluster": "F1-X", "session": "A1", "t": "2026-11-10T10:00:05Z"},
        {"event": "finished", "id": jid, "outcome": "CLOSED"},
        {"event": "submitted", "id": rr, "cluster": "F1-X", "session": "A1", "t": "2026-11-10T10:01:00Z",
         "rerun_of": jid},
        {"event": "finished", "id": rr, "outcome": "NOT_CLOSED"}])
    v = M.measures(s, closes, {})
    assert v["closes"] == 1 and v["m1_first_close_passed"] == 1.0


def test_m2_m3_and_m9_read_runs_skills_refusals_and_claim_to_submit(tmp_path):
    s = builder(tmp_path, "k", "2026-11-10T09:00:00Z", 130_000, sid="SID", extra=[
        call("2026-11-10T09:10:00Z", 131_000, sid="SID", tools=[
            ("sk", "Skill", {"skill": "build-method"}),
            bash("h", "py -3.14 tools/handoff_check.py F1 --no-tests")]),
        call("2026-11-10T09:30:00Z", 131_000, sid="SID", tools=[
            bash("s", "py -3.14 tools/close_queue.py submit F1 --session A1")])])
    refusals = {"SID": [{"mode": "REFUSE"}, {"mode": "REPORT"}, {"mode": "REPORT"}]}
    v = M.measures(s, {}, refusals)
    assert v["m2_never_handoff_check"] == 0 and v["m2_never_build_method"] == 0
    assert v["m2_never_record_ruling"] == 1 and v["m2_never_log_fault"] == 1
    assert (v["m3_refuse"], v["m3_report"]) == (1, 2)
    assert v["m9_tool_calls"] == 3 and v["m9_minutes"] == 30.0


def test_m7_counts_an_injection_relevant_only_if_a_named_artefact_is_used_within_15_calls(tmp_path):
    row = "| What? | `adaptive_apex/governance/foo.py` |"
    near = [call(f"2026-11-14T09:{i:02d}:00Z", 96_000, tools=[bash(f"n{i}", "ls")]) for i in range(1, 5)]
    use = call("2026-11-14T09:30:00Z", 96_000, tools=[("rd", "Read", {"file_path": "C:\\r\\adaptive_apex\\governance\\foo.py"})])
    s_hit = builder(tmp_path, "i1", "2026-11-14T09:00:00Z", 96_000, extra=[inject("2026-11-14T09:00:30Z", row)] + near + [use])
    far = [call(f"2026-11-14T10:{i:02d}:00Z", 96_000, tools=[bash(f"f{i}", "ls")]) for i in range(16)]
    s_miss = builder(tmp_path, "i2", "2026-11-14T09:00:00Z", 96_000, extra=[inject("2026-11-14T09:00:30Z", row)] + far + [use])
    assert (M.measures(s_hit, {}, {})["m7_relevant"], M.measures(s_hit, {}, {})["m7_injections"]) == (1, 1)
    assert M.measures(s_miss, {}, {})["m7_relevant"] == 0


# ---------------------------------------------------------------- sections 3 and 5: the rule and the read

def test_moved_needs_the_interval_AND_a_difference_larger_than_the_placebo():
    rng = random.Random(1)
    a, b = [0.0] * 15 + [1.0] * 15, [1.0] * 28 + [0.0] * 2       # 0.5 -> 0.93
    assert M.compare(a, b, 0.1, rng)["verdict"] == "MOVED"
    assert M.compare(a, b, 0.6, rng)["verdict"] == "NO DETECTABLE CHANGE"      # two old weeks differ as much
    assert M.compare(a, b, None, rng)["verdict"].startswith("NO PLACEBO: interval excludes zero")
    assert M.compare(a, a, 0.0, rng)["verdict"] == "NO DETECTABLE CHANGE"


def test_under_twenty_sessions_a_side_gives_counts_and_no_rate():
    r = M.compare([1.0] * 19, [0.0] * 40, 0.0, random.Random(1))
    assert r["verdict"] == "COUNTS ONLY" and "mean_early" not in r and r["sum_early"] == 19
    g = {"placebo_early": [{"m5_compactions": 1}] * 19, "before": [{"m5_compactions": 0}] * 40}
    assert M.placebo_diffs(g)["m5_compactions"] is None


def _cohort(tmp_path, n_before, n_after):
    ss = [builder(tmp_path, f"b{i}", f"2026-11-{6 + i % 7:02d}T09:00:00Z", 130_000) for i in range(n_before)]
    ss += [builder(tmp_path, f"a{i}", "2026-11-14T09:00:00Z", 96_000) for i in range(n_after)]
    return ss


def test_after_window_outcomes_are_NOT_read_before_the_first_read_condition(tmp_path):
    ss = _cohort(tmp_path, 25, 20)
    rep = M.run(ss, {}, {}, on="2026-11-18")
    assert rep["first_read"] == {"after_sessions": 20, "due": False, "rule": rep["first_read"]["rule"]}
    assert isinstance(rep["comparison"], str) and rep["comparison"].startswith("NOT READ")
    assert "after" not in rep["described"]
    assert M.run(ss, {}, {}, on="2026-11-18", placebo_only=True)["first_read"]["due"] is False


def test_the_first_read_opens_at_forty_sessions_or_on_the_27th(tmp_path):
    assert M.first_read_due(40, "2026-11-14") and M.first_read_due(3, "2026-11-27")
    assert not M.first_read_due(39, "2026-11-26")
    rep = M.run(_cohort(tmp_path, 25, 40), {}, {}, on="2026-11-18")
    assert rep["first_read"]["due"] is True and "after" in rep["described"]
    assert set(rep["comparison"]) == {f"{s}{h}" for s in ("pooled", "opus", "other")
                                      for h in ("", "_before_fix", "_after_fix")}
    assert rep["comparison"]["pooled"]["rows"]["m5_compactions"]["n_late"] == 40


def test_the_cli_writes_counts_and_never_transcript_text(tmp_path):
    secret = "PRIVATE-WORDS-OF-THE-OWNER"
    proj = tmp_path / "projects" / "C--dev-AdaptiveApex-x"
    write(proj / "s.jsonl", [user("2026-11-10T09:00:00Z", secret),
                             call("2026-11-10T09:00:01Z", 130_000,
                                  tools=[bash("c", f"py -3.14 tools/fold_claim.py claim F1 # {secret}")])])
    out = tmp_path / "o" / "r.json"
    rc = M.main(["--on", "2026-11-13", "--out", str(out), "--projects", str(tmp_path / "projects"),
                 "--close-record", str(tmp_path / "none1"), "--shell-record", str(tmp_path / "none2")])
    text = out.read_text(encoding="utf-8")
    assert rc == 0 and secret not in text and json.loads(text)["windows"] == {"before": 1}


def test_on_must_be_a_date_and_is_required():
    with pytest.raises(SystemExit):
        M.main(["--out", "x.json"])
    with pytest.raises(SystemExit):
        M.main(["--on", "today", "--out", "x.json"])

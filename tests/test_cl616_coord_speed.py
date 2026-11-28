"""F149 / CL-616 role 2 — RP-COORD-1's speed measures and its forward block (`adaptive_apex/governance/coord_speed.py`).

Hermetic: every event is synthetic. The reproduction of the baseline on the real transcripts is recorded in
the commit that added the module (S1 n=86 median 14.0; S2 n=333 p75 300.4; S3 32; S4 91.8 a day)."""
from __future__ import annotations

import json

from adaptive_apex.governance import coord_speed as C

DAY0 = "2026-11-14T09:00:00Z"


def ev(ts, d, peer=None, text=""):
    return C.Event(ts, d, peer, text)


def test_the_patterns_are_the_baselines_verbatim():
    # pinned so a forward figure is never measured by a different instrument than its baseline
    assert C.CHASE.pattern.startswith(r"\b(has|have|did|is|are)\b[^?\n]{0,60}\b(finish|finished|done|landed|closed")
    assert C.HANDOFF.pattern == r"\bLANDED\b.*\bSUITE\b|hand-?off report|STILL OPEN IN THIS CLUSTER"
    assert C.ASK.pattern == r"FOR HUSSAIN|ruling|provisional|needs? (?:his|Hussain)"
    assert C.BASELINE == {"S1_median_min": 14.0, "S2_p75_min": 300.0, "S3_genuine": 25, "S3_days": 24}
    assert (C.BLOCK_DAYS, C.S3_PASS_MAX) == (14, 8)


def test_quant_is_the_scripts_rule():
    q = C.quant([1, 2, 3, 4])
    assert q == {"n": 4, "median": 2.5, "p75": 4, "p90": 4}


def test_s1_times_a_hand_off_report_to_the_next_hand_and_censors_a_report_never_handed():
    E = [ev("2026-11-14T10:00:00Z", "in", "A2", "LANDED x ... SUITE 3 passed"),
         ev("2026-11-14T10:20:00Z", "out", "A2", "next cluster for you: take F12-ENSEMBLE-STATION"),
         ev("2026-11-14T11:00:00Z", "in", "A3", "hand-off report: done"),
         ev("2026-11-15T12:00:00Z", "out", "A3", "take F13-OTHER")]       # past 24 h: censored
    out, cens = C.s1(E)
    assert out == [20.0] and cens == 1


def test_s2_times_an_ask_to_its_ruling_relayed_on_the_same_id():
    E = [ev("2026-11-14T10:00:00Z", "in", "A2", "FOR HUSSAIN: CL-616 needs a ruling"),
         ev("2026-11-14T13:00:00Z", "out", "A2", "CL-616 RULED by Hussain"),
         ev("2026-11-14T13:30:00Z", "in", "A3", "provisional on CL-700")]
    out, cens = C.s2(E)
    assert out == [180.0] and cens == 1


def test_candidates_show_the_labeller_the_message_and_nothing_of_the_hypothesis():
    E = [ev("2026-11-14T10:00:00Z", "human", text="is f22 still stuck?"),
         ev("2026-11-14T11:00:00Z", "human", text="yes")]
    c = C.candidates(E)
    assert [x["id"] for x in c] == ["C1"] and set(c[0]) == {"id", "ts", "text"}
    blob = json.dumps(c).lower()
    assert "s3" not in blob and "chase" not in blob and "pass" not in blob


def _block(chases, s1_min=10, s2_min=120, replies_per_day=90):
    E = []
    for i in range(chases):
        E.append(ev(f"2026-11-1{5 + i % 5}T0{i % 9}:00:00Z", "human", text="which sessions are idle?"))
    E += [ev("2026-11-15T10:00:00Z", "in", "A2", "hand-off report"),
          ev(f"2026-11-15T10:{s1_min:02d}:00Z", "out", "A2", "take F12-ENSEMBLE-STATION")]
    E += [ev("2026-11-16T10:00:00Z", "in", "A4", "FOR HUSSAIN CL-900"),
          ev(f"2026-11-16T{10 + s2_min // 60:02d}:{s2_min % 60:02d}:00Z", "out", "A4", "CL-900 RULED")]
    E += [ev(f"2026-11-{14 + d % 14:02d}T12:00:00Z", "reply") for d in range(replies_per_day * 14)]
    return E


def _labels(E, genuine):
    c = C.candidates(C.window(E, DAY0, C.BLOCK_DAYS))
    return {x["id"]: i < genuine for i, x in enumerate(c)}


AFTER = "2026-11-28T10:00:00Z"


def test_twin_a_block_of_eight_genuine_chases_with_the_guards_holding_passes():
    E = _block(10)
    r = C.score_block(E, DAY0, _labels(E, 8), 91.8, now=AFTER)
    assert r["verdict"] == "PASS", r


def test_plant_nine_genuine_chases_fail():
    E = _block(10)
    r = C.score_block(E, DAY0, _labels(E, 9), 91.8, now=AFTER)
    assert r["verdict"] == "FAIL" and r["checks"]["S3 at most 8"] is False


def test_plant_s3_met_by_flooding_him_fails_on_the_s4_guard():
    E = _block(10, replies_per_day=130)                  # 130 > 91.8 * 4/3 = 122.4
    r = C.score_block(E, DAY0, _labels(E, 2), 91.8, now=AFTER)
    assert r["verdict"] == "FAIL" and r["checks"]["S4 rises by at most a third"] is False


def test_plant_an_s2_p75_that_does_not_fall_fails():
    E = _block(10, s2_min=300)
    r = C.score_block(E, DAY0, _labels(E, 2), 91.8, now=AFTER)
    assert r["checks"]["S2 p75 falls"] is False and r["verdict"] == "FAIL"


def test_plant_an_s1_median_that_rises_fails():
    E = _block(10, s1_min=30)
    r = C.score_block(E, DAY0, _labels(E, 2), 91.8, now=AFTER)
    assert r["checks"]["S1 median does not rise"] is False and r["verdict"] == "FAIL"


def test_an_unfinished_block_or_an_unlabelled_one_is_pending_never_a_verdict():
    E = _block(10)
    early = C.score_block(E, DAY0, _labels(E, 0), 91.8, now="2026-11-20T00:00:00Z")
    unlabelled = C.score_block(E, DAY0, None, 91.8, now=AFTER)
    partial = C.score_block(E, DAY0, {"C1": True}, 91.8, now=AFTER)
    assert {early["verdict"], unlabelled["verdict"], partial["verdict"]} == {"PENDING"}


def test_events_outside_the_block_do_not_count():
    E = [ev("2026-11-13T09:00:00Z", "human", text="which sessions are idle?"),
         ev("2026-11-28T09:00:01Z", "human", text="which sessions are idle?")]
    assert C.candidates(C.window(E, DAY0, C.BLOCK_DAYS)) == []


def test_the_baseline_window_is_the_one_that_produced_the_ruled_figures():
    assert (C.BASELINE_START, C.BASELINE_END) == ("2026-10-15T00:00:00Z", "2026-11-13T11:07:00Z")
    E = [ev("2026-11-13T11:06:21Z", "reply"), ev("2026-11-13T11:08:00Z", "reply")]
    assert len([e for e in C.baseline_window(E) if e.dir == "reply"]) == 1


def test_day_0_is_pinned_to_the_coordinators_restart_and_the_registry_names_it():
    from adaptive_apex.governance import agent_roles as AR
    assert C.BLOCK_DAY0 == "2026-11-13T20:09:00Z"
    assert "2026-11-13T20:09Z" in AR.REPLAYS["RP-COORD-1"].what

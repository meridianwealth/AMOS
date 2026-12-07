"""F257 / CL-946, PROVISIONAL R-CL946-5: the batched close in SHADOW (research/R-CL946-close-queue-backlog.md
section 35). Plants P1-P6 each read RED on a naive reader (one that blames the newest commit's cluster for every new
failure) and must be read right by the batch; the twin is an all-GREEN window where every enrolled cluster is
CLOSABLE."""
from __future__ import annotations

from dataclasses import asdict

from adaptive_apex.governance import batch_close as BC

GATE = "scripts/mc_planted.py"
CLOSURE = {"adaptive_apex/planted/core.py"}
ALL_OK = {k: True for k in BC.CHEAP}


def _window(n=16, sessions=None):
    sessions = sessions or [f"S{i % 4}" for i in range(n)]
    return [BC.Commit(sha=f"{i:02d}" * 20, t=1_000 + i, session=sessions[i], day="2026-12-05") for i in range(n)]


def _claims():
    return [{"verb": "claim", "session": f"S{j}", "cluster": f"F{j}-PLANT", "on": "2026-12-04"} for j in range(4)]


def _red_from(k):
    """State i (0 = the previous tip) reads red from the window's k-th commit on."""
    return lambda i: i >= k


def _changed_touching(culprit_sha):
    return lambda sha: (["adaptive_apex/planted/core.py"] if sha == culprit_sha else ["docs/other.md"])


def _naive_blames(window):
    return window[-1].session


def test_p1_planted_culprit_names_only_its_cluster():
    w = _window()
    k = 7
    f = BC.attribute(GATE, "RED", w, red_at=_red_from(k), changed_of=_changed_touching(w[k - 1].sha),
                     closure=CLOSURE, claims=_claims())
    assert f.outcome == BC.CULPRIT and f.commit == w[k - 1].sha
    assert f.cluster == "F2-PLANT" and _naive_blames(w) != w[k - 1].session
    assert f.masked_next == "RED (inconclusive)"
    queued = [{"id": f"F{j}-job", "cluster": f"F{j}-PLANT"} for j in range(4)]
    out = BC.verdicts(queued, [f], owned_baseline={}, cheap={q["cluster"]: ALL_OK for q in queued})
    assert [o["verdict"] for o in out] == [BC.CLOSABLE, BC.CLOSABLE, BC.BLOCKED, BC.CLOSABLE]


def test_p2_red_at_both_ends_is_env_never_attributed():
    w = _window()
    f = BC.attribute(GATE, "RED", w, red_at=lambda i: True, changed_of=lambda s: ["adaptive_apex/planted/core.py"],
                     closure=CLOSURE, claims=_claims())
    assert f.outcome == BC.ENV and f.cluster is None and f.commit is None


def test_p2b_red_at_culprit_and_parent_on_the_rerun_is_env():
    w = _window()
    seen = {}

    def flaky(i):                     # bisection sees a turn at 5, the confirming re-run reads 4 red too
        seen[i] = seen.get(i, 0) + 1
        return i >= 5 or (i == 4 and seen[i] > 1)
    f = BC.attribute(GATE, "RED", w, red_at=flaky, changed_of=lambda s: ["adaptive_apex/planted/core.py"],
                     closure=CLOSURE, claims=_claims())
    assert f.outcome == BC.ENV and f.cluster is None


def test_p3_green_alone_is_load_and_timeout_alone_is_growth():
    w = _window()
    called = []
    for solo, want in (("GREEN", BC.LOAD), ("TIMEOUT", BC.GROWTH), (None, BC.NO_RUN)):
        f = BC.attribute(GATE, solo, w, red_at=lambda i: called.append(i) or True, changed_of=lambda s: [],
                         closure=CLOSURE, claims=_claims())
        assert f.outcome == want and f.cluster is None
    assert called == []               # never bisected


def test_p4_empty_window_attributes_nothing():
    f = BC.attribute(GATE, "RED", [], red_at=lambda i: True, changed_of=lambda s: [], closure=CLOSURE,
                     claims=_claims())
    assert f.outcome in (BC.UNKNOWN, BC.ENV) and f.cluster is None and f.commit is None


def test_p5_impact_miss_is_unattributed():
    w = _window()
    k = 11
    f = BC.attribute(GATE, "RED", w, red_at=_red_from(k), changed_of=lambda s: ["docs/other.md"],
                     closure=CLOSURE, claims=_claims())
    assert f.outcome == BC.UNATTRIBUTED and f.commit == w[k - 1].sha and f.cluster is None


def test_p6_commit_outside_any_cluster_is_named_and_blocks_no_one():
    w = _window(sessions=[f"S{i % 4}" for i in range(9)] + ["amos-assistant"] + [f"S{i % 4}" for i in range(6)])
    k = 10
    f = BC.attribute(GATE, "RED", w, red_at=_red_from(k), changed_of=_changed_touching(w[k - 1].sha),
                     closure=CLOSURE, claims=_claims())
    assert f.outcome == BC.NAMED and f.session == "amos-assistant" and f.cluster is None
    queued = [{"id": f"F{j}-job", "cluster": f"F{j}-PLANT"} for j in range(4)]
    out = BC.verdicts(queued, [f], owned_baseline={}, cheap={q["cluster"]: ALL_OK for q in queued})
    assert all(o["verdict"] == BC.CLOSABLE for o in out)


def test_live_state_gate_is_never_bisected():
    called = []
    f = BC.attribute(GATE, "RED", _window(), red_at=lambda i: called.append(i) or True, changed_of=lambda s: [],
                     closure=CLOSURE, claims=_claims(), live_state=True)
    assert f.outcome == BC.LIVE_STATE and called == []


def test_twin_all_green_window_every_cluster_closable():
    prev = {GATE: "GREEN", "scripts/mc_b.py": "GREEN"}
    cur = dict(prev)
    assert BC.new_failures(prev, cur) == [] and BC.baseline(prev, cur) == []
    queued = [{"id": f"F{j}-job", "cluster": f"F{j}-PLANT"} for j in range(4)]
    out = BC.verdicts(queued, [], owned_baseline={}, cheap={q["cluster"]: ALL_OK for q in queued})
    assert all(o["verdict"] == BC.CLOSABLE and o["why"] == [] for o in out)


def test_owned_baseline_red_and_cheap_checks_block_only_their_cluster():
    prev = {GATE: "RED", "scripts/mc_b.py": "GREEN", "scripts/mc_c.py": "GREEN"}
    cur = {GATE: "RED", "scripts/mc_b.py": "TIMEOUT", "scripts/mc_c.py": "GREEN"}
    assert BC.new_failures(prev, cur) == ["scripts/mc_b.py"] and BC.baseline(prev, cur) == [GATE]
    queued = [{"id": "a", "cluster": "F0-PLANT"}, {"id": "b", "cluster": "F1-PLANT"}, {"id": "c", "cluster": "F2-PLANT"}]
    cheap = {"F0-PLANT": ALL_OK, "F1-PLANT": dict(ALL_OK, A=False)}
    out = BC.verdicts(queued, [], owned_baseline={"F0-PLANT": [GATE]}, cheap=cheap)
    assert [o["verdict"] for o in out] == [BC.BLOCKED, BC.BLOCKED, BC.BLOCKED]
    assert out[0]["why"] == [f"owned baseline red {GATE}"]
    assert out[1]["why"] == ["cheap check A failed"]
    assert len(out[2]["why"]) == 5     # no cheap reading is NOT a pass


def test_harm_stop_is_cleared_by_the_windowed_batch():
    assert BC.HARM_STOP == ""


def test_w1_a_running_attempt_stops_every_probe():
    run = {"pid": 37572, "commit": "0ba5bb7e" * 5}
    assert "promotion attempt is running" in BC.window_stop("12:00", run)


def test_w2_the_quiet_hours_stop_a_probe_and_their_edges_hold():
    assert BC.window_stop("02:29", None) is None
    assert "quiet hours" in BC.window_stop("02:30", None)
    assert "quiet hours" in BC.window_stop("05:59", None)
    assert BC.window_stop("06:00", None) is None


def test_w3_busy_slots_wait_and_an_unreadable_count_waits():
    assert BC.may_take_slot(0) and BC.may_take_slot(2)
    assert not BC.may_take_slot(3) and not BC.may_take_slot(None)


def test_w4_a_paused_night_resumes_without_probing_a_gate_twice():
    f = asdict(BC.Finding("scripts/mc_a.py", BC.LOAD, BC.LOAD))
    recs = [{"event": "finding", "on": "2026-12-08", "commit": "ab" * 20, "finding": f},
            {"event": "paused", "on": "2026-12-08", "commit": "ab" * 20, "window_cost_s": 10.0},
            {"event": "finding", "on": "2026-12-07", "commit": "cd" * 20, "finding": dict(f, gate="scripts/mc_x.py")}]
    got = BC.found_so_far(recs, "2026-12-08", "ab" * 20)
    assert list(got) == ["scripts/mc_a.py"] and BC.Finding(**got["scripts/mc_a.py"]).outcome == BC.LOAD
    assert not BC.night_done(recs, "2026-12-08", "ab" * 20)
    assert BC.night_done(recs + [{"event": "batch", "on": "2026-12-08", "commit": "ab" * 20}], "2026-12-08", "ab" * 20)


def test_w5_the_watcher_never_launches_a_second_batch():
    started = {"event": "started", "pid": 11}
    assert BC.running_batch([started], lambda pid: True) == 11
    assert BC.running_batch([started], lambda pid: False) is None
    assert BC.running_batch([started, {"event": "paused", "pid": 11}], lambda pid: True) is None
    assert BC.running_batch([started, {"event": "batch", "pid": 11}], lambda pid: True) is None
    assert BC.running_batch([], lambda pid: True) is None


def test_twin_a_free_window_lets_every_probe_start():
    assert BC.window_stop("14:00", None) is None and BC.may_take_slot(0)


def test_cluster_of_takes_the_newest_claim_on_or_before_the_day():
    claims = [{"verb": "claim", "session": "A9", "cluster": "OLD", "on": "2026-12-01"},
              {"verb": "claim", "session": "A9", "cluster": "NEW", "on": "2026-12-04"},
              {"verb": "claim", "session": "A9", "cluster": "LATER", "on": "2026-12-06"},
              {"verb": "release", "session": "A9", "cluster": "X", "on": "2026-12-05"}]
    assert BC.cluster_of("A9", "2026-12-05", claims) == "NEW"
    assert BC.cluster_of("A9", "2026-11-30", claims) is None
    assert BC.cluster_of(None, "2026-12-05", claims) is None

"""F17-CREATION-FEEDBACK-CIRCUIT: CL-1138, CL-1146, CL-1211 — the forward
decay circuit back to creation (g5) and the fabric (P5).

Each plant is the store as the estate's own writers make it: lesson rows
carry strategy_id and no family (decay_monitor, forward_judge), a lesson
closes by a RESOLUTION event row or a lesson_resolutions.jsonl row and its
own `resolved` stays False. Every plant fails on HEAD 976394e1 for the
defect's own reason; every twin is the same path, healthy. A twin that
passes a new keyword (`registry=`, `resolutions=`) or names the new
predicate errors on HEAD on that interface, not on the defect (note
section 10). Note: research/R-CL1138-CL1146-CL1211-decay-learning.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting import boundary_learning as bl  # noqa: E402
from adaptive_apex.research.forward_feedback import ROUTE_DECAY  # noqa: E402
from adaptive_apex.research.held_book import fade_rate_for  # noqa: E402
from adaptive_apex.research import forward_edge_check as fe  # noqa: E402
from adaptive_apex.testing import forward_judge as fj  # noqa: E402

REGISTRY = [{"strategy_id": "S-A", "family": "ma_crossover", "instrument": "X"},
            {"strategy_id": "S-B", "family": "breakout", "instrument": "Y"}]


def _fell(sid, day):
    """A score-fell lesson as decay_monitor writes it (lines 182-196)."""
    tid = f"T1|{sid}|{day}"
    return {"lesson_id": f"LESSON-{tid}", "kind": "REAL", "date": day,
            "source": f"decay_monitor:{tid} (tester.T1)", "strategy_id": sid,
            "cause": "none crossed, score fell",
            "statement": f"[REAL] {sid}: none crossed, score fell",
            "response_route": "T-R14", "router_route": ROUTE_DECAY,
            "resolved": False}


# ------------------------------------------------------------ CL-1138 (g5)

def test_cl1138_plant_writer_shaped_lessons_are_counted_for_their_family():
    """RED on HEAD: no lesson row carries edge_class or family, so the
    class's count read 0 whatever the store held."""
    lessons = [_fell("S-A", "2026-12-01"), _fell("S-A", "2026-12-02"),
               _fell("S-B", "2026-12-01")]
    rate, why = fade_rate_for("ma_crossover", lessons, registry=REGISTRY)
    assert rate is None
    assert "2 decay lesson(s)" in why and "1 condition(s)" in why, why


def test_cl1138_plant_an_event_resolution_becomes_a_rate():
    """RED on HEAD: a RESOLUTION event row closes a lesson; the row itself
    keeps resolved False, so the rate stayed None for ever."""
    lessons = [_fell("S-A", "2026-12-01"),
               {"event": "RESOLUTION", "lesson_id": "LESSON-T1|S-A|2026-12-01",
                "resolution": "IMPLEMENTED", "resolved_on": "2026-12-05"}]
    rate, why = fade_rate_for("ma_crossover", lessons, registry=REGISTRY)
    assert rate == 1.0 and "1 of 1" in why, why


def test_cl1138_twin_another_familys_lessons_and_a_store_closure():
    """Twin: a closure in lesson_resolutions.jsonl resolves the
    condition without implementing a retirement; another family's lessons
    never count for this one."""
    lessons = [_fell("S-B", "2026-12-01"), _fell("S-A", "2026-12-01")]
    res = [{"lesson_id": "LESSON-T1|S-A|2026-12-01", "rule": "planted"}]
    rate, why = fade_rate_for("ma_crossover", lessons, registry=REGISTRY,
                              resolutions=res)
    assert rate == 0.0 and "0 of 1" in why, why
    none, why2 = fade_rate_for("stoch_rsi", lessons, registry=REGISTRY)
    assert none is None and "0 decay lesson(s)" in why2


def test_cl1138_twin_row_level_family_still_reads_as_before():
    """The pre-fix contract (tests/test_held_book.py) is kept: a row that
    names its own family is read on it, one condition per unnamed row."""
    lessons = [{"cause": "none crossed, score fell", "family": "ma_cross",
                "resolved": True, "resolution": "IMPLEMENTED"},
               {"cause": "none crossed, score fell", "family": "ma_cross",
                "resolved": True, "resolution": "REJECTED"}]
    rate, why = fade_rate_for("ma_cross", lessons)
    assert rate == 0.5 and "1 of 2" in why


def test_cl1138_the_creation_loop_passes_the_join_and_the_closures():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "fade_rate_for(family, _lessons(), registry=" in src
    assert "resolutions=_lesson_resolutions()" in src


# ------------------------------------------------------- CL-1146 (judge)

def _world(tmp_path):
    for d in ("tester", "forward", "loop_state"):
        (tmp_path / "data" / d).mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "instrument": "I"}) + "\n",
        encoding="utf-8")
    (tmp_path / "data" / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "f28": {"cost_dial_bps": 10.0}})
        + "\n", encoding="utf-8")
    (tmp_path / "data" / "forward" / "lessons.jsonl").write_text(
        "", encoding="utf-8")


def _decay_lessons(tmp_path):
    rows = [json.loads(l) for l in (tmp_path / "data" / "forward" /
            "lessons.jsonl").read_text(encoding="utf-8").splitlines() if l]
    return [r for r in rows if r.get("response_route") == ROUTE_DECAY]


def _refused():
    def stub(refit, creation, **kw):
        return {"status": "refused", "needs_edge": True, "policy": "planted",
                "limit_source": None, "refit": None,
                "basis": "non-positive mean (planted)"}
    return stub


def test_cl1146_plant_a_refused_mean_absent_retirement_files_a_decay_lesson(
        tmp_path, monkeypatch):
    """RED on HEAD: the stop-out path retires on a confirmed ABSENT edge
    and filed nothing, so boundary_learning never saw the decay."""
    _world(tmp_path)
    monkeypatch.setattr(fj, "forward_stopout", _refused())
    absent = lambda row: {"state": fe.ABSENT, "basis": "planted"}
    fj.run_cycle(tmp_path, on="2026-12-11", edge_check=absent)
    fj.run_cycle(tmp_path, on="2026-12-12", edge_check=absent)
    decay = _decay_lessons(tmp_path)
    assert len(decay) == 1, decay
    assert decay[0]["strategy_id"] == "S-X"
    assert "ABSENT" in decay[0]["cause"] and "stopout" in decay[0]["cause"]


def test_cl1146_twin_an_undecided_refusal_retires_nothing_and_files_nothing(
        tmp_path, monkeypatch):
    """Twin: the same refusal with the edge UNDECIDED is no breach,
    and a measured-limit breach (not an edge reading) is not decay."""
    _world(tmp_path)
    monkeypatch.setattr(fj, "forward_stopout", _refused())
    undecided = lambda row: {"state": fe.UNDECIDED, "basis": "planted"}
    fj.run_cycle(tmp_path, on="2026-12-11", edge_check=undecided)
    assert _decay_lessons(tmp_path) == []
    assert fj.is_confirmed_absent_retirement(
        {"event": "retire", "channels_fired": ["stopout"],
         "cause_ref": "stopout|forward_refit|0.2"}) is False


# ------------------------------------------------------ CL-1211 (fabric)

def _decay_lesson(lid, sid):
    return {"lesson_id": lid, "kind": "REAL", "strategy_id": sid,
            "cause": "T-R14: fresh-data edge check reads ABSENT",
            "response_route": ROUTE_DECAY, "resolved": False}


def test_cl1211_plant_an_event_resolution_clears_the_flag():
    """RED on HEAD: the lesson row's own `resolved` is never set true, so a
    flag raised once stayed and zeroed the instrument's odds for ever."""
    lessons = [_decay_lesson("L1", "S-A"),
               {"event": "RESOLUTION", "lesson_id": "L1",
                "resolution": "IMPLEMENTED", "resolved_on": "2026-12-11"}]
    assert bl.decayed_instruments(lessons, REGISTRY) == {}


def test_cl1211_plant_a_resolutions_store_row_clears_the_flag():
    lessons = [_decay_lesson("L1", "S-A")]
    res = [{"lesson_id": "L1", "rule": "planted"}]
    assert bl.decayed_instruments(lessons, REGISTRY, resolutions=res) == {}


def test_cl1211_twin_an_open_decay_lesson_still_flags_and_t_r14_never_does():
    """Twin: an open ROUTE_DECAY lesson flags its instrument; a
    T-R14 score-fell lesson does not (CL-162: decay from confirmed decay).
    Also a plant: on HEAD the REJECTED resolution of L2 was not read."""
    lessons = [_decay_lesson("L1", "S-A"), _decay_lesson("L2", "S-B"),
               _fell("S-B", "2026-12-01"),
               {"event": "RESOLUTION", "lesson_id": "L2",
                "resolution": "REJECTED"}]
    assert bl.decayed_instruments(lessons, REGISTRY) == {"X": ["L1"]}


def test_cl1211_the_fabric_tick_reads_the_resolutions_store():
    src = (REPO / "adaptive_apex" / "prospecting" / "boundary_learning.py"
           ).read_text(encoding="utf-8")
    assert "lesson_resolutions.jsonl" in src

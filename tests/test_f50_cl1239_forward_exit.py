"""F50-PASS-CANNOT-BE-REVOKED (session A10, 2026-12-25): CL-1239, CL-1240, CL-1241, CL-1242, CL-1279,
CL-1313, CL-1362, CL-1363. Each defect has a RED plant (fails on the HEAD the build started from) and a
GREEN twin on the same path. Research: research/R-CL1239-1-CL1279-1-forward-exit-four-steps.md."""
from __future__ import annotations

import json
import math
import random

import numpy as np

from adaptive_apex.research import hold_route as hr
from adaptive_apex.research.decay_monitor import run_monitor
from adaptive_apex.research.family_fade import member_trends
from adaptive_apex.research.forward_feedback import (
    F28Profile, ROUTE_DECAY, Telemetry, attribute)
from adaptive_apex.testing.forward_exposure import score_from_path
from adaptive_apex.testing.lesson_resolution import fold_closures

PROFILE = F28Profile(bad_luck_dial_drawdown=0.25, delay_dial_bars=5.0)


def _row(**kw):
    base = {"telemetry_id": "T1|S1|2026-12-01", "kind": "REAL", "date": "2026-12-01",
            "strategy_id": "S1", "observed_cost_bps": None, "observed_delay_bars": 1.0,
            "observed_parameter_drift_steps": None, "observed_regime_lag_bars": None,
            "observed_drawdown": 0.05, "regime_edge_faded": None, "running_score_fell": True,
            "source": "test"}
    base.update(kw)
    return base


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _days(sid, n):
    return [_row(telemetry_id=f"T1|{sid}|2026-12-0{d}", date=f"2026-12-0{d}", strategy_id=sid)
            for d in range(1, n + 1)]


# ------------------------------------------------------------------ CL-1240

def test_cl1240_a_persisting_condition_is_one_lesson_seen_daily(tmp_path):
    """PLANT: three telemetry days of one fallen score were three lesson ids (measured 156 ids for 5
    conditions); through F20's door they are one lesson, seen on each later day."""
    _write(tmp_path / "i.jsonl", _days("S1", 3))
    run_monitor(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    rows = _jsonl(tmp_path / "l.jsonl")
    real = [r for r in rows if r.get("kind") == "REAL"]
    assert len({r["lesson_id"] for r in real}) == 1
    assert len(real) == 1
    assert sum(1 for r in rows if r.get("kind") == "SEEN") == 2


def test_cl1240_twin_two_strategies_are_two_lessons(tmp_path):
    _write(tmp_path / "i.jsonl", _days("S1", 2) + _days("S2", 2))
    run_monitor(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE, "S2": PROFILE})
    real = [r for r in _jsonl(tmp_path / "l.jsonl") if r.get("kind") == "REAL"]
    assert sorted(r["strategy_id"] for r in real) == ["S1", "S2"]


def test_cl1240_a_seen_row_never_replaces_its_lesson_in_the_fold():
    """PLANT: fold_closures let F20's SEEN row overwrite the REAL row, so a deduplicated lesson left every
    REAL reader (11 ids on the live ledger ended on a SEEN row)."""
    rows = [{"lesson_id": "L1", "kind": "REAL", "strategy_id": "S1", "cause": "c", "date": "2026-12-01"},
            {"lesson_id": "L1", "kind": "SEEN", "strategy_id": "S1", "cause": "c", "date": "2026-12-03"}]
    f = fold_closures(rows)
    assert f["L1"]["kind"] == "REAL" and f["L1"]["last_seen"] == "2026-12-03"


def test_cl1240_twin_a_resolved_lesson_is_not_reused(tmp_path):
    """A condition that recurs after its lesson closed is a NEW lesson."""
    _write(tmp_path / "i.jsonl", _days("S1", 1))
    run_monitor(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    first = _jsonl(tmp_path / "l.jsonl")[0]["lesson_id"]
    with open(tmp_path / "l.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"event": "RESOLUTION", "lesson_id": first, "resolution": "IMPLEMENTED",
                             "reason": "t", "resolved_on": "2026-12-01"}) + "\n")
    _write(tmp_path / "i.jsonl", _days("S1", 1) + [_row(telemetry_id="T1|S1|2026-12-05", date="2026-12-05")])
    run_monitor(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    ids = {r["lesson_id"] for r in _jsonl(tmp_path / "l.jsonl") if r.get("kind") == "REAL"}
    assert len(ids) == 2


# ------------------------------------------------------------------ CL-1241

def test_cl1241_a_held_row_is_routed_once_a_profile_arrives(tmp_path):
    """PLANT: a row held for want of a profile was marked processed and skipped for ever."""
    _write(tmp_path / "i.jsonl", _days("S1", 1))
    kw = dict(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
              lessons_path=tmp_path / "l.jsonl")
    run_monitor(profiles={}, **kw)
    out = run_monitor(profiles={"S1": PROFILE}, **kw)
    assert [r.attribution.route for r in out if r.attribution] == [ROUTE_DECAY]


def test_cl1241_twin_a_still_held_row_is_recorded_once(tmp_path):
    _write(tmp_path / "i.jsonl", _days("S1", 1))
    kw = dict(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
              lessons_path=tmp_path / "l.jsonl", profiles={})
    run_monitor(**kw)
    run_monitor(**kw)
    assert [r["outcome"] for r in _jsonl(tmp_path / "p.jsonl")] == ["held: no profile"]


# ------------------------------------------------------------------ CL-1242

def test_cl1242_an_unmeasured_regime_reading_is_skipped_and_named_untested():
    """PLANT: the unmeasured regime flag was read as an observed 'not faded', so decay was reached by
    default with nothing on the record saying the alternative was untested."""
    a = attribute(Telemetry(strategy_id="S1", observed_delay_bars=1.0, observed_drawdown=0.05,
                            regime_edge_faded=None, running_score_fell=True), PROFILE)
    assert a.route == ROUTE_DECAY
    assert "regime_edge" in [d for d, _ in a.skipped_dials]
    assert a.untested_alternatives == ("regime edge faded",)


def test_cl1242_twin_a_measured_not_faded_excludes_the_alternative():
    a = attribute(Telemetry(strategy_id="S1", observed_delay_bars=1.0, observed_drawdown=0.05,
                            regime_edge_faded=False, running_score_fell=True), PROFILE)
    assert a.route == ROUTE_DECAY and a.untested_alternatives == ()
    assert "regime_edge" not in [d for d, _ in a.skipped_dials]


def test_cl1242_the_lesson_carries_the_untested_alternative(tmp_path):
    _write(tmp_path / "i.jsonl", _days("S1", 1))
    run_monitor(intake_path=tmp_path / "i.jsonl", processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    assert _jsonl(tmp_path / "l.jsonl")[0]["untested_alternatives"] == ["regime edge faded"]


def test_cl1242_the_intake_writes_the_regime_reading_unmeasured():
    """PLANT: forward_intake wrote regime_edge_faded False on every row (1,053 of 1,053)."""
    import inspect
    from adaptive_apex.testing import forward_intake
    src = inspect.getsource(forward_intake.derive_intake_rows)
    assert '"regime_edge_faded": None' in src and '"regime_edge_faded": False' not in src


# ------------------------------------------------------------------ CL-1363

def _periods(sr, T, rng):
    eq, path, rows = [1.0], [], []
    import datetime as dt
    d = dt.date(2026, 1, 5)
    days = []
    while len(days) < T + 1:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    for _ in range(T):
        eq.append(eq[-1] * (1 + rng.gauss(sr * 0.015 / math.sqrt(252), 0.015)))
    path = list(zip(days, eq))
    for k in range(1, T + 1):
        rec = score_from_path(path[:k + 1], weight=0.5)
        if rec.get("score") is None:
            continue
        rows.append({"shape": "period", "strategy_id": "X", "period_end": days[k],
                     "running_score": float(rec["score"]),
                     "running_score_basis": {"n_returns": rec["n_returns"],
                                             "returns_per_year": rec["returns_per_year"], "se": rec["se"]}})
    for r in rows[: len(rows) // 2]:
        r.pop("running_score_basis")
    return rows


def test_cl1363_a_stationary_edge_is_rarely_flagged_as_fallen():
    """PLANT: the fixed 0.10 margin flagged about half of no-decay paths (gate: 0.48-0.53)."""
    rng = random.Random(20261225)
    flags = [member_trends(_periods(1.0, 63, rng))["X"].fell for _ in range(60)]
    assert sum(1 for f in flags if f) / len(flags) <= 0.15


def test_cl1363_twin_a_collapse_beyond_the_error_is_flagged():
    rows = [{"shape": "period", "strategy_id": "X", "period_end": f"2026-11-{d:02d}",
             "running_score": (6.0 if d <= 5 else -6.0)} for d in range(1, 13)]
    rows[-1]["running_score_basis"] = {"n_returns": 60, "returns_per_year": 252.0, "se": 1.0}
    t = member_trends(rows)["X"]
    assert t.fell is True and t.margin is not None and t.margin > 0.10


def test_cl1363_no_standard_error_keeps_the_fixed_margin_labelled():
    rows = [{"shape": "period", "strategy_id": "X", "period_end": f"2026-11-{d:02d}",
             "running_score": (6.0 if d <= 5 else -6.0)} for d in range(1, 13)]
    t = member_trends(rows)["X"]
    assert t.fell is True and t.sd is None and "fixed margin only" in t.excluded_reason


# ------------------------------------------------------------------ CL-1362

def _hold():
    rng = np.random.default_rng(1362)
    dev = list(0.0005 + rng.normal(0.0, 0.01, 250))
    held = list(0.0005 + rng.normal(0.0, 0.01, 63))
    return hr.judge_hold(dev, held, effective_trials=10, trial_sr_variance=0.05, seed=7,
                         round_trip_cost=0.001)


def test_cl1362_a_hold_pass_records_its_creation_limit():
    """PLANT: the hold route computed R-CL-16's limit and returned door states only (0 of 34 rows)."""
    from adaptive_apex.testing.forward_judge import creation_limits
    row = dict(_hold(), strategy_id="HOLD-X-1d", run_on="2026-12-25")
    lim = creation_limits([row])
    assert "HOLD-X-1d" in lim and lim["HOLD-X-1d"]["limit"] > 0


def test_cl1362_twin_the_hold_f28_defines_only_its_bad_luck_dial():
    f28 = _hold()["f28"]
    assert isinstance(f28["bad_luck_dial_drawdown"], float) and f28["bad_luck_dial_drawdown"] > 0
    assert f28["cost_dial_bps"] is None and f28["delay_dial_bars"] is None
    assert f28["parameter_dial_steps"] is None and f28["regime_lag_dial_bars"] is None


# ------------------------------------------- CL-1239, CL-1279, CL-1313 (provisional)

def test_cl1239_nothing_decides_for_two_months_is_futile_and_never_retired():
    """PLANT: no record of when an undecidable strategy stops counting as evidence existed."""
    from adaptive_apex.testing import forward_exit as fx
    rec = {"verdict": "hold", "asked": {"t_r7": "NOT ASKABLE: no F28 profile"},
           "stopout": {"status": "unmeasured"}}
    out = fx.exit_record(rec, verdict_of_record="2026-10-29", on="2026-12-30")
    assert out["state"] == fx.FUTILE and out["stage1_evidence"] is False
    assert "after 2026-10-29" in out["owed"] and out["gates"] is False


def test_cl1239_twin_inside_two_months_or_decidable_is_evidence():
    from adaptive_apex.testing import forward_exit as fx
    rec = {"verdict": "hold", "asked": {}, "stopout": {"status": "unmeasured"}}
    assert fx.exit_record(rec, verdict_of_record="2026-10-29", on="2026-12-28")["state"] == fx.PENDING
    rec2 = dict(rec, edge_check={"state": "PRESENT"})
    assert fx.exit_record(rec2, verdict_of_record="2026-01-01", on="2026-12-28")["state"] == fx.EVIDENCE
    rec3 = dict(rec, stopout={"status": "measured", "limit": 0.3})
    assert fx.exit_record(rec3, verdict_of_record="2026-01-01", on="2026-12-28")["state"] == fx.EVIDENCE


def test_cl1279_no_verdict_of_record_is_futile_with_its_reason():
    from adaptive_apex.testing import forward_exit as fx
    out = fx.exit_record({"verdict": "hold", "asked": {}}, verdict_of_record=None, on="2026-12-25")
    assert out["state"] == fx.FUTILE and "no verdict of record" in out["reason"]


def test_cl1239_futile_on_clamps_to_the_month():
    from adaptive_apex.testing.forward_exit import futile_on
    assert futile_on("2026-12-31") == "2027-02-28"
    assert futile_on("2026-10-29") == "2026-12-29"


def test_cl1313_the_sequential_reading_is_valid_and_record_only():
    from adaptive_apex.testing.forward_exit import sequential_reading
    eq = [1.0]
    for i in range(400):
        eq.append(eq[-1] * (1.004 + (0.001 if i % 2 else -0.001)))
    up = sequential_reading(eq)
    assert up["state"] == "PRESENT" and up["gates"] is False
    rng = random.Random(1313)
    flat = [1.0]
    for _ in range(60):
        flat.append(flat[-1] * (1 + rng.gauss(0.0, 0.015)))
    assert sequential_reading(flat)["state"] == "UNDECIDED"


def test_cl1239_the_verdict_row_carries_the_exit_record(tmp_path):
    from adaptive_apex.testing.forward_judge import StageState, write_verdicts
    rec = {"verdict": "hold", "channels_fired": [], "asked": {}, "reason": "r",
           "exit": {"state": "FUTILE", "gates": False}}
    write_verdicts(tmp_path / "t.jsonl", {"S1": rec}, {"S1": StageState()}, on="2026-12-25")
    row = _jsonl(tmp_path / "t.jsonl")[-1]
    assert row["evidence"]["exit"]["state"] == "FUTILE"

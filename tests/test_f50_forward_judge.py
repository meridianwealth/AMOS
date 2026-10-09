"""F50 / CL-150 — the forward stage's standing judge and T-R14's edge check.

Pins written 2026-10-08 by the fold session. The statistical claims are the
gate's (`scripts/mc_f50_forward_judge.py`, slow); these are the fast pins on
the ruled behaviours, the store contracts and the wiring.
"""

from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import forward_edge_check as fe   # noqa: E402
from adaptive_apex.testing import forward_judge as fj          # noqa: E402

ON = "2026-10-08"
DIAL = {"lesson_id": "L-DIAL", "cause": "cost crossed", "kind": "REAL",
        "strategy_id": "S-X"}
DECAY = {"lesson_id": "L-DECAY", "cause": "none crossed, score fell",
         "kind": "REAL", "strategy_id": "S-X"}


def _ev(**kw):
    base = dict(strategy_id="S-X", has_profile=True, open_lessons=(),
                equity_path=(1.0, 1.0), stopout=None, edge=None)
    base.update(kw)
    return fj.StrategyEvidence(**base)


# ------------------------------------------------------------ the record

def test_a_strategy_with_no_events_is_at_t1():
    assert fj.fold_stages([]).get("S-X", fj.StageState()).stage == "T1"


def test_a_dial_lesson_demotes_t1_to_t0_once_and_never_refires():
    j = fj.judge_one(_ev(open_lessons=(DIAL,)), fj.StageState(), on=ON)
    assert j.verdict.verdict == "demote" and j.verdict.stage_after == "T0"
    assert [e["event"] for e in j.events] == ["demote"]
    st = fj.fold_stages(list(j.events))["S-X"]
    again = fj.judge_one(_ev(open_lessons=(DIAL,)), st, on="2026-10-09")
    assert again.events == () and again.verdict.verdict == "hold"


def test_reinstatement_needs_the_lesson_closed_and_restarts_the_clock():
    first = fj.judge_one(_ev(open_lessons=(DIAL,)), fj.StageState(), on=ON)
    st = fj.fold_stages(list(first.events))["S-X"]
    still_open = fj.judge_one(_ev(), st, on="2026-10-09")
    assert still_open.events == () and still_open.verdict.stage_after == "T0"
    closed = fj.judge_one(_ev(), st, on="2026-10-10",
                          closed_lessons=frozenset({"L-DIAL"}))
    after = fj.fold_stages(list(first.events) + list(closed.events))["S-X"]
    assert after.stage == "T1" and after.evidence_since == "2026-10-10"


def test_retirement_is_terminal_even_against_a_later_reinstate_row():
    v = fj.Verdict("retire", "retired", (), "r")
    rows = [fj._event("retire", "S-X", ON, "T1", "retired", "c", v),
            fj._event("reinstate", "S-X", "2026-10-09", "T0", "T1", "c", v)]
    assert fj.fold_stages(rows)["S-X"].retired


def test_an_unknown_stage_event_is_refused():
    with pytest.raises(fj.ForwardJudgeMisuse):
        fj.fold_stages([{"strategy_id": "S-X", "event": "promote", "on": ON}])


# ------------------------------------------------------- T-R11 and T-R14

def test_a_falling_score_alone_never_demotes_or_retires():
    for state in (fe.UNDECIDED, fe.PRESENT):
        j = fj.judge_one(_ev(open_lessons=(DECAY,),
                             edge={"state": state, "basis": "x"}),
                         fj.StageState(), on=ON)
        assert j.verdict.verdict == "hold" and j.events == ()


def test_undecided_is_never_read_as_absent():
    j = fj.judge_one(_ev(open_lessons=(DECAY,)), fj.StageState(), on=ON)
    assert j.verdict.verdict == "hold"
    assert "UNDECIDED" in j.asked["t_r14"]


def test_only_absent_retires_and_it_names_the_lesson():
    j = fj.judge_one(_ev(open_lessons=(DECAY,),
                         edge={"state": fe.ABSENT, "basis": "x"}),
                     fj.StageState(), on=ON)
    assert j.verdict.verdict == "retire"
    assert j.events[0]["cause_ref"] == "L-DECAY"


def test_an_unprofiled_strategy_is_never_asked_t_r7_or_t_r14():
    j = fj.judge_one(_ev(has_profile=False, open_lessons=(DIAL, DECAY),
                         edge={"state": fe.ABSENT, "basis": "x"}),
                     fj.StageState(), on=ON)
    assert j.verdict.verdict == "hold" and j.events == ()
    assert j.asked["t_r7"].startswith("NOT ASKABLE")


def test_a_measured_stopout_breach_retires_without_a_profile():
    so = {"status": "measured", "room": -0.02, "limit": 0.3, "basis": "b"}
    j = fj.judge_one(_ev(has_profile=False, stopout=so), fj.StageState(), on=ON)
    assert j.verdict.verdict == "retire"


def test_an_unmeasured_stopout_never_breaches():
    so = {"status": "unmeasured", "room": None, "basis": "below floor"}
    assert fj.judge_one(_ev(stopout=so), fj.StageState(),
                        on=ON).verdict.verdict == "hold"


def test_a_crossed_dial_outranks_the_decay_question():
    j = fj.judge_one(_ev(open_lessons=(DIAL, DECAY),
                         edge={"state": fe.ABSENT, "basis": "x"}),
                     fj.StageState(), on=ON)
    assert j.verdict.verdict == "demote"
    assert "T-R7 governs" in j.asked["t_r14"]


def test_an_invented_edge_answer_is_refused():
    with pytest.raises(fj.ForwardJudgeMisuse):
        fj.judge_one(_ev(open_lessons=(DECAY,),
                         edge={"state": "PROBABLY_DEAD"}), fj.StageState(), on=ON)


def test_dial_cusums_are_declared_unmeasurable_at_t1_not_in_control():
    j = fj.judge_one(_ev(), fj.StageState(), on=ON)
    assert "not computable at T1" in j.asked["cusum"]


# ------------------------------------------------------- the two closures

def test_a_lesson_closes_in_either_store_and_placeholders_never_count():
    lessons = [DIAL, {**DECAY, "lesson_id": "L-2"},
               {"lesson_id": "L-P", "cause": "cost crossed",
                "kind": "PLACEHOLDER", "strategy_id": "S-X"},
               {"event": "RESOLUTION", "lesson_id": "L-DIAL",
                "resolution": "IMPLEMENTED"}]
    by, closed = fj._lessons_by_strategy(lessons, [{"lesson_id": "L-2"}])
    assert closed >= {"L-DIAL", "L-2"}
    assert by.get("S-X", []) == []


# ------------------------------------------------------------ edge check

def test_edge_state_three_answers_and_the_floor():
    rng = random.Random(3)
    hi = [0.002 + rng.gauss(0, 0.001) for _ in range(60)]
    lo = [-0.002 + rng.gauss(0, 0.001) for _ in range(60)]
    assert fe.edge_state(hi, block=1, sesoi=0.0005).state == fe.PRESENT
    assert fe.edge_state(lo, block=1, sesoi=0.0005).state == fe.ABSENT
    few = fe.edge_state(lo[:fe.MIN_BLOCKS - 1], block=1, sesoi=0.0005)
    assert few.state == fe.UNDECIDED and "floor" in few.basis


def test_no_registry_price_means_no_sesoi_means_undecided():
    r = fe.edge_state([-0.01] * 40, block=1, sesoi=None)
    assert r.state == fe.UNDECIDED and "registry" in r.basis


def test_a_non_positive_sesoi_is_misuse():
    with pytest.raises(fe.EdgeCheckMisuse):
        fe.edge_state([0.0] * 40, block=1, sesoi=0.0)


def test_positive_dev_dependence_widens_and_above_the_cap_withholds_absent():
    rng = random.Random(5)
    xs = [-0.0015 + rng.gauss(0, 0.002) for _ in range(40)]
    plain = fe.edge_state(xs, block=1, sesoi=0.0002)
    wider = fe.edge_state(xs, block=1, sesoi=0.0002, dev_rho=0.3)
    assert wider.half_width > plain.half_width
    neg = fe.edge_state(xs, block=1, sesoi=0.0002, dev_rho=-0.4)
    assert math.isclose(neg.half_width, plain.half_width)   # never narrowed
    capped = fe.edge_state(xs, block=1, sesoi=0.0002, dev_rho=0.9)
    assert capped.state != fe.ABSENT and "CAP" in capped.basis


def test_the_fresh_window_never_reads_the_verdict_day_and_purges_the_straddle():
    dates = [f"2026-09-{d:02d}" for d in range(1, 21)]
    rets = {d: 0.001 for d in dates}
    held = {d: (1 if d <= "2026-09-13" else 0) for d in dates}
    kept, win = fe.fresh_window(rets, held, dates, verdict_on="2026-09-10")
    assert win["bars_after_verdict"] == 10 and win["purged_straddle"] == 3
    assert len(kept) == 7


def test_positions_are_the_same_accumulation_as_the_gross_replay():
    """A bar's return is earned by the position held INTO it — the same
    accumulation `held_book.replay_daily_returns` uses, pinned on a series
    where they would disagree if either shifted by a bar."""
    from adaptive_apex.research.held_book import replay_daily_returns
    series = [(f"2026-01-{d:02d}", 100.0 + (d % 5) * 1.5) for d in range(1, 29)]
    signals = {"2026-01-03": True, "2026-01-11": False, "2026-01-15": True}
    import adaptive_apex.research.held_book as hb
    real = hb._rule_signals
    hb._rule_signals = lambda f, p, s: signals
    try:
        rets, _ = replay_daily_returns("x", {}, series, 0.0)
    finally:
        hb._rule_signals = real
    held = fe.positions(signals, series)
    px = dict(series)
    dates = [d for d, _ in series]
    for i in range(1, len(dates)):
        d, p = dates[i], dates[i - 1]
        expect = held[d] * (px[d] / px[p] - 1)
        assert math.isclose(rets[d], expect, rel_tol=1e-9, abs_tol=1e-12), d


def test_the_verdict_day_is_the_cells_first_read_across_both_ledgers():
    passes = [{"strategy_id": "S-1", "instrument": "I", "family": "f",
               "interval": "1d", "run_on": "2026-09-20"}]
    fails = [{"strategy_id": "S-0", "instrument": "I", "family": "f",
              "interval": "1d", "run_on": "2026-09-09"}]
    assert fe.verdict_dates(passes, fails)["S-1"] == "2026-09-09"


# --------------------------------------------------------------- wiring

def test_the_tester_loop_runs_the_judge_after_the_monitor_and_records_failure():
    src = (REPO / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    m, j = src.index("run_monitor("), src.index("run_cycle(REPO")
    assert m < j and 'out["judge_error"]' in src


def _script(name):
    spec = importlib.util.spec_from_file_location(
        f"{name}_f50", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_t2_station_refuses_demoted_and_retired_and_restarts_the_clock(
        tmp_path, monkeypatch, capsys):
    mod = _script("t2_live_run")
    reg = tmp_path / "registry.jsonl"
    reg.write_text("\n".join(json.dumps(
        {"strategy_id": s, "family": "stretch_reversion",
         "instrument": "CHFZAR.FOREX", "interval": "1d"})
        for s in ("P-DEM", "P-RET", "P-BACK")) + "\n", encoding="utf-8")
    v = fj.Verdict("demote", "T0", (), "r")
    ev = [fj._event("demote", "P-DEM", "2026-10-01", "T1", "T0", "L1", v),
          fj._event("retire", "P-RET", "2026-10-01", "T1", "retired", "L2", v),
          fj._event("demote", "P-BACK", "2026-10-01", "T1", "T0", "L3", v),
          fj._event("reinstate", "P-BACK", "2026-10-05", "T0", "T1", "L3", v)]
    stages = tmp_path / "stage_events.jsonl"
    stages.write_text("\n".join(json.dumps(e) for e in ev) + "\n",
                      encoding="utf-8")
    trades = [{"strategy_id": "P-BACK", "shape": "trade", "fills": [{"qty": 1}],
               "shortfall": {"explicit": 1.0, "implicit": 0.0},
               "decided_on": d} for d in ("2026-10-02", "2026-10-06")]
    (tmp_path / "telemetry.jsonl").write_text(
        "\n".join(json.dumps(r) for r in trades) + "\n", encoding="utf-8")
    (tmp_path / "envelope.json").write_text(
        json.dumps({"pilot_notional_gbp": 25.0}), encoding="utf-8")
    out = tmp_path / "t2_status.json"
    for k, p in (("REG", reg), ("TELEMETRY", tmp_path / "telemetry.jsonl"),
                 ("PARITY", tmp_path / "parity.jsonl"),
                 ("ENVELOPE", tmp_path / "envelope.json"),
                 ("PASSES", tmp_path / "bg_passes.jsonl"),
                 ("LIVE_ORDERS", tmp_path / "live_orders.jsonl"),
                 ("T1_STATE", tmp_path / "t1_state.jsonl"),
                 ("STAGE_EVENTS", stages), ("OUT", out)):
        monkeypatch.setattr(mod, k, p)
    monkeypatch.setattr(sys, "argv", ["t2_live_run.py", "--as-of", ON])
    assert mod.main() == 0
    st = json.loads(out.read_text(encoding="utf-8"))["status"]
    assert st["P-DEM"]["state"] == "DEMOTED"     # c41's known spelling
    assert st["P-RET"]["state"] == "RETIRED"
    assert st["P-BACK"]["state"] == "HOLDING_AT_T1"
    assert st["P-BACK"]["n_fills"] == 1          # the pre-reinstatement fill
    capsys.readouterr()


def test_run_cycle_writes_a_cause_once_across_cycles(tmp_path):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "forward").mkdir(parents=True)
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "instrument": "I"}) + "\n",
        encoding="utf-8")
    (tmp_path / "data" / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "f28": {"cost_dial_bps": 10.0}})
        + "\n", encoding="utf-8")
    (tmp_path / "data" / "forward" / "lessons.jsonl").write_text(
        json.dumps(DIAL) + "\n", encoding="utf-8")
    a = fj.run_cycle(tmp_path, on=ON)
    b = fj.run_cycle(tmp_path, on="2026-10-09")
    assert a["events_written"] == ["demote|S-X|L-DIAL"]
    assert b["events_written"] == []
    rows = (tmp_path / "data" / "tester" / "stage_events.jsonl").read_text(
        encoding="utf-8").splitlines()
    assert len(rows) == 1


def test_one_verdict_row_per_strategy_per_day_hold_included(tmp_path):
    """The calibration loop's denominator: a `hold` is written too, once a
    data day however many hourly cycles run, at the stage decided AT."""
    from adaptive_apex.testing.telemetry_store import read_shape
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        "\n".join(json.dumps({"strategy_id": s, "instrument": "I"})
                  for s in ("S-X", "S-Y")) + "\n", encoding="utf-8")
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    (tmp_path / "data" / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "f28": {"cost_dial_bps": 10.0}})
        + "\n", encoding="utf-8")
    (tmp_path / "data" / "forward").mkdir(parents=True)
    (tmp_path / "data" / "forward" / "lessons.jsonl").write_text(
        json.dumps(DIAL) + "\n", encoding="utf-8")
    fj.run_cycle(tmp_path, on=ON)
    fj.run_cycle(tmp_path, on=ON)                       # a second hourly cycle
    v = read_shape(tmp_path / "data" / "tester" / "telemetry.jsonl", "verdict")
    got = {(r["strategy_id"], r["verdict"], r["stage"]) for r in v}
    assert got == {("S-X", "demote", "T1"), ("S-Y", "hold", "T1")}
    assert len(v) == 2
    assert all(r["thresholds_in_force"]["t_r7_cusum"] == fj.CUSUM_UNRULED
               for r in v)


def test_no_in_control_run_length_is_chosen_here():
    """T-R5 revised chooses none, so the CUSUM leg is unwired, not tuned."""
    assert fj.CUSUM_H == float("inf")
    src = (REPO / "adaptive_apex" / "testing" / "forward_judge.py").read_text(
        encoding="utf-8")
    assert "calibrate_h(" not in src


# ----------------------------------------------------------------- CL-162

def test_a_falling_score_files_the_t_r14_response_not_retire(tmp_path):
    from adaptive_apex.research.decay_monitor import ROUTE_T_R14, run_monitor
    from adaptive_apex.research.forward_feedback import ROUTE_DECAY, F28Profile
    from adaptive_apex.prospecting.boundary_learning import decayed_instruments
    row = {"telemetry_id": "T1|S-X|2026-10-08", "kind": "REAL", "date": ON,
           "strategy_id": "S-X", "observed_cost_bps": 1.0,
           "observed_delay_bars": None, "observed_parameter_drift_steps": 0.0,
           "observed_regime_lag_bars": None, "observed_drawdown": 0.01,
           "regime_edge_faded": False, "running_score_fell": True,
           "source": "tester.T1"}
    intake = tmp_path / "intake.jsonl"
    intake.write_text(json.dumps(row) + "\n", encoding="utf-8")
    lessons = tmp_path / "lessons.jsonl"
    run_monitor(intake_path=intake, processed_path=tmp_path / "p.jsonl",
                lessons_path=lessons,
                profiles={"S-X": F28Profile(cost_dial_bps=50.0,
                                            bad_luck_dial_drawdown=0.5)})
    les = json.loads(lessons.read_text(encoding="utf-8").splitlines()[0])
    assert les["cause"] == "none crossed, score fell"
    assert les["router_route"] == ROUTE_DECAY          # the router, verbatim
    assert les["response_route"] == ROUTE_T_R14        # the ruled response
    assert "retire;" not in les["statement"].split("required response:")[1][:20]
    reg = [{"strategy_id": "S-X", "instrument": "I"}]
    assert decayed_instruments([les], reg) == {}       # not decay until ABSENT


def test_a_t_r14_retirement_files_one_decay_lesson(tmp_path):
    from adaptive_apex.research.forward_feedback import ROUTE_DECAY
    for d in ("tester", "forward", "loop_state"):
        (tmp_path / "data" / d).mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "instrument": "I"}) + "\n",
        encoding="utf-8")
    (tmp_path / "data" / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "f28": {"cost_dial_bps": 10.0}})
        + "\n", encoding="utf-8")
    (tmp_path / "data" / "forward" / "lessons.jsonl").write_text(
        json.dumps(DECAY) + "\n", encoding="utf-8")
    absent = lambda row: {"state": fe.ABSENT, "basis": "planted"}
    fj.run_cycle(tmp_path, on=ON, edge_check=absent)
    fj.run_cycle(tmp_path, on="2026-10-09", edge_check=absent)
    rows = [json.loads(l) for l in (tmp_path / "data" / "forward" /
            "lessons.jsonl").read_text(encoding="utf-8").splitlines()]
    decay = [r for r in rows if r.get("response_route") == ROUTE_DECAY]
    assert len(decay) == 1 and decay[0]["strategy_id"] == "S-X"
    assert fj.fold_stages([json.loads(l) for l in (
        tmp_path / "data" / "tester" / "stage_events.jsonl").read_text(
        encoding="utf-8").splitlines()])["S-X"].retired


# ------------------------------------------- CL-169: the verdict writer

def _late_world(tmp_path):
    """S-X profiled; S-Y not. Day ON's first cycle holds both; a dial
    lesson is filed before the second cycle (CL-169's case)."""
    d = tmp_path / "data"
    for sub in ("tester", "forward", "loop_state"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "tester" / "registry.jsonl").write_text(
        "\n".join(json.dumps({"strategy_id": s, "instrument": "I"})
                  for s in ("S-X", "S-Y")) + "\n", encoding="utf-8")
    (d / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "f28": {"cost_dial_bps": 10.0}})
        + "\n", encoding="utf-8")
    fj.run_cycle(tmp_path, on=ON)
    (d / "forward" / "lessons.jsonl").write_text(json.dumps(DIAL) + "\n",
                                                 encoding="utf-8")
    return d / "tester" / "telemetry.jsonl"


def _verdicts(path):
    from adaptive_apex.testing.telemetry_store import read_shape
    return list(read_shape(path, "verdict"))


def test_cl169_an_act_after_the_days_first_cycle_supersedes_that_days_row(
        tmp_path):
    """CL-169: the demote decided in the day's second cycle reaches the
    ledger as a NEW row naming the hold it supersedes; the hold stays."""
    led = _late_world(tmp_path)
    fj.run_cycle(tmp_path, on=ON)
    v = [r for r in _verdicts(led) if r["strategy_id"] == "S-X"]
    assert [r["verdict"] for r in v] == ["hold", "demote"]
    assert v[1]["supersedes"]["previous_verdict"] == "hold"
    assert v[1]["supersedes"]["previous_batch_id"] == f"FJ-{ON}"
    assert v[1]["batch_id"] == f"FJ-{ON}-demote|S-X|L-DIAL"
    assert "supersedes" not in v[0]


def test_cl169_a_hold_never_supersedes_an_act(tmp_path):
    """The break test's case: the cycle after the demote reads hold (at T0)
    and must not overwrite it — the day's last row stays the act."""
    led = _late_world(tmp_path)
    fj.run_cycle(tmp_path, on=ON)
    fj.run_cycle(tmp_path, on=ON)
    fj.run_cycle(tmp_path, on=ON)
    v = [r for r in _verdicts(led) if r["strategy_id"] == "S-X"]
    assert [r["verdict"] for r in v] == ["hold", "demote"]


def test_cl169_a_strategy_that_did_not_act_never_gets_a_second_row(tmp_path):
    led = _late_world(tmp_path)
    for _ in range(3):
        fj.run_cycle(tmp_path, on=ON)
    assert [r["verdict"] for r in _verdicts(led)
            if r["strategy_id"] == "S-Y"] == ["hold"]


def test_cl169_the_store_refuses_a_supersession_it_cannot_audit(tmp_path):
    from adaptive_apex.testing.telemetry_store import (StoreRefused,
                                                       write_verdict)
    base = dict(strategy_id="S-X", decided_on=ON, stage="T1",
                verdict="demote", channels_fired=["dial:cost"],
                evidence={"asked": "x"}, thresholds_in_force={"judge": "x"},
                batch_id="B", reason="r")
    for bad in ({"previous_verdict": "hold", "previous_batch_id": "A"},
                {"previous_verdict": "hold", "previous_batch_id": "",
                 "why": "w"},
                {"previous_verdict": "demote", "previous_batch_id": "A",
                 "why": "w"},
                "hold"):
        with pytest.raises(StoreRefused):
            write_verdict(tmp_path / "t.jsonl", **base, supersedes=bad)
    row = write_verdict(tmp_path / "t.jsonl", **base, supersedes={
        "previous_verdict": "hold", "previous_batch_id": "A", "why": "w"})
    assert row["supersedes"]["previous_batch_id"] == "A"
    assert "supersedes" not in write_verdict(tmp_path / "u.jsonl", **base)


def test_cl169_the_gate_runs_the_writer_leg_and_its_three_plants():
    spec = importlib.util.spec_from_file_location(
        "mc_f50", REPO / "scripts" / "mc_f50_forward_judge.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    reds = " ".join(g.R24["red"])
    for p in ("--plant-first-cycle-only", "--plant-hold-supersedes",
              "--plant-every-cycle"):
        assert p in reds
    caught = g.writer_plants(7)
    assert set(caught) == {"--plant-first-cycle-only",
                           "--plant-hold-supersedes", "--plant-every-cycle"}
    assert all(caught.values()), caught


# ------------------------------------------------- CL-199, R-F50-4 (2026-10-09)

def _bleeding_path(n=220, seed=3, drift=-0.004):
    """A leg that bled from its first bar: the forward mean is negative, so
    the R-CL-16 calculator REFUSES a re-fit on it (CL-199's case)."""
    rng = random.Random(seed)
    eq, out = 1.0, [1.0]
    for _ in range(n):
        eq *= 1.0 + drift + rng.gauss(0.0, 0.01)
        out.append(eq)
    return out


def test_cl199_creation_limits_read_the_newest_writer_first_and_never_rebuild():
    rows = [
        {"strategy_id": "S-A", "run_on": "2026-10-03",
         "g1_retired_door_values": {"drawdown_envelope": {"threshold": 0.31}},
         "g1_door_values": {"drawdown_envelope": {"threshold": 0.99}}},
        {"strategy_id": "S-B", "run_on": "2026-09-22",
         "g1_door_values": {"drawdown_envelope": {"threshold": 0.42}},
         "f28": {"bad_luck_dial_drawdown": 0.99}},
        {"strategy_id": "S-C", "run_on": "2026-09-19",
         "f28": {"bad_luck_dial_drawdown": 0.45}},
        {"strategy_id": "S-D", "run_on": "2026-09-11",
         "g1_doors": {"drawdown_envelope": "PASSED"}},
        {"strategy_id": "S-B", "run_on": "2026-09-30",      # a later re-read
         "g1_door_values": {"drawdown_envelope": {"threshold": 0.11}}},
    ]
    got = fj.creation_limits(rows)
    assert got["S-A"]["limit"] == 0.31
    assert got["S-A"]["field"] == "g1_retired_door_values.threshold"
    assert got["S-B"]["limit"] == 0.42          # the verdict of record, not the re-read
    assert got["S-C"]["field"] == "f28.bad_luck_dial_drawdown"
    assert "p95 half" in got["S-C"]["basis"]
    assert "S-D" not in got                     # a string door is no record


def test_cl199_the_refit_refuses_on_a_bleeding_leg_and_the_frozen_limit_retires_it():
    """THE DEFECT, planted on the real calculator: the re-fit refuses on the
    leg's non-positive mean and could never retire; the creation-time limit
    does."""
    from adaptive_apex.testing.stopout_distance import stopout_for_leg
    path = _bleeding_path()
    refit = stopout_for_leg(path)
    assert refit["status"] == "refused"
    assert fj._NONPOSITIVE_MEAN in refit["basis"]
    assert refit["dd_now"] > 0.30
    created = {"limit": 0.30, "field": "g1_door_values.threshold",
               "basis": "b", "judged_on": "2026-09-22"}
    so = fj.forward_stopout(refit, created, basis="frozen")
    assert so["status"] == "measured" and so["room"] < 0
    assert so["refit"]["status"] == "refused"            # the shadow is kept
    j = fj.judge_one(_ev(has_profile=False, stopout=so), fj.StageState(), on=ON)
    assert j.verdict.verdict == "retire"
    assert j.events[0]["cause_ref"] == "stopout|g1_door_values.threshold|0.3"
    # the as-built reading of the same leg holds, which is CL-199
    old = fj.forward_stopout(refit, created, basis="refit")
    assert not fj.stopout_breached(old) and old["needs_edge"]


def test_cl199_the_ruled_floors_govern_every_basis():
    refit = {"status": "unmeasured", "dd_now": 0.9, "n_informative": 12,
             "n_steps": 40, "basis": "below floor"}
    created = {"limit": 0.1, "field": "f", "basis": "b", "judged_on": None}
    so = fj.forward_stopout(refit, created, basis="frozen")
    assert so["status"] == "unmeasured" and not fj.stopout_breached(so)


def test_cl199_a_refusal_with_no_creation_limit_asks_the_edge_check_and_only_absent_retires():
    refit = {"status": "refused", "dd_now": 0.5, "basis":
             "R-CL-16 calculator refused: DrawdownLimitMisuse: mean -0.000400 "
             "is not positive: the quantile path never recovers"}
    so = fj.forward_stopout(refit, None, basis="frozen")
    assert so["needs_edge"] and so["limit_source"] == "forward_refit"
    for state, verdict in ((fj.EDGE_UNDECIDED, "hold"), (fj.EDGE_PRESENT, "hold"),
                           (fj.EDGE_ABSENT, "retire")):
        s = dict(so, refusal_edge={"state": state, "basis": "planted"})
        j = fj.judge_one(_ev(has_profile=False, stopout=s), fj.StageState(), on=ON)
        assert j.verdict.verdict == verdict, state
        assert "refusal routed to the edge check" in j.asked["stopout"]
    s = dict(so, refusal_edge={"state": fj.EDGE_ABSENT, "basis": "planted"})
    j = fj.judge_one(_ev(has_profile=False, stopout=s), fj.StageState(), on=ON)
    assert j.events[0]["cause_ref"] == "stopout|refused-mean|edge-ABSENT"
    # no answer supplied is UNDECIDED, never absent
    assert not fj.stopout_breached(so)


def test_cl199_a_refusal_for_another_reason_is_never_routed_as_a_dead_mean():
    refit = {"status": "refused", "dd_now": 0.5,
             "basis": "R-CL-16 calculator refused: DrawdownLimitMisuse: zero variance"}
    so = fj.forward_stopout(refit, None, basis="frozen")
    assert not so.get("needs_edge")
    assert not fj.stopout_breached(dict(so, refusal_edge={"state": fj.EDGE_ABSENT}))


def test_cl199_an_unknown_basis_is_misuse_and_the_default_is_the_measured_one():
    with pytest.raises(fj.ForwardJudgeMisuse):
        fj.forward_stopout({"status": "measured"}, None, basis="loose")
    assert fj.STOPOUT_BASIS == "frozen"
    assert "frozen" in fj.THRESHOLDS_IN_FORCE["stopout"]


def test_cl199_run_cycle_retires_a_profileless_bleeding_leg_and_records_both_readings(
        tmp_path, monkeypatch):
    """End to end on the stores: a profile-less strategy (no F28 block, so
    T-R7 and T-R14 are not askable) whose creation limit IS recorded, on a
    path that bled — the re-fit refuses, the frozen limit retires, and the
    verdict row carries both readings."""
    from adaptive_apex.testing import forward_exposure
    from adaptive_apex.testing.telemetry_store import read_shape
    for d in ("tester", "forward", "loop_state"):
        (tmp_path / "data" / d).mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        "\n".join(json.dumps({"strategy_id": s, "instrument": "I"})
                  for s in ("S-X", "S-Y")) + "\n", encoding="utf-8")
    (tmp_path / "data" / "loop_state" / "bg_passes.jsonl").write_text(
        json.dumps({"strategy_id": "S-X", "run_on": "2026-09-22",
                    "g1_door_values": {"drawdown_envelope": {"threshold": 0.30}}})
        + "\n", encoding="utf-8")
    path = _bleeding_path()
    pts = [(f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", e) for i, e in enumerate(path)]
    monkeypatch.setattr(forward_exposure, "bar_path", lambda rows, sid: pts)
    asked = []
    out = fj.run_cycle(tmp_path, on=ON,
                       edge_check=lambda row: asked.append(row["strategy_id"])
                       or {"state": fj.EDGE_UNDECIDED, "basis": "planted"})
    assert out["events_written"] == ["retire|S-X|stopout|g1_door_values.threshold|0.3"]
    # S-Y: same path, no creation limit -> the refusal asks the edge check, which holds
    assert out["strategies"]["S-Y"]["verdict"] == "hold"
    assert asked == ["S-Y"]
    assert out["strategies"]["S-Y"]["stopout"]["needs_edge"] is True
    v = {r["strategy_id"]: r for r in
         read_shape(tmp_path / "data" / "tester" / "telemetry.jsonl", "verdict")}
    sx = v["S-X"]["evidence"]["stopout"]
    assert sx["limit_source"] == "g1_door_values.threshold"
    assert sx["refit"]["status"] == "refused"
    assert v["S-X"]["thresholds_in_force"]["judge"] == fj.JUDGE_VERSION


# ----------------------- CL-199 units, aligned per the CL-172/CL-199 ruling

def test_cl199_the_limit_is_compared_as_a_compounded_fraction():
    """The closed form is a SUM of returns (a log loss): 1 - exp(-x) puts it
    in the judge's unit; the bootstrap p95 is already a fraction."""
    assert fj.compounded_limit(0.5, None) == pytest.approx(1 - math.exp(-0.5))
    assert fj.compounded_limit(0.5, 0.45) == pytest.approx(0.45)   # 0.3935 < 0.45
    assert fj.compounded_limit(0.9, 0.45) == pytest.approx(1 - math.exp(-0.9))
    assert fj.compounded_limit(None, None) is None


def test_cl199_a_closed_form_binding_door_is_converted_and_a_bootstrap_one_is_not():
    rows = [
        {"strategy_id": "S-CF", "run_on": "2026-10-03", "g1_retired_door_values":
         {"drawdown_envelope": {"threshold": 0.60, "value": 0.40}}},
        {"strategy_id": "S-BS", "run_on": "2026-09-22", "g1_door_values":
         {"drawdown_envelope": {"threshold": 0.567, "value": 0.567}}},
    ]
    got = fj.creation_limits(rows)
    assert got["S-CF"]["limit"] == pytest.approx(max(1 - math.exp(-0.60), 0.40))
    assert "converted" in got["S-CF"]["units"]
    assert got["S-BS"]["limit"] == 0.567
    assert "bootstrap half binds" in got["S-BS"]["units"]


def test_cl199_a_refit_whose_closed_form_binds_is_read_in_the_same_unit():
    refit = {"status": "measured", "limit": 0.80, "room": 0.30, "dd_now": 0.50,
             "binding_source": "closed_form", "closed_form_loss": 0.80,
             "bootstrap_loss": 0.30, "basis": "b"}
    so = fj.forward_stopout(refit, None, basis="refit")
    assert so["limit"] == pytest.approx(round(1 - math.exp(-0.80), 6))   # 0.5507
    assert so["room"] == pytest.approx(round(1 - math.exp(-0.80) - 0.50, 6))
    assert so["refit"]["limit"] == 0.80          # the shadow keeps the raw figure


def test_cl199_the_stopout_record_carries_both_halves_it_chose_between():
    from adaptive_apex.testing.stopout_distance import stopout_for_leg
    rng = random.Random(5)
    eq, path = 1.0, [1.0]
    for _ in range(220):
        eq *= 1.0 + 0.002 + rng.gauss(0.0, 0.01)
        path.append(eq)
    so = stopout_for_leg(path)
    assert so["status"] == "measured"
    worse = max(so["closed_form_loss"], so["bootstrap_loss"])
    assert so["limit"] == pytest.approx(worse, abs=1e-6)


def test_cl199_the_stopout_basis_is_ruled_not_provisional():
    """Hussain, "yes" — ledger addendum 665's dated note "CL-172 with CL-199,
    per-strategy risk (RULED)": the frozen creation-time limit."""
    import inspect
    doc = inspect.getsource(fj)
    assert fj.STOPOUT_BASIS == "frozen"
    assert "CL-172 with" in doc and "RULED" in doc

"""F153 / CL-520, the second half (RULED: notes under ledger addenda 1148 and
1155): the counted re-run on the SAME consumed window with only the delay
changed, and the T1 re-entry admission record T1's intake verifies.

Plants and twins. The loop module is a stand-in (`_FakeLoop`) whose judge
applies the REAL `holdout_discipline.clamp`, so 642's floor is exercised as
it runs, and whose spawn writes a REAL trial-registry row, so the intake's
counted-look check reads a real pool."""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import holdout_discipline as hd
from adaptive_apex.research import rejudge_bound as rb
from adaptive_apex.research import trial_registry as tr
from adaptive_apex.series.fingerprint import fingerprint_rows
from adaptive_apex.testing import reentry as re_

A_PRIORI = "A PRIORI BOUND (R-CL517-2, dated 2026-11-03): 3660 s for ibkr"
DERIVED = "DERIVED BOUND (R-CL629-1 (iii)): planted; n 150; ln-sd 0.0500"
SERIES = [(f"2026-10-{d:02d} 1{h}:00", 100.0 + d + h / 10) for d in range(1, 29) for h in range(6)]
STATION = {"kind": "station", "members": ["N=20", "N=50"], "cost": 0.0014019999999999998}


def _plan(basis, latency):
    return {"target": fc.CLOSE_PLUS_BOUND, "bars_executable": 40,
            "latency_s": latency, "latency_basis": basis}


def _orig(sid="S-BG-1", *, final=False, basis=A_PRIORI, series=SERIES):
    return {"strategy_id": sid, "instrument": "SPUS.US", "interval": "1h",
            "family": "ts_momentum", "run_on": "2026-11-10 20:55",
            "final_pass": final, "judged_object": dict(STATION),
            "fill_convention": {"plan": _plan(basis, 3660.0)},
            "data": {"consumed": fingerprint_rows(series).compact()},
            "cost": {"round_trip_bps": 14.02, "source": "class_interim", "basis": "x"},
            "f28": {"cost_dial_bps": 20.0}, "route": "sweep", "batch_id": f"BG-{sid}"}


def _pool(tmp, *sids):
    p = tmp / "pool.jsonl"
    for s in sids:
        tr.register(p, tr.Trial(trial_id=s, date="2026-11-10 20:55",
                                trial_type=tr.TrialType.EPISODE, strategy_id=s,
                                family="ts_momentum", instrument_bar_size="SPUS.US 1h",
                                basis="spawned from shape 'trend' via shape-family-map-2 "
                                      "(cutoff 2026-08-25); origin mechanism-cited: x",
                                route="sweep"))
    return p


class _FakeLoop(types.SimpleNamespace):
    pass


def _fake_loop(tmp, pool, *, computes_pass, series=SERIES, priced=DERIVED):
    calls = {"judge": 0, "spawn": 0}

    def spawn(path, *, strategy_id, spawned_on, shape, family, route, instrument,
              bar_size, origin, **kw):
        calls["spawn"] += 1
        tr.register(path, tr.Trial(trial_id=strategy_id, date=spawned_on,
                                   trial_type=tr.TrialType.EPISODE,
                                   strategy_id=strategy_id, family=family,
                                   instrument_bar_size=f"{instrument} {bar_size}",
                                   basis=f"spawned from shape '{shape}'; origin {origin}: re-run",
                                   route=route))
        return types.SimpleNamespace(strategy_id=strategy_id, route=route)

    def judge_survivor(sid, family, sym, s, labels, cost, trips, cand, run_on, pool_ids,
                       note, *, discipline, fill_plan, **kw):
        calls["judge"] += 1
        assert sid in pool_ids, "the re-run must be registered before the judge reads"
        assert cost == 0.0014019999999999998, "the exact float the original judge charged"
        final, cn = hd.clamp(discipline, computes_pass)
        return final, {
            "strategy_id": sid, "instrument": sym, "interval": kw["interval"],
            "family": family, "final_pass": final, "judged_object": dict(STATION),
            "batch_id": f"BG-{sid}", "run_on": run_on,
            "holdout_discipline": {**discipline.as_record(), "clamped": bool(cn),
                                   "clamp_note": cn},
            "fill_convention": {"plan": fill_plan},
            "data": {"consumed": fingerprint_rows(s).compact()}}

    lb = _FakeLoop(
        REPO=tmp, POOL=str(pool), STATE=tmp / "data" / "loop_state",
        prepare_instrument=lambda spec, **kw: types.SimpleNamespace(series=list(series)),
        filtered_labels=lambda rows: {r["ts"]: "L" for r in rows},
        rs=types.SimpleNamespace(GRIDS={"ts_momentum": [{"N": 20}, {"N": 50}]}),
        _fc_record=types.SimpleNamespace(convention=lambda f, g, c: types.SimpleNamespace(
            candidate={"N": 50})),
        # F17 / CL-1625 (2026-12-23): the script reads the candidate through the loop's
        # `spawn_candidate`, the version in force on its day; the same point as above
        spawn_candidate=lambda f, s, i, d: {"N": 50},
        e_fields_for=lambda f, c: {},
        _conventions=lambda: {}, spawn=spawn, E_COMMON={}, E_FIELDS={"ts_momentum": {}},
        _judge_fill_plan=lambda sym, s, iv, run_on: _plan(priced, 60.0),
        cross_rule_pool=lambda **kw: None, judge_survivor=judge_survivor,
        TURNOVER={}, BARS_PER_YEAR={"1h": 1764})
    return lb, calls


def _stores(tmp, passes=(), failures=()):
    ls = tmp / "data" / "loop_state"
    ls.mkdir(parents=True, exist_ok=True)
    for name, rows in (("bg_passes.jsonl", passes), ("bg_failures.jsonl", failures)):
        (ls / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return ls


def _rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


def _target(orig, kind=rb.REENTRY):
    fig = rb.Figure(60.0, rb.DERIVED, 150, 0.05, DERIVED)
    t = rb.targets([orig] if kind != rb.REENTRY else [],
                   [orig] if kind == rb.REENTRY else [], lambda v: fig)
    assert len(t) == 1 and t[0]["kind"] == kind
    return t


def _run(tmp, lb, targets):
    import run_bound_rejudge as rbr
    return rbr.run("2026-11-12", root=tmp, lb=lb,
                   universe={"SPUS.US": ("equities", {"symbol": "SPUS.US"})},
                   targets=targets, pool=lb.POOL)


@pytest.fixture(autouse=True)
def _scripts_on_path(monkeypatch):
    import sys
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "scripts"))


# ---- the decision ----------------------------------------------------------

def test_bound_rejudge_is_a_counted_look_and_keeps_a_fail_of_record_failed():
    d = hd.bound_rejudge_decision([hd.PriorRead("2026-11-10", False)],
                                  of_strategy="S", kind=rb.REENTRY, figure_basis=DERIVED)
    assert d.may_judge and d.decision in hd.COUNTED_RETRIES
    final, note = hd.clamp(d, True)
    assert final is False and note.startswith(hd.CLAMPED_MARK)
    assert hd.computed_final({"final_pass": False,
                              "holdout_discipline": {"clamp_note": note}}) is True
    assert hd.computed_final({"final_pass": False,
                              "holdout_discipline": {"clamp_note": ""}}) is False


def test_plant_an_empty_record_is_not_re_run():
    d = hd.bound_rejudge_decision([], of_strategy="S", kind=rb.REENTRY, figure_basis=DERIVED)
    assert not d.may_judge and d.decision == hd.UNDECIDABLE


def test_a_pass_of_record_may_be_taken_away_by_its_re_run():
    d = hd.bound_rejudge_decision([hd.PriorRead("2026-11-10", True)],
                                  of_strategy="S", kind=rb.CUTOVER, figure_basis=DERIVED)
    assert hd.clamp(d, False)[0] is False


# ---- the runner ------------------------------------------------------------

def test_twin_a_failed_cell_that_computes_a_pass_reenters_t1_and_stays_failed(tmp_path):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, failures=[o])
    lb, calls = _fake_loop(tmp_path, pool, computes_pass=True)
    out = _run(tmp_path, lb, _target(o))
    assert [x["outcome"] for x in out] == [rb.REENTER_T1]
    assert calls == {"judge": 1, "spawn": 1}
    fails = _rows(ls / "bg_failures.jsonl")
    assert len(fails) == 2 and fails[1]["strategy_id"] == "S-BG-1-RB"
    assert fails[1]["final_pass"] is False, "642's clamp: the verdict of record stays FAILED"
    assert _rows(ls / "bg_passes.jsonl") == [], "a re-entrant never reaches the passes ledger"
    store = _rows(ls / "bg_rejudge_bound.jsonl")
    assert store[0]["outcome"] == rb.REENTER_T1 and store[0]["computed_pass"] is True
    adm = _rows(ls / "bg_t1_reentry.jsonl")
    assert len(adm) == 1 and adm[0]["verdict_of_record"] == "FAILED"
    v = re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="2026-11-12")
    assert v.strategy_id == "S-BG-1-RB" and v.scorecard_status == re_.REENTRY_STATUS
    assert v.judged_object == STATION


def test_twin_a_failed_cell_that_still_fails_stays_out(tmp_path):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, failures=[o])
    lb, _ = _fake_loop(tmp_path, pool, computes_pass=False)
    assert [x["outcome"] for x in _run(tmp_path, lb, _target(o))] == [rb.STAYS_FAILED]
    assert _rows(ls / "bg_t1_reentry.jsonl") == []


def test_a_cutover_pass_that_fails_its_re_run_is_retired(tmp_path):
    o = _orig(final=True)
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, passes=[o])
    lb, _ = _fake_loop(tmp_path, pool, computes_pass=False)
    out = _run(tmp_path, lb, _target(o, rb.CUTOVER))
    assert [x["outcome"] for x in out] == [rb.RETIRE]
    assert set(rb.retire_causes(_rows(ls / "bg_rejudge_bound.jsonl"))) == {"S-BG-1"}
    assert _rows(ls / "bg_t1_reentry.jsonl") == []


def test_plant_a_restated_window_is_refused_before_any_look(tmp_path):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, failures=[o])
    moved = list(SERIES)
    moved[7] = (moved[7][0], moved[7][1] + 0.01)
    lb, calls = _fake_loop(tmp_path, pool, computes_pass=True, series=moved)
    out = _run(tmp_path, lb, _target(o))
    assert out[0]["refusal"] == "RESTATED"
    assert calls == {"judge": 0, "spawn": 0}, "no look is taken on other bytes"
    assert _rows(ls / "bg_rejudge_bound.jsonl")[0]["refusal"] == "RESTATED"


def test_a_series_that_grew_after_the_judgement_is_cut_back_to_the_same_bytes(tmp_path):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    _stores(tmp_path, failures=[o])
    grown = list(SERIES) + [("2026-10-29 10:00", 200.0)]
    lb, calls = _fake_loop(tmp_path, pool, computes_pass=True, series=grown)
    assert _run(tmp_path, lb, _target(o))[0]["outcome"] == rb.REENTER_T1


def test_plant_a_point_object_is_refused(tmp_path):
    o = {**_orig(), "judged_object": {"kind": "candidate", "params": {"N": 50}}}
    pool = _pool(tmp_path, o["strategy_id"])
    _stores(tmp_path, failures=[o])
    lb, calls = _fake_loop(tmp_path, pool, computes_pass=True)
    assert _run(tmp_path, lb, _target(o))[0]["refusal"] == "POINT_OBJECT"
    assert calls["judge"] == 0


def test_the_same_figure_never_re_runs_a_row_twice(tmp_path):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, failures=[o])
    lb, _ = _fake_loop(tmp_path, pool, computes_pass=False)
    _run(tmp_path, lb, _target(o))
    done = {r["key"] for r in _rows(ls / "bg_rejudge_bound.jsonl")}
    fig = rb.Figure(60.0, rb.DERIVED, 150, 0.05, DERIVED)
    assert rb.targets([], [o], lambda v: fig, done=done) == []


# ---- the intake's check ----------------------------------------------------

def _admitted(tmp_path, **over):
    o = _orig()
    pool = _pool(tmp_path, o["strategy_id"])
    ls = _stores(tmp_path, failures=[o])
    lb, _ = _fake_loop(tmp_path, pool, computes_pass=True, **over)
    _run(tmp_path, lb, _target(o))
    return o, pool, _rows(ls / "bg_failures.jsonl"), _rows(ls / "bg_t1_reentry.jsonl")


def test_plant_a_re_run_priced_on_the_a_priori_bound_again_is_refused(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path, priced=A_PRIORI)
    if not adm:        # the runner's own record must not even be written...
        adm = [re_.admission_record(rerun_row=fails[1], original_row=o, key="k",
                                    run_on="2026-11-12", figure={})]
    with pytest.raises(re_.ReentryRefused, match="a-priori bound again"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")


def test_plant_a_re_run_row_that_claims_a_pass_is_refused(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    fails[1] = {**fails[1], "final_pass": True}
    with pytest.raises(re_.ReentryRefused, match="clamp"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")


def test_plant_an_uncounted_re_run_is_refused(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    bare = tmp_path / "bare_pool.jsonl"
    bare.write_text(pool.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    with pytest.raises(re_.ReentryRefused, match="counted"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=bare, verified_on="d")


def test_plant_other_bytes_are_refused(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    fails[1] = {**fails[1], "data": {"consumed": {"digest": "0" * 16}}}
    with pytest.raises(re_.ReentryRefused, match="consumed bytes"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")


def test_plant_a_cell_that_failed_on_a_measured_delay_is_out_of_scope(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    fails[0] = {**fails[0], "fill_convention": {"plan": _plan(DERIVED, 60.0)}}
    with pytest.raises(re_.ReentryRefused, match="a-priori delay bound"):
        re_.verify(adm[0], passes=[], failures=fails, pool_path=pool, verified_on="d")


def test_plant_a_passed_original_never_re_enters(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    with pytest.raises(re_.ReentryRefused, match="passes ledger"):
        re_.verify(adm[0], passes=[{**o, "final_pass": True}], failures=fails,
                   pool_path=pool, verified_on="d")


# ---- the forward readers ---------------------------------------------------

def test_forward_readers_see_a_re_entrants_judged_row_and_its_stop_out_limit(tmp_path):
    from adaptive_apex.testing import forward_judge as fj
    o, pool, fails, adm = _admitted(tmp_path)
    fails[1] = {**fails[1],
                "f28": {"bad_luck_dial_drawdown": 0.25}}
    rows = re_.creation_rows([], fails, adm)
    assert [r["strategy_id"] for r in rows] == ["S-BG-1-RB"]
    assert rows[0]["admission"]["verdict_of_record"] == "FAILED"
    assert "S-BG-1" not in {r["strategy_id"] for r in rows}, "the original is not a creation row"
    assert re_.creation_rows([], fails, []) == [], "no admission, nothing added"
    assert fj.creation_limits(rows)["S-BG-1-RB"]["limit"] == pytest.approx(0.25)
    assert "S-BG-1-RB" not in fj.creation_limits([]), "the plant: without the reader, ABSENT"


def test_creation_rows_at_a_root_without_admissions_is_the_passes_ledger(tmp_path):
    p = {"strategy_id": "P", "final_pass": True}
    _stores(tmp_path, passes=[p])
    assert re_.creation_rows_at(tmp_path) == [p]


# ---- the health reading and T2's readers -------------------------------------

def _registry(tmp, *rows):
    p = tmp / "data" / "tester" / "registry.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _c33(tmp):
    from adaptive_apex.health import monitors as M
    return M.c33(M.MonitorContext("2026-11-12", 0.0, root=str(tmp)))


def test_twin_c33_reads_a_re_entrant_named_by_its_admission_record_as_verified(tmp_path):
    o, pool, fails, adm = _admitted(tmp_path)
    _registry(tmp_path, {"strategy_id": "S-BG-1-RB", "spec_hash": "h", "verified_on": "d",
                         "scorecard_status": re_.REENTRY_STATUS})
    assert "not 'passed'" not in str(_c33(tmp_path))


def test_plant_c33_reads_a_re_entrant_status_without_its_record_as_a_disagreement(tmp_path):
    _stores(tmp_path)
    _registry(tmp_path, {"strategy_id": "S-BG-9-RB", "spec_hash": "h", "verified_on": "d",
                         "scorecard_status": re_.REENTRY_STATUS})
    assert "not 'passed'" in str(_c33(tmp_path))


def test_t2_reads_a_re_entrants_break_even_from_its_re_run_row(tmp_path, monkeypatch):
    import t2_live_run as t2
    o, pool, fails, adm = _admitted(tmp_path)
    fails[1]["f28"] = {"cost_dial_bps": 31.5}
    (tmp_path / "data" / "loop_state" / "bg_failures.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in fails), encoding="utf-8")
    monkeypatch.setattr(t2, "REPO", tmp_path)
    monkeypatch.setattr(t2, "PASSES", tmp_path / "data" / "loop_state" / "bg_passes.jsonl")
    assert t2._f28_breakeven_bps("S-BG-1-RB") == pytest.approx(31.5)
    assert t2._f28_breakeven_bps("S-BG-1") is None, "the original is not a creation row"


def test_twin_intake_admits_a_verified_re_entrant_once_labelled_failed_of_record(tmp_path, monkeypatch):
    from adaptive_apex.testing import forward_holds as fh
    o, pool, fails, adm = _admitted(tmp_path)
    monkeypatch.setattr(fh, "hold_reason", lambda row, root=".", void=None: None)
    reg = tmp_path / "data" / "tester" / "registry.jsonl"
    known = set()
    got = re_.intake(tmp_path, known=known, registry_path=reg, pool_path=pool, on="2026-11-12")
    assert got["admitted"] == ["S-BG-1-RB"] and got["refused"] == []
    rows = _rows(reg)
    assert rows[0]["scorecard_status"] == re_.REENTRY_STATUS
    assert re_.intake(tmp_path, known=known, registry_path=reg, pool_path=pool,
                      on="2026-11-12")["admitted"] == [], "admitted once"


def test_plant_intake_refuses_an_admission_the_ledgers_contradict_and_admits_nothing(tmp_path, monkeypatch):
    from adaptive_apex.testing import forward_holds as fh
    o, pool, fails, adm = _admitted(tmp_path)
    monkeypatch.setattr(fh, "hold_reason", lambda row, root=".", void=None: None)
    store = tmp_path.joinpath(*re_.STORE)
    store.write_text(json.dumps({**adm[0], "consumed_digest": "f" * 16}) + "\n", encoding="utf-8")
    reg = tmp_path / "data" / "tester" / "registry.jsonl"
    got = re_.intake(tmp_path, known=set(), registry_path=reg, pool_path=pool, on="d")
    assert got["admitted"] == [] and "consumed bytes" in got["refused"][0]
    assert not reg.exists()


def test_intake_holds_a_re_entrant_the_forward_holds_hold(tmp_path, monkeypatch):
    from adaptive_apex.testing import forward_holds as fh
    o, pool, fails, adm = _admitted(tmp_path)
    monkeypatch.setattr(fh, "hold_reason", lambda row, root=".", void=None: "S-BG-1-RB: WAITING ON SCREENING")
    reg = tmp_path / "data" / "tester" / "registry.jsonl"
    got = re_.intake(tmp_path, known=set(), registry_path=reg, pool_path=pool, on="d")
    assert got["admitted"] == [] and got["waiting"] == ["S-BG-1-RB: WAITING ON SCREENING"]


def test_the_tester_intake_sweep_admits_a_re_entrant_through_its_own_record(tmp_path, monkeypatch):
    import loop_tester as lt
    from adaptive_apex.testing import forward_holds as fh
    o, pool, fails, adm = _admitted(tmp_path)
    monkeypatch.setattr(fh, "hold_reason", lambda row, root=".", void=None: None)
    ls = tmp_path / "data" / "loop_state"
    for name, val in (("REPO", tmp_path), ("PASSES", ls / "bg_passes.jsonl"),
                      ("REGISTRY", tmp_path / "data" / "tester" / "registry.jsonl"),
                      ("SETTLED_PARKS", tmp_path / "data" / "tester" / "settled_parks.jsonl"),
                      ("POOL", pool), ("LESSONS", tmp_path / "lessons.jsonl")):
        monkeypatch.setattr(lt, name, val)
    got = lt.intake_sweep("2026-11-12")
    assert got["admitted"] == ["S-BG-1-RB"] and got["halted"] == []
    assert _rows(tmp_path / "data" / "tester" / "registry.jsonl")[0]["scorecard_status"] \
        == re_.REENTRY_STATUS

"""F03 / CL-814, R-CL814-1 RULED (A) (ledger note fbdf37fe): the one counted,
hold-only re-check of a legacy single-rule pass at its first tradable price,
and T2's condition (i) that makes a failed or missing re-check WAIT.

Plants and twins. The runner is driven against a stand-in loop module whose
spawn writes a REAL trial-registry row (so "counted" is read off a real pool)
and whose judge applies the REAL `holdout_discipline.clamp`."""

from __future__ import annotations

import ast
import json
import types
from pathlib import Path

import pytest

from adaptive_apex.research import convention_recheck as cr
from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import holdout_discipline as hd
from adaptive_apex.research import trial_registry as tr
from adaptive_apex.testing.promotion_judge import t2_promotion_gate

REPO = Path(__file__).resolve().parents[1]


def _pass(sid="S-BG-1", family="breakout", inst="AMD.US", **over):
    """A legacy pass row as the live ledger carries it: no fill block, no
    data, no cost, no judged object (measured on all 13, 2026-11-19)."""
    r = {"strategy_id": sid, "family": family, "instrument": inst,
         "run_on": "2026-08-30", "final_pass": True, "kc4_pass": True}
    r.update(over)
    return r


def _recheck(sid="S-BG-1", outcome=cr.WAITS, real=False, digest=None):
    judged = {"data": {"source": {"digest": digest, "file": "X.csv"}}} if digest else {}
    return {"kind": cr.KIND, "strategy_id": sid, "outcome": outcome,
            "run_on": "2026-11-19", "convention": fc.NEXT_CLOSE,
            "real_fill_priced": real, "judged": judged}


def _gate(reason):
    return t2_promotion_gate(
        parity_streak_unbroken=True, paper_trade_count=5, expected_trade_range=(1, 10),
        paper_shortfall_mean_bps=1.0, cost_dial_bps=100.0,
        pooled_shortfalls_bps=[1.0] * 400, first_tradable_wait_reason=reason)


def _due(passes, live, rechecks, *, moved=False, measured=False):
    return cr.due(passes, live, rechecks, moved=lambda r: moved,
                  delay_measured=lambda v: measured)


# ---- T2's condition (i) ----------------------------------------------------

def test_plant_a_legacy_pass_whose_recheck_failed_does_not_pass_t2():
    reason = cr.wait_reason(_pass(), [_recheck(outcome=cr.WAITS)])
    assert reason and reason.startswith("WAITS ON FINER DATA")
    g = _gate(reason)
    assert g.conditions["i_first_tradable_recheck"] is False
    assert not g.passed and "WAITS ON FINER DATA" in g.reason


def test_twin_a_legacy_pass_whose_recheck_holds_is_unchanged_at_t2():
    assert cr.wait_reason(_pass(), [_recheck(outcome=cr.HOLDS)]) is None
    g = _gate(None)
    assert g.conditions["i_first_tradable_recheck"] is True


def test_plant_a_legacy_pass_owed_and_not_rechecked_waits():
    assert "never a pass" in cr.wait_reason(_pass(), [])
    owed = {"strategy_id": "S-BG-1", "why": cr.MOVED}
    assert cr.MOVED in cr.wait_reason(_pass(), [_recheck(outcome=cr.HOLDS)], owed=owed)


def test_plant_a_refused_recheck_waits_naming_its_refusal():
    r = dict(_recheck(outcome=cr.REFUSED), refusal="NO_FROZEN_PARAMS", why="none")
    assert "NO_FROZEN_PARAMS" in cr.wait_reason(_pass(), [r])


def test_buy_and_hold_is_never_in_scope_never_due_never_held():
    bh = _pass(family="buy_and_hold")
    assert cr.wait_reason(bh, []) is None
    assert _due([bh], ["S-BG-1"], []) == []


def test_a_pass_judged_at_a_recorded_executable_fill_is_out_of_scope():
    new = _pass(fill_convention={"judged_under": fc.NEXT_OPEN, "word": "ROBUST"})
    assert not cr.in_scope(new) and cr.wait_reason(new, []) is None
    same = _pass(fill_convention={"judged_under": fc.SAME_CLOSE})
    assert cr.in_scope(same), "a recorded SAME close is not an executable fill"


def test_the_gate_default_leaves_every_existing_caller_unchanged():
    g = _gate(None)
    assert g.conditions["i_first_tradable_recheck"] is True


# ---- who is due -------------------------------------------------------------

def test_only_live_legacy_single_rule_passes_are_due():
    rows = [_pass("S-A"), _pass("S-VOID"), _pass("S-BH", family="buy_and_hold")]
    got = _due(rows, ["S-A", "S-BH"], [])
    assert [o["strategy_id"] for o in got] == ["S-A"] and got[0]["why"] == cr.NEVER


def test_plant_a_second_recheck_without_a_moved_series_is_refused():
    assert _due([_pass()], ["S-BG-1"], [_recheck(outcome=cr.WAITS)]) == []
    assert _due([_pass()], ["S-BG-1"], [_recheck(outcome=cr.HOLDS)]) == []


def test_a_moved_series_owes_a_recheck_again():
    got = _due([_pass()], ["S-BG-1"], [_recheck()], moved=True)
    assert got and got[0]["why"] == cr.MOVED


def test_a_newly_measured_delay_lifts_a_wait_but_never_retests_a_hold():
    got = _due([_pass()], ["S-BG-1"], [_recheck(outcome=cr.WAITS)], measured=True)
    assert got and got[0]["why"] == cr.DELAY_MEASURED
    assert _due([_pass()], ["S-BG-1"], [_recheck(outcome=cr.HOLDS)], measured=True) == []
    assert _due([_pass()], ["S-BG-1"], [_recheck(real=True)], measured=True) == []


def test_series_moved_reads_the_fingerprint_and_never_moves_an_unrecorded_row(tmp_path):
    assert cr.series_moved(_recheck(), tmp_path) is False
    assert cr.series_moved(_recheck(digest="abc"), tmp_path) is True, \
        "the bytes it stood on are gone: owed again"


# ---- the worst executable convention ----------------------------------------

def test_worst_convention_is_the_lowest_executable_and_never_the_same_close():
    pick, _ = cr.worst_convention({fc.SAME_CLOSE: -9.0, fc.NEXT_CLOSE: 0.02,
                                   fc.NEXT_OPEN: 0.01})
    assert pick == fc.NEXT_OPEN
    pick, _ = cr.worst_convention({fc.NEXT_CLOSE: 0.01, fc.NEXT_OPEN: 0.01})
    assert pick == fc.NEXT_CLOSE, "ties resolve in the fixed order"
    assert cr.worst_convention({fc.SAME_CLOSE: 0.1})[0] is None


# ---- the runner, end to end ------------------------------------------------

SERIES = [(f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}", 100.0 + (i % 7) - (i % 3))
          for i in range(400)]


def _pool(tmp):
    p = tmp / "pool.jsonl"
    tr.register(p, tr.Trial(trial_id="S-BG-1", date="2026-08-30",
                            trial_type=tr.TrialType.EPISODE, strategy_id="S-BG-1",
                            family="breakout", instrument_bar_size="AMD.US 1d",
                            basis="spawned from shape 'breakout' via shape-family-map-2 "
                                  "(cutoff 2026-08-25); origin mechanism-cited: x",
                            route="sweep"))
    return p


def _fake_loop(tmp, pool, *, computes_pass, venue_conv=fc.NEXT_OPEN, computes_close=None):
    calls = {"judge": 0, "spawn": 0, "plan": None, "object": None}

    def spawn(path, *, strategy_id, spawned_on, shape, family, route, instrument,
              bar_size, origin, **kw):
        calls["spawn"] += 1
        tr.register(path, tr.Trial(trial_id=strategy_id, date=spawned_on,
                                   trial_type=tr.TrialType.EPISODE,
                                   strategy_id=strategy_id, family=family,
                                   instrument_bar_size=f"{instrument} {bar_size}",
                                   basis=f"spawned from shape '{shape}'; origin {origin}: x",
                                   route=route))
        return types.SimpleNamespace(strategy_id=strategy_id, route=route)

    def judge_survivor(sid, family, sym, s, labels, cost, trips, cand, run_on, pool_ids,
                       note, *, discipline, fill_plan, judged_object, **kw):
        calls["judge"] += 1
        calls["plan"], calls["object"], calls["cand"] = fill_plan, judged_object, cand
        assert sid in pool_ids, "the re-check must be registered before the judge reads"
        assert discipline.decision == hd.BOUND_REJUDGE
        # R-CL814-2 (A): the decision-close look (`fill_plan` None) may compute
        # its own verdict; by default both looks compute `computes_pass`
        at_close = fill_plan is None and computes_close is not None
        final, cn = hd.clamp(discipline, computes_close if at_close else computes_pass)
        return final, {"strategy_id": sid, "final_pass": final, "kc4_pass": final,
                       "holdout_discipline": {"clamp_note": cn}}

    # a stand-in for the loop's venue plan: it names its convention (the
    # prices are the `readings` the plants hand in)
    venue_plan = types.SimpleNamespace(convention=lambda: venue_conv, tag="venue")
    lb = types.SimpleNamespace(
        REPO=tmp, POOL=str(pool), STATE=tmp / "data" / "loop_state",
        prepare_instrument=lambda spec, **kw: types.SimpleNamespace(
            series=list(SERIES), cost=0.003, cost_source="registry", cost_basis="b"),
        filtered_labels=lambda rows: {r["ts"]: "L" for r in rows},
        rs=types.SimpleNamespace(SINGLE={"breakout": lambda s, i, p, pos: 1 if i % 5 else 0},
                                 WARMUP=100),
        spawn=spawn, E_COMMON={}, E_FIELDS={},
        # F17 / CL-1625 (2026-12-23): the §E fields of the params a look runs
        e_fields_for=lambda f, c: {},
        _judge_fill_plan=lambda sym, s, iv, run_on: venue_plan,
        cross_rule_pool=lambda **kw: None, judge_survivor=judge_survivor,
        TURNOVER={}, BARS_PER_YEAR={"1d": 252})
    return lb, calls


@pytest.fixture(autouse=True)
def _scripts_on_path(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "scripts"))


def _stores(tmp, passes):
    ls = tmp / "data" / "loop_state"
    ls.mkdir(parents=True, exist_ok=True)
    (ls / "bg_passes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in passes),
                                        encoding="utf-8")
    return ls


def _run(tmp, lb, owed, frozen):
    import run_convention_recheck as rcr
    return rcr.run("2026-11-19", root=tmp, lb=lb, owed=owed, frozen=frozen,
                   universe={"AMD.US": ("equities", {"symbol": "AMD.US"})},
                   pool=lb.POOL)


def _owed():
    return [{"strategy_id": "S-BG-1", "instrument": "AMD.US", "family": "breakout",
             "interval": "1d", "venue": "ibkr", "why": cr.NEVER}]


def _store(tmp):
    p = tmp.joinpath(*cr.STORE)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] \
        if p.exists() else []


def test_plant_a_failed_recheck_is_recorded_waits_and_counted(tmp_path, monkeypatch):
    import run_convention_recheck as rcr
    monkeypatch.setattr(rcr, "readings", lambda *a, **k: {fc.NEXT_CLOSE: 0.02,
                                                           fc.NEXT_OPEN: -0.01})
    ls = _stores(tmp_path, [_pass()])
    # R-CL814-2 (A), ledger note d374390f: the pass PASSES at the decision close
    # and FAILS at the fill, so its legacy KC4 door flips: it WAITS, on TWO
    # counted looks. ~~calls["judge"] == 1; pool ["S-BG-1", "S-BG-1-CR"]~~ (the
    # single look of R-CL814-1 as first built, superseded by the ruling)
    lb, calls = _fake_loop(tmp_path, _pool(tmp_path), computes_pass=False,
                           computes_close=True)
    out = _run(tmp_path, lb, _owed(), {"S-BG-1": {"N": 20}})
    assert out[0]["outcome"] == cr.WAITS and calls["judge"] == 2
    assert [t.trial_id for t in tr.read(lb.POOL)] == ["S-BG-1", "S-BG-1-CC", "S-BG-1-CR"], \
        "both looks counted in the pool"
    row = _store(tmp_path)[0]
    assert row["outcome"] == cr.WAITS and row["convention"] == fc.NEXT_OPEN, \
        "the worst executable convention, fixed before the look"
    assert calls["plan"].convention() == fc.NEXT_OPEN
    assert calls["object"] == "candidate" and calls["cand"] == {"N": 20}, \
        "the legacy object at the params frozen at T0"
    assert "S-BG-1-CR" not in (ls / "bg_passes.jsonl").read_text(encoding="utf-8")
    assert not (ls / "bg_failures.jsonl").exists(), "kept off the creation ledgers"
    assert cr.wait_reason(_pass(), _store(tmp_path)).startswith("WAITS ON FINER DATA")


def test_twin_a_held_recheck_lifts_nothing_and_adds_no_pass(tmp_path, monkeypatch):
    import run_convention_recheck as rcr
    monkeypatch.setattr(rcr, "readings", lambda *a, **k: {fc.NEXT_CLOSE: 0.02,
                                                           fc.NEXT_OPEN: 0.03})
    ls = _stores(tmp_path, [_pass()])
    lb, calls = _fake_loop(tmp_path, _pool(tmp_path), computes_pass=True)
    out = _run(tmp_path, lb, _owed(), {"S-BG-1": {"N": 20}})
    assert out[0]["outcome"] == cr.HOLDS and _store(tmp_path)[0]["convention"] == fc.NEXT_CLOSE
    assert cr.wait_reason(_pass(), _store(tmp_path)) is None
    assert (ls / "bg_passes.jsonl").read_text(encoding="utf-8").count("\n") == 1


def test_plant_a_pass_without_frozen_params_is_refused_before_any_look(tmp_path):
    _stores(tmp_path, [_pass()])
    lb, calls = _fake_loop(tmp_path, _pool(tmp_path), computes_pass=True)
    out = _run(tmp_path, lb, _owed(), {})
    assert out[0]["refusal"] == "NO_FROZEN_PARAMS" and calls["judge"] == 0
    assert calls["spawn"] == 0
    assert "NO_FROZEN_PARAMS" in cr.wait_reason(_pass(), _store(tmp_path))


def test_plant_a_pass_with_no_spawn_record_is_refused_before_any_look(tmp_path):
    _stores(tmp_path, [_pass("S-BG-9")])
    lb, calls = _fake_loop(tmp_path, _pool(tmp_path), computes_pass=True)
    out = _run(tmp_path, lb, [dict(_owed()[0], strategy_id="S-BG-9")], {"S-BG-9": {"N": 1}})
    assert out[0]["refusal"] == "NO_SPAWN_RECORD" and calls["judge"] == 0
    assert calls["spawn"] == 0 and "NO_SPAWN_RECORD" in cr.wait_reason(
        _pass("S-BG-9"), _store(tmp_path))


def test_a_measured_delay_prices_the_real_fill_without_a_proxy(tmp_path):
    _stores(tmp_path, [_pass()])
    lb, calls = _fake_loop(tmp_path, _pool(tmp_path), computes_pass=True,
                           venue_conv=fc.CLOSE_PLUS_LATENCY)
    _run(tmp_path, lb, _owed(), {"S-BG-1": {"N": 20}})
    row = _store(tmp_path)[0]
    assert row["real_fill_priced"] is True and row["convention"] == fc.CLOSE_PLUS_LATENCY


def test_t2_runner_passes_condition_i_to_the_gate():
    tree = ast.parse((REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8"))
    kws = {k.arg for n in ast.walk(tree) if isinstance(n, ast.Call)
           and getattr(n.func, "id", None) == "t2_promotion_gate" for k in n.keywords}
    assert "first_tradable_wait_reason" in kws

"""Item 14 S2 — the TESTING loop's five learning edges wired (2026-09-18).

Pins, built to REFUTE the wires rather than to pass them:
  * the forward intake never turns a declared absence, an ambiguous zero
    or a missing fill into a False or a 0.0 — it defers the row and says
    why; its rows satisfy the decay monitor's own schema check;
  * the g3 seam's tick is DISTINCT period dates (the first dry run counted
    hourly rows and would have resolved 7 predictions on 15 days), resolves
    nothing before its horizon, records a pre-13B row as an UNSCORED
    resolution with the reason, and is idempotent on its record;
  * the phase calendar: a first-ever tick is not a boundary;
  * the exchange rate stands at 0.5 with BOTH CI reasons until both sides
    clear T-R3, and live rows without a number are counted, not zeroed;
  * the composition wire names the M-stepper gap for a multi-leg strategy
    instead of comparing a series to itself;
  * the wires themselves: the standing loop reaches each symbol (the
    audit's own grader, run over the audit's own rows), `import os` is
    present in loop_tester (the NameError that silenced receipts), and the
    stub detector finds no empty box at the new call sites.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.prospecting import phase_calendar as pc
from adaptive_apex.research.decay_monitor import INTAKE_FIELDS, read_intake
from adaptive_apex.research.forward_feedback import RunningScoreLedger
from adaptive_apex.testing import composition_wire as cw
from adaptive_apex.testing import exchange_rate_wire as xw
from adaptive_apex.testing import forward_intake as fi
from adaptive_apex.testing import g3_resolution as g3

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _periods(sid, scores, start=1):
    return [{"shape": "period", "strategy_id": sid,
             "period_end": f"2026-09-{start + i:02d}", "running_score": s}
            for i, s in enumerate(scores)]


# ------------------------------------------------------------ forward intake

def test_intake_defers_absences_and_zeros_and_never_writes_a_stand_in():
    rows = (_periods("A", [{"not_applicable": "refused"}] * 12)
            + _periods("Z", [0.0] * 12)
            + _periods("S", [0.5] * 12))       # scored, but did not fall
    out, rep = fi.derive_intake_rows(period_rows=rows, trade_rows=[],
                                     state_rows=[], existing_ids=set())
    ids = {r["strategy_id"] for r in out}
    assert "A" not in ids and "Z" not in ids
    assert "absence" in rep["deferred"]["A"] and "zero" in rep["deferred"]["Z"]
    s = next(r for r in out if r["strategy_id"] == "S")
    assert s["running_score_fell"] is False
    assert s["observed_cost_bps"] is None          # no fills: None, not 0.0
    assert s["observed_drawdown"] is None          # no equity: None
    assert s["observed_regime_lag_bars"] is None


def test_intake_derives_a_fall_and_uses_explicit_plus_implicit_only():
    rows = _periods("F", [0.8] * 5 + [0.2] * 5)
    trades = [{"shape": "trade", "strategy_id": "F", "decided_on": "2026-09-03",
               "fills": [{"px": 1}], "venue_fees_bps": 5.51,
               "execution_delay_bars": 2.0,
               "shortfall": {"explicit": 5.51,
                             "implicit": {"not_applicable": "no book"}}}]
    state = [{"strategy_id": "F", "equity": e, "last_date": f"2026-09-{d:02d}"}
             for d, e in ((1, 1.0), (2, 1.1), (3, 0.99), (4, 1.05))]
    out, _ = fi.derive_intake_rows(period_rows=rows, trade_rows=trades,
                                   state_rows=state, existing_ids=set())
    r = out[0]
    assert r["running_score_fell"] is True
    assert r["observed_cost_bps"] == pytest.approx(5.51)   # not 11.02
    assert r["observed_delay_bars"] == 2.0
    assert r["observed_drawdown"] == pytest.approx((1.1 - 0.99) / 1.1)
    assert r["observed_parameter_drift_steps"] == 0.0


def test_intake_rows_pass_the_monitors_schema_and_are_idempotent(tmp_path):
    rows = _periods("F", [0.8] * 5 + [0.2] * 5)
    out, _ = fi.derive_intake_rows(period_rows=rows, trade_rows=[],
                                   state_rows=[], existing_ids=set())
    assert set(INTAKE_FIELDS) <= set(out[0])
    p = tmp_path / "intake.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in out) + "\n", encoding="utf-8")
    assert len(read_intake(p)) == 1
    again, rep = fi.derive_intake_rows(period_rows=rows, trade_rows=[],
                                       state_rows=[],
                                       existing_ids={out[0]["telemetry_id"]})
    assert again == [] and rep["already_present"] == 1


def test_profiles_come_only_from_a_persisted_f28_block():
    profiles, rep = fi.profiles_from_passes([
        {"strategy_id": "OLD"},
        {"strategy_id": "NEW", "f28": {"cost_dial_bps": 12.0,
                                       "regime_lag_dial_bars": 4.0,
                                       "bad_luck_dial_drawdown": 0.2}}])
    assert "OLD" not in profiles and rep["without_f28_block"] == ["OLD"]
    assert profiles["NEW"].cost_dial_bps == 12.0
    assert profiles["NEW"].delay_dial_bars is None


# ------------------------------------------------------------- g3 resolution

def _pass(sid, **kw):
    r = {"strategy_id": sid, "instrument": "X.US", "family": "ma_cross",
         "run_on": "2026-06-01", "final_pass": True, "g3": 1.2}
    r.update(kw)
    return r


def _state(sid, n, step=0.001):
    return [{"strategy_id": sid, "equity": 1.0 + step * i,
             "last_date": f"2026-{7 + i // 28:02d}-{1 + i % 28:02d}"}
            for i in range(n + 1)]


def test_nothing_resolves_before_the_horizon_and_the_tick_is_distinct_dates():
    ledger, rep = g3.build_ledger([_pass("A"), _pass("B", final_pass=False)],
                                  recorded_ids=set(), horizon=5)
    assert rep["registered"] == 1
    rows = g3.resolve_due(ledger, pass_rows=[_pass("A")],
                          period_counts={"A": 4}, state_rows=_state("A", 10),
                          on="2026-09-18")
    assert rows == [] and len(ledger.unresolved()) == 1


def test_a_pre_13b_row_resolves_unscored_with_the_reason():
    ledger, _ = g3.build_ledger([_pass("A")], recorded_ids=set(), horizon=5)
    rows = g3.resolve_due(ledger, pass_rows=[_pass("A")],
                          period_counts={"A": 5}, state_rows=_state("A", 10),
                          on="2026-09-18")
    assert rows[0]["scored"] is False and "pre-13B" in rows[0]["note"]
    assert rows[0]["actual_retention"] is None and rows[0]["shortfall"] is None


def test_a_13b_row_resolves_like_for_like_on_the_persisted_denominator():
    row = _pass("A", g3_in_sample=0.002, g3_out_of_sample=0.0024)
    ledger, _ = g3.build_ledger([row], recorded_ids=set(), horizon=5)
    rows = g3.resolve_due(ledger, pass_rows=[row], period_counts={"A": 6},
                          state_rows=_state("A", 10, step=0.001),
                          on="2026-09-18")
    r = rows[0]
    assert r["scored"] is True
    rets = [x for _, x in g3.paper_daily_returns(_state("A", 10, 0.001), "A")][:5]
    assert r["actual_retention"] == pytest.approx(sum(rets) / 5 / 0.002)
    assert r["shortfall"] == pytest.approx(1.2 - r["actual_retention"])


def test_the_record_is_idempotent_and_the_live_step_counts_distinct_dates(tmp_path):
    rec = tmp_path / "g3.jsonl"
    first = g3.step(REPO, on="2026-09-18", record_path=rec)
    second = g3.step(REPO, on="2026-09-18", record_path=rec)
    assert second["already_recorded"] == first["resolved_this_cycle"]
    # every outstanding count is a count of distinct data days, so it is
    # bounded by the paper window, not by the hourly cycle count
    for v in first["outstanding"].values():
        assert v["periods"] < 200


# ------------------------------------------------------------ phase calendar

def test_phase_calendar_boundaries():
    assert pc.phase_of("2026-09-18") == "2026-Q3"
    assert pc.phase_started_on("2026-11-02") == "2026-10-01"
    assert pc.is_boundary("2026-10-01", "2026-09-30") is True
    assert pc.is_boundary("2026-09-18", "2026-09-17") is False
    assert pc.is_boundary("2026-10-01", None) is False     # nothing to close
    with pytest.raises(pc.PhaseMisuse):
        pc.phase_of("nonsense")


# -------------------------------------------------------------- exchange rate

class _Pool:
    def __init__(self, values):
        self.values = values


def test_exchange_rate_stands_provisional_with_both_reasons_until_measured():
    live, without = xw.live_shortfalls([{"strategy_id": "A"},
                                        {"strategy_id": "A", "shortfall_bps": 7.0}])
    assert without == 1 and live == {"A": [7.0]}
    out = xw.measure(pools={("ma_cross", "ibkr"): _Pool([5.5, 5.5])},
                     key_of={"A": ("ma_cross", "ibkr")}, live_by_sid=live,
                     dial_by_key={("ma_cross", "ibkr"): 11.02}, on="2026-09-18")
    rec = out["ma_cross|ibkr"]
    assert rec["replaced"] is False and rec["rate"] == 0.5
    assert "paper CI" in rec["basis"] and "live CI" in rec["basis"]
    assert rec["paper_n"] == 2 and rec["live_n"] == 1
    rate, ruling, replaced = xw.rate_for({"exchange_rates": out},
                                         family="ma_cross", venue="ibkr")
    assert (rate, replaced) == (0.5, False) and "T-R8" in ruling


def test_ledger_gate_refuses_a_blank_ruling_and_records_it_instead_of_raising():
    led = RunningScoreLedger()
    out = xw.ledger_update(led, strategy_id="A", creation_score=0.9,
                           judged_on="2026-06-01", new_score=0.7,
                           effective_at="2026-09-18",
                           trade_evidence_ref="row", exchange_rate_ruling="")
    assert out["initialised"] is True and out["updated"] is False
    assert "refused" in out["update_note"]
    out = xw.ledger_update(led, strategy_id="B", creation_score=None,
                           judged_on=None, new_score=0.7,
                           effective_at="2026-09-18", trade_evidence_ref="row",
                           exchange_rate_ruling="T-R8 ...")
    assert out["initialised"] is False and "no creation score" in out["note"]


# ---------------------------------------------------------------- composition

def test_composition_wire_names_the_gap_rather_than_testing_a_series_against_itself():
    single = cw.composition_for(strategy_id="A", n_legs=1,
                                singles_paper_returns=[0.1] * 40,
                                m_paper_returns=None, distinct_periods=70,
                                on="2026-10-01", previous_on="2026-09-30")
    assert "single-leg" in single["not_applicable"]
    multi = cw.composition_for(strategy_id="M", n_legs=3,
                               singles_paper_returns=[0.1] * 40,
                               m_paper_returns=None, distinct_periods=70,
                               on="2026-10-01", previous_on="2026-09-30")
    assert "GAP" in multi["not_applicable"]
    rec = cw.composition_for(strategy_id="M", n_legs=3,
                             singles_paper_returns=[0.1] * 40,
                             m_paper_returns=[0.2] * 40, distinct_periods=70,
                             on="2026-09-18", previous_on="2026-09-17")
    assert rec["decided"] is False and "not at a phase boundary" in rec["basis"]
    assert cw.seed_for("M", "2026-09-18") == cw.seed_for("M", "2026-09-18")
    assert cw.seed_for("M", "2026-09-18") != cw.seed_for("M", "2026-09-19")


# ------------------------------------------------------------------ the wires

def test_the_standing_tester_loop_reaches_every_tester_edge():
    audit = _script("mc_learning_wire_audit.py")
    closure = audit.reach()
    for (eid, loop, _a, _r, _w, mod, sym, _s) in audit.EDGES:
        if loop != "tester":
            continue
        assert audit.defines(mod, sym), eid
        assert mod in closure and audit.called_in_closure(sym, closure, mod), \
            f"{eid}: {mod}.{sym} is not reached by a standing loop"


def test_loop_tester_imports_os_and_carries_the_learning_step():
    src = (REPO / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import)
                for a in n.names}
    assert "os" in imported, "receipt_events.run(os.path...) raised NameError every cycle"
    assert "forward_learning" in src and '"forward_learning": learning' in src


def test_no_empty_box_at_the_new_tester_call_sites():
    audit = _script("mc_learning_wire_audit.py")
    files = [REPO / "scripts" / n for n in
             ("loop_tester.py", "t1_paper_run.py", "t2_live_run.py")]
    assert audit.stub_calls(files) == []


def test_the_daemons_launch_on_the_launch_date_not_a_literal():
    """Found 2026-09-18: the launcher carried literal --run-on dates, so
    every restarted tester/fabric ran its first cycle two weeks in the
    past (the first learning row on the record said cycle_on 2026-09-03)."""
    dm = _script("daemon_manager.py")
    for name, (argv, _log) in dm.LOOPS.items():
        # 2026-09-19 (charter C1): the executor loop takes NO date — it reads
        # its clock once per poll at the edge (a launch date on a loop that
        # runs for days would recreate exactly the defect this pins). The
        # property is: every loop that takes a date takes LAUNCH_DATE, and
        # no launcher carries a literal date. Edited by function identity.
        if "--run-on" in argv:
            assert dm.LAUNCH_DATE in argv, name
        assert not any(len(a) == 10 and a[4] == "-" and a[7] == "-" and a[:4].isdigit()
                       for a in argv), f"{name}: a literal date in the launcher"
    assert "--run-on" not in dm.LOOPS["executor"][0]
    argv = dm.launch_argv(dm.LOOPS["tester"][0], "2026-09-18")
    assert argv[argv.index("--run-on") + 1] == "2026-09-18"

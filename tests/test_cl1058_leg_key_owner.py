"""F16 / CL-1058: a multi-leg strategy's legs are keyed `sid::inst`
(`asset_access.leg_key`), and every forward reader must find them.

Plants are RED on the readers as they stood (each read `sid|` only); twins
are the same path on a single-leg bare key and stay GREEN either way."""
import ast
import pathlib

from adaptive_apex.testing import leg_keys
from adaptive_apex.testing.asset_access import leg_key
from adaptive_apex.testing.forward_exposure import bar_path, leg_bar_points
from adaptive_apex.testing.forward_intake import derive_intake_rows
from adaptive_apex.testing.g3_resolution import paper_daily_returns
from adaptive_apex.testing.paper_rate import fill_instrument
from adaptive_apex.testing.t1_paper import running_score_record
from adaptive_apex.testing.window_restart import apply as restart_apply

ROOT = pathlib.Path(__file__).resolve().parents[1]
LEGS = ("AMD.US", "COST.US", "LIN.US")


def _d(i):
    return f"2026-10-{1 + i:02d}"


def _multi(n=25, sid="S"):
    rows = []
    for i in range(n):
        for j, inst in enumerate(LEGS):
            rows.append({"strategy_id": leg_key(sid, inst, LEGS),
                         "last_date": _d(i),
                         "equity": 1.0 + 0.003 * i * (j + 1) + 0.002 * (i % 3)})
    return rows


def _single(n=25, sid="S"):
    return [{"strategy_id": leg_key(sid, "AMD.US", ("AMD.US",)),
             "last_date": _d(i), "equity": 1.0 + 0.003 * i + 0.002 * (i % 3)}
            for i in range(n)]


# ---------------------------------------------------------------- the grammar

def test_the_writer_and_the_reader_are_one_grammar():
    k = leg_key("S", "AMD.US", LEGS)
    assert k == "S::AMD.US"
    assert leg_keys.belongs(k, "S") and leg_keys.instrument_of(k) == "AMD.US"
    assert leg_key("S", "AMD.US", ("AMD.US",)) == "S"
    assert leg_keys.instrument_of("S") is None


def test_the_separator_guards_the_prefix():
    assert not leg_keys.belongs("S-10::X", "S-1")
    assert leg_keys.owner_of("S-10::X", ["S-1", "S-10"]) == "S-10"
    assert leg_keys.owner_of("S-100", ["S-1", "S-10"]) is None


# ------------------------------------------------------- P1: the bar path

def test_p1_plant_a_multi_leg_strategy_s_legs_reach_its_bar_path():
    rows = _multi()
    assert set(leg_bar_points(rows, "S")) == {f"S::{i}" for i in LEGS}
    assert len(bar_path(rows, "S")) == 25
    assert len(paper_daily_returns(rows, "S")) == 24


def test_p1_plant_r_cl_26_aggregate_score_is_scored_not_refused():
    rec = running_score_record(_multi(), "S")
    assert rec["n_points"] == 25 and rec["score"] is not None


def test_p1_twin_a_single_leg_bare_key_scores_as_before():
    rec = running_score_record(_single(), "S")
    assert rec["n_points"] == 25 and rec["score"] is not None


# --------------------------------------------- P2: a restart reaches the legs

def test_p2_plant_a_window_restart_reaches_every_leg():
    kept = restart_apply(_multi(5), {"S": _d(3)})
    assert {r["last_date"] for r in kept} == {_d(3), _d(4)}
    assert len(kept) == 2 * len(LEGS)


def test_p2_twin_a_restart_on_a_single_leg_strategy():
    kept = restart_apply(_single(5), {"S": _d(3)})
    assert [r["last_date"] for r in kept] == [_d(3), _d(4)]


# ------------------------------------------- P3: a leg's instrument from its key

def test_p3_plant_a_leg_key_names_its_instrument():
    assert fill_instrument({"strategy_id": "S::COST.US"}) == "COST.US"


def test_p3_twin_a_bare_key_falls_back_and_cost_wins():
    assert fill_instrument({"strategy_id": "S"}, "AMD.US") == "AMD.US"
    assert fill_instrument({"strategy_id": "S::X", "cost": {"instrument": "Y"}}) == "Y"


# ------------------------------- P4: the intake drawdown is the strategy's path

def _period(sid, end):
    return {"shape": "period", "strategy_id": sid, "period_end": end,
            "running_score": 0.5}


N_PERIODS = 12


def _intake(state, sid="S"):
    periods = [_period(sid, _d(i)) for i in range(N_PERIODS)]
    for i, p in enumerate(periods):
        p["running_score"] = 1.0 - 0.05 * i
    rows, report = derive_intake_rows(period_rows=periods, trade_rows=[],
                                      state_rows=state, existing_ids=set())
    assert len(rows) == 1, report
    return rows, report


def test_p4_plant_a_multi_leg_drawdown_is_read_from_the_combined_path():
    state = []
    for i in range(N_PERIODS):
        # two legs that move opposite ways: the 1/N path is flat, so its
        # drawdown is 0; an interleave of the raw leg equities is not.
        state.append({"strategy_id": "S::A", "last_date": _d(i), "equity": 1.0 + 0.05 * i})
        state.append({"strategy_id": "S::B", "last_date": _d(i), "equity": 1.0 - 0.05 * i})
    rows, _ = _intake(state)
    assert rows[0]["observed_drawdown"] is not None
    assert abs(rows[0]["observed_drawdown"]) < 1e-12


def test_p4_twin_single_leg_drawdown_reads_its_rows():
    eq = [1.0, 1.2, 0.9, 1.0, 1.1, 1.0, 1.05, 1.1, 1.1, 1.1, 1.1, 1.1]
    state = [{"strategy_id": "S", "last_date": _d(i), "equity": e}
             for i, e in enumerate(eq)]
    rows, _ = _intake(state)
    assert abs(rows[0]["observed_drawdown"] - 0.25) < 1e-9


# ------------------------------- P5: a changed leg restarts its strategy

def test_p5_plant_a_changed_leg_restarts_its_strategy_not_the_leg_key():
    from adaptive_apex.testing.window_restart import strategies_to_restart
    diff = {"S::AMD.US": {"status": "CHANGED", "bars_differing": 2},
            "S::COST.US": {"status": "UNCHANGED", "bars_differing": 0}}
    out = strategies_to_restart(diff)
    assert set(out) == {"S"} and out["S"]["leg"] == "S::AMD.US"


def test_p5_twin_a_bare_key_restarts_itself():
    from adaptive_apex.testing.window_restart import strategies_to_restart
    out = strategies_to_restart({"S": {"status": "CHANGED", "bars_differing": 1}})
    assert set(out) == {"S"}


# ------------------------------------------- the census: one owner of the rule

READERS = ("forward_exposure.py", "window_restart.py", "forward_intake.py",
           "paper_rate.py")


def test_no_forward_reader_hand_rolls_a_leg_separator():
    """A reader that builds its own `sid + "|"` / `sid + "::"` prefix is
    how CL-1058 happened; every reader asks `leg_keys`."""
    bad = []
    for name in READERS:
        src = (ROOT / "adaptive_apex" / "testing" / name).read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)
                    and isinstance(node.right, ast.Constant)
                    and node.right.value in ("|", "::")):
                bad.append(f"{name}:{node.lineno}")
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "split" and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value in ("|", "::")):
                bad.append(f"{name}:{node.lineno}")
    assert not bad, bad

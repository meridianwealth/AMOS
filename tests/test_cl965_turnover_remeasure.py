"""F260 / CL-955, CL-965: the families' turnover table, re-measured and labelled (R-CL955-1 RULED by Hussain,
ledger addendum 1609, "yes").

The defect (vault CL-965; research/R-CL955-turnover-table-four-steps.md F2, F4, E1): six `TURNOVER` entries
were addendum 99's Phase-1 RUN STARTS on the ETF basket, not the position FLIPS the table's comment claimed,
so F254's flips-to-trips halving converted them a second time, and halving them was shown NOT conservative
beyond two baskets (E1: 12-16% of cached series, up to 6.4x). The only label was a comment no converter read.

The ruling: re-measure the six in flips per bar on their own basket; each entry labelled with unit, basket,
bar size, date and script; a sealed trace test; no schedule.

Plants are RED on the pre-build head (8228fd62 / dd7350f1); twins are GREEN before and after. Everything
here is sealed: the six are reproduced from the frozen ETF prices tracked in git, never the live cache.
"""
from __future__ import annotations

import ast
import importlib
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
RUN_START_SIX = ("breakout", "ma_cross", "rsi_reversion", "seasonality", "stretch_reversion", "ts_momentum")
#: R-CL955 step 1, F2's table (artifacts/cl955_turnover/step1_run1.json `phase1_leg`): the run-start figures
#: the six carried, and the flips the same positions make on the same basket.
OLD_RUN_STARTS = {"breakout": 0.0271, "ma_cross": 0.0221, "rsi_reversion": 0.0125, "seasonality": 0.0483,
                  "stretch_reversion": 0.0207, "ts_momentum": 0.0176}


def _lb():
    import scripts.loop_background as lb
    return lb


def _literal(path: str, name: str):
    """A module-level literal read by AST, so a dormant script is never imported (no import side effects)."""
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found in {path}")


def _setdefaults(path: str, target: str) -> dict:
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    out = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "setdefault"
                and ast.unparse(node.func.value) == target):
            out[ast.literal_eval(node.args[0])] = ast.literal_eval(node.args[1])
    return out


# ---- plants (RED on the pre-build head) -----------------------------------------------------------------

def test_red_plant_every_entry_carries_its_basis_as_data():
    """Unit, basket, bar size, date and script, as fields, for every entry (the ruling's labels)."""
    lb = _lb()
    bases = getattr(lb, "TURNOVER_BASIS", None)
    assert bases is not None, "TURNOVER carries no basis a converter can read"
    assert set(bases) == set(lb.TURNOVER)
    for fam, b in bases.items():
        assert b.unit == "flips", fam
        assert b.basket and b.bar_size and b.measured and b.script, fam
        assert len(b.measured) == 10 and b.measured[4] == "-", fam
        assert (REPO / b.script).is_file(), f"{fam}: its script {b.script} is not in the tree"


def test_red_plant_the_six_are_flips_on_their_own_basket_reproduced_sealed():
    """The six reproduce to four decimals as FLIPS per bar on addendum 99's frozen ETF prices, by the
    entry's own script; the run-start figures they replace do not."""
    lb = _lb()
    mt = importlib.import_module("scripts.measure_turnover_table")
    for fam in RUN_START_SIX:
        b = lb.TURNOVER_BASIS[fam]
        assert b.source == "frozen" and b.basket == ("EFA", "GSG", "IEF", "SPY", "VNQ") and b.bar_size == "1d"
        assert b.script == mt.THIS and mt.runnable(b) is None
        m = mt.measure(fam, b, None)
        assert m["bars"] == 5 * 4800, fam          # addendum 99: 4,800 bars per asset after warm-up
        assert round(m["value"], 4) == lb.TURNOVER[fam], (fam, m["value"])
        assert lb.TURNOVER[fam] != OLD_RUN_STARTS[fam]
        assert m["trace"] == lb.TURNOVER_TRACE[fam]


def test_red_plant_the_sealed_trace_holds_for_every_entry():
    """The trace pinned beside each figure is the trace of the code that runs now: a rule, helper or
    candidate edit under an un-re-measured entry fails here (R-CL955 E2's TF)."""
    lb = _lb()
    import scripts.run_specifications as rs
    from adaptive_apex.research.turnover_basis import stale_traces
    traces = getattr(lb, "TURNOVER_TRACE", None)
    assert traces is not None and set(traces) == set(lb.TURNOVER)
    assert stale_traces(lb.TURNOVER, traces, rs.SINGLE, rs.GRIDS) == {}


def test_red_plant_the_dormant_copies_carry_the_remeasured_flips():
    """CL-965's own sites: kk_queue's table and first_pass's figure were halved a second time."""
    lb = _lb()
    kk = _literal("scripts/loop_kk_queue.py", "TURNOVER")
    assert kk and all(kk[f] == lb.TURNOVER[f] != OLD_RUN_STARTS[f] for f in kk), kk
    fp = _literal("scripts/loop_first_pass.py", "TRIPS_PER_BAR")
    assert fp == lb.TURNOVER["ts_momentum"] != OLD_RUN_STARTS["ts_momentum"]
    ou = _setdefaults("scripts/loop_open_universe.py", "kq.TURNOVER")
    assert ou and all(ou[f] == lb.TURNOVER[f] != OLD_RUN_STARTS[f] for f in ou), ou


def test_red_plant_withheld_is_read_from_the_bases_and_now_empty():
    lb = _lb()
    from adaptive_apex.research.turnover_basis import withheld
    assert lb.TURNOVER_UNIT_IN_DISPUTE == withheld(lb.TURNOVER_BASIS) == {}
    assert lb.TURNOVER_MEASURED_ON == {f: b.bar_size for f, b in lb.TURNOVER_BASIS.items()}


def test_red_plant_a_run_start_entry_is_refused_not_halved():
    """CL-965's mechanism: a figure in another unit must never reach the halving."""
    from adaptive_apex.research.data_gate import DataGateMisuse
    from adaptive_apex.research.turnover_basis import TurnoverBasis, trips_prior, withheld
    runs = TurnoverBasis(unit="phase1_run_starts", basket=("SPY",), source="frozen", bar_size="1d",
                         window=None, aggregate="pooled", measured="2026-08-20",
                         script="scripts/phase1_measurements.py")
    with pytest.raises(DataGateMisuse):
        trips_prior("x", {"x": 0.0176}, {"x": runs})
    with pytest.raises(DataGateMisuse):
        trips_prior("x", {"x": 0.0176}, {})
    assert "x" in withheld({"x": runs})
    fl = TurnoverBasis(unit="flips", basket=("SPY",), source="frozen", bar_size="1d", window=None,
                       aggregate="pooled", measured="2026-12-04", script="scripts/measure_turnover_table.py")
    assert trips_prior("x", {"x": 0.05}, {"x": fl}) == 0.025
    assert withheld({"x": fl}) == {}


# ---- the trace's own behaviour, on a planted module (never the shipped one) -----------------------------

RULE_V1 = '''
def _helper(x):
    return x > 3

def rule(s, i, cand, pos):
    return 1 if _helper(i % cand["n"]) else 0
'''


def _load(tmp_path, name, src):
    p = tmp_path / f"{name}.py"
    p.write_text(src, encoding="utf-8")
    sys.path.insert(0, str(tmp_path))
    try:
        sys.modules.pop(name, None)
        return importlib.import_module(name)
    finally:
        sys.path.remove(str(tmp_path))


@pytest.mark.parametrize("mutated, moves", [
    (RULE_V1.replace("x > 3", "x > 4"), True),                     # a helper literal (R-CL955 M2's blind spot)
    (RULE_V1.replace("1 if", "2 if"), True),                       # a rule literal
    (RULE_V1.replace("def rule", "# a note\n\ndef rule"), False),  # formatting only
])
def test_red_plant_the_trace_sees_helpers_and_ignores_formatting(tmp_path, mutated, moves):
    from adaptive_apex.research.turnover_basis import rule_trace
    base = rule_trace(_load(tmp_path, "cl965_plant_a", RULE_V1).rule, {"n": 7})
    after = rule_trace(_load(tmp_path, "cl965_plant_b", mutated).rule, {"n": 7})
    assert (after != base) is moves


def test_red_plant_the_trace_sees_the_candidate(tmp_path):
    from adaptive_apex.research.turnover_basis import rule_trace
    mod = _load(tmp_path, "cl965_plant_c", RULE_V1)
    assert rule_trace(mod.rule, {"n": 7}) != rule_trace(mod.rule, {"n": 8})


def test_red_plant_stale_traces_names_the_moved_entry(tmp_path):
    from adaptive_apex.research.turnover_basis import rule_trace, stale_traces
    a = _load(tmp_path, "cl965_plant_d", RULE_V1)
    b = _load(tmp_path, "cl965_plant_e", RULE_V1.replace("x > 3", "x > 5"))
    pinned = {"f": rule_trace(a.rule, {"n": 7})}
    assert stale_traces({"f": 0.1}, pinned, {"f": a.rule}, {"f": ([], {"n": 7})}) == {}
    why = stale_traces({"f": 0.1}, pinned, {"f": b.rule}, {"f": ([], {"n": 7})})
    assert "re-measure" in why["f"]
    assert stale_traces({"f": 0.1, "g": 0.2}, pinned, {"f": a.rule}, {"f": ([], {"n": 7})})["g"] == \
        "no trace pinned"


# ---- twins (GREEN before and after) ---------------------------------------------------------------------

def test_green_twin_the_one_conversion_halves_a_flips_figure_exactly():
    from adaptive_apex.research.data_gate import completed_trips_prior
    assert completed_trips_prior(0.05) == 0.025


def test_green_twin_the_gate_prior_is_unchanged():
    """The standing loop's one gate figure is the table's minimum, log_corridor, untouched by the six."""
    lb = _lb()
    assert min(lb.TURNOVER, key=lb.TURNOVER.get) == "log_corridor"
    assert lb.GATE_TRIPS_PER_BAR == 0.0024 / 2


def test_green_twin_the_other_entries_keep_their_figures():
    lb = _lb()
    assert lb.TURNOVER["log_corridor"] == 0.0024 and lb.TURNOVER["martingale_dca"] == 0.6464
    assert lb.TURNOVER["intraday_momentum"] == 0.0399 and lb.TURNOVER["abnormal_day_momentum"] == 0.0104
    assert lb.TURNOVER_MEASURED_ON["intraday_momentum"] == "15m"
    assert lb.TURNOVER_MEASURED_ON["abnormal_day_momentum"] == "8h"


# ---- CL-1067 (2026-12-04): the 2026-09-01 entries' own aggregate and series cut ------------------------

SEPT_TEN = ("ma_crossover", "stoch_rsi", "bollinger_squeeze", "macd", "hull_ma", "log_corridor", "vcp",
            "divergence", "dead_cat", "martingale_dca")


def test_red_plant_the_september_entries_are_labelled_mean_through_their_cut():
    """CL-1067: labelled `pooled` over the whole series, dead_cat and martingale_dca read 0.0073 and 0.6272
    against 0.0084 and 0.6464, and were logged as figures that do not reproduce. Measured: they are the MEAN
    of the six names' rates on the series cut at 2026-09-01 (artifacts/cl965_turnover/
    remeasure_2026-12-04_r2.json), so the label must say so."""
    lb = _lb()
    for fam in SEPT_TEN:
        b = lb.TURNOVER_BASIS[fam]
        assert (b.aggregate, b.through, b.measured) == ("mean", "2026-09-01", "2026-09-01"), fam


def test_red_plant_mean_and_cut_are_counted_as_labelled():
    """The two basis fields the label now carries change the count exactly as they say (planted series)."""
    from adaptive_apex.research.turnover_basis import flips_per_bar

    def rule(s, i, cand, pos):
        return 1 if (i // cand["k"]) % 2 else 0
    days = [f"2026-01-{d:02d}" for d in range(1, 31)]
    a = [(d, 1.0) for d in days]                      # 30 bars
    b = [(d, 1.0) for d in days[:10]]                 # 10 bars
    m = flips_per_bar(rule, {"k": 2}, {"a": a, "b": b}, warmup=0, aggregate="mean")
    rates = [v["flips"] / v["bars"] for v in m["per_name"].values()]
    assert m["value"] == sum(rates) / 2 != m["flips"] / m["bars"]
    cut = flips_per_bar(rule, {"k": 2}, {"a": a}, warmup=0, through="2026-01-11")
    assert cut["bars"] == 10


def test_green_twin_pooled_over_the_whole_series_is_unchanged():
    """The label the six ETF entries and rsi2_trend carry counts as it did before CL-1067's fix."""
    from adaptive_apex.research.turnover_basis import flips_per_bar
    s = [(f"2026-01-{d:02d}", 1.0) for d in range(1, 11)]
    m = flips_per_bar(lambda v, i, c, p: i % 2, {}, {"x": s, "y": s[:4]}, warmup=0)
    assert (m["flips"], m["bars"], m["value"]) == (9 + 3, 14, 12 / 14)

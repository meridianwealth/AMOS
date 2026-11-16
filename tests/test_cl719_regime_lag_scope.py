"""CL-719 (F01, the CL-03 re-open with CL-715 folded in), ruled option (A) by Hussain, ledger 37c72257.

THE GAP. Gate 1's regime_lag door judged every strategy on the class dial's median lag, which is 0.0 on
every class (CL-03), measured over the holdout (CL-715). The stale-share shadow ruled in its place never
rejects (0 of 798). The research (research/R-CL719-regime-lag-door.md) found no series-only statistic
that gates label lateness to R-I50's bar, and found that no judged strategy consumes a regime label.

THE RULING. Scope the door to strategies that consume a regime label. Everywhere else it is recorded
VACUOUS with its reason, as the hold route already records it. The class dial is retired with the median
door, and the stale share stays a shadow on the cell's own dev window.

Plants are RED on HEAD; each twin is GREEN before and after. No live store is read.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import robustness_gate as rg  # noqa: E402

LOOP = REPO / "scripts" / "loop_background.py"
HOLD = REPO / "adaptive_apex" / "research" / "hold_route.py"


def _kw(**over):
    kw = dict(observations=500, min_track_record=100.0, plateau_passed=True,
              median_lag_bars=5.0, median_hold_bars=3.0,
              resampled_p95_drawdown=0.1, drawdown_limit=0.2,
              cost_sr_per_year=0.1, family_cost_ceiling=0.5,
              kc1_pass=True, kc1_ratio=1.0, kc2_pass=True, kc2_ratio=1.0, kc3_pass=True)
    kw.update(over)
    return kw


def _lag(verdict):
    return next(d for d in verdict.doors if d.name == "regime_lag")


def _func(path: Path, name: str) -> ast.FunctionDef:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)


def _calls(fn: ast.AST, name: str):
    return [c for c in ast.walk(fn) if isinstance(c, ast.Call)
            and (getattr(c.func, "id", None) == name or getattr(c.func, "attr", None) == name)]


# ------------------------------------------------------------------ the gate --

def test_plant_a_strategy_consuming_no_regime_label_records_the_door_vacuous():
    """RED on HEAD: assemble() takes no regime_consumer, so a strategy that
    reads no label was judged on a lag it cannot suffer."""
    v = rg.assemble(**_kw(regime_consumer=None, median_lag_bars=None,
                          lag_reason="vacuous: no regime label is consumed"))
    d = _lag(v)
    assert d.state is rg.DoorState.PASSED
    assert d.value is None and d.threshold is None
    assert d.branch == rg.NO_REGIME_CONSUMER
    assert "no regime label is consumed" in d.reason


def test_plant_a_vacuous_door_needs_its_reason():
    """A vacuous door with no stated reason is the silence the gate forbids."""
    import pytest
    with pytest.raises(ValueError):
        rg.assemble(**_kw(regime_consumer=None, lag_reason=""))


def test_twin_a_caller_that_states_no_consumer_keeps_the_doors_old_comparison():
    """Every caller that does not state the argument (the calibration and
    measurement scripts) reads exactly as before: median lag against hold."""
    d = _lag(rg.assemble(**_kw()))
    assert d.state is rg.DoorState.FAILED and d.value == 5.0 and d.threshold == 3.0
    assert d.branch == "median_lag"


def test_twin_a_named_consumer_is_judged_on_its_lag_and_can_fail():
    d = _lag(rg.assemble(**_kw(regime_consumer="nested regime test challenger")))
    assert d.state is rg.DoorState.FAILED and d.value == 5.0
    assert "nested regime test challenger" in d.reason
    d2 = _lag(rg.assemble(**_kw(regime_consumer="x", median_lag_bars=1.0)))
    assert d2.state is rg.DoorState.PASSED


def test_twin_the_door_list_is_unchanged():
    v = rg.assemble(**_kw(regime_consumer=None, lag_reason="r"))
    assert tuple(d.name for d in v.doors) == rg.GATE_ONE_DOORS


# ------------------------------------------------------------------ the judge --

def test_plant_the_judge_states_no_regime_consumer_and_names_the_pilot():
    """RED on HEAD: judge_survivor passed the class dial as the lag."""
    fn = _func(LOOP, "judge_survivor")
    call = next(c for c in _calls(fn, "assemble")
                if any(k.arg == "median_hold_bars" for k in c.keywords))
    kws = {k.arg: k.value for k in call.keywords}
    assert "regime_consumer" in kws
    assert isinstance(kws["regime_consumer"], ast.Constant) and kws["regime_consumer"].value is None
    src = LOOP.read_text(encoding="utf-8")
    import re
    m = re.search(r"^REGIME_LAG_SCOPE_REASON = \($(.*?)^\)", src, re.S | re.M)
    assert m, "the judge's vacuous reason is a named module constant"
    text = m.group(1)
    assert "pilot_test" in text and "CL-719" in text


def test_plant_the_judge_no_longer_measures_or_reads_the_class_dial():
    """RED on HEAD: the class dial (CL-715: measured over the holdout) fed the door."""
    fn = _func(LOOP, "judge_survivor")
    assert not _calls(fn, "class_dial") and not _calls(fn, "_class_dial_measure")


def test_twin_the_stale_share_shadow_stays_on_the_cells_own_dev_window():
    fn = _func(LOOP, "judge_survivor")
    calls = _calls(fn, "stale_share_shadow_for")
    assert len(calls) == 1
    window = calls[0].args[2]
    assert isinstance(window, ast.Subscript) and ast.unparse(window) == "series[:dev_end_i]"


def test_plant_the_hold_route_states_no_regime_consumer():
    """RED on HEAD: the hold route faked a pass with median_lag_bars=0.0."""
    fn = _func(HOLD, "judge_hold") if "def judge_hold" in HOLD.read_text(encoding="utf-8") else None
    tree = ast.parse(HOLD.read_text(encoding="utf-8"))
    calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call)
             and getattr(c.func, "id", None) == "assemble"]
    assert calls, fn
    kws = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kws.get("regime_consumer"), ast.Constant) and kws["regime_consumer"].value is None
    assert isinstance(kws.get("median_lag_bars"), ast.Constant) and kws["median_lag_bars"].value is None

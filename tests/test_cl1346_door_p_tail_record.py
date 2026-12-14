"""F340 / CL-1346 (R-CL1346-1, E3, PROVISIONAL): the weekly BHY keeps door_p and
each week's record carries door_p's MEASURED over-rejection at that week's own
rank-1 bar, so the effective FDR is read beside q.

Plants first: each `test_plant_*` is RED on 0d140b5d (no week record or batch
block carries any tail reading there; door_p's tail error, 27.7 times at 2e-5 on
daily cells, `research/cl1346_runs/mc_r_cl1346_1_run.txt`, was read nowhere).
The twins are green on 0d140b5d and stay green: the decision is untouched."""

from __future__ import annotations

import pathlib
import re

import pytest

from adaptive_apex.research import batch_control as bc
from adaptive_apex.research import look_ledger as ll

REPO = pathlib.Path(__file__).resolve().parents[1]
RUN = REPO / "research" / "cl1346_runs" / "mc_r_cl1346_1_run.txt"
MON = "2026-11-09"     # ISO week 2026-W46
NEXT = "2026-11-16"    # 2026-W47


def _row(i, p, interval="1d", final=True):
    return {"batch_id": f"BG-S-{i:05d}", "strategy_id": f"S-{i:05d}",
            "instrument": f"I{i}", "family": "trend", "interval": interval,
            "run_on": MON, "door_p": p, "final_pass": final}


def _week(n_daily, n_intra=0, real=(0.5,)):
    # a week closes only when it holds a pending row: one daily pending look
    pend = [_row(90000 + i, p) for i, p in enumerate(real)]
    fails = ([_row(i, 0.5, final=False) for i in range(n_daily)]
             + [_row(50000 + i, 0.5, "4h", final=False) for i in range(n_intra)])
    return bc.close_due(run_on=NEXT, pending=pend, passes=[], failures=fails,
                        controls=[]).closes[0]


def _tail(wc):
    rec = wc.record(closed_on=NEXT)
    assert "door_p_tail" in rec, "the week record carries no tail reading"
    return rec["door_p_tail"]


# ------------------------------------------------------------------ plants
def test_plant_a_daily_week_records_the_measured_error_at_its_rank1_bar():
    """m 300: rank-1 bar 0.05 / (300 c(300)) = 2.65e-5, inside the measured
    range, where daily door_p was measured at about 27 times nominal. A week
    record that reads q 0.05 alone hides an effective level near 1."""
    wc = _week(299, real=[1e-9])
    t = _tail(wc)
    assert t["bar"] == pytest.approx(ll.bhy_power_floor(300))
    d = t["groups"]["daily"]
    assert d["looks"] == 300 and d["measured"] is True
    assert 20.0 < d["ratio"] < 27.73 + 1e-9
    assert d["upper"] > d["ratio"]
    assert t["effective_q"] == pytest.approx(0.05 * d["ratio"])
    assert t["effective_q"] > wc.control.q


def test_plant_a_bar_below_the_measured_range_is_unmeasured_never_a_bound():
    """m 3000: bar about 2.0e-6, below 2e-5, the smallest alpha the gate
    measured. R4 (c): an unmeasured region places no bound on the error."""
    t = _tail(_week(3000))
    d = t["groups"]["daily"]
    assert d["measured"] is False
    assert d["ratio"] is None and d["upper"] is None
    assert d["nearest_alpha"] == 2e-5 and d["nearest_ratio"] == pytest.approx(27.73)
    assert t["effective_q"] is None
    assert "unmeasured" in t["reading"].lower()


def test_plant_a_mixed_week_weights_each_frequency_by_its_looks():
    """Intraday door_p was measured smaller (5.5 at 2e-5); the effective level
    of a mixed week is the look-weighted mean of the two groups' errors."""
    t = _tail(_week(149, 150))
    d, i = t["groups"]["daily"], t["groups"]["intraday"]
    assert i["looks"] == 150 and d["looks"] == 150
    assert i["ratio"] < d["ratio"]
    assert t["factor"] == pytest.approx((d["ratio"] + i["ratio"]) / 2)
    assert t["factor_upper"] == pytest.approx(max(d["upper"], i["upper"]))


def test_plant_a_promoted_row_carries_the_error_at_its_own_p():
    wc = _week(298, real=[1e-9, 3e-5])      # rank-2 bar 5.3e-5 admits 3e-5
    assert [r["batch_id"] for r in wc.promoted] == ["BG-S-90000", "BG-S-90001"]
    blk = wc.promoted[1]["batch_control"]
    assert blk["decision"] == "PROMOTED"
    own = blk["door_p_tail"]
    assert own["group"] == "daily" and own["alpha"] == pytest.approx(3e-5)
    assert own["measured"] is True and own["ratio"] > 15
    assert blk["door_p_tail"]["ruling"] == "R-CL1346-1"


def test_plant_the_calibration_is_the_gate_run_of_record():
    """Every figure in the table is the larger of the two seeds' readings for
    door_p (A) in the kept run: the table cannot drift from its evidence."""
    txt = RUN.read_text(encoding="utf-8")
    seen = {}
    grp = None
    for ln in txt.splitlines():
        m = re.match(r"-- (daily|intraday):", ln)
        if m:
            grp = m.group(1)
        if grp and ln.strip().startswith("A "):
            for a, r, u in re.findall(r"([0-9.e-]+):\s+([0-9.]+) \(cb97.5\s+([0-9.]+)\)", ln):
                k = (grp, float(a))
                pr, pu = seen.get(k, (0.0, 0.0))
                seen[k] = (max(pr, float(r)), max(pu, float(u)))
    assert len(seen) == 8
    assert bc.TAIL_CALIBRATION_RUN == "research/cl1346_runs/mc_r_cl1346_1_run.txt"
    table = {(g, a): (r, u) for g, rows in bc.TAIL_CALIBRATION.items()
             for a, r, u in rows}
    assert table == seen


# ------------------------------------------------------------------ twins
def test_twin_the_decision_is_bhy_on_door_p_unchanged():
    """Green on 0d140b5d and after: E3 records; it never moves a decision."""
    pend = [_row(90000 + i, p) for i, p in enumerate([1e-9, 3e-5, 1e-3, 0.02])]
    fails = [_row(i, 0.5, final=False) for i in range(296)]
    wc = bc.close_due(run_on=NEXT, pending=pend, passes=[], failures=fails,
                      controls=[]).closes[0]
    looks = [ll.Look(r["batch_id"], r["door_p"]) for r in pend + fails]
    want = set(ll.phase_end_control(looks, phase="x").discoveries)
    assert {r["batch_id"] for r in wc.promoted} == want
    assert {r["batch_id"] for r in wc.refused} == {r["batch_id"] for r in pend} - want
    assert wc.control.q == 0.05


def test_twin_door_p_itself_is_kept():
    """E3 keeps door_p: the same 1 - PSR(SR, 0) as before."""
    from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe
    p = bc.door_p(sharpe=0.05, observations=2000, skewness=0.0, kurtosis=3.0)
    psr = probabilistic_sharpe(sharpe=0.05, threshold=0.0, observations=2000,
                               skewness=0.0, kurtosis=3.0)
    assert p == pytest.approx(1.0 - psr)


def test_the_loop_persists_the_week_record_and_the_promoted_rows_whole():
    """Walked on the AST of scripts/loop_background.py: the loop writes
    `_wc.record(closed_on=...)` through json.dumps into the BATCH_CONTROL append,
    and each promoted row whole, so `door_p_tail` reaches both stores with no edit
    to the loop. The record must also survive json as written."""
    import ast
    import json
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    writes_record = False
    for node in ast.walk(tree):
        if not isinstance(node, ast.With):
            continue
        ctx = node.items[0].context_expr
        if not (isinstance(ctx, ast.Call) and getattr(ctx.func, "id", "") == "open_append"
                and ctx.args and getattr(ctx.args[0], "id", "") == "BATCH_CONTROL"):
            continue
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "record"
                    and any(k.arg == "closed_on" for k in sub.keywords)):
                writes_record = True
    assert writes_record, "the loop no longer writes WeekClose.record to BATCH_CONTROL"
    wc = _week(298, real=[1e-9, 3e-5])
    back = json.loads(json.dumps(wc.record(closed_on=NEXT)))
    assert back["door_p_tail"]["groups"]["daily"]["measured"] is True
    assert json.loads(json.dumps(wc.promoted[1]))["batch_control"]["door_p_tail"]["ratio"] > 15

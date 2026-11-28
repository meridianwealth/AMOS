"""F168 / CL-683 (R-CL683-1): what is blocking trading, and the order hands go in.

Plants (each RED on the parent commit 9074a89b, where `trading_constraint` does not
exist and `pick_next` takes no `trading`, and each naming the trap it guards):
  * the constraint is the EARLIEST stage at zero, not the lowest count or the last
    stage;
  * "falling" is across FOUR weeks, so ordinary week-on-week variation never names
    a constraint (the timing-trade series 4, 3, 2, 2, 2, 6);
  * the first row written for a week stands, so a re-measure cannot rewrite it;
  * the class is DERIVED from owner paths: a cluster's own gate and tests do not
    vote, and a tie is estate;
  * constraint clusters are handed before a tier-1 estate cluster;
  * under the floor a pipeline cluster goes before an estate one; met, it does not;
  * the floor is a priority, never a block;
  * a creation zero reads "edge not yet found", never "no edge".
The twin: no weekly record, and `pick_next` hands exactly what it handed before.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

from adaptive_apex.governance import dispatcher as D
from adaptive_apex.governance import trading_constraint as TC

REPO = Path(__file__).resolve().parents[1]
MONDAY = "2026-11-16"


def _row(week, *, c=1, legs=10, trades=5, early=1, early_hold=0, g62=0, recorded_on=None):
    return {"week": week, "end": "", "recorded_on": recorded_on or "2026-11-16",
            "created_timing": c, "timing_legs": legs, "trades_timing": trades,
            "early_lower95_positive": early, "early_lower95_positive_hold": early_hold, "g62_met": g62}


def _weeks(series, **fixed):
    return [_row(f"2026-W{40 + i:02d}", **{**fixed, **v}) for i, v in enumerate(series)]


# ---------------------------------------------------------------- the constraint

def test_plant_the_constraint_is_the_earliest_stage_at_zero():
    """Creation zero AND G6-2 zero: the constraint is creation (stage 1), not the
    lowest count or the last stage at zero."""
    con = TC.constraint(_weeks([{"c": 0, "g62": 0}]))
    assert con.stage == 1 and con.name == "creation"


def test_plant_ordinary_variation_is_not_falling():
    """The timing-trade series 4, 3, 2, 2, 2, 6 that a week-on-week reading would
    flag twice names no constraint at stage 3 at any point (stage 5 is set nonzero
    so only stage 3 is under test)."""
    series = [4, 3, 2, 2, 2, 6]
    for n in range(1, len(series) + 1):
        con = TC.constraint(_weeks([{"trades": t, "g62": 1} for t in series[:n]]))
        assert con is None, (series[:n], con)


def test_falling_across_four_weeks_names_the_stage():
    con = TC.constraint(_weeks([{"trades": t, "g62": 1} for t in (9, 7, 5, 3)]))
    assert con.stage == 3 and "falling across 4 weeks (9, 7, 5, 3)" in con.why


def test_falling_needs_four_records_and_strict_falls():
    assert not TC.falling([3, 2, 1])
    assert not TC.falling([4, 3, 3, 2])
    assert TC.falling([4, 3, 2, 1])


def test_plant_a_creation_zero_never_reads_no_edge():
    con = TC.constraint(_weeks([{"c": 0}]))
    assert "edge not yet found where or when the search looked" in con.why
    assert "no edge" not in con.why.lower()


def test_stage_4_reads_timing_legs_only():
    """Holds apart: one early read that is a HOLD leg leaves the timing count at 0."""
    con = TC.constraint(_weeks([{"early": 1, "early_hold": 1, "g62": 1}]))
    assert con.stage == 4


def test_no_record_no_constraint():
    assert TC.constraint([]) is None


# ---------------------------------------------------------------- the record

def test_plant_the_first_row_for_a_week_stands(tmp_path):
    p = TC.record_path(tmp_path)
    os.makedirs(os.path.dirname(p))
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(_row("2026-W46", c=0)) + "\n")
        fh.write(json.dumps(_row("2026-W46", c=5)) + "\n")       # a later re-measure
        fh.write("{torn\n")
        fh.write(json.dumps(_row("2026-W45", c=2)) + "\n")
    rec = TC.read_record(tmp_path)
    assert [r["week"] for r in rec] == ["2026-W45", "2026-W46"]
    assert rec[-1]["created_timing"] == 0


def test_record_week_writes_once_on_a_monday(tmp_path, monkeypatch):
    from adaptive_apex.reporting import trading_headline as TH
    calls = []

    def fake(root, *, day):
        calls.append(day)
        return TH.Headline(week="2026-W46", start="2026-11-09", end="2026-11-15", created_timing=0,
                           created_hold=1, timing_legs=14, timing_legs_traded=5, trades_timing=6,
                           trades_hold=0, legs=49, past_floor=13, early_lower95_positive=1,
                           early_lower95_positive_hold=0, g62_met=0, floor_bars=30, g62_window_bars=1260)
    monkeypatch.setattr(TH, "measure", fake)
    assert TC.record_week(tmp_path, day="2026-11-17") is None           # a Tuesday
    row = TC.record_week(tmp_path, day=MONDAY)
    assert row["week"] == "2026-W46" and row["recorded_on"] == MONDAY
    assert TC.record_week(tmp_path, day=MONDAY) is None                 # already recorded
    assert calls == [MONDAY]
    assert len(TC.read_record(tmp_path)) == 1


# ---------------------------------------------------------------- the class

def test_plant_a_clusters_own_gate_and_tests_do_not_vote():
    c = TC.pipeline_class(["adaptive_apex/research/regime_proposals.py", "scripts/mc_f59_regime_proposals.py",
                           "tests/test_x.py", "config/theme_variants.yaml"])
    assert c.pipeline and c.stages == {1}


def test_a_tie_is_estate():
    c = TC.pipeline_class(["adaptive_apex/research/trial_registry.py", "adaptive_apex/reporting/scorecard_writer.py"])
    assert not c.pipeline and c.stages == frozenset()


def test_a_named_file_overrides_its_folder():
    assert TC.stages_of("adaptive_apex/testing/forward_judge.py") == (4, 5)
    assert TC.stages_of("adaptive_apex/testing/asset_access.py") == (2,)
    assert TC.stages_of("adaptive_apex/runtime/durable_replace.py") == ()
    assert TC.stages_of("adaptive_apex/governance/dispatcher.py::read_world") == ()
    assert TC.stages_of("MILESTONE_LEDGER.md") is None


# ---------------------------------------------------------------- the order

FILES = {
    "EST": ["adaptive_apex/governance/x.py"],
    "CRE": ["adaptive_apex/research/y.py"],
    "EXE": ["adaptive_apex/execution/z.py"],
}


def _batch(keys):
    return D.Batch("B-T", "2026-11-16", tuple(keys), "yes", "amos-assistant")


def _pick(order, *, ready=("EST", "CRE", "EXE"), tiers=None, blocked=None):
    keys = list(FILES)
    return D.pick_next(_batch(keys), [list(k for k in keys if k in ready)], blocked=blocked or {},
                       finished=set(), held={}, known=set(keys), tiers=tiers or {"EST": 1, "CRE": 3, "EXE": 3},
                       trading=order)


def _hands(pipe, est, on="2026-11-16"):
    return ([{"event": "handed", "cluster": "CRE", "on": on}] * pipe
            + [{"event": "handed", "cluster": "EST", "on": on}] * est)


def test_twin_no_weekly_record_leaves_the_present_order():
    assert TC.order_for([], FILES, _hands(0, 9)) is None
    assert _pick(None).cluster == "EST"            # tier 1 first, as before CL-683


def test_plant_a_constraint_cluster_goes_before_a_tier_1_estate_cluster():
    order = TC.order_for(_weeks([{"trades": 0, "g62": 1}]), FILES, _hands(9, 1))    # floor met
    assert order.constraint.stage == 3 and order.constraint_clusters == {"EXE"}
    p = _pick(order)
    assert p.cluster == "EXE" and "CONSTRAINT" in p.why


def test_plant_under_the_floor_a_pipeline_cluster_goes_before_estate():
    order = TC.order_for(_weeks([{"g62": 1}]), FILES, _hands(1, 9))
    assert order.constraint is None and order.under_floor
    p = _pick(order)
    assert p.cluster in ("CRE", "EXE") and "floor" in p.why


def test_floor_met_the_present_order_stands():
    order = TC.order_for(_weeks([{"g62": 1}]), FILES, _hands(7, 3))
    assert not order.under_floor and _pick(order).cluster == "EST"


def test_plant_the_floor_is_a_priority_not_a_block():
    order = TC.order_for(_weeks([{"c": 0}]), FILES, _hands(0, 9))
    assert _pick(order, ready=("EST",)).cluster == "EST"


def test_hands_before_the_first_record_are_not_counted():
    order = TC.order_for(_weeks([{"g62": 1}], recorded_on="2026-11-23"), FILES,
                         _hands(0, 9, on="2026-11-16") + _hands(3, 1, on="2026-11-23"))
    assert order.share == (3, 4) and not order.under_floor


def test_research_only_hands_follow_the_same_order():
    order = TC.order_for(_weeks([{"c": 0}]), FILES, _hands(9, 1))
    p = _pick(order, ready=(), blocked={"EST": ["CL-1"], "CRE": ["CL-2"], "EXE": ["CL-3"]})
    assert p.research_only and p.cluster == "CRE"


# ---------------------------------------------------------------- the wiring

def _calls(path, fn_name, attr):
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fn_name)
    return [n for n in ast.walk(fn) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == attr]


def test_read_world_gives_pick_next_the_trading_order():
    calls = _calls("adaptive_apex/governance/dispatcher.py", "read_world", "pick_next")
    assert calls and all(any(k.arg == "trading" for k in c.keywords) for c in calls)


def test_loop_alerts_appends_the_weekly_record():
    assert _calls("scripts/loop_alerts.py", "cycle", "record_week")

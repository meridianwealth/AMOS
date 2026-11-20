"""CL-827 (F09): a judged verdict can be replayed from its own row, and a
disagreement attributed to DATA, CODE, INPUT or INTERACTION.

Note: research/R-CL827-judged-row-replay.md. The AZN.US figures below are
the doors MEASURED in §2 (research/R-CL827-gate/out_{R,N,F}.json, read from
disk, never retyped).

PLANT (RED on HEAD before the build): a row with no inputs manifest, replayed
on reconstructed inputs that do not reproduce it, must read UNATTRIBUTABLE
with every manifest input named as unrecorded. Never NONDETERMINISTIC, which
would blame the judge for what the record left out.
GREEN TWIN: the same disagreement on a row that CARRIES its manifest reads
NONDETERMINISTIC, because the inputs were read, not rebuilt.
"""
from __future__ import annotations

import ast
import inspect
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import judged_replay as jr  # noqa: E402

GATE = REPO / "research" / "R-CL827-gate"


def _arm(name):
    return json.loads((GATE / f"out_{name}.json").read_text(encoding="utf-8"))


def _azn_row(with_manifest=False):
    r = _arm("R")
    row = {"strategy_id": "S-BG-22042", "g1_state": "PASSED",
           "data": {"consumed": {"digest": r["digest"]}},
           "g1_door_values": {k: {"state": s, "value": v, "threshold": t}
                              for k, (s, v, t) in r["doors"].items()}}
    if with_manifest:
        row["inputs"] = {k: {"recorded": True} for k in jr.MANIFEST}
    return row


# ------------------------------------------------------ the plant and twin

def test_plant_row_without_manifest_is_unattributable_not_nondeterministic():
    row = _azn_row()
    other = _arm("F")["doors"]                 # does not reproduce the row
    v = jr.attribute(row, data_digest=_arm("R")["digest"],
                     recorded_code=other, today_recorded_inputs=None,
                     today_today_inputs=None)
    assert v["cause"] == "UNATTRIBUTABLE"
    assert v["unrecorded_inputs"] == sorted(jr.MANIFEST)
    assert "RECONSTRUCTED" in v["reason"]


def test_twin_row_with_manifest_blames_the_judge():
    row = _azn_row(with_manifest=True)
    v = jr.attribute(row, data_digest=_arm("R")["digest"],
                     recorded_code=_arm("F")["doors"],
                     today_recorded_inputs=None, today_today_inputs=None)
    assert v["cause"] == "NONDETERMINISTIC"
    assert v["unrecorded_inputs"] == []


# ------------------------------------------------------ the measured ladder

def test_azn_attributes_to_the_fill_plan_input():
    row = _azn_row()
    v = jr.attribute(row, data_digest=_arm("R")["digest"],
                     recorded_code=_arm("R")["doors"],
                     today_recorded_inputs=_arm("N")["doors"],
                     today_today_inputs=_arm("F")["doors"],
                     swapped=["fill_plan"])
    assert v["reproduces_on_recorded_code"] is True
    assert v["code_moves_values"] is True       # CL-362 moved MinTRL 750 -> 712
    assert v["code_flips_verdict"] is False
    assert v["cause"] == "INPUT"
    assert v["inputs_moved"] == ["fill_plan"]


def test_recorded_release_reproduces_the_row_exactly():
    rec = jr.door_view(_azn_row())
    assert jr.same(rec, jr.door_view(_arm("R")["doors"]))
    assert not jr.same(rec, jr.door_view(_arm("N")["doors"]))


def test_data_moved_is_data():
    v = jr.attribute(_azn_row(), data_digest="0000000000000000",
                     recorded_code=_arm("R")["doors"],
                     today_recorded_inputs=None, today_today_inputs=None)
    assert v["cause"] == "DATA"


def test_recorded_code_not_on_disk_is_unreplayable():
    v = jr.attribute(_azn_row(), data_digest=_arm("R")["digest"],
                     recorded_code=None, today_recorded_inputs=None,
                     today_today_inputs=None)
    assert v["cause"] == "UNREPLAYABLE"


def test_code_rung_and_joint_input_rung():
    row = _azn_row(with_manifest=True)
    R, N, F = _arm("R")["doors"], _arm("N")["doors"], _arm("F")["doors"]
    d = _arm("R")["digest"]
    code = jr.attribute(row, data_digest=d, recorded_code=R,
                        today_recorded_inputs=F, today_today_inputs=F)
    assert code["cause"] == "CODE"
    joint = jr.attribute(row, data_digest=d, recorded_code=R,
                         today_recorded_inputs=N, today_today_inputs=F,
                         swapped=["order_charge", "fill_plan"])
    assert joint["cause"] == "INPUT" and joint["joint"] is True
    assert joint["inputs_moved"] == ["fill_plan", "order_charge"]
    gone = jr.attribute(row, data_digest=d, recorded_code=R,
                        today_recorded_inputs=N, today_today_inputs=None)
    assert gone["cause"] == "UNREPLAYABLE"


# ------------------------------------------------------------ the code join

def test_code_of_joins_a_release_run():
    row = {"record": {"run_id": "bg-1"}}
    ev = [{"event": "run_start", "run_id": "bg-1",
           "code": "r20261028-c10a975:6c8c414df2a044cb"}]
    c = jr.code_of(row, ev)
    assert c["state"] == "ATTRIBUTED"
    assert c["release_id"] == "r20261028-c10a975"
    assert c["commit_short"] == "c10a975"


@pytest.mark.parametrize("row,ev", [
    ({}, []),
    ({"record": {"run_id": "bg-1"}}, []),
    ({"record": {"run_id": "bg-1"}},
     [{"event": "run_start", "run_id": "bg-1", "code": "6c8c414df2a044cb"}]),
])
def test_code_of_never_guesses(row, ev):
    assert jr.code_of(row, ev)["state"] == "UNATTRIBUTED"


# ------------------------------------------------------------- the manifest

def test_manifest_names_absent_inputs_as_absent():
    b = jr.inputs_block(labels={"2026-01-02": "bull", "2026-01-01": "bear"},
                        cost=0.0014, trips=0.08, candidate={"n": 14},
                        interval="1d", bars_per_year=252,
                        capture_per_trip_bps=None, cost_basis="x",
                        prior_judgements=None, discipline=None,
                        cross_rule=None, prior_rows=None,
                        judged_object="station", fill_plan=None,
                        fold_select=None, order_charge=None,
                        labeller="FILTERED-2")
    assert b["gates"] is False
    assert b["fill_plan"]["supplied"] is False
    assert "next close" in b["fill_plan"]["meaning"]
    assert b["order_charge"]["supplied"] is False
    assert b["fold_select"]["supplied"] is False
    assert b["labels"]["labeller"] == "FILTERED-2"
    assert set(jr.MANIFEST) <= set(b)


def test_labels_digest_is_order_free_and_value_sensitive():
    a = jr.labels_identity({"d1": "x", "d2": "y"}, "L")
    b = jr.labels_identity({"d2": "y", "d1": "x"}, "L")
    c = jr.labels_identity({"d1": "x", "d2": "z"}, "L")
    assert a["digest"] == b["digest"] != c["digest"]


def test_an_unreadable_input_is_recorded_not_raised():
    class Bad:
        def record(self):
            raise RuntimeError("boom")

        def __float__(self):
            raise RuntimeError("no float")
    b = jr.inputs_block(labels=None, cost=Bad(), trips=None, candidate=None,
                        interval="1d", bars_per_year=252,
                        capture_per_trip_bps=None, cost_basis=None,
                        prior_judgements=None, discipline=None,
                        cross_rule=None, prior_rows=None,
                        judged_object="candidate", fill_plan=None,
                        fold_select=None, order_charge=Bad())
    assert "unreadable" in b["cost"]
    assert b["order_charge"]["supplied"] is True


def test_manifest_plus_exempt_is_the_judges_whole_signature():
    """Pre-mortem 1: a new judge argument cannot join unrecorded."""
    import loop_background as lb
    params = set(inspect.signature(lb.judge_survivor).parameters)
    assert params == set(jr.MANIFEST) | set(jr.EXEMPT), (
        sorted(params ^ (set(jr.MANIFEST) | set(jr.EXEMPT))))
    assert not set(jr.MANIFEST) & set(jr.EXEMPT)


def test_judge_writes_every_manifest_input_on_the_row():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "judge_survivor")
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute)
             and n.func.attr == "inputs_block"]
    assert len(calls) == 1
    kws = {k.arg: k.value for k in calls[0].keywords}
    assert set(kws) == set(jr.MANIFEST) | {"labeller"}
    for name in jr.MANIFEST:          # each passed as the judge's own argument
        assert isinstance(kws[name], ast.Name) and kws[name].id == name
    keys = [k.value for d in ast.walk(fn) if isinstance(d, ast.Dict)
            for k in d.keys if isinstance(k, ast.Constant)]
    assert "inputs" in keys


# ------------------------------------- the reconstructed trips are stepped viewed

def _peeks(s, i, params, pos):
    return int(s[i + 1][1] > s[i][1])


def _causal(s, i, params, pos):
    return int(s[-1][1] > s[i - 1][1]) if len(s) == i + 1 else -1


@pytest.mark.parametrize("has_own", [True, False])
def test_replay_steps_a_rule_through_the_view_whatever_the_root_ships(tmp_path, has_own):
    """F199: the trips reconstruction never hands a rule the whole series. A
    root that ships the view supplies it. A release built before F199 ships
    none, and the view is then carried, never dropped."""
    import replay_judged_row as rj
    root = REPO if has_own else tmp_path
    view, which = rj.step_view(str(root))
    assert which == ("root" if has_own else "carried (root predates F199)")
    series = [(f"d{k}", float(k)) for k in range(6)]
    with pytest.raises(IndexError, match="read bar 4 while deciding bar 3"):
        _peeks(view(series, 3), 3, None, 0)
    assert _causal(view(series, 3), 3, None, 0) == 1


def test_replay_child_has_no_whole_series_step():
    import replay_judged_row as rj
    src = inspect.getsource(rj.child)
    assert "fn(_StepView(series, i), i, candidate, pos)" in src
    assert "fn(series, i," not in src

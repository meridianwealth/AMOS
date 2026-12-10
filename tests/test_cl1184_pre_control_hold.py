"""F176 / CL-1184 (R-CL1184-1, PROVISIONAL): a creation pass no weekly batch control ever judged is
closed retroactively (no door_p recorded enters at p = 1: REFUSED as creation evidence), and the refusal
is CARRIED to T2 as a hold at T1. Research: `research/R-CL1184-pre-control-passes.md`.

Plants (RED on HEAD): a pre-control pass row reads PRE_CONTROL with a hold reason; T2's helper holds it.
Twins (GREEN on HEAD-shaped rows): a PROMOTED pass is CONTROLLED and never held; a strategy with no pass
row is not held. Plus the append moves F200 owed in scripts/loop_background.py.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

PRE = {"batch_id": "BG-S-BG-0238", "strategy_id": "S-BG-0238", "run_on": "2026-08-30",
       "judgement": "PASSED", "final_pass": True, "kc4_spa_p": 0.0061}
PROMOTED = {"batch_id": "BG-S-X-1", "strategy_id": "S-X-1", "run_on": "2026-11-20",
            "judged_on": "2026-11-20", "door_p": 1e-7, "final_pass": True,
            "batch_control": {"decision": "PROMOTED", "week": "2026-W47", "ruling": "f5c169cc"}}


def _t2():
    spec = importlib.util.spec_from_file_location("t2_live_run_cl1184", REPO / "scripts" / "t2_live_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------ batch_control: the verdict
def test_plant_a_pre_control_pass_reads_refused_at_p_1():
    from adaptive_apex.research import batch_control as bc
    st = bc.pass_control_state(PRE)
    assert st["state"] == bc.PRE_CONTROL
    assert st["decision"] == "REFUSED" and st["p"] is None and st["p_entered"] == 1.0
    assert st["ruling"] == bc.PRE_CONTROL_RULING == "R-CL1184-1"


def test_plant_a_pre_control_pass_has_a_hold_reason_naming_the_row():
    from adaptive_apex.research import batch_control as bc
    why = bc.hold_reason(PRE)
    assert why and "CL-1184" in why and "batch control" in why


def test_twin_a_promoted_pass_is_controlled_and_never_held():
    from adaptive_apex.research import batch_control as bc
    assert bc.pass_control_state(PROMOTED)["state"] == bc.CONTROLLED
    assert bc.hold_reason(PROMOTED) is None


def test_plant_a_refused_block_on_a_pass_row_is_not_controlled():
    """Only PROMOTED is a controlled pass: any other block (or none) is held, fail-closed."""
    from adaptive_apex.research import batch_control as bc
    row = dict(PROMOTED, batch_control={"decision": "REFUSED", "week": "2026-W47"})
    assert bc.pass_control_state(row)["state"] == bc.PRE_CONTROL
    assert bc.hold_reason(row)


def test_a_recorded_door_p_is_carried_but_does_not_decide():
    """A'-record: a replayed or recorded p is context; the verdict rests on the absent control."""
    from adaptive_apex.research import batch_control as bc
    st = bc.pass_control_state(dict(PRE, door_p=1e-9))
    assert st["state"] == bc.PRE_CONTROL and st["p"] == 1e-9 and st["decision"] == "REFUSED"


# ------------------------------------------------------------ T2: the carrier
def _store(tmp_path, rows):
    p = tmp_path / "bg_passes.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return p


def test_plant_t2_holds_a_pre_control_pass(tmp_path):
    mod = _t2()
    p = _store(tmp_path, [PRE, PROMOTED])
    why = mod.batch_control_hold("S-BG-0238", passes_path=p)
    assert why and "CL-1184" in why


def test_twin_t2_does_not_hold_a_controlled_pass(tmp_path):
    mod = _t2()
    p = _store(tmp_path, [PRE, PROMOTED])
    assert mod.batch_control_hold("S-X-1", passes_path=p) is None


def test_twin_t2_does_not_hold_a_strategy_with_no_pass_row(tmp_path):
    """A hand-admitted paper strategy (BH-ISUS-001) has no creation pass: not this rule's."""
    mod = _t2()
    p = _store(tmp_path, [PRE])
    assert mod.batch_control_hold("BH-ISUS-001", passes_path=p) is None


def test_t2_main_applies_the_hold_after_the_gate():
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    main = src[src.index("def main("):]
    i_gate = main.index("if not gate.passed:")
    i_hold = main.index("batch_control_hold(sid)")
    i_auth = main.index("require_authority(")
    assert i_gate < i_hold < i_auth


# ------------------------------------------------------------ F200: the owed append moves
def test_loop_background_has_no_bare_append_left():
    from adaptive_apex.governance import append_census as ac
    owed_a3 = [k for k, v in ac.DECLARED_SITES.items() if k[0] == "scripts/loop_background.py"]
    assert owed_a3 == []
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    bare = [ln for ln in src.splitlines()
            if '.open("a"' in ln and not ln.lstrip().startswith("#") and "~~" not in ln]
    assert bare == []

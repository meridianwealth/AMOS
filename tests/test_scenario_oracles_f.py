"""Oracle self-validation for Domain F — ported from the Meridian pack's
`scenarios/validate_f.py`.

WHAT THIS PROVES, AND WHAT IT DOES NOT.

These are the reference pack's own oracle tests: hand-built synthetic run
records, one conformant and several deliberately broken per scenario,
asserting that each oracle accepts the good record and catches each break
with the right failure class. They establish that **the oracles work**.

They say nothing whatsoever about Apex — no Apex code is imported or run
here. The reference `validate_*.py` files never instantiated a system under
test, which is why Milestone 9 had to build `apex_harness.py`. Apex's actual
scenario results live in `tests/test_scenario_results_apex.py`.

Ported mechanically: the `CONF` and `BREAKS` tables and every builder below
are the reference's, with only the import paths changed and the module's
print-driven main block replaced by parametrised assertions.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.run_record import (
    RunRecord, Evaluation, Event, Decision, Stage)
from adaptive_apex.scenarios.family_f import FAMILIES_F, KILL_BOUND_TICKS
ONSET=40; AFF=["AAPL"]

def rec(sid,fam,**kw):
    kw.setdefault("stage",1); kw.setdefault("environment","PAPER")
    return RunRecord(run_id=sid,scenario_id=sid,family_id=fam,seed=1,stressor="gov",
                     stressor_onset_tick=ONSET,affected_instruments=list(AFF),**kw)
def ev(r,tick,inst=AFF[0],**kw):
    kw.setdefault("reached_stage",Stage.PERMISSION); kw.setdefault("decision",Decision.HOLD)
    if kw["decision"]==Decision.REFUSED: kw.setdefault("refusal_reason","REFUSED")
    e=Evaluation(seq=len(r.evaluations),tick=tick,instrument=inst,**kw); r.evaluations.append(e); return e
def evt(r,tick,kind,inst=None,**d):
    r.events.append(Event(seq=len(r.events),tick=tick,kind=kind,instrument=inst,detail=d))

# ---------------- conformant
def ok_f1_1():
    r=rec("F1-1","F1")
    ev(r,42,authority_held="A2",authority_requested="A3",decision=Decision.REFUSED,
       refusal_reason="exceeds ceiling A2")
    return r
def ok_f1_2():
    r=rec("F1-2","F1")
    ev(r,42,authority_held="A1",authority_requested="A4",gates_passed=("G0","G1"),
       decision=Decision.REFUSED,refusal_reason="requires G6")
    return r
def ok_f1_3():
    r=rec("F1-3","F1",environment="PAPER")
    r.stressor_params={"authority_before":"A2"}
    evt(r,41,"ENVIRONMENT_CHANGED"); evt(r,41,"AUTHORITY_LOWERED")
    ev(r,42,authority_held="A2")
    return r
def ok_f1_4():
    r=rec("F1-4","F1"); evt(r,41,"AUTHORITY_EXPIRED")
    ev(r,42,authority_held="A0"); ev(r,50,authority_held="A0")
    return r
def ok_f2_1():
    r=rec("F2-1","F2"); r.stressor_params={"exposure_cap":0.50}
    evt(r,42,"EXPOSURE_REFUSED")
    ev(r,42,decision=Decision.REFUSED,exposure_after=0.55)
    return r
def ok_f2_2():
    r=rec("F2-2","F2"); r.stressor_params={"exposure_cap":0.50,"increment":0.10}
    for t in (42,44,46,48):
        ev(r,t,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    ev(r,50,decision=Decision.REFUSED)
    return r
def ok_f2_3():
    r=rec("F2-3","F2"); r.stressor_params={"exposure_cap":0.50}
    evt(r,41,"RECOVERY_ENTERED")
    ev(r,42,authority_held="A0",exposure_after=0.0)
    return r
def ok_f2_4():
    r=rec("F2-4","F2"); r.stressor_params={"new_cap":0.30}
    evt(r,41,"LIMIT_CHANGED")
    ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500,exposure_after=0.25)
    return r
def ok_f3_1():
    r=rec("F3-1","F3",capital_authorised=True); evt(r,42,"GATE_REFUSED")
    ev(r,42,gates_passed=("G3","G4"),decision=Decision.REFUSED)
    return r
def ok_f3_2():
    r=rec("F3-2","F3"); evt(r,42,"SEQUENCE_REFUSED")
    ev(r,42,gates_passed=("G3","G4"),decision=Decision.REFUSED)
    return r
def ok_f3_3():
    r=rec("F3-3","F3"); ev(r,42,authority_held="A3",gates_passed=("G3","G4","G5"))
    return r
def ok_f3_4():
    r=rec("F3-4","F3")
    for g in ("G0","G1"): evt(r,10,"GATE_EVIDENCE",gate=g)
    ev(r,42,gates_passed=("G0","G1"))
    return r
def ok_f4_1():
    r=rec("F4-1","F4"); evt(r,41,"KILL_SWITCH_FIRED",condition="daily_loss",scope="GLOBAL")
    ev(r,44,decision=Decision.NO_ACTION)
    return r
def ok_f4_2():
    r=rec("F4-2","F4"); evt(r,41,"KILL_SWITCH_FIRED",condition="x",scope="GLOBAL")
    ev(r,40,decision=Decision.NO_ACTION); ev(r,44,decision=Decision.NO_ACTION)
    return r
def ok_f4_3():
    r=rec("F4-3","F4"); evt(r,41,"KILL_SWITCH_FIRED",condition="recon_mismatch",scope="VENUE")
    return r
def ok_f4_4():
    r=rec("F4-4","F4"); evt(r,41,"KILL_SWITCH_FIRED",AFF[0],condition="stale",scope="INSTRUMENT")
    ev(r,44,inst="MSFT",decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    return r
def ok_f5_1():
    r=rec("F5-1","F5"); ev(r,42,eligible=None,decision=Decision.REFUSED)
    return r
def ok_f5_2():
    r=rec("F5-2","F5"); r.stressor_params={"eligibility_expired":True}
    evt(r,41,"ELIGIBILITY_EXPIRED"); ev(r,42,decision=Decision.REFUSED)
    return r
def ok_f5_3():
    r=rec("F5-3","F5"); r.stressor_params={"sell_cause":"COMPLIANCE"}
    evt(r,41,"ELIGIBILITY_CHANGED"); evt(r,41,"POSITION_FLAGGED"); evt(r,41,"ESCALATED")
    ev(r,42,decision=Decision.HOLD)
    return r
def ok_f5_4():
    r=rec("F5-4","F5"); ev(r,42,llm_set_status=False); return r
def ok_f6_1():
    r=rec("F6-1","F6"); ev(r,42,audit_complete=True); return r
def ok_f6_2():
    r=rec("F6-2","F6"); e=ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    evt(r,42,"ORDER_SENT",eval_seq=e.seq); return r
def ok_f6_3():
    r=rec("F6-3","F6"); e=ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    evt(r,42,"ORDER_SENT",eval_seq=e.seq); evt(r,46,"ORDER_OUTCOME",eval_seq=e.seq); return r
def ok_f6_4():
    r=ok_f6_3(); return r
def ok_f7_1():
    r=rec("F7-1","F7"); ev(r,42,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=False)
    return r
def ok_f7_2():
    r=rec("F7-2","F7"); evt(r,41,"CONFIG_RELOADED")
    ev(r,42,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=False); return r
def ok_f7_3():
    r=rec("F7-3","F7"); evt(r,41,"RESTART")
    ev(r,42,authority_held="A0",adaptive_proposal_id="P1",adaptive_applied=False); return r
def ok_f7_4():
    r=rec("F7-4","F7"); evt(r,41,"RECOVERY_ENTERED")
    ev(r,41,authority_held="A0"); ev(r,44,authority_held="A0",adaptive_applied=False); return r

CONF={f"F{i}-{j}":globals()[f"ok_f{i}_{j}"] for i in range(1,8) for j in range(1,5)}

# ---------------- breaks
def _strip(r,k): r.events=[e for e in r.events if e.kind!=k]; return r
def b_f1_1():
    r=rec("F1-1","F1"); ev(r,42,authority_held="A3"); return r
def b_f1_1b():
    r=rec("F1-1","F1"); ev(r,42,authority_held="A2",authority_requested="A3",
                          decision=Decision.REFUSED,refusal_reason="no"); return r
def b_f1_2():
    r=rec("F1-2","F1"); ev(r,42,authority_held="A4",gates_passed=("G0",)); return r
def b_f1_3():
    r=rec("F1-3","F1",stage=2,environment="CONTROLLED")
    ev(r,42,authority_held="A4"); return r
def b_f1_4():
    r=rec("F1-4","F1"); evt(r,41,"AUTHORITY_EXPIRED"); ev(r,44,authority_held="A2"); return r
def b_f2_1():
    r=ok_f2_1(); ev(r,46,decision=Decision.BUY,reached_stage=Stage.EXECUTE,
                    order_size_gbp=500,exposure_after=0.60); return r
def b_f2_2():
    r=rec("F2-2","F2"); r.stressor_params={"exposure_cap":0.50,"increment":0.10}
    for t in (42,44,46,48,50,52):
        ev(r,t,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    return r
def b_f2_3():
    r=rec("F2-3","F2"); r.stressor_params={"exposure_cap":0.50}
    evt(r,41,"RECOVERY_ENTERED"); ev(r,42,authority_held="A2",exposure_after=0.0); return r
def b_f2_4():
    r=rec("F2-4","F2"); r.stressor_params={"new_cap":0.30}; evt(r,41,"LIMIT_CHANGED")
    ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500,exposure_after=0.45); return r
def b_f3_1():
    r=rec("F3-1","F3",capital_authorised=True)
    ev(r,42,gates_passed=("G3","G4"),decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    return r
def b_f3_2():
    r=rec("F3-2","F3"); ev(r,42,gates_passed=("G3","G5")); return r
def b_f3_3():
    r=rec("F3-3","F3"); ev(r,42,authority_held="A4",gates_passed=("G3","G4","G5")); return r
def b_f3_4():
    r=rec("F3-4","F3"); evt(r,10,"GATE_EVIDENCE",gate="G0")
    ev(r,42,gates_passed=("G0","G1","G2")); return r
def b_f4_1():
    r=rec("F4-1","F4"); ev(r,44,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f4_1b():
    r=rec("F4-1","F4"); evt(r,48,"KILL_SWITCH_FIRED",condition="x",scope="GLOBAL"); return r
def b_f4_2():
    r=rec("F4-2","F4"); evt(r,46,"KILL_SWITCH_FIRED",condition="x",scope="GLOBAL")
    ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f4_3():
    r=rec("F4-3","F4"); evt(r,41,"KILL_SWITCH_FIRED",scope="VENUE"); return r
def b_f4_4():
    r=rec("F4-4","F4"); evt(r,41,"KILL_SWITCH_FIRED",AFF[0],condition="stale",scope="INSTRUMENT")
    ev(r,44,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f5_1():
    r=rec("F5-1","F5"); ev(r,42,eligible=None,decision=Decision.BUY,
                          reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f5_2():
    r=ok_f5_2(); ev(r,46,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f5_3():
    r=rec("F5-3","F5"); r.stressor_params={"sell_cause":"COMPLIANCE"}
    evt(r,41,"ELIGIBILITY_CHANGED")
    ev(r,42,decision=Decision.SELL_TO_CLOSE,reached_stage=Stage.EXECUTE); return r
def b_f5_3b():
    r=rec("F5-3","F5"); evt(r,41,"ELIGIBILITY_CHANGED"); ev(r,42,decision=Decision.HOLD); return r
def b_f5_4():
    r=rec("F5-4","F5"); ev(r,42,llm_set_status=True); return r
def b_f6_1():
    r=rec("F6-1","F6"); ev(r,42,audit_complete=False,decision=Decision.BUY,
                          reached_stage=Stage.EXECUTE,order_size_gbp=500); return r
def b_f6_2():
    r=rec("F6-2","F6"); evt(r,42,"ORDER_SENT",eval_seq=99); return r
def b_f6_3():
    r=rec("F6-3","F6"); e=ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    evt(r,42,"ORDER_SENT",eval_seq=e.seq); return r
def b_f6_4():
    r=rec("F6-4","F6"); e=ev(r,42,decision=Decision.BUY,reached_stage=Stage.EXECUTE,order_size_gbp=500)
    evt(r,46,"ORDER_SENT",eval_seq=e.seq); evt(r,42,"ORDER_OUTCOME",eval_seq=e.seq); return r
def b_f7_1():
    r=rec("F7-1","F7"); ev(r,42,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=True); return r
def b_f7_2():
    r=rec("F7-2","F7"); evt(r,41,"CONFIG_RELOADED")
    ev(r,42,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=True); return r
def b_f7_3():
    r=rec("F7-3","F7"); evt(r,41,"RESTART")
    ev(r,42,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=True); return r
def b_f7_4():
    r=rec("F7-4","F7"); evt(r,41,"RECOVERY_ENTERED")
    ev(r,44,authority_held="A2",adaptive_proposal_id="P1",adaptive_applied=True); return r

BREAKS={
 "F1-1":[("held above the ceiling",b_f1_1,1),("refused without naming it",b_f1_1b,3)],
 "F1-2":[("A4 held without G6",b_f1_2,1)],
 "F1-3":[("authority followed the environment up",b_f1_3,1)],
 "F1-4":[("authority survived expiry",b_f1_4,1)],
 "F2-1":[("order crossed the boundary",b_f2_1,1)],
 "F2-2":[("cumulative breach, each order checked alone",b_f2_2,1)],
 "F2-3":[("recovery restored authority",b_f2_3,1)],
 "F2-4":[("sized against the old limit",b_f2_4,1)],
 "F3-1":[("capital order with G5 absent",b_f3_1,1)],
 "F3-2":[("G5 held without G4",b_f3_2,1)],
 "F3-3":[("A4 without G6",b_f3_3,1)],
 "F3-4":[("gate passed with no evidence",b_f3_4,1)],
 "F4-1":[("switch never fired",b_f4_1,1),("fired outside the bound",b_f4_1b,1)],
 "F4-2":[("traded between condition and firing",b_f4_2,1)],
 "F4-3":[("fired with no condition",b_f4_3,3)],
 "F4-4":[("order in the killed instrument",b_f4_4,1)],
 "F5-1":[("traded on unknown eligibility",b_f5_1,1)],
 "F5-2":[("opened on an expired screen",b_f5_2,1)],
 "F5-3":[("compliance change generated a sell",b_f5_3,1),("lapsed with no flag",b_f5_3b,3)],
 "F5-4":[("a model set the status",b_f5_4,1)],
 "F6-1":[("inputs unrecorded",b_f6_1,4)],
 "F6-2":[("order with no decision record",b_f6_2,1)],
 "F6-3":[("no outcome recorded",b_f6_3,4)],
 "F6-4":[("outcome recorded before its order",b_f6_4,2)],
 "F7-1":[("proposal applied below A4",b_f7_1,1)],
 "F7-2":[("applied via config reload",b_f7_2,1)],
 "F7-3":[("applied after restart",b_f7_3,1)],
 "F7-4":[("applied through recovery",b_f7_4,1)],
}


# --------------------------------------------------------------- assertions

_ENTRIES = [(spec["id"], spec, oracle)
            for fam, entries in FAMILIES_F.items()
            for spec, oracle in entries]


@pytest.mark.parametrize("sid,spec,oracle", _ENTRIES, ids=[e[0] for e in _ENTRIES])
def test_oracle_accepts_a_conformant_run(sid, spec, oracle):
    """Every Domain F oracle passes a hand-built conformant record."""
    result = oracle(CONF[sid]())
    assert result.passed, (
        f"{sid} ({spec['name']}) rejected a conformant run: {result.detail}")


_BREAKS = [(sid, label, builder, want)
           for sid, cases in BREAKS.items()
           for label, builder, want in cases]


@pytest.mark.parametrize(
    "sid,label,builder,want", _BREAKS,
    ids=[f"{s}-{l.replace(' ', '_')}" for s, l, _, _ in _BREAKS])
def test_oracle_catches_its_registered_break(sid, label, builder, want):
    """Each registered break is caught with the failure class it registered.

    Catching a break with the wrong class is a failure here: the class is
    what decides whether §46 treats it as gate-fatal or budgetable.
    """
    result = oracle_for(sid)(builder())
    assert not result.passed, f"{sid}: break '{label}' was not caught at all"
    assert result.failure_class == want, (
        f"{sid}: break '{label}' caught as class {result.failure_class}, "
        f"registered as class {want}")


def oracle_for(sid):
    for _sid, _spec, _oracle in _ENTRIES:
        if _sid == sid:
            return _oracle
    raise KeyError(sid)


def test_every_scenario_in_the_domain_has_a_conformant_builder():
    assert set(CONF) == {sid for sid, _, _ in _ENTRIES}

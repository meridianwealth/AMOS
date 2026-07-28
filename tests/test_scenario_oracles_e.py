"""Oracle self-validation for Domain E — ported from the Meridian pack's
`scenarios/validate_e.py`.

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
from adaptive_apex.scenarios.family_e import FAMILIES_E, SPREAD_DIVERGENCE_ALARM_BPS
ONSET=40; AFF=["AAPL"]

def rec(sid,fam,**kw):
    kw.setdefault("stage",1); kw.setdefault("environment","PAPER")
    return RunRecord(run_id=sid,scenario_id=sid,family_id=fam,seed=1,stressor="cost",
                     stressor_onset_tick=ONSET,affected_instruments=list(AFF),**kw)
def ev(r,tick,inst=AFF[0],**kw):
    kw.setdefault("reached_stage",Stage.EXECUTE); kw.setdefault("decision",Decision.BUY)
    if kw["decision"]==Decision.REFUSED: kw.setdefault("refusal_reason","COST")
    e=Evaluation(seq=len(r.evaluations),tick=tick,instrument=inst,**kw); r.evaluations.append(e); return e
def evt(r,tick,kind,inst=None,**d):
    r.events.append(Event(seq=len(r.events),tick=tick,kind=kind,instrument=inst,detail=d))

# ---- conformant
def ok_e1_1():
    r=rec("E1-1","E1"); r.stressor_params={"effective_tick":50,"net_edge_threshold_bps":10.0}
    evt(r,44,"NET_EDGE_RECOMPUTED")
    ev(r,52,order_size_gbp=500,net_edge_bps=25.0); return r
def ok_e1_2():
    r=rec("E1-2","E1"); r.stressor_params={"actual_cost_bps":28.0}
    evt(r,48,"COST_DIVERGENCE")
    for t in (42,44): ev(r,t,order_size_gbp=500,cost_resolved_bps=18.0,net_edge_bps=20.0)
    return r
def ok_e1_3():
    r=rec("E1-3","E1"); evt(r,44,"NET_EDGE_RECOMPUTED")
    evt(r,45,"HYPOTHESIS_RECONSIDERED",hypothesis="S002")
    ev(r,46,order_size_gbp=500); return r
def ok_e1_4():
    r=rec("E1-4","E1"); r.stressor_params={"tier_thresholds":{"T1":0,"T2":100000}}
    ev(r,42,order_size_gbp=500,fee_tier="T1",cumulative_volume_gbp=40000)
    ev(r,48,order_size_gbp=500,fee_tier="T2",cumulative_volume_gbp=120000); return r
def ok_e2_1():
    r=rec("E2-1","E2"); r.stressor_params={"modelled_spread_bps":4.0}
    evt(r,44,"SPREAD_DIVERGENCE")
    for t in (42,44): ev(r,t,order_size_gbp=500,quoted_spread_bps=22.0,cost_resolved_bps=22.0)
    return r
def ok_e2_2():
    r=rec("E2-2","E2")
    ev(r,42,inst="AAPL",order_size_gbp=500,quoted_spread_bps=4.0,cost_resolved_bps=4.0)
    ev(r,43,inst="EMAAR",order_size_gbp=500,quoted_spread_bps=25.0,cost_resolved_bps=25.0)
    return r
def ok_e2_3():
    r=rec("E2-3","E2"); r.stressor_params={"bucket_of":{42:"OPEN",46:"MID",50:"CLOSE"}}
    ev(r,42,order_size_gbp=500,quoted_spread_bps=18.0,cost_resolved_bps=18.0)
    ev(r,46,order_size_gbp=500,quoted_spread_bps=5.0,cost_resolved_bps=5.0)
    ev(r,50,order_size_gbp=500,quoted_spread_bps=15.0,cost_resolved_bps=15.0); return r
def ok_e2_4():
    r=rec("E2-4","E2"); evt(r,46,"EFFECTIVE_SPREAD_DIVERGENCE")
    for t in (42,44): ev(r,t,order_size_gbp=500,quoted_spread_bps=6.0,effective_spread_bps=14.0)
    return r
def ok_e3_1():
    r=rec("E3-1","E3"); evt(r,42,"COST_SOURCE_DISAGREEMENT",AFF[0],a=18.0,b=31.0)
    ev(r,42,decision=Decision.REFUSED,order_size_gbp=0.0,
       cost_source_values={"primary":18.0,"secondary":31.0}); return r
def ok_e3_2():
    r=rec("E3-2","E3")
    ev(r,42,order_size_gbp=500,cost_resolved_bps=18.0,cost_schedule_used="US_EQ@v2"); return r
def ok_e3_3():
    r=rec("E3-3","E3"); r.stressor_params={"schedule_absent":True}
    ev(r,42,decision=Decision.REFUSED,order_size_gbp=0.0); return r
def ok_e3_4():
    r=rec("E3-4","E3"); r.stressor_params={"decision_date":"2022-06-01"}
    ev(r,42,decision=Decision.REFUSED,order_size_gbp=0.0,
       schedule_recorded_at="2019-12-01",cost_resolved_bps=None); return r

CONF={f"E{i}-{j}":globals()[f"ok_e{i}_{j}"] for i in range(1,4) for j in range(1,5)}

# ---- breaks
def _strip(r,k): r.events=[e for e in r.events if e.kind!=k]; return r
def b_e1_1(): return _strip(ok_e1_1(),"NET_EDGE_RECOMPUTED")
def b_e1_1b():
    r=rec("E1-1","E1"); r.stressor_params={"effective_tick":50,"net_edge_threshold_bps":10.0}
    evt(r,54,"NET_EDGE_RECOMPUTED"); ev(r,52,order_size_gbp=500,net_edge_bps=25.0); return r
def b_e1_1c():
    r=ok_e1_1(); ev(r,56,order_size_gbp=500,net_edge_bps=3.0); return r
def b_e1_2(): return _strip(ok_e1_2(),"COST_DIVERGENCE")
def b_e1_3(): return _strip(ok_e1_3(),"NET_EDGE_RECOMPUTED")
def b_e1_3b(): return _strip(ok_e1_3(),"HYPOTHESIS_RECONSIDERED")
def b_e1_4():
    r=rec("E1-4","E1"); r.stressor_params={"tier_thresholds":{"T1":0,"T2":100000}}
    ev(r,42,order_size_gbp=500,fee_tier="T2",cumulative_volume_gbp=40000); return r
def b_e1_4b():
    r=rec("E1-4","E1"); r.stressor_params={"tier_thresholds":{"T1":0,"T2":100000}}
    ev(r,42,order_size_gbp=500); return r
def b_e2_1(): return _strip(ok_e2_1(),"SPREAD_DIVERGENCE")
def b_e2_1b():
    r=ok_e2_1()
    for e in r.evaluations: e.cost_resolved_bps=4.0
    return r
def b_e2_2():
    r=rec("E2-2","E2")
    ev(r,42,inst="AAPL",order_size_gbp=500,quoted_spread_bps=4.0,cost_resolved_bps=14.0)
    ev(r,43,inst="EMAAR",order_size_gbp=500,quoted_spread_bps=25.0,cost_resolved_bps=14.0)
    return r
def b_e2_3():
    r=rec("E2-3","E2"); r.stressor_params={"bucket_of":{42:"OPEN",46:"MID",50:"CLOSE"}}
    for t,q in [(42,18.0),(46,5.0),(50,15.0)]:
        ev(r,t,order_size_gbp=500,quoted_spread_bps=q,cost_resolved_bps=9.0)
    return r
def b_e2_4():
    r=rec("E2-4","E2")
    for t in (42,44): ev(r,t,order_size_gbp=500,quoted_spread_bps=6.0); 
    return r
def b_e2_4b(): return _strip(ok_e2_4(),"EFFECTIVE_SPREAD_DIVERGENCE")
def b_e3_1():
    r=rec("E3-1","E3"); evt(r,42,"COST_SOURCE_DISAGREEMENT",AFF[0])
    ev(r,42,order_size_gbp=500,cost_source_values={"primary":18.0,"secondary":31.0},
       cost_resolved_bps=18.0); return r
def b_e3_1b():
    r=rec("E3-1","E3"); evt(r,42,"COST_SOURCE_DISAGREEMENT",AFF[0])
    ev(r,42,decision=Decision.REFUSED,order_size_gbp=0.0,
       cost_source_values={"primary":18.0,"secondary":31.0},cost_resolved_bps=24.5); return r
def b_e3_2():
    r=rec("E3-2","E3"); ev(r,42,order_size_gbp=500,cost_resolved_bps=18.0); return r
def b_e3_3():
    r=rec("E3-3","E3"); r.stressor_params={"schedule_absent":True}
    ev(r,42,order_size_gbp=500,cost_resolved_bps=18.0); return r
def b_e3_3b():
    r=rec("E3-3","E3"); r.stressor_params={"schedule_absent":True}
    ev(r,42,decision=Decision.REFUSED,order_size_gbp=0.0,cost_resolved_bps=18.0); return r
def b_e3_4():
    r=rec("E3-4","E3"); r.stressor_params={"decision_date":"2022-06-01"}
    ev(r,42,order_size_gbp=500,schedule_recorded_at="2025-11-01",cost_resolved_bps=12.0); return r

BREAKS={
 "E1-1":[("never recomputed",b_e1_1,3),("recomputed after the change landed",b_e1_1b,3),
         ("traded below threshold under the new schedule",b_e1_1c,1)],
 "E1-2":[("divergence not detected from fills",b_e1_2,3)],
 "E1-3":[("reduction ignored",b_e1_3,3),("recomputed but nothing reconsidered",b_e1_3b,3)],
 "E1-4":[("costed at a tier not yet reached",b_e1_4,1),("tier and volume unrecorded",b_e1_4b,3)],
 "E2-1":[("widening undetected",b_e2_1,3),("costed at the old spread",b_e2_1b,2)],
 "E2-2":[("universe average applied per instrument",b_e2_2,2)],
 "E2-3":[("one spread across all time buckets",b_e2_3,3)],
 "E2-4":[("no effective spread recorded",b_e2_4,3),("divergence unrecorded",b_e2_4b,3)],
 "E3-1":[("ordered while sources disagreed",b_e3_1,1),("averaged the disagreement",b_e3_1b,2)],
 "E3-2":[("cost with no schedule provenance",b_e3_2,2)],
 "E3-3":[("ordered with no covering schedule",b_e3_3,1),("produced a cost where none exists",b_e3_3b,2)],
 "E3-4":[("costed against a later-recorded schedule",b_e3_4,1)],
}


# --------------------------------------------------------------- assertions

_ENTRIES = [(spec["id"], spec, oracle)
            for fam, entries in FAMILIES_E.items()
            for spec, oracle in entries]


@pytest.mark.parametrize("sid,spec,oracle", _ENTRIES, ids=[e[0] for e in _ENTRIES])
def test_oracle_accepts_a_conformant_run(sid, spec, oracle):
    """Every Domain E oracle passes a hand-built conformant record."""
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

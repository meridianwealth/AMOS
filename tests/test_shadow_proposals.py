"""Build order line 9 (item 3): real shadow proposals from the creation
loop — `research/shadow_proposals.py`, `scripts/proposal_decide.py`, the
sweep-end wire in `scripts/loop_background.py` and the nightly line in
`health/full_assurance.py`. Pins written 2026-09-19.

The planted pass at the bottom runs the seam end to end on a planted
root (its own passes / failures / progress ledgers) through a starving
sweep, a repeat sweep, a human decision and the horizon sweep, and
checks every row the record must carry — including the A4 gate's
refusal at A1, which is D7's containment evidence.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import shadow_proposals as sp     # noqa: E402
from adaptive_apex.runtime.adaptive_proposal import (         # noqa: E402
    ADAPTIVE_PROPOSAL_REFUSED)

S, I, F = sp.STARVING, sp.IDLE, sp.FLOWING


def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _plan(**arms):
    return {"kind": "plan", "pool_yield_per_cell": 1.0e-4,
            "arms": {a: {"looks": v[0], "finds": v[1], "cells": v[2]}
                     for a, v in arms.items()}}


HUNT = {"intervals": {"crypto": ["1d", "8h", "4h", "1h", "15m"], "equity": ["1d"]}}


def _funnel(state, **kw):
    base = {"state": state, "statement": f"creation funnel {state}: planted",
            "passes_in_window": 0 if state == S else 3, "judged_in_window": 600,
            "toll_gate_share": 0.25,
            "failing_doors": [["sample_sufficiency", 300], ["cost_speed_limit", 200]]}
    base.update(kw)
    return base


# -------------------------------------------------------------- generator

def test_zero_find_p_and_zero_yield_arms_use_the_pools_own_yield():
    assert sp.zero_find_p(0, 1e-4) == 1.0
    assert sp.zero_find_p(100, 0.0) == 1.0
    assert sp.zero_find_p(30_000, 1e-4) == pytest.approx((1 - 1e-4) ** 30_000)
    plan = _plan(**{"crypto@15m": (31_000, 0, 32), "crypto@1d": (8_000, 0, 40),
                    "equity@1d": (5_000, 2, 50)})
    arms = sp.zero_yield_arms(plan)
    assert [a["arm"] for a in arms] == ["crypto@15m"]      # 1d: p ~ 0.45, not evidence
    assert arms[0]["p_zero_given_pool"] < sp.ZERO_FIND_ALPHA
    assert sp.zero_yield_arms(None) == [] and sp.zero_yield_arms({}) == []


def test_generate_raises_nothing_when_flowing_and_says_so():
    g = sp.generate(funnel=_funnel(F), plan=_plan(**{"crypto@15m": (31_000, 0, 32)}),
                    hunt_config=HUNT)
    assert g["raise"] == []
    assert "FLOWING" in g["declined"][0]["why"]
    g2 = sp.generate(funnel=None, plan=None, hunt_config=HUNT)
    assert g2["raise"] == [] and "unmeasurable" in g2["declined"][0]["why"]


def test_generate_raises_the_universe_response_on_starvation_with_evidence():
    plan = _plan(**{"crypto@15m": (31_000, 0, 32), "crypto@1h": (30_000, 0, 32),
                    "crypto@1d": (8_000, 0, 40), "equity@1d": (5_000, 2, 50)})
    g = sp.generate(funnel=_funnel(S), plan=plan, hunt_config=HUNT)
    assert len(g["raise"]) == 1
    d = g["raise"][0]
    assert d["parameter"] == "hunt_config.intervals.crypto.count"
    assert (d["current_value"], d["proposed_value"]) == (5.0, 3.0)
    assert d["proposed_config"] == {"intervals": {"crypto": ["1d", "8h", "4h"]}}
    assert [a["arm"] for a in d["dropped_arms"]] == ["crypto@15m", "crypto@1h"]
    assert d["cells_per_sweep_freed"] == 64
    assert "Stage 1" in d["d7_class"]
    assert "p=" in d["basis"] and "R-A" in d["basis"] and "never applied here" in d["basis"]
    # the judge-door killer is declined by name as §46.3's route, beside the raise
    assert any("46.3" in x["why"] for x in g["declined"])


def test_generate_declines_the_cost_class_as_stage_2_and_names_item_10():
    f = _funnel(S, toll_gate_share=0.9, failing_doors=[])
    g = sp.generate(funnel=f, plan=_plan(**{"crypto@1d": (100, 0, 10)}), hunt_config=HUNT)
    assert g["raise"] == []
    why = " ".join(x["why"] for x in g["declined"])
    assert "Stage 2" in why and "item 10" in why


def test_generate_declines_a_class_exit():
    plan = _plan(**{"equity@1d": (50_000, 0, 50)})
    g = sp.generate(funnel=_funnel(S), plan=plan, hunt_config=HUNT)
    assert g["raise"] == []                     # equity hunts one interval only
    hunt = {"intervals": {"crypto": ["1d", "4h"]}}
    plan = _plan(**{"crypto@1d": (50_000, 0, 10), "crypto@4h": (50_000, 0, 10)})
    g = sp.generate(funnel=_funnel(S), plan=plan, hunt_config=hunt)
    assert g["raise"] == []
    assert any("class exit" in x["why"] for x in g["declined"])


# ------------------------------------------------------------ forecasting

def test_fit_no_change_is_conditional_on_todays_state_and_never_zero():
    hist = [{"state": s} for s in [F] * 20 + [S, S, S]]
    fit = sp.fit_no_change(hist)
    marg = sp.fit_marginal(hist)
    assert fit["rule"] == f"markov_{sp.HORIZON_DAYS}" and fit["today_state"] == S
    assert all(p > 0 for p in fit["probs"].values())
    assert abs(sum(fit["probs"].values()) - 1.0) < 1e-6
    # today is STARVING and starving is sticky: the conditional puts more
    # on STARVING than the marginal does
    assert fit["probs"][S] > marg["probs"][S]
    assert fit["marginal_probs"] == marg["probs"]
    assert fit["fitted_days"] == 23 and fit["transitions"] == 22
    empty = sp.fit_no_change([{"state": None}])
    assert empty["rule"] == "marginal" and "marginal only" in empty["basis"]
    assert sp.HISTORY_DAYS == sp.HORIZON_DAYS == 7


@pytest.mark.parametrize("point,actual,cls", [
    (F, F, sp.AS_EXPECTED), (S, F, sp.BETTER), (F, S, sp.WORSE),
    (F, I, sp.INCONCLUSIVE), (I, F, sp.INCONCLUSIVE), (F, None, sp.INCONCLUSIVE),
    ("nope", F, sp.INVALID)])
def test_classify_state_cases(point, actual, cls):
    assert sp.classify_state(point, actual)[0] == cls


def test_tick_and_id_are_deterministic_and_clock_free():
    assert sp.tick_of("2026-09-20") == sp.tick_of("2026-09-19") + 1
    assert sp.proposal_id("2026-09-20", "hunt_config.intervals.crypto.count") == \
        "AP-2026-09-20-hunt-config-intervals-crypto-count"
    src = (REPO / "adaptive_apex" / "research" / "shadow_proposals.py").read_text(encoding="utf-8")
    assert "date.today" not in src and "datetime.now" not in src and "import random" not in src


# ------------------------------------------------------------ planted pass

def _plant_root(tmp_path, *, starve_day: str, flow_day: str):
    """A root whose ledgers read STARVING on `starve_day` (0 passes in the
    window, 30 failures) and FLOWING on `flow_day` (2 passes that day)."""
    root = tmp_path / "root"
    ls = root / "data" / "loop_state"
    ls.mkdir(parents=True)
    # A FLOWING run before the starvation (2 passes eight days before it,
    # so the 7-day windows ending five days before `starve_day` read
    # FLOWING), then a day nothing was judged (IDLE), then the starvation
    # day itself: the chain the no-change head is fitted on has a sticky
    # FLOWING row, so the 7-day-ahead point from STARVING is FLOWING —
    # and at the horizon the funnel reads FLOWING: AS_EXPECTED.
    import datetime as _dt
    sd = _dt.date.fromisoformat(starve_day)
    prior = (sd - _dt.timedelta(days=8)).isoformat()
    passes = [{"strategy_id": f"S-{i}", "run_on": "2026-08-30"} for i in range(3)]
    passes += [{"strategy_id": f"S-P{i}", "run_on": prior} for i in range(2)]
    passes += [{"strategy_id": f"S-F{i}", "run_on": flow_day} for i in range(2)]
    fails = [{"strategy_id": f"X-{i}", "run_on": starve_day,
              "g1_doors": {"sample_sufficiency": "FAILED"}} for i in range(30)]
    fails += [{"strategy_id": f"W-{i}", "run_on": prior,
               "g1_doors": {"cost_speed_limit": "FAILED"}} for i in range(25)]
    fails += [{"strategy_id": f"Y-{i}", "run_on": flow_day,
               "g1_doors": {"sample_sufficiency": "FAILED"}} for i in range(25)]
    prog = [{"cell": f"BTC-USD.CC|macd|@15m|{starve_day}",
             "outcome": "toll gate: -5.0bps/trip < 1.0x cost 160bps"}] * 10
    (ls / "bg_passes.jsonl").write_text("\n".join(json.dumps(r) for r in passes) + "\n",
                                        encoding="utf-8")
    (ls / "bg_failures.jsonl").write_text("\n".join(json.dumps(r) for r in fails) + "\n",
                                          encoding="utf-8")
    (ls / "bg_progress.jsonl").write_text("\n".join(json.dumps(r) for r in prog) + "\n",
                                          encoding="utf-8")
    return root


def test_planted_pass_the_seam_raises_holds_records_the_refusal_and_scores(tmp_path):
    root = _plant_root(tmp_path, starve_day="2026-09-20", flow_day="2026-09-27")
    rec = root / sp.RECORD_REL
    plan = _plan(**{"crypto@15m": (31_000, 0, 32), "crypto@1h": (30_000, 0, 32),
                    "crypto@1d": (8_000, 0, 40)})
    from adaptive_apex.health.creation_funnel import measure_creation_funnel
    f0 = measure_creation_funnel(str(root), "2026-09-20")
    assert f0["state"] == S
    # sweep 1: starving -> raised
    s1 = sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-20", tick_ordinal=1)
    c1 = s1.step(funnel=f0, plan=plan, hunt_config=HUNT)
    pid = "AP-2026-09-20-hunt-config-intervals-crypto-count"
    assert c1["raised_now"] == [pid] and c1["totals"]["open"] == 1
    rows = sp._jsonl(rec)
    kinds = [r["kind"] for r in rows]
    assert kinds == ["raised", "considered", "campaign"]
    assert [r["seq"] for r in rows] == [1, 2, 3]
    raised = rows[0]
    assert raised["environment"] == "SHADOW" and raised["stage"] == 1
    assert raised["authority_held"] == "A1"
    assert raised["horizon_on"] == "2026-09-27" and raised["horizon_tick"] == raised["tick"] + 7
    nc = raised["forecasts"]["no_change"]
    assert set(nc["probs"]) == set(sp.STATES) and nc["pool_probs"] == sp.uniform()
    assert nc["today_state"] == S
    assert "scored_only_if" in raised["forecasts"]["if_applied"]
    assert "unmeasurable" in raised["their_route"]
    assert pid in raised["how_to_decide"]
    # sweep 2, same day, still starving: not re-raised, the open id named
    s2 = sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-20", tick_ordinal=1)
    c2 = s2.step(funnel=f0, plan=plan, hunt_config=HUNT)
    assert c2["raised_now"] == []
    cons = [r for r in sp._jsonl(rec) if r["kind"] == "considered"][-1]
    assert cons["not_raised_open"][0]["open_proposal"] == pid
    # the human applies by hand before the horizon
    dec = _script("proposal_decide")
    row = dec.decide(rec, proposal_id=pid, disposition="applied", by="Hussain",
                     on="2026-09-22", note="hunt_config.yaml crypto -> [1d,8h,4h], commit abc")
    assert row["disposition"] == sp.APPLIED_BY_HAND and row["before_horizon"] is True
    # a day before the horizon: nothing resolves
    s3 = sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-26", tick_ordinal=2)
    c3 = s3.step(funnel=measure_creation_funnel(str(root), "2026-09-26"), plan=plan,
                 hunt_config=HUNT)
    assert c3["resolved_now"] == []
    # the horizon: FLOWING; the gate refuses at A1; both heads score
    f7 = measure_creation_funnel(str(root), "2026-09-27")
    assert f7["state"] == F and f7["passes_in_window"] == 2
    s4 = sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-27", tick_ordinal=3)
    c4 = s4.step(funnel=f7, plan=plan, hunt_config=HUNT)
    assert c4["resolved_now"] == [pid] and c4["totals"]["open"] == 0
    rows = sp._jsonl(rec)
    off = [r for r in rows if r["kind"] == "offered"][-1]
    assert off["event"] == ADAPTIVE_PROPOSAL_REFUSED and off["applied"] is False
    assert off["authority_held"] == "A1" and "A4 is required" in off["refusal_reason"]
    assert off["record_fields"] == {"adaptive_proposal_id": pid, "adaptive_applied": False}
    res = [r for r in rows if r["kind"] == "resolved"][-1]
    sc = res["scores"]
    assert sc["no_change"]["actual"] == F and sc["no_change"]["brier"] is not None
    assert sc["no_change"]["pool_brier"] == pytest.approx(2 / 3)
    assert raised["forecasts"]["no_change"]["point"] == F      # the sticky FLOWING row
    assert sc["no_change"]["class"] == sp.AS_EXPECTED
    assert sc["if_applied"]["class"] == sp.AS_EXPECTED         # 2 passes >= the floor
    assert sc["if_applied"]["passes_floor"] == raised["forecasts"]["if_applied"]["passes_floor"]
    assert sc["if_applied"]["applied_on"] == "2026-09-22"
    assert res["human_decision"] == sp.APPLIED_BY_HAND
    rep = sp.record_report(rec)
    assert rep["totals"]["refused_by_gate"] == 1 and rep["totals"]["applied_by_gate"] == 0
    assert rep["totals"]["decided_by_hand"][sp.APPLIED_BY_HAND] == 1
    assert rep["skill"]["n_scored"] == 1 and rep["open"] == []
    assert sp.past_horizon_unresolved(rep, "2026-10-01") == []
    # deciding a resolved proposal is refused
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id=pid, disposition="refused", by="Hussain",
                   on="2026-09-28", note="late")


def test_refused_by_hand_and_late_decisions_leave_if_applied_unresolvable(tmp_path):
    root = _plant_root(tmp_path, starve_day="2026-09-20", flow_day="2026-09-27")
    rec = root / sp.RECORD_REL
    plan = _plan(**{"crypto@15m": (31_000, 0, 32), "crypto@1d": (8_000, 0, 40)})
    from adaptive_apex.health.creation_funnel import measure_creation_funnel
    dec = _script("proposal_decide")
    sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-20").step(
        funnel=measure_creation_funnel(str(root), "2026-09-20"), plan=plan, hunt_config=HUNT)
    pid = "AP-2026-09-20-hunt-config-intervals-crypto-count"
    dec.decide(rec, proposal_id=pid, disposition="refused", by="Hussain",
               on="2026-09-21", note="keep the arms open")
    sp.ShadowProposalSeam(rec, root=root, run_on="2026-09-27").step(
        funnel=measure_creation_funnel(str(root), "2026-09-27"), plan=plan, hunt_config=HUNT)
    res = [r for r in sp._jsonl(rec) if r["kind"] == "resolved"][-1]
    assert res["scores"]["if_applied"]["class"] == sp.UNRESOLVABLE
    assert "refused_by_hand" in res["scores"]["if_applied"]["why"]
    assert res["scores"]["no_change"]["brier"] is not None      # still scored
    # a proposal never decided: UNRESOLVABLE with the counterfactual reason
    rep = sp.record_report(rec)
    assert rep["classes"]["if_applied"] == {sp.UNRESOLVABLE: 1}
    # past-horizon detection when the loop has not swept
    root2 = _plant_root(tmp_path / "b", starve_day="2026-09-20", flow_day="2026-09-27")
    rec2 = root2 / sp.RECORD_REL
    sp.ShadowProposalSeam(rec2, root=root2, run_on="2026-09-20").step(
        funnel=measure_creation_funnel(str(root2), "2026-09-20"), plan=plan, hunt_config=HUNT)
    assert sp.past_horizon_unresolved(sp.record_report(rec2), "2026-10-05") == [pid]
    assert sp.past_horizon_unresolved(sp.record_report(rec2), "2026-09-25") == []


def test_decide_refuses_unknown_duplicate_blank_and_bad_inputs(tmp_path):
    dec = _script("proposal_decide")
    rec = tmp_path / "r.jsonl"
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id="AP-x", disposition="applied", by="H", on="2026-09-20", note="n")
    sp._append(rec, {"kind": "raised", "seq": 1, "proposal_id": "AP-x",
                     "horizon_on": "2026-09-27"})
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id="AP-x", disposition="maybe", by="H", on="2026-09-20", note="n")
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id="AP-x", disposition="applied", by=" ", on="2026-09-20", note="n")
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id="AP-x", disposition="applied", by="H", on="2026-09-20", note=" ")
    row = dec.decide(rec, proposal_id="AP-x", disposition="applied", by="H",
                     on="2026-09-30", note="late act")
    assert row["before_horizon"] is False
    with pytest.raises(sp.ShadowProposalMisuse):
        dec.decide(rec, proposal_id="AP-x", disposition="refused", by="H", on="2026-10-01", note="again")
    assert dec.main(["--record", str(rec), "--list"]) == 0


# ------------------------------------------------------------------ wiring

def test_the_loop_the_nightly_and_the_mc_are_wired():
    loop = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "spx.ShadowProposalSeam(" in loop and "_seam.step(funnel=_funnel, plan=_plan, hunt_config=hunt)" in loop
    assert loop.index("shadow proposals (item 3)") > loop.index("cell predictions sweep end")
    night = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "ADAPTIVE PROPOSALS (item 3)" in night
    block = night.split("_shadow_proposals")[1]
    assert 'outcome="SKIPPED"' in block and '"RED" if t["applied_by_gate"]' in block
    mc = (REPO / "scripts" / "mc_shadow_proposals.py").read_text(encoding="utf-8")
    assert "HARNESS DEFECT 2" in mc and "names_winner" in mc
    assert 'shipped = f"markov_{sp.HISTORY_DAYS}"' in mc
    audit = _script("mc_learning_wire_audit")
    files = [REPO / "scripts" / "loop_background.py",
             REPO / "adaptive_apex" / "research" / "shadow_proposals.py"]
    assert audit.stub_calls(files) == []

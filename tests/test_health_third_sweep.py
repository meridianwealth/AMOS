"""Third wiring sweep: provisional XmR limits (Wheeler trial limits),
snapshot liveness, and verified-precondition stage evaluation — each
break-tested: the mechanism must FIRE on its planted defect, and the
inverse control must hold."""

import json
import os

import pytest

from adaptive_apex.health.checkers.alive import AliveBaselines
from adaptive_apex.health.checkers.productive import (
    BASELINE_FLOOR, ControlChart, PROVISIONAL_FLOOR)
from adaptive_apex.health.monitors import (
    AMBER, GREEN, RED, SKIPPED, MonitorContext, build_registry,
    coverage_of, run_all, t2_live_reached)


def _ctx(tmp_path, root=None):
    return MonitorContext(run_on="2026-09-07", now=1.799e9,
                          root=str(root or tmp_path),
                          health_root=str(tmp_path / "health"))


def _write_json(root, rel, obj):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


REG = build_registry()


# ---- provisional XmR limits ------------------------------------------------

def test_chart_evaluates_provisionally_at_six_not_five():
    ch5 = ControlChart("s", "m", baseline=[1.0, 1.1, 0.9, 1.0, 1.05])
    assert ch5.limits() is None and ch5.tier == "UNMEASURED"
    ch6 = ControlChart("s", "m", baseline=[1.0, 1.1, 0.9, 1.0, 1.05, 0.95])
    assert ch6.limits() is not None and ch6.tier == "PROVISIONAL"
    r = ch6.point("2026-09-07", 50.0, 30, "Judge gates 1–5")
    assert r.outcome == "AMBER" and "PROVISIONAL" in r.detail


def test_firm_tier_at_twenty_drops_the_flag():
    ch = ControlChart("s", "m", baseline=[1.0 + 0.01 * i for i in range(25)])
    assert ch.tier == "FIRM"
    r = ch.point("2026-09-07", 1.1, 30, "Judge gates 1–5")
    assert "PROVISIONAL" not in r.detail


def test_xmr_limits_use_moving_range_not_pstdev():
    # A steady trend has large pstdev but small moving ranges: XmR limits
    # must hug the trend's step size, not the spread of the whole series.
    xs = [float(i) for i in range(10)]     # mR-bar = 1.0
    ch = ControlChart("s", "m", baseline=xs)
    lo, hi = ch.limits()
    assert hi - lo == pytest.approx(2 * 2.66 * 1.0)


def test_alive_provisional_deadline_evaluates_and_says_so(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    for i in range(6):
        b.record("s", 1.0 + 0.1 * (i % 2))
    assert b.deadline("s") is not None and b.tier("s") == "PROVISIONAL"
    for i in range(14):
        b.record("s", 1.0 + 0.1 * (i % 2))
    assert b.tier("s") == "FIRM"


def test_zero_dispersion_baseline_yields_no_deadline(tmp_path):
    # Several same-day probes all reading age ~0 must not create a
    # hair-trigger zero-width deadline (the run's own false ambers,
    # 2026-09-07): no observed variation -> still measuring.
    b = AliveBaselines(root=str(tmp_path))
    for _ in range(10):
        b.record("s", 0.0)
    assert b.deadline("s") is None


def test_c7_distinct_ticks_same_day_do_not_fire(tmp_path):
    rows = [{"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01-focus-p1", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01"},
            {"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01b-focus-p1", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01"}]
    p = tmp_path / "data" / "prospecting"
    os.makedirs(p, exist_ok=True)
    with open(p / "fabric_ledger.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    assert REG["Q7.C1"](_ctx(tmp_path)).outcome == GREEN


# ---- stage evaluation: absence judged, both directions ---------------------

def test_t2_not_reached_verdict_from_real_repo(tmp_path):
    reached, basis = t2_live_reached(_ctx(tmp_path, root="."))
    assert reached is False and "holding" in basis.lower()


def test_stage_monitor_green_when_correctly_absent(tmp_path):
    _write_json(tmp_path, "data/tester/t2_status.json", {
        "as_of": "2026-09-07",
        "status": {"S1": {"state": "HOLDING_AT_T1", "why": "n=0"}}})
    res = REG["Q36.C1"](_ctx(tmp_path))
    assert res.outcome == GREEN and "correctly absent" in res.detail


def test_stage_monitor_fires_when_store_is_owed(tmp_path):
    # Planted: a strategy PROMOTED past T1 with no twin records on disk —
    # the absence is now a defect, not a stage.
    _write_json(tmp_path, "data/tester/t2_status.json", {
        "as_of": "2026-09-07",
        "status": {"S1": {"state": "PROMOTED", "why": "gate passed"}}})
    res = REG["Q36.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "OWED" in res.detail


def test_stage_monitor_stays_named_when_precondition_unreadable(tmp_path):
    res = REG["Q36.C1"](_ctx(tmp_path))    # no t2_status at all
    assert res.outcome == SKIPPED and "precondition unreadable" in res.detail


def test_c7_fires_on_two_focus_decisions_same_patch_same_tick(tmp_path):
    # Same tick prefix (no within-day suffix) twice = a genuine breach;
    # distinct suffixes ('2026-09-01' vs '2026-09-01b') are distinct
    # ticks and must NOT fire — the check's own first false alarm.
    rows = [{"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01-focus-p1", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01"},
            {"event": "FOCUS_DECISION", "ev_basis": "x",
             "entry_id": "2026-09-01-focus-p1", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01"}]
    p = tmp_path / "data" / "prospecting"
    os.makedirs(p, exist_ok=True)
    with open(p / "fabric_ledger.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    res = REG["Q7.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "one level per tick" in res.detail


def test_snapshot_grounded_fires_on_missing_provenance(tmp_path):
    _write_json(tmp_path, "data/prospecting/crowding_gate.json", {
        "passed": True, "worlds": {"A": 0}, "seed_base": None})
    res = REG["Q10.G1"](_ctx(tmp_path))
    assert res.outcome == RED and "seed_base" in res.detail


def test_harness_grounds_itself(tmp_path):
    hdir = tmp_path / "health"
    os.makedirs(hdir, exist_ok=True)
    with open(hdir / "harness_ledger.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_on": "2026-09-07", "inputs_note": ""}) + "\n")
    res = REG["Q50.G1"](_ctx(tmp_path))
    assert res.outcome == RED and "hallucinating" in res.detail


def test_lineage_starvation_is_amber_not_neutral(tmp_path):
    res = REG["Q48.C1"](_ctx(tmp_path))
    assert res.outcome == AMBER and "starving" in res.detail


# ---- the headline --------------------------------------------------------

def test_all_200_evaluate_on_the_real_repo(tmp_path):
    results = run_all(_ctx(tmp_path, root="."))
    cov = coverage_of(results)
    assert cov["wired"] == 201    # 200 bank + Q1.C2 (addendum 210)
    assert cov["unnamed_skips"] == 0
    # In the isolated health root, only two skip classes are legitimate:
    # baseline-dependent monitors (fresh baselines) and the harness's own
    # run-order artifacts (drill receipt / self-test ladder / tonight's
    # ledger), which the production run itself supplies before monitors.
    # A THIRD baseline-dependent skip class since F34 (2026-10-01, ledger
    # addendum 481): a cumulative or state-size metric is charted as its
    # daily INCREMENT, and an increment needs two level observations. On
    # its first night it names the second observation as the input it
    # waits on — which in a fresh health root is every such station. The
    # criterion is unchanged (no unnamed and no illegitimate skips); only
    # the enumeration of legitimate baseline wordings grew.
    RUN_SUPPLIED = ("drill receipt", "self-test", "harness ledger")
    leftovers = [r.qid for r in results if r.outcome == SKIPPED
                 and "deadline UNMEASURED" not in r.detail
                 and "limits UNMEASURED" not in r.detail
                 and "second level observation" not in r.detail
                 and not any(w in r.detail for w in RUN_SUPPLIED)]
    assert leftovers == [], leftovers
    # And against the PRODUCTION health root, where real runs have written
    # the drill receipts and ladder, the run-supplied three evaluate too.
    # I02 HC-BOUNDARY (2026-10-02): read-only. This context recorded a
    # 2027-epoch age into the LIVE baselines whenever a nightly had run since
    # the last suite; evaluating the estate must not make the test a sample.
    prod = MonitorContext(run_on="2026-09-07", now=1.799e9, root=".",
                          health_root="data/health", read_only=True)
    reg = build_registry()
    for qid in ("Q17.C1", "Q50.C1", "Q50.G1"):
        assert reg[qid](prod).outcome in (GREEN, AMBER, RED), qid
    # Q48.A1 has two legitimate prod states: AMBER while the lineage
    # recorder starves, or MEASURING (skip, n/6) once the loop probes
    # feed it — which they began doing 2026-09-08 (addendum 210). The
    # original pin assumed permanent starvation and broke the moment
    # the starvation ENDED, which is the system improving, not failing.
    r48 = reg["Q48.A1"](prod)
    assert (r48.outcome in (GREEN, AMBER, RED)
            or "deadline UNMEASURED" in r48.detail), r48.detail

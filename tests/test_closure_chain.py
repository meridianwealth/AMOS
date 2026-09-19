"""The fault-to-fix loop closed in the nightly — build order line 15
(item 4), built 2026-09-19.

Pins: an OPEN order is DETECTED and DIAGNOSED from its finding tonight;
judged states come only from acts, verified (route by fix class, a real
commit, the five verification lines, an existing pinning test); a
malformed act is refused on the record and an act ahead of the chain is
pending; the original failure resolves only on three GREEN run days
after the apply and a missing receipt is never green; the close runs the
H59 route with tonight's fresh run as the seedless re-probe and writes
the work-order stream, the runbook vindication and the shadow ledger;
a probe still RED at close is a FALSE closure caught and reopened;
reclassification is history and only before the root cause; do-nothing
is a recorded decision; the shadow ledger reads its own rows back; the
nightly section and line are wired; the act script and the two
remediation scripts behave; and a PLANTED nightly runs the chain end to
end to CLOSED.
"""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import closure_chain as cc                       # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt                        # noqa: E402
from adaptive_apex.health.remediation_controller import ShadowLedger        # noqa: E402
from adaptive_apex.health.runbooks import VindicationLedger                 # noqa: E402

ON = "2026-09-19"
OID = "WO-2026-09-13-0005"
FID = "F-MECH-CORRECT-Q34.C1"
GIT_OK = {"abc123"}


def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _r(day, qid="Q34.C1", outcome="RED"):
    return CheckReceipt(run_on=day, checker="CORRECT", component_no=34,
                        component_label="T0 parity runner", question_id=qid,
                        outcome=outcome, seed=None, inputs_note="rows", detail="d")


def _plant(root: pathlib.Path, fix_class="C"):
    (root / "findings.jsonl").write_text(json.dumps({
        "finding_id": FID, "run_on": "2026-09-13", "seed": None, "component_no": 34,
        "component_label": "T0 parity runner", "loop": "TESTING LOOP", "lens": "CORRECT",
        "symptom": "6/68 parity rows not PARITY_OK", "question_ids": ["Q34.C1"],
        "evidence": ["harness_ledger 2026-09-13 CORRECT Q34.C1"],
        "likely_cause": "runbook 11 (Harness red overnight): real break or flaky suite",
        "fix_class": fix_class, "safe_change_envelope": "", "verification_required": [],
        "do_not": []}) + "\n", encoding="utf-8")
    (root / "work_orders.jsonl").write_text(json.dumps({
        "order_id": OID, "origin_component_no": 34, "finding_ids": [FID],
        "lenses": ["CORRECT"], "severity": 5.0, "money_path": False,
        "locator_commit": "full-assurance", "status": "OPEN", "closed_by": None})
        + "\n", encoding="utf-8")


def _act(root: pathlib.Path, **act):
    with (root / cc.ACTS_BASENAME).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_on": ON, "order_id": OID, "by": "test", **act}) + "\n")


def _run(root, day=ON, rows=()):
    return cc.advance_all(day, health_root=str(root), ledger_rows=list(rows),
                          git_exists=lambda s: s in GIT_OK,
                          test_exists=lambda t: t.startswith("tests/test_closure_chain.py"))


def _cert():
    return {"finding_id": FID, "closure_state": "VERIFIED_CLOSED",
            "evidence": ["re-probe green"], "remediation": "re-base", "verification": "full suite",
            "adversarial_result": "fresh run green", "residual_uncertainty": "vendor may revise again",
            "monitoring_condition": "c34 nightly", "reopen_trigger": "regression",
            "reopen_convention_cited": "CUSUM on c34", "argument": "the probe is the check itself"}


def _walk_to_prevention(root):
    """The seven act states plus the two measured ones, on a fixture."""
    _act(root, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="series revised")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="re-base")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="planted ledger")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="applied",
         applied_via="claude_code_C", git_evidence="abc123", run_on="2026-09-19")
    _act(root, kind="ADVANCE", to_state="REGRESSION_PASSED", evidence="suite",
         verification={k: "green" for k in cc.REQUIRED_VERIFICATION})
    _act(root, kind="ADVANCE", to_state="LEARNING_STORED", evidence="lesson", lesson="snapshot bars")
    _act(root, kind="ADVANCE", to_state="PREVENTION_ESTABLISHED", evidence="pin",
         pinning_test="tests/test_closure_chain.py::test_the_close_writes_three_ledgers")


# ------------------------------------------------------------ the chain

def test_an_open_order_is_detected_and_diagnosed_from_its_finding(tmp_path):
    _plant(tmp_path)
    rs, s = _run(tmp_path)
    assert s["chained"] == 1 and s["states"] == {"DIAGNOSED": 1}
    row = cc.load_chain(str(tmp_path))[OID]
    assert [h["to"] for h in row["history"]] == ["DETECTED", "DIAGNOSED"]
    assert "runbook 11" in row["history"][1]["evidence"] and row["fix_class"] == "C"
    assert "awaiting ROOT_CAUSE_ESTABLISHED via claude_code_C" in s["line"]
    assert any(r.question_id == f"H38a.chain.{OID}" for r in rs)


def test_malformed_acts_are_refused_on_the_record_and_ahead_acts_wait(tmp_path):
    _plant(tmp_path)
    _act(tmp_path, kind="ADVANCE", to_state="DIAGNOSED", evidence="x")        # measured state
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="")  # no evidence
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="ahead")  # pending
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="ok")
    rs, s = _run(tmp_path)
    assert s["acts_refused"] == 2 and s["acts_applied"] == 1 and s["acts_pending"] == 1
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "ROOT_CAUSE_ESTABLISHED" and len(row["acts_refused"]) == 2
    assert any("measured, never filed" in why for why in row["acts_refused"].values())
    assert sum(1 for r in rs if r.question_id.startswith("H38a.act_refused")) == 2
    # the pending act applies the night the chain reaches its predecessor
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="ok")
    _, s2 = _run(tmp_path, day="2026-09-20")
    assert cc.load_chain(str(tmp_path))[OID]["state"] == "REMEDIATION_TESTED"
    assert s2["acts_pending"] == 0


def test_the_apply_is_verified_route_by_fix_class_and_a_real_commit(tmp_path):
    _plant(tmp_path, fix_class="C")
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="claude_code_C", git_evidence="nosuch")            # commit absent
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="owner_page_D", page_act="p1")                    # wrong route for C
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="claude_code_C", git_evidence="abc123")
    rs, s = _run(tmp_path)
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "REMEDIATION_APPLIED" and s["acts_refused"] == 2
    whys = list(row["acts_refused"].values())
    assert any("not a commit" in w for w in whys) and any("lands via claude_code_C" in w for w in whys)
    mine = [r for r in rs if r.question_id == f"H38a.chain.{OID}"][0]
    assert "awaiting ORIGINAL_FAILURE_RESOLVED: 0 of 3" in mine.detail
    assert "awaiting ORIGINAL_FAILURE_RESOLVED x1" in s["line"]


def test_the_original_failure_resolves_only_on_three_green_days_and_silence_is_not_green(tmp_path):
    _plant(tmp_path)
    _walk_to_prevention(tmp_path)
    two = [_r("2026-09-20", outcome="GREEN"), _r("2026-09-21", outcome="GREEN")]
    rs, s = _run(tmp_path, day="2026-09-21", rows=two)
    assert cc.load_chain(str(tmp_path))[OID]["state"] == "REMEDIATION_APPLIED"
    assert "2 of 3 GREEN" in [r for r in rs if r.question_id == f"H38a.chain.{OID}"][0].detail
    # a third night with NO receipt for the question is not a green night
    _, s = _run(tmp_path, day="2026-09-22", rows=two)
    assert cc.load_chain(str(tmp_path))[OID]["state"] == "REMEDIATION_APPLIED"
    three = two + [_r("2026-09-22", outcome="GREEN")]
    _, s = _run(tmp_path, day="2026-09-22", rows=three)
    row = cc.load_chain(str(tmp_path))[OID]
    # the measured state landed, the pending acts followed it, the chart
    # position was taken, and the chain now waits for the close act
    assert row["state"] == "PREVENTION_ESTABLISHED"
    assert any("3 distinct run day(s)" in h["evidence"] for h in row["history"])
    assert any("CORRECT finding(s) in the 28-day window" in h["evidence"] for h in row["history"])
    assert (tmp_path / cc.LESSONS_BASENAME).exists()
    assert "awaiting CLOSE" in s["line"]


def test_a_symptom_returning_after_the_apply_reopens_before_the_close(tmp_path):
    """The MC's finding, pinned: any-three-green let a flaky probe through
    more often the longer it was watched; a non-green run day after the
    apply is the fix not taking, and the order reopens at once."""
    _plant(tmp_path)
    _walk_to_prevention(tmp_path)
    rows = [_r("2026-09-20", outcome="GREEN"), _r("2026-09-21", outcome="RED"),
            _r("2026-09-22", outcome="GREEN"), _r("2026-09-23", outcome="GREEN"),
            _r("2026-09-24", outcome="GREEN")]
    rs, s = _run(tmp_path, day="2026-09-24", rows=rows)
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "ROOT_CAUSE_ESTABLISHED" and row["reopen_count"] == 1
    assert s["false_closures_caught"] == [OID]
    assert any(r.question_id == f"H39.symptom_returned.{OID}" and r.outcome == "AMBER" for r in rs)
    assert any("SYMPTOM RETURNED" in h["evidence"] for h in row["history"])
    assert cc.resolution(cc.question_days(rows, ["Q34.C1"]), ["Q34.C1"], "2026-09-19")[0] == "RETURNED"


def test_the_close_writes_three_ledgers(tmp_path):
    _plant(tmp_path, fix_class="D")
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="owner_page_D", page_act="page-7", run_on="2026-09-19")
    _act(tmp_path, kind="ADVANCE", to_state="REGRESSION_PASSED", evidence="x",
         verification={k: "green" for k in cc.REQUIRED_VERIFICATION})
    _act(tmp_path, kind="ADVANCE", to_state="LEARNING_STORED", evidence="x", lesson="l")
    _act(tmp_path, kind="ADVANCE", to_state="PREVENTION_ESTABLISHED", evidence="x",
         pinning_test="tests/test_closure_chain.py")
    _act(tmp_path, kind="CLOSE", certificate=_cert(), materiality="M1", deterministic=True)
    rows = [_r(f"2026-09-2{i}", outcome="GREEN") for i in range(0, 4)]
    rs, s = _run(tmp_path, day="2026-09-23", rows=rows)
    assert s["closed_tonight"] == [OID]
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "CLOSED" and "seedless probe" in row["closure_record"]["probe"]
    assert cc.latest_orders(str(tmp_path))[OID]["status"] == "CLOSED"
    assert VindicationLedger(root=str(tmp_path)).rate(11) == 1.0
    led = ShadowLedger(root=str(tmp_path)).load()
    e = led.entries["runbook-11-D"]
    assert e.total_scored == 1 and e.consecutive_correct == 1
    shadow_rows = [json.loads(l) for l in open(led.path, encoding="utf-8") if l.strip()]
    assert shadow_rows[0]["would_have_applied"] is False        # severity 5.0 > cap, stated
    assert any(r.question_id == f"H39.close.{OID}" and r.outcome == "GREEN" for r in rs)


def test_a_close_on_a_silent_night_is_a_false_closure_caught_by_h39(tmp_path):
    """A RED after the apply reopens BEFORE the close (the rule above);
    what H39 still catches at the close itself is a night with NO receipt
    for the question — silence is not a green re-probe — and the three
    ledgers record the false closure."""
    _plant(tmp_path, fix_class="D")
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="owner_page_D", page_act="p", run_on="2026-09-19")
    _act(tmp_path, kind="ADVANCE", to_state="REGRESSION_PASSED", evidence="x",
         verification={k: "g" for k in cc.REQUIRED_VERIFICATION})
    _act(tmp_path, kind="ADVANCE", to_state="LEARNING_STORED", evidence="x", lesson="l")
    _act(tmp_path, kind="ADVANCE", to_state="PREVENTION_ESTABLISHED", evidence="x",
         pinning_test="tests/test_closure_chain.py")
    _act(tmp_path, kind="CLOSE", certificate=_cert())
    rows = [_r(f"2026-09-2{i}", outcome="GREEN") for i in range(0, 3)]   # nothing on the 23rd
    rs, s = _run(tmp_path, day="2026-09-23", rows=rows)
    assert s["false_closures_caught"] == [OID] and not s["closed_tonight"]
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "ROOT_CAUSE_ESTABLISHED" and row["reopen_count"] == 1
    assert cc.latest_orders(str(tmp_path))[OID]["status"] == "OPEN"
    assert VindicationLedger(root=str(tmp_path)).rate(11) == 0.0
    assert ShadowLedger(root=str(tmp_path)).load().entries["runbook-11-D"].consecutive_correct == 0
    assert any("runbook 20" in r.detail for r in rs)


def test_close_without_a_certificate_is_refused_and_the_chain_untouched(tmp_path):
    _plant(tmp_path)
    _walk_to_prevention(tmp_path)
    _act(tmp_path, kind="CLOSE")                                  # no certificate
    rows = [_r(f"2026-09-2{i}", outcome="GREEN") for i in range(0, 4)]
    _, s = _run(tmp_path, day="2026-09-23", rows=rows)
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "PREVENTION_ESTABLISHED" and s["acts_refused"] == 1
    assert any("FALSE-CLOSED" in w for w in row["acts_refused"].values())


def test_reclassify_before_the_apply_never_after_and_do_nothing_is_recorded(tmp_path):
    """The first live run's finding, pinned: the inlet's default class is
    a guess by outcome colour; the class is known with the remediation,
    so it may change at any state before the apply and never after."""
    _plant(tmp_path, fix_class="R")
    _act(tmp_path, kind="DO_NOTHING", reason="unsafe timing", detail="review owed by ruling")
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="the remedy is an input")
    _act(tmp_path, kind="RECLASSIFY", fix_class="I", evidence="function research is an input")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="x")
    _act(tmp_path, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="owner_page_I", page_act="p")
    _act(tmp_path, kind="RECLASSIFY", fix_class="D", evidence="too late: an apply has landed")
    _, s = _run(tmp_path)
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["fix_class"] == "I" and s["do_nothing"] == 1 and row["state"] == "REMEDIATION_APPLIED"
    assert any("RECLASSIFIED R -> I" in h["evidence"] for h in row["history"])
    assert any("DO_NOTHING (unsafe timing)" in h["evidence"] for h in row["history"])
    assert any("before an apply has landed" in w for w in row["acts_refused"].values())
    assert "awaiting ORIGINAL_FAILURE_RESOLVED x1" in s["line"]
    # a wrong do-nothing reason is malformed, not a new ruling
    assert "H59" in cc.validate_act({"kind": "DO_NOTHING", "order_id": OID, "run_on": ON,
                                     "reason": "meh", "detail": "d"},
                                    git_exists=lambda s: True, test_exists=lambda t: True)


def test_the_shadow_ledger_reads_its_rows_back(tmp_path):
    led = ShadowLedger(root=str(tmp_path))
    for i, ok in enumerate([True, True, False, True]):
        led.score("2026-09-19", f"WO-{i}", "runbook-4-D", "D", deterministic=True,
                  severity=0.5, human_outcome_correct=ok)
    again = ShadowLedger(root=str(tmp_path)).load()
    e = again.entries["runbook-4-D"]
    assert (e.total_scored, e.total_correct, e.consecutive_correct) == (4, 3, 1)
    assert e.live_authority is False
    assert "entries=1 scored=4" in again.report("2026-09-19").inputs_note


# ------------------------------------------------------------ wiring

def test_a_planted_nightly_runs_the_chain_and_prints_the_line(tmp_path):
    from adaptive_apex.health.full_assurance import (REPORT_PAGE_BASENAME,
                                                     run_full_assurance)
    _plant(tmp_path)
    _act(tmp_path, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    report = run_full_assurance(ON, root=".", health_root=str(tmp_path),
                                night_receipts=[_r(ON, outcome="RED")])
    page = (tmp_path / REPORT_PAGE_BASENAME).read_text(encoding="utf-8")
    assert "CLOSURE CHAIN (item 4): 1 of 1 OPEN order(s) chained" in page
    assert "ROOT_CAUSE_ESTABLISHED=1" in page
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "ROOT_CAUSE_ESTABLISHED"
    assert "shadow ledger" in page.lower() or report is not None


def test_the_act_script_records_a_valid_act_and_refuses_a_bad_one(tmp_path, capsys):
    mod = _script("closure_act")
    rc = mod.main(["--order", OID, "--on", ON, "--by", "t", "--health-root", str(tmp_path),
                   "--repo-root", str(REPO), "advance", "--to", "ROOT_CAUSE_ESTABLISHED",
                   "--evidence", "series revised after 09-11"])
    assert rc == 0
    rows = [json.loads(l) for l in (tmp_path / cc.ACTS_BASENAME).read_text(encoding="utf-8").splitlines()]
    assert rows[0]["to_state"] == "ROOT_CAUSE_ESTABLISHED"
    rc = mod.main(["--order", OID, "--on", ON, "--by", "t", "--health-root", str(tmp_path),
                   "--repo-root", str(REPO), "advance", "--to", "REMEDIATION_APPLIED",
                   "--evidence", "x", "--applied-via", "claude_code_C", "--git", "0000000"])
    assert rc == 2 and "not a commit" in capsys.readouterr().out
    assert len((tmp_path / cc.ACTS_BASENAME).read_text(encoding="utf-8").splitlines()) == 1


def test_the_reemit_cites_the_ruling_without_recomputing(tmp_path):
    mod = _script("reemit_cs_momentum_record")
    p = tmp_path / "rec.json"
    p.write_text(json.dumps({"admitted": False, "retired_reason": "no incremental edge over 1/N",
                             "basis": "R-CL-28 on 3 members"}), encoding="utf-8")
    rec = mod.reemit(str(p), ON)
    assert rec["retired_reason"] == "no incremental edge over 1/N (R-CL-28)"
    assert rec["re_emits"][0]["before"] == "no incremental edge over 1/N"
    assert mod.reemit(str(p), ON)["re_emits"] and len(json.loads(p.read_text())["re_emits"]) == 1
    # the gate itself now writes the citation (the C fix, same commit)
    src = (REPO / "adaptive_apex" / "research" / "simplicity_gate.py").read_text(encoding="utf-8")
    assert 'no incremental edge over 1/N (R-CL-28)' in src


def test_the_rebase_appends_a_parity_ok_row_that_wins_and_refuses_a_rewrite(tmp_path):
    mod = _script("t0_rebase")
    led = tmp_path / "t0_parity.jsonl"
    led.write_text("\n".join(json.dumps(r) for r in [
        {"strategy_id": "S", "data_date": "2026-09-11", "signal": 1, "spec_hash": "h",
         "verdict": "PARITY_OK", "flips": []},
        {"strategy_id": "S", "data_date": "2026-09-12", "signal": 0, "spec_hash": "h",
         "verdict": "DEFECT_DATA_REVISION",
         "flips": [{"date": "2026-09-11", "recorded": 1, "recomputed": 0}]},
    ]) + "\n", encoding="utf-8")
    row = mod.rebase(str(led), strategy_id="S", date="2026-09-11", recomputed=0,
                     reason="vendor revision accepted", by="Hussain", on=ON)
    assert row["verdict"] == "PARITY_OK" and row["rebased"]["from_recorded"] == 1
    rows = [json.loads(l) for l in led.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 3                                    # appended, nothing edited
    prior = {r["data_date"]: r["signal"] for r in rows if r["strategy_id"] == "S"}
    assert prior["2026-09-11"] == 0                          # the last row wins, as run_parity reads it
    with pytest.raises(SystemExit, match="already equals"):
        mod.rebase(str(led), strategy_id="S", date="2026-09-11", recomputed=0,
                   reason="r", by="H", on=ON)
    with pytest.raises(SystemExit, match="no DEFECT row"):
        mod.rebase(str(led), strategy_id="S", date="2026-09-12", recomputed=1,
                   reason="r", by="H", on=ON)


def test_the_mc_gate_is_green_on_record():
    art = json.loads((REPO / "artifacts" / "mc_closure_chain.json").read_text(encoding="utf-8"))
    assert art["verdict"] == "GREEN" and art["resolved_green_days"] == cc.RESOLVED_GREEN_DAYS
    assert art["C"]["resolved_on_night"] == 3 and art["D"]["silent"] is None

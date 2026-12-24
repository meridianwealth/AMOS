"""F294 / CL-1284: the closure chain's fresh-seed re-probe re-ran nothing.

On a CLOSE act `closure_chain.advance_all` handed `close_with_certificate`
`reprobe=lambda _seed, g=green: g` and `fresh_seed = int(run_on)`: the seed
reached no test, and a SEEDED order's closure record said "fresh seed
<the run day>" although no probe ever ran on it. H39(a) asks for a re-run
of the original failing probe on a FRESH seed.

The re-probe of a seeded order is now tonight's seeded run, read from
tonight's receipts: the seed each receipt carried is the fresh seed, it is
named in the closure record, a receipt seed equal to the original (a
memorised seed) or a seedless receipt is NOT a fresh-seed re-probe and the
close waits (PENDING, an AMBER receipt), and a fresh-seeded RED still
reopens. A seedless order is unchanged: its re-probe is tonight's fresh
run and the record says "seedless probe".

PLANTS (red on the base 10d039ce4): the record names the receipt's seed;
a memorised seed does not close; a seedless receipt does not close a
seeded order; an original seed equal to the run-day integer no longer
crashes the night. TWINS (green on both): a seedless order closes as
before; a fresh-seeded RED is a false closure caught; a silent night is a
false closure caught.
"""

from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import closure_chain as cc                       # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt                        # noqa: E402

DAY = "2026-09-23"
OID = "WO-2026-09-13-0007"
FID = "F-MECH-CORRECT-Q17.C1.drill"
QID = "Q17.C1.drill"
ORIGINAL = 1791250201
GIT_OK = {"abc123"}


def _r(day, outcome="GREEN", seed=None):
    return CheckReceipt(run_on=day, checker="CORRECT", component_no=17,
                        component_label="data gate drill", question_id=QID,
                        outcome=outcome, seed=seed, inputs_note="defects=7", detail="d")


def _plant(root: pathlib.Path, seed=ORIGINAL):
    (root / "findings.jsonl").write_text(json.dumps({
        "finding_id": FID, "run_on": "2026-09-13", "seed": seed, "component_no": 17,
        "component_label": "data gate drill", "loop": "CREATION LOOP", "lens": "CORRECT",
        "symptom": "planted defects MISSED", "question_ids": [QID],
        "evidence": ["harness_ledger 2026-09-13 CORRECT Q17.C1.drill"],
        "likely_cause": "runbook 11 (Harness red overnight): real break or flaky suite",
        "fix_class": "D", "safe_change_envelope": "", "verification_required": [],
        "do_not": []}) + "\n", encoding="utf-8")
    (root / "work_orders.jsonl").write_text(json.dumps({
        "order_id": OID, "origin_component_no": 17, "finding_ids": [FID],
        "lenses": ["CORRECT"], "severity": 5.0, "money_path": False,
        "locator_commit": "full-assurance", "status": "OPEN", "closed_by": None})
        + "\n", encoding="utf-8")


def _act(root: pathlib.Path, **act):
    with (root / cc.ACTS_BASENAME).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_on": "2026-09-19", "order_id": OID, "by": "test", **act}) + "\n")


def _cert():
    return {"finding_id": FID, "closure_state": "VERIFIED_CLOSED",
            "evidence": ["re-probe green"], "remediation": "re-base", "verification": "full suite",
            "adversarial_result": "fresh run green", "residual_uncertainty": "none stated",
            "monitoring_condition": "c17 nightly", "reopen_trigger": "regression",
            "reopen_convention_cited": "CUSUM on c17", "argument": "the probe is the check itself"}


def _walk_and_close(root: pathlib.Path):
    _act(root, kind="ADVANCE", to_state="ROOT_CAUSE_ESTABLISHED", evidence="x")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_DETERMINED", evidence="x")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_TESTED", evidence="x")
    _act(root, kind="ADVANCE", to_state="REMEDIATION_APPLIED", evidence="x",
         applied_via="owner_page_D", page_act="page-7", run_on="2026-09-19")
    _act(root, kind="ADVANCE", to_state="REGRESSION_PASSED", evidence="x",
         verification={k: "green" for k in cc.REQUIRED_VERIFICATION})
    _act(root, kind="ADVANCE", to_state="LEARNING_STORED", evidence="x", lesson="l")
    _act(root, kind="ADVANCE", to_state="PREVENTION_ESTABLISHED", evidence="x",
         pinning_test="tests/test_f294_closure_reprobe.py")
    _act(root, kind="CLOSE", certificate=_cert(), materiality="M1", deterministic=True)


def _run(root, rows, day=DAY):
    return cc.advance_all(day, health_root=str(root), ledger_rows=list(rows),
                          git_exists=lambda s: s in GIT_OK,
                          test_exists=lambda t: t.startswith("tests/test_f294"))


def _greens_before():
    """Three fresh-seeded GREEN run days after the apply, before tonight."""
    return [_r(f"2026-09-2{i}", seed=1797000000 + i) for i in range(0, 3)]


# ------------------------------------------------------------ plants

def test_plant_the_closure_record_names_the_seed_tonights_receipt_ran_on(tmp_path):
    _plant(tmp_path)
    _walk_and_close(tmp_path)
    tonight = 1798079402
    rs, s = _run(tmp_path, _greens_before() + [_r(DAY, seed=tonight)])
    assert s["closed_tonight"] == [OID]
    probe = cc.load_chain(str(tmp_path))[OID]["closure_record"]["probe"]
    assert str(tonight) in probe and str(ORIGINAL) in probe
    assert "20260923" not in probe            # the run day reached no test


def test_plant_a_memorised_seed_does_not_close(tmp_path):
    _plant(tmp_path)
    _walk_and_close(tmp_path)
    rs, s = _run(tmp_path, _greens_before() + [_r(DAY, seed=ORIGINAL)])
    assert not s["closed_tonight"] and not s["false_closures_caught"]
    row = cc.load_chain(str(tmp_path))[OID]
    assert row["state"] == "PREVENTION_ESTABLISHED"
    assert cc.latest_orders(str(tmp_path))[OID]["status"] == "OPEN"
    assert s["acts_pending"] == 1
    amber = [r for r in rs if r.question_id == f"H39.reprobe_unexecuted.{OID}"]
    assert len(amber) == 1 and amber[0].outcome == "AMBER" and "original seed" in amber[0].detail


def test_plant_a_seedless_receipt_does_not_close_a_seeded_order(tmp_path):
    _plant(tmp_path)
    _walk_and_close(tmp_path)
    rs, s = _run(tmp_path, _greens_before() + [_r(DAY, seed=None)])
    assert not s["closed_tonight"] and not s["false_closures_caught"]
    assert cc.load_chain(str(tmp_path))[OID]["state"] == "PREVENTION_ESTABLISHED"
    amber = [r for r in rs if r.question_id == f"H39.reprobe_unexecuted.{OID}"]
    assert amber and "no seed" in amber[0].detail
    # the next night that does carry a fresh seed closes it
    rs2, s2 = _run(tmp_path, _greens_before() + [_r(DAY), _r("2026-09-24", seed=1798165802)],
                   day="2026-09-24")
    assert s2["closed_tonight"] == [OID]


def test_plant_an_original_seed_equal_to_the_run_day_does_not_crash_the_night(tmp_path):
    _plant(tmp_path, seed=20260923)
    _walk_and_close(tmp_path)
    rs, s = _run(tmp_path, _greens_before() + [_r(DAY, seed=1798079402)])
    assert s["closed_tonight"] == [OID]


# ------------------------------------------------------------ twins

def test_twin_a_seedless_order_closes_on_tonights_fresh_run(tmp_path):
    _plant(tmp_path, seed=None)
    _walk_and_close(tmp_path)
    rs, s = _run(tmp_path, _greens_before() + [_r(DAY, seed=None)])
    assert s["closed_tonight"] == [OID]
    assert "seedless probe" in cc.load_chain(str(tmp_path))[OID]["closure_record"]["probe"]


def test_twin_a_fresh_seeded_red_is_a_false_closure_caught(tmp_path):
    _plant(tmp_path)
    _walk_and_close(tmp_path)
    # tonight's fresh-seeded run is RED: the order reopens, it never closes
    rows = _greens_before() + [_r(DAY, outcome="RED", seed=1798079402)]
    rs, s = _run(tmp_path, rows)
    assert s["false_closures_caught"] == [OID] and not s["closed_tonight"]
    assert cc.load_chain(str(tmp_path))[OID]["state"] == "ROOT_CAUSE_ESTABLISHED"


def test_twin_a_silent_night_is_a_false_closure_caught(tmp_path):
    _plant(tmp_path)
    _walk_and_close(tmp_path)
    rs, s = _run(tmp_path, _greens_before())          # nothing on the 23rd
    assert s["false_closures_caught"] == [OID] and not s["closed_tonight"]

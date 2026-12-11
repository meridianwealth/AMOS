"""F246 / CL-1382 — an ADOPTED HC.* question on the CAPABILITY checker that reads
AMBER or RED files a finding, and so a work order (H34: CAPABILITY findings are
"work orders and owner asks only").

Before this row the inlet (`order_freshness.mechanical_receipt_keeps`) dropped
every CAPABILITY receipt except the H41 escalations, so `HC.fixloop.untaken`,
`HC.field_reach` and `HC.reach` read AMBER for weeks with finding_id None.

P1 (RED plant): three run days of an adopted HC.fixloop.untaken AMBER file ONE
finding, valid under finding.py's CAPABILITY rule (gap class + decision).
P1 twin (GREEN): the same nights carrying only a CAP.* gap-class receipt (the
700-finding storm the exclusion prevents) and a SHADOW-capped HC receipt file
nothing.
P2: every HC question a health module stamps on the CAPABILITY checker has an
H35 class registered at the inlet, so none files under the fallback.
"""
from __future__ import annotations

import re
from pathlib import Path

from adaptive_apex.health.finding import GAP_CLASSES
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.order_freshness import mechanical_receipt_keeps
from adaptive_apex.health.receipt_findings import mechanical_findings

ROOT = Path(__file__).resolve().parents[1]


def _r(qid, outcome, day, checker="CAPABILITY", detail="planted"):
    return CheckReceipt(run_on=day, checker=checker, component_no=50, component_label="Harness itself",
                        question_id=qid, outcome=outcome, seed=None, inputs_note="cl1382 plant",
                        detail=detail)


DAYS = ("2026-12-08", "2026-12-09", "2026-12-10")


def test_p1_an_adopted_capability_hc_amber_files_one_valid_finding_on_persistence():
    q = "HC.fixloop.untaken"
    hist = [_r(q, "AMBER", d) for d in DAYS[:2]]
    tonight = [_r(q, "AMBER", DAYS[2], detail="8 of the top 8 engineering rows waited over 7 days")]
    assert mechanical_receipt_keeps(tonight[0])
    found, tally = mechanical_findings(tonight, hist)
    assert len(found) == 1, tally
    f = found[0]
    assert f.lens == "CAPABILITY" and f.question_ids == [q]
    assert f.gap_class == "G5" and f.decision["choice"] == "fix"
    assert f.fix_class == "G" and f.persistence == 3
    # withheld below persistence, like every AMBER
    found2, tally2 = mechanical_findings(tonight, hist[1:])
    assert found2 == [] and tally2["amber_withheld"] == 1


def test_p1_twin_gap_class_receipts_and_shadow_capped_hc_receipts_still_file_nothing():
    cap = [_r("CAP.G8.adaptive_apex/health/x", "AMBER", d) for d in DAYS]
    shadow = [_r("HC.release.promotion", "SKIPPED", d, detail="SHADOW: it would read RED") for d in DAYS]
    assert not mechanical_receipt_keeps(cap[-1])
    assert not mechanical_receipt_keeps(shadow[-1])
    found, tally = mechanical_findings([cap[-1], shadow[-1]], cap[:2] + shadow[:2])
    assert found == [] and tally["conditions"] == 0


def test_p1_a_capability_hc_red_files_on_persistence_when_the_authority_gate_did_not_grade_it():
    # CAPABILITY has no drill suite, so the authority gate leaves it ungraded
    # (AMBER-only, H34 / H12): a raw RED files on persistence, not at once.
    q = "HC.reach"
    tonight = [_r(q, "RED", DAYS[2])]
    found, tally = mechanical_findings(tonight, [], effective={})
    assert found == [] and tally.get("red_downgraded") == 1
    found, _ = mechanical_findings(tonight, [_r(q, "RED", d) for d in DAYS[:2]], effective={})
    assert len(found) == 1 and found[0].gap_class == "G6" and found[0].decision["choice"] == "connect"


_CHECKER = re.compile(r'checker\s*=\s*"CAPABILITY"|CHECKER\s*=\s*"CAPABILITY"')
_HC = re.compile(r'"(HC\.[A-Za-z0-9_.]+)')


def test_p2_every_hc_question_stamped_on_the_capability_checker_has_an_h35_class():
    from adaptive_apex.health.receipt_findings import hc_capability_class
    missing = []
    for path in sorted((ROOT / "adaptive_apex" / "health").glob("*.py")):
        if path.name == "detector_changes.py":     # names every HC question; writes none
            continue
        text = path.read_text(encoding="utf-8")
        if not _CHECKER.search(text):
            continue
        for q in sorted(set(_HC.findall(text))):
            got = hc_capability_class(q.rstrip("."))
            if got is None:
                missing.append(f"{path.name}: {q}")
            else:
                assert got[0] in GAP_CLASSES
    assert missing == []


# ------------------------------------------------------------------ CL-1421: a component-keyed H41 escalation
def test_cl1421_plant_a_component_keyed_h41_escalation_no_longer_drops_the_nights_findings():
    # live ids: H41.L3.component:50 on 8 Sundays raised FindingMalformed and the guarded section lost every
    # finding of the night. The RED beside it must still file, and the escalation files as an L3 review.
    esc = _r("H41.L3.component:50", "AMBER", DAYS[2], detail="L3: component:50 at 4 - review")
    red = _r("Q50.C1", "RED", DAYS[2], checker="CORRECT")
    found, _ = mechanical_findings([esc, red], [_r("H41.L3.component:50", "AMBER", d) for d in DAYS[:2]])
    by = {f.question_ids[0]: f for f in found}
    assert set(by) == {"H41.L3.component:50", "Q50.C1"}
    assert by["H41.L3.component:50"].gap_class == "G10"
    assert by["H41.L3.component:50"].decision["choice"] == "escalate"


def test_cl1421_twin_a_class_keyed_h41_escalation_keeps_its_own_class():
    hist = [_r("H41.L4.G8", "AMBER", d) for d in DAYS[:2]]
    found, _ = mechanical_findings([_r("H41.L4.G8", "AMBER", DAYS[2])], hist)
    assert len(found) == 1 and found[0].gap_class == "G8"
    found, _ = mechanical_findings([_r("H41.L4.component:7", "AMBER", DAYS[2])],
                                   [_r("H41.L4.component:7", "AMBER", d) for d in DAYS[:2]])
    assert len(found) == 1 and found[0].gap_class == "G12"

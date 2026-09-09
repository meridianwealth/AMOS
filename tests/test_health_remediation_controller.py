"""Step 17 (H38a/H38b/H39) — Remediation Controller v0 + shadow ledger.

DoD: a planted overfitted fix (symptom silenced, fault alive) is caught at
the false-closure step and the order reopens; a planted work-order stream
yields a per-entry shadow vindication record with consecutive-reset
counting.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.health.remediation_controller import (
    APPLY_ROUTES, CHAIN, ChainedOrder, ControllerMisuse, EARN_CONSECUTIVE,
    REEARN_CONSECUTIVE, ShadowLedger)


def _walk_to_end(order):
    """Advance an order through the full chain with evidence."""
    routes = {"D": "owner_page_D", "R": "owner_page_R",
              "I": "owner_page_I", "C": "claude_code_C",
              "G": "governance_G"}
    for state in CHAIN[1:]:
        order.advance(state, evidence=f"planted evidence for {state}",
                      applied_via=(routes[order.fix_class]
                                   if state == "REMEDIATION_APPLIED"
                                   else None))


# ---------------------------------------------------------------------------
# The chain: sequential, evidence-carrying, apply-route-verified.
# ---------------------------------------------------------------------------

def test_chain_refuses_skips_and_evidence_free_steps():
    o = ChainedOrder("WO-1", fix_class="D", finding_class="stale_locator")
    with pytest.raises(ControllerMisuse, match="skips or reorders"):
        o.advance("REMEDIATION_APPLIED", "e")
    with pytest.raises(ControllerMisuse, match="no evidence"):
        o.advance("DIAGNOSED", "   ")
    o.advance("DIAGNOSED", "trace lines attached")
    assert o.state == "DIAGNOSED"


def test_controller_applies_nothing_the_route_is_evidence():
    """H38a: REMEDIATION_APPLIED requires naming the existing route it
    landed through; a wrong route for the class is refused."""
    o = ChainedOrder("WO-2", fix_class="C", finding_class="x")
    for state in CHAIN[1:5]:
        o.advance(state, "e")
    with pytest.raises(ControllerMisuse, match="applies nothing"):
        o.advance("REMEDIATION_APPLIED", "e")
    with pytest.raises(ControllerMisuse, match="lands via"):
        o.advance("REMEDIATION_APPLIED", "e", applied_via="owner_page_D")
    o.advance("REMEDIATION_APPLIED", "e", applied_via="claude_code_C")
    assert o.state == "REMEDIATION_APPLIED"


def test_close_refused_before_the_end_of_the_chain():
    o = ChainedOrder("WO-3", fix_class="D", finding_class="x")
    o.advance("DIAGNOSED", "e")
    with pytest.raises(ControllerMisuse, match="OPEN, not closable"):
        o.close("2026-09-09", reprobe=lambda s: True, fresh_seed=99,
                class_chart_position="inside limits")


# ---------------------------------------------------------------------------
# DoD: the planted overfitted fix is caught and the order reopens.
# ---------------------------------------------------------------------------

def test_dod_overfitted_fix_caught_at_false_closure_and_reopens():
    """Symptom silenced on the original seed, fault alive on any fresh
    seed — the H39 fresh-seed re-probe catches it, the order reopens at
    ROOT_CAUSE_ESTABLISHED, and the receipt is the runbook-20 hard stop."""
    o = ChainedOrder("WO-4", fix_class="D", finding_class="stale_locator",
                     original_seed=42)
    _walk_to_end(o)

    def overfitted_reprobe(seed):
        return seed == 42          # green only on the memorised seed

    final, receipts = o.close("2026-09-09", reprobe=overfitted_reprobe,
                              fresh_seed=777,
                              class_chart_position="2 in window (limit 3)")
    assert final == "FALSE_CLOSED_CAUGHT"
    assert o.state == "ROOT_CAUSE_ESTABLISHED"      # reopened, not closed
    assert o.reopen_count == 1
    assert "FALSE CLOSURE" in receipts[0].detail
    assert "runbook 20" in receipts[0].detail
    assert receipts[0].outcome == "AMBER"           # CAPABILITY never REDs


def test_same_seed_reprobe_is_refused():
    o = ChainedOrder("WO-5", fix_class="R", finding_class="x",
                     original_seed=42)
    _walk_to_end(o)
    with pytest.raises(ControllerMisuse, match="FRESH seed"):
        o.close("2026-09-09", reprobe=lambda s: True, fresh_seed=42,
                class_chart_position="quiet")


def test_planted_class_finding_requires_planted_reprobe():
    o = ChainedOrder("WO-6", fix_class="D", finding_class="x",
                     from_planted_class="lookahead", original_seed=1)
    _walk_to_end(o)
    with pytest.raises(ControllerMisuse, match="planted-class"):
        o.close("2026-09-09", reprobe=lambda s: True, fresh_seed=2,
                class_chart_position="quiet")
    final, _ = o.close("2026-09-09", reprobe=lambda s: True, fresh_seed=2,
                       class_chart_position="quiet",
                       planted_reprobe=lambda: True)
    assert final == "CLOSED"
    assert o.closure_record["recurrence_risk"] == "quiet"


def test_recurrence_risk_line_is_mandatory_at_close():
    o = ChainedOrder("WO-7", fix_class="D", finding_class="x",
                     original_seed=1)
    _walk_to_end(o)
    with pytest.raises(ControllerMisuse, match="recurrence-risk"):
        o.close("2026-09-09", reprobe=lambda s: True, fresh_seed=2,
                class_chart_position="  ")


# ---------------------------------------------------------------------------
# DoD: shadow ledger with consecutive-reset counting; applies nothing.
# ---------------------------------------------------------------------------

def test_dod_planted_stream_yields_consecutive_reset_vindication(tmp_path):
    led = ShadowLedger(root=str(tmp_path))
    key = "runbook-4-D"
    # Two correct, one wrong (reset), then three correct (ready).
    outcomes = [True, True, False, True, True, True]
    for i, ok in enumerate(outcomes):
        e = led.score("2026-09-09", f"WO-{i}", key, "D",
                      deterministic=True, severity=0.5,
                      human_outcome_correct=ok)
    assert e.total_scored == 6 and e.total_correct == 5
    assert e.consecutive_correct == 3                 # reset happened
    assert e.ready_for_graduation_ruling              # 3 = EARN prior
    assert e.live_authority is False                  # v0: never live
    # The ledger rows record the reset trajectory.
    with open(led.path, encoding="utf-8") as fh:
        rows = [json.loads(l) for l in fh.read().splitlines()]
    assert [r["consecutive"] for r in rows] == [1, 2, 0, 1, 2, 3]
    assert all(r["live_authority"] is False for r in rows)


def test_eligibility_gates_application_never_learning(tmp_path):
    """rev 4b: an I-class order is SCORED (learning) but would never be
    applied (eligibility); C is not even scored — it is not an I/D/R
    lane."""
    led = ShadowLedger(root=str(tmp_path))
    e = led.score("2026-09-09", "WO-I", "runbook-14-I", "I",
                  deterministic=True, severity=0.1,
                  human_outcome_correct=True)
    assert e.total_scored == 1                        # learning happened
    assert led.would_apply("I", True, 0.1) is False   # application never
    assert led.would_apply("D", True, 0.5) is True
    assert led.would_apply("D", False, 0.5) is False  # non-deterministic
    assert led.would_apply("D", True, 2.0) is False   # over severity cap
    with pytest.raises(ControllerMisuse, match="I/D/R only"):
        led.score("2026-09-09", "WO-C", "runbook-3-C", "C", True, 0.1, True)


def test_demote_fast_doubles_the_earning_bar(tmp_path):
    led = ShadowLedger(root=str(tmp_path))
    key = "runbook-7-R"
    for i in range(EARN_CONSECUTIVE):
        led.score("2026-09-09", f"WO-{i}", key, "R", True, 0.5, True)
    assert led.entries[key].ready_for_graduation_ruling
    e = led.demote(key)
    assert e.required == REEARN_CONSECUTIVE
    assert e.consecutive_correct == 0
    assert not e.ready_for_graduation_ruling


def test_shadow_report_names_the_graduation_conditions(tmp_path):
    led = ShadowLedger(root=str(tmp_path))
    for i in range(3):
        led.score("2026-09-09", f"WO-{i}", "runbook-4-D", "D", True, 0.5,
                  True)
    rep = led.report("2026-09-09")
    assert rep.outcome == "GREEN"
    assert "graduation RULING" in rep.detail
    assert "nothing auto-applies in v0" in rep.detail

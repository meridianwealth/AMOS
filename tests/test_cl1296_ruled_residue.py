"""F256 / CL-1296 (session A9, 2026-12-21): the ruled-behaviour residue, pre-registered in
research/R-CL1296-ruled-behaviour-residue.md before any code.

p1, R-COV-13. Its ruled route, *"the universe-gated scenarios move NOT_APPLICABLE -> BLOCKED under SS46.3"*,
lost its only enforcing test on 934635d0 (R-CL794-1 emptied the live applicability register and the killing
tests now plant past `apex_harness_m11._applicability_kind`). These nodes put a scenario in the register and
hold the route whatever the live register holds.
"""
from __future__ import annotations

import pytest

from adaptive_apex.runtime import universe_applicability as ua
from adaptive_apex.scenarios import apex_harness_m11 as h
from adaptive_apex.scenarios.decline_evidence import Route

#: A real scenario that is NOT in the live register today and has its own, different decline (the
#: order-blocked tranche), so a BLOCKED route with the SHARED unblocker can only come from the register branch.
SID = "G4-3"


@pytest.fixture
def registered(monkeypatch):
    """SID planted as a registered universe-gated scenario (NOT_APPLICABLE_AT_CURRENT_SCOPE)."""
    def status(sid):
        if sid == SID:
            return ua.Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE
        raise KeyError(sid)
    monkeypatch.setattr(h, "status_for", status)
    monkeypatch.setattr(h, "reason_for", lambda sid: "planted: a universe the decision path does not evaluate")
    return SID


def _register_route(c) -> bool:
    ev = c.evidence
    return (c.kind == "NOT_APPLICABLE" and ev is not None and ev.route == Route.BLOCKED
            and ev.register_entry == SID and ev.unblocked_by == ua.shared_unblocker())


def test_r_cov_13_a_registered_universe_gated_scenario_is_routed_blocked_with_the_shared_unblocker(registered):
    """R-COV-13: a register member is BLOCKED (impossible versus unbuilt), on the multi-instrument universe
    named as the shared unblocker; `kind` stays NOT_APPLICABLE (ruling 4, route only, arithmetic unchanged)."""
    c = h.classify(registered)
    assert _register_route(c), (c.kind, c.evidence)
    assert "Milestone 8 applicability register" in c.reason


def test_r_cov_13_twin_a_scenario_outside_the_register_does_not_take_the_register_route(monkeypatch):
    """R-COV-13 twin: with SID absent from the register, `classify` gives SID its own decline, never the
    register's; so the node above cannot pass on another branch."""
    monkeypatch.setattr(h, "status_for", lambda sid: (_ for _ in ()).throw(KeyError(sid)))
    assert not _register_route(h.classify(SID))


def test_r_cov_13_plant_with_the_register_branch_gutted_the_route_is_lost(registered, monkeypatch):
    """R-COV-13 plant: `_applicability_kind` gutted to `return None` (the lens's generic plant) loses the
    route, so the first node fails under it."""
    monkeypatch.setattr(h, "_applicability_kind", lambda sid: None)
    assert not _register_route(h.classify(registered))


# ------------------------------------------------------------------ p2: the two uncited enforcing tests (V1)

from adaptive_apex.governance.declared_plants import DECLARED
from adaptive_apex.health import ruled_behaviour as RB

REPO = str(__import__("pathlib").Path(__file__).resolve().parents[1])


@pytest.mark.parametrize("rid", ["R-EST-16", "R-LAW-2"])
def test_r_est_16_and_r_law_2_each_carry_a_declared_plant_that_applies_and_is_not_refused(rid):
    """p2: a declared plant on the ruled line, quoting the ruling's own words, naming the enforcing nodes that do
    not cite the id; it applies exactly once and is not refused. The kill is the driver's to show, on an export."""
    texts = RB.binding_texts()
    mine = [d for d in DECLARED if d.ruling_id == rid]
    assert mine, f"{rid} has no declared plant"
    assert not RB.refused(mine, texts), RB.refused(mine, texts)
    for d in mine:
        assert d.nodes, "a V1 plant names the uncited enforcing node(s)"
        src = open(f"{REPO}/{d.path}", encoding="utf-8").read()
        assert RB.apply_declared(src, d) is not None


# ------------------------------------------------------------------ CL-1472: the renewal alarm reads demand

def test_g1_a_due_night_with_no_renewal_on_or_after_it_reads_stopped_the_next_night():
    """g1: night 12-20 had 5 plants due; the last renewal is 12-19; tonight reads stopped (one night, not two)."""
    assert RB.renewal_stopped("2026-12-21", [object()], "2026-12-19", due_before=[("2026-12-20", 5)])


def test_n1_twin_a_due_0_night_between_two_renewals_is_not_a_stop():
    """n1, the 2026-12-21 shape: 12-19 had 161 due and renewed; 12-20 had none due; tonight 7 are due."""
    assert not RB.renewal_stopped("2026-12-21", [object()], "2026-12-19",
                                  due_before=[("2026-12-19", 161), ("2026-12-20", 0)])


def test_n2_twin_quiet_nights_then_due_tonight_is_not_a_stop():
    """n2, the 2026-11-27 shape: five DUE 0 nights after the last renewal, then due tonight."""
    prior = [(f"2026-11-{d}", 0) for d in range(22, 27)]
    assert not RB.renewal_stopped("2026-11-27", [object()], "2026-11-21", due_before=prior)


def test_n3_twin_no_receipts_in_the_window_is_not_this_lens_to_raise():
    """n3, the 2026-12-18 shape: no nightly ran on 12-15..17; the nightly's absence is HC.nightly.task_result's."""
    assert not RB.renewal_stopped("2026-12-18", [object()], "2026-12-14", due_before=[("2026-12-14", 7)])


def test_g2_an_unreadable_history_falls_back_to_the_window_rule():
    """g2: no receipt history (None) is not an empty one: the old two-day window applies."""
    assert RB.renewal_stopped("2026-12-21", [object()], "2026-12-19", due_before=None)
    assert not RB.renewal_stopped("2026-12-21", [object()], "2026-12-20", due_before=None)


def test_nothing_due_tonight_is_never_a_stop():
    assert not RB.renewal_stopped("2026-12-21", [], "2026-12-01", due_before=[("2026-12-20", 5)])


@pytest.mark.parametrize("shadow,stopped", [(False, False), (False, True), (True, True)])
def test_g3_due_nights_reads_back_the_due_count_the_receipt_wrote(tmp_path, shadow, stopped):
    """g3: the parser reads `receipt_from`'s own output (GREEN, AMBER, SHADOW), so a reworded receipt fails here
    rather than reading every night as DUE 0. Only this question's receipts before tonight are read."""
    import json
    due = [RB.Due("R-X-1", f"gut:a.py::f{i}", "age") for i in range(3)]
    rows = []
    for day in ("2026-12-18", "2026-12-19", "2026-12-20"):
        r = RB.receipt_from(day, [], shadow=shadow, due=due, last_renewal=("2026-12-01" if stopped else day))
        rows.append(json.dumps({"question_id": r.question_id, "run_on": r.run_on, "detail": r.detail}))
    rows.append(json.dumps({"question_id": "HC.other", "run_on": "2026-12-19", "detail": "DUE 9 plant(s)"}))
    p = tmp_path / "harness_ledger.jsonl"
    p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    assert RB.due_nights(str(p), before="2026-12-20") == [("2026-12-18", 3), ("2026-12-19", 3)]
    assert RB.due_nights(str(tmp_path / "absent.jsonl"), before="2026-12-20") is None

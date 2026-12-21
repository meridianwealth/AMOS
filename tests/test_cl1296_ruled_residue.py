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

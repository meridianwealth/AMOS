"""Step 29 planted worlds — H61 blind-spot/observability ledgers, H62
complexity debt + over-simplification, H63 external-discovery penalty.

DoD pinned here: blind-spot and observability ledgers render with owners
and next tests; a planted low-value high-complexity component surfaces as
a simplification candidate; a planted external discovery creates an
assurance-failure record naming the miss cause.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.honesty import (
    BlindSpot, ComplexityEntry, ExternalDiscovery, HonestyLedgers,
    ObservabilityEntry, SimplificationTest, discovery_ratio,
    record_external_discovery, simplification_candidates)


def _spot():
    return BlindSpot(
        blind_spot="fills on venues with no reference snapshot",
        why_it_exists="sentinel identity checks need the venue reference",
        impact="a wrong-asset series could rank",
        probability="low (one venue unsnapshotted)",
        detectability="none until a fill disagrees",
        current_mitigation="parked series never rank",
        required_capability="reference fetcher for the venue",
        owner="prospecting", next_test="fetch one reference and diff",
        human_decision_required="none - I-class fetch")


# ---- H61 ------------------------------------------------------------------

def test_dod_ledgers_render_with_owners_and_next_tests(tmp_path):
    led = HonestyLedgers(root=str(tmp_path))
    led.add_blind_spot("2026-09-09", _spot())
    led.add_observability("2026-09-09", ObservabilityEntry(
        subject="paper fill quality",
        can_observe="fill price vs mid at decision time",
        is_observed="yes, per T1 step",
        cannot_observe="queue position at the venue",
        why_not="no depth feed subscribed",
        proxy="spread-crossing conservatism",
        proxy_confidence="moderate - biased pessimistic by design",
        capability_to_close="L2 depth subscription"))
    lines = led.render()
    assert any("owner prospecting" in l and "next test" in l
               for l in lines)
    assert any("CANNOT OBSERVE" in l and "queue position" in l
               for l in lines)


def test_blind_spot_without_owner_or_test_is_malformed():
    with pytest.raises(FindingMalformed, match="owner"):
        BlindSpot(blind_spot="x", why_it_exists="y", impact="z",
                  probability="", detectability="", current_mitigation="",
                  required_capability="", owner="  ", next_test="t",
                  human_decision_required="")


def test_unobservable_without_why_is_malformed():
    with pytest.raises(FindingMalformed, match="shrug"):
        ObservabilityEntry(subject="s", can_observe="a", is_observed="b",
                           cannot_observe="c", why_not="  ", proxy="",
                           proxy_confidence="", capability_to_close="")


# ---- H62 ------------------------------------------------------------------

def _entry(component, value_band, complexity_band):
    return ComplexityEntry(
        component=component, purpose="p", cost="c",
        dependencies=("x",), value="v", value_band=value_band,
        complexity_band=complexity_band, usage="u",
        failure_surface="f", alternative="a",
        retirement_condition="unused for two quarters")


def test_dod_low_value_high_complexity_surfaces_as_candidate():
    entries = [_entry("ornate_unused_thing", "low", "high"),
               _entry("cheap_useful_thing", "high", "low"),
               _entry("costly_vital_thing", "high", "high")]
    assert simplification_candidates(entries) == ["ornate_unused_thing"]


def test_component_without_retirement_condition_is_immortal_by_accident():
    with pytest.raises(FindingMalformed, match="immortal"):
        ComplexityEntry(component="c", purpose="p", cost="c",
                        dependencies=(), value="v", value_band="low",
                        complexity_band="low", usage="u",
                        failure_surface="f", alternative="a",
                        retirement_condition="  ")


def test_over_simplification_is_a_symmetric_finding():
    ok = SimplificationTest(removed="dead flag", why="unused",
                            what_depended_on_it=(),
                            capability_it_provided="none", degraded="")
    assert ok.over_simplification_finding() is None
    bad = SimplificationTest(removed="retry loop", why="looked redundant",
                             what_depended_on_it=("vendor fetch",),
                             capability_it_provided="transient-fault "
                             "tolerance",
                             degraded="fetches now fail on first blip")
    finding = bad.over_simplification_finding()
    assert finding is not None and "OVER-SIMPLIFICATION" in finding


# ---- H63 ------------------------------------------------------------------

def test_dod_planted_external_discovery_names_the_miss_cause(tmp_path):
    row = record_external_discovery(
        "2026-09-09",
        ExternalDiscovery(
            discovered_on="2026-09-09", discovered_by="human (operator)",
            what_was_missed="a stalled paper stepper",
            why_missed="no deadline was measured for that queue yet",
            was_observable=True,
            why_system_missed_it="ALIVE deadline still `unmeasured` "
            "(H16 first-phase)",
            required_new="baseline the queue and arm the deadline"),
        root=str(tmp_path))
    assert row["entry"] == 1
    assert "unmeasured" in row["why_system_missed_it"]
    ratio = discovery_ratio(self_detected=9, root=str(tmp_path))
    assert ratio["externally_discovered"] == 1
    assert ratio["self_detected_share_reporting_only"] == 0.9


def test_unexplained_miss_is_malformed():
    with pytest.raises(FindingMalformed, match="missed again"):
        ExternalDiscovery(
            discovered_on="2026-09-09", discovered_by="human",
            what_was_missed="x", why_missed="", was_observable=True,
            why_system_missed_it="y", required_new="z")


def test_ratio_with_no_findings_is_unmeasured_not_a_number(tmp_path):
    ratio = discovery_ratio(self_detected=0, root=str(tmp_path))
    assert ratio["self_detected_share_reporting_only"].startswith(
        "unmeasured")

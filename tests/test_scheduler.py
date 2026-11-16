"""The scheduler: the worked example reproduces, pins beat scores,
nobody stops running, and hysteresis is inactive by construction.

Build order P5's DoD under the two ratified fixes, pinned.
"""

import pytest

from adaptive_apex.testing.scheduler import (
    Candidate, SchedulerMisuse, allocate)
from adaptive_apex.testing.telemetry_store import read_shape

ENV = {"spot_equity": {"slots": 1}}
A = Candidate("A", "spot_equity", edge=0.4, regime_weight=0.9,
              downside_rho=0.7, footprint=1.0)
B = Candidate("B", "spot_equity", edge=0.3, regime_weight=0.8,
              downside_rho=0.1, footprint=1.0)


def _run(tmp_path, **over):
    kw = dict(trigger="t2_gate_met", decided_on="2026-08-30",
              envelope=ENV, envelope_version="envelope-v0-zero",
              candidates=[A, B], incumbents={})
    kw.update(over)
    return allocate(tmp_path / "telemetry.jsonl", **kw)


class TestSlotScore:
    def test_the_worked_example_reproduces(self, tmp_path):
        """0.216 beats 0.108: the book buys the bet it does not have."""
        assert A.score() == pytest.approx(0.108)
        assert B.score() == pytest.approx(0.216)
        r = _run(tmp_path)
        assert r.filled[0][0] == "B"
        assert "A" in r.remainder

    def test_a_non_positive_footprint_is_refused(self):
        with pytest.raises(SchedulerMisuse, match="denominator"):
            Candidate("X", "spot_equity", 0.1, 1.0, 0.0, 0.0).score()


class TestLanes:
    def test_a_run_must_name_its_measured_trigger(self, tmp_path):
        with pytest.raises(SchedulerMisuse, match="research-lane"):
            _run(tmp_path, trigger="envelope_change")

    def test_every_run_writes_the_full_table_losers_included(self, tmp_path):
        _run(tmp_path)
        row = read_shape(tmp_path / "telemetry.jsonl", "batch")[0]
        outcomes = {r["strategy_id"]: r["outcome"]
                    for r in row["candidate_table"]}
        assert outcomes == {"B": "filled", "A": "remainder_T1"}


class TestPinsAndParks:
    def test_a_pinned_strategy_survives_any_score(self, tmp_path):
        r = _run(tmp_path,
                 pins=[{"strategy_id": "PINNED", "slot_class":
                        "spot_equity", "reason": "operator conviction"}])
        assert r.filled[0][0] == "PINNED"
        # the single slot is now occupied by the pin: B gets no vacancy
        assert all(f[0] != "B" for f in r.filled)

    def test_a_pin_without_a_reason_is_refused(self, tmp_path):
        with pytest.raises(SchedulerMisuse, match="audit"):
            _run(tmp_path, pins=[{"strategy_id": "P",
                                  "slot_class": "spot_equity",
                                  "reason": " "}])


class TestHysteresisInactive:
    def test_incumbents_are_absolutely_protected(self, tmp_path):
        """A challenger with ANY score meets a full class and no contest
        occurs — fix 2's conservative end of demote-fast-promote-slow."""
        r = _run(tmp_path, incumbents={"spot_equity": ["OLD"]})
        assert r.filled == ()
        held = [row for row in r.table
                if row["outcome"] == "remainder_T1"]
        assert held and all("hysteresis inactive" in row["reason"]
                            for row in held)

    def test_nobody_stops_running(self, tmp_path):
        """Unslotted strategies land in the remainder — still at T1,
        still earning (T-R15)."""
        r = _run(tmp_path, envelope={"spot_equity": {"slots": 0}})
        assert set(r.remainder) == {"A", "B"} and r.filled == ()


class TestDiversificationRecompute:
    def test_d_is_recomputed_after_each_fill(self, tmp_path):
        """Once B fills, a B-clone's rho to the book jumps and it loses
        the second slot to the previously-worse diversifier."""
        clone = Candidate("B2", "spot_equity", edge=0.3,
                          regime_weight=0.8, downside_rho=0.1,
                          footprint=1.0)

        def rho_after(c, filled_ids):
            if c.strategy_id == "B2" and "B" in filled_ids:
                return 0.95          # now nearly a duplicate of the book
            return c.downside_rho

        r = _run(tmp_path, envelope={"spot_equity": {"slots": 2}},
                 candidates=[A, B, clone], rho_after_fill=rho_after)
        order = [f[0] for f in r.filled]
        assert order == ["B", "A"]   # the clone scored near zero


class TestEligibilityByEvidence:
    """I48 (2026-10-05): no number at the allocator — eligibility is DERIVED
    from the current evidence block by ARCH-06 §43 G6-2 (lower 95% bound on
    net edge above zero). Two-way: a negative bound or no record is refused;
    a positive bound fills."""

    def test_the_definition_is_g6_2_and_introduces_no_number(self):
        from adaptive_apex.testing.scheduler import eligibility_from_evidence as e
        # F178 / CL-704 (ledger addendum 1198): the bound read is the window's
        # single look, g62_lower_95; the rolling edge_lower_95 alone is refused
        assert e({"status": "SIZED", "edge_lower_95": 0.01, "g62_lower_95": 0.01})[0] is True
        assert e({"status": "SIZED", "edge_lower_95": 0.0, "g62_lower_95": 0.0})[0] is False
        assert e({"status": "SIZED", "edge_lower_95": 0.01})[0] is False
        assert e({"status": "UNSIZED_BELOW_FLOOR", "edge_lower_95": -0.2})[0] is False
        assert e({"status": "NO_EVIDENCE", "edge_lower_95": 0.3})[0] is False
        assert e({})[0] is False and e(None)[0] is False
        assert "G6-2" in e({"status": "SIZED"})[1]

    def test_a_callers_eligible_flag_is_overridden_never_restored(self, tmp_path):
        neg = Candidate("N", "spot_equity", edge=-0.2, regime_weight=0.8,
                        downside_rho=0.1, footprint=1.0)
        # F181 / CL-716 (ruled, addendum 1231): the slots are pilots, so the
        # override is the floor's (an unsized block), never G6-2's, which gates scale
        r = _run(tmp_path, candidates=[neg], evidence={"N": {"status": "UNSIZED_BELOW_FLOOR",
                                                              "edge_lower_95": -0.2,
                                                              "g62_lower_95": None}})
        assert r.filled == () and "N" in r.remainder
        row = [x for x in r.table if x["strategy_id"] == "N"][0]
        assert row["outcome"] == "ineligible" and "floor" in row["reason"]
        # the twin: the same candidate shape with evidence that meets G6-2 fills
        r = _run(tmp_path / "t", candidates=[B], evidence={"B": {"status": "SIZED", "edge_lower_95": 0.05, "g62_lower_95": 0.05}})
        assert r.filled[0][0] == "B"
        # a caller's eligible=False is never turned back on by good evidence
        off = Candidate("B", "spot_equity", 0.3, 0.8, 0.1, 1.0, eligible=False, ineligibility="parked")
        r = _run(tmp_path / "u", candidates=[off], evidence={"B": {"status": "SIZED", "edge_lower_95": 0.05, "g62_lower_95": 0.05}})
        assert r.filled == ()

    def test_without_an_evidence_mapping_the_callers_flags_stand_as_before(self, tmp_path):
        r = _run(tmp_path)
        assert r.filled[0][0] == "B"

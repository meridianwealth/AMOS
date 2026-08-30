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

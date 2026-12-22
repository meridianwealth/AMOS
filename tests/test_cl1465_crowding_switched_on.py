"""F348 / CL-1465 (R-CL1436-1, RULED yes by Hussain 2026-12-21, ledger addendum 1834):
crowding v2 is switched into the attention index.

The gap: F341 / CL-1436 built crowding v2's boundary caller but held the term OFF by
the pre-registered RED branch (`crowding.APPLY_TO_INDEX = False`), so every phase
record said applied False and `phase_crowding` handed every patch None: C-O13 stayed
unmet. Hussain ruled the switch on ("yes for ruling 1"). Plants are RED on the commit
before the build (the flag is False); twins are the healthy paths that must not move.
Research note: research/R-CL1436-1-crowding-measure.md (sections 7 and 8).
"""
from __future__ import annotations

import sys
from pathlib import Path

from adaptive_apex.prospecting import crowding as CR
from adaptive_apex.prospecting.attention_index import PatchEvidence, attention_index

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_cl1436_crowding_wired import _world  # noqa: E402  (the gate's world C)


def _index(crowding):
    return attention_index(PatchEvidence(patch_id="X", looks=10, finds=1.0, spend=10.0,
                                         trials_in_cluster=0, crowding=crowding),
                           pool_yield_per_cost=0.1, window_looks=20)


# --- plants: RED before the build -------------------------------------------------

def test_plant_the_ruled_switch_is_on():
    """R-CL1436-1 is ruled yes: the flag that holds the term off is True."""
    assert CR.APPLY_TO_INDEX is True


def test_plant_a_default_record_reaches_the_index(tmp_path):
    """The shipped caller passes no `apply`, as `scripts/run_prospecting.py` does: the
    phase record says applied, and the crowded patch reaches the index crowded and
    ranks below its own uncrowded reading."""
    path = tmp_path / "crowding_boundaries.jsonl"
    assert CR.record_boundary(path, CR.boundary_record(phase="2025Q2", **_world())) is True
    crowd, basis = CR.phase_crowding(path, "2025Q2")
    assert crowd["X"] is not None and crowd["X"] >= 0.75
    assert basis.startswith("crowding v2 for 2025Q2")
    assert _index(crowd["X"]).value < _index(None).value


def test_plant_the_applied_record_names_its_ruling():
    """An applied record says on whose authority: the ruling id and its addendum."""
    rec = CR.boundary_record(phase="2025Q2", **_world())
    assert rec["applied"] is True
    assert "R-CL1436-1" in rec["reason"] and "1834" in rec["reason"]


# --- twins: what must not move ----------------------------------------------------

def test_twin_a_phase_recorded_held_off_stays_held_off(tmp_path):
    """The frozen-phase rule (ratified step 4) stands: a phase whose record was written
    held off reads held off for the rest of that phase, and a second record for it
    appends nothing, so the switch takes effect at the next phase boundary."""
    path = tmp_path / "crowding_boundaries.jsonl"
    w = _world()
    assert CR.record_boundary(path, CR.boundary_record(phase="2025Q2", apply=False, **w))
    assert CR.record_boundary(path, CR.boundary_record(phase="2025Q2", **w)) is False
    crowd, basis = CR.phase_crowding(path, "2025Q2")
    assert all(v is None for v in crowd.values()) and "NOT applied" in basis


def test_twin_the_measure_is_unchanged_by_the_switch():
    """Only `applied` and `reason` differ between an applied and a held-off record of
    the same world: the switch moves no measured value, score or fold."""
    w = _world()
    on, off = (CR.boundary_record(phase="2025Q2", apply=a, **w) for a in (True, False))
    strip = lambda r: {k: v for k, v in r.items() if k not in ("applied", "reason")}  # noqa: E731
    assert strip(on) == strip(off)

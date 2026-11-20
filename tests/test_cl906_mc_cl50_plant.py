"""CL-906 (F199): the convention gate's planted edge reaches the engine under the stepping view.

THE FAULT. `scripts/mc_cl50_convention_circuit.py` planted its edge as a rule that read
`series[i + 1]`. Since F199 / CL-851 `family_convention` steps every member through the
stepping view, which hides bar i+1, so the planted branch never ran: the planted family read
QUIET with no trial, and the gate read RED I4,I8 on a healthy tree.

THE MECHANISM. The planted answer is DATA on the bar it is known at (`_with_signal`), read at
that bar. The closes, the seeds and the invariants are unchanged.
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl50_convention_circuit as g  # noqa: E402
from adaptive_apex.research.stepping_view import StepView  # noqa: E402


def test_plant_the_planted_family_reads_marked_through_the_shipped_step():
    """I4 and I8 of the gate, on the shipped `family_convention.step`. RED on HEAD: QUIET, 0."""
    plant = g.shipped_leg(True)
    assert plant["state"] == "MARKED" and plant["applied"] is False
    assert plant["trials"] == 1 and plant["lines"] == 1 and plant["tiers"] == ["P1"]
    assert plant["second_state"] == "MARKED" and plant["trials_after_second"] == 1


def test_twin_the_unplanted_family_reads_quiet():
    """I5, GREEN before and after."""
    twin = g.shipped_leg(False)
    assert twin["state"] == "QUIET" and twin["trials"] == 0 and twin["lines"] == 0


def test_plant_the_planted_member_holds_the_positions_the_plant_defines_under_the_view():
    """Long before an up bar, and on every third bar; read through the view with no future
    read (a `FutureRead` would raise here). RED on HEAD: the planted branch never ran."""
    base = g._series(g.SEED)
    planted = g._with_signal(base)
    edge = {"k": "edge", "planted": True}
    n = len(base)
    want = [1 if (base[i + 1][1] > base[i][1] or i % 3 == 0) else 0 for i in range(n - 1)]
    got = [g._edge_rule(StepView(planted, i), i, edge, 0) for i in range(n - 1)]
    assert got == want
    assert sum(want) > n // 2                              # the plant is not the unplanted pattern
    assert got != [(i // 40) % 2 for i in range(n - 1)]


def test_the_signal_changes_no_close_and_no_date():
    base = g._series(g.SEED + 3)
    planted = g._with_signal(base)
    assert [(d, px) for d, px, _s in planted] == base
    assert planted[-1][2] is None                          # the last bar has no next bar to know


def test_the_unplanted_member_ignores_the_signal():
    planted = g._with_signal(g._series(g.SEED))
    flat = {"k": "edge", "planted": False}
    assert [g._edge_rule(StepView(planted, i), i, flat, 0) for i in range(200)] == \
        [(i // 40) % 2 for i in range(200)]

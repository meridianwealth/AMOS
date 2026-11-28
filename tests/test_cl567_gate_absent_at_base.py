"""F118 / CL-567: a gate absent at a fold's base is attributed, not read as the fold's own.

F108's close at 3156497d blocked on gates peers added after its base (mc_cl504, mc_cl517, mc_cl523, mc_f132),
each read "new in the fold", because a missing gate read as ERROR fell outside the set attributed. A fold
that really adds a failing gate, or breaks one, must still block.
"""
from __future__ import annotations

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG

ABSENT = {"verdict": RG.ERROR, "why": "selected but absent from the release"}
RED = {"verdict": RG.RED}
GREEN = {"verdict": RG.GREEN}
GATE = "scripts/mc_peer.py"
SEL = {"gates": {GATE: ["adaptive_apex/x.py"]}}
RNG = {"commits": ["c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}


def _close(attr_verdict):
    seen = []

    def attr_f(rng, gates, on):
        seen.extend(gates)
        return {g: {"verdict": attr_verdict, "pairs": []} for g in gates}
    ok, why, detail = HC.check_gates(
        type("A", (), {"session": "s", "handed_on": "2026-10-01"})(), on="2026-11-06",
        gates_f=lambda r, s, d: ({GATE: RED}, {GATE: ABSENT}), rows_f=lambda: {},
        range_f=lambda s, d: RNG, index_f=lambda: {GATE: {"adaptive_apex/x.py"}},
        accepted_f=lambda: {}, attr_f=attr_f)
    return ok, why, detail, seen


def test_plant_a_gate_a_peer_added_after_the_base_is_named_and_does_not_block():
    ok, why, detail, seen = _close(HC.NOT_FOLD)
    assert seen == [GATE], "a gate absent at the base must reach attribution"
    assert ok and not detail["blocks"] and any(GATE in p and "absent at its base" in p for p in detail["peer"])


def test_twin_the_fold_that_added_or_broke_it_still_blocks():
    for verdict in (HC.FOLD, HC.UNATTRIBUTED):
        ok, _why, detail, _seen = _close(verdict)
        assert not ok and any(GATE in b for b in detail["blocks"])


def test_absence_is_not_failing_so_adding_a_red_gate_reads_fold():
    assert HC._pair_verdict(ABSENT) == HC.ABSENT_AT_COMMIT
    P = lambda a, b: {"commit": "c", "parent": "p", "at_parent": a, "at_commit": b}  # noqa: E731
    assert HC.attribution_of([P(HC.ABSENT_AT_COMMIT, RG.RED)]) == HC.FOLD
    assert HC.attribution_of([P(HC.ABSENT_AT_COMMIT, HC.ABSENT_AT_COMMIT)]) == HC.NOT_FOLD
    assert HC.attribution_of([P(HC.ABSENT_AT_COMMIT, RG.GREEN)]) == HC.NOT_FOLD


def test_twin_a_gate_that_really_errored_is_not_absent():
    assert HC._pair_verdict({"verdict": RG.ERROR, "why": "does not parse"}) == RG.ERROR
    P = {"commit": "c", "parent": "p", "at_parent": RG.ERROR, "at_commit": RG.ERROR}
    assert HC.attribution_of([P]) == HC.UNATTRIBUTED

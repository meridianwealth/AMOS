"""F233 / CL-987: a gate's FOLD attribution must not name a fold commit whose turn a later state contradicts.

Plants (RED on the code before the build) and their GREEN twins (same path, healthy history). The note is
research/R-CL987-CL1015-turn-persistence.md; the arm built in find_turn is the one its pre-registered gate selected
(scripts/mc_cl1015_hint_persistence.py: S, the hint narrows bisection to the states after it).
"""
from __future__ import annotations

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import red_cause as RC


# ------------------------------------------------------------------ CL-987: the gate's FOLD attribution
F182_PAIRS = [  # close F182-20261117T154735Z-247, scripts/mc_f52_executor_writes.py, first-parent order
    ("a678d1dd", "GREEN", "GREEN"), ("0070d78b", "GREEN", "GREEN"), ("5df7466c", "GREEN", "GREEN"),
    ("11fe83fb", "GREEN", "GREEN"), ("0b24ff89", "GREEN", "GREEN"), ("bc584827", "GREEN", "GREEN"),
    ("5413aa21", "GREEN", "GREEN"), ("b4220894", "GREEN", "GREEN"), ("93ec4421", "GREEN", "GREEN"),
    ("da3d8f64", "GREEN", "RED"), ("1fb578b6", "GREEN", "GREEN"),
]


def pairs(rows):
    return [{"commit": c, "parent": f"p{c}", "at_parent": p, "at_commit": k} for c, p, k in rows]


def test_plant_a_fold_turn_a_later_state_contradicts_is_not_FOLD():
    assert HC.attribution_of(pairs(F182_PAIRS)) == HC.UNATTRIBUTED


def test_twin_a_fold_turn_every_later_state_confirms_is_FOLD():
    rows = F182_PAIRS[:-1] + [("1fb578b6", "RED", "RED")]
    assert HC.attribution_of(pairs(rows)) == HC.FOLD


def test_twin_a_fold_turn_with_no_later_pair_is_FOLD_as_today():
    assert HC.attribution_of(pairs(F182_PAIRS[:-1])) == HC.FOLD


def test_twin_no_turn_reads_NOT_FOLD_as_today():
    assert HC.attribution_of(pairs(F182_PAIRS[:-2] + [("1fb578b6", "GREEN", "GREEN")])) == HC.NOT_FOLD


def test_contradicted_turns_names_the_later_green_state():
    got = RC.contradicted_turns(pairs(F182_PAIRS), failing=("RED", "TIMEOUT", "ERROR"))
    assert got == {"da3d8f64": ["1fb578b6"]}, got


def _gate_detail(rows):
    att = {"scripts/mc_g.py": {"verdict": HC.attribution_of(pairs(rows)), "pairs": pairs(rows)}}
    ok, why, detail = HC.read_fold_gates(["scripts/mc_g.py"], {"scripts/mc_g.py": {"verdict": "RED"}},
                                         {"scripts/mc_g.py": {"verdict": "GREEN"}}, {}, attribution=att)
    return ok, detail


def test_plant_an_unpersisted_turn_is_labelled_UNKNOWN_not_OWN_and_the_close_stays_blocked():
    ok, detail = _gate_detail(F182_PAIRS)
    assert not ok, "the verdict must not move: an unpersisted FOLD turn still blocks"
    (c,) = RC.gate_causes(detail, closer="A5", commits=[], selects=lambda p, g: False,
                          cluster_of=lambda s, t: None)
    assert c.label == RC.UNKNOWN, c
    assert "da3d8f64" in c.evidence and "1fb578b6" in c.evidence, c.evidence


def test_twin_a_persisted_turn_is_labelled_OWN_as_today():
    ok, detail = _gate_detail(F182_PAIRS[:-1] + [("1fb578b6", "RED", "RED")])
    assert not ok
    (c,) = RC.gate_causes(detail, closer="A5", commits=[], selects=lambda p, g: False,
                          cluster_of=lambda s, t: None)
    assert c.label == RC.OWN, c

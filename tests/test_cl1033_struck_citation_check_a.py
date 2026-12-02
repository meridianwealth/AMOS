"""F231 / CL-1033: the hand-off check's addendum reading (check A) reads a STRUCK hex token as retracted.

The ledger stager admits a correction only as a strike that keeps its words, so a check that counted a struck
token could never be cured. Plant: a struck foreign hex (a gate snapshot id) is not refused. Twin: the same
foreign hex unstruck is still refused, so the strip removes nothing it should keep.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import handoff_check as HC  # noqa: E402

LANDED = "1111111aaaaaaa"
SNAPSHOT = "f0fd38d5eece"


def _check(text: str):
    block = (1506, "2026-12-02", text)
    return HC.check_addendum(block, is_commit_f=lambda t: t in (LANDED, SNAPSHOT),
                             is_ancestor_f=lambda t: t == LANDED,
                             is_proof_f=lambda t: "NOT_DECLARED")


def test_plant_a_struck_foreign_hex_is_not_refused():
    ok, why = _check(f"build {LANDED}; live lane (sealed, ~~snapshot {SNAPSHOT}).~~ 2026-12-02: struck.")
    assert ok, why


def test_twin_an_unstruck_foreign_hex_is_still_refused():
    ok, why = _check(f"build {LANDED}; live lane (sealed, snapshot {SNAPSHOT}).")
    assert not ok and SNAPSHOT in why


def test_a_struck_landed_commit_does_not_count_as_the_citation():
    ok, why = _check(f"build ~~{LANDED}~~ withdrawn.")
    assert not ok and "cites no commit" in why

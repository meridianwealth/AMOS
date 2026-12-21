"""GROUNDED — every output cites a real record. Build step 4.

First checker deliberately (build order rev 3): cheapest to build, targets
the worst defect class — an output citing a record that does not exist is a
HALLUCINATION, and a system that can hallucinate its own evidence cannot be
trusted about anything else it says.

THE THREE DETERMINISTIC CHECKS (spec ``checkers.grounded``), in order:
  1. record id exists;
  2. cited field matches the record;
  3. record timestamp precedes the output.
Any failure = hallucination-class defect, EMITTER HALTED — expressed as a
RED verdict on the halt board (the harness writes only its own records; the
emitting loop's gate consults the board, which is the freeze mechanism the
spec's ``freeze_policy`` scopes).

LLM-assisted atomic-claim extraction is AMBER-ONLY, forever (H13): a judge
that can hallucinate cannot be a red trigger. This module contains no LLM
call; the seam is ``llm_claims`` on GroundednessInput, graded amber.

COVERAGE (H17): full check on outputs that move money or change a ruling;
sampled elsewhere, with the sample rate a parameter the control chart owns.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .. import HEALTH_DATA_DIR
from ..finding import Finding, REQUIRED_VERIFICATION, stable_finding_id
from ..ledger import CheckReceipt

HALT_BOARD_BASENAME = "halt_board.json"


@dataclass(frozen=True)
class Citation:
    """One claim an output makes about a record."""
    record_id: str
    field_name: str
    cited_value: object
    output_ts: int    #: Tick/ordinal of the output. Threaded in, no clock.


@dataclass(frozen=True)
class RecordView:
    """What the resolver found for a record id."""
    exists: bool
    fields: Dict[str, object] = field(default_factory=dict)
    record_ts: Optional[int] = None


#: A resolver takes a record id and answers from the REAL store. Adapters
#: for the estate's stores live in ``record_resolvers.py``.
Resolver = Callable[[str], RecordView]


@dataclass(frozen=True)
class GroundednessVerdict:
    outcome: str                 #: GREEN | RED (deterministic path only).
    failures: List[str]
    halted_emitter: Optional[str]


def check_citations(emitter: str, citations: Sequence[Citation],
                    resolve: Resolver,
                    promotions: Sequence[object] = ()) -> GroundednessVerdict:
    """The deterministic-first pass. Pure: same citations + same resolver
    view -> same verdict.

    ``promotions`` (added 2026-09-09, v9 step 23, H46 — amend-forward with a
    default so every existing caller is untouched): truth-level promotion
    requests (``vocabulary.Promotion``) this emitter is making alongside its
    citations. A promotion without its level's required evidence joins
    ``failures`` and drives the SAME RED/halt path as a manufactured
    citation — representing a lower truth level as a higher one is
    hallucination-shaped, so it travels the hallucination route."""
    from ..vocabulary import promotion_failures   # local: avoids cycle
    failures: List[str] = []
    for p in promotions:
        failures.extend(promotion_failures(p))
    for c in citations:
        rec = resolve(c.record_id)
        if not rec.exists:
            failures.append(
                f"{c.record_id}: cited record does not exist")
            continue
        if c.field_name not in rec.fields:
            failures.append(
                f"{c.record_id}.{c.field_name}: cited field absent")
            continue
        if rec.fields[c.field_name] != c.cited_value:
            failures.append(
                f"{c.record_id}.{c.field_name}: cited "
                f"{c.cited_value!r}, record holds "
                f"{rec.fields[c.field_name]!r}")
        if rec.record_ts is not None and rec.record_ts > c.output_ts:
            failures.append(
                f"{c.record_id}: record timestamp {rec.record_ts} does not "
                f"precede output at {c.output_ts} — the output cites a "
                "record from its own future")
    if failures:
        return GroundednessVerdict("RED", failures, halted_emitter=emitter)
    return GroundednessVerdict("GREEN", [], None)


class HaltBoard:
    """The emitter-halt surface. Written only by this checker; the emitting
    loop's own gate reads it. Halts are lifted by a work-order close, never
    silently."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, HALT_BOARD_BASENAME)

    def _load(self) -> Dict[str, str]:
        if not os.path.exists(self.path):
            return {}
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)

    def halt(self, emitter: str, reason: str) -> None:
        os.makedirs(self.root, exist_ok=True)
        board = self._load()
        board[emitter] = reason
        self._save(board)

    def _save(self, board: Dict[str, str]) -> None:
        """F98 / CL-1418: the board whole or not at all. The emitting loop's gate
        reads it every pass; an in-place rewrite torn by the nightly's kill left
        a file `_load` cannot parse, so the gate raised instead of answering."""
        from adaptive_apex.runtime import durable_replace as _dr
        _dr.write_text(self.path, json.dumps(board, sort_keys=True, indent=1), encoding="utf-8")

    def lift(self, emitter: str, work_order_id: str) -> None:
        board = self._load()
        if emitter in board:
            del board[emitter]
            self._save(board)

    def is_halted(self, emitter: str) -> bool:
        return emitter in self._load()


def run_grounded_check(run_on: str, emitter: str, component_no: int,
                       component_label: str, loop: str,
                       citations: Sequence[Citation], resolve: Resolver,
                       board: HaltBoard,
                       money_or_ruling: bool = True,
                       ) -> Tuple[CheckReceipt, Optional[Finding]]:
    """One grounded pass over one emitter's citations. Returns the receipt
    (always) and a Finding when the emitter hallucinated."""
    verdict = check_citations(emitter, citations, resolve)
    finding = None
    if verdict.outcome == "RED":
        board.halt(emitter, "; ".join(verdict.failures[:3]))
        finding = Finding(
            finding_id=stable_finding_id("GROUNDED", emitter),
            run_on=run_on, seed=None, component_no=component_no,
            component_label=component_label, loop=loop, lens="GROUNDED",
            symptom="output cites a record that does not exist or "
                    "misquotes it (hallucination class)",
            question_ids=["Q50.G1"],
            evidence=verdict.failures,
            likely_cause="fabricated or stale projection (runbook 10, "
                         "vindication unmeasured)",
            fix_class="C",
            safe_change_envelope=f"the emitter {emitter} only; never the "
                                 "record store it misquoted",
            verification_required=sorted(REQUIRED_VERIFICATION),
            do_not=["do not edit the record to match the output"],
            money_path=money_or_ruling)
    receipt = CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=component_no,
        component_label=component_label,
        question_id="Q50.G1" if money_or_ruling else "Q50.G1.sampled",
        outcome=verdict.outcome, seed=None,
        inputs_note=f"emitter={emitter} citations={len(citations)}",
        detail=("all citations ground" if verdict.outcome == "GREEN"
                else verdict.failures[0]),
        finding_id=finding.finding_id if finding else None)
    return receipt, finding

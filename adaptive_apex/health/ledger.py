"""ATTESTED — the one append-only harness ledger. Build step 1.

Spec: amos_health_checker_v9.yaml ``meta.ledger`` (cite updated from v7,
2026-09-10, addendum 244 — the clause is verbatim-carried through v8 and
v9): *"ATTESTED is not a checker — it is the one append-only harness
ledger every checker writes to; every check leaves a receipt."*

THE GAP (R3): before this, a health claim ("checked", "green", "alive") had
no receipt. The estate's own history shows what that costs: absence claims
made without a search on record (ledger addenda 184, 190). A check that
leaves no receipt is an assertion; this ledger is where checks become
evidence.

DESIGN RULES CARRIED FROM THE ESTATE
-------------------------------------
* **Append-only.** Same posture as MILESTONE_LEDGER.md and the fabric
  ledger: entries are never rewritten. A correction is a new entry that
  names what it corrects.
* **No wall clock in a decision path.** ``run_on`` and ``tick`` are threaded
  in by the caller (the nightly runner reads the clock exactly once, at its
  edge, and passes the value down). Same discipline as latency_monitor.py.
* **Every receipt carries what/when/seed/inputs/outcome** — the spec's
  result schema — so any figure quoted later can be traced to the run that
  produced it (R1).
* **Scoring is the ML Test Score rule**: per component = MINIMUM across
  checkers (Breck et al. 2017, IEEE Big Data, grade A/B). A component is as
  healthy as its weakest lens; averaging would let a dead lens hide.

Bands: 0 = not graded / failing hard, 1-2 = watch, 3-4 = fine. The Crew
page shows the word and the failing checker, never the number.
"""

from __future__ import annotations

import dataclasses
import json
import os
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Tuple

from . import CHECKERS, HEALTH_DATA_DIR

#: Receipt outcome states. GREEN/AMBER/RED are verdicts; SKIPPED is honest
#: absence (a suite that did not run is not a pass — the same rule as "a
#: pass count cannot detect a deleted test").
OUTCOMES = ("GREEN", "AMBER", "RED", "SKIPPED", "ERROR")

LEDGER_BASENAME = "harness_ledger.jsonl"


#: The run-identity record beside the ledger (F107, CL-376/CL-377): one
#: identity row per writing process and one claim per receipt, joined by the
#: byte offset. `governance/run_identity.py` owns the format.
RUNS_BASENAME = "harness_runs.jsonl"


class LedgerMisuse(Exception):
    """A receipt was malformed or an append was attempted incorrectly."""


class RowMalformed(LedgerMisuse, TypeError):
    """A stored row lacks a field every receipt must carry. A TypeError too,
    because that is what `CheckReceipt(**row)` raised before F107 and callers
    may still catch it."""


@dataclass(frozen=True)
class CheckReceipt:
    """One check, one receipt. The atomic unit of ATTESTED.

    Every field is required except ``finding_id``: a receipt without a seed
    or inputs hash cannot be reproduced, and an unreproducible check is a
    claim, not evidence.
    """

    run_on: str            #: ISO date of the run, threaded in by the caller.
    checker: str           #: One of CHECKERS.
    component_no: int      #: 1-50, the spec's component numbering.
    component_label: str   #: Canonical glossary label.
    question_id: str       #: Question-bank id (e.g. "Q17.C2") or suite name.
    outcome: str           #: One of OUTCOMES.
    seed: Optional[int]    #: Seed used, None for deterministic record checks.
    inputs_note: str       #: What was read: paths, hashes, planted-world ids.
    detail: str            #: One plain sentence of what was found.
    finding_id: Optional[str] = None  #: Set when the check raised a finding.

    def __post_init__(self) -> None:
        if self.checker not in CHECKERS:
            raise LedgerMisuse(
                f"checker {self.checker!r} is not one of {CHECKERS}. A "
                "receipt from an unnamed checker cannot be attributed.")
        if self.outcome not in OUTCOMES:
            raise LedgerMisuse(
                f"outcome {self.outcome!r} is not one of {OUTCOMES}.")
        if not (1 <= self.component_no <= 50):
            raise LedgerMisuse(
                f"component_no {self.component_no} is outside 1-50 — the "
                "spec's component numbering. An unnumbered component is "
                "invisible to the coverage question (system-level Q8).")
        if not self.inputs_note:
            raise LedgerMisuse(
                "inputs_note is empty. A receipt that does not say what it "
                "read cannot be checked (R1: provenance at the moment of "
                "proposing).")


#: The fields a stored row must carry: every CheckReceipt field without a
#: default. Derived from the dataclass, never listed, so it cannot drift.
_FIELDS = tuple(CheckReceipt.__dataclass_fields__)
_REQUIRED = tuple(n for n, f in CheckReceipt.__dataclass_fields__.items()
                  if f.default is dataclasses.MISSING
                  and f.default_factory is dataclasses.MISSING)


def receipt_from_row(row: dict) -> Tuple[CheckReceipt, Dict[str, object]]:
    """A stored row as a receipt, plus the keys this code does not know.

    F107 / CL-372. Every reader rebuilt rows with ``CheckReceipt(**row)``, so
    ONE writer adding ONE key — `code_identity` was the measured case —
    raised in every reader, including the released copies, and append-only
    rows cannot be un-stamped. Avro's schema resolution and protobuf's
    unknown-field rule are the established answer for a record read by older
    and newer code (research/R-F107-code-identity.md): a field the reader does
    not know is NOT an error; a field it requires and cannot find IS. So
    unknown keys are returned, never dropped silently and never fatal, and a
    missing required field raises `RowMalformed`, naming it.
    """
    if not isinstance(row, dict):
        raise RowMalformed(f"a ledger row is a JSON object, found {type(row).__name__}")
    missing = [k for k in _REQUIRED if k not in row]
    if missing:
        raise RowMalformed(f"ledger row lacks required field(s) {missing}")
    known = {k: row[k] for k in _FIELDS if k in row}
    extras = {k: v for k, v in row.items() if k not in known}
    return CheckReceipt(**known), extras


class HarnessLedger:
    """Append-only JSONL ledger. The only mutation is append.

    ``root`` is injectable for tests; the production root is
    ``data/health``. The file is opened in append mode per write — no handle
    is held, so two checkers appending interleave at line granularity and a
    crashed checker loses only its unwritten receipt.

    F107 (CL-376, CL-377): every append also CLAIMS its row in
    ``harness_runs.jsonl`` beside the ledger — the writing process's code
    identity once, then the row's byte offset and digest — so any receipt can
    be tied to the code and the writer that produced it, with no key on the
    row (ruled, addendum 859). ``record_identity=False`` turns that off for a
    caller that must write nothing beside the ledger.
    """

    def __init__(self, root: str = HEALTH_DATA_DIR, *,
                 record_identity: bool = True) -> None:
        self.root = root
        self.path = os.path.join(root, LEDGER_BASENAME)
        self.runs_path = os.path.join(root, RUNS_BASENAME)
        self.record_identity = record_identity
        #: keys the last `receipts()` read that this code does not know,
        #: with how many rows carried each — named, never fatal (CL-372)
        self.unknown_keys: Dict[str, int] = {}

    def append(self, receipt: CheckReceipt) -> None:
        os.makedirs(self.root, exist_ok=True)
        # I53 (2026-10-05): one locked row per call — the nightly and the
        # manual CMD runs both append here (CL-100)
        from adaptive_apex.governance.locked_append import append_line
        text = json.dumps(asdict(receipt), sort_keys=True)
        offset = append_line(self.path, text)
        if not self.record_identity:
            return
        try:
            from adaptive_apex.governance.run_identity import RunRecorder
            RunRecorder(self.runs_path).claim(self.path, offset,
                                              (text + "\n").encode("utf-8"))
        except Exception as exc:  # the receipt is written; it reads UNATTRIBUTED
            print(f"harness ledger: receipt at offset {offset} not claimed "
                  f"({type(exc).__name__}: {exc}); it reads UNATTRIBUTED",
                  file=sys.stderr)

    def receipts(self) -> List[CheckReceipt]:
        self.unknown_keys = {}
        if not os.path.exists(self.path):
            return []
        out: List[CheckReceipt] = []
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rec, extras = receipt_from_row(json.loads(line))
                    for k in extras:
                        self.unknown_keys[k] = self.unknown_keys.get(k, 0) + 1
                    out.append(rec)
        return out

    def receipts_for(self, component_no: int) -> List[CheckReceipt]:
        return [r for r in self.receipts() if r.component_no == component_no]


# --------------------------------------------------------------------------
# Scoring — the ML Test Score rule.
# --------------------------------------------------------------------------

#: Outcome -> band contribution. RED and ERROR floor the component at 0;
#: AMBER caps it at 2 ("watch"); GREEN counts as 4. SKIPPED contributes
#: nothing — but a checker with ONLY skips leaves the component "not graded"
#: on that checker, which floors the minimum at 0 by design: an unexamined
#: component must not read as fine.
_OUTCOME_BAND = {"GREEN": 4, "AMBER": 2, "RED": 0, "ERROR": 0}


def component_score(receipts: Iterable[CheckReceipt],
                    graded_checkers: Iterable[str] = CHECKERS,
                    ) -> Dict[str, object]:
    """Score one component: minimum across checkers, 0-4, plus the word.

    ``graded_checkers`` lets early phases grade on the checkers that exist
    so far — an HONEST subset, reported as such — rather than flooring every
    component at "not graded" until all seven are built. The Crew page shows
    which checkers graded.
    """
    graded = tuple(graded_checkers)
    per_checker: Dict[str, Optional[int]] = {c: None for c in graded}
    for r in receipts:
        if r.checker not in per_checker or r.outcome == "SKIPPED":
            continue
        band = _OUTCOME_BAND[r.outcome]
        prev = per_checker[r.checker]
        per_checker[r.checker] = band if prev is None else min(prev, band)

    ungraded = [c for c, b in per_checker.items() if b is None]
    graded_bands = {c: b for c, b in per_checker.items() if b is not None}
    if not graded_bands:
        return {"band": 0, "word": "not graded", "failing_checker": None,
                "per_checker": per_checker, "ungraded": ungraded}
    band = min(graded_bands.values())
    failing = min(graded_bands, key=lambda c: graded_bands[c])
    word = "fine" if band >= 3 else ("watch" if band >= 1 else "not graded")
    # A RED is not "not graded" — it is failing. Distinguish the words.
    if band == 0:
        word = "failing"
    return {"band": band, "word": word,
            "failing_checker": failing if band < 3 else None,
            "per_checker": per_checker, "ungraded": ungraded}

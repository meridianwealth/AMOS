"""ARCHITECTURE — spec↔code↔governance conformance. Build step 11.

Reflexion model (Murphy-Notkin-Sullivan 2001, grade A): intended
architecture = spec nodes; source model = the traceability matrix's scan of
modules and tests; every mapping classified CONVERGENT / DIVERGENT /
ABSENT. Architectural drift cannot be prevented by construction and must be
checked regularly (Perry-Wolf) — the v21→v23 skew and the R-EST-3 id
collision both happened before this lens existed (spec H18 basis).

RULE (spec ``sync_spec_to_code.rule``): a DIVERGENT or ABSENT item on a
money-moving or judge-path node is RED (freeze scoped to that loop);
elsewhere AMBER with a runbook entry.

GOVERNANCE CONFORMANCE — the seven checks, mechanised where the record
supports it today, and each check HONEST about its coverage:
* enforcement points: every BINDING ruling in governance/ruling_register.py
  must be cited by at least one test file — rows with none are GAPS;
* orphan citations: every R-FAM-N id cited in the health package must
  exist in the register (the R-EST-3 collision class). The register itself
  documents that suffixed amendment ids (R-EST-3a..) are clauses, not
  rulings — the same exemption applies here;
* append-only ledgers: verified by prefix-hash comparison against a stored
  snapshot — an in-place edit changes the prefix and is caught.
The remaining four (two-lane on every decision path, single-writer from
the code graph, mandate refusal tests under mutation, KC4 completeness)
are wired to the lineage graph and the mutation drill where those observe
the estate; their coverage is what the lineage record covers, reported as
such.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .. import HEALTH_DATA_DIR
from ..graphs import MeasuredDependencyGraph, TraceabilityMatrix
from ..ledger import CheckReceipt

CONVERGENT = "CONVERGENT"
DIVERGENT = "DIVERGENT"
ABSENT = "ABSENT"

SNAPSHOT_BASENAME = "append_only_snapshots.json"


@dataclass(frozen=True)
class SpecNode:
    node: str
    terms: Tuple[str, ...]
    money_or_judge_path: bool = False


def classify(matrix: TraceabilityMatrix, nodes: Sequence[SpecNode],
             ) -> Dict[str, str]:
    """Reflexion classification per spec node. CONVERGENT needs module AND
    test present; module without test (or test without module) is
    DIVERGENT — something exists that the full mapping does not confirm;
    neither is ABSENT."""
    out: Dict[str, str] = {}
    for n in nodes:
        row = matrix.row_for(n.node, n.terms)
        if row.modules and row.tests:
            out[n.node] = CONVERGENT
        elif row.modules or row.tests:
            out[n.node] = DIVERGENT
        else:
            out[n.node] = ABSENT
    return out


def sync_receipts(run_on: str, matrix: TraceabilityMatrix,
                  nodes: Sequence[SpecNode]) -> List[CheckReceipt]:
    """The spec's rule applied: DIVERGENT/ABSENT on a money/judge node is
    RED (raw — the authority ladder still gates the estate outcome);
    elsewhere AMBER."""
    cls = classify(matrix, nodes)
    receipts = []
    for n in nodes:
        verdict = cls[n.node]
        if verdict == CONVERGENT:
            outcome, detail = "GREEN", f"{n.node}: convergent"
        elif n.money_or_judge_path:
            outcome, detail = "RED", (
                f"{n.node}: {verdict} on a money/judge-path node")
        else:
            outcome, detail = "AMBER", (
                f"{n.node}: {verdict} — runbook entry")
        receipts.append(CheckReceipt(
            run_on=run_on, checker="ARCHITECTURE", component_no=48,
            component_label="Shared truth layer",
            question_id=f"ARCH.{n.node}", outcome=outcome, seed=None,
            inputs_note=f"matrix@{matrix.at_commit}", detail=detail))
    return receipts


# --------------------------------------------------------------------------
# Governance conformance.
# --------------------------------------------------------------------------

#: R-FAM-N, exactly the register's pattern; suffixed clause ids exempted
#: (the register's own R-EST-3a..u precedent).
_RULING_CITE = re.compile(r"\bR-[A-Z]+-\d+\b")


def enforcement_gaps(binding_ruling_ids: Iterable[str],
                     test_dir: str = "tests") -> List[str]:
    """Binding rulings with no citation in any test file are GAPS."""
    corpus = ""
    if os.path.isdir(test_dir):
        for fn in os.listdir(test_dir):
            if fn.endswith(".py"):
                try:
                    with open(os.path.join(test_dir, fn),
                              encoding="utf-8") as fh:
                        corpus += fh.read()
                except OSError:
                    continue
    return sorted(r for r in binding_ruling_ids if r not in corpus)


def orphan_citations(paths: Iterable[str],
                     register_ids: Set[str]) -> Dict[str, List[str]]:
    """Ids cited in the given files that do not exist in the register —
    the R-EST-3 collision class. Returns path -> orphaned ids."""
    orphans: Dict[str, List[str]] = {}
    for p in paths:
        try:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        cited = set(_RULING_CITE.findall(text))
        missing = sorted(cited - register_ids)
        if missing:
            orphans[p] = missing
    return orphans


class AppendOnlyMonitor:
    """Prefix-hash snapshots: an append extends the file, so yesterday's
    prefix hashes identically today. An in-place edit changes the prefix
    and is caught (governance check 3)."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, SNAPSHOT_BASENAME)
        self.snaps: Dict[str, Dict[str, object]] = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.snaps = json.load(fh)

    @staticmethod
    def _prefix_hash(path: str, length: int) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            h.update(fh.read(length))
        return h.hexdigest()

    def check_and_update(self, ledger_path: str) -> str:
        """GREEN on append or unchanged; RED on mutation; SKIPPED first
        sight (a snapshot must exist before mutation is checkable)."""
        if not os.path.exists(ledger_path):
            return "SKIPPED"
        size = os.path.getsize(ledger_path)
        snap = self.snaps.get(ledger_path)
        if snap is None:
            verdict = "SKIPPED"
        else:
            old_len = int(snap["length"])
            if size < old_len:
                verdict = "RED"       # truncation is mutation
            elif self._prefix_hash(ledger_path, old_len) != snap["sha256"]:
                verdict = "RED"       # rewritten history
            else:
                verdict = "GREEN"
        self.snaps[ledger_path] = {
            "length": size,
            "sha256": self._prefix_hash(ledger_path, size)}
        os.makedirs(self.root, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.snaps, fh, sort_keys=True)
        return verdict


def single_writer_receipt(run_on: str, graph: MeasuredDependencyGraph,
                          ) -> CheckReceipt:
    breaches = graph.single_writer_breaches()
    return CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="Q48.C1.writer",
        outcome="GREEN" if not breaches else "RED", seed=None,
        inputs_note=f"lineage facts={len(graph.writers)}",
        detail=("one producer per fact type" if not breaches else
                f"single-writer breach: { {k: sorted(v) for k, v in breaches.items()} }"))

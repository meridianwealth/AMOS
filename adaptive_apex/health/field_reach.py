"""I36 HC-FIELD-REACH — which fields in the stores does no code read?

THE GAP, NAMED BEFORE THE BUILD (R3). A loop records a value and nothing
consumes it: the creation score is recorded and never compared (CL-01), the
per-fold stability is computed and the judge never asks (CL-26), the tier
split is written onto the plan and never applied (CL-53), a learning record
is read back only by the loop that wrote it (CL-48). Module-level reach
(addendum 506) cannot see this: the module that writes the field is reached.
The benchmark's written-never-read plant was missed on every seed.

MEASURED THE DAY THIS WAS WRITTEN (2026-10-02). Of 624 fields carried on
thirty rows or more across the row stores, **137 are read by no first-party
Python and by none of the repo's pages** — the tier split's three members
among them. Many of the 137 are for people, not code: a `basis`, a `note`, a
`reason`. Those are what R1 asks every row to carry and are read by whoever
reads the row. So the fields the estate names as provenance
(`loop_stages.PROVENANCE_KEYS`, one owner) and fields whose name says prose
(`PROSE_SUFFIXES`) are not judged, and the receipt counts them.

WHAT THIS DOES. A READ is a subscript load, a `.get`, an `in` test or an
attribute access with that name anywhere under the code roots, or the name's
presence in a page under the repo root. Every scalar field a row store
carries on thirty rows or more that has no read is UNREAD. As with reach and
the blank slots (R-20), the list is RECORDED on the first night and written in
full beside the other health stores; the nightly raises a field that JOINS
it. The record shrinks when a reader appears and never grows by itself.

LIMITS, STATED. A read through a computed key (`row[name]` with `name` a
variable, a loop over `.items()`) is invisible, so a field consumed that way
reads unread — a regime weight keyed by regime name is the live example. A
page outside the repo is not searched. A field read by a test only is unread:
a test is not a consumer.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .blank_fields import _scalars
from .ledger import CheckReceipt
from .loop_stages import PROVENANCE_KEYS
from .row_integrity import row_stores

QUESTION_ID = "HC.field_reach"
STATE_BASENAME = "field_reach_state.json"
REPORT_BASENAME = "field_reach.json"
CODE_ROOTS = ("adaptive_apex", "scripts", "tools")
READ_FLOOR = 30
#: A field whose name ends like this is prose for a reader, by the estate's
#: own habit, and is not judged.
PROSE_SUFFIXES = ("note", "reason", "why", "detail", "label", "basis",
                  "evidence", "provenance", "text", "message")
_READ_CALLS = ("get", "pop", "setdefault")


def _is_prose(leaf: str) -> bool:
    low = leaf.lower()
    return (leaf in PROVENANCE_KEYS or low in PROSE_SUFFIXES
            or any(low.endswith("_" + s) for s in PROSE_SUFFIXES))


def names_read(root: str = ".") -> Set[str]:
    """Every key the first-party code reads, and every word the pages hold."""
    out: Set[str] = set()
    base = Path(root)
    for code in CODE_ROOTS:
        folder = base / code
        if not folder.is_dir():
            continue
        for p in folder.rglob("*.py"):
            if "__pycache__" in p.parts:
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            for node in ast.walk(tree):
                if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
                        and isinstance(node.slice, ast.Constant)
                        and isinstance(node.slice.value, str)):
                    out.add(node.slice.value)
                elif isinstance(node, ast.Call):
                    name = getattr(node.func, "attr", None) or getattr(node.func, "id", None)
                    if (name in _READ_CALLS and node.args
                            and isinstance(node.args[0], ast.Constant)
                            and isinstance(node.args[0].value, str)):
                        out.add(node.args[0].value)
                elif (isinstance(node, ast.Compare) and isinstance(node.left, ast.Constant)
                      and isinstance(node.left.value, str)
                      and any(isinstance(op, (ast.In, ast.NotIn)) for op in node.ops)):
                    out.add(node.left.value)
                elif isinstance(node, ast.Attribute):
                    out.add(node.attr)
    return out


def page_text(root: str = ".") -> str:
    base = Path(root)
    parts = []
    for p in list(base.glob("*.html")) + list(base.glob("*.js")):
        try:
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
    return "\n".join(parts)


def unread_fields(root: str = ".") -> Tuple[List[str], int, int]:
    """(["<store>::<field>" with no read], fields judged, prose fields
    not judged)."""
    read = names_read(root)
    pages = page_text(root)
    out: List[str] = []
    judged = prose = 0
    for rel in row_stores(root):
        carried: Dict[str, int] = {}
        try:
            fh = open(os.path.join(root, rel), "rb")
        except OSError:
            continue
        with fh:
            for raw in fh:
                try:
                    row = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    for field, _v in _scalars(row):
                        carried[field] = carried.get(field, 0) + 1
        for field, n in carried.items():
            if n < READ_FLOOR:
                continue
            leaf = field.split(".")[-1]
            if _is_prose(leaf):
                prose += 1
                continue
            judged += 1
            if leaf not in read and leaf not in pages:
                out.append(f"{rel}::{field}")
    return sorted(out), judged, prose


def _load(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def field_reach_receipt(run_on: str, root: str = ".",
                        health_root: Optional[str] = None,
                        read_only: bool = False, shadow: bool = False
                        ) -> Tuple[CheckReceipt, List[str]]:
    health_root = health_root or os.path.join(root, "data", "health")
    unread, judged, prose = unread_fields(root)
    state_path = os.path.join(health_root, STATE_BASENAME)
    state = _load(state_path)
    first = state is None
    if first:
        state = {"recorded_on": run_on, "unread": unread}
    joined = sorted(set(unread) - set(state["unread"]))
    # TWO TIERS (F20 / CL-1018, 2026-12-01, `record_diff.py`): raise what joined
    # since the previous run's report, in full; count the backlog since the record.
    from .record_diff import baseline, describe, two_tiers
    report_path = os.path.join(health_root, REPORT_BASENAME)
    prev, prev_on = baseline(report_path, ("unread",), run_on)
    tiers = two_tiers(unread, prev, state["unread"], prev_on)
    kept = {"recorded_on": state["recorded_on"],
            "unread": sorted(set(state["unread"]) & set(unread))}
    if not read_only:
        os.makedirs(health_root, exist_ok=True)
        for path, obj in ((state_path, kept),
                          (report_path,
                           {"run_on": run_on, "judged": judged, "prose": prose,
                            "unread": unread, "joined": joined,
                            "joined_since_last_run": list(tiers.raised),
                            "backlog": tiers.backlog,
                            "previous_run_on": tiers.previous_run_on})):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)

    counts = (f"{len(unread)} of {judged} fields are read by no code and no "
              f"page ({prose} prose fields not judged)")
    if judged == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no field found to judge"
    elif first:
        outcome, detail = "SKIPPED", (
            f"recorded tonight, nothing to compare with yet: {counts}")
    elif not tiers.compared:
        outcome, detail = "SKIPPED", (
            "no previous report to compare with, so nothing is raised tonight and "
            "tonight's is recorded; "
            + describe(tiers, "field(s)", state["recorded_on"], REPORT_BASENAME) + f"; {counts}")
    elif tiers.raised:
        named = [f"{j.split('::')[0]}: `{j.split('::')[1]}`" if "::" in j else j
                 for j in tiers.raised]
        outcome, detail = "AMBER", (
            f"{len(named)} field(s) written and read by nothing, new since the "
            f"last run ({tiers.previous_run_on}): " + "; ".join(named)
            + " || " + describe(tiers, "field(s)", state["recorded_on"], REPORT_BASENAME))
    else:
        outcome, detail = "GREEN", (
            f"no field has joined since {tiers.previous_run_on}; "
            + describe(tiers, "field(s)", state["recorded_on"], REPORT_BASENAME) + f"; {counts}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{judged} fields judged, {prose} prose; reads under "
                    f"{'/'.join(CODE_ROOTS)} and the repo's pages",
        detail=detail), joined

"""I18 HC-BLANK-FIELD — which slots does every row carry and no row fill?

THE GAP, NAMED BEFORE THE BUILD (R3). A store can carry a field on every row
that has never held a value, and nothing says so. The trial registry's
`regime_label` and `cluster_id` are on all 160,551 of its rows and filled on
none (fault log CL-55, CL-78): the regime a trial ran in was never joined to
it, and every consumer that would have folded by regime or by cluster read
nothing and reported nothing. The benchmark's never-filled slot was missed
on both seeds it was planted on (ledger addendum 507).

MEASURED THE DAY THIS WAS WRITTEN (2026-10-02). Of 624 fields carried on
thirty rows or more across the row stores, **27 are blank on every row**. The
two logged ones are among them, unnamed. So are slots nobody had logged: the
forward telemetry's observed regime lag (blank on all 104 rows), two of the
creation record's dials (blank on all 2,345), the per-cell prediction scores
(blank on all 14,633), the fabric ledger's cost vector (10,887).

WHAT THIS DOES. It reads every row of every row store and finds each scalar
field — top-level, or inside a small fixed object — that at least thirty rows
carry and every one leaves blank. The list is written in full beside the
other health stores every night. As with reach (R-20), a list of 27 is a
backlog, not an alarm: it is RECORDED on the first night and the nightly
raises a slot that JOINS it — a new field that arrives on thirty rows and is
filled on none. The record shrinks when a slot is filled and never grows by
itself.

WHAT WAS MEASURED AND DROPPED. Two wider rules were tried on the live stores
first. "One value on every row" names 120 fields, most of them legitimately
constant. "Stopped varying" — a run at the end longer than twice anything
before it — names 11 fields tonight and fires on 147 of 1,548 historical
looks. Neither is a rule; both would be a storm. Blank is different in kind:
a constant can be a fact, and nothing is not a measurement.

LIMITS, STATED. A field that is filled once in a thousand rows is not blank
on every row and is not seen. A field inside a list, or inside an object with
more than twelve keys (a table keyed by instrument), is not walked. A field
that carries one real value on every row — the tier every spawn is frozen
with (CL-80) — is the fault this module measured and declined to alarm on.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
BLANK_FLOOR is the estate's 30-row floor (R-1), reused.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Iterator, List, Optional, Tuple

from .ledger import CheckReceipt
from .row_integrity import row_stores

QUESTION_ID = "HC.blank_field"
STATE_BASENAME = "blank_fields_state.json"
REPORT_BASENAME = "blank_fields.json"
BLANK_FLOOR = 30
#: An object with more keys than this is a table keyed by something (an
#: instrument, a strategy), not a record; its members are not fields.
RECORD_MAX_KEYS = 12


def _scalars(obj: dict, prefix: str = "") -> Iterator[Tuple[str, object]]:
    for k, v in obj.items():
        path = prefix + str(k)
        if isinstance(v, dict):
            if len(v) <= RECORD_MAX_KEYS:
                yield from _scalars(v, path + ".")
        elif not isinstance(v, list):
            yield path, v


def blank_fields(root: str = ".") -> Tuple[List[str], int]:
    """(["<store>::<field>" carried on BLANK_FLOOR rows and blank on all],
    fields read)."""
    out: List[str] = []
    n_fields = 0
    for rel in row_stores(root):
        carried: Dict[str, int] = {}
        filled: Dict[str, int] = {}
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
                if not isinstance(row, dict):
                    continue
                for field, value in _scalars(row):
                    carried[field] = carried.get(field, 0) + 1
                    if value is not None and value != "":
                        filled[field] = filled.get(field, 0) + 1
        for field, n in carried.items():
            if n >= BLANK_FLOOR:
                n_fields += 1
                if filled.get(field, 0) == 0:
                    out.append(f"{rel}::{field}")
    return sorted(out), n_fields


def _load(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def blank_field_receipt(run_on: str, root: str = ".",
                        health_root: Optional[str] = None,
                        read_only: bool = False, shadow: bool = False
                        ) -> Tuple[CheckReceipt, List[str]]:
    """``shadow``: not adopted by the detector gate (`detector_changes.py`),
    so what would be an alarm is reported as a measurement."""
    health_root = health_root or os.path.join(root, "data", "health")
    blank, n_fields = blank_fields(root)
    state_path = os.path.join(health_root, STATE_BASENAME)
    state = _load(state_path)
    first = state is None
    if first:
        state = {"recorded_on": run_on, "blank": blank}
    joined = sorted(set(blank) - set(state["blank"]))
    # TWO TIERS (F20 / CL-1018, 2026-12-01, `record_diff.py`): raise what joined
    # since the previous run's report, in full; count the backlog since the record.
    from .record_diff import baseline, describe, two_tiers
    report_path = os.path.join(health_root, REPORT_BASENAME)
    prev, prev_on = baseline(report_path, ("blank",), run_on)
    tiers = two_tiers(blank, prev, state["blank"], prev_on)
    kept = {"recorded_on": state["recorded_on"],
            "blank": sorted(set(state["blank"]) & set(blank))}
    if not read_only:
        os.makedirs(health_root, exist_ok=True)
        for path, obj in ((state_path, kept),
                          (report_path,
                           {"run_on": run_on, "fields_read": n_fields,
                            "blank": blank, "joined": joined,
                            "joined_since_last_run": list(tiers.raised),
                            "backlog": tiers.backlog,
                            "previous_run_on": tiers.previous_run_on})):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)

    counts = (f"{len(blank)} of {n_fields} fields carried on {BLANK_FLOOR} "
              "rows or more are blank on every row")
    if n_fields == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no field found to read"
    elif first:
        outcome, detail = "SKIPPED", (
            f"recorded tonight, nothing to compare with yet: {counts}")
    elif not tiers.compared:
        outcome, detail = "SKIPPED", (
            "no previous report to compare with, so nothing is raised tonight and "
            "tonight's is recorded; "
            + describe(tiers, "slot(s)", state["recorded_on"], REPORT_BASENAME) + f"; {counts}")
    elif tiers.raised:
        named = [f"{j.split('::')[0]}: `{j.split('::')[1]}`" if "::" in j else j
                 for j in tiers.raised]
        outcome, detail = "AMBER", (
            f"{len(named)} slot(s) every row carries and none fills, new since "
            f"the last run ({tiers.previous_run_on}): " + "; ".join(named)
            + " || " + describe(tiers, "slot(s)", state["recorded_on"], REPORT_BASENAME))
    else:
        outcome, detail = "GREEN", (
            f"no slot has joined since {tiers.previous_run_on}; "
            + describe(tiers, "slot(s)", state["recorded_on"], REPORT_BASENAME) + f"; {counts}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{n_fields} fields in the row stores",
        detail=detail), joined

"""I10 HC-OUTCOME (the external-discovery half) — backfill the fault log
as external discoveries (H63).

THE GAP, NAMED BEFORE THE BUILD (R3). H63's ledger — "a human found it
first" — carried ONE row, written retroactively on 2026-09-09, while the
creation-loop fault log (vault `05-build/open-items.md`, rows CL-01..CL-88,
compiled by Hussain's audit of 2026-10-01, addendum 496) carries
eighty-seven faults the checker never raised. The nightly's discovery
ratio read "self-detected 51, externally discovered 1, share 0.981": a
checker that missed almost everything reporting itself as finding almost
everything. Nothing had a route from the fault log to the ledger.

WHAT THIS DOES. Reads the fault-log table and appends one H63 row per
fault the checker did not find itself, through the ledger's own writer
(every post-mortem field filled from the row's own columns — the fault,
what happens today, the benchmark's fault class as what detector was
missing — never blank, which the writer refuses). Idempotent by fault id:
a row already on the ledger is skipped. Faults the checker DID raise are
excluded by name, with the receipt that raised them stated.

Applied once, on the record (R-2). Usage:

    python scripts/backfill_external_discoveries.py --vault ~/Documents/AMOS-vault --on 2026-10-03
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import HEALTH_DATA_DIR                             # noqa: E402
from adaptive_apex.health.benchmark import CLASSES, FAULT_CLASS              # noqa: E402
from adaptive_apex.health.honesty import (EXTERNAL_BASENAME,                 # noqa: E402
                                          ExternalDiscovery,
                                          record_external_discovery)

FAULT_LOG = os.path.join("05-build", "open-items.md")
DISCOVERED_ON = "2026-10-01"
DISCOVERED_BY = ("human — Hussain's creation-loop audit, register addendum 496 "
                 "(the fault log, vault 05-build/open-items.md)")

#: Faults the CHECKER raised itself — not external, and said so.
SELF_DETECTED: Dict[str, str] = {
    "CL-88": "raised by the nightly's own cost-sensitivity pool check (item 10, "
             "I07 RED under CORRECT, 2026-10-02) — self-detected, not external",
}


#: Cells after the four leading ones (ID, Fault, Where, What happens
#: today) whose text is short and fixed: Owner, Needs a ruling, Register
#: row, Status. The free-prose cells between carry absolute-value bars
#: (CL-76 writes |δ̂|, CL-77 |error| and |window mean − p0|), so a row
#: that splits into more cells than the header has is rejoined there.
TRAILING = 4
LEADING = 4


def split_row(line: str, width: Optional[int] = None) -> List[str]:
    """Cells of a markdown table row, read by the register's own parser.

    *Dated note, 2026-11-30 (F91 / CL-983, session A14):* ~~pipes inside
    backticks kept; with ``width`` surplus cells rejoined inside the
    free-prose middle~~ - struck. That split honoured backticks and not the
    register's ESCAPED pipe, so 12 of 997 live rows were read unlike
    `id_registry._cells` (CL-306's Needs and Status from shifted columns;
    11 rows' Fault, Where or What-happens cells). Cells now come from
    `_cells` (an escaped pipe never splits); a row at another width is
    returned as read, and `fault_rows` refuses it by name, never guessed at.
    The old body is kept below, unreachable, as the record of what ran."""
    from adaptive_apex.governance.id_registry import _cells
    return [c.strip() for c in _cells(line)]


def _split_row_before_cl983(line: str, width: Optional[int] = None) -> List[str]:
    """CL-983: the struck reader, kept as the record; nothing calls it."""
    cells, buf, in_code = [], [], False
    for ch in line.strip().strip("|"):
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    if width and len(cells) > width:
        extra = len(cells) - width
        mid_end = len(cells) - TRAILING
        # the surplus pipes are inside the prose cells; the Evidence cell
        # (first of the middle) absorbs them — rejoined verbatim
        head, mid, tail = cells[:LEADING], cells[LEADING:mid_end], cells[mid_end:]
        keep = len(mid) - extra
        mid = ["|".join(mid[:extra + 1])] + mid[extra + 1:] if keep >= 1 else ["|".join(mid)]
        cells = head + mid + tail
    return cells


def fault_rows(vault: str) -> List[Dict[str, str]]:
    path = os.path.join(vault, FAULT_LOG)
    header: Optional[List[str]] = None
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("| ID | Fault |"):
                header = split_row(line)
                continue
            if header and line.startswith("| **CL-"):
                cells = split_row(line, width=len(header))
                if len(cells) != len(header):
                    raise SystemExit(f"{line[:40]!r}: {len(cells)} cells against "
                                     f"{len(header)} headers")
                out.append(dict(zip(header, cells)))
    if not out:
        raise SystemExit(f"no CL rows under the fault-log header in {path}")
    return out


def strip_md(text: str) -> str:
    return re.sub(r"\*\*|\*", "", text).strip()


def discovery_of(row: Dict[str, str]) -> ExternalDiscovery:
    cl = strip_md(row["ID"])
    klass = FAULT_CLASS.get(cl, "K00:unclassified")
    k = klass.split(":")[0]
    name, desc = CLASSES.get(k, ("PROSE", "a fault that lives in code or prose, with no store a checker reads"))
    observable = k != "K00"
    return ExternalDiscovery(
        discovered_on=DISCOVERED_ON,
        discovered_by=DISCOVERED_BY,
        what_was_missed=f"{cl}: {strip_md(row['Fault'])} — at {row['Where']}",
        why_missed=f"what happens today: {strip_md(row['What happens today'])}",
        was_observable=observable,
        why_system_missed_it=(
            f"no nightly question asked it; fault class {k} ({name}: {desc})"
            + ("" if observable else " — not observable from any store; needs a reading")),
        required_new=(f"a {name} detector (benchmark class {k}); register row "
                      f"{strip_md(row.get('Register row', '—')) or '—'}"),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--on", required=True, help="recorded_on (the act's date)")
    ap.add_argument("--root", default=HEALTH_DATA_DIR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    path = os.path.join(args.root, EXTERNAL_BASENAME)
    known = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    m = re.match(r"(CL-\d+):", json.loads(line).get("what_was_missed", ""))
                    if m:
                        known.add(m.group(1))

    added, skipped, excluded = [], [], []
    for row in fault_rows(args.vault):
        cl = strip_md(row["ID"])
        if cl in SELF_DETECTED:
            excluded.append((cl, SELF_DETECTED[cl]))
            continue
        if cl in known:
            skipped.append(cl)
            continue
        d = discovery_of(row)
        if not args.dry_run:
            record_external_discovery(args.on, d, root=args.root)
        added.append(cl)
    print(f"fault log rows: {len(added) + len(skipped) + len(excluded)}; "
          f"added {len(added)}, already on the ledger {len(skipped)}, "
          f"self-detected (excluded) {len(excluded)}"
          + (" [dry run]" if args.dry_run else ""))
    for cl, why in excluded:
        print(f"  excluded {cl}: {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

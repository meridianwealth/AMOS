"""I34 HC-ROW-INTEGRITY — can the rows of the loops' stores be read as rows?

THE GAP, NAMED BEFORE THE BUILD (R3). The checker asks whether a store is
fresh and whether named fields are present. It never reads a store as rows.
The benchmark's first reading (2026-10-02, ledger addendum 501) planted three
faults into nine stores and the nightly said nothing about any of them: a
final row torn in half, the newest rows written three and four times over,
and a row dated two days after the run day. In the absence of a check, a
store that cannot be parsed past its last line graded GREEN.

WHAT THIS DOES. One pass a night over every row store under the data folders
the loops fill — the list is DERIVED (every `.jsonl` not under a folder
`loop_stages.EXCLUDED_DATA_DIRS` names), so a store added tomorrow is read
tomorrow. Three questions, three receipts:

1. PARSE. Every non-empty line is a JSON row. An unparsable line is named
   with its store and line number. A final line that is torn while a loop is
   mid-write is read a second time before it is reported.
2. REPEAT. Measured on 2026-10-02 over 54 stores: 12 repeat whole lines by
   construction (a paper-state snapshot per cycle, a lesson re-filed), 23
   never have, and 19 are under 30 rows. No hand list says which is which. The first time a store of 30
   rows or more is seen, what it IS gets recorded — repeat-free or not, and
   which id fields are unique on every row. From then on a repeat in a store
   recorded as repeat-free, or in an id field recorded as unique, is named.
   A store that repeats at first sight is counted and listed, not alarmed:
   nothing on record says it should not.
3. FUTURE. A date field later than the run day is named with its store and
   field.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark planted three
instances. This reads every row of every store every night, and the repeat
rule learns each store's nature from the store rather than from the plant.

WHAT IT DOES NOT DO. It does not say a repeating store is wrong (fault log
CL-08 is a CONSUMER counting snapshots as observations, and is not visible
here). It cannot see a bar that is dated today and still open (CL-62, CL-83).
A fault that repeats rows in a store already recorded as repeating is not
seen. What a store was recorded as is changed only by a recorded act, never
by the store drifting: a fault must not teach the check that it is normal.

New rules: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
REPEAT_FLOOR is the estate's own 30-row floor (ruling R-1's "over at least 30
rows"), reused, not chosen here.
"""

from __future__ import annotations

import json
import os
import re
from typing import Sequence, Dict, List, Optional, Tuple

from .ledger import CheckReceipt
from .loop_stages import census_excludes, census_walks  # CL-414: the one exclusion

STATE_BASENAME = "row_integrity_state.json"
REPEAT_FLOOR = 30

#: A date-bearing field, by its name. A field that legitimately holds a later
#: date (an expiry, a next review) belongs in FUTURE_EXEMPT with its reason.
_DATED_FIELD = re.compile(
    rb'"([A-Za-z_]*(?:date|_on|_at|day|period_end)[A-Za-z_]*)"\s*:\s*'
    rb'"(20\d{2}-\d{2}-\d{2})')
FUTURE_EXEMPT: Tuple[str, ...] = ()


def row_stores(root: str = ".") -> List[str]:
    """Every row store the loops fill, repo-relative with forward slashes."""
    data = os.path.join(root, "data")
    out = []
    if not os.path.isdir(data):
        return out
    for folder in sorted(os.listdir(data)):
        base = os.path.join(data, folder)
        if not census_walks(folder) or not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.endswith(".jsonl") and not census_excludes(f"data/{folder}/{name}"):
                out.append(f"data/{folder}/{name}")
    return out


def scan_store(path: str, run_on: str) -> dict:
    """One pass over one store. Counts only; nothing is judged here."""
    seen: Dict[int, int] = {}
    ids: Dict[str, Dict[object, int]] = {}
    carried: Dict[str, int] = {}
    future: Dict[str, int] = {}
    bad: List[int] = []
    rows = dated = 0
    torn_tail = False
    day = run_on.encode("ascii")
    with open(path, "rb") as fh:
        for lineno, raw in enumerate(fh, 1):
            if not raw.strip():
                continue
            rows += 1
            key = hash(raw.rstrip(b"\r\n"))
            seen[key] = seen.get(key, 0) + 1
            try:
                obj = json.loads(raw)
            except ValueError:
                bad.append(lineno)
                torn_tail = not raw.endswith(b"\n")
                continue
            torn_tail = False
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if (k == "id" or k.endswith("_id")) and isinstance(v, (str, int)) \
                            and not isinstance(v, bool):
                        carried[k] = carried.get(k, 0) + 1
                        ids.setdefault(k, {})
                        ids[k][v] = ids[k].get(v, 0) + 1
            for field, when in _DATED_FIELD.findall(raw):
                dated += 1
                if when > day:
                    name = field.decode("ascii", "replace")
                    if name not in FUTURE_EXEMPT:
                        future[name] = future.get(name, 0) + 1
    return {
        "rows": rows, "unparsable": bad, "torn_tail": torn_tail,
        "repeated_lines": sum(c - 1 for c in seen.values() if c > 1),
        "ids": {k: {"distinct": len(v), "rows": carried[k],
                    "repeats": carried[k] - len(v)} for k, v in ids.items()},
        "future": future, "dated_fields": dated}


def _load_state(health_root: str) -> dict:
    p = os.path.join(health_root, STATE_BASENAME)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def row_integrity_receipts(run_on: str, root: str = ".",
                           health_root: Optional[str] = None,
                           read_only: bool = False,
                           shadow: Sequence[str] = ()) -> List[CheckReceipt]:
    """``shadow`` (H68, 2026-10-03): the question ids the detector gate has
    not adopted. A shadowed question still measures; an AMBER it would
    have raised is written as SKIPPED "SHADOW — would read AMBER", so it
    earns adoption on evidence and cannot alarm until it does."""
    health_root = health_root or os.path.join(root, "data", "health")
    state = _load_state(health_root)
    stores = row_stores(root)
    total = 0
    torn: List[str] = []
    repeats: List[str] = []
    futures: List[str] = []
    by_nature = {"repeat-free": 0, "repeating": 0, "short": 0}
    dated = 0
    new_state = dict(state)
    for rel in stores:
        path = os.path.join(root, rel)
        try:
            scan = scan_store(path, run_on)
            if scan["torn_tail"]:
                scan = scan_store(path, run_on)   # a loop may be mid-write
        except OSError as exc:
            torn.append(f"{rel}: unreadable ({type(exc).__name__})")
            continue
        total += scan["rows"]
        dated += scan["dated_fields"]
        if scan["unparsable"]:
            lines = scan["unparsable"]
            torn.append(
                f"{rel}: {len(lines)} unparsable row(s), line "
                f"{', '.join(map(str, lines[:3]))}"
                + (" — the final row stops part-way with no line ending"
                   if scan["torn_tail"] else ""))
        for field, n in sorted(scan["future"].items()):
            futures.append(f"{rel}: {n} row(s) with `{field}` after {run_on}")

        known = state.get(rel)
        if known is None:
            if scan["rows"] < REPEAT_FLOOR or scan["unparsable"]:
                by_nature["short"] += 1
                continue
            known = {"established_on": run_on, "rows": scan["rows"],
                     "repeat_free": scan["repeated_lines"] == 0,
                     "unique_ids": sorted(
                         k for k, v in scan["ids"].items()
                         if v["repeats"] == 0 and v["rows"] == scan["rows"])}
            new_state[rel] = known
        by_nature["repeat-free" if known["repeat_free"] else "repeating"] += 1
        if known["repeat_free"] and scan["repeated_lines"]:
            repeats.append(f"{rel}: {scan['repeated_lines']} repeated row(s) in "
                           f"a store recorded repeat-free on "
                           f"{known['established_on']} at {known['rows']} rows")
        for field in known.get("unique_ids", ()):
            got = scan["ids"].get(field)
            if got and got["repeats"]:
                repeats.append(f"{rel}: `{field}` repeats on {got['repeats']} "
                               f"row(s); it was unique on every row on "
                               f"{known['established_on']}")

    if not read_only and new_state != state:
        os.makedirs(health_root, exist_ok=True)
        tmp = os.path.join(health_root, STATE_BASENAME + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(new_state, fh, indent=1, sort_keys=True)
        os.replace(tmp, os.path.join(health_root, STATE_BASENAME))

    def receipt(qid: str, checker: str, problems: List[str], green: str,
                what: str) -> CheckReceipt:
        if problems:
            more = f" (+{len(problems) - 6} more)" if len(problems) > 6 else ""
            outcome, detail = "AMBER", f"{what}: " + "; ".join(problems[:6]) + more
        else:
            outcome, detail = "GREEN", green
        if not stores:
            outcome, detail = "SKIPPED", "UNMEASURED — no row store found under data/"
        if qid in shadow and outcome == "AMBER":
            outcome, detail = "SKIPPED", (
                "SHADOW — not adopted by the detector gate, so not raised; it "
                "would read AMBER: " + detail)
        return CheckReceipt(
            run_on=run_on, checker=checker, component_no=50,
            component_label="Harness itself", question_id=qid, outcome=outcome,
            seed=None, inputs_note=f"{len(stores)} row stores under data/, "
                                   f"{total} rows" + ("; shadow" if qid in shadow else ""),
            detail=detail)

    return [
        receipt("HC.row.parse", "GROUNDED", torn,
                f"every row parses: {len(stores)} stores, {total} rows",
                f"{len(torn)} store(s) cannot be read as rows"),
        receipt("HC.row.repeat", "GROUNDED", repeats,
                f"no repeat in the {by_nature['repeat-free']} stores recorded "
                f"repeat-free; {by_nature['repeating']} repeat by construction "
                f"and {by_nature['short']} are under {REPEAT_FLOOR} rows or "
                "unreadable — neither is judged",
                f"{len(repeats)} repeat(s) where the store's own record says "
                "there were none"),
        receipt("HC.row.future", "GROUNDED", futures,
                f"no date field is later than {run_on} ({dated} dated fields "
                "read)",
                f"{len(futures)} field(s) dated after the run day"),
    ]

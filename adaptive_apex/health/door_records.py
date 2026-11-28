"""I16 HC-DOOR-TALLY and I17 HC-VERDICT-REPLAY — can a gate reject, and does
its record reproduce its own verdict?

THE GAP, NAMED BEFORE THE BUILD (R3). The checker asks whether a gate ran and
left a receipt. It never asks whether the gate has ever come out the other
way, or whether the verdict it stored follows from the value and threshold
stored beside it (fault log CL-20). In that absence two creation doors that
cannot fail (CL-02, CL-03) and two that store a value their verdict was not
judged by (CL-79) were graded GREEN for a month.

WHAT THIS DOES. It finds every DOOR RECORD in the row stores — any object
carrying `state`, `value` and `threshold` together, wherever it sits in a row;
the list of doors is derived from the data, not written here — and asks three
things of each door with thirty judged rows or more:

1. TALLY. Has it ever been FAILED? A door with thirty or more verdicts and
   not one rejection is named.
2. EQUAL. On how many rows does the value EQUAL the threshold it was compared
   with? Thirty or more is named: a quantity compared with itself.
3. REPLAY. A door's verdict should follow from one comparison of its value
   with its threshold. Which comparison is learned from the door's own rows
   (the one more of them satisfy); the rows that satisfy neither reading are
   counted, and a door with any is named.

Measured on the live estate the day this was written (2026-10-02), with no
door named in this file: `regime_lag` PASSED on 2,038 of 2,038 rows;
`drawdown_envelope` never FAILED and equal to its own threshold on 948 rows;
`kc1_risk_gate` and `kc2_return_floor` with 321 and 310 rows that do not
replay. Those are the four logged faults. `cost_speed_limit` and
`sample_sufficiency` replay on every row and have rejected, and are not named.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It names the logged doors
without knowing them, so it names the next one — in any store, at any depth.

WHAT IT DOES NOT DO. A verdict that is not stored as a state-value-threshold
record is not a door here (a boolean beside a p-value, a verdict word on a
parity row). A door that is healthy and simply has never met a failing input
is named by rule 1 all the same: the rule says the record cannot show the
gate rejecting, which is true, and a human closes it.

New rules: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
DOOR_FLOOR is the estate's 30-row floor (ruling R-1), reused.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Iterator, List, Optional, Tuple

from .ledger import CheckReceipt
from .row_integrity import row_stores

DOOR_FLOOR = 30
PASSED, FAILED = "PASSED", "FAILED"


def _doors(obj, path: str = "") -> Iterator[Tuple[str, dict]]:
    if isinstance(obj, dict):
        if "state" in obj and "value" in obj and "threshold" in obj:
            yield path, obj
        for k, v in obj.items():
            yield from _doors(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _doors(v, path + "[]")


def tally_store(path: str) -> Dict[str, dict]:
    """door path -> counts, for one store."""
    out: Dict[str, dict] = {}
    with open(path, "rb") as fh:
        for raw in fh:
            if b'"threshold"' not in raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            for door, rec in _doors(row):
                t = out.setdefault(door, {"states": {}, "equal": 0, "numeric": 0,
                                          "fits_ge": 0, "fits_le": 0})
                state = str(rec.get("state"))
                t["states"][state] = t["states"].get(state, 0) + 1
                v, th = rec.get("value"), rec.get("threshold")
                if (isinstance(v, (int, float)) and isinstance(th, (int, float))
                        and not isinstance(v, bool) and not isinstance(th, bool)):
                    if v == th:
                        t["equal"] += 1
                    if state in (PASSED, FAILED):
                        t["numeric"] += 1
                        t["fits_ge"] += (v >= th) == (state == PASSED)
                        t["fits_le"] += (v <= th) == (state == PASSED)
    return out


def door_findings(root: str = ".") -> Tuple[List[dict], int, int]:
    """(findings, doors read, doors with DOOR_FLOOR judged rows)."""
    merged: Dict[str, dict] = {}
    where: Dict[str, List[str]] = {}
    for rel in row_stores(root):
        try:
            got = tally_store(os.path.join(root, rel))
        except OSError:
            continue
        for door, t in got.items():
            m = merged.setdefault(door, {"states": {}, "equal": 0, "numeric": 0,
                                         "fits_ge": 0, "fits_le": 0})
            for s, n in t["states"].items():
                m["states"][s] = m["states"].get(s, 0) + n
            for k in ("equal", "numeric", "fits_ge", "fits_le"):
                m[k] += t[k]
            where.setdefault(door, []).append(rel)
    findings: List[dict] = []
    judged_doors = 0
    for door in sorted(merged):
        t = merged[door]
        judged = t["states"].get(PASSED, 0) + t["states"].get(FAILED, 0)
        if judged < DOOR_FLOOR:
            continue
        judged_doors += 1
        name = door.rsplit(".", 1)[-1]
        stores = ", ".join(where[door])
        if t["states"].get(FAILED, 0) == 0:
            findings.append({"door": name, "rule": "tally", "text": (
                f"`{name}` has never rejected: PASSED on {t['states'][PASSED]} "
                f"of {judged} verdicts ({stores})")})
        if t["equal"] >= DOOR_FLOOR:
            findings.append({"door": name, "rule": "equal", "text": (
                f"`{name}` stores a value equal to its own threshold on "
                f"{t['equal']} rows ({stores})")})
        if t["numeric"] >= DOOR_FLOOR:
            best = max(t["fits_ge"], t["fits_le"])
            if best < t["numeric"]:
                way = "at or above" if t["fits_ge"] >= t["fits_le"] else "at or below"
                findings.append({"door": name, "rule": "replay", "text": (
                    f"`{name}`: {t['numeric'] - best} of {t['numeric']} "
                    "verdicts do not follow from the stored value and "
                    f"threshold (most pass {way} it) ({stores})")})
    return findings, len(merged), judged_doors


def door_receipts(run_on: str, root: str = ".") -> List[CheckReceipt]:
    findings, n_doors, n_judged = door_findings(root)

    def receipt(qid: str, rule: str, green: str, what: str) -> CheckReceipt:
        mine = [f["text"] for f in findings if f["rule"] == rule]
        if n_doors == 0:
            outcome, detail = "SKIPPED", ("UNMEASURED — no door record (state, "
                                          "value, threshold) found in any row store")
        elif mine:
            more = f" (+{len(mine) - 6} more)" if len(mine) > 6 else ""
            outcome, detail = "AMBER", f"{what}: " + "; ".join(mine[:6]) + more
        else:
            outcome, detail = "GREEN", green
        return CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=50,
            component_label="Harness itself", question_id=qid, outcome=outcome,
            seed=None, inputs_note=f"{n_doors} doors found in the row stores, "
                                   f"{n_judged} with {DOOR_FLOOR} verdicts or more",
            detail=detail)

    return [
        receipt("HC.door.tally", "tally",
                f"every one of the {n_judged} doors has rejected at least once",
                "door(s) with no rejection on record"),
        receipt("HC.door.equal", "equal",
                f"no door among {n_judged} is compared with itself",
                "door(s) whose value equals its own threshold"),
        receipt("HC.door.replay", "replay",
                f"every verdict of the {n_judged} doors follows from its stored "
                "value and threshold",
                "door(s) whose record does not reproduce its verdict"),
    ]

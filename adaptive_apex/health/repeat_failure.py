"""I10 HC-OUTCOME, the repeat-failure half — is a station failing cycle after
cycle with nothing escalating it?

THE GAP, NAMED BEFORE THE BUILD (R3). The loops write each station's return
code into their progress rows. The checker reads whether those stores are
fresh, never what the codes say. The benchmark planted a station failing on
each of the newest forty cycles, twice, and the nightly said nothing (ledger
addenda 501 and 502). And the estate's own record holds a real one: the
fabric's tick returned non-zero on eleven consecutive cycles and no receipt
mentions it. The logged faults of this class are CL-63, CL-66 and CL-67 —
one failure, repeated, remembered by nothing.

WHAT THIS DOES. It finds every return-code field in the row stores — a field
named `rc` or ending `_rc`, at any depth; the list is derived from the data —
and reads the run of non-zero codes at the END of each. Three or more in a
row is named, with the store, the field and the length of the run. Three is
the estate's own count for "this is no longer one bad cycle" (the freeze
policy's three consecutive ambers), reused, not chosen here.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark planted into one
store. This reads every return code any loop records, including a station
added tomorrow.

WHAT IT DOES NOT DO. A failure that is not recorded as a return code — an
exception swallowed into a prose log line, a lesson re-filed every day — is
not seen. A run that ended before tonight is history and is not raised: on
2026-10-02 no run was open, and the eleven-cycle one above was not.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).

*Dated addition, 2026-12-18 (F211 / CL-1248, session A6; R-CL1248-1
PROVISIONAL, note research/R-CL1248-loop-recorded-error.md):* the first gap
in WHAT IT DOES NOT DO is now READ for the standing loops. A loop that catches
a failure and writes it onto its progress row ("loud, never fatal" in
scripts/loop_fabric.py) wrote it where nothing looked: the fabric's
`presence_refresh_error` stood on 176 cycles from 2026-12-08 while the
loop-stage census read the fabric GREEN, and no page named it; the tester's
seven nested `*_error` fields carried MemoryError on up to 57 cycles.
`loop_error.error_fields` (re-exported here) names a row's non-empty fields called `error`, `errors`,
`*_error` or `*_errors`, at any depth (the grammar the writers use; no list,
so a field added tomorrow is read). `loop_error.open_error_run` reads a progress ledger
BACKWARD from its end and stops at the first clean row, so an alert poll on
creation's 117 MB ledger reads one block. Its consumers: loop_stages caps a
GREEN stage4/stage5 to AMBER over an open run of RUN_FLOOR or more, and
alerts.rules.loop_recorded_error pages once per loop episode. The receipt
below is unchanged: it still reads return codes only.

DECLARED, NOT DETECTED: a loop alternating one clean cycle with one failing
cycle never forms a run, so it is never capped or paged (the duration-reset
objection, SRE Workbook ch. 5; on the record no such pattern exists, and the
gate scripts/mc_cl1248_loop_error.py M7 pins it as stated).
"""

from __future__ import annotations

import json
import os
from typing import Dict, Iterator, List, Tuple

from .ledger import CheckReceipt
from .row_integrity import row_stores

QUESTION_ID = "HC.repeat_failure"
# CL-1248: RUN_FLOOR (3) lives with the loop-error reader, one value for both;
# the reader's names are re-exported here, where the gap was declared.
from .loop_error import (ERROR_FIELD, RUN_FLOOR, LoopErrorRun,  # noqa: E402,F401
                         error_fields, loop_error_runs, open_error_run)


def _codes(obj, path: str = "") -> Iterator[Tuple[str, int]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if ((k == "rc" or k.endswith("_rc")) and isinstance(v, int)
                    and not isinstance(v, bool)):
                yield p, v
            else:
                yield from _codes(v, p)
    elif isinstance(obj, list):
        for v in obj:
            yield from _codes(v, path + "[]")


def open_runs(path: str) -> Dict[str, Tuple[int, int]]:
    """field -> (length of the non-zero run at the end, rows carrying it)."""
    run: Dict[str, int] = {}
    seen: Dict[str, int] = {}
    with open(path, "rb") as fh:
        for raw in fh:
            if b'rc"' not in raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            for field, code in _codes(row):
                seen[field] = seen.get(field, 0) + 1
                run[field] = run.get(field, 0) + 1 if code != 0 else 0
    return {f: (run[f], seen[f]) for f in seen}


def repeat_failure_receipt(run_on: str, root: str = ".") -> CheckReceipt:
    failing: List[str] = []
    fields = stores = 0
    for rel in row_stores(root):
        try:
            got = open_runs(os.path.join(root, rel))
        except OSError:
            continue
        if got:
            stores += 1
        for field, (run, n) in sorted(got.items()):
            fields += 1
            if run >= RUN_FLOOR:
                failing.append(f"{rel}: `{field}` is non-zero on each of the "
                               f"newest {run} cycles (of {n} recorded)")
    if fields == 0:
        outcome, detail = "SKIPPED", ("UNMEASURED — no return-code field found "
                                      "in any row store")
    elif failing:
        more = f" (+{len(failing) - 6} more)" if len(failing) > 6 else ""
        outcome, detail = "AMBER", (
            f"{len(failing)} station(s) failing cycle after cycle: "
            + "; ".join(failing[:6]) + more)
    else:
        outcome, detail = "GREEN", (
            f"no station is in a run of {RUN_FLOOR} or more failing cycles "
            f"({fields} return-code fields in {stores} stores read)")
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{fields} return-code fields in {stores} row stores",
        detail=detail)

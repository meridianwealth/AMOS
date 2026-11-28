"""F29 RESTATED-CACHES: register row L68 and CL-120's two cells.
Session prod-2f, 2026-10-16, addendum 761. Row-by-row and REFUSING: every line
this script does not own must be byte-identical before and after, and each
target must be found exactly once in its expected shape, or nothing is written.
The door's CL-285 row (logged by the same session through `tools/log_fault.py`)
is already in the file and is not touched here.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

L68 = (
    "| L68 | DONE | CR-RESTATED-CACHES | A judged trial carried no fingerprint of the bytes it was scored on; "
    "the cache overwrote them on every refresh (CL-120) | engineering | BUILT 2026-10-16 (addendum 761). "
    "`adaptive_apex/series/fingerprint.py`: the identity of a series as PUBLISHED (sha256 over the CSV body, "
    "one block per calendar year) and as CONSUMED (`date,repr(value)`), and `locate` - where a later vintage "
    "differs: SAME / EXTENDED / BACK_ADJUSTED through a year / CORRECTED in named years / RESPANNED, `ambiguous` "
    "where only the first shared year differs. `adaptive_apex/data_vendors/market_data.py` `_publish` stamps "
    "every cache sidecar with `content_digest` and `content_blocks` from the exact text written and appends one "
    "row per publish to the vintage ledger `data/cache/vintages/<stem>.jsonl` (digest, every block, the change "
    "against the previous row), never stopping a publish. `scripts/loop_background.py`: `prepare_instrument` "
    "reads the source identity before the trusted-prefix cut; `judge_survivor` computes the `data` block from "
    "the series as handed in BEFORE the held-out batch trial is registered, carries the consumed digest in its "
    "basis, and writes `data` (consumed, source, prior reads by vintage) on every judged row; the doors, `final` "
    "and the holdout discipline read nothing of it (`decide`'s signature pinned). `scripts/restated_trials.py` "
    "reads every judged row against the cache as it is now: 5,485 UNRECORDED today (all predate the fold). "
    "Gate GREEN on 1,200 worlds, 4 of 4 plants RED (the row's old identity, `data_as_of`, fails the money "
    "invariant on 121 of 121 restated worlds). Real leg: 74 live US pairs - 33 EXTENDED, 32 BACK_ADJUSTED, "
    "8 CORRECTED, 1 RESPANNED; the pre-registered flip prediction HELD: 20 of 704 (pair, family) cells (2.84%) "
    "flip the direction screen between the two vintages, macd 7 of them. **LEFTOVERS:** pre-sample blocks cut "
    "against a loop series that has since moved, 8 of 76 discontinuous, one overlapping - `CL-285`; whether a "
    "RESTATED judged trial is re-judged on the new vintage - `RULING` raised for Hussain (the row's own \"its "
    "own question\"; options and the flip evidence in the hand-off); the 5,485 judged rows on the stores read "
    "UNRECORDED for ever - `LIMIT - by ruling, re-deriving an identity would be inventing a record`; no bars "
    "are retained, a RESTATED row is located to a year and never reproduced bar for bar - `LIMIT - by design "
    "(addendum 132)`; a change confined to the first shared year is ambiguous between a correction and a "
    "back-adjustment at year granularity - `LIMIT - measured, flagged`; a vendor change to the number of "
    "decimals re-writes every text digest while the consumed digest does not move - `LIMIT - measured, both "
    "recorded`; the vintage ledger is empty until the daemon's ensure restarts the loop on this code - "
    "`LIMIT - by design` | nothing blocks it | 2 | creation | M14 | `tests/test_f29_restated_caches.py` (26) | "
    "`scripts/mc_f29_restated_caches.py` GREEN (seeds 29, 120, fresh 20261016; 4 of 4 plants RED; "
    "`artifacts/mc_f29_restated_caches_2026-10-16.json`) | addendum 761 |"
)

OLD_TAIL = "| — | OPEN (logged 2026-10-07, addendum 615, CL-64's triangle) |"
NEW_TAIL = ("| L68 | ~~OPEN~~ FOLDED 2026-10-16 as `CR-RESTATED-CACHES` (row L68, addendum 761) - "
            "logged 2026-10-07, addendum 615, CL-64's triangle |")


def main() -> int:
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    # 1. CL-120's two cells: the row's tail must read exactly OLD_TAIL
    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-120** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-120 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith(OLD_TAIL):
        print(f"REFUSE: CL-120's tail is not the expected shape: {lines[i][-90:]!r}"); return 1
    lines[i] = lines[i][: -len(OLD_TAIL)] + NEW_TAIL
    touched.add(i)

    # 2. L68 directly after L67, which must exist once and L68 must not
    if any(l.startswith("| L68 |") for l in lines):
        print("REFUSE: L68 already present"); return 1
    l67 = [i for i, l in enumerate(lines) if l.startswith("| L67 |")]
    if len(l67) != 1:
        print(f"REFUSE: L67 found {len(l67)} times"); return 1
    item = L68.split(" | ")[3]
    if len(item) > 120:
        print(f"REFUSE: Item cell {len(item)} chars > 120 (REG-37c)"); return 1
    lines.insert(l67[0] + 1, L68)

    # 3. PROOF: every other pre-existing line byte-identical, in order
    shifted = [l for j, l in enumerate(lines) if j != l67[0] + 1]
    for j, (a, b) in enumerate(zip(before, shifted)):
        if j in touched:
            continue
        if a != b:
            print(f"REFUSE: line {j + 1} would change"); return 1
    if len(shifted) != len(before):
        print("REFUSE: line count drifted"); return 1

    tmp = REG.with_suffix(".md.f29tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"WROTE L68 + CL-120's two cells; {len(before) - len(touched)} other lines proven identical")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main())

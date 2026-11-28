"""CL-236 (F22 third fold, 2026-10-16): VOID the no-op gate's planted
creation-loop rows in the live lineage ledger, append-only.

THE RULE, stated before it is applied: a `creation.loop` row whose tick is
the no-op gate's pinned run day (`scripts/mc_loop_stage_noop.py` RUN_ON,
2026-09-30, tick 20260930) and which was written AFTER the creation loop had
already written a LATER tick to the same ledger. The live loop's tick is the
date it runs on, which never goes backwards within the loop, so such a row
was not the loop's.

WHY THE RULE IS NARROW. The general form, "any row whose tick is below its
task's own earlier maximum", also selects 190 tester rows at tick 20260903
(lines 2205-2896). Those are REAL: the tester's own progress ledger holds 43
cycles at `cycle_on` 2026-09-03, interleaved late, because the daemon
manager launched it on a literal stale date until commit efb7d7b
(2026-09-18). A void on the general rule would destroy observations; this
one is pinned to the harness's own day and task.

CORROBORATION, printed, never part of the rule: the selected rows must sit
between the harness's first commit (5d1bf01, 2026-10-07) and its hermetic
fix (3395ef5, 2026-10-13), read off the tester rows interleaved around them;
the one real creation cycle of 2026-09-30 (10 rows, written before the
harness existed) must NOT be selected. The script refuses unless the
selection is exactly the measured 3,190 rows.

    py -3.14 tools/fold_pending/F22_void_cl236_lineage_rows.py [--write]

Run once; a second run writes nothing (`LineageRecorder.void` refuses a void
of the same ranges).
"""

from __future__ import annotations

import json
import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.health.graphs import LineageRecorder  # noqa: E402

TASK, TICK = "creation.loop", 20260930
EXPECTED_ROWS = 3190            # measured 2026-10-16, station 1
WINDOW = (20261007, 20261013)   # tester ticks bracketing the harness's life
VOIDED_ON = "2026-10-16"
RULE = ("creation.loop rows at tick 20260930 (the no-op gate's pinned "
        "RUN_ON) written after the creation loop had written a later tick")
REASON = ("planted, not observed: scripts/mc_loop_stage_noop.py drove the "
          "creation loop's main() with its working directory at the repo "
          "from 2026-10-07 until commit 3395ef5 (2026-10-13), and its lineage "
          "probe wrote here (fault CL-236); voided by the F22 third fold, "
          "append-only")


def select(rows):
    """1-based line numbers the rule selects, over parsed rows (None for a
    blank or VOID line)."""
    seen_max, out = 0, []
    for n, r in enumerate(rows, 1):
        if not r or r.get("task") != TASK:
            continue
        if r["tick"] == TICK and seen_max > TICK:
            out.append(n)
        seen_max = max(seen_max, r["tick"])
    return out


def main() -> int:
    write = "--write" in sys.argv
    rec = LineageRecorder(root=str(REPO / "data" / "health"))
    rows = []
    for line in rec._raw_lines():
        try:
            r = json.loads(line)
        except ValueError:
            r = None
        rows.append(r if isinstance(r, dict) and "task" in r else None)
    lines = select(rows)
    real = [n for n, r in enumerate(rows, 1)
            if r and r.get("task") == TASK and r["tick"] == TICK and n not in lines]
    near = [r["tick"] for n, r in enumerate(rows, 1)
            if r and r.get("task") == "tester.loop" and lines and lines[0] - 60 <= n <= lines[-1] + 60]
    print(f"selected {len(lines)} rows, lines {lines[:1]}..{lines[-1:]}; "
          f"left as real: {len(real)} at lines {real[:1]}..{real[-1:]}; "
          f"tester ticks around them {min(near) if near else None}..{max(near) if near else None}")
    if len(lines) != EXPECTED_ROWS or len(real) != 10:
        print(f"REFUSED: the selection is not the measured {EXPECTED_ROWS} rows with "
              "one real cycle left (10 rows); nothing written")
        return 2
    if not near or min(near) < WINDOW[0] or max(near) > WINDOW[1]:
        print(f"REFUSED: the rows are not bracketed by the harness's life {WINDOW}")
        return 2
    if not write:
        print("dry run: --write appends one VOID row")
        return 0
    wrote = rec.void(lines, rule=RULE, reason=REASON, voided_on=VOIDED_ON)
    print("VOID appended" if wrote else "already voided: nothing written")
    events = rec.events()
    print(f"the reader now returns {len(events)} events, {rec.voided} voided, "
          f"problems {rec.void_problems}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

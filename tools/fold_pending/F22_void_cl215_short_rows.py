"""CL-215 (F22, 2026-10-13): VOID the four planted SHORT cells F70 did not.

F70 (addendum 695) voided the four `STALE0..3-USD.CC` rows the harness wrote
into the live park store. Station 1 of this fold found the harness had written
EIGHT: `SHORT0..3-USD.CC@1d@eodhd` (check `history_floor`, kind MORE_HISTORY)
at the lines just before them, still PARKED and counted in CL-212's open item.
This appends one VOID row each through the store's own lock
(`data_gaps.Ledger.void`), never rewriting a line. It touches only keys whose
newest row is a PARKED row the harness's synthetic world wrote, proved by its
`run_on` (the harness's pinned 2026-09-30) and the world's exact measured
shortfall, and refuses otherwise. Run once; a second run writes nothing.

    py -3.14 tools/fold_pending/F22_void_cl215_short_rows.py [--write]
"""

from __future__ import annotations

import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import data_gaps as gaps  # noqa: E402

RUN_ON = "2026-10-13"
REASON = ("planted by a harness, not observed: the synthetic world of "
          "scripts/mc_loop_stage_noop.py reached the live park store (fault "
          "CL-215); voided by the F22 fold, append-only")
KEYS = [(f"SHORT{i}-USD.CC@1d@eodhd", "history_floor") for i in range(4)]


def main() -> int:
    write = "--write" in sys.argv
    led = gaps.Ledger(str(REPO / gaps.PARK_STORE))
    for key in KEYS:
        row = led.state.get(key)
        if row is None:
            print(f"ABSENT   {key}")
            continue
        if row.get("state") == gaps.VOID:
            print(f"ALREADY  {key}")
            continue
        if not (row.get("state") == gaps.PARKED and row.get("run_on") == "2026-09-30"
                and row.get("measured") == "300 bars < 504"):
            print(f"REFUSED  {key}: not the harness's row: {row.get('state')} "
                  f"{row.get('run_on')} {row.get('measured')!r}")
            return 1
        if write:
            led.void(cell=key[0], check=key[1], run_on=RUN_ON, reason=REASON)
            print(f"VOIDED   {key}")
        else:
            print(f"WOULD    {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

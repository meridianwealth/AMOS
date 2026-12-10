"""Read the stage-head queue A/B (F08 / CL-975, R-CL975-1, PROVISIONAL) — read-only.

    py -3.14 tools/queue_ab_readout.py [--repo PATH] [--json]

Totals each half's charged looks from `data/loop_state/bg_hunt_allocation.jsonl` (sweep_end rows carrying
`queue_ab`) and its FINAL PASS rows from `data/loop_state/bg_progress.jsonl`, then applies
`queue_ab.readout`: NOT_YET until both halves hold the horizon (146,552 looks), then ONE reading. It writes
nothing and adopts nothing; a WORKS reading is Hussain's to adopt.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import hunt_allocation as ha  # noqa: E402
from adaptive_apex.research import queue_ab as qa  # noqa: E402


def _rows(path: Path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip().strip("\x00")
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=str(REPO))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    state = Path(a.repo) / "data" / "loop_state"
    looks, passes, beside = qa.tally(_rows(state / "bg_hunt_allocation.jsonl"),
                                     _rows(state / "bg_progress.jsonl"), arm_of=ha.arm_of)
    r = qa.readout(looks=looks, passes=passes, beside=beside)
    if a.json:
        print(json.dumps(r.as_dict(), indent=2, sort_keys=True))
    else:
        print(f"queue A/B ({qa.NOTE}), PROVISIONAL: {r.reading} - {r.does}")
        print(f"  looks   treatment {looks[qa.TREATMENT]:,} / control {looks[qa.CONTROL]:,} "
              f"(horizon {qa.HORIZON_LOOKS:,} each)")
        print(f"  passes  treatment {passes[qa.TREATMENT]} / control {passes[qa.CONTROL]}"
              + (f"; p {r.p_value:.4f}" if r.p_value is not None else ""))
        print(f"  beside  {json.dumps(beside, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""RP-COORD-1's speed measures and its 14-day forward block (F149 / CL-616 role 2). Read-only, except `keep`, which appends the extracted events to the live store `data/governance/coord_events.jsonl` (CL-1341).

    py -3.14 tools/coord_speed.py baseline                       # S1-S4 on the baseline window (section 10.5)
    py -3.14 tools/coord_speed.py candidates [--day0 ISO] --out F  # the S3 candidates, for the labeller ONLY
    py -3.14 tools/coord_speed.py score [--day0 ISO] [--labels F]  # the block's verdict, or PENDING and why
    py -3.14 tools/coord_speed.py keep                           # keep the events past the 30-day sweep (CL-1341)

--day0 defaults to the pinned day 0 (C.BLOCK_DAY0, 2026-11-13T20:09Z).

The labeller's file is {"C1": true, "C2": false, ...}: true where the message is Hussain asking after the
status of work he expected to be done or moving. The rules are `adaptive_apex/governance/coord_speed.py`.
The clock is read once, here, for "is the block complete".
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import coord_speed as C  # noqa: E402

PROJECT = os.path.join(os.path.expanduser("~"), ".claude", "projects",
                       "C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod")


def _live():
    from adaptive_apex.governance import live_root as LR
    return LR.live_root(str(REPO))


def _events(since: str):
    """F149 / CL-1341: the KEPT events (`data/governance/coord_events.jsonl` of the live tree) merged with what
    is still on disk, so a transcript the client has deleted no longer deletes the evidence."""
    return C.merged(C.read_kept(_live()), C.extract(C.coordinator_transcripts(PROJECT, since)))


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("baseline")
    sub.add_parser("keep")
    c = sub.add_parser("candidates")
    c.add_argument("--day0", default=C.BLOCK_DAY0)
    c.add_argument("--out", required=True)
    s = sub.add_parser("score")
    s.add_argument("--day0", default=C.BLOCK_DAY0)
    s.add_argument("--labels")
    a = ap.parse_args(argv)
    if a.cmd == "keep":
        fresh = C.extract(C.coordinator_transcripts(PROJECT, C.BASELINE_START[:10]))
        added = C.keep(_live(), fresh)
        print(json.dumps({"on_disk": len(fresh), "added": added, "kept": len(C.read_kept(_live())),
                          "store": C.record_path(_live())}, indent=1))
        return 0
    if a.cmd == "baseline":
        E = _events(C.BASELINE_START[:10])
        w = C.baseline_window(E)
        m1, c1 = C.s1(w)
        m2, c2 = C.s2(w)
        print(json.dumps({"S1": dict(C.quant(m1), censored=c1), "S2": dict(C.quant(m2), censored=c2),
                          "S3_candidates": len(C.s3_candidates(w)), "S4_per_day": C.baseline_s4(E),
                          "window": [C.BASELINE_START, C.BASELINE_END]}, indent=1))
        return 0
    E = _events(a.day0[:10])
    if a.cmd == "candidates":
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(C.candidates(C.window(E, a.day0, C.BLOCK_DAYS)), fh, indent=1)
        print(f"wrote the candidates to {a.out}")
        return 0
    labels = json.load(open(a.labels, encoding="utf-8")) if a.labels else None
    base = C.baseline_s4(_events(C.BASELINE_START[:10]))
    now = _dt.datetime.now(_dt.timezone.utc).isoformat().replace("+00:00", "Z")
    print(json.dumps(C.score_block(E, a.day0, labels, base, now=now), indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())

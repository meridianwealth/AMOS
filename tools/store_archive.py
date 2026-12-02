"""STORE ARCHIVE — the command line over `adaptive_apex/governance/store_archive.py` (F177 / CL-702,
PROVISIONAL; ruling R-CL702-1 asked).

    py -3.14 tools/store_archive.py write  SRC_DIR DEST_DIR --source-rel REL --on YYYY-MM-DD --why TEXT
    py -3.14 tools/store_archive.py verify DEST_DIR [--source SRC_DIR]

`write` reads the store (never writes, moves or removes a source byte), publishes a NEW archive
folder whole, then verifies it against the source and exits 1 if it does not hold. `verify` restores
every frame; with `--source` it also holds them to the source re-read (the proof a removal needs).
Removing a source is NOT a verb here: it is a governance act (R-CL702-1).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance import store_archive as SA  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    w = sub.add_parser("write")
    w.add_argument("src")
    w.add_argument("dest")
    w.add_argument("--source-rel", required=True)
    w.add_argument("--on", required=True)
    w.add_argument("--why", required=True)
    v = sub.add_parser("verify")
    v.add_argument("dest")
    v.add_argument("--source")
    a = ap.parse_args(argv)
    try:
        if a.verb == "write":
            frames, man = SA.archive(a.src, taken_on=a.on, source_rel=a.source_rel, why=a.why)
            SA.publish(a.dest, frames, man)
            man2, fr2 = SA.load(a.dest)
            why = SA.verify(man2, fr2, source=a.src)
        else:
            man2, fr2 = SA.load(a.dest)
            why = SA.verify(man2, fr2, source=a.source)
    except SA.Refused as e:
        print(f"REFUSED: {e}")
        return 2
    total = sum(m["bytes"] for m in man2["files"].values())
    frames_b = sum(len(x) for x in fr2.values())
    print(json.dumps({"verb": a.verb, "archive": a.dest, "holds": not why, "why": why,
                      "files": len(man2["files"]), "source_bytes": total, "frame_bytes": frames_b,
                      "against_source": a.verb == "write" or bool(getattr(a, "source", None))}, indent=1))
    return 0 if not why else 1


if __name__ == "__main__":
    sys.exit(main())

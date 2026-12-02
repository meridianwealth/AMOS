r"""Which instruction files did each session receive? (F171 / CL-691, R-CL691-1 L2, PROVISIONAL)

    py -3.14 tools/instruction_loads.py scan [--since 2026-12-01]   # read the transcripts, keep nothing
    py -3.14 tools/instruction_loads.py keep                        # keep the digest past the 30-day sweep
    py -3.14 tools/instruction_loads.py kept [--since 2026-12-01]   # read the kept digest

The reading and the keeping are `adaptive_apex/governance/instruction_loads.py`; read its docstring.
`keep` writes the live store `data/governance/instruction_loads.jsonl` of the live tree.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    from adaptive_apex.governance import instruction_loads as IL
    from adaptive_apex.governance import live_root as LR
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=("scan", "keep", "kept"))
    ap.add_argument("--since", default=None)
    a = ap.parse_args(argv)
    if a.verb == "kept":
        print(json.dumps(IL.summary(IL.read(LR.live_root(ROOT)), a.since), indent=1))
        return 0
    s = IL.scan(IL.transcripts())
    head = {"rows": len(s["rows"]), "unparseable_lines": len(s["bad"]), "unreadable_files": s["unreadable"]}
    if a.verb == "keep":
        head["added"] = IL.keep(LR.live_root(ROOT), s["rows"])
        print(json.dumps(head, indent=1))
        return 0
    head["summary"] = IL.summary(s["rows"], a.since)
    print(json.dumps(head, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

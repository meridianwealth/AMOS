"""CL-1077 replay: the ask-readiness verdict of every R1-bound note, under the code at CODE_ROOT, read from the
git history of REPO. Run once with CODE_ROOT = a HEAD extract (the code before CL-1077) and once with the
fixed tree; the two outputs are compared note by note (research/R-CL1077-refetch-scheme-less.md section 13).
Deterministic: git and files only; no clock.

usage: py -3.14 research/cl1077/replay_verdicts.py CODE_ROOT REPO NOTES_JSON
"""
from __future__ import annotations

import json
import sys


def main() -> int:
    code_root, repo, notes_json = sys.argv[1:4]
    sys.path.insert(0, code_root)
    from adaptive_apex.governance import ask_readiness as AR
    notes = [r["note"] for r in json.load(open(notes_json, encoding="utf-8"))["notes"]
             if r["first"] >= "2026-11-30"]
    out = {}
    for n in notes:
        v = AR.check(repo, n)
        out[n] = {"ready": v.ready, "r1": [f for f in v.findings if f.startswith("R1")],
                  "refetch": v.facts.get("refetch"), "not_held": v.facts.get("refetch_not_held")}
    print(json.dumps(out, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

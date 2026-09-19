"""Re-emit the cs_momentum spawn RECORD with the retirement citing its
ruling — build order line 15, the C-class act on WO-2026-09-05-0004
(finding F-MECH-CORRECT-Q31.C1: "retirement does not cite the gate's
ruling").

WHY A RE-EMIT AND NOT A RE-RUN: scripts/spawn_cs_momentum.py re-running
`run_simplicity_gate` would RESOLVE every member cell and both
comparisons in kc4_pool.jsonl a second time — the counted-trials pool is
append-only and re-counting a consumed trial is the R-002 shape. The
verdict is unchanged; only the record's `retired_reason` field lacked
the citation the gate now writes (simplicity_gate.py, same commit). This
script rewrites that one field from the stored verdict and stamps the
re-emit on the record; nothing is recomputed, the pool is untouched.

Usage: python scripts/reemit_cs_momentum_record.py --on 2026-09-19 [--path ...]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(REPO, "data", "trials", "cs_momentum_first_spawn.json")
CITATION = "(R-CL-28)"


def reemit(path: str, on: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        rec = json.load(fh)
    before = str(rec.get("retired_reason") or "")
    if rec.get("admitted") or not before:
        raise SystemExit("record is admitted or carries no retirement: nothing to cite")
    if "R-CL-28" in before:
        print("retirement already cites R-CL-28; no change")
        return rec
    rec["retired_reason"] = f"{before} {CITATION}"
    rec.setdefault("re_emits", []).append({
        "on": on, "field": "retired_reason", "before": before,
        "after": rec["retired_reason"],
        "why": ("CORRECT Q31.C1: the retirement must cite the gate's ruling; "
                "the verdict is unchanged, nothing recomputed, kc4_pool untouched "
                "(build order line 15, item 4)")})
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
    os.replace(tmp, path)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--path", default=DEFAULT)
    args = ap.parse_args(argv)
    rec = reemit(args.path, args.on)
    print(json.dumps({"retired_reason": rec.get("retired_reason"),
                      "re_emits": rec.get("re_emits")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

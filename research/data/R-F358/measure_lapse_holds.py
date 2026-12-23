"""R-F358 step 1: what a validity window on the screening register would HOLD in the forward book.

py -3.14 research/data/R-F358/measure_lapse_holds.py LIVE_ROOT DATE [DATE ...]

For each DATE and each window W in (none, 120, 184): reads the live tester registry
(data/tester/registry.jsonl) and the screening register, treats a register row whose
screened_on is more than W days before DATE as absent (the instrument then resolves
from its universe string, else NO_RECORD), and counts the forward strategies
`forward_holds.screening_held` would hold. The register file is never written: the
windowed register is a temp copy under the job's own tmp dir given by AMOS_JOB_TMP,
else the system temp. No wall clock is read (S8).
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[3])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.testing import forward_holds as FH  # noqa: E402
from adaptive_apex.compliance import instrument_screening as IS  # noqa: E402


def rows_of(p: Path) -> list:
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def main(live: str, dates: list) -> dict:
    lv = Path(live)
    strategies = rows_of(lv / "data" / "tester" / "registry.jsonl")
    reg_rows = rows_of(lv / "data" / "compliance" / "screening_register.jsonl")
    base = Path(os.environ.get("AMOS_JOB_TMP") or tempfile.gettempdir()) / "r_f358_lapse"
    if base.exists():
        shutil.rmtree(base)
    # a shadow root: the windowed register, the live universe files by copy
    (base / "data" / "compliance").mkdir(parents=True)
    for sub in ("data/prospecting", "config"):
        src = lv / sub
        if src.exists():
            shutil.copytree(src, base / sub, ignore=shutil.ignore_patterns("*.lock", "*.log"))
    uni = lv / "universe"
    if uni.exists():
        shutil.copytree(uni, base / "universe")
    for f in lv.glob("*.yaml"):
        shutil.copy2(f, base / f.name)
    out = {"strategies": len(strategies), "by": {}}
    for d in dates:
        d0 = date.fromisoformat(d)
        for w in (None, 120, 184):
            kept = [r for r in reg_rows if w is None or (d0 - date.fromisoformat(r["screened_on"])).days <= w]
            p = base / "data" / "compliance" / "screening_register.jsonl"
            p.write_text("".join(json.dumps(r) + "\n" for r in kept), encoding="utf-8")
            held = FH.screening_held(strategies, root=str(base))
            standing = IS.standing(str(p))
            out["by"][f"{d} window={w}"] = {
                "register_instruments_in_date": len(standing),
                "pass_in_date": sum(1 for v in standing.values() if v["verdict"] == "PASS"),
                "strategies_held": len(held)}
    return out


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2:]), indent=1))

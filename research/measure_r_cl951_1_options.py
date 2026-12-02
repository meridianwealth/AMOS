"""R-CL951-1 step 1 (session A11, 2026-12-02): who would each F2 option reach? Read only: this tree.

For every scripts/mc_*.py gate, read its source (no gate is run) and class it:
  store     it reads one of our stores (a data/ path, a vendor or cache reader, a .jsonl/.csv)
  deciding  it names a deciding input or cell ("decid" in an identifier or string)
  empty     it already recognises an empty input ("NO DECISIONS", NO_DECISIONS, "no decisions",
            "insufficient", "too few", a `len(...) == 0` or `< 1` guard on a decision list)
  block     it calls prereg_feasibility (the F2 block)
and by when it was first committed (git log --diff-filter=A), split at 2026-11-01.
Prints the counts per class; --json PATH writes a NEW record.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STORE = re.compile(r"data/|maker_fill_windows|get_daily|get_bars|load_real|read_shared_text|\.jsonl|\.csv|"
                   r"market_data|cost_registry|post_test", re.I)
DECID = re.compile(r"decid", re.I)
EMPTY = re.compile(r"NO[ _]DECISIONS|no decisions|insufficient|too few|len\([^)]*decision[^)]*\)\s*(==\s*0|<\s*1)", re.I)
BLOCK = re.compile(r"prereg_feasibility")


def born() -> dict:
    out = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=@%cI", "--name-only",
                          "--", "scripts/mc_*.py"], capture_output=True, encoding="utf-8").stdout
    first, day = {}, ""
    for ln in out.splitlines():
        if ln.startswith("@"):
            day = ln[1:11]
        elif ln.strip():
            first[ln.strip()] = day          # log is newest first: the last write is the oldest add
    return first


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    days = born()
    rows = []
    for p in sorted((REPO / "scripts").glob("mc_*.py")):
        rel = p.relative_to(REPO).as_posix()
        src = p.read_text(encoding="utf-8", errors="replace")
        rows.append({"gate": rel, "born": days.get(rel, ""), "store": bool(STORE.search(src)),
                     "deciding": bool(DECID.search(src)), "empty": bool(EMPTY.search(src)),
                     "block": bool(BLOCK.search(src))})
    def count(rs):
        return {"gates": len(rs), "store": sum(r["store"] for r in rs), "deciding": sum(r["deciding"] for r in rs),
                "store_and_deciding": sum(r["store"] and r["deciding"] for r in rs),
                "no_store": sum(not r["store"] for r in rs), "empty_guard": sum(r["empty"] for r in rs),
                "block": sum(r["block"] for r in rs)}
    recent = [r for r in rows if r["born"] >= "2026-11-01"]
    out = {"all": count(rows), "since_2026_11_01": count(recent),
           "empty_guard_gates": [r["gate"] for r in rows if r["empty"]]}
    print(json.dumps({k: v for k, v in out.items() if k != "empty_guard_gates"}, indent=1))
    print("gates that already recognise an empty input:", len(out["empty_guard_gates"]))
    for g in out["empty_guard_gates"]:
        print("  ", g)
    if a.json:
        q = REPO / a.json
        q.parent.mkdir(parents=True, exist_ok=True)
        with open(q, "x", encoding="utf-8") as fh:
            json.dump({"rows": rows, **out}, fh, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

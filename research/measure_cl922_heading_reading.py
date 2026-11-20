r"""F249 / CL-922, CL-923, CL-938 — the shipped ask-readiness reader against the candidate, on every
research note's real history. Read-only: git log / git show only; it prints and writes nothing.

    py -3.14 research/measure_cl922_heading_reading.py --shipped REV [--json] > FILE

The shipped module is read from git at REV (the commit before the build); the candidate is the
working tree's. For each research/R-*.md note with history, prints both verdicts where they differ
and counts: READY->NOT READY (a regression the build must explain), NOT READY->READY (a cure the
build must justify), finding text changed only, and headings classed differently at HEAD.
"""
from __future__ import annotations

import argparse
import types
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REL = "adaptive_apex/governance/ask_readiness.py"


def _load(name: str, source: str, origin: str):
    """A module from its SOURCE text (no file is written for the shipped copy)."""
    mod = types.ModuleType(name)
    mod.__file__ = origin
    sys.modules[name] = mod                      # dataclasses read their own module while defining
    exec(compile(source, origin, "exec"), mod.__dict__)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shipped", required=True)
    ap.add_argument("--json", action="store_true", help="print the whole record, not only the counts")
    a = ap.parse_args()
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{a.shipped}:{REL}"], capture_output=True,
                         encoding="utf-8", check=True).stdout
    old = _load("ar_shipped", src, f"{a.shipped}:{REL}")
    new = _load("ar_candidate", (ROOT / REL).read_text(encoding="utf-8"), str(ROOT / REL))
    notes = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "research").glob("R-*.md"))
    rows, counts = [], {"notes": 0, "both_ready": 0, "both_not": 0, "ready_to_not": 0, "not_to_ready": 0,
                        "findings_changed": 0, "heading_class_changed_notes": 0}
    gates = new.gate_reader(ROOT)
    anc = new.ancestry(ROOT)
    for n in notes:
        try:
            hist = new.history(ROOT, n)
        except RuntimeError:
            continue
        if not hist:
            continue
        counts["notes"] += 1
        vo = old.judge(n, [old.Commit(c.sha, c.message, c.text, c.changed) for c in hist],
                       lambda p: old.GateCommit(p, gates(p).commits), anc)
        vn = new.judge(n, hist, gates, anc)
        key = ("both_ready" if vo.ready and vn.ready else "ready_to_not" if vo.ready else
               "not_to_ready" if vn.ready else "both_not")
        counts[key] += 1
        if vo.findings != vn.findings and key == "both_not":
            counts["findings_changed"] += 1
        hd = [(lv, h, old.classify(h, lv) if lv >= 2 else None, new.classify(h, lv))
              for lv, h in new.headings(hist[-1].text)]
        changed = [x for x in hd if x[2] != x[3]]
        if changed:
            counts["heading_class_changed_notes"] += 1
        if key in ("ready_to_not", "not_to_ready") or changed or vo.findings != vn.findings:
            rows.append({"note": n, "change": key, "old": vo.findings, "new": vn.findings,
                         "new_facts": vn.facts,
                         "classed": [f"L{lv} {h[:70]!r}: {o} -> {c}" for lv, h, o, c in changed]})
    out = {"shipped": a.shipped, "counts": counts, "rows": rows}
    print(json.dumps(out if a.json else counts, indent=1))     # the caller redirects; nothing is written
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

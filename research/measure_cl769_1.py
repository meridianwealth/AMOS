"""R-CL769-1 step 1: each of ask_readiness's three strict readings relaxed ALONE, measured on the asks
the ledger actually raised (F197 / CL-769, session A6, 2026-12-10). Read-only: git reads of this tree.

Population (default): every research note the ledger cites on a RULINGS line that carries PROVISIONAL (a
self-resolved ask sent to Hussain). Each note is judged by the SHIPPED reader (`ask_readiness.check`)
at HEAD; each relaxation is a filter on that verdict's findings, so the strict reader is never edited:
  a_len  a finding that says UNREADABLE is not counted (an unnamed step passes)
  b_len  a C1 finding is not counted (results need not cite the pre-registration's own commit)
  c_len  a G1 "also carries" finding is not counted (the gate need not be committed alone)
A relaxation's flip is a note NOT READY strictly and READY with that one finding class dropped: the
upper bound of what the lenient reading would admit (b_len drops C1 outright rather than accepting a
gate commit's hash, so it over-admits; stated, not hidden).

    py -3.14 research/measure_cl769_1.py [--wide] [--full] > OUT.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import ask_readiness as AR  # noqa: E402

RELAX = {
    "a_len": lambda f: "UNREADABLE" in f,
    "b_len": lambda f: f.startswith("C1:"),
    "c_len": lambda f: f.startswith("G1:") and "also carries" in f,
}


def population(ledger: str):
    notes = []
    for line in ledger.splitlines():
        if "RULINGS" in line and "PROVISIONAL" in line:
            for n in AR.cited_notes(line):
                if n not in notes and (ROOT / n).exists():
                    notes.append(n)
    return notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="print every row, not only the summary")
    ap.add_argument("--wide", action="store_true",
                    help="every research note whose HEAD text carries a heading the reader classes as a step")
    a = ap.parse_args(argv)
    if a.wide:
        notes = sorted(str(n.relative_to(ROOT).as_posix()) for n in (ROOT / "research").glob("R-*.md")
                       if any(AR.classify(h, lv) for lv, h in AR.headings(n.read_text(encoding="utf-8",
                                                                                         errors="replace"))))
    else:
        notes = population((ROOT / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace"))
    rows = []
    for n in notes:
        try:
            v = AR.check(ROOT, n)
        except Exception as e:                       # a note git cannot read is reported, not skipped silently
            rows.append({"note": n, "error": str(e)[:200]})
            continue
        row = {"note": n, "ready": v.ready, "findings": [f[:240] for f in v.findings]}
        for k, drop in RELAX.items():
            rest = [f for f in v.findings if not drop(f)]
            row[k] = (not v.ready) and not rest           # flips NOT READY -> READY
            row[k + "_hit"] = any(drop(f) for f in v.findings)
        rows.append(row)
    ok = [r for r in rows if "error" not in r]
    summary = {
        "population": len(notes), "read": len(ok), "errors": len(rows) - len(ok),
        "ready_strict": sum(r["ready"] for r in ok),
        **{f"{k}_hit": sum(r[k + "_hit"] for r in ok) for k in RELAX},
        **{f"{k}_flips": [r["note"] for r in ok if r[k]] for k in RELAX},
    }
    out = {"summary": summary, "rows": rows}
    # printed, never written: the caller redirects it (research/data/R-CL769-1/ holds the kept copies)
    print(json.dumps(out if a.full else summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

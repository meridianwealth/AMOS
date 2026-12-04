"""CL-1066 measurement (F35, session A2): every reading `ruling_record` gives on the WHOLE ledger, OLD vs NEW.

OLD is `ruling_record.py` at a named git commit; NEW is a file on disk. For every addendum whose RULINGS line
or dated notes name a row, it compares, per (addendum, row):
  - `ledger_rules(..., addendum=n)` whole and with `allow_partial` (quote, refusal, source);
  - `newest_ruling` (the CL-638 pick that `plan` writes without `--still-open`);
and `ruled_rows` (the sitting's retirements) whole-ledger. It prints every difference and a count. Reads
nothing but the ledger and the two module texts; writes nothing.

    py -3.14 research/measure_cl1066_pairing.py --old HEAD --new adaptive_apex/governance/ruling_record.py
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REL = "adaptive_apex/governance/ruling_record.py"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def reading(xs):
    if not xs:
        return None
    x = xs[0]
    return [x.source, x.quote, bool(x.quote_refused)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default="HEAD")
    ap.add_argument("--new", default=REL)
    ap.add_argument("--ledger", default="MILESTONE_LEDGER.md")
    ap.add_argument("--from", dest="frm", type=int, default=0)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        oldp = Path(td) / "rr_old.py"
        oldp.write_bytes(subprocess.run(["git", "show", f"{a.old}:{REL}"], capture_output=True, check=True).stdout)
        OLD = load("rr_old", oldp)
        NEW = load("rr_new", Path(a.new))
    led = Path(a.ledger).read_text(encoding="utf-8")
    diffs, pairs = [], 0
    for m in OLD._ADDENDUM.finditer(led):
        n, block = int(m.group(1)), m.group(0)
        if n < a.frm:
            continue
        rows = set()
        for seg in (OLD.ruled_segments(block) + NEW.ruled_segments(block)
                    + getattr(NEW, "reference_segments", lambda b: [])(block)):
            rows |= {f"CL-{x}" for x in re.findall(r"(?<![\w-])CL-(\d+)\b", seg)}
            rows |= {f"CL-{x}" for x in re.findall(r"\bR-CL(\d+)-\d+\b", seg)}
        for rec in OLD.note_rulings(block, n) + NEW.note_rulings(block, n):
            rows |= set(getattr(rec, "ids", []))
        for row in sorted(rows):
            pairs += 1
            for label, f in (("whole", lambda M: reading(M.ledger_rules(block, row, addendum=n))),
                             ("part", lambda M: reading(M.ledger_rules(block, row, addendum=n, allow_partial=True))),
                             ("newest", lambda M: (lambda r: [r.source, r.quote] if r else None)(
                                 M.newest_ruling(block, n, row)))):
                o, w = f(OLD), f(NEW)
                if o != w:
                    diffs.append({"addendum": n, "row": row, "reader": label, "old": o, "new": w})
    ro, rn = OLD.ruled_rows(led), NEW.ruled_rows(led)
    rr = []
    for rid in sorted(set(ro) | set(rn)):
        o = [ro[rid].addendum, ro[rid].quote, ro[rid].source] if rid in ro else None
        w = [rn[rid].addendum, rn[rid].quote, rn[rid].source] if rid in rn else None
        if o != w:
            rr.append({"row": rid, "old": o, "new": w})
    for d in diffs:
        print(json.dumps(d, ensure_ascii=False)[:400])
    print("RULED_ROWS:")
    for d in rr:
        print(json.dumps(d, ensure_ascii=False)[:400])
    print(f"SUMMARY pairs={pairs} reading_diffs={len(diffs)} ruled_rows_diffs={len(rr)} "
          f"ruled_rows old={len(ro)} new={len(rn)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

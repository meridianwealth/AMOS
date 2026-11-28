"""F12 ENSEMBLE-STATION, option (D)'s registration act: dated notes in CL-45's
and CL-51's Status cells. NOT a fold — both rows stay OPEN on the ruling
Hussain takes next (A ensemble vs B pooled, and the CL-51 merge line).

Session adaptive-apex-oneclick-prod-c5, 2026-10-16. Row-by-row and REFUSING:
every line this script does not own must be byte-identical before and after,
each target found exactly once in its expected shape, or nothing is written.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

NOTE_45 = (
    "OPEN — *dated note 2026-10-16 (addendum {N}, option (D)'s registration act, session prod-c5):* "
    "SPY.US / ibkr, EURUSD.FOREX / ibkr and XAUUSD.FOREX / ibkr are REGISTERED in "
    "`adaptive_apex/execution/cost_registry.py` (interim, UNMEASURED, PROVISIONAL R-F12-1..3 pending "
    "Hussain's confirm; two of the three spread points are one-sided 99% UPPER BOUNDS on an unidentified "
    "Roll and say so) and `scripts/mc_fit_arms.py` re-run at registered costs on all five instruments — "
    "`artifacts/mc_fit_arms_2026-10-16_registered.json`, plants RED. The table and its reading are in "
    "`research/R-F12-registered-costs.md` §5; (A) against (B) is HIS, not taken here"
)
NOTE_51 = (
    "OPEN — *dated note 2026-10-16 (addendum {N}, session prod-c5):* the five-arm table at registered costs "
    "on all five instruments now exists (`artifacts/mc_fit_arms_2026-10-16_registered.json`, "
    "`research/R-F12-registered-costs.md` §5–§6, with the merge line's break-test); the station is NOT wired "
    "and the ~0.95 merge line is NOT set — both are the ruling Hussain takes on that table"
)


def main(argv) -> int:
    if len(argv) != 2 or not argv[1].isdigit():
        print("usage: F12_apply_registration.py <addendum N>"); return 2
    n = argv[1]
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()
    for cid, note in (("CL-45", NOTE_45), ("CL-51", NOTE_51)):
        hits = [i for i, l in enumerate(lines) if l.startswith(f"| **{cid}** |")]
        if len(hits) != 1:
            print(f"REFUSE: {cid} found {len(hits)} times"); return 1
        i = hits[0]
        if not lines[i].endswith("| OPEN |"):
            print(f"REFUSE: {cid}'s last cell is not OPEN"); return 1
        lines[i] = lines[i][: -len("| OPEN |")] + "| " + note.format(N=n) + " |"
        touched.add(i)
    if len(lines) != len(before):
        print("REFUSE: line count moved"); return 1
    for k, (a, b) in enumerate(zip(before, lines)):
        if a != b and k not in touched:
            print(f"REFUSE: line {k + 1} would change and is not mine"); return 1
    tmp = REG.with_suffix(".md.f12tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"APPLIED: CL-45 and CL-51 status cells carry the dated note; addendum {n}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main(sys.argv))

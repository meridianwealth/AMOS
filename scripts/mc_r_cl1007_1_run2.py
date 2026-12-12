"""Gate for R-CL1007-1 (F35 / CL-1007, session A2): the sitting's provisional cue reads "not self-resolved".
RUN 2: pre-registered in `research/R-CL1007-1-negated-provisional-cue.md` section 7 (commit e29a4e73) BEFORE this
file existed; run 1 (`scripts/mc_r_cl1007_1_cue_and_dispositions.py`) is kept unamended.

Arms on a COPY of the live ledger, each through the shipped `rulings._ledger_items`: T (today), B (the cue alone)
and D' (the cue plus four dated item dispositions appended under a fixture heading). The cue: a provisional-cue
match is set aside when a negation (`not|never|nor` ... `self-resolved|self-ruled`) OUTSIDE his quotations covers
it; his quoted words are his, never the record's claim. Prints to stdout; writes only into a temporary directory.

    py -3.14 scripts/mc_r_cl1007_1_run2.py
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL     # noqa: E402

R24 = {
    "red": ["C3: B (the cue alone) re-queues ADD-766, ADD-945 and ADD-1515 (the R2 break)",
            "C5: today's cue reads 'not self-resolved' as PROVISIONAL"],
    "green": ["C1: no item queued today is lost under D'", "C2: the restored raises end disposed or queued by name",
              "C4': his quoted 'not self-resolved' does not negate (PROVISIONAL, as today)",
              "C6: a quote-blind cue would re-ask ADD-1508; the kept cue does not"],
    "same_path": "items()",
    "seeds": {"fixed": [1007], "fresh": "none: nothing is sampled (declared, unused)"},
}
NEG = re.compile(r"\b(?:not|never|nor)\s+(?:been\s+|was\s+|were\s+)?self[- ](?:resolved|ruled)\b", re.I)
QUOTES = re.compile(r'\*"[^"]*"\*|"[^"]*"|“[^”]*”')
OLD = RL._LEDGER_PROVISIONAL_CUE
#: CL-1150 (F35, session A2, 2026-12-11): the shipped reader (a3018291) calls `provisional_cued`, which applies D'
#: itself; each arm swaps that function back to the pre-build reading (`cue.search(flat)`), so an arm reads its OWN
#: cue exactly as written. A harness repair: no arm, plant or criterion changes.
OLD_CUED = RL.provisional_cued


class QuoteBlindCue:
    """The rejected variant: cue and negation read with his quotations set aside entirely."""
    def search(self, s: str):
        own = QUOTES.sub(" ", s)
        return OLD.search(NEG.sub(" ", own))


class NegationAwareCue:
    """`search` as the shipped cue, except a match covered by a negation outside his quotations is set aside."""
    def search(self, s: str):
        quoted = [m.span() for m in QUOTES.finditer(s)]
        inq = lambda a, b: any(qa <= a and b <= qb for qa, qb in quoted)
        negs = [m.span() for m in NEG.finditer(s) if not inq(*m.span())]
        for m in OLD.finditer(s):
            if not any(na <= m.start() and m.end() <= nb for na, nb in negs):
                return m
        return None


DISPOSITIONS = """

## Addendum 999999 — fixture (R-CL1007-1 gate only, never written to the ledger)

*Dated note, 2026-12-04 (session A2, F35 / CL-1007):* ADD-766 RATIFIED by Hussain, "accept" (R-F86-A, ledger addendum 804).

*Dated note, 2026-12-04 (session A2, F35 / CL-1007):* ADD-945 RULED by Hussain, "yes" (CL-416, ledger addendum 972).

*Dated note, 2026-12-04 (session A2, F35 / CL-1007):* ADD-1515 RULED by Hussain, "yes" (R-CL825-2, ledger addendum 1540).
"""
CARRY = """
*Dated note, 2026-12-04 (session A2, F35 / CL-1007):* ADD-664 CARRIED BY ADD-1562 (R-F57-1, re-raised as 1562's provisional build).
"""


def items(ledger: str, cue) -> set:
    d = Path(tempfile.mkdtemp(prefix="r1007_"))
    try:
        (d / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
        RL._LEDGER_PROVISIONAL_CUE = cue
        RL.provisional_cued = (lambda t, c=cue: c.search(t) is not None)
        for cache in ("_DISPOSED_INDEX",):
            if isinstance(getattr(RL, cache, None), dict):
                getattr(RL, cache).clear()
        return {i.id for i in RL._ledger_items(str(d))}
    finally:
        RL._LEDGER_PROVISIONAL_CUE = OLD
        RL.provisional_cued = OLD_CUED
        shutil.rmtree(d, ignore_errors=True)


def sentence_class(text: str, cue) -> str:
    RL._LEDGER_PROVISIONAL_CUE = cue
    RL.provisional_cued = (lambda t, c=cue: c.search(t) is not None)
    try:
        return RL.ruling_sentence(text)
    finally:
        RL._LEDGER_PROVISIONAL_CUE = OLD
        RL.provisional_cued = OLD_CUED



#: CL-1451 (F35, session A2, PROVISIONAL R-CL1451-1 A'; `research/R-CL1451-1-c3-pinned-ledger.md`, gate
#: scripts/mc_r_cl1451_1_pinned.py GREEN): C3 asks whether the bare cue re-queued the three answered raises on the
#: ledger AS REGISTERED; addendum 1646 then disposed them, so the live ledger can never pass it again. The gate reads
#: the ledger at its own pre-registration commit, and a commit git cannot serve is a harness error (exit 70).
PINNED_AT = "e29a4e73"


def pinned_ledger() -> str:
    import subprocess
    r = subprocess.run(["git", "show", f"{PINNED_AT}:MILESTONE_LEDGER.md"], cwd=REPO, capture_output=True)
    if r.returncode != 0:
        print(f"HARNESS ERROR: git cannot serve {PINNED_AT}:MILESTONE_LEDGER.md (R-CL1451-1)")
        raise SystemExit(70)
    return r.stdout.decode("utf-8")

def main() -> int:
    led = pinned_ledger()                   # CL-1451 / R-CL1451-1 A': the ledger at this gate's pre-registration
    print(f"ledger pinned at {PINNED_AT} (this gate's pre-registration; R-CL1451-1)")
    cue = NegationAwareCue()
    T, B = items(led, OLD), items(led, cue)
    carry = "ADD-1562" in B
    D = items(led + DISPOSITIONS + (CARRY if carry else ""), cue)
    disposed = {"ADD-766", "ADD-945", "ADD-1515"} | ({"ADD-664"} if carry else set())
    print(f"T {len(T)}  B {len(B)}  D' {len(D)}  ADD-1562 in B: {carry}")
    print("restored by the cue (B - T):", sorted(B - T))
    print("lost under D' (T - D'):", sorted(T - D))
    print("ADD-612 in T/B/D':", "ADD-612" in T, "ADD-612" in B, "ADD-612" in D)
    c1 = (T - D) <= disposed
    c2 = (not (disposed & D)) and ({"ADD-1636", "ADD-1636.s2"} <= D) and (carry or "ADD-664" in D)
    c3 = {"ADD-766", "ADD-945", "ADD-1515"} <= B
    p4 = 'One raised for Hussain: PLANT-ZZ-1 (his note: *"not self-resolved yet"*).'
    p5 = "One raised for Hussain, not self-resolved: PLANT-ZZ-2."
    c4 = sentence_class(p4, cue) == "PROVISIONAL" and sentence_class(p4, OLD) == "PROVISIONAL"
    c5 = sentence_class(p5, cue) == "OWED" and sentence_class(p5, OLD) == "PROVISIONAL"
    Q = items(led, QuoteBlindCue())
    c6 = "ADD-1508" in Q and "ADD-1508" not in B
    print(f"C1 {c1}  C2 {c2}  C3 {c3}  C4' {c4} (new {sentence_class(p4, cue)}, today {sentence_class(p4, OLD)})  "
          f"C5 {c5} (new {sentence_class(p5, cue)}, today {sentence_class(p5, OLD)})  C6 {c6} (Q - B: {sorted(Q - B)})")
    ok = c1 and c2 and c3 and c4 and c5 and c6
    print("GREEN: the cue reads the record's own negation and the dispositions retire by name" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

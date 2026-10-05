"""An INTERESTING WITNESS for every identity: proof each one can fail.

WHY, AND WHAT IT ADDS TO THE SKIP REPORT
========================================
`check_invariants` now names the identities that did not evaluate (four of
eleven on the live L, carrying law 8, law 10 and CR-006's standing-authority
bound). That is half of what the literature asks for, and the half it says is
not enough on its own.

  **A** - Beer, Ben-David, Eisner & Rodeh, "Efficient Detection of Vacuity in
  Temporal Model Checking", *Formal Methods in System Design* 2001 (CAV '97):
  *"typically 20% of specifications pass vacuously during the first
  formal-verification runs of a new hardware design"*, and *"vacuous passes
  always point to a real problem in either the design or its specification or
  environment."* The remedy is a WARNING, not a failure. This estate sits at
  4 of 11 = 36%, worse than that industrial first-run figure.

  **A** - Kupferman & Vardi, "Vacuity Detection in Temporal Model Checking":
  a vacuity check should produce an INTERESTING WITNESS, and *"examining an
  interesting witness can provide confidence that the formal specification
  accurately reflects the intent of the user."*

  **A, and it argues against reporting alone** - Ball & Kupferman, "Vacuity in
  Testing" (TAP 2008): *"rather than simply reporting vacuity... tests should
  flag or warn"*, because *"silently accepting such results gives false
  confidence in test adequacy."* Their remedy is COVERAGE of the unexercised
  conditions. (Read via a model-extracted summary of the PDF, not a direct
  read of the original - stated rather than implied.)

  **THE OTHER WAY, on method** - the industrial form of a witness is MUTATION
  OF CHECKERS, and mutation's standing objection is cost: it is *"extremely
  expensive for practical use... the enormous number of candidate mutants...
  in the order of the square of the code lines"*, with functionally
  equivalent mutants driving manual effort (Papadakis et al., "Evaluating
  Mutation Testing Alternatives", APSEC 2010, and the cost-reduction
  literature around it, which measures WEAK and CONSTRAINED mutation
  retaining 96-98% of strong mutation's score far more cheaply).

**THE RECONCILIATION, and why the cost objection does not bite here.** That
objection is about AUTOMATED mutation over a program: O(LOC^2) mutants, most
of them equivalent. This is eleven identities with one hand-written fault
each - constrained mutation, which that same literature says keeps most of
the benefit. No mutant is generated mechanically, so there are no equivalent
mutants to triage. And coverage and mutation are COMPLEMENTS, not rivals: the
skip report says which identities went unexercised, this says each one CAN
fail. Together an unevaluated law reads *"unexercised, but demonstrably
capable"* instead of *"unknown"*.

WHAT A WITNESS IS HERE
======================
For each identity: an L fragment that SATISFIES its guard and VIOLATES its
predicate, so the identity must appear in `check`'s output. A fault that does
not make the identity fire proves nothing - which is the plant discipline the
estate already applies to its MC gates.

`I1-cash-equity` is UNWITNESSABLE BY CONSTRUCTION and that is correct: its
declared applicability is the literal `False` (*"N/A-BY-SHAPE: no cash/equity
keys exist in contract 1.9.0 - recorded so the identity is not mistaken for
checked; activates when a cash key ships"*). No L can satisfy a guard of
`False`. Reported as such, not as a failure.

DETERMINISM AND SIDE EFFECTS. Every call passes `record_seq=False`.
`_seq_advanced` WRITES the observed sequence to `state/invariant_last_seq.txt`
when recording, so a witness harness running with the default would mutate
the estate's own memo - a test that changes what it measures.

`P1-seq-monotonic` is the one exception and it needs saying, because with
recording off its generated predicate is `_seq_advanced(L) if record_seq else
True` - the literal `True`, which no fault can falsify. Its witness enables
recording against a TEMPORARY memo instead, so the comparison is genuine and
the estate's memo is still never written. A first spelling used
`record_seq=False` for it too and the fault did not fire; the harness
reported that rather than passing, which is the plant discipline working.

Usage:
    python verify/identity_witness.py            report, exit 1 if a
                                                 law-bearing identity has no
                                                 witness
    python verify/identity_witness.py --verbose  show each fault
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_invariants as CI  # noqa: E402

#: An identity is LAW-BEARING if the word "law" appears in its clause OR in
#: its declared sentence. Both, because this contract names a law in either
#: place: `I1` and `P5` carry it in the clause ("law 1", "law 4"), while `I4`
#: and `I3` carry CR numbers in the clause and name the law in the sentence
#: ("law 8 violated on the emit itself", "law 10 forbids emitting a move as a
#: lesson").
#:
#: **An earlier spelling read the clause alone and so did not classify I3 or
#: I4 as law-bearing at all** — it would have reported WITNESS GREEN with law
#: 8's witness missing. Read from the declarations, never hand-listed, so a
#: newly declared law-bearing identity is covered the day it lands.
LAW_WORD = "law"


def live_L() -> dict:
    with open(os.path.join(ROOT, "state", "L.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _with(base: dict, **keys) -> dict:
    out = copy.deepcopy(base)
    out.update(keys)
    return out


def faults(base: dict) -> dict:
    """identity id -> an L that satisfies its guard and violates its predicate.

    Hand-written from each declared predicate. Every one is the smallest
    fragment that trips exactly one identity.
    """
    return {
        # a fill with no qty, no px and no receipt disclosure
        "I2-fills-well-formed": _with(base, fills=[
            {"qty": 0, "px": 0, "rcp": ""}]),
        # a learned entry missing every required field (law 10)
        "I3-learned-complete": _with(base, learned=[
            {"who": "", "what": "", "ev": "", "eff": "", "rcp": ""}]),
        # a screen-FAILED instrument marked tradable (law 8)
        "I4-universe-screen": _with(base, universe=[
            {"sym": "PLANT", "name": "planted", "cls": "crypto",
             "tradable": True, "screen": {"pass": False},
             "px": 1.0, "cap": None}]),
        # a schedule row with no bounds at all (CR-006)
        "I5-schedules-bounded": _with(base, schedules=[
            {"left": None, "of": None, "next": ""}]),
        # an aligned drift row citing artefacts that do not exist on disk
        "I6-drift-refs-resolve": _with(base, drift={"chain": [
            {"st": "aligned", "repo": "no/such/file.py",
             "test": "no/such/test.py"}]}),
        # an envelope called not-viable whose own floor <= ceiling
        "P2-envelope-arithmetic": _with(base, envelopes=[
            {"st": "not-viable", "floor": 1.0, "ceiling": 2.0}]),
        # more work orders than the wip count admits
        "P3-wip-covers-workorders": _with(
            base, wip={"open": 0},
            workorders=[{"id": "WO-PLANT-1"}, {"id": "WO-PLANT-2"}]),
        # a strategy with no position carrying its id
        "P4-strategies-on-book": _with(
            base, strategies=[{"id": "S-PLANT-0001"}],
            positions=[{"by": "S-SOMETHING-ELSE"}]),
        # negative money (law 4)
        "P5-money-progress": _with(base, money={"total": -1.0}),
        # a sequence that went BACKWARDS against the memo — the replayed or
        # stuck emitter P1 exists for. `_seq_advanced` compares `meta.seq`
        # with state/invariant_last_seq.txt, so a seq below it must fire.
        # record_seq=False keeps the memo read-only throughout.
        "P1-seq-monotonic": _with(
            base, meta=dict((base.get("meta") or {}), seq=-1)),
    }


def run_fault(iid: str, L: dict) -> list:
    """`check` on one fault, with no side effect on the estate's state.

    Everything runs with `record_seq=False` except P1-seq-monotonic, whose
    generated predicate is `_seq_advanced(L) if record_seq else True` — so
    with recording OFF its predicate is the literal `True` and no fault can
    make it fire. For P1 only, recording is enabled against a TEMPORARY memo,
    so the comparison is real and `state/invariant_last_seq.txt` is never
    touched.
    """
    if iid != "P1-seq-monotonic":
        return CI.check(L, record_seq=False)
    import tempfile
    real = CI.SEQ_MEMO
    tmp = os.path.join(tempfile.mkdtemp(prefix="witness-"), "memo.txt")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("999999999")          # a memo far ahead of the planted seq
    try:
        CI.SEQ_MEMO = tmp
        return CI.check(L, record_seq=True)
    finally:
        CI.SEQ_MEMO = real
        try:
            os.remove(tmp)
            os.rmdir(os.path.dirname(tmp))
        except OSError:
            pass


def declared() -> list:
    """(id, clause, sentence) per identity, from the GENERATED checker so a
    newly declared identity appears here without this file being edited.

    The sentence is carried because it is where this contract names a law for
    `I3` and `I4`; classifying on the clause alone misses both.
    """
    import re
    src = open(os.path.join(ROOT, "scripts", "check_invariants.py"),
               encoding="utf-8").read()
    out = []
    for m in re.finditer(r"^    # ([A-Z]\d+[-\w]*) \(([^)]*)\)$", src, re.M):
        iid, clause = m.group(1), m.group(2)
        tail = src[m.end():m.end() + 1400]
        sm = re.search(r"out\.append\((['\"])(.+?)\1\)", tail, re.S)
        out.append((iid, clause, sm.group(2) if sm else ""))
    return out


def is_law(clause: str, sentence: str) -> bool:
    return LAW_WORD in clause.lower() or LAW_WORD in (sentence or "").lower()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()

    base = live_L()
    F = faults(base)
    ids = declared()
    if not ids:
        print("WITNESS RED — no identities parsed from the generated "
              "checker; the format changed and this harness is blind")
        return 1

    # A clean run must produce NO violations, or a witness cannot be
    # distinguished from a pre-existing failure.
    clean = CI.check(copy.deepcopy(base), record_seq=False)
    if clean:
        print(f"WITNESS RED — the live L already violates "
              f"{len(clean)} identity(ies), so no witness is attributable:")
        for c in clean[:5]:
            print("    " + c[:120])
        return 1

    print(f"{len(ids)} declared identity(ies); clean L violates none")
    print()
    witnessed, unwitnessable, missing = [], [], []
    for iid, clause, sentence in ids:
        law = is_law(clause, sentence)
        tag = "LAW" if law else "   "
        if iid not in F:
            # No fault written. Unwitnessable by construction only where the
            # declared guard is the literal False.
            src = open(os.path.join(ROOT, "scripts", "check_invariants.py"),
                       encoding="utf-8").read()
            marker = f"# {iid} ({clause})"
            at = src.find(marker)
            guard_false = at >= 0 and "if (False):" in src[at:at + 400]
            if guard_false:
                unwitnessable.append((iid, clause))
                print(f"  {tag}  {iid:24s} UNWITNESSABLE — declared guard is "
                      f"the literal False")
            else:
                missing.append((iid, clause, law))
                print(f"  {tag}  {iid:24s} NO WITNESS WRITTEN")
            continue
        out = run_fault(iid, F[iid])
        hit = [x for x in out if x.startswith(iid)]
        others = [x for x in out if not x.startswith(iid)]
        if hit:
            witnessed.append(iid)
            extra = (f"  (+{len(others)} other identity also fired)"
                     if others else "")
            print(f"  {tag}  {iid:24s} WITNESSED{extra}")
            if a.verbose:
                print(f"         fault fires: {hit[0][:100]}")
        else:
            missing.append((iid, clause, law))
            print(f"  {tag}  {iid:24s} FAULT DID NOT FIRE — the plant proves "
                  f"nothing")

    print()
    print(f"WITNESSED {len(witnessed)}   UNWITNESSABLE "
          f"{len(unwitnessable)}   MISSING {len(missing)}")
    law_missing = [m for m in missing if m[2]]
    if law_missing:
        print()
        print(f"WITNESS RED — {len(law_missing)} LAW-bearing identity(ies) "
              f"have no witness, so an unevaluated pass on them says nothing:")
        for iid, clause, _ in law_missing:
            print(f"    - {iid} [{clause}]")
        return 1
    if missing:
        print()
        print(f"note: {len(missing)} non-law identity(ies) have no witness "
              f"— a finding, but not a law:")
        for iid, clause, _ in missing:
            print(f"    - {iid} [{clause}]")
    print()
    print("WITNESS GREEN — every law-bearing identity is demonstrably "
          "capable of failing. An unevaluated one is therefore UNEXERCISED, "
          "not unknown.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

r"""The break-test record — the two guesses in `X24`'s lens, made MEASURABLE.

Hussain, 2026-10-06: *"how do we eliminate the guess part?"*, then *"okay
yes lets do that"*, on `scripts/mc_breaktest_lens.py`'s two admitted guesses.

WHAT WAS GUESSED, AND WHY IT MATTERED
======================================
That gate measured a claim-type-keyed break-test lens against a fixed list
over 34 real faults, and found the lens better — **86.6% on 6.1 items against
84.1% on 12** — but only inside two bounds it could not measure:

* **the SKIM RATE.** The lens wins only because a long list gets skimmed
  (Leveson; the Nimrod Review, grade B). Below 6% skim the fixed list wins.
  **6% was grade E — chosen a priori. Nobody has ever measured how often a
  prescribed break-test item is not actually performed.**
* **the MISCLASSIFICATION RATE.** Keying on the claim type means guessing the
  claim type. Measured: at 10% wrong the lens still wins; **at 20% wrong it
  is worse than the dumb list.** The mapping of those 34 faults to claim
  types was the agent's own opinion, written after the fact.

So the policy rested on two numbers about the agent, neither observable, one
of which the agent supplied by introspection. That is the weakest evidence
there is — the scalable-oversight line (grade B) says an agent's account of
its own compliance is exactly what oversight must not rely on.

HOW BOTH BECOME MEASUREMENTS — ARCH-06 §25, WHICH ALREADY RULES THIS
=====================================================================
    "Before any test or replay run, a prediction is registered ... A run for
    which no prediction was registered before it started, or whose prediction
    was too vague to be wrong, or whose prediction was written after the
    result was known, is NOT ADMISSIBLE as evidence."

Three rows per break test, in this order and never otherwise:

  1. **PRESCRIBED** — the claim, the claim TYPE the agent assigned, and the
     items the lens prescribes for it. Written BEFORE the test runs.
  2. **PERFORMED** — which of those items were actually carried out.
     **The gap between prescribed and performed IS the skim rate** — not an
     estimate of it, the thing itself.
  3. **CAUGHT** — written only when a fault is later found, naming what
     ACTUALLY caught it. **If the catcher is not in the prescribed set, the
     claim type was assigned wrongly, and that IS the misclassification** —
     measured by the catch rather than assigned by opinion.

**The ordering is the evidence and is enforced, not trusted.** A PERFORMED
row for a test with no PRESCRIBED row is refused; so is a second PRESCRIBED
row for the same id, because a prescription rewritten after the result is
the §25 violation the rule names. The sequence is threaded as a parameter —
never the wall clock, which no decision path in this estate may read.

WHAT THIS DELIBERATELY DOES NOT DO
===================================
* **It does not grade the agent.** It records three facts and computes two
  rates. The consequence of a rate — whether the lens is withdrawn — is the
  owner's, at the sitting.
* **It returns UNMEASURED below a floor**, the Z01 lesson: `evidence_sizing`
  exists because capital *"STEPS from zero to the full ruled fraction at one
  count"*, and a rate on four observations is the same cliff. The floor is
  the estate's ruled 30.
* **It cannot catch a fault nobody ever finds.** A break test that misses
  something, and the thing is never found by anyone, leaves no CAUGHT row.
  So the misclassification rate is a rate over DISCOVERED faults and reads
  as a lower bound on the true one. Stated here because a rate that looks
  complete and is not is worse than a declared gap.
"""
from __future__ import annotations

import io
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance.locked_append import open_append

#: The estate's ruled observation floor, the same one `evidence_sizing` uses
#: for a forward series. Below it both rates read UNMEASURED.
OBSERVATION_FLOOR = 30

#: The four items that apply to every claim and are NOT skippable. Each one
#: is here because it caught a real failure of 2026-10-02..06.
UNIVERSAL_ITEMS: Tuple[str, ...] = (
    "attack the check's own claim",
    "include files I did not write",
    "vary the world size",
    "try the obvious fix and show it is wrong",
)

#: Claim type -> the items that type's own errors need. CLAUDE.md's five
#: claim rules are the axis; this introduces no new taxonomy.
ITEMS_BY_CLAIM: Dict[str, Tuple[str, ...]] = {
    "BUILD": ("run it where I did not write the tests",
              "reproduce on the unchanged code first",
              "walk it on the AST, not on a string"),
    "ABSENCE": ("search positively: inventory, then glob, then newest mtime",),
    "DOCUMENT": ("read the code, not the document",),
    "RULING": ("find the dated entry; never a draft, never chat",),
    "DEFECT": ("walk the seven routing steps in order",
               "a declared gap bounds an ABSENCE, never a VALUE"),
}

CLAIM_TYPES: Tuple[str, ...] = tuple(sorted(ITEMS_BY_CLAIM))

PRESCRIBED, PERFORMED, CAUGHT = "prescribed", "performed", "caught"

#: F231 / CL-881 (R-CL881-1, PROVISIONAL): where a CAUGHT row's catch was made.
#: A catch the break test made itself, by an item it performed, can never fall
#: outside the prescription, so counting it can only lower the
#: misclassification rate (13 of the record's first 13 were of that kind).
#: A row marked IN_TEST is reported beside the rate and NOT counted in it; a
#: row with no mark is counted, as every row was before this field existed.
FOUND_IN_TEST, FOUND_LATER = "in_test", "later"


class BreakTestRecordMisuse(Exception):
    """The record was written in an order §25 does not admit."""


def prescribed_items(claim_type: str) -> Tuple[str, ...]:
    """The lens's prescription. Raises on an undeclared claim type.

    No default: an unrecognised claim type must reach a refusal rather than
    silently receiving the universal items and reading as a full
    prescription.
    """
    if claim_type not in ITEMS_BY_CLAIM:
        raise BreakTestRecordMisuse(
            f"claim type {claim_type!r} is not one of {list(CLAIM_TYPES)}. A "
            "break test whose claim type is undeclared has no prescription, "
            "and the universal items alone are not one.")
    return UNIVERSAL_ITEMS + ITEMS_BY_CLAIM[claim_type]


@dataclass(frozen=True)
class Prescription:
    """What the lens asked for, before the test ran."""
    test_id: str
    claim: str
    claim_type: str
    items: Tuple[str, ...]
    seq: int

    def row(self) -> dict:
        return {"kind": PRESCRIBED, "test_id": self.test_id,
                "claim": self.claim, "claim_type": self.claim_type,
                "items": list(self.items), "seq": self.seq}


def prescribe(test_id: str, *, claim: str, claim_type: str, seq: int
              ) -> Prescription:
    """Register the prescription. `claim` must be specific enough to be wrong.

    §25 refuses a prediction *"too vague to be wrong"*, so a claim that says
    nothing is refused here rather than counted as a registration.
    """
    if not str(test_id or "").strip():
        raise BreakTestRecordMisuse("a break test needs an id")
    text = str(claim or "").strip()
    if len(text) < 20:
        raise BreakTestRecordMisuse(
            f"the claim {text!r} is too vague to be wrong (§25). State what "
            "the break test expects to survive, specifically enough that a "
            "reader could later say it did not.")
    return Prescription(test_id=str(test_id), claim=text,
                        claim_type=claim_type,
                        items=prescribed_items(claim_type), seq=int(seq))


# --------------------------------------------------------------------------
# PERFORMED, READ FROM THE NOTE'S ARTEFACTS (F231 / CL-881, R-CL881-1)
# --------------------------------------------------------------------------
#
# A self-completed checklist overstates what was done (R-CL881-1 step 2:
# Salgado, 96.8% self-completed against 74% by audio audit; Treadwell quoting
# Levy, 100% recorded and 4 of 172 complete). So PERFORMED is not asserted: an
# item counts as performed only where the research note's break-test section
# carries, on that item's own line, an ARTEFACT a reader can check — a
# backticked command or path, a file and line, or a commit. An item with no
# artefact, or no line, is SKIPPED. The note's section reads:
#
#     ### Break test <test id>
#     - attack the check's own claim :: `py -3.14 scripts/x.py` printed RED
#     - vary the world size :: NOT PERFORMED, no second world exists
#
# What this cannot catch: an artefact that is written but false. A reader can
# check one; this only refuses its absence.

import re as _re

_ARTEFACT = _re.compile(r"`[^`]+`|\b[0-9a-f]{7,40}\b|\b[\w./\\-]+\.\w+:\d+\b")
_SECTION = _re.compile(r"^#{2,4}\s+Break test\s+(\S+)\s*$", _re.I)


def note_section(text: str, test_id: str) -> Optional[List[str]]:
    """The lines of the note's `Break test <test_id>` section, or None."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _SECTION.match(line.strip())
        if m and m.group(1) == test_id:
            out = []
            for nxt in lines[i + 1:]:
                if _re.match(r"^#{1,4}\s", nxt.strip()):
                    break
                out.append(nxt)
            return out
    return None


def performed_from_note(text: str, test_id: str, items: Sequence[str]) -> Tuple[str, ...]:
    """The prescribed items the note EVIDENCES, each by an artefact on its own
    line after `::`. Raises when the note has no section for the test, so a
    missing section is a refusal, never a PERFORMED row of nothing."""
    sec = note_section(text, test_id)
    if sec is None:
        raise BreakTestRecordMisuse(
            f"the note has no '### Break test {test_id}' section: PERFORMED is read from "
            "the note's artefacts and there is nothing to read")
    done = []
    for item in items:
        for line in sec:
            body = line.strip().lstrip("-*").strip()
            if not body.lower().startswith(item.lower()) or "::" not in body:
                continue
            evidence = body.split("::", 1)[1]
            if _ARTEFACT.search(evidence) and "NOT PERFORMED" not in evidence.upper():
                done.append(item)
                break
    return tuple(done)


def _read(path) -> List[dict]:
    try:
        text = io.open(path, encoding="utf-8").read()
    except FileNotFoundError:
        return []
    # F231 / CL-1560: through `jsonl_rows.lines`, so a row a restarted writer appended onto a hard stop's NUL run
    # is read, not dropped with the residue (CL-672), and the CL-544 census reads this standing-loop read GUARDED
    from adaptive_apex.governance.jsonl_rows import lines
    out = []
    for line in lines(text.splitlines(), path=str(path)):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def append(path, row: Mapping) -> None:
    """Append one row. The store is append-only by contract.

    This writes WITHOUT the §25 order check; `record` is the door that
    refuses, and is what a caller writing the estate's store should use.
    """
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(row), sort_keys=True) + "\n")


#: The estate's one store of the record, relative to the tree's root
#: (F193 / CL-781). It was first written 2026-10-06 (X07-EFFN) and every
#: reader names it through this constant, never a second spelling.
STORE_REL = os.path.join("data", "research", "break_tests.jsonl")


def record(path, row: Mapping) -> None:
    """Write one row THROUGH the §25 order check, under the store's lock.

    F193 / CL-781: `check_order` existed and `append` never called it, so an
    inadmissible row — a PERFORMED with no prescription, a second
    prescription — could be written and then counted. Here the store is read,
    the row is checked against it, and only then appended, all inside one
    lock, so two writers cannot each pass the check against a store the
    other is about to change. A refusal raises BreakTestRecordMisuse and
    writes nothing.
    """
    from adaptive_apex.governance.locked_append import append_line, pair_lock
    with pair_lock(path):
        check_order(_read(path), row)
        append_line(path, json.dumps(dict(row), sort_keys=True))


def check_order(rows: Sequence[Mapping], new: Mapping) -> None:
    """Refuse a row §25 does not admit, BEFORE it is written.

    Two refusals, and each is one of §25's own clauses:

    * a PERFORMED or CAUGHT row for a test with no PRESCRIBED row — the
      prediction was not registered before the run;
    * a SECOND PRESCRIBED row for one test id — a prescription rewritten
      once the result is in hand, which is the clause about a prediction
      *"written after the result was known"*.
    """
    tid = new.get("test_id")
    kinds = [r.get("kind") for r in rows if r.get("test_id") == tid]
    kind = new.get("kind")
    if kind == PRESCRIBED and PRESCRIBED in kinds:
        raise BreakTestRecordMisuse(
            f"{tid!r} already carries a prescription. A second one would be a "
            "prediction rewritten after the result was known (§25); append a "
            "new test id instead and leave the first standing.")
    if kind in (PERFORMED, CAUGHT) and PRESCRIBED not in kinds:
        raise BreakTestRecordMisuse(
            f"{tid!r} has no prescription, so a {kind!r} row is not "
            "admissible evidence (§25): nothing was registered before the "
            "run.")


# --------------------------------------------------------------------------
# THE TWO RATES — read from the record, never supplied
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Rates:
    """Both rates, each with its own denominator and its own floor."""
    prescribed_items: int = 0
    skipped_items: int = 0
    tests: int = 0
    faults_found: int = 0
    misclassified: int = 0
    unmapped_catchers: Tuple[str, ...] = field(default_factory=tuple)
    #: rows §25 does not admit, named and never counted (F193 / CL-781)
    inadmissible: Tuple[str, ...] = field(default_factory=tuple)
    #: F231 / CL-881: catches marked FOUND_IN_TEST, reported, never counted
    in_test_catches: int = 0
    #: F231 / CL-881: counted catches that carry no `found` mark (legacy form)
    unmarked_catches: int = 0

    @property
    def skim_rate(self) -> Optional[float]:
        """Prescribed-but-not-performed / prescribed. The gate's 6% guess."""
        if self.prescribed_items < OBSERVATION_FLOOR:
            return None
        return self.skipped_items / self.prescribed_items

    @property
    def misclassification_rate(self) -> Optional[float]:
        """Faults whose real catcher was outside the prescription / faults
        found. The gate's 20% limit."""
        if self.faults_found < OBSERVATION_FLOOR:
            return None
        return self.misclassified / self.faults_found

    def summary(self) -> str:
        def pct(v, floor_n, have):
            if v is None:
                return f"UNMEASURED ({have} of {floor_n} needed)"
            return f"{v:.1%}"
        return (
            "BREAK-TEST LENS, measured from the record:\n"
            f"  skim rate            "
            f"{pct(self.skim_rate, OBSERVATION_FLOOR, self.prescribed_items)}"
            f"   ({self.skipped_items} skipped of "
            f"{self.prescribed_items} prescribed, {self.tests} tests)\n"
            f"  misclassification    "
            f"{pct(self.misclassification_rate, OBSERVATION_FLOOR, self.faults_found)}"
            f"   ({self.misclassified} of {self.faults_found} found faults "
            f"caught by an item the claim type did not prescribe)\n"
            "  the lens is justified above 6% skim and is WORSE than a fixed "
            "list above 20% misclassification\n"
            "  NOTE: the misclassification rate is over DISCOVERED faults "
            "and is a LOWER BOUND on the true one"
            + (f"\n  NOT COUNTED, §25 inadmissible: {len(self.inadmissible)} "
               f"row(s): {'; '.join(self.inadmissible)}"
               if self.inadmissible else "")
            + (f"\n  NOT COUNTED, caught by the break test itself: "
               f"{self.in_test_catches}" if self.in_test_catches else "")
            + (f"\n  COUNTED with no found mark (may be in-test catches): "
               f"{self.unmarked_catches}" if self.unmarked_catches else "")
        )


def admissible(rows: Sequence[Mapping]) -> Tuple[List[Mapping], Tuple[str, ...]]:
    """(the rows §25 admits, in store order; the ones it does not, named).

    F193 / CL-781: the rates were read over the whole store as if order did
    not matter, so a PERFORMED sequenced BEFORE its own prescription — a
    prediction registered after the run — was counted. Each row is checked
    against the rows admitted before it, exactly as `record` checks it at
    write time; a refused row is never counted and is named instead.

    ORDER IS `seq`, the threaded parameter, never the file position (the
    pinned invariant: the rates are order-independent given seq). At one
    seq a prescription precedes its performance and its catches; rows with
    no seq keep their file order, after every sequenced row.
    """
    rank = {PRESCRIBED: 0, PERFORMED: 1, CAUGHT: 2}

    def key(pair):
        i, r = pair
        s = r.get("seq")
        sequenced = isinstance(s, int) and not isinstance(s, bool)
        return (0 if sequenced else 1, s if sequenced else 0,
                rank.get(r.get("kind"), 3), i)

    kept: List[Mapping] = []
    refused: List[str] = []
    for _i, r in sorted(enumerate(rows), key=key):
        try:
            check_order(kept, r)
        except BreakTestRecordMisuse:
            refused.append(f"seq {r.get('seq')} {r.get('kind')} {r.get('test_id')}")
            continue
        kept.append(r)
    return kept, tuple(refused)


def rates(rows: Sequence[Mapping]) -> Rates:
    """Both rates over a whole store, counting only what §25 admits. Pure;
    no clock, no I/O."""
    rows, refused = admissible(rows)
    presc: Dict[str, dict] = {}
    for r in rows:
        if r.get("kind") == PRESCRIBED:
            presc.setdefault(str(r.get("test_id")), r)

    prescribed_n = skipped_n = tests = 0
    for r in rows:
        if r.get("kind") != PERFORMED:
            continue
        p = presc.get(str(r.get("test_id")))
        if not p:
            continue
        want = set(p.get("items") or ())
        did = set(r.get("items") or ())
        tests += 1
        prescribed_n += len(want)
        skipped_n += len(want - did)

    found = mis = in_test = unmarked = 0
    unmapped: List[str] = []
    for r in rows:
        if r.get("kind") != CAUGHT:
            continue
        p = presc.get(str(r.get("test_id")))
        if not p:
            continue
        if r.get("found") == FOUND_IN_TEST:      # F231 / CL-881: never outside, never counted
            in_test += 1
            continue
        unmarked += r.get("found") != FOUND_LATER
        found += 1
        catcher = str(r.get("caught_by") or "")
        if catcher not in set(p.get("items") or ()):
            mis += 1
            unmapped.append(f"{p.get('claim_type')}: {catcher}")

    return Rates(prescribed_items=prescribed_n, skipped_items=skipped_n,
                 tests=tests, faults_found=found, misclassified=mis,
                 unmapped_catchers=tuple(sorted(set(unmapped))),
                 inadmissible=refused, in_test_catches=in_test,
                 unmarked_catches=unmarked)


def rates_from_store(path) -> Rates:
    return rates(_read(path))

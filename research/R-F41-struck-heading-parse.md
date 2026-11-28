# R-F41 — a ledger heading whose NUMBER was corrected in place: one grammar, specified, and no new unreadable forms

*2026-10-08. Cluster `F41-STRUCK-HEADING-PARSE`: CL-138, tier 3, logged by the
F36 session the same day. A CHECK repair under R3 — taken as its own act, not
alongside F36's build. No ruling needed for the parse; one PROVISIONAL
engineering default (§5) is surfaced in the addendum.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller · **C** marketing or anecdote · **E** worth
pre-registering here.

---

## 1. Station 1 — the row re-measured, and its own remedy refuted

| The row said | Measured 2026-10-08 | Outcome |
|---|---|---|
| `citation_check.ADDENDUM_HEAD` cannot read `## Addendum ~~315~~ 316` | confirmed; it is the **only** unreadable `## Addendum` line in the live ledger, and in **all 611 ledger commits ever** (the replay in §4) | LIVE |
| the ledger carries two addenda 316 and every reader counts one | confirmed: with the struck form read, the duplicate set gains exactly **316** and nothing else (578 → 579 headings) | LIVE |
| (the cluster note's remedy) "a struck renumbering of one of them" | **REFUTED by the estate's own record.** The strike form is what MADE the fault; a committed collision goes into `DUPLICATED_ADDENDUM_NUMBERS` "ratcheted, not renumbered" (the 454 precedent, addendum 459). I wrote that remedy myself while logging; station 1's first question caught it | REMEDY DROPPED |
| (not stated) the class | **eleven** private copies of the heading regex across eight modules and three tools, all of the old shape | the fault's real CLASS is a parser differential |

**Who the change reaches, measured:** the struck block (221 lines) has no
`RULINGS:` and no `FILES:` line and is not the newest addendum. So the readers
that key on those seams or on the newest block — the rulings sitting, the
governance interval, the alert rules, the emitter, `spec_scope`,
`done_index`'s `FILES.` reader — return the same answer either way today. Only
`split_addenda`'s block boundaries and the two duplicate checks move.

## 2. Research

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Momot, Bratus, Hallberg & Patterson 2016, *The Seven Turrets of Babel: A Taxonomy of LangSec Errors and How to Expunge Them*, IEEE SecDev (read from the PDF) | quoted: *"parser differentials, wherein two or more components of a system fail to interpret input equivalently"*; their taxonomy names *"Shotgun parsing (ad-hoc validation during processing)"*, *"Differing interpretations of input language"* and *"Permissive processing of invalid input"* | eleven private regexes for one heading is shotgun parsing; extending ONE of them would create the differential. Hence one grammar for the shared reader, and a gate that keeps every other copy from meeting a form it cannot read |
| B | RFC 9413, *Maintaining Robust Protocols*, IAB, June 2023 (Informational; community consensus, sells nothing) | quoted §5.1: *"Choosing to generate fatal errors for unspecified conditions instead of attempting error recovery can ensure that faults receive attention"*; §4.1: *"A flaw can become entrenched as a de facto standard"* | `malformed_headings` fails a GATE visibly for any heading form nobody specified; the struck form is SPECIFIED (one shape, exactly), not tolerated ad hoc |
| B | RFC 1122 §1.2.2, the Robustness Principle, 1989 — **argues the other way** | quoted: *"Be liberal in what you accept, and conservative in what you send"*; an undefined code *"might be logged (see below), but it must not cause a failure"* | honoured where it belongs: no READER raises on an unreadable heading (each still skips it); the failure is at the gate, before the commit — so the two sources govern different places rather than conflicting |

**Where the research says to be careful:** Postel's principle was written for
packets from strangers; this ledger's writers are a handful of sessions under
written rules, which is the setting RFC 9413 argues tolerance entrenches.

## 3. Reconciling code, vault and research

- **Code:** one shared grammar blind to a sanctioned correction form; ten
  private copies, equally blind. **Vault / ledger rules:** strike in place is
  the correction rule (CLAUDE.md), and committed collisions are ratcheted, not
  renumbered (addendum 459). **Research:** one recognizer; specify what you
  accept; fail unspecified forms visibly.
- **Why they disagreed:** the correction rule was written for prose lines and
  was applied once to a heading NUMBER, a field every parser keys on. Not a
  stale document — an interaction nobody had read together.

## 4. Break test and simulation — `scripts/mc_f41_struck_heading_parse.py`

**Real history, derived from data:** every ledger commit (611) read under
three grammars. The F41 grammar reads **every `## Addendum` line ever
written**; the old grammar and a liberal one ("first number after the word")
each differ from it in exactly the **357** commits carrying the struck line,
and the liberal one reads **315 — the struck number —** in every one of them.
The obvious tolerant fix is the misreading.

**Planted worlds:** ledgers with plain headings, struck renumberings (40% of
them colliding with a live number) and four malformed shapes (a letter suffix,
no space after the strike, no number, a strike with no replacement). F41:
**0 errors in 3,000 worlds** on the fixed seed and 3,000 on a fresh one, on
block numbers, malformed lines and new duplicates seen by `prove_stageable`;
two runs byte-identical. Plants, each RED: old grammar **2,277** worlds with
wrong numbers and **1,283** missed collisions; liberal **2,674** and **2,201**.

**Tests** `tests/test_f41_struck_heading_parse.py`: 12; under the pre-F41
grammar **6 of 6** parser-dependent tests FAIL (the malformed-shape and
sub-heading tests pass under both, as they should).

**What it found in my own F36 code:** `ledger_stage.py` carried a private
`STRUCK_HEAD` — a twelfth copy, added the same day because the shared one was
blind. Struck; the stager now reads blocks through `split_addenda` alone, and
a heading corrected in place is excluded from the travelling list (it is a
correction, counted inside its block) while its NUMBER still feeds the
duplicate check — so the collision CL-138 complained of is now a refusal.

## 5. Before adopting — the seven checks, and the one provisional default

Reused holdout / hindsight labels / small N: not statistical; truth is by
construction and the real leg is the full history. Uncounted trials: three
grammars, all recorded, the refuted ones included. Cost: none. **A settled
ruling it re-opens:** none — the duplicate ratchet's route is followed, not
changed. **A module it duplicates:** it REMOVES one (the stager's private copy).

**PROVISIONAL engineering default, surfaced:** a no-growth ratchet on heading
numbers struck in place (`STRUCK_HEADING_RATCHET = {(315, 316)}`). The ledger's
correction rule permits striking in place; this narrows it for the heading
NUMBER only, because ten parsers still read the old shape. The alternative —
migrating all ten to the shared grammar — touches eight other owners' modules
and buys nothing measurable today (§1). Revert by deleting one test.

**Agreement:** the three legs agree. The research says one specified grammar
and visible failure for anything else (A, B), with tolerance kept in readers
(B, the opposing source); our own history measured says the struck line is
the only unreadable heading in 611 commits and that the tolerant fix reads the
wrong number in all 357 that carry it; the simulation says the specified
grammar is exact on 6,000 planted worlds and that both alternatives go RED.
They disagree on nothing about the parse. The one open question is scope: the
research would migrate every parser to the one grammar, the measurement says
that buys nothing today, and the ratchet is the reconciliation — it is
recorded as provisional rather than settled.

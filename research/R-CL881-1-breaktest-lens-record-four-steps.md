# R-CL881-1 — who writes the break-test lens record, or does the lens go

F231-BREAKTEST-LENS-UNWRITTEN, row CL-881. Session A12, worktree wt-A12,
2026-12-02. Dispatched from batch B-2026-12-02; under amos-assistant's
correction of 2026-12-02 (*"a ruling never parks a build"*) the four steps are
run here, the recommendation is built PROVISIONAL, and it goes to the
assistant with its break-test. One commit per step.

**Four-step: step 1 of 4**

## The question

CL-881 (vault `05-build/open-items.md`), its ruling cell verbatim: *"should
FIX_DRILL step 14 require each build to register its break test through
breaktest_record.record (prescribe before, performed after, caught when
found)? Recommendation: yes, prescription and performance at step 14, catches
by whoever finds a fault later; the alternative is withdrawing the lens to the
fixed list, which X24's own threshold note allows"*.

What is not in question: X24 is RATIFIED (addendum 602) and its thresholds
(skim 0.06, misclassification 0.20, `config/delegation_interval.yaml`
`break_test_lens`) are measured crossovers; §25's order rule as built in
`adaptive_apex/research/breaktest_record.py` `check_order`; the floor of 30;
`HC.governance.lens_record` as the reader (F193 / CL-781).

## 1. Step 1 — each option broken alone on the stores

### The options

- **K — keep.** Change nothing; the receipt reads UNMEASURED.
- **W — withdraw the lens to the fixed list** (X24's `threshold_note`: *"above
  the misclassification threshold the lens is worse than the fixed list and is
  withdrawn"*).
- **A — the row's own recommendation:** step 14 requires PRESCRIBED before
  and PERFORMED after through `breaktest_record.record`; CAUGHT by whoever
  later finds a fault.
- **T — A, enforced by a tool:** `fix_loop.py prove` (or `safe_commit` for a
  build) refuses a build whose row has no PRESCRIBED and PERFORMED pair.
- **B — backfill** the record from the break tests already written in
  research notes since 2026-10-06.

### The measurement

`research/measure_r_cl881_1_options.py`, read-only, run 2026-12-02 on the live
record `data/research/break_tests.jsonl`, this tree's git history of
`research/`, `FIX_DRILL.md` and the vault register (measured on this tree,
derived from data):

| # | Measured | Value |
|---|---|---|
| M1 | rows in the record, tests, kinds | 19 rows, 3 tests (X07-EFFN, R4-LENS-ROUTE, R9-RUNTIME-REACH), 3 prescribed / 3 performed / 13 caught, seq 1..19, all one session on 2026-10-06 (addendum under 74470: *"the §25 record's first three real uses"*) |
| M1 | the two rates | skim UNMEASURED, 19 of 30 items (0 skipped); misclassification UNMEASURED, 13 of 30 found faults (0 outside the prescription) |
| M1 | to each floor | about 1.7 more tests (6.33 items a test) to the skim floor; 17 more found faults to the misclassification floor |
| M1b | CAUGHT rows whose catcher the same test PERFORMED | **13 of 13** |
| M2 | research notes first committed after 2026-10-06 | 628 |
| M2 | of those, naming a break test | 487 (Oct 162, Nov 314, Dec 11) |
| M2 | of those, naming 3 or more of the SEVEN pre-adoption items (addendum 411) | 351 |
| M2 | of those, naming 2 or more of the lens's 12 items (X24) | **0** |
| M2 | of those, naming a claim type | 1 |
| M3 | FIX_DRILL step 14's cell | the seven items 7 of 7; the lens's items 0 of 12; no `breaktest_record`; no claim type |
| M3 | items the two lists share by wording | none |
| M4 | door fault rows CL-100 onward | 924; 274 name a causing build or a regression; 102 name what found or caught them |

A positive search backs M2's zero: `grep -il` for three of the four universal
items (*"vary the world size"*, *"attack the check's own claim"*, *"include
files I did not write"*) over every `research/*.md` returns no file, while
*"reused holdout"* returns 385.

**The finding that reframes the row.** The record is not unwritten because
builders skip registering a lens they use. **The lens is not used.** Every
break test this estate has run since the lens was ratified — 487 of them —
ran the drill's SEVEN pre-adoption items (reused holdout, hindsight labels,
small N per cell, uncounted trials, cost differences, a settled ruling it
re-opens, an existing module it duplicates), which is what FIX_DRILL step 14
prescribes. X24's lens prescribes a different, claim-typed list of 12 items
that share no item with the seven. The two lists grade different things: the
seven test a PROPOSAL's evidence before adoption; the lens tests a CLAIM by its
type (BUILD, ABSENCE, DOCUMENT, RULING, DEFECT). Both are called "break test".
The row names the record's silence; the gap under it is that the ratified lens
was never joined to the drill step that runs break tests.

**The second finding.** All 13 CAUGHT rows record a fault the break test
itself caught, by an item it performed (M1b, 13 of 13). A catch of that kind
can never fall outside the prescription, so it can only lower the
misclassification rate. Misclassification is only measurable from a fault
found LATER by something the prescription did not contain — the clause
`breaktest_record`'s docstring names (*"written only when a fault is later
found, naming what ACTUALLY caught it"*). The record's 13 are all the other
kind.

### Each option broken

- **K breaks** on M1 and M2: the record has not grown in 57 days while 487
  break tests ran; a ratified policy no one follows is reported nightly as
  merely UNMEASURED, which reads as "waiting for data" when the truth is
  "not practised". K keeps a receipt that misdescribes the estate.
- **W breaks** on M2 and M3: the fixed list X24 falls back to is the same 12
  items (4 universal + 8 by claim, `delegation_interval.yaml`), and 0 of 487
  notes name 2 of them. Withdrawing the lens to the fixed list changes no
  break test anyone runs; it swaps one unpractised list for a longer
  unpractised one, and it rests on no measurement either (the lens has 0
  misclassified of 13, the only reading there is).
- **A breaks** three ways. (i) M3: step 14 prescribes the seven; A as worded
  would have builders register the lens's items for a break test that runs
  the seven, so PERFORMED would record items not performed, or each build
  carries two lists (about 6.3 + 7 items). (ii) M1b: if builders also write
  the catches their own test made, the misclassification count fills with
  rows that cannot be misclassified, reaches 30 within about four builds and
  reads 0.0%, GREEN, by construction, not measurement. (iii) PERFORMED is the
  builder's own account; `breaktest_record`'s docstring cites the
  scalable-oversight line that *"an agent's account of its own compliance is
  exactly what oversight must not rely on"*, and A makes the skim rate
  exactly that account.
- **T breaks** on A's three breaks, enforced: it makes every build write
  self-reported rows of the wrong list, faster. And `prove` runs on rows;
  of the 487 notes most are research-only or rulings, which `prove` never
  sees, so T's floor counts builds only.
- **B breaks** on §25 and M2: every row would be a prescription written after
  its result was known, which `check_order`'s rule and §25 refuse; and there
  is nothing to backfill, since 0 notes name the lens's items.

### What step 1 leaves for step 2

1. Does the literature support a claim-typed (risk-based) checklist over a
   fixed one, and does it say how compliance with a checklist should be
   measured — self-report or observation?
2. Should checklist compliance be measured by the person who performs it?
   (the contrary position: self-report audits are common and cheap)
3. Is "two checklists for one step" a known failure (checklist fatigue,
   length), and what length does the literature support?
4. Does measuring a miss rate only from faults found later (a lower bound)
   carry a known bias, and how is it handled (capture-recapture,
   escape-rate in software inspection)?

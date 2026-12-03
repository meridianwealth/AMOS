# R-CL1042 — ask_readiness G1 read a pre-registration's gate only from its body, so a gate named in its heading read as "names no gate script", with no cure (F249)

Session A6, worktree wt-A6, 2026-12-03. Row CL-1042 joined F249-ASK-READINESS-UNREADABLE-NO-CURE
(held by A6), dispatched in batch B-9 and re-handed 2026-12-03. The row came from the register, not the
checker, so `scripts/fix_loop.py take CL-1042` refuses it ("not a live row in the queue"); the drill's
sections are kept here, as for CL-1029.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/ask_readiness.py`, G1 in `judge`:

    p_text = section(head_text, p_head)
    named_p = {"scripts/" + g for g in _GATE.findall(p_text)}

and `section` returns `"\n".join(lines[start + 1:end])`, the lines UNDER the heading. So a gate named
in the pre-registration's heading is never read, and G1 reports *"the pre-registration (SHA) names no
gate script (scripts/mc_*.py)"*.

1. **Our own cached data.** The row's own measurement (A13, 2026-12-03, F26 / CL-810):
   `research/R-CL810-order-race-residue.md`, pre-registration bd5adaff with the heading
   *"## 5. Step 4 — pre-registration of the R-F28-1 gate (`scripts/mc_rf28_1_short_entry.py`)"*,
   gate 0c57891d committed alone after it, results 02f7640d. ask_readiness answered *"G1: the
   pre-registration (bd5adaff) names no gate script"*.
2. **The failing thing's own docstring.** The module docstring's G1: *"the pre-registration names its
   gate (`scripts/mc_*.py`)"*. It says the pre-registration names it, not its body. `section`'s own
   docstring: *"The text under the LAST heading whose words are `heading`"*: it is correct for what it
   says; G1 used it for a different question.
3. **Provenance and its scope.** `section` was written for the step bodies (Q1, Q2, the step-2 refetch
   read), where the body is what is judged. The results read already adds its heading:
   `r_text = "\n".join((named[RESULTS][-1], section(head_text, named[RESULTS][-1]), commits[r].message))`.
   The pre-registration read did not. **Clause (a): a contradiction between two owners IS the
   finding**: the docstring says the pre-registration names its gate; the code reads only part of it;
   and the results read and the pre-registration read in the same function disagree on whether a
   heading is part of a section.

Step 3 answered: the defect claim SURVIVES, the file and quote above.

## Differential

- **(i) G1 reads the pre-registration without its heading** (the row's reading). Evidence: the plant
  below, gate in the heading only, reads G1 on HEAD; the twin, same gate in the body, reads READY.
- **(ii) The note was wrongly ordered and G1 was right**: the gate committed before the pre-
  registration, or with the results. Separated by the gate checks that follow in G1, which run only
  when a gate is named: after the fix, R-CL810 reads READY on HEAD, so the order holds
  (bd5adaff < 0c57891d < 02f7640d, the gate alone).
- **(iii) The pre-registration commit was misidentified** (C1 picks the cited pre-registration).
  Separated by the verdict's facts: `prereg bd5adaff`, the commit the results cite.

(i) stands; (ii) and (iii) are refuted by the measurement in "Measured on this tree".

## Gap (R3)

- **Missing:** G1 reading the pre-registration as written, heading included.
- **What the system does today in its absence:** a correctly ordered four-step ask whose
  pre-registration names its gate in the heading reads NOT READY, and no cure exists: the body cannot
  be amended after the results without breaking O4/G1's order, and a heading rename cannot add what the
  heading already says. The ask is held from Hussain by a reading of form, and the only remedy is a new
  four-step cycle.

**What the mechanism does that the check does not require.** `prereg_text(text, heading)` is a named
reader of a pre-registration as G1 judges it, the same shape as the results read. It keeps the
feasibility read (F2, `_feasibility`) on the body unchanged, so no other check's reading moves; and it
still fires G1 on a pre-registration that names no gate in heading or body (third test).

## Classification

Tooling of the ruling-ask route (governance readers). Not money, a venue order, the universe or
compliance; no §51/§46.3 amendment; no append-only rewrite; no external send; **no new number in a
decision path**. Within the delegation interval: build.

## Pre-mortem

*Assume this fix failed in a month: why?*
1. **A heading names a gate as context, not as the gate under test**, and G1 now reads it. Guarded by
   the existing intersection `named_p & named_r or named_p`: when the results name a gate, only the gate
   both name is the gate under test.
2. **Another check reads `p_text` and now sees the heading.** Ruled out: only G1's gate read uses
   `prereg_text`; `_feasibility` keeps `p_text` (the body).
3. **A note's verdict flips from READY to NOT READY** because a newly read heading gate was never
   committed alone. Measured below: the census of every note.

## Research (graded)

The research leg ran 2026-12-03 and fetched each source in that run.

| # | Source | Grade | Finding and scope |
|---|---|---|---|
| 1 | CommonMark Spec 0.31.2, §4.2 ATX headings, https://spec.commonmark.org/0.31.2/ | C (spec) | *"An ATX heading consists of a string of characters, parsed as inline content"*. A heading's words are document content of the same kind as a paragraph's. This is syntax only: it does not say whether heading words count as a claim. |
| 2 | **AGAINST (indirect):** Bakker et al. 2020, "Ensuring the quality and specificity of preregistrations", PLOS Biology 18(12): e3000937 | A for peer review, not replicated (one study). Read through a fetch summariser, so the quotes are NOT verified verbatim | The structured format, with dedicated fields, constrained researcher freedom better than the unstructured one. "Precise" means one interpretation. The script field is optional there. The paper does NOT say a mention in a title fails to count; that reading would be ours. |
| 3 | Center for Open Science, "Preregistration" page, https://www.cos.io/initiatives/prereg | C (COS runs the OSF registry and is describing its own service). Read through a summariser | At least one confirmatory test "must be specified in each preregistration". No field or position is named. |
| 4 | Vale docs, "Scopes", https://docs.vale.sh/topics/scopes | C (vendor docs) | *"The default behavior for markup files is to apply rules to all non-ignored text"*, headings included. A rule may be scoped to headings only or to paragraphs only. |
| 5 | markdownlint MD043, https://github.com/DavidAnson/markdownlint/blob/main/doc/md043.md | C (vendor docs) | The linter treats heading text as checkable structure. |
| 6 | Our own census of 692 notes, old reading against new (below) | E (our own measurement, pre-stated as the pre-mortem's item 3) | Which verdicts move. |

NOT USED, not read at full depth: Nosek et al. 2018 PNAS (403, then a captcha); Simmons, Nelson and
Simonsohn 2021, J Consumer Psych 31(1) (the PDF's text could not be extracted); the AsPredicted form
(its questions are not shown); the Bowman 2020 OSF template (pages empty or 404).

| Grade | Rows | Seller named |
|---|---|---|
| A | #2 (not replicated, summariser read) | none |
| C | #1, #3, #4, #5 | COS runs OSF (#3); vendor docs (#4, #5); a spec (#1) |
| E | #6 | none: our own census |

**Decision basis.** No source decides this. The A-grade row (#2), the one arguing the other way, is
about where a plan belongs so that it is precise. It does not say a heading's words fail to identify
the analysis. Its point is met here: a heading that names one `scripts/mc_*.py` gate has one reading.
Its caution does shape the build: the reader takes the pre-registration's OWN heading only, never a
neighbouring one (fourth test), and the intersection with the results' gates is unchanged. The
decision rests on the reconciliation below, which finds the module's docstring against its code and
the results read against the pre-registration read.

## Reconciliation

- **Code** (what runs): G1 read the body only; the results read included its heading.
- **Vault / record** (what was ruled): the four-step method (addendum 1542's rulings route, CL-769's
  ask_readiness) asks that *"the pre-registration names its gate"*; nothing ruled that a heading does
  not count.
- **Research:** see the table.
- **Why they disagreed:** an unbuilt intent. `section` was written for step bodies and reused for the
  pre-registration's gate read, where the docstring's claim is about the whole pre-registration.

## Measured on this tree

Derived from data: every `research/R-*.md` note in this tree (692 notes), read by `AR.check(ROOT,
note, "HEAD")` twice, once with G1 reading the body only (the old reading, `prereg_text` replaced by
`section`) and once with the fix. Script `C:/t/a6f/census.py`, outputs `C:/t/a6f/census_old.json`,
`census_new.json`, diff `C:/t/a6f/census_diff.txt`.

**Result: 692 notes. Old reading: 78 READY, 614 NOT READY. New reading: 79 READY, 613 NOT READY.
5 verdicts moved; none moved from READY to NOT READY** (pre-mortem item 3 did not occur).
- `research/R-CL810-order-race-residue.md`: NOT READY (*"G1: the pre-registration (bd5adaff) names no
  gate script"*) -> **READY**. This is the row's own case.
- `research/R-CL676-close-does-the-fold.md`, `research/R-CL878-close-localisation-cost.md`,
  `research/R-F43-trusted-prefix-residue.md`: NOT READY -> NOT READY. "Names no gate script" is
  replaced by the real findings on the gate named in the heading: *"the gate ... as run (SHA) was not
  committed after the pre-registration"* and *"the gate is committed alone"*. The gate landed in the
  pre-registration's own commit. These are true order defects that the body-only reading hid behind a
  form finding.
- `research/R-F87-3-4-arm-blocking-and-all-calm.md`: NOT READY -> NOT READY. The heading names
  `scripts/mc_f87_arm_blocking.py`, so the gate under test (the intersection with the results) narrows
  to it, and G1 reads *"landed in the results commit 81f24379"*. C1 and O1 are unchanged.

`py -3.14 tools/ask_readiness.py research/R-CL810-order-race-residue.md` after the fix:
*"READY research/R-CL810-order-race-residue.md — read: prereg bd5adaff, results 02f7640d, ... gates
scripts/mc_rf28_1_short_entry.py"*.

## Simulation

**None.** No figure, threshold or policy moves: the fix changes which text G1 reads, not any bar. Drill
step 13 applies "where a figure, threshold or policy moves".

**Simulation leg (planted run):** tests/test_cl1042_g1_reads_heading.py — no figure moves, so the leg
is the planted run: a gate named in the pre-registration's heading only (RED on HEAD: *"G1: the
pre-registration (5000000a) names no gate script (scripts/mc_*.py)"*), its GREEN twin with the gate in
the body, a pre-registration naming no gate (G1 still fires), and the reader's scope (a later heading
is not read).

## Break test (before adopting)

- **Reused holdout / hindsight labels / small N per cell / uncounted trials / cost differences:** not
  applicable: no estimate, no trial, no cost.
- **A settled ruling it re-opens:** none. It reads the four-step rule as written; it changes no order
  check (O1-O4, G1's gate-after-pre-registration and gate-alone checks run unchanged on what is now
  read).
- **An existing module it duplicates:** none. `section` is reused, not copied; the results read's own
  pattern is followed.

### Break test F249-ASK-READINESS-UNREADABLE-NO-CURE#1
- attack the check's own claim :: `tests/test_cl1042_g1_reads_heading.py::test_a_prereg_naming_no_gate_anywhere_still_reads_g1_cl1042`: G1 still fires on a pre-registration that names no gate in its heading or its body
- include files I did not write :: `C:/t/a6f/census.py` over all 692 `research/R-*.md` notes in this tree, under the old and the new reading; diff in `C:/t/a6f/census_diff.txt`: 5 verdicts moved, none READY -> NOT READY
- vary the world size :: NOT PERFORMED: no simulated world; the census reads every real note, from the smallest to the largest
- try the obvious fix and show it is wrong :: `C:/t/a6f/obvious_fix.txt`: widening `section()` itself to carry its heading fails 4 tests I did not write (`tests/test_cl922_ask_readiness_cure.py::test_twin_title_and_code_are_not_steps` and three in `tests/test_cl951_prereg_feasibility.py`: the F2 feasibility read and the step-body reads must stay on the body), so the heading is added for G1's gate read only
- run it where I did not write the tests :: `C:/t/a6f/focused.txt`: the focused set, 7 test files selected by `tools/suite_time.py focused` (test-select-4), 96 passed
- reproduce on the unchanged code first :: `C:/t/a6f/plants_before.txt` at 49bb0279: the RED plant read *"G1: the pre-registration (5000000a) names no gate script"*; and R-CL810 read the same G1 at HEAD before the build (the row's own measurement)
- walk it on the AST, not on a string :: NOT PERFORMED: the reader reads Markdown headings by `_heading_lines`, not Python source; no AST applies

**Agreement:** the code (`r_text` reads its heading, the pre-registration read did not), the
docstring (*"the pre-registration names its gate"*) and the record (R-CL810's heading names its gate,
ordered gate-alone after the pre-registration) agree that the heading is part of what the
pre-registration says. The research adds no A-grade rule against it. The one place they DISAGREE is
#2's caution that a plan belongs in a dedicated place. It is answered by reading only the
pre-registration's own heading, and it does not stop this build. The census agrees with the reading:
one false NOT READY cured, four form findings replaced by true order findings, none newly held.

## Limits

- A gate named ONLY in a heading of a different section (not the pre-registration's own) is still not
  read: that is the pre-registration not naming it.

## RULINGS

RULINGS: none yet; none needed.

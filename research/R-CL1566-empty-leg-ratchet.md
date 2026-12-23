# R-CL1566 — the R-24 (c) landing check and the R-24 ratchet read one admission rule

F236 / CL-1566, session A6, worktree wt-A6, 2026-12-23. Logged by A3 (K05, no ruling). Base 9712482c.

## Route

The claim, with its file and quote: `tests/test_r24_proposal_legs.py`
`test_the_nonconforming_note_count_only_falls_and_no_note_regresses` counts apart only
`in_progress = sorted(k for k, v in cur["notes"].items() if v.get("four_step"))`, while
`tools/r24_conformance.py` `landing_reasons` admits a new note whose `empty_leg(text)` is True
(`if e: why = [w for w in why if not w.startswith("no graded")]`). Step 2 (the failing thing's own
docstring) answered: CL-1551's `declared_exceptions` docstring names BOTH kinds as "a declared landing
exception (a four-step step 1-3, or an empty graded leg)", and the ratchet test's own comment says a
declared four-step note "is counted APART and listed by name, never hidden". R4 clause (a): two owners of
the admission rule (the landing, the ratchet) disagree, and the disagreement IS the finding. It is mine:
CL-1518 (402a4214) added the empty-leg admission to the landing and not to the ratchet.

## Check what exists

`tools/capability_inventory.py --check` was not needed beyond the module itself: `survey_notes` already
computed an `empty_leg` flag (CL-1518) that no reader used, and `declared_exceptions` (CL-1551) already
names the two exception kinds. Nothing is duplicated; the build moves the rule into one function.

## Differential

1. **The ratchet test's subtraction is narrow** (only `four_step`). Evidence for: the quoted line; A3's
   measurement, 73 with the two notes, 71 without.
2. **The landing is too wide**: an empty-leg note should not land at all. Evidence against: CL-1518's
   PROVISIONAL R-CL1518-1 (four steps, gate `scripts/mc_cl1518_graded_leg.py`) deliberately admits it
   beside its NOT USED source under addendum 1833, and CL-1551 ages it. Re-opening that is not this row's.
3. **The rule has two copies** (the cause beneath 1): the landing computed admission inline; the survey
   had no field saying "admitted under which exception", so every reader re-derived it. Evidence for:
   `survey_notes` sets `four_step` and `empty_leg` separately, and `empty_leg` there is True even for a
   note the landing would refuse for ANOTHER missing leg. A test subtracting `empty_leg` alone would open
   a loophole (plant `R-empty-noagree.md`).

Chosen: 3, which contains 1.

## Gap

Missing: one admission rule that the landing and the ratchet both read. Today, a note the landing admits as
an empty graded leg is counted against the ratchet's pin, so it turns S1 red on landing (A3, 73 <= 72),
and the pin's headroom rations an honest declaration by arrival order.

## Classification

Engineering, inside the delegation interval: no money, order, universe or compliance; no new number in a
decision path (the pin 72 is unchanged and not re-measured); no amendment; no append-only rewrite.

## Pre-mortem

Assume this failed in a month. (a) A third exception kind is added to the landing inline and not to
`declared_exception`: guarded, because `landing_reasons` now calls `admitted_why` and the agreement test
fails on any case where the two readers part. (b) `declared` hides notes: no, `against_pin` returns them
by name and the assertion message lists them; `declared_exceptions` still ages them to AMBER at 30 days.
(c) An empty-leg note missing a second leg slips under the pin: planted (`R-empty-noagree.md`), counted.

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| B | Sandi Metz, "The Wrong Abstraction" (2016), https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction, read in full 2026-12-23. Sells: the book "99 Bottles of OOP", courses, speaking and consulting ("Work With Me"), all linked on the page | ARGUES THE OTHER WAY: "duplication is far cheaper than the wrong abstraction"; the sign of a wrong one: "If you find yourself passing parameters and adding conditional paths through shared code, the abstraction is incorrect." | object-oriented application code; practitioner experience, not measured |
| A | D. L. Parnas, "On the Criteria To Be Used in Decomposing Systems into Modules", CACM 15(12), 1972. NOT USED: the one mirror that served it (wstomv.win.tue.nl) is a scanned image the fetcher could not extract; cs.umd.edu returned 403. Not cited for any finding here | (would ground: one design decision, one module) | — |

Reading against Metz: the shared function takes the note's own findings, its text and its cutover flag,
and has no caller-specific parameter or branch; the landing and the ratchet want the SAME answer by
CL-1551's own definition. Metz's sign of a wrong abstraction is absent, so her case for duplication does
not apply here. Her case does apply if a future reader needs a different admission: then it gets its own
function, not a flag on this one.

## Reconciliation

Code: the landing admitted two kinds and the ratchet subtracted one. Vault: CL-1518's row and CL-1551's
`declared_exceptions` define a declared exception as either kind. Research: Metz warns against forcing
unlike callers into one abstraction; these callers are alike. Why they disagreed: an unbuilt intent. My
CL-1518 build wired the new kind into the landing and the aging, and not into the ratchet.

## Measurement

Measured on this tree (wt-A6 at 9712482c plus the build), with A3's two notes and their planted-run tests
copied in from wt-A3 and then removed (research/data/R-CL1566/a3_notes_on_build.txt):
`landing_reasons` returns [] for both; `against_pin` reads 71 against the pin of 72, with 82 declared
exceptions listed by name, both F268 notes among them as `empty graded leg`; the ratchet test 4 passed.
Before the build, A3 measured 73 against 72 with the same notes (the CL-1566 row).

**Simulation leg (planted run):** tests/test_cl1566_empty_leg_ratchet.py

No figure, threshold or policy moves: the pin stays 72 and the 30-day line is CL-1551's. The planted run
is four tests: the empty-leg note admitted is counted apart (RED on 9712482c); a conforming note declares
nothing (twin); three notes the landing refuses still count against the pin (RED); and the landing and the
ratchet agree on all six cases (RED). Run on 9712482c: 4 failed (research/data/R-CL1566/plants_on_head_9712482c.txt).

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no
fitted figure). A settled ruling it re-opens: none (R-CL1518-1 is kept as built; the pin is not
re-measured). An existing module it duplicates: none; it removes a duplicate.

## What the mechanism does that the check does not require

The check needed only A3's two notes to stop counting. The mechanism makes the landing and the ratchet one
rule (`admitted_why`, `declared_exception`), adds the `declared` field and an `against_pin` reader that
lists every exception by kind, and adds a tally of admitted empty legs. A note the landing refuses for a
second missing leg still counts, which a bare `empty_leg` subtraction would have let through.

**Agreement:** the three legs agree. The code had two copies of the rule; the vault defines one; Metz's
argument for duplication rests on callers that differ, and these do not. Where they could disagree, a
future reader that needs a different admission, the note says to give it its own function.

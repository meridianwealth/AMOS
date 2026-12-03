# R-CL1051: a ruling Hussain ratified later still reads self-resolved at the close

F272 / CL-1051, session A15, worktree wt-A15, 2026-12-03. Found by A3, logged by amos-assistant into F272
(vault a4655308, door 911530f1), handed to A15 to build first after the clear. An engineering row, no ruling
owed. A defect in CL-1043's own check (addendum 1565, build 175e710a).

## Route (R4)

**The claim:** `provisional_build.self_resolved_ids` returns ids Hussain has ruled, so the close's check A
(`handoff_check.provisional_readiness`, OPEN hands) asks a READY four-step note of a ruling that is his, and
reds a close falsely.

- **File and quote:** `adaptive_apex/governance/provisional_build.py` at 832dbb53, `self_resolved_ids`:
  `if RL._LEDGER_PROVISIONAL_CUE.search(clause) and not HIS_RULING.search(clause):`. The "not his" test
  reads the SAME clause that self-resolves. A ratification in a later dated note or a later addendum is
  never seen.
- **Plant on the record:** addendum 1180's RULINGS: *"one self-resolved and PROVISIONAL, R-CL483-1"*; the
  dated note under 1180 (2026-11-12): *"CL-483 RULED by Hussain in the assistant session: R-CL483-1
  RATIFIED"*, his word *"yes"*. `self_resolved_ids(block 1180)` returns `['R-CL483-1', ...]` at 832dbb53.
- **Step that answered:** 4, who consumes the value. The consumer is `provisional_readiness` (check A at
  the close), and the one owner of "which ids did he rule" is `adopt_authority.ruled_index`, which records
  R-CL483-1 as his (addendum 1180, NOTE4). Clause (a): the two owners contradict, and that is the finding.

## Differential

1. **The ratification note is malformed**, so ruled_index should not index it either. Against: ruled_index
   indexes it (1180 NOTE4), and the note carries his verbatim "yes" and the word RATIFIED. The note is fine.
2. **`self_resolved_ids` reads "his" in the wrong scope** (taken): the clause, not the record. Separating
   evidence: of 118 distinct ids read self-resolved in addenda from 1100, the 42 that ruled_index holds as
   his are all ratified elsewhere than the self-resolving clause (sample read: R-CL483-1 under 1180, R-CL652-2
   under 1182 note 12, R-CL914-1 under 1555 "stands as built", R-CL989-2 in 1542's eighteen).
3. **ruled_index over-reads** (it indexes non-rulings), so dropping by it would fail OPEN. Checked on the two
   suspect quotes: R-CL652-2's quote is *"didnt get it"* but the note records his answer *"a"* and RATIFIED;
   R-CL914-1's quote is 1554's *"approving three of the fve"*, and 1555 restates *"R-CL914-1 (S7) stands as
   built"*. Both are real rulings; the quote picked is imperfect, the id is right. Not the gap here.

## Gap (R3)

**Missing:** the close's reading of "self-resolved" does not consult the record of what Hussain ruled.
**Today, in its absence:** every addendum that self-resolved an id he later ratified owes a four-step note at
its close; 34 addenda from 1100 (42 ids) would red check A falsely.
**What the mechanism does that the check does not require:** `his_ruled_ids` gives every R-id the ledger
records as his, read by its one owner, so the hand-off's PROVISIONALS section is filtered the same way, not
only addendum 1180's shape; and an unreadable ledger gives no ids, so the check fails closed, never open.

## Classification

None of the delegation-interval kinds: no money, venue order, universe, compliance, §51/§46.3 amendment,
append-only rewrite, external send, or new number in a decision path. Engineering; built under the hand.

## Pre-mortem

Assume it failed in a month. (i) ruled_index indexes an id he did NOT rule (a quoted question, a negation it
misses), and a truly self-resolved build lands without its note: the drop fails open by exactly ruled_index's
over-reads. Bounded: ruled_index is also what authorises adopts (`adopt_authority`), so an over-read there is
already a defect of the higher-stakes owner. (ii) He ratifies a DIFFERENT option than the one built: the id
reads his and no note is asked, though the build does not match his ruling. Out of scope here; the ruling's
own route compares option to build. (iii) The ledger at HEAD is unreadable: no drop, the old reading stands.

## Research (graded)

The external rows are quoted as fetched in full text by CL-1043's research leg (committed in
`research/R-CL1043-four-step-enforcement.md`, "Research (graded)", 2026-12-03); not re-fetched here. Their
scope is authority checks in general; this note applies them to one reader of the ruling record.

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9), https://www.cs.virginia.edu/~evans/cs551/saltzer/ (A: classic, sells nothing) | *"Every access to every object must be checked for authority."* | "whose ruling is it" is read from the record of authority (ruled_index) at the act, not from the clause that was written before he ruled |
| A | same paper | *"proposals to gain performance by remembering the result of an authority check be examined skeptically."* | the self-resolving clause is a remembered verdict; the later note supersedes it |
| A | same paper, economy of mechanism | *"Keep the design as simple and small as possible."* | call the one owner (`ruled_index`), add no second ruling reader |
| B | DORA, "Streamlining change approval", https://dora.dev/capabilities/streamlining-change-approval/ (B: Google Cloud's programme; Google sells cloud and DevOps tooling) (ARGUES THE OTHER WAY) | *"no evidence was found to support the hypothesis that a more formal, external review process was associated with lower change fail rates."* | a stricter check need not catch more; here the over-strict reading reds 34 closes with no defect behind them |
| D | `adopt_authority.ruled_index` (code, 832dbb53) | the estate's one owner of which ids Hussain ruled | the record read |
| D | addendum 1180 and its dated note | self-resolved, then RATIFIED in a later note | the plant |

Not performed: no source was found that measures false-red cost of a provenance check; left to our own
measurement below.

## Reconciliation

Code (`self_resolved_ids`) says the clause decides. Vault and ledger (1180's dated note, 1542, 1554/1555)
record rulings in later notes and addenda, by design: the assistant writes his word under the addendum it
rules. Research leg: none. They disagree because the code was written for the self-resolving clause (CL-1043,
measured on the declaring text only, addendum 1565) and the record's later-note shape was not in its
measured worlds. Reconciled: "his" is read from the record's owner, not from the clause.

## Own measurement (measured on this tree, 2026-12-03)

`py -3.14 research/cl1051/measure.py 832dbb53`, the committed `MILESTONE_LEDGER.md` at 832dbb53, derived
from data: 34 addenda from 1100 read a his-ruled id self-resolved; 42 distinct ids are his, 76 stay
self-resolved. A3's figure (34) is reproduced exactly.

## Simulation

**Simulation leg (planted run):** tests/test_cl1051_ratified_not_self_resolved.py

No figure, threshold or policy moves, so no `mc_` gate is owed; the change narrows a reading to the owner's
record. The plant (addendum 1180 at 832dbb53) and twin (a truly self-resolved R-CL99991-1) run on the shipped
path, `provisional_readiness`, with the pinned ledger. Plant RED with the HEAD caller line, GREEN with the fix;
twin GREEN on both. Scenario coverage: `scripts/mc_cl1043_four_step_enforcement.py`'s worlds still run on
`self_resolved_ids` with no `his`, the old reading, unchanged.

## Break-test before adopting

- reused holdout, hindsight labels, small N per cell, cost differences: not applicable (no fitted figure).
- uncounted trials: one build, the first reading taken.
- a settled ruling it re-opens: none; it reads his rulings, it does not re-read them.
- an existing module it duplicates: none; it CALLS `ruled_index` rather than adding a second ruling reader.

**Agreement:** code and record agree once "his" is read from `ruled_index`; they disagreed only on scope.
The one disagreement left standing is pre-mortem (i): the fix inherits ruled_index's over-reads.

## Rulings

None owed.

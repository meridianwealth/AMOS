# R-CL1298 — the shadow-exit line "HC.release.promotion since 2026-10-30": was it a catch?

Session A14, worktree wt-A14, F119-S28-RELEASE-FLOW / CL-1298, 2026-12-10. Taken at amos-assistant's word
("yes, take it ... answer nothing and adopt nothing"), under Hussain's hold in ledger addendum 1609 item 15:
*"yes have the checked properly and use the two way ratchet system to thoroughly check things and breaktest it
once done so we know what we are ruling on"* (LEFTOVER R-CL920-1). This note is that check for ONE of the six
lines. It answers nothing: the answer is the reader's (`tools/shadow_exit.py answer`), after Hussain rules.

**The question put to the sitting.** The shadow exit (`adaptive_apex/health/shadow_exit.py`, F246 / CL-1054,
faf8cb11) raises the key `HC.release.promotion since 2026-10-30` to its reader, amos-assistant, at each session
start. A "caught" answer passes the detector gate's hand-typed prospective check (`detector_changes.by_exit`)
and the question leaves shadow at the next nightly; a "false" answer keeps it in shadow and counts one false.

**Route (R4) for CL-1298's own defect claim.** The register row says *"Promotion has been attempted every night
since, but nothing re-reads that evidence or adopts the detector"*. Step 2 of the routing (the owner's
docstring) contradicts it: `adaptive_apex/health/shadow_exit.py` says *"`caught_by_question`: what
`detector_changes.gate` reads as the prospective check: a "caught" answer on a raised line passes it, and the
question leaves shadow at the next nightly with no flag typed."* By clause (a) the contradiction is the finding:
the re-reading exists and has raised this line since 2026-12-04; what is missing is the reader's answer, held
by ruling, and (step 1 below) any reader of the alarm once adopted.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

Measured on this tree against the LIVE root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` with
`research/measure_cl1298_promotion_line.py` (read-only there); the record is
`artifacts/cl1298_promotion_line/step1_run1.json` (reading day 2026-12-10). Derived from data, the stores
named on each line.

**The measurements.**

- **M1, is the would-be alarm TRUE each night** (`data/health/harness_ledger.jsonl`, 38 receipts of
  `HC.release.promotion`; `data/governance/promotion_acts.jsonl`, 34 attempts). 2026-10-29 reads *"no promotion
  was ever attempted"* (the attempt that night was started after the receipt was written, as the module's
  docstring says: *"Tonight's receipt therefore reads the attempt the PREVIOUS night started"*). Every one of
  the 37 nights 2026-10-30..2026-12-10 reads SHADOW *"it would read RED"*, and on each the chain's newest
  attempt before it was a `promotion_fail` or `promotion_lost`: 37 of 37 agree. Attempt kinds: promotion_fail
  32, promotion_lost 2, PROMOTE 0. The newest receipt carries 10 findings, the first *"current release
  r20261207-0ba5bb7 was built UNPROMOTED (--unpromoted) and is ADOPTED"*, and *"RED DAY: the attempt on
  c14bfb3ecda2 (2026-12-09) FAILED - 36 uncarried failure(s)"*.
- **M2, the adopted releases** (`data/governance/release_acts.jsonl`, 15 rows). Five `release_adopt` rows
  (2026-10-29, 11-11, 11-19 twice, 12-08), every one carrying "interim". The parser read no release name from
  the rows' fields (stated: the field is not named `release` or `name`); the unpromoted adoption is read from
  the receipt itself and from CL-1092's measured note (*"every adoption typed by hand on an interim basis, none
  from a promoted commit"*).
- **M3, the work-order key if adopted** (`receipt_findings.finding_id_for` on each would-RED receipt re-graded
  RED). One id for all 37 nights: `F-MECH-CAPABILITY-HC.release.promotion`. The key is the question, not the
  day, so a standing RED would be one condition, not 37.
- **M4, what it would freeze.** Component 50 ("Harness itself") sits in loop CROSS-CUTTING, which
  `freeze_board.SCOPE_OF_LOOP` does not scope: an adopted RED freezes nothing.
- **M5, does anything else raise it tonight.** On 2026-12-10 no adopted question raises the promotion line.
  Two receipts mention promotion and are not it: `CAP.G8.adaptive_apex/health/promotion_judge_che` (AMBER, an
  orphan module) and `HC.repeat_failure` (AMBER, *"102 station(s) failing cycle after cycle"*, read off the
  promotion record's gate return codes, not the line).
- **M6, the exit as it stands** (`data/health/shadow_exit_answers.jsonl`: 0 rows, the store has never been
  written). Raised key `HC.release.promotion since 2026-10-30`, raised 2026-10-30, 0 false. The detector gate
  on the record as it is: NOT adopted, failing check `prospective_pass` only. With a planted "caught" (never
  written): adopted. With a planted "false": not adopted.
- **M7, was the episode UNSEEN** (the gate's T3). Registered 2026-10-28 (`REGISTERED_ON`, commit 6ce4028c);
  first attempt 2026-10-29; first would-alarm 2026-10-30. Its registration evidence was *"the live reading of
  2026-10-28: SKIPPED - no promotion was ever attempted"*: the lens was written before any attempt existed, so
  the RED day it has read since could not have shaped it.
- **M8, who would READ an adopted RED.**
  (a) `order_freshness.mechanical_receipt_keeps` on an adopted RED receipt of this question: **False**. The
  receipt's checker is CAPABILITY (`release_promotion._receipt`), and the inlet keeps *"every non-CAPABILITY
  receipt, and the CAPABILITY receipts that are H41 escalations"*. No finding, no work order, so no fix-loop
  row (the fix loop opens rows from work orders).
  (b) `authority_gate.effective_outcomes` skips it: *"if r.checker == "CAPABILITY" or r.outcome not in ("RED",
  "AMBER"): continue"*.
  (c) Freeze scope: none (M4).
  (d) On 2026-12-10, 32 HC.* question families wrote CAPABILITY receipts; the two adopted ones reading AMBER,
  `HC.field_reach` and `HC.fixloop.untaken` (AMBER on each of the 9 run days 2026-12-02..12-10), carry no
  finding id, and neither appears in `data/health/findings.jsonl` or `data/health/work_orders.jsonl`.
  (e) RED question ids a day: 8 on every run day 2026-11-26..12-08 except 2026-12-01 (1), then 7 and 6. The
  L-emitter's status (`l_emitter._status`) reads "attention" on ANY RED, so it already reads "attention".
  **This is logged as CL-1382** (K04, F246-RULED-BEHAVIOUR-UNPLANTED, owner A15; vault 75885291, door lines
  46e49c4f): adoption on this checker changes the receipt's word and nothing that reaches a person.

**Option A: "caught" now (adopt).** Broken on M8: the catch is true (M1, M7) and adoption passes the gate (M6),
but the adopted RED reaches no inlet, no gate, no freeze and no changed status word. What it DOES change: the
receipt reads RED instead of SKIPPED (`crew_projection._post_health` names the day's newest RED receipt, so it
can surface there when it is the newest), and the exit line stops repeating. CL-1298's consequence (*"invisible
to every alert"*) is NOT ended by A alone. A does not break on harm: M4 and M8(b) show it can freeze or gate
nothing.

**Option B: "false" (stays in shadow, one false counted).** Broken on M1: 37 of 37 would-RED nights agree with
the promotion chain, and CL-1092's own measurement agrees (PROMOTE 0 of 34). Calling a true alarm false records
a false alarm against a correct detector, and the false count is what the exit weighs against it later.
Unbroken on nothing: no store supports "false".

**Option C: hold the line unanswered until a promotion passes, then judge.** Broken on M1 and CL-1092: no
promotion has passed in 34 attempts and the sweep that would let one pass is open (CL-1092, its nightly gate
reds). The detector exists to say exactly the state C waits out; holding it in shadow for the duration of the
condition it was built to raise inverts it. The line also keeps repeating at every reader session start (one
line, not a flood: `shadow_exit.lines` collapses a question to its oldest key).

**Option D: "caught" now, and CL-1298 stays OPEN until CL-1382 gives the adopted RED a reader.** A's act, with
the disposition split: the exit's question (was it a catch) is answered on M1/M7; CL-1298's consequence is
carried by CL-1382, which owns the inlet. Broken on: a settled ruling it re-opens? No: the hold (1609 item 15)
asks for this check before the answer, and D answers only after the ruling. An existing module it duplicates?
No code. The break that stands: D makes CL-1298's close depend on another cluster's row (F246, A15), so
CL-1298 cannot close in F119's next close unless CL-1382 lands first.

# R-CL1212: a blind read whose run never completed is graded as the reader failing (F149 / CL-1212, session A13, 2026-12-18)

Needs a ruling: **no** for the build (the row's own cell: *"the build (a run that did not complete is recorded as
not run, never graded) is engineering"*). The set-aside of the 10 rows already inside R-CL619-2's pre-registered
block is Hussain's. It is NOT built here; it is raised through amos-assistant, as the row says.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/blind_close.py` `read_case` (at 2fd92d75):
`ok, detail = AR.grade_blind_read(res.text, truth(case))`. It grades `res.text` whatever `res.returncode` says, and
`run_close` writes every result as `"event": "read"`, an exception included (`{"pass": False, "error": ...}`).
`agent_roles.forward_block` counts every `read` row of the model.

**Step that answered: 5 (the store that records what happened).** `data/governance/blind_reads.jsonl` (live, read
2026-12-18): 533 rows, 71 `read`, and 10 of those carry `returncode` 1, `cost_usd` 0.0, `model_ids` [] and why
"no LOCUS line": CL-546, CL-661, CL-622, CL-662, CL-655, CL-397, CL-581, CL-287, CL-708 and CL-728, the same 10
the row names. Step 2 (`read_case`'s own docstring: *"Run one blind read ... and grade it"*) assumes a run happened.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check blind_close` and `--check forward_block` name `blind_close.py`,
`agent_roles.py` and `blind_read_runner.py` (the runner, whose `RunResult` already carries `returncode`). The
record already has a `not_run` event, written for a policy stop, with `report_lines` printing it. The fix reuses
it; it adds no new event.

## 3. Differential

- **D1, the runner's failure is graded as the reader's (CL-1212).** Separates: a run with rc 1, no text and USD 0.00
  is recorded `read`, `pass` False. Measured: 10 of 71.
- **D2 (rejected): the reader answered and named no file.** It would show cost above 0 and a model id. All 10 have
  `cost_usd` 0.0 and `model_ids` []: no model ran.
- **D3 (rejected): the grader is too strict.** The 61 completed reads are graded as before, and the twin keeps a
  completed wrong-file read a failure.

## 4. Gap (R3)

**What is missing:** the step between a run and its grade that asks whether the run completed.

**What the system does today in its absence:** an outage is charged to the reader's calibration. The quick read
Hussain asked for prints forward 22/30 (Wilson lower 0.556, under the 0.60 bar), and the case is never retried
because `already_read` and `forward_read_cls` count it read.

**What the mechanism does that the check does not require:**
- a run that did not complete is recorded NOT RUN with its reason, return code and spend, and its spend still counts
  toward the day's cap;
- the case is retried at a later close;
- an exception ends its intent, so it is not reported DIED;
- `forward_block` NAMES the block members already recorded this way (`runner_failures`), without moving them.

## 5. Classification

No money, order, universe or compliance path; no §51 or §46.3 amendment; no append-only rewrite (rows already in
the store are untouched); no new number in a decision path. The pre-registered block's membership is unchanged; the
set-aside is the governance act, and it is Hussain's.

## 6. Pre-mortem

"In a month this failed." (1) A run that exits 0 with a partial answer is graded. That is right: it completed, and the
grade decides. (2) A reader that crashes every time is retried every close and spends without end. Bounded by the
day's cap, which now counts NOT RUN spend, and by the per-close cap. (3) Someone reads `runner_failures` as having
moved the block. The field is `informational: True` and the test pins `n` unchanged.

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| ~~A~~ | ~~Little and Rubin, *Statistical Analysis with Missing Data*, 3rd ed., Wiley 2019, ch. 1 and 3~~ | ~~scoring a missing outcome as a failure biases the estimate unless the missingness is unrelated to the outcome, and it shifts the estimate toward failure~~ | ~~decides: a run with no answer is missing, not wrong~~ |
| ~~A~~ | ~~Armitage, McPherson and Rowe, *Repeated significance tests on accumulating data*, JRSS A 132(2), 1969 (already cited by `forward_block`)~~ | ~~changing a pre-registered sample after looking inflates error~~ | ~~decides: do not re-label the block's existing members in code~~ |
| ~~B~~ | ~~Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 4~~ | ~~availability and correctness are separate indicators~~ | ~~shapes: NOT RUN is an availability record; the grade is correctness~~ |
| C | "if the role cannot run, it cannot serve: count it" (operational practice) | **ARGUES THE OTHER WAY** | taken as a constraint: the outage is recorded with its reason and spend, never dropped |

~~Cited from prior knowledge at abstract depth; not re-fetched this session.~~

### Dated correction, 2026-12-22: the literature rows above re-graded on their FULL text (Hussain's standing rule, addendum 1833: *"can we make sure if you need access to literature you ask instead of reading abstracts"*)

The rows above were cited at abstract depth and are struck. A source now counts only where its full text was read (fetched in full, or extracted locally from the author's PDF; nothing committed). Each NOT USED row was sent to amos-assistant on 2026-12-22 (msg 533b4d19) for Hussain to supply, and no claim, option or recommendation rests on it.

| Grade | Source | Full text? Passage | Use |
|---|---|---|---|
| B | Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 4, https://sre.google/sre-book/service-level-objectives/ | FULL TEXT. "Indicators": *"availability, or the fraction of the time that a service is usable"*; "What Do You and Your Users Care About?": *"All systems should care about correctness: was the right answer returned"* | shapes: NOT RUN is an availability record, and the grade is correctness |
| NOT USED | Little R.J.A. and Rubin D.B., *Statistical Analysis with Missing Data*, 3rd ed., Wiley 2019 (book; no full text) | not read | none |
| NOT USED | Armitage P., McPherson C.K. and Rowe B.C., *Repeated significance tests on accumulating data*, JRSS A 132(2) 1969, https://doi.org/10.2307/2343787 | not read (JSTOR) | none |

**What carries the two decisions the struck A rows carried:** Hussain's ruling R-CL619-3 (addendum 1809, governing, full text in the ledger): the runner failures are SET ASIDE by the run-record criterion, not graded. That is both "a run with no answer is missing, not wrong" and "changing the block's members is his act, not code's". The build is unchanged.


## 8. Reconciliation

- **Code:** every result is a `read`.
- **Vault and ledger:** R-CL619-2 pre-registered a block that grades the READER, against bar 0.60 (addendum 1122).
- **Research:** missing is not failure; do not re-label a pre-registered sample.

They disagree. **Cause: unbuilt intent.** The block was ruled to measure the reader, but the code had no step that
says whether a reader ran.

## 9. Measured on our stores

**Measured on the live tree**, `data/governance/blind_reads.jsonl`, read-only, 2026-12-18 (newest row
2026-12-12T09:00Z): 533 rows, 71 `read`, 82 `not_run`; 10 `read` rows with rc 1 (the row's 10). After the build,
`forward_block(rows, 'claude-opus-5-5')` reads n 71 FILLING (unchanged) and `runner_failures` n 10 with those 10 ids.
The quick read is unchanged at 22/30, lower 0.5555. `tally` is unchanged at 52/71. Only new runs are recorded the
new way.

## 10. Contract

- **Goes quiet:** a run with rc ≠ 0 or no text graded as a failed read, from the first close after the release
  carries this.
- **Must not move:** the grade of a completed read, the block's membership, `tally` on existing rows, and every
  other test in `tests/test_cl619_close_blind_read.py`. One test there pinned the defect (a crash recorded as a
  failed `read`); it is changed by function identity to expect NOT RUN: 30 collected before, 30 after.
- **By:** the next close whose blind read hits a runner failure.

## 11. Plants

`tests/test_cl1212_blind_run_not_completed.py` (10 tests). On 2fd92d75, 7 fail: every plant, plus the twin that
reads the new field. The spend test passes there too, because a failed run is a `read` carrying its cost: it guards
the spend, it does not plant the fault. After the build, 10 of 10 pass.

**Simulation leg (planted run):** tests/test_cl1212_blind_run_not_completed.py

No figure, threshold or policy in a decision path moves, so no Monte Carlo gate is owed (drill step 13).

## 12. Break-test before adopting (drill step 14)

- **Reused holdout:** the block is untouched, so nothing is re-used.
- **Hindsight labels:** none; the rc is recorded at run time.
- **Small N:** not applicable.
- **Uncounted trials:** a NOT RUN is counted, with its spend.
- **Cost differences:** spend still counts toward the cap.
- **A settled ruling it re-opens:** R-CL619-2's block is not re-labelled; that is left to Hussain.
- **An existing module it duplicates:** it reuses the `not_run` event.

## 13. Triangulation

**Agreement:** all three legs agree. The ruling measures the reader, the research says missing is not failure, and
the store shows the 10 runs never reached a model. They disagree only on the 10 rows already in the block. The
store says set them aside (22/25, lower 0.700); the ruling's pre-registration says the block is not re-labelled
after a look. That conflict is Hussain's, and the build names the rows without moving them.

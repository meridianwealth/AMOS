# R-CL502 — the creation loop's second judge, and a record that could not say when or in which run

Session prod-2f, 2026-11-03, cluster F09-LOOP-RECORD-UNTIMED (handed by
Hussain, relayed by amos-assistant, F09#2). Needs a ruling: no, as logged.

## 1. The fault, re-verified (station 1)

The row was re-measured on the live stores before anything was built, not
taken from the log:

- `data/loop_state/bg_passes.jsonl`: 57 rows. 23 timing-judge rows carry
  `batch_id`; the 34 `HOLD-` rows (route `hold-premium`) carry neither
  `batch_id` nor `record`.
- `data/loop_state/bg_failures.jsonl`: 5,657 timing-judge rows (204 of them
  with `record`, the rows written since F09 landed) and 170 `HOLD-` rows,
  none with `batch_id` or `record`.
- the trial pool: 204 hold judgements (`HOLD-<sym>-1d`, EPISODE), every one
  registered and resolved on 2026-10-29; 706 hold screens; 2 bucket screens;
  no basket judgement yet.
- the run journal (`bg_events.jsonl`): 545 rows, 204 `judge_start` and 204
  `judge_end`, every one a timing judgement. **No hold event at all.**
- **Sharper than the row:** `py -3.14 tools/judgement_record.py` raises
  `KeyError: 'batch_id'` at `adaptive_apex/research/judgement_record.py`
  line 80 (`out[r["batch_id"]] = r`) on the first hold row. The estate's one
  reader of "N failed in M judgements" (CL-87) has been unable to run since
  the first hold row was written, 2026-10-29. And it read only `BG-`
  held-out batches, so even without the crash no hold judgement was ever in
  its count.

## 2. Gap (R3, named before the build)

**What is missing.** The premium stage (`premium_stage._nominate_and_judge`)
is the creation loop's second judge. It writes into the same pass and failure
stores as the timing judge, but none of F09's record: no `run_id`, no times,
no `data_as_of` on the row, and no journal entry around the judgement.

**What the system does today without it.**
- a hold verdict says only its `run_on` date: which sweep, which run and at
  what time are unrecorded;
- a run killed between registering a hold nomination and resolving it leaves
  a registered batch and silence, the exact state F09 was built to end for
  the timing judge;
- a raising hold judge is caught by the loop's guard and leaves no cause;
- the count's one reader crashes.

**What the mechanism does that the check does not require.**
- One journal class, `loop_record.Judgement`, now serves BOTH judges: the
  timing judge's decorator was refactored onto it. A third judge gets the
  record by construction instead of by a later fold. That is the class of
  omission this row and CL-484 both found.
- The intent is written BEFORE the nomination is registered, so a kill at
  any later point is recoverable.
- The reader counts both judges, split by judge, and names the rows that
  cannot be placed in a run (`rows_without_run_record`, 5,680 on the live
  stores: every row written before F09 or by the hold judge before this
  fold).

## 3. Sources, graded (station 5)

F09's graded table (`research/R-F09-loop-record.md` §2) is the basis and is
not repeated. The rows that bear on THIS build:

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Mohan, Haderle, Lindsay, Pirahesh & Schwarz 1992, *ARIES*, ACM TODS 17(1) | the log record of an intent is forced to stable storage before the act it describes, and recovery's analysis pass finds the losers from the log alone | the hold intent is written, fsynced, before `register_nomination`, so the pool can never hold a hold batch the journal has not announced. The deliberate divergence F09 recorded stands: the pool's batch is never rolled back |
| A | Lamport 1978, CACM 21(7) | "IR1. Each process Pi increments Ci between any two successive events" | the hold events take the same per-run `seq` as the timing events: one order across both judges in one run |
| A | Chen & Jiang 2017, EMSE (replication of Yuan et al. 2012) | **argues the other way**: "bug reports containing log messages take a longer time to resolve"; the general benefit of logging did not replicate | as for F09, this build does not rest on a claim that records speed diagnosis. It rests on our own measurement (§1): a reader that cannot run, and 204 judgements no record can place |
| A | Simpson 1951, JRSS B 13(2) | an association in pooled data can reverse inside its strata; pooled counts over heterogeneous groups mislead | **argues against one undifferentiated count**: the two judges use different doors on different candidates, so `counts` gives the split by judge beside the total, and never the total alone |
| A | Harvey, Liu & Zhu 2016, RFS 29(1) | every test tried counts toward the multiple-testing burden | argues FOR the total: a reader charging multiplicity must see every judgement, hold ones included. Reconciled with Simpson by printing both (§9) |
| B | W3C PROV-O Recommendation 2013 (a standard, not peer-reviewed) | an entity `wasGeneratedBy` an activity with `startedAtTime` and `endedAtTime` | shapes putting the generating activity's run and times ON the generated row (`record`), not only in the journal |
| B | OpenTelemetry Logs Data Model 1.61 ("Status: Stable", not peer-reviewed) | Timestamp is the origin clock's time; exception attributes are `exception.type`, `exception.message`, `exception.stacktrace` | unchanged from F09: the hold events reuse the same names, through the same class |

## 4. Differential

Three designs were weighed:

1. **Decorate the hold judge with `journaled_judge`.** Rejected. The
   decorator's signature is the timing judge's
   (`sid, family, inst_key, series`), and its `data_as_of` is
   `series[-1][0]`, which is not what a hold judgement read: the holdout
   is filtered to the labelled dates. Forcing the signature would mean a
   second wrapper anyway.
2. **Copy the decorator's body into the premium stage.** Rejected. That
   makes two writers of one journal in two places, the duplicated-module
   failure this estate has paid for before. The next change to one would
   miss the other.
3. **Factor the intent, end, raise and record logic into one class
   (`Judgement`), used by both. Adopted.** V4 shows the refactor leaves the
   timing judge's journal byte-identical to the pre-fold one, under a
   pinned clock, on six scenarios.

Intent placement: after registration (P1) loses every kill between the two;
the gate shows 232 wrong statuses (116 under the first, weaker V1). Before
registration costs one orphan intent per kill-before-registration, which the
reader ignores because the pool holds no such batch (§11).

## 5. Pre-mortem

How this could be wrong:

- **The refactor silently changes the timing judge.** That is V4, at 0 of
  6 differing. The event keys, their order, and the row's `record` were
  compared under one pinned clock.
- **The hold rows' `data_as_of` means something different from the timing
  rows'.** It does, and deliberately. It is the newest bar the judge READ
  (the last holdout date), which F09's docstring defines `data_as_of` to
  be. For the timing judge that is the series' last bar. For the hold judge
  the returns are restricted to the labelled dates, so the two can differ.
  Stated in the module docstring.
- **The reader's new count is misread as a change in the loop's
  performance.** The sentence keeps CL-87's prefix and adds "answered by
  hold judge N, timing judge M". The live total moves from (unrunnable) to
  6,307, of which 204 are hold.
- **A pre-CL-502 row is keyed wrong.** It is keyed by `strategy_id`, which
  for a hold row is the pool's trial id (`hr.trial_id`). This was verified
  on all 204 live rows: every one reads ROW.

## 6. Simulation and the gate's own amendments

Gate: `scripts/mc_cl502_hold_run_record.py`, pre-registered in its docstring
before the first run. 600 worlds, seed 502. It runs the REAL
`PremiumStage` with an armed run record, and kills or raises at five points
of a hold judgement. Pre-fold copies are pinned at commit 2eac2987 and read
through git show.

Final run, GREEN:

| Measure | Shipped | Pre-fold |
|---|---|---|
| hold judgements unexplained (V1) | 0 | 168 |
| hold rows with a bad or missing record (V2) | 0 | 1,444 with none |
| reader faults (V3) | 0 | the pre-fold reader raised on 600 of 600 worlds |
| timing-judge journal differs from pre-fold (V4) | 0 of 6 | — |
| unarmed writes (V5, 60 worlds) | 0 | — |

Plants:
- P1 intent after registration: V1 232.
- P2 record dropped: V2 1,444.
- P3 reader keyed on `batch_id`: V3 600.
- P4 `data_as_of` dropped: V2 1,444.
- P5 raise not journaled: V1 52, which is every raise world.

All five read RED.

Amendments, recorded with their reasons:

1. **The non-dict-row scenario of V4 raised in BOTH copies**
   (AttributeError in `(row or {}).get`). V4 now compares the raise and its
   message as part of the behaviour. The pre-fold code has the same raise,
   and it is not this row's to change.
2. **P5 read GREEN on the first full run.** Recovery filed an unjournaled
   raise as ABANDONED, which is an explanation but the wrong one, so V1's
   "not unexplained" could not see it. V1 now also requires the drawn
   instrument's judgement to read exactly the status its event implies.
   That is the failure mode `feedback_test_the_gates_own_claimed_invariant`
   names: a gate whose invariant was weaker than its claim.

The judge and the nominator are stubbed in the gate. Their verdicts enter no
invariant, and the record is what is measured.

## 7. Own measurement

The fixed reader, run on the live stores on 2026-11-03 from the build tree:

    6250 FAILED and 57 PASSED in 6307 judgements (423 carried only by the
    pool's summary); 37 registered batches unanswered; answered by hold
    judge 204, timing judge 6103

By judge:
- timing: 23 passed, 6,080 failed, 37 open (35 reconstructed, 2
  unexplained, both unchanged from addendum 693);
- hold: 34 passed, 170 failed, 0 open.

`rows_without_run_record` is 5,680.

## 8. Route (R4)

- File: `adaptive_apex/research/judgement_record.py`, `_rows`.
- Quote: `out[r["batch_id"]] = r`, raising `KeyError: 'batch_id'` when run
  through `tools/judgement_record.py` on the live stores.

Routing, in order:

- Step 1 (own data): the key census in §1.
- Step 2 (the docstring): `judgement_record` says it reads "every BG batch".
  It was right for the one judge that existed when it was written.
- Step 4 (consumers): `tools/judgement_record.py` alone, plus the F09 tests.
- Step 6 (the ledger): addendum 693 built the record for the timing judge.
  F15's addendum 892 built the hold judge after it, and CL-484 (addendum
  1033) found the same one-writer omission for the data block.

Clause (a) applies: two owners of the judged-row stores disagree on the
row's keys, and that disagreement is the finding.

## 9. Reconciliation

- **Code:** two judges write one store, and only one of them was recorded.
  The reader assumed one judge.
- **Vault:** CL-502 names the record and the journal. It does not name the
  reader's crash, which is what made the omission break the count rather
  than only thin it.
- **Literature:** the write-ahead rule (ARIES) fixes where the intent
  goes. Simpson says the count must be split, and Harvey, Liu & Zhu say it
  must be total. Both are printed.

Agreement: the three legs agree once the count is printed both ways.
- The A sources fix the intent before the act and say every judgement
  counts.
- Our measurement shows a reader that could not run and 204 unplaceable
  judgements.
- The 600-world simulation shows 0 unexplained hold judgements after the
  fold against 168 before, with the timing journal unchanged.

They disagreed once: the first gate run's weaker V1 could not tell a wrong
explanation from a right one, and amendment 2 fixed the gate, not the code.

## 10. Classification

- K06, as logged with the row.
- No HALT class. No decision path reads the record. The hold verdict, the
  doors and the pool's deflation count are untouched. The intent's position
  moves no registration and no count.
- No ruling is re-opened. No module is duplicated:
  `tools/capability_inventory.py` was run on 2026-11-03.
  - `--check journaled_judge`: one module, `loop_record`.
  - `--check judge_start`: one module, the same.
  - `--check run_id`: seven modules. `governance/run_identity.py` records
    which CODE wrote a health receipt, a different question. The rest are
    other loops' or receipts' own ids.
- Holdout, hindsight labels, small N, uncounted trials and cost differences
  do not apply to a record. The gate is one pre-registered gate with two
  recorded amendments.
- Adjacent rows owned elsewhere are named and not touched:
  - CL-503 (hold rows' cost record, F10, prod-49, landed 91ff6263);
  - CL-494 and CL-495 (F127, prod-f7).

## 11. Known limits

- **The hold SCREEN is not journaled.** It is a look registered and resolved
  in one step with no judged row. A kill between its two writes leaves an
  unresolved `HOLD-SCREEN-` trial, which the pool's own `unresolved` list
  shows by the registry's rule. It is not a judgement and is not counted.
- **A kill before registration leaves an orphan `judge_start`.** It is
  recovered as `judge_abandoned` naming a batch the pool never registered.
  The reader iterates the pool, so it is ignored. This is the cost of
  write-ahead, accepted.
- **The 204 hold rows written on 2026-10-29 stay without `record`.** A
  record cannot be written after the fact without inventing times. The
  reader counts them in `rows_without_run_record`. They remain the only
  evidence CL-502 measured.
- **A basket judgement's row lives in the bucket record**, and the reader
  reads it there by kind. No basket has been judged yet. The path is
  covered by the gate's id rule and the tests, not by a live row.

# R-CL520 (second half) — the counted re-run on the same window, and the T1 re-entry admission record

F153 / CL-520. RULED by Hussain: the selection, retire-only and re-entry kinds (note under ledger addendum 1148, *"my point wasn't re entry for all failed strategies but ones which failed because of the delay we dont actually have"*), and the admission record (note under addendum 1155, "yes": *"A row that failed on the a-priori delay and passes its counted re-check under the derived bound re-enters forward paper through its OWN admission record, which T1's intake reads and verifies; the row's verdict of record stays FAILED"*). This note covers the build of what those rulings left unbuilt: `scripts/run_bound_rejudge.py --run`, the `BOUND_REJUDGE` holdout decision, `adaptive_apex/testing/reentry.py` and the readers it feeds. The policy itself was break-tested before the ruling (`research/R-CL520-rejudge-policy.md`, `research/R-CL520-t1-reentry.md`) and is not re-opened here.

## 1. Route (R4)

The claim: *a failed cell that would pass under the delay the estate actually has can never reach forward paper.* Quote: `scripts/run_bound_rejudge.py` at 173723cb, *"NOT YET BUILT ... `--run` ... hence RE-ENTRY TO T1 is not a pass row: a re-entrant reaches T1 forward paper through its own admission record, which T1's intake must read"*. Step 2 (the failing thing's own docstring) answered: the runner names its own absence. Step 4 (who consumes the value) found a second gap the docstring does not name: `adaptive_apex/testing/forward_judge.py` `creation_limits` reads R-CL-16's stop-out limit *"from its EARLIEST pass row"*, and only from `bg_passes.jsonl`. A re-entrant's row cannot be there (642's clamp), so without a shared reader it would trade with its limit ABSENT.

## 2. Differential

- **(a) Only the runner is missing.** Build `--run`, write the outcome, done. Rejected: intake admits only what `ledger_status` reads `passed` from the passes ledger (`adaptive_apex/testing/intake.py` `verify`), so a re-entrant has no door, and the forward judge would read no limit for it.
- **(b) The door and the readers are missing as well (chosen).** The evidence that separates them: `intake.verify` halts on `status != passed`, and five forward readers look a strategy's creation row up by id in the passes ledger only (`forward_judge.py` line 620, `t2_live_run.py` `_f28_breakeven_bps` and `_delay_wait_reason`, `holder_restatement.py`, `t1_paper_run.py` `creation_of`).
- **(c) Write the re-entrant to the passes ledger with a flag.** Rejected: it breaks 642 (*"a later read of the same held-out data can never grant a pass"*), and every reader that counts creation passes would count it.

## 3. Gap (R3)

Missing: a counted re-judgement that changes ONLY the delay, a door into T1 that is not the pass ledger, and one reader of "the row creation judged this strategy on" that includes re-entrants. Today, without them, the 17 a-priori-priced failures (measured below) stay failed for good, whatever the measured delay turns out to be.

What the mechanism does that the check does not require: it proves it read the same bytes (F29 digest), refuses a restated window by name before any look, holds the original's cost, candidate, shape and origin fixed, re-derives every claim of the admission record from the ledgers at intake, and labels a re-entrant FAILED-of-record wherever it lands.

## 4. Classification (step 6)

- No money, no venue order, no universe or compliance change. A re-entrant reaches T2 and live only through their own gates.
- No new number in a decision path: `DRIFT_FLOOR` (100) was ruled with the selection; this build adds no threshold.
- The authority widened (intake admits a FAILED row) is exactly Hussain's ruling under 1155, and only for the kind it names.
- The re-entrant's TIME LIMIT (R-CL520-t1-reentry §4 (c)) would be a new number in a decision path; it stays unbuilt and is carried as a LEFTOVER for its own pre-registered run.

## 5. Pre-mortem

*Assume this failed in a month. Why?*
1. The vendor restated the series, the re-run judged other bytes, and a "re-entrant" stood on data the original never saw. Guarded: the digest check refuses RESTATED before any spawn (gate P1).
2. Something other than the delay changed: cost, candidate, labels, the trusted prefix. Guarded: the cost is the original's; the gate's NULL world plants a "new" delay equal to the old one and requires every door state and value and the holdout Sharpe to match (I2).
3. The re-entrant traded with no stop-out because the forward judge read its limit from the passes ledger. Guarded: `reentry.creation_rows_at` feeds `forward_judge`; a test pins the limit reaching it.
4. The clamp was bypassed and the re-run wrote a pass. Guarded twice: `holdout_discipline.clamp` at the judge, and `reentry.verify` refusing a re-run row that claims a pass.
5. A health check read the re-entrant's status as an authority disagreement and filed RED nightly. Guarded: c33 accepts a re-entrant only where its admission record names it.

## 6. Research, graded

| Grade | Source | Used for |
|---|---|---|
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth 2015, *Science* 349 (6248):636, "The reusable holdout" | adaptive reuse of one holdout overfits unless access is limited; each re-read is a look |
| A | Roelofs, Shankar, Recht et al. 2019, NeurIPS 32, "A meta-analysis of overfitting in machine learning" (argues the other way) | over 120 Kaggle competitions, holdout reuse produced little overfitting in practice |
| A | Bailey & López de Prado 2014, the deflated Sharpe ratio | a re-run is a trial: registered in the pool before the look |
| A | Harvey & Liu 2015, "Backtesting" | haircut by the number of tests |
| B | Blum & Hardt 2015, "The Ladder" (ICML; the authors' own algorithm, academic, not sold) | releasing only an improvement limits what a re-read leaks |
| B | our own code's ruled text: `holdout_discipline` (642, 643), `intake.verify`, `forward_judge.creation_limits` | what the estate already forbids and reads |

## 7. Reconciliation

- **Code** (what runs): the re-run decision did not exist; intake reads one ledger; five forward readers read one ledger.
- **Vault** (what was ruled): 642's clamp, 643's counted retry, CL-520's three kinds, the admission record (1155).
- **Research**: Dwork et al. say a re-read of the same holdout leaks, and the more adaptive the reuse, the worse. Roelofs et al. find the damage small in practice.

Where they disagree, WHY: Roelofs et al. measure leaderboards where thousands of submissions each reveal one number, and most competitors do not adapt hard. Our re-run is a single, pre-scoped look whose only adaptive input is a delay chosen by the venue, not by us. The reconciled picture: the re-read stays clamped (Dwork et al.'s caution, 642's ruling), and the real test of a re-entrant is FRESH data in T1 forward paper. That is the Ladder's logic: no verdict on the re-used data is ever released as a pass.

## 8. Measured on this tree

Measured on this tree, 2026-11-11, read-only, through `scripts/run_bound_rejudge.py --list` over the live stores:
- 17 failed rows priced on the a-priori bound, all station judgements (814), all FIRST_READ, intraday (15m to 8h), on two venues.
- 0 passes priced on the bound.
- 0 owed today: no venue has a measured delay or a derived bound yet.
- Every one of the 17 carries F29's consumed digest, so the same-bytes check is decidable on all of them.
- Their recorded judge durations run from 19 s to 2,151 s.
- The forward judge reads R-CL-16 limits from the passes ledger only (line 620 at 2879a6c7).

## 9. Simulation

`scripts/mc_cl520_rerun.py` (R24 pre-registered in its docstring) runs the REAL loop judge on the four cheapest real rows, in three scratch estates (NULL, FAST, PLANT). Results: §11.

## 10. Break-test before adopting (step 14)

- **Reused holdout.** Yes, by construction. 642's clamp keeps the verdict FAILED, and the re-run is never a pass. The only consequence of a computed pass is forward paper on fresh data.
- **Hindsight labels.** The regime labeller is causal and re-derived on the cut series; the NULL world's door equality would catch a label change.
- **Small N per cell.** 17 rows, scope measured. The policy's capacity cost was measured before the ruling (0.06 to 1.2 T1 slots).
- **Uncounted trials.** Each re-run is spawned in the live pool before the judge; intake refuses an admission whose re-run id is not a registered spawn (test plant).
- **Cost differences.** The original's charged cost is used unchanged, so the delay is the only moving input. A cost registered since is the cost dial's business, not this re-run's.
- **A settled ruling it re-opens.** None: 642 is enforced, not widened; 1155 widens intake for this kind only.
- **An existing module it duplicates.** It reuses F70's runner wiring (`run_presample_rejudge._shim_gate`, `_universe`, `_Args`), F29's fingerprint, `intake.VerifiedStrategy`, `intake.spec_hash_from_pool` and `intake.admit`. It adds one reader rather than five copies.

## 11. Results

`scripts/mc_cl520_rerun.py`, R24 pre-registered in its docstring on ~~2026-11-12~~ 2026-11-11, before the first run. Records are under `artifacts/mc_cl520_rerun/`.

- **Run 1: RED on I2 alone** (I1, I3, I4 and P1 GREEN). Two causes, both stated as amendment 4 before run 2:
  - A **gate defect**: the Sharpe fallback looked for a reading named `venue_executable`, and a bound-priced row names its verdict's reading `close_plus_bound`.
  - A **runner defect**, the kind the gate exists to catch. The re-run rebuilt the cost from the rounded `cost.round_trip_bps` (14.02 bps) where the judge had charged the exact float 0.0014019999999999998. That moved `cost_speed_limit` in its 16th digit on two of four rows. The runner now charges the exact float the judge charged (`judged_object.cost`).
- **Run 2: GREEN on every check**, same four rows (two venues, 4h and 8h). In the NULL world, every door's state AND value, and the holdout Sharpe, are bit-identical to the original's, so the re-run changes nothing but the delay.
- **Confirmation: GREEN** on four rows the fix never saw (CSCO.US, LRCX.US and PANW.US at 4h, BTC-USD.CC at 8h on Kraken).
- **P1** (one bar moved by one part in a million) is refused RESTATED, with no spawn and no judge, in both runs.

**A finding for the population, not the mechanism.** At a planted 60 s delay, none of the eight re-run rows computed a pass. They fail on doors the delay does not reach (sample sufficiency, KC1, KC2, the plateau). So the re-entry route is likely to admit few rows from today's 17, and its capacity cost is smaller than the policy test's upper figure. The admission path is therefore exercised on real data only vacuously; it is pinned by the plants in `tests/test_f153_rerun.py`.

## 12. CL-521 at the close of F153: a reading, provisional (R-CL521-4)

R-CL521-1 (addendum 1063) rules one scheduler in one process, with bar modules (parity, paper step, promotion decision, order step) due at each strategy's bar close plus the MEASURED publication lag of its data source. R-CL629-1 (addendum 1129, later) rules that the LIVE decision reads its executing broker's bars, while training and testing stay on EODHD.

The two owners meet as follows (R4 clause (a): the meeting is stated, not chosen):
- **Order step and live decision: built at bar close.** `scripts/loop_bars.py` is registered as `bar_loop`; its order module carries the T2 gate as preflight; T2 `--live` is retired for sub-day strategies (addendum 1155).
- **Parity, paper step and promotion decision** read EODHD bars, whose measured publication lag is 5 to 29 hours (CL-629's own row). Their "bar close plus measured lag" is therefore served by the tester's cycle, with F132's refresher (CL-557, asking at each closed bar) and per-bar writes (R-CL521-1 (viii)), which write one result per bar, however late.
- **Clause (iv), bookkeeping as child processes "so none sits in front of an order":** met for sub-day orders, which run in their own process. Daily orders stay on T2's hourly cycle, unchanged by R-CL629-1.

The reading: CL-521 is BUILT as its three rulings and the time-in-force ruling require, for every sub-day path. It is self-resolved, recorded IN FORCE AWAITING PRESENTATION, and sent to amos-assistant (addendum 718).

Break-test of the reading:
- **The alternative** was to move parity, paper and promotion into `bar_loop`. That would fire them at the broker's close on vendor data that does not exist for hours. It either decides on stale bars or retries to give-up, CL-654's shape.
- **What re-opens it:** a sub-day holder whose paper record lags its bar by more than one tester cycle.

**Agreement:**
- The three legs agree on the mechanism. The literature (Dwork et al.) says a re-read of the same holdout is a look and must be limited. Our rulings (642, 643, 1155) clamp it and count it. Our gate shows the re-read changes only the delay, bit for bit.
- They DISAGREE on how much the re-read costs. Roelofs et al. find holdout reuse cheap in practice, while Dwork et al. bound the worst case. The build takes the worst case for the verdict (never a pass) and the practice for the route (one counted look, then fresh forward data).
- Our own measurement adds what neither paper says: on today's rows the route is nearly empty, because the delay is rarely the door that failed.

*Dated correction, 2026-11-11 (session A6, after commit 4fa37000):* every gate run in section 11 was made on 2026-11-11 by the system clock. The date 2026-11-12 in this note, in the gate's docstring and in the record names under `artifacts/mc_cl520_rerun/` was this session's error. The records keep their names (append-only); the text is corrected by strike.

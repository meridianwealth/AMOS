# R-CL1484-1: on which dividend basis the stages compare one holding (F68 / CL-1484)

Session A2, worktree wt-A2, 2026-12-22. Cluster F68-FORWARD-COST-BASIS #2. Row CL-1484 was logged by A10 on 2026-12-21 as
the residual of CL-1111. It re-opens a STATED LIMIT of R-CL1111-1 (W15, built PROVISIONAL at 41fe3db2, four steps in
`research/R-F14-16-rulings-1111-1217.md`):

> *Stated limit. T1's signals read the net series. On an ex-date the leg's return differs from the gross one by about
> 0.15 x yield. Creation and T0 read gross.* (`adaptive_apex/testing/withholding.py` docstring)

So the route is four steps and a ruling, not a build.

**Four-step: step 1 of 4**

## 1. The question

* **The row's claim, with its file and quote.** `adaptive_apex/testing/withholding.py` is imported only by
  `scripts/t1_paper_run.py` and its gate. `scripts/t1_paper_run.py` says *"Only the series the step books moves: T0 and
  the F16 consumed record above keep the vendor's gross bytes."*
* **The consequence.** The stages compare returns on two dividend bases under one name.
* **What is asked.** Which basis each cross-stage comparison reads, and whether a figure compared across stages must be
  on one basis.

**The options:**

| id | what each stage reads |
|---|---|
| N0 | as built: T1 net, creation and T0 gross. The limit is stated, and each cross-stage reader declares the basis it reads |
| N1 | net everywhere: creation's backtest and T0 also credit `.US` dividends net. Re-judges the library on a new basis |
| N2 | T1 books net (the account's economics) and ALSO records its gross twin return. Every cross-stage comparison reads gross against gross |
| N3 | revert T1 to gross (`WITHHOLDING = False`). Re-opens CL-1111 |

## 2. Step 1: each option broken alone on the stores

Read on 2026-12-22, on the live tree, read-only.

### 2.1 The mismatch is LATENT today (a step-1 finding)

* The loops run release `r20261207-0ba5bb7`, built from commit 0ba5bb7e (`C:\dev\AdaptiveApex\releases\current`).
* W15 is commit 41fe3db2 (2026-12-14). `git merge-base --is-ancestor 41fe3db2 0ba5bb7e` is false, so **W15 is not in the
  running release.**
* No row of `data/tester/*.jsonl` carries a `withholding` reading (grep: 0).
* **Today every stage reads gross, and the two bases arrive together at the next adoption.** The row's harm is real, but
  not yet live.

### 2.2 Who compares a T1 figure with a creation or T0 figure

| reader | what it compares | basis today | basis under W15 as built |
|---|---|---|---|
| T0 parity (`testing/t0_parity.py`; `t2_live_run._parity_streak_unbroken`) | T0's live signals against the JUDGED backtest's | gross against gross | gross against gross. **T1 is not in it**, so parity is untouched |
| decay monitor (`scripts/run_decay_monitor.py`, `testing/forward_intake.profiles_from_passes`) | T1 telemetry against creation's F28 dials, among them `bad_luck_dial_drawdown` = *"the drawdown door's value: resampled p95 envelope"* (`research/creation_feedback.py`) | gross against gross | **net against gross**: T1's drawdown carries the tax drag, and the envelope does not |
| forward feedback (`research/forward_feedback.py`) and scorecard (`reporting/scorecard_writer.py`) | forward results set beside creation's expectations | gross against gross | net against gross |
| T1 trade count against the spec's expectation (T1_exit_up) | the count of T1 signals | gross signals | net signals: an ex-date bar near a threshold can flip |

### 2.3 The size of the mismatch, derived from data (R-CL1111-1 step 1, the same caches)

* The trailing 12-month gross yields of the measured names are 0.35% to 3.32%.
* The tax is 0.15 x yield, so **0.05% to 0.5% of return a year**, arriving in quarterly steps.
* Per leg so far, the median is 1.31 bp and the maximum 42.05 bp.
* The bias is one-sided. Net makes T1 read WORSE than creation, which leans toward a false decay or bad-luck alarm and
  never toward a false pass.

### 2.4 Each option, broken alone

* **N0.** It keeps the account's economics in T1 (CL-1111's point). Every cross-stage reader in 2.2 then compares net with
  gross. The direction is conservative, but it is a spurious signal under the name of decay, and the declared basis does
  not remove it: a reader can only discount it by hand.
* **N1.** One basis everywhere. But it re-judges the whole creation library on a basis the judged evidence was not
  pre-registered on, a settled-ruling hazard (drill step 14). T0 parity would also need a net backtest. The largest blast
  of the four.
* **N2.** One basis per comparison (gross against gross) and the economics kept (net in the book). The cost is a second
  return series per `.US` leg in T1's record, and every reader in 2.2 must name the twin it reads. Nothing is re-judged.
* **N3.** Removes the mismatch by removing CL-1111's fix: T1 overstates every `.US` hold by 0.15 x yield a year again.
  CL-1111 was logged for exactly that.

### 2.5 What step 1 settles, and what it leaves

* **Not a question:** T0 parity. It never reads T1.
* **Not urgent:** nothing is live until the next release adoption carries 41fe3db2.
* **Left for steps 2 to 4:**
  * Is the mismatch large against what each reader in 2.2 detects? The bad-luck envelope and the decay statistics have
    their own scales, to be read at the source.
  * Do the sources say a performance comparison across stages must share a tax basis? (GIPS treatment of withholding
    taxes; the attribution literature; read in full under addendum 1833.)

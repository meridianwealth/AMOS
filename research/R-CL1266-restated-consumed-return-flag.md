# R-CL1266 — a consumed T1 return the vendor later restates is recorded, and read by nobody who uses T1's returns

Session A8, worktree wt-A8, cluster F43-TRUSTED-PREFIX-UNENFORCED, row CL-1266 (batch B-2026-12-10,
Hussain "yes"; judge cluster B3, *"(ii) a consumed return restated by the vendor (a newer bar or
back-adjusted history) is re-marked or flagged, never silently kept"*, *"Restating past rows waits on
Q1"*). amos-assistant, 2026-12-10: build the FLAG; re-marking waits on Q1. Written 2026-12-10.
This note is the route and the gap. The build follows in its own commit.

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim** (the row): `adaptive_apex/testing/t1_paper.py` `step_paper`: *"bars at or before
`last_date` are skipped, so a consumed return is never re-marked"*. 1308.HK's 2026-12-04 step
booked -5.47% where the adjusted series now gives -3.30%.

1. *Our own data:* `data/tester/holder_restatements.jsonl` (live, read 2026-12-10) already carries
   1308.HK's holder with `"causes": {"RESTATED": 2}` and worst
   `{"cause": "RESTATED", "consumed": -0.05628792, "date": "2026-12-04", "now": -0.03360092}`.
   **The restatement IS detected and recorded.** The row's "never silently kept" is therefore
   about who SEES it, not whether it is measured.
2. *The docstring:* `testing/holder_restatement.py`: *"Nothing here decides: it records."* and
   *"a restatement of a holder's judged history is RECORDED here and re-judges nothing; this
   module is that monitoring's missing eye"* (ruling 643 (1)).
3. *Provenance and scope:* ruling 643 (1), *"a cell whose verdict of record is PASSED is not
   re-judged on held-out data; its later life is the forward stage's monitoring"*. Q1 (judge,
   open) asks whether booked returns are restated. Recording is in scope; re-marking is not.
4. *Who consumes it:* `grep` on 2026-12-10 for `STORE_READINGS`, `holder_restatements.jsonl` and
   the verdict `DIVERGED` across `adaptive_apex/` and `scripts/` (gates excluded) finds **no
   reader outside `holder_restatement.py` itself**. Its only output beyond the store is its own
   report `line`. The modules that USE T1's booked returns read `data/tester/t1_state.jsonl`:
   `health/milestone_score.py`, `testing/forward_judge.py`, `reporting/trading_headline.py`,
   `testing/forward_exposure.py`, `testing/g3_resolution.py` and nine more. None of them reads the
   restatement record.
- **Answered at step 4.** The flag exists. It is WRITTEN-NEVER-READ (benchmark class K07) by every
  consumer of the returns it qualifies.

## Differential

- **(a) The flag never reaches T1's consumers (the claim, narrowed by step 4).** Evidence: the grep
  above, and 1308.HK's RESTATED reading sits beside a T1 record that every consumer reads as booked.
- **(b) The detection misses cases.** It reads only registered holder legs at `1d`, and compares
  returns at the series' printed decimals. Partly true: a non-holder series T1 consumed is not
  read. But the row's instance (1308.HK) IS detected, so detection is not the gap the row names.
- **(c) The right fix is prevention at consumption** (do not consume a bar whose history is not
  yet restated). Against it as THIS row's build: nothing in the record says when a back-adjustment
  is pending. CL-1200's gate found no finalisation rule that holds for equities. That is
  R-CL1200-1's route (b), not a flag.

## Gap (R3)

**What is missing:** a reading that a consumer of T1's booked returns can join on, naming each
consumed return the vendor later restated (holder, series, date, consumed, now, cause), with the
rule that a consumer reporting a T1 figure says how many of its returns are restated.
**What the system does today without it:** the restatement is written to
`holder_restatements.jsonl` and read by nobody. The Stage-1 score, the forward judge and the
headline use the booked -5.47% as if final.

## Classification

Recording only. No booked return, verdict, size or order changes, and re-marking is Q1's. That is
engineering. One boundary is a ruling and is NOT taken here: whether a consumer should EXCLUDE or
DISCOUNT a restated return is Q1's question.

## Pre-mortem

- **The flag is added to one consumer and the others stay blind.** Mitigation: the reading lives
  in ONE function in `holder_restatement.py` that every consumer calls, and the first consumer
  wired is the one Hussain reads (the Stage-1 score's report line).
- **The flag counts restatements a back-adjustment explains away.** `compare_consumed` compares
  RETURNS, so a uniform re-scale reproduces. Only a return that truly changed is flagged.
- **The consumer's file is held by another session.** `health/milestone_score.py` is B4's (the same
  judge scope). The claim decides the order. If it is held, the function lands first and the wiring
  waits on the holder's release.

## Research (graded, A/B/C/E per addendum 411)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Stark & Croushore 2002, J. Macroeconomics 24(4) 507-31, abstract read (https://scholarship.richmond.edu/economics-faculty-publications/2; re-fetched for R-CL1200-1) | accuracy *"can be deceptively lower when using latest-available data rather than real-time data"* | A figure computed on one vintage and read as if on another misleads. T1's booked return is the real-time vintage, and a consumer must know where the latest vintage disagrees. |
| B | Beyer, Jones, Petoff & Murphy (eds.), *Site Reliability Engineering*, O'Reilly 2016, ch. 6 "Monitoring Distributed Systems" (Google, which sells cloud operations, wrote it) | **Argues against a flag nobody acts on:** a signal that does not reach the person who must act is noise. | It shapes the build. The reading is wired into a consumer's own line, not added as a second store nobody reads. |

No C source is used.

## Reconciliation

The code records the restatement, and no consumer reads it. The ruling (643 (1)) says the
restatement is the forward stage's monitoring, and Q1 holds the re-mark. The research (A) says a
figure read off the wrong vintage misleads. **Why they disagree:** an unbuilt intent. CL-480 built
the recorder ("that monitoring's missing eye") and never wired the eye to a reader.

**Simulation leg (planted run):** tests/test_cl1266_restated_flag.py

**Agreement:** the store (1308.HK RESTATED, recorded), the code (no reader outside the recorder) and
the research (a figure read off the wrong vintage misleads) agree on the gap. They disagree only on
the remedy's reach, re-marking against flagging, which is Q1's, and this build takes only the flag.

## The build, and what is left (2026-12-10)

`testing/holder_restatement.py` gains `restated_returns(consumed_rows, series_by_key)` and
`restated_line(rows, consumed, run_on)`. The first is the joinable reading: one row per restated
consumed return, keyed (series, date), over EVERY consumed series (not only registered holder legs)
and EVERY differing return (not the worst five). A series the caller could not read is UNREAD,
never clean. The second is a count line that says booked returns are unchanged. The test of
"restated" is `compare_consumed`'s own (returns at the prints' rounding), so a uniform
back-adjustment reproduces and is not flagged.

**What it does that the check does not require:** it covers series the holder monitor never reads,
and it keeps every row a consumer can join on, where the monitor caps at five per holder.

**Measured on the live stores (derived from data):** `research/R-CL1266-gate/measure_restated.py`
over `data/tester/consumed_bars.jsonl` (1,771 rows) and the live daily cache, 2026-12-10.
**68 of 1,771 consumed returns differ from the vendor's series today, in 15 series** (BTC-USD.CC 31,
AIQUY.US 6, SPY.US 6, CHFSGD.FOREX 5, CHFZAR.FOREX 5, CHRW.US 3, 1308.HK 2, TJX.US 2, ...); 0 series
unread. The output is in `research/R-CL1266-gate/measure_run.log`.

**Plants:** `tests/test_cl1266_restated_flag.py`. The 1308.HK shape is flagged RESTATED. The twin, a
uniform re-scale, is not. An unread series reads UNREAD, eight differing returns are all kept, and
the line counts. On HEAD the reader does not exist, so every node fails at import of the name.

**What is left, and why it is a question, not a build:** which consumer SHOWS the line. The two that
Hussain reads are the weekly trading headline (`reporting/trading_headline.py`, whose wording is ruled
under R-CL685-1, so a new line there is a change to a ruled message) and the Stage-1 score
(`health/milestone_score.py`, judge cluster B4's file, whose criteria are fingerprinted). Either is a
governance act. The reader is built and tested, and the choice of consumer goes to amos-assistant
with the recommendation: the activity message's own section, beside the holder line, which carries
no ruled wording.

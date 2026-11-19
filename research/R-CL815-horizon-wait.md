# R-CL815: the declared-horizon rule made to hold a cell (F131-INTRADAY-HORIZON#7, CL-815)

Session A4, worktree wt-A4, 2026-11-19. Researched and built at d1a92fb1.

## Route (R4)

**The claim, with its file and quote.** CL-815 (vault `05-build/open-items.md`): *"The ruled at-least-15-minutes
horizon is read only for reason text, so nothing makes a cell wait at that horizon."* The one reader:
`adaptive_apex/research/fill_convention.py:910`, inside `measured_latency_s`:
`state = (record.get("horizon_rule") or {}).get(venue, {})`, used only to word a `NO_LATENCY` reason.

1. **Our own data.** `data/live/execution_delay.json` (as of 2026-11-03): journal absent, 0 orders, both venues
   `WAITS_ON_EXECUTION`, every leg UNMEASURED.
2. **The owner's docstring.** `runtime/execution_delay.py` `horizon_rule_state` computes the ruled verdict
   (FAST under 300 s, SLOW at 900 s or more, R-F63-1..3 ratified in addendum 683).
3. **Provenance and scope.** Ledger addendum 665, dated note of 2026-10-09, ratified: *"keep 60 minutes provisionally,
   applied only at bar sizes of an hour or less and only once the measured bar-close-to-fill delay is under about 5
   minutes; at 15 minutes or more such a cell waits on faster execution"*. The earlier note in the same sitting:
   a cell *"declaring a sub-hour horizon, is WAITING ON FINER DATA and never passes on bars"*.
4. **Consumers.** A grep for `horizon_rule` over `adaptive_apex/`, `scripts/`, `tools/` finds the writer, the one
   reason-text reader above, `scripts/measure_execution_delay.py` (prints it) and `research/regime_proposals.py:1338`
   (an unrelated `horizon_rule_cleared`). No verdict reads it. Addendum 674 said so at birth: *"Nothing on the money
   path reads it yet, by design: wiring a reading into a verdict is its own act."* `R-F63-execution-delay.md`:
   *"No consumer of the horizon rule exists yet."*
6. **The ledger.** The later F131 rulings do NOT replace addendum 665's wait. R-CL517-2 (addendum 1057) prices an
   UNMEASURED sub-day decision at a declared bound and holds it at T2 until the delay is MEASURED
   (`fill_convention.delay_wait_reason`, T2 condition (f), wired in `scripts/t2_live_run.py`). R-CL521-2 and -3
   (1064, 1065) decide only the PRICE. None speaks to a delay measured at 15 minutes or more.

**Answered at step 4: the claim SURVIVES.** The verdict exists and nothing acts on it.

## Differential

* **G-a (taken): the verdict reaches no gate.** Once a venue's delay is MEASURED, (f) lifts whatever the value, so
  a 15m or 1h cell on a venue measured SLOW goes to T2 though addendum 665 says it waits. Separating evidence:
  (f)'s own test, `delay_wait_reason`, returns None as soon as `measured_latency_s` has a value; the plant
  `test_plant_measured_slow_venue_holds_a_15m_cell_at_t2` asserts exactly that precondition.
* **G-b: no gap, R-CL517-2 is the wait.** Refuted by the same evidence: (f) and 665 differ on a measured SLOW venue.
  They agree only while the delay is UNMEASURED, today's state.
* **G-c: a cell has no declared horizon, so the FAST branch cannot be read.** True and part of the gap: no judged
  row declares a horizon in minutes. Resolved below as R-CL815-1.

## Gap (R3)

**Missing:** any gate that reads `horizon_rule_state`'s verdict. **What the system does today in its absence:** a
sub-hour cell waits at T2 only on R-CL517-2's MEASURED-or-not test. A SLOW measured venue releases it, and a FAST
venue never holds it for finer data. **Today no verdict differs.** Both venues are UNMEASURED, and of 1,146 judged
15m and 1h rows in `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl`, none passed (measured 2026-11-19 on
the live stores). The gap is latent. It opens the first day a venue is measured, and IBKR US names cannot be
faster than 900 s while their quotes are delayed 15 minutes (`R-CL521-live-loop-cadence.md` B3).

## Classification

Engineering. The rule and its numbers (60 min, 300 s, 900 s) are ruled (addendum 665, 683). The wiring adds no new
number and touches no money, venue order, universe, compliance, amendment or append-only file. **One self-resolved
reading, PROVISIONAL, R-CL815-1:** a cell's declared horizon is its BAR. That is the only horizon a judged row
declares, so a bar under 60 minutes is a sub-hour horizon (WAITING ON FINER DATA once FAST). Rejected:
(i) the row's recorded holding period (`performance.*.avg_holding_bars`). CL-49's disposition rules that a stored
metric made a gate is a ruling, so this would re-open it. (ii) A per-family declared horizon, which would be a new
a-priori number per family. Bearing today: none. No venue is FAST, and the FAST branch cannot hold anything before
one is.

## Pre-mortem

Assume this failed in a month. (1) **The record went stale:** `measure_execution_delay.py` is scheduled by no loop
(grep: no caller outside the gate report list), and the stored record is dated 2026-11-03. A stale WAITS holds,
which is the safe direction. A stale FAST would release on old evidence, but `measured_latency_s` already trusts the
same record, so this adds no new exposure. Carried as a stated limit. (2) **Few orders:** with 10 orders, a truly
30-minute venue reads BETWEEN (not proven slow) 58% of draws and is judged at its delay, not held (MC table,
E_hourly n=10: 0.4167 held). That is R-F63-1's ratified reading, *"15 minutes or more" = the 95% lower bound on the
median*, applied as owned. The price it is judged at is the conservative p90 upper bound. Not changed here.
(3) **A row with no interval** is daily, the estate's reading (`get("interval") or "1d"`, 18 readers). The six
August passes without one are daily AMD rules.

## Research, graded

Re-read, not re-fetched; each is graded in the note named.

| Source | Grade | Finding used |
|---|---|---|
| Wilks 1941, order-statistic tolerance bounds (`R-F63-execution-delay.md`) | A | the FAST/SLOW claims are distribution-free bounds, so (g) inherits a sized error rate |
| Lo, MacKinlay & Zhang 2002 (`R-F63`) | A | unfilled orders are evidence, so an unmeasured leg is not fast. (g) waits on no record and on an unknown word |
| Baron, Brogaard, Hagströmer & Kirilenko 2019, JFQA (`R-F131-bar-scheduler.md`) | A | relative latency explains performance on short-lived information. A slow venue's sub-hour edge is not capturable |
| Frazzini, Israel & Moskowitz (`R-F63`), **arguing the other way** | B (AQR, sells implementation) | the delay's price move averages to zero, so duration would not matter. Kept open, as R-F63 kept it, and measured as `drift_bps` |

## Reconciliation

The code (the verdict computed, read only for words), the vault (CR-DATA-GATE's Status: *"the declared-horizon rule
(60 minutes, conditional on the measured delay, F63) ... ruled and NOT built"*) and the research agree. The
disagreement is a dated one: addendum 674 deferred the wiring as "its own act", and no row carried it until CL-771
gave it CL-815. **Cause: an unbuilt intent**, not a stale document.

## Own measurement

Measured on the live stores, 2026-11-19: `execution_delay.json` 0 orders, both venues WAITS_ON_EXECUTION;
1,146 judged 15m/1h rows, 0 passes, 40 recent ones priced `close_plus_bound`. Before and after this build, the set
held at T2 is the same today: nothing sub-hour reaches T2.

## Simulation

`scripts/mc_cl815_horizon_wait.py`. Its R24 literal was written before any run, and one 60-rep smoke preceded the
recorded runs. Worlds are `mc_f63_execution_delay.py`'s (one owner), both legs go through `execution_delay.summarise`
and `horizon_rule_state`, and 300 reps run per (world, n). **GREEN** on fixed seeds 20261119 and 20261120 and on the
fresh seed of the run day: I1 0 disagreements with addendum 665's table, written from the words; I2 a SLOW world's
15m and 1h cells held at 100% from n = 60; I3 4h and 1d never held; I4 a FAST world's 15m held at 100% and its 1h
released at 100% from n = 60. **Plants RED:** `--plant-ignore` (the shipped state) and `--plant-lift-on-measure`
(R-CL517-2's wording) fail I1, I2 and I4; `--plant-fast-ignored` fails I1 and I4. Artifact
`artifacts/mc_cl815_horizon_wait.json`.

**Scenarios the research covered that the MC does not:** the delay's price (`drift_bps`). That is the counter-
source's question, and it decides nothing here.

## Break-test

* Reused holdout, hindsight labels, small N per cell, uncounted trials: none. Nothing is fitted or selected; (g)
  only holds.
* Cost differences: none; the price is unchanged.
* A settled ruling it re-opens: none. R-CL517-2's (f) is kept as built, and (g) is a separate condition, so a
  reader sees which rule held. The holding-period reading was rejected for re-opening CL-49.
* An existing module it duplicates: none. It reads `horizon_rule_state`'s verdict and recomputes nothing. The
  runner's pass-row lookup was factored into one helper for (f) and (g) rather than copied.

## Build

`fill_convention.horizon_wait_reason` and `interval_seconds`; `promotion_judge.t2_promotion_gate` condition
(g) `g_declared_horizon_rule` (default None, so every existing caller is unchanged); `scripts/t2_live_run.py`
`_horizon_wait_reason`, passed at the one production gate call. **What it does that the check does not require:**
it fails closed on a missing record, a missing venue state, an unknown verdict word and an unreadable interval;
it carries the FAST branch (finer data), which no check on the row asks for; and it keeps (f) and (g) apart, so a
measured-slow hold is never misread as R-CL517-2's.

**Agreement:** the three legs agree on the mechanism, and the measurement says it moves nothing today. The A
sources and the MC agree that the verdict's error rate is the owner's sized bound. They disagree only where the
counter-source (Frazzini et al.) holds the delay's duration immaterial, and that stays open as R-F63 left it.
Stated limits: the record is not refreshed by any loop (pre-mortem 1); fewer than 29 orders cannot prove a venue
slow (pre-mortem 2); R-CL815-1 is provisional.

*Dated addition, 2026-11-19 (A4; R-24 (c) as read by `tools/r24_conformance.py` since CL-863, 21097e96):* the graded table above puts the grade in its second column, which the leg reader does not see. Below are the same sources with the grade first. No grade or finding is changed.

| Grade | Source | Finding used |
|---|---|---|
| A | Wilks 1941, order-statistic tolerance bounds | the FAST/SLOW claims are distribution-free bounds; (g) inherits their sized error rate |
| A | Lo, MacKinlay & Zhang 2002 | unfilled orders are evidence, so an unmeasured leg is not fast |
| A | Baron, Brogaard, Hagströmer & Kirilenko 2019, JFQA | relative latency explains performance on short-lived information |
| B | Frazzini, Israel & Moskowitz (AQR, sells implementation), arguing the other way | the delay's price averages to zero; kept open |

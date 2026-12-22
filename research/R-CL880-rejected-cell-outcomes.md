# R-CL880 — a rejected creation cell is never followed forward (F230-REJECTED-CELL-OUTCOMES)

Session A9, worktree wt-A9, begun 2026-11-20. Row CL-880 (K-class as the door wrote it, [HEALTH]),
handed from batch B-8 (Hussain, 2026-11-20: "b-8 is approved"). FIX_DRILL steps 2 to 10 are in this
commit. Nothing is built. Steps 11 to 15 follow in later commits, each before the code it governs.

**Simulation leg:** scripts/mc_cl880_forward_label.py (a gate with an R24 literal; pre-registered in
this note before the script exists, and not yet written at this commit).

**Agreement:** (provisional, steps 2 to 10; restated at step 15) code, vault and research AGREE that a
verdict is not scored before maturity and that no rejected cell is followed forward today; they DISAGREE
on H45's docstring, which assumes a matured per-case truth label the forward depth cannot give (section
"Own measurement").

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/gate_measurement.py`, the caller's own
comment: *"LIVE cells carry no truth at all: no rejected creation cell is followed forward to a matured
outcome (0 ALLOC- batches, 0 paper_replay rows). That absence is a fault of its own, logged from this
build"*. And its docstring promises the opposite source: *"false-negative measurement uses passed-over
counterfactuals of the same kind the allocator already writes (M-R7's paper-counterfactual pattern)"*.

1. **Our own cached data.** Live stores, read 2026-11-20 (read-only):
   `data/loop_state/bg_failures.jsonl` 6,868 rows, `bg_passes.jsonl` 57 rows. Every row carries
   `g1_doors` (per-door state). No row carries a field describing a bar after its own `data.consumed.last`.
   `data/trials/pit_replays.jsonl` now EXISTS (61 rows; the row's evidence of 2026-11-19 said it did
   not): each is `replay_judged`'s one look, and its `window_end` equals the judged row's last consumed
   bar. It is the judge's own holdout re-walked by the paper engine, not a forward outcome.
2. **The failing thing's own docstring.** Quoted above: it names a counterfactual source and says it
   re-implements none. `pit_replay.replay_judged`: *"RECORDS ONLY: nothing in the block is read by a
   verdict, and `forward_evidence` is always False (R-L02-2)"*, over *"exactly the holdout it just read"*.
3. **Provenance and scope.** H45 is RATIFIED (addendum 222). Its scope names two truth sources, planted
   worlds and matured passed-over counterfactuals. F193 / CL-748 wired the first and declared the second
   absent. The declared gap explains the ABSENCE of a live measurement and places no bound on its value
   (R4 clause (c)): the plants' `FN` says nothing about the doors on real series.
4. **Who consumes the value.** `scripts/run_health_checker.py` step 6zl writes H45's receipts nightly;
   `gate_measurement.recommend` refuses without a measured rate. Nothing else reads it. No threshold is
   reachable from it (*"There is deliberately no code path from a measurement to a threshold"*).
5. **The store that records what happened.** `data/tester/telemetry.jsonl`: 0 `ALLOC-` batches (F18's
   own measurement, and CL-880's). `testing/allocator_counterfactual.py`: *"There are ZERO ``ALLOC-``
   batches"*. The allocator's counterfactual is about slots among PASSED strategies; it never held a
   rejected creation cell.
6. **The ledger.** R-CL683-1 (ruled) names creation as the trading constraint. CL-140 (a)/(b), addenda
   642 and 643: a FAILED cell's first read is the verdict of record, and it is re-judged only after a
   MinTRL-sized block of new bars; measured there, RETRY_ALLOWED 0. So the judge itself never looks at a
   rejected cell again in practice. No disposition closes CL-880.
7. External research: section "Research (graded)".

**The step that answered:** none. Steps 1 to 6 return nothing that follows a rejected cell forward, so
the defect claim SURVIVES (clause (b)). Step 2 adds a contradiction between two owners, which is itself
a finding (clause (a)): H45's docstring says the counterfactual source exists and is consumed; the
allocator's own module says it has never written one, and it could not hold a creation cell if it had.

## Check what exists (S3, S4)

`tools/capability_inventory.py --check`, 2026-11-20: `counterfactual` 33 modules, `matured` 13,
`passed_over`, `paper_replay`, `rejected cell`, `forward outcome`: *"No module matches"*. Read:

- `health/gate_measurement.py`: the consumer. `GateObservation` already carries
  `source: "counterfactual:<ledger>"`. Nothing produces one.
- `research/pit_replay.py`: `replay_window` is the SHIPPED paper engine over a window, with the
  one-look ledger and the store-path refusal; `judged_positions` walks the judged object. Reusable whole.
- `testing/averaged_position.py` `derived_params`: re-derives the judged candidate from a judged row
  (the intake's own function). Reusable whole.
- `health/tester_scoring.py`: M-R1 maturity (*"max(triple-penance horizon, family MinTRL forward
  count) — NEVER early"*), M-R2/M-R3 floors, and M-R7's `SlotDecision` (chosen against the best
  passed-over, on paper return). The PATTERN the docstring means; it scores allocator slots.
- `research/holdout_discipline.py`: the re-read rules above.
- `health/opportunity_replay.py`: per asset and ruled move, no candidate, no door.
- `scripts/replay_judged_row.py`, `research/judged_replay.py`: re-run the SAME judge on recorded inputs.
  Reproduction, not independent truth.
- `research/forward_expectation.py` (EB_HC): what a PASS should earn forward. Passes only.

Newest-mtime Glob of the live `data/` for an outcome store: none besides the replay ledger above.

## Differential

- **G-a: no outcome source.** Nothing computes what a rejected cell earned after its judgement. Evidence
  for: Route steps 1 and 5. If this were the whole gap, a follow-forward writer feeding
  `GateObservation` would close it.
- **G-b: the outcome cannot MATURE into a per-cell truth.** Even computed, a rejected cell's forward
  record is too short to say whether the cell *should have passed*. Evidence for: 6,810 of 6,868
  rejections are dated 2026-08 or later, so a cell has at most about 80 daily bars behind it; the
  estate's own maturity rule (M-R1) and edge definition (§43 G6-2, a lower 95% bound on net Sharpe) need
  far more. Evidence that would separate it from G-a: the forward depth and the per-cell noise, measured
  (section "Own measurement").
- **G-c: H45's shape is wrong for live truth.** `GateObservation.truth_positive` is one boolean per
  case. If per-cell truth is unrecoverable, the live false-rejection rate exists only as an AGGREGATE
  (a pooled forward return per door, or an estimated share), and a boolean per cell would manufacture a
  rate out of noise. Evidence that separates it from G-b: whether a per-cell label built from the forward
  record reads a high "false-rejection rate" on cells that are null by construction (the simulation leg).

Premature closure would be G-a: build a writer, feed booleans, and publish a number.

## Gap (R3)

**Missing:** (1) a record of what each judged cell, rejected or passed, earned on the bars AFTER its
verdict of record, through the shipped paper engine, with the candidate frozen at judgement; (2) a
reading of that record per door that is honest at the depth the record has; (3) H45's live half reading
it, or saying UNMEASURED with what is accruing.

**What the system does today in its absence:** H45 writes ten receipts a night from synthetic plants and
states in each that it is not the live rate. A door that refuses real edge on real series is invisible:
the only evidence about it is a simulation of two trend families. The creation stage is the ruled
constraint (R-CL683-1) and 6,850 of the 6,868 rows in the failures store read FAILED at G1.

## Classification (step 6)

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an
append-only rewrite, not an external send. **A new number in a decision path: none.** The path is a
health measurement with, by H45's ratified design, no code path to a threshold; a recommendation is a
fix-class-G finding for governance. The build reuses ruled figures (MEASUREMENT_FLOOR 20, M-R1, the 95%
level of §43 G6-2). Any figure it cannot take from a ruling is PROVISIONAL under addendum 718 and goes
to amos-assistant with its break-test. **Not parked.** One hazard is classified here and carried to the
break-test: a forward record of rejected cells is a second look at bars a later judgement may read as
holdout (reused holdout), so it must stay record-only and fenced from every verdict.

## Pre-mortem

Assume this failed in a month. Why?

1. **A reader took a noisy per-cell label for truth.** "44% of rejected cells had a positive forward
   Sharpe, so the doors falsely reject 44%." Answer: no per-cell boolean is published below maturity;
   the simulation must show what a null world reads.
2. **The forward record leaked into creation.** Someone tuned a door on it; it is now a reused holdout
   (Dwork et al. 2015). Answer: record-only, `decides: False`, write-fenced like the replay; the census
   of readers pinned by a test.
3. **Pooled significance from dependence.** Thousands of cells on the same dates read as thousands of
   independent draws. Answer: the date is the resampling unit.
4. **Survivorship in the follow.** Cells whose instrument left the cache drop out silently. Answer:
   excluded AND counted, per M-R1's own wording.
5. **The candidate followed is not the candidate judged.** Rows before the inputs manifest carry no
   candidate. Answer: the record says how each candidate was derived; reconstructed ones are counted
   apart.
6. **It never matures and nobody notices.** Answer: the receipt states the depth and the date at which
   the first cell matures.
7. **The cost charged forward differs from the cost judged.** Answer: the row's own charge, recorded.

## Research (graded)

Scale: addendum 411. Read by a research leg this session; depth is stated per row because PDFs were
unreadable in that run. PRIMARY = body read; ABSTRACT = abstract only; SECONDARY = a third party's account.

| Grade | Source | Depth | Finding, with its scope | Way |
|---|---|---|---|---|
| A | Lakkaraju, Kleinberg, Leskovec, Ludwig, Mullainathan 2017, *The Selective Labels Problem*, KDD | ABSTRACT | *"the instances for which outcomes are observed do not represent a random sample of the population"*; built for rejects that are NEVER seen | for following rejects: the missing label is the whole problem |
| A | Kleinberg et al. 2018, *Human Decisions and Machine Predictions*, QJE 133(1) | ABSTRACT | outcomes seen only for the released; a clean binary label, unlike a short Sharpe | for |
| A | Hand and Henley 1993, *Can reject inference ever work?*, IMA J. Math. Appl. Bus. Ind. 5(1) | ABSTRACT | *"the distribution of the rejected applicants cannot assist reject inference unless additional assumptions are made"* | against INFERRING rejects; only observed outcomes help |
| B | Kozodoi et al. 2024, arXiv:2407.13009 (preprint; the authors' employers and what they sell were not sourced) | PRIMARY | a randomly approved sample *"includes applications the lender would normally reject"* and is the unbiased reference | for |
| A | Storey 2002, JRSS-B 64(3) | PRIMARY | pi0(lambda) = #{p > lambda} / ((1 - lambda) m); *"a conservative estimate"*; scope *"independent p-values"* | for an aggregate rate; scope excludes heavy dependence |
| A | Barras, Scaillet, Wermers 2010, J. Finance 65(1) | ABSTRACT | proportions of skilled, zero-alpha and unskilled funds without per-fund labels | for an aggregate |
| A | Andrikogiannopoulou and Papakonstantinou 2019, J. Finance 74(5) | ABSTRACT + intro | *"65% of funds with economically large alphas of ±2% are misclassified as zero alpha"*; *"the number of funds itself does not"* help; observations per fund do | **against**: at low power the aggregate reads non-nulls as nulls |
| B | Barras, Scaillet, Wermers 2019 reply, SFI RP 19-61 (authors defend their own estimator; sell nothing) | ABSTRACT | misclassification 32% under other parameters; improves with LONGER samples | concedes the mechanism |
| A | Harvey and Liu 2020, *False (and Missed) Discoveries in Financial Economics*, J. Finance 75(5) | PRIMARY (preprint) | the miss rate needs a prior p0, *"inherently subjective"*: 86.9% at p0 = 2%, 33.6% at best at p0 = 5%; resampling dates jointly *"allows us to capture cross-sectional dependence nonparametrically"* | **against** a measured type II rate; for date-level resampling |
| A | Efron 2010, JASA 105(491) | ABSTRACT | accuracy of pooled summaries under correlation is set by the root-mean-square pairwise correlation, not by N | qualifies every pooled figure |
| A | Rogan and Gladen 1978, Am. J. Epidemiol. 107(1) | ABSTRACT | the raw positive rate *"is shown to be a bad estimate"* of prevalence; correct by the test's error rates | for correcting an aggregate |
| A | Izbicki, Diniz, Bastos 2020, Clinics 75:e2449 | PRIMARY | the correction *"often yields negative estimates"* and assumes the test's error rates are known | **against** at low prevalence |
| A | Lo 2002, *The Statistics of Sharpe Ratios*, FAJ 58(4) | ABSTRACT | Sharpe is noisy; naive annualisation is wrong under serial correlation | against a per-cell label |
| A | Bailey and Lopez de Prado 2012, J. Risk 15(2) (PSR, MinTRL; already wired here) | ABSTRACT | the track length needed for confidence that a Sharpe exceeds a threshold | against a per-cell label on a short window |
| B | Wiecki, Campbell, Lent, Stauth 2016, SSRN 2745220 (Quantopian; sold the platform the strategies were built on) | SECONDARY | 888 strategies, six months out of sample: backtest Sharpe predicts it with R2 < 0.025 | against reading a per-cell forward figure |
| A | Petersen 2009, RFS 22(1) | ABSTRACT | pooled rows on shared dates are not independent; OLS errors biased | for clustering by date |
| A | Dwork et al. 2015, arXiv:1506.02629 (Science 2015) | PRIMARY | *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself"*: 63% reported where truth is 50% | **against**, if anything is chosen on the forward record |
| E | no source tests these estimators at 60 to 250 daily bars, thousands of rules on shared instruments, a null share near 99% | searched, none found | every figure above is from another regime | pre-register our own |

Not read in primary text, and so not leaned on: McLean and Pontiff 2016; Fama and MacBeth 1973; Crook
and Banasik 2004; Banasik and Crook 2007; Suhonen, Lennkh, Perez 2017 (second-hand figures only).

**Where the sources disagree, and what separates them.** Storey and BSW say an aggregate non-null share
is estimable without labels; A&P say the same estimator calls two thirds of real alphas null. The
separating condition is power per item (observations per item), which more items does not buy. The
direction matters here: these estimators UNDER-count good rules among the rejected, so a door would look
better than it is. Harvey and Liu say the miss rate is conditional on an assumed prior, never measured.
The selective-labels literature treats an observed reject outcome as the cure; Dwork shows it is a leak
the moment anything is chosen on it. Lo and Bailey-Lopez de Prado bound what one short record can say.

## Reconciliation

- **Code (what runs):** H45 measures the plants; the judge writes a same-window paper replay marked not
  forward evidence; nothing reads a bar after a rejected cell's judgement.
- **Vault and ledger (what was ruled):** H45 ratified with two truth sources (addendum 222); M-R1 says a
  verdict is scored only at maturity, never early; CL-140 says a failed cell's later bars are a retry's
  holdout; R-L02-2 says a replay of the selection window is never forward evidence; §43 G6-2 defines
  edge as a lower 95% bound on realised net Sharpe over a pre-registered window.
- **Research (what is known):** follow the rejects where you can, since inference about unseen rejects
  is weak; but one short record cannot label one item, an aggregate under-counts non-nulls at low power,
  dependence sets the accuracy of any pooled figure, and the record must never feed a choice.

**Where they disagree, and why.** The H45 docstring says the counterfactual source exists: an **unbuilt
intent** (the allocator pattern was named, never extended to creation, and the allocator itself has
written none). The docstring's per-case boolean assumes a matured outcome is a truth label: an
**assumption the literature does not support** at this depth (A&P 2019; Lo 2002). M-R1 and the
literature AGREE: do not score early. The reconciled picture: build the outcome record now, since it can
only accrue from the day it starts, and let the reading be whatever is honest at the depth it has.

## Own measurement (step 10)

Measured on this tree's code against the LIVE stores, read-only, 2026-11-20 (derived from data:
`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`, and `data/cache/*_daily.csv` read as files,
never fetched). Script `research/measure_cl880_forward_outcomes.py`; record
`artifacts/cl880_forward_outcomes/run1.json`. Daily cells only, each on its verdict of record (the
first judged row, CL-140 (a)); the candidate re-derived by `averaged_position.derived_params` and walked
by `pit_replay.judged_positions`; forward = bars strictly after the row's last consumed bar, decided at
the prior close, charged the row's own cost per side. A simple log-return convention, NOT the shipped
paper engine: enough to size the depth and the noise, not to stand as a figure of record.

- **Population.** 6,925 judged rows; 4,033 daily; **3,353 daily cells** (3,305 rejected, 48 passed); 0
  skipped. 2,463 of the 3,353 rows carry no `judged_object`, so their candidate is DERIVED, not recorded.
- **Depth.** Forward bars per cell: median **42**, p75 57, p90 68, max **81**. 2,216 cells have at least
  20; 584 at least 60; **0 have 126**. 3,343 of 3,353 cells were judged on or after 2026-08-01.
- **What one cell can say.** At the median depth the annualised standard error of one cell's Sharpe is
  about sqrt(252/42) = **2.45** (iid; Lo 2002 says it is worse under serial correlation).
- **The null check, which is the finding.** Of the 1,877 rejected cells with at least 20 forward bars and
  some variance, **29** have a forward lower 95% bound above zero. A world where every rejected cell is
  null gives about 47 (2.5% one-sided). **965 of 1,877 (51%)** have a positive point Sharpe, again what
  a null gives. So per-cell forward labels today are indistinguishable from coin flips: a per-cell
  boolean would read "about half of all rejections were false" out of pure noise (G-b, and G-c's hazard).
- **Pooled, clustered by date** (mean over dates of the cross-sectional mean, t over 77 to 82 dates):
  `final` REJECTED +4.05 bps a bar (t 0.80), PASSED -1.75 (t -0.16). Every door, both sides, |t| < 1.2.
  No door is separated from its complement at this depth.
- **A defect in this reading, stated:** `sample_sufficiency:PASSED` reads +230 bps a bar (t 1.02). The
  passing side of that door is a handful of cells, so a date's mean is one cell, and one bad bar moves
  it. A per-date mean with no minimum count per date is the wrong estimator for a thin side; the build
  must weight by cell or floor the count per date, and the simulation must carry a thin side.
- **Passed cells** have a median of 15 forward bars (most passes are recent).

**What this settles for the differential.** G-a is real (nothing computed this before today). G-b is
measured: no cell is anywhere near maturity, and per-cell truth is noise. G-c follows: H45's per-case
boolean cannot be fed honestly from live cells now, and will not be for a long time. What CAN be built is
the record itself, which only accrues from the day it starts, and a pooled per-door reading that states
its depth and says UNMEASURED until a pre-registered floor is met.

## Pre-registration (step 13)

Written and committed ALONE before the gate existed: `artifacts/cl880_forward_label/preregistration.md`,
commit 5120f964. It is not restated here; the gate `scripts/mc_cl880_forward_label.py` was committed
alone after it (9c8f23c6), and its scored run follows. Arms P (per-cell label, the plant), D (pooled
per door by date with H45's floor, the candidate), Du (thin-side plant), P0 and M (reported).

## Break-test before adopting (step 14), the candidate D and the forward record behind it

- **Reused holdout.** The forward bars of a FAILED cell are the bars a CL-140 (b) retry would read as
  its rolled-forward holdout. A record of them is safe only if nothing chosen on it reaches a verdict or
  a door. HOLDS only with the record write-fenced and `decides: False`, its readers pinned by a census
  test, and H45's no-path-to-a-threshold rule kept. Measured: RETRY_ALLOWED 0 on the record (CL-140's
  own replay), so no retry reads these bars today.
- **Hindsight labels.** P is exactly this: a label read off the outcome window and called truth. The
  gate's C1 tests it. D labels nothing per cell.
- **Small N per cell.** Measured: median 42 bars, max 81. Kills P and M today. D pools cells by date and
  refuses below 20 a side and 20 dates.
- **Uncounted trials.** The record adds no trial: a forward walk of an already-judged frozen candidate
  is not a new selection. It must never be registered as a trial or re-judge anything, or it becomes one.
- **Cost differences.** The forward walk charges the row's own `cost.round_trip_bps`, the same charge the
  judge used; the shipped paper engine's fill convention differs from the judge's (pit_replay's own
  docstring: +0.015 to +0.237 convention gap). The build uses the shipped engine and records which.
- **A settled ruling it re-opens.** R-L02-2 (a replay of the selection window is never forward evidence):
  not re-opened, these are bars AFTER the window, and the record is not sizing evidence. CL-140 (a)/(b):
  not re-opened, nothing here grants or takes a pass. H45 (addendum 222): its live half is FILLED, its
  "no code path to a threshold" kept. M-R1 (never score early): kept, P is not published below maturity.
- **An existing module it duplicates.** `pit_replay.replay_window` is the engine and is reused, not
  copied; `averaged_position.derived_params` re-derives the candidate; `gate_measurement` is the reader.
  The new part is only the forward window and the pooled reading.

## Simulation (step 13), as run

`py -3.14 -W ignore scripts/mc_cl880_forward_label.py --run-on 2026-11-20`, gate at 9c8f23c6, seeds 7,
11, 880 and 739940 (the run day), 200 worlds per cell per seed. Record
`artifacts/mc_cl880_forward_label/run_2026-11-20.json`. **Verdict: NOT GREEN** (exit 1).

| Criterion | Result, every seed | Holds |
|---|---|---|
| C1 plant: P measures an FN rate on > 50% of null worlds | 163 to 176 of 200 per f; median FN 0.969 to 0.973 | RED, as required |
| C2 twin: D claims "refuses better" on <= 8% of null worlds | 2.0% to 3.7% pooled over f (4/6/6, 6/10/6, 11/7/4, 6/5/3 of 200) | yes |
| C3 plant: Du flags a thin side on > 10% | 16, 14, 6, 5 of 200 (3% to 8%) | **NO: the plant did not fire** |
| C4 twin: D UNMEASURED on the thin side >= 95% | 200 of 200 | yes |
| C5 reported: D "refuses better" at pi 0.05, f 0.9 | 0 to 3 of 200 at every depth | reported |
| M UNMEASURED at pi 0.05, f 0.9 | 200 / 12-18 / 5-11 of 200 at TODAY / +252 / +504 | reported |

**What it shows.**
1. **The per-cell label manufactures a false-rejection rate of about 0.97 where none exists.** In the
   null world (no edge anywhere, so no false negative to find), P feeds the shipped `measure_gate` and
   gets a measured FN near the door's own refusal rate (0.97) in 85% of worlds. The rate it reports is
   the refusal rate, not a property of the door. P must never feed H45 below maturity (C1).
2. **D is honest in the null world** (2% to 4% false claims against the 5% level, C2), and refuses a thin
   side outright (C4), which is H45's existing floor applied per side, not a new figure.
3. **The thin-side plant did not fire (C3), and that is the finding for the 976f85a5 reading:** one -40%
   bar on a 5-cell side moves Du's t by about 1 (one outlier among about 100 dates gives t near 1 by
   construction) and its point difference by about 8 bps, not 230. So the `sample_sufficiency:PASSED
   +230 bps a bar` in the store is NOT explained by one glitch bar, as section "Own measurement" guessed.
   That guess is withdrawn: *(struck in effect, 2026-11-20, by this run)* the cause of the +230 is
   unexplained and is carried as an open question for the build's census of the passed side.
4. **C5 was pre-registered in the wrong direction, said so.** In these worlds the door with f = 0.9 still
   refuses NULL cells more often (0.97) than EDGE cells, so the REFUSED side holds the smaller share of
   edge and the right claim is "refuses worse". Read from the same record, NOT pre-registered and so
   evidence only: D claims "refuses worse" at pi 0.05 on 94% to 99% of worlds with f = 0, 58% to 68% with
   f = 0.5, 6% to 10% with f = 0.9 at TODAY, 24% to 30% at +252 and 38% to 46% at +504. So D measures how
   well a door SEPARATES edge from null (f against r), at power that grows with depth; it never measures f
   alone, and at 97% base refusal a door with f near 0.97 is indistinguishable from refusing everything.

**Scenarios the research covers and the gate does not.** Prevalence below 1% (Storey and A&P's low-power
regime): not run. Serially correlated cell returns (Lo 2002): positions flip with persistence, returns do
not. Dependence beyond one common factor (Efron 2010's RMS correlation): one factor only. A door whose
refusals cluster on instruments: refusals are independent of instrument. Each is named for the next gate,
not run now.

## Triangulation (step 15)

**Agreement:** the three legs AGREE that a rejected cell's forward record cannot be a per-cell truth label
at the depth the stores have: the literature (Lo 2002; Bailey and Lopez de Prado 2012; A&P 2019), the
live measurement (29 of 1,877 against about 47 under the null; median 42 bars) and the simulation (P reads
FN 0.97 in a world with no false negatives) all say so. They AGREE that the record must start now, since
it only accrues forward, and must decide nothing (M-R1, Dwork et al. 2015, H45's no-path rule). They
DISAGREE in two places, and both are recorded rather than resolved: (i) H45's docstring assumes a matured
boolean truth per case, which neither the measurement nor the simulation supports, so the live half reads
a pooled per-door SEPARATION, not an FN rate; (ii) the gate is NOT GREEN by its own criterion, because the
thin-side plant did not fire, which withdraws this note's own explanation of the store's +230 bps reading
and leaves D's per-side floor resting on H45's ruled floor rather than on this gate.

**What the build may therefore claim, and no more:** a forward record of every judged cell, written
record-only; and H45's live half reading UNMEASURED below the floor and, above it, the pooled separation
with its t and depth, labelled as separation and never as a false-negative rate. Building a reading on
the strength of this gate's GREEN would be claiming a verdict it did not give; the build cites the NOT
GREEN and C1, C2 and C4 as what holds.

## Contract (step 11)

`fix_loop.py contract` REFUSED the row (*"not a live row in the queue (state absent); only the checker
opens rows"*), as `take` did, so the contract is written here and scored by hand at the close:
- **Goes quiet:** `H45.live` (SKIPPED "no forward record") gives way to one `H45.live.<gate>` receipt per
  G1 door, G1 and the final verdict once a forward record exists. By 2026-12-04.
- **Must NOT move:** every `H45.<gate>` plant receipt (`gate_measurement.measurement_receipts`) is
  unchanged; no verdict, door, trial count or threshold reads the new record; the creation loop is not
  touched.

## The build (step 17)

- `adaptive_apex/health/forward_separation.py`: `follow` walks one verdict of record forward through the
  SHIPPED `pit_replay.replay_window` with the intake's `derived_params`, on cached closes only, past the
  row's last consumed bar; `build_record` / `write_forward_record` write ONE dated record per run
  (`data/health/forward_follow/run_<as-of>.json`, `decides: False`); `separation` is arm D;
  `live_receipts` reads the newest record into H45's live half.
- `scripts/forward_follow_record.py`: writes the record (about 20 minutes over today's 3,353 cells).
- `scripts/run_health_checker.py` `main`, after H45's plant step: the live receipts, guarded.
- `tests/test_cl880_forward_separation.py`: plant (`test_plant_a_door_that_refuses_the_better_cells_
  reads_better_forward`) and twin (`test_twin_a_null_record_reads_no_separation`), plus the floor, the
  no-FN-rate wording, the verdict of record and the engine's one-bar fill delay. RED on HEAD
  (`ImportError: cannot import name 'forward_separation'`, run in a scratch copy of HEAD); 10 of 10 pass
  with the build.

**What it does that no check requires (R3):** it starts the forward record of every judged cell, which
only accrues from the day it starts, and makes each door's behaviour on real series readable at all;
no check asked for a record, only for a receipt.

**PROVISIONAL R-CL880-1 (self-resolved, addendum 718, to amos-assistant with its break-test):** H45's live
half reads a pooled per-door SEPARATION (refused minus passed, by date, floor 20 a side and 20 dates),
never a false-negative rate, and the record is written by a script that has no schedule yet. Basis: the
measurement (976f85a5), the gate (C1 RED, C2 and C4 hold; NOT GREEN on C3) and the break-test above.
**Not built here, named:** a schedule for `forward_follow_record.py` (a new standing task is Hussain's
to start; until it runs, H45's live half reads one SKIPPED receipt saying so); hourly and other
intraday cells (daily only); the open cause of the store's `sample_sufficiency:PASSED +230 bps a bar`.
*Dated note, 2026-12-22 (addendum 1833, Hussain: "can we make sure if you need access to literature you ask instead of reading abstracts"; FIX_DRILL 33009f51; session A9, hand F28):* every external source below was re-read against FULL TEXT, downloaded raw and extracted locally (pypdf / HTML strip), cited by URL and sha256 prefix. A source counts only on its full text. Now read in full, so their ABSTRACT/SECONDARY marks are lifted:
* Lakkaraju et al. KDD'17 (`ccc62a45799c`): the quote is FOUND p.1.
* Kleinberg et al. 2018, read as NBER w23180, a working paper that differs from the QJE article (`7246f61d266c`): supported in paraphrase, p.2.
* Barras, Scaillet & Wermers 2010, published JF version (`17a1354458bb`): supported p.1.
* Efron 2010 JASA, PMC2967047 (`ecf10f77d468`): RMS correlation governs accuracy, FOUND. **"Not by N" overstates it:** the variance is a binomial term over N plus a correlation penalty that does not shrink with N.
* Petersen 2009 RFS, published version on a third-party course page (`757bed3f4fae`): FOUND p.1.
* Bailey & Lopez de Prado 2012, SSRN working version (`7a756315dc64`): FOUND p.3.

**NOT USED until read in full.** No claim, option or recommendation rests on these:
* Andrikogiannopoulou & Papakonstantinou 2019 (the 65% figure) and the BSW 2019 reply (the 32%): open copies refused automated download; requested of Hussain.
* Wiecki et al. 2016: SSRN refused automated download; requested.
* Lo 2002 FAJ, Hand & Henley 1993 and Rogan & Gladen 1978: paywalled; requested.

This note is not READY (F230 stopped at step 15). Its step 3 must be re-read on these marks before any ask.

*Same day, grading per amos-assistant's step-2 answer:* Petersen 2009 is graded as a THIRD-PARTY copy of the complete published paper. Kleinberg is graded as NBER w23180, the working paper, and Bailey & Lopez de Prado as the SSRN working version; neither is graded as its published article. Each claim this note takes from them is the framing of the paper itself: outcomes are observed only for released defendants, and MinTRL tests "skill beyond a given threshold". No claim rests on a figure or wording that could differ in the published text.

*Dated note, 2026-12-22 (A9; full texts supplied by Hussain through amos-assistant, read locally, PDFs not committed):*
three of the NOT USED sources are now read in full, and their marks are lifted only for what each text says.
* **Andrikogiannopoulou & Papakonstantinou 2019**, J. Finance 74(5), King's Research Portal peer-reviewed version,
  `OneDrive\READING LIST FOR EDGE\A9\ReassessingFalseDiscoveries.pdf` (sha256 `0af35a930858`), 34 pages via pypdf.
  The row-152 quote is FOUND verbatim in the abstract: *"65% of funds with economically large alphas of ±2% are
  misclassified as zero-alpha"*; and in the body: *"while the number of observations per fund affects the
  estimator's accuracy, the number of funds itself does not, as it does not affect the signal-to-noise ratio."*
  The row's reading (**against**: at low power the aggregate reads non-nulls as nulls) STANDS on the full text.
* **The SSRN file is the Barras, Scaillet & Wermers reply**, not Wiecki: *"Reassessing False Discoveries in Mutual
  Fund Performance: Skill, Luck, or Lack of Power? A Reply"*, version of March 11, 2019,
  `...\A9\SSRN-id3439231.pdf` (sha256 `b0ca30dbffd4`), 40 pages. **Row 153's "32%" is NOT the reply's figure and
  is corrected here:** the reply reports misclassification *"a much lower 41% (38-44%)"* in the BSW sample and
  *"near 29% for all funds (27-32%), and merely 18% among large cap funds (17-20%)"* in the updated sample; 32% is
  only the upper end of one interval. Row 153's "improves with LONGER samples" overstates the text: the reply's
  table shows a minimum of 120 observations lowering the rate (its "Min. Obs. (120)" row), and argues that
  lower-alpha funds come *"with ... a longer return history"*. Its reading (concedes the mechanism, disputes the
  size) stands. Wiecki et al. 2016 stays NOT USED (not supplied).
* **Rogan & Gladen 1978**, Am. J. Epidemiol. 107(1):71-76, a scan with no text layer,
  `...\A9\107-1-71.pdf` (sha256 `d7d55b4b23e0`), read page by page from its images. Row 156's quote is FOUND
  in the abstract: *"frequency of positive tests is shown to be a bad estimate, and the necessary adjustments are
  given."* The adjustment (p. 73): p̂ = (t + β − 1)/(α + β − 1), *"unbiased if α and β are known. If they must also be
  estimated, then p̂ is again biased, but to a much smaller degree than t"*. The row's reading (correct an
  aggregate by the test's error rates) STANDS.

**Does anything move?** No option or recommendation of this note rested on these three (the NOT USED rule held),
and the full texts support each row's reading. One figure moves: row 153's 32% becomes 41% (BSW sample) / about 29%
(updated sample). The note is still not READY (F230 at step 15); its step 3 is re-read on these marks when F230
resumes. Lo 2002 and Hand & Henley 1993 stay NOT USED.

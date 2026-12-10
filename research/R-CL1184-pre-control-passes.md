# R-CL1184 — the fourteen creation passes judged before the weekly batch control

F176-MULTI-INSTRUMENT-LANE / CL-1184, session A3, worktree wt-A3, 2026-12-10. Handed by amos-assistant
(batch B-2026-12-10, Hussain "yes", 2026-12-10). Ruling ask R-CL1184-1, four steps, then a PROVISIONAL build
with its break-test (addendum 718; the claim route 0766b79b).


## 1. The question

The register row (vault `05-build/open-items.md`, CL-1184, ruling cell): *"YES — whether passes judged before
the weekly BHY control (2026-11-16) are closed retroactively under it, re-judged on a fresh untouched cohort, or
kept with a recorded exemption; and, if closed, which p a row that never recorded `door_p` enters with"*.

The judge (R10 group 4, `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 1 of 2).txt` line 22):
*"CL-1184 | STANDS NARROWED. The 14 pre-2026-11-16 timing passes never went through the ruled weekly BHY. On
replayed door_p (hypothesis-grade) none of the 12 non-void passes survives; the sole survivor, S-BG-7900, is
VOID. 11 are HOLDING_AT_T1."*

## 2. Route (R4)

The defect claim, with its file and quote: `adaptive_apex/research/batch_control.py` `close_due` builds its
open set from `unresolved_pending(pending, resolved)` only (*"Every week before `run_on`'s that holds an
unresolved pending row, closed"*), and its docstring says a final pass goes PENDING only *"since this build"*.
So a pass written to `bg_passes.jsonl` before 2026-11-16 is never in any week the closer closes.

1. Our own cached data: the live `data/loop_state/bg_passes.jsonl` (57 rows, last written 2026-10-29) holds
   **0** rows with `batch_control`, **0** with `door_p`, **0** with `judged_on`; `run_on` 2026-08-28 to
   2026-10-29. `bg_pending.jsonl` and `bg_batch_control.jsonl` are absent. Every pass on record predates the
   control. The step answers: the claim stands.
2. The docstring (`batch_control.py`): *"A row without `door_p` (a failure written before this build, or a door
   that could not be computed) enters m at p = 1 and is never a discovery."* It names failures, never PASSES
   written before the build: the module is silent on them (clause (b): silence is a surviving claim).
3. Provenance and its scope: ruling f5c169cc (addendum 1231) rules *"each weekly judged batch is controlled
   with BHY at q 0.05"*; it is dated 2026-11-16 and says nothing about batches judged before it.
4. Consumers: the T1 to T2 path never reads the creation pass again after admission. `testing/intake.py:243`
   and `:294-295` read `final_pass` once, at admission; `testing/promotion_judge.py:279-281`: *"Four
   conditions, every one measured-cost or parity — T-R11 forbids any returns-based criterion"*. The only things
   that stop a strategy reaching T2 are `config/void_evidence.yaml` (hand-written, each entry carrying its
   ruling) and the stage record's demote or retire (`forward_judge`). So refusing a pass in `bg_passes` alone
   would stop nothing.
5. The store of what happened: `data/tester/t2_status.json` (as_of 2026-12-10): of the 14, 11 HOLDING_AT_T1,
   S-BG-7900 and S-BG-7903 VOID (addendum 665), S-BG-10385 DEMOTED.
6. The ledger: no disposition of R-CL1184 exists (grep of `MILESTONE_LEDGER.md` for CL-1184 / R-CL1184 empty
   on 2026-12-10; the depth-judge compile lists it as "already asked: B13", never answered).

Answered at step 1 (the store), confirmed by 4 (consumers).

## 3. Differential

- **G1, the closer's reach:** the control only reads PENDING rows, so pre-control passes are out of its reach
  (locus `batch_control.close_due`).
- **G2, the record's silence:** nothing marks a pass as *uncontrolled*, so every reader (intake, T2, reports)
  reads it as a controlled pass (locus the pass row and `t2_status.json`).
- **G3, the consumer's blindness:** even a refusal recorded on the pass would not reach T2, because T2 reads
  only the void list and the stage record (locus `scripts/t2_live_run.py` `refuse_before_pooling`).

Evidence that separates them: G1 alone is not the gap — extending `close_due` to pass rows would write a
REFUSED block that, by step 4 of the route, no consumer acts on. G2 and G3 are both true and are one gap seen
from two ends: the decision has no carrier from the creation record to the promotion path.

## 4. Gap (R3)

**Missing:** a record of which paper-book strategies stand on a creation pass that no batch control ever
judged, the reading that control would have given, and a refusal on the promotion path that acts on it.
**Today, in its absence:** the 14 read as ordinary passes everywhere; 11 sit HOLDING_AT_T1 on cost and parity
conditions only, from where `t2_promotion_gate` (no returns criterion, T-R11) can carry them to
READY_AWAITING_LIVE_FLAG once their cost conditions fill.

## 5. Classification

Delegation interval: **a NEW decision in a decision path** (which strategies may be promoted) and **the
retroactive application of a ruling** — Hussain's ruling, so the row is ruling-held and built PROVISIONAL
under 0766b79b. The live act of removing a strategy from the forward book is a `config/void_evidence.yaml`
entry carrying his ruling, and stays his. No venue order, money, sizing, universe or Sharia surface is touched:
T2 already sends no order without the operator's `--live` (`t2_live_run.py:1662-1668`). A hold on T2 makes the
route narrower, never wider.

## 6. Pre-mortem — "this failed in a month: why?"

- The hold was keyed on a field (`batch_control` absent) that a later pass also lacks for an innocent reason
  (a door that could not be computed), so a controlled-era pass is held wrongly.
- The retroactive reading was computed on today's data vintage and a door_p that CL-1346 then changes, so the
  recorded verdict silently disagrees with the method in force.
- A strategy re-admitted under a fresh judgement keeps the old id and stays held for ever (no release path).
- The hold reached `t2_status` but not the reports a human reads, so the decision was invisible.

## 7. Step 1 — each option broken alone, on our stores

Every figure below is **derived from data**: the live stores named, read-only, 2026-12-10 (live tree
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, `data/` shared with release r20261207-0ba5bb7), plus A7's
replay (`audit/handbacks/door_drafts/depth/A7_R03/note_CL-1184.md`, session A7, R03 depth 4.1), carried by
section and re-read here, not re-derived.

**The fourteen** (`bg_passes.jsonl`; `t2_status.json`): S-BG-0238 breakout AMD.US 2026-08-30 SPA p 0.0061;
0239 ma_cross AMD.US 08-30 0.0091; 7669 stretch_reversion CHFSGD 09-09 0.0467; 7685 stretch_reversion CHFZAR
09-09 0.0009; 7900 stretch_reversion MXNZAR 09-09 0.0 (VOID); 7903 stoch_rsi MXNZAR 09-09 0.0003 (VOID); 8878
ma_cross ABBN.SW 09-01 0.0322; 10385 breakout 009150.KO 09-18 0.0459 (DEMOTED); 10696 divergence AIQUY 09-17
0.0002; 10924 macd ATEYY 09-17 0.0474; 11265 rsi_reversion CHRW 09-18 0.0009; 12567 ma_crossover DPLM.LSE 09-18
0.001; 14325 stoch_rsi MCK 09-22 0.0412; 15164 stretch_reversion PSO 09-24 0.0337.

**Their forward record since selection** (`t2_status.json` `why`, as_of 2026-12-10): the 11 held have 0 to 11
fills each (0238 n 4, 0239 8, 7669 5, 7685 4, 8878 2, 10696 0, 10924 5, 11265 2, 12567 1, 14325 5, 15164 2
fills in the per-fill dial), every one *"below the 30 floor (T-R3)"*. Two carry a forward edge estimate:
0238 *"measured 0.000973 (lower 95% bound -0.014522)"* on 31 informative of 64 steps; 14325 *"measured 0.005872
(lower 95% bound -0.000459)"* on 32 of 53.

### Option A — close retroactively, a row without door_p entering at p = 1 (the code's own rule)

- Measured (A7 item 3A, `close_due` on scratch copies, weeks W35-W40, m 16 / 1,663 / 780 / 1,106 / 1,147 /
  546): **0 promoted, all 14 REFUSED**, BHY threshold 0.0 in every week.
- **Break A1, zero power:** with every p = 1 the procedure cannot discover anything; a true edge at p 1e-12
  is refused like a null. It is not a test, it is a blanket refusal dressed as one.
- **Break A2, no carrier:** written to the pass store it moves nothing (route step 4): T2 never re-reads the
  pass. Alone, option A changes no strategy's state.
- **Break A3, the rule's scope:** the p = 1 rule is written for *failures* (route step 2); applying it to
  passes extends it.

### Option A' — close retroactively on a replayed door_p

- Measured (A7 items 2-4): replayed door_p at cost 2 x side for the 14: 0238 .0034, 0239 .037, 7669 .055, 7685
  .035, 7900 8.2e-12, 7903 6.3e-4, 8878 .023, 10385 .0050, 10696 .032, 10924 .061, 11265 .025, 12567 .040, 14325
  .0024, 15164 .040. Through the real closer: **1 of 14 promoted (S-BG-7900, already VOID)**, 13 REFUSED; the
  most favourable of six cost/label variants gives the same.
- **Break A'1, replay fidelity:** 7669 and 10924 replay above 0.05 although their door PASSED, so the replay is
  not the judgement's series or cost (today's vintage). Hypothesis-grade.
- **Break A'2, the failures' p are unknown:** no failure row in W35-W40 carries door_p. 9 of the 14 need a rank
  above m and are refused whatever those p were; 4 (0238, 7903, 10385, 14325) could survive only if 4 / 58 / 723
  / 239 failure rows in their weeks had p below their bar (A7 item 4). That is a quantity no store holds.
- **Break A'3, the p's method is moving:** CL-1346 (A2, F18) measured door_p over-rejecting on heavy tails and
  recommends E2, an aggregated door (`research/R-CL1346-1-door-p-tail.md` section 4). A verdict resting on
  door_p values would need recomputing when E2 lands.
- **Break A'4, the survivor is not evidence:** 7900 stands on MXNZAR daily with 91% zero returns and kurtosis
  220 (A7 item 5), VOID by addendum 665.

### Option B — re-judge on a fresh untouched cohort

Two readings of "fresh":
- **B-rejudge, through the existing re-judge list** (`batch_control.open_rejudges`, the QUARANTINE ruling
  389323d5's route: *"the cell is judged once afresh as an ordinary on-time row in the next live week"*).
  **Break B1, reused holdout:** the creation judge's holdout is a fraction of the whole series
  (`holdout.boundary_for_dated`, `int(total * (1 - fraction))`). The cells' series span years (MXNZAR's holdout
  began 2017-12-05, A7 item 5), and about 2.5-3.5 months have passed since each pass, so a re-judgement today
  reads a holdout that is mostly the one the pass already read. It is not untouched. (389323d5 accepted the
  re-judge for a late *week key*, a different defect: there the holdout had not been the selecting read.)
- **B-forward, on post-selection data only:** the forward paper record is the only data no selection touched.
  **Break B2, no power for years:** 0 to 11 fills per strategy in about three months, every one below the
  30-fill floor; the two forward edge bounds on record both include zero. **Break B3, a settled ruling:**
  T-R11 forbids a returns-based criterion at T2 (`promotion_judge.py:279-281`); a forward-returns confirmation
  as a T2 condition re-opens it. The forward returns test that exists decides retirement only
  (`forward_edge_check.py:101`, `ALPHA = 0.05`, anytime-valid).

### Option C — keep, with a recorded exemption

- **Break C1, the ruled control's own measurement:** an uncontrolled batch of 613 cells had 55-87% of its passes
  false on planted worlds (`batch_control.py` docstring; `research/R-CL697-sample-size-and-basket.md` section 9).
  On both readings above, 13 of 14 (A') or 14 of 14 (A) would be refused. An exemption keeps on the T2 route
  eleven strategies the ruled control would most likely have refused.
- **Break C2, nothing is hidden but nothing is controlled:** a recorded exemption is honest about the gap and
  closes none of it; the paper book stays the Stage 1 evidence base on passes with no multiplicity control.

### What step 1 finds across the options

No option is unbroken. The one robust fact: **on every reading (A, A', A' at its most favourable variant) none
of the 12 non-void passes survives**, and for 9 of them that holds whatever the unknown failure p's were. A
fresh cohort exists only in the forward record, and it has no power yet.

## 8. Step 2 — graded sources, full text, at each break

A research leg for session A3 read these on 2026-12-10. PDF text could not be extracted in that run (PNAS, Wiley
and SSRN returned 403; PMC asked for a captcha), so only the two replicability papers were read in full, through
arXiv HTML, each to its first 100,000 characters (174,862 and 121,931 in all). Everything else is NOT USED.

| Grade | Source | URL | Depth | Bears on |
|---|---|---|---|---|
| A | Bogomolov and Heller (2013), *JASA* 108(504), "Discovering findings that replicate from a primary study of high dimension to a follow-up study" | https://arxiv.org/html/1207.0187v3 | full text, first 100k of 174,862 characters | B-forward (validity of a follow-up test after selection); A (per-study control) |
| A | Heller, Bogomolov and Benjamini (2014), *PNAS* 111(46):16262, "Deciding whether follow-up studies have replicated findings in a preliminary large-scale omics study" | https://arxiv.org/html/1310.0606 | full text, first 100k of 121,931 characters | B-forward: argues the other way (a follow-up discovery is not a replication) |
| C | Benhamou, arXiv:1808.04233v3, section 3.3 eq. (18), restating Lo (2002); a preprint with no venue | https://arxiv.org/html/1808.04233v3 | primary, the formula only | B2: power of a short forward record |

Read at abstract or secondary depth only, NOT USED: Harvey, Liu and Zhu (2016), *RFS* 29(1):5-68,
https://ideas.repec.org/a/oup/rfinst/v29y2016i1p5-68..html (abstract); McLean and Pontiff (2016), *JF* 71(1):5-32,
https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary
(a secondary digest); Inoue and Kilian, *Econometric Reviews* 23(4),
https://ideas.repec.org/a/taf/emetrv/v23y2005i4p371-402.html (abstract). Not read at all: Benjamini and Yekutieli
(2005) FCR (a scan with no text layer), Harvey and Liu (2015) "Backtesting", Bailey, Borwein, Lopez de Prado and Zhu
(2014). No source found in full text speaks to applying an FDR control retroactively to selections already made.

**At B-forward's break (is a forward test after an uncontrolled selection valid?).** Bogomolov and Heller, section
2: *"Since the studies are independent, the p-values are independent across studies."* Their validity rests on
that, as the proof of Theorem 3.1 says: it *"follows from the fact that V_f is independent of the data from the
primary study"*. A selection by a fixed threshold is a valid rule (Definition 3.1, "all p-values below a fixed
threshold"), which is how the fourteen were selected (each door at its own 5%). So a forward-only test, controlled
across the selected set, is valid inference on our selection rule, IF the forward returns are independent of the
selection window. Scope: their independence is between two separate studies; ours is the same series continued, so
autocorrelation and regime persistence are not covered (untested here; grade E below).

**Arguing the other way.** Heller, Bogomolov and Benjamini, Introduction: *"replicability cannot be assessed in the
following common practice: features are screened in a primary study,"* ... *"and the discoveries are only based on
the results from the follow-up study."* ... *"These are follow-up study discoveries, not discoveries that replicated
from the primary study to the follow-up study."* So B-forward, even when it passes, says nothing about whether the
pass was right: it is a new, forward discovery, and the fourteen creation passes stay uncontrolled evidence
whatever the forward record later shows. Their Theorem 2.1: *"Stable selection rules include selecting the
hypotheses with p-values below a certain cut-off."*

**At A's break (control applied one study at a time).** Bogomolov and Heller, Remark 3.1: running BH in each study
separately *"on the family of no replicability null hypotheses"* gives an FDR that *"may be higher than the nominal
level"*. It bears on A only by analogy: the weekly BHY of f5c169cc is a control within ONE study (the week's
batch), which is exactly the family the fourteen were never controlled in; nothing here says a within-week control
applied late differs in validity from one applied on time, given the same p's. The retroactive question is then
only whether the p's are the ones the judgement made (A' breaks A'1-A'3), not whether a late BHY is valid.

**At B2 (power of the forward record), derived from a C source.** Benhamou eq. (18): for iid normal returns
sqrt(n)(SR_hat - SR) -> N(0, 1 + SR^2/2). An annual Sharpe of 1 is a daily 1/sqrt(252) = 0.063; over n = 60
days the standard error is sqrt(1.002/60) = 0.129, z = 0.49, and a one-sided 5% test has power
Phi(0.49 - 1.645) = 0.12; 80% power needs (1.645 + 0.84)^2 / 0.063^2 = about 1,560 days, 6.2 years. Our record is
worse than this arithmetic: it counts FILLS, 0 to 11 per strategy (step 1), not daily observations. Scope: iid
normal; fat tails widen the error further.

**Grade E, worth pre-registering:** whether a forward record that continues the selecting series is independent
enough of the selection window for B-forward's validity. Not measured here; not needed for the recommendation
unless B-forward is chosen.

## 9. Step 3 — refine, and the recommendation

**What steps 1 and 2 leave standing.** A late BHY is as valid as an on-time one given the judgement's own p's
(section 8, at A's break), so the retroactive question is only which p's. The p's the judgement made were never
recorded; a replay cannot reproduce them (A'1) and the failures' p's are not on any store (A'2). The forward record
is the only untouched cohort, and it has about 12% power at Sharpe 1 even on 60 daily observations (B2, derived),
while ours counts 0 to 11 fills; a forward discovery would not replicate the pass anyway (Heller, Bogomolov and
Benjamini). An exemption (C) keeps on the T2 route passes the ruled control's own measurement says are mostly false.

**CL-1346 settles A'3 for now.** A2's gate for R-CL1346-1 ran AMBER, *"E3 adopted on both seeds"*
(`research/R-CL1346-1-door-p-tail.md` section 5): door_p is kept, with its measured over-rejection recorded beside
q. Over-rejection makes a heavy-tailed door_p too SMALL, so it can only flatter a replayed pass, never sink one.
The recommendation below rests on no door_p value at all, so neither E3 nor a later change to the door can move it.

**Refinements tried.**
- **A-hold (refines A):** close retroactively on the record as it stands, a pass with no recorded door_p entering
  at p = 1 (the code's rule, `batch_control.py` docstring, extended from failures to passes by this ruling), and
  give the verdict a CARRIER: the T2 path holds at T1 any strategy whose admitting pass carries no batch-control
  PROMOTED block. The paper book keeps trading it (no money moves at T1; its forward record keeps accruing for the
  retirement check and for a future forward discovery). Breaks carried: A1 (zero power) is accepted, not cured:
  the burden of evidence is on the pass, and a cell the creation loop passes again under the control is a NEW
  pass, admitted the ordinary way; A2 is cured by the carrier; A3 is the ruling itself, stated.
- **A'-record (refines A'):** the replayed door_p (A7) and its closer reading are written BESIDE the verdict as
  hypothesis-grade context, never as the deciding p. It cannot decide (A'1, A'2) but it answers "would any of
  them have survived?" for a reader: 0 of 12 non-void.
- **Void (A taken to the forward book):** every refused strategy leaves the paper book by a
  `config/void_evidence.yaml` entry. Broken on our stores: it throws away the only untouched data (the forward
  record, step 1) for no saving, since T1 moves no money. Not recommended; and an entry there is Hussain's act.
- **B-forward as a release, not as a gate:** not taken. Releasing a held strategy on a forward-returns test
  re-opens T-R11 (B3) and has no power for years (B2).

**Scope.** The carrier keys on the pass row, not on the fourteen by name: all 57 rows in `bg_passes.jsonl` are
pre-control (step 1), 14 of them in the paper registry; a pass written after the control always carries a
PROMOTED block (`close_week`), so a controlled pass is never held. A paper strategy with no creation pass row at
all (the hand-admitted BH-ISUS-001, A7 item (c)) is not a creation pass and is not held by this rule.

**Recommendation: A-hold with A'-record.** Answer to the ruling: the pre-control passes are **closed retroactively
under the weekly BHY**; a row that never recorded `door_p` **enters at p = 1**, so all are REFUSED as creation
evidence; the replayed reading is kept beside it as context (0 of 12 non-void would survive). The refusal is
CARRIED to T2 as a hold at T1; they stay in the paper book. Built PROVISIONAL; overturn = revert. The void (leaving
the paper book) stays his act and is not recommended.

**Reason, from steps 1 and 2:** it is the only option whose verdict does not rest on a number no store holds (the
judgement's p's, the failures' p's) or on a test with no power (the forward record), and it is the only one that
reaches the consumer that acts (route step 4). Every reading of the record agrees with its verdict for the 12
non-void passes.

**What the mechanism does that the check does not require.** The row asks whether fourteen passes are closed. The
build gives every paper strategy a recorded batch-control state (controlled, or pre-control with the reason), reads
it where promotion is decided, and so covers any pass that ever reaches the book without the control, by any route,
not only these fourteen.

### Reconciliation (code · vault · research)

- **Code** (what runs): `close_due` never sees a pass written before the control; T2 never re-reads a pass.
- **Vault / ledger** (what was ruled): f5c169cc rules the weekly BHY for creation passes and is silent on passes
  before it; 389323d5 (QUARANTINE) rules that a judgement the control could not judge on time *"is never
  evidence"*, the nearest settled precedent, and A-hold follows its first half. Its second half (re-judge the cell
  afresh) is not followed here, for B1's reason: for a late row the holdout was not the selecting read.
- **Research**: a late BHY is valid on the judgement's own p's; a forward test is a forward discovery, not a
  replication. **Disagreement and why:** the vault's precedent says re-judge; the research and our stores say a
  re-judge today reads a reused holdout. The cause is an assumption of 389323d5 (a late row's holdout is unread)
  that does not hold for these rows, not a stale document.

### Break-test before adopting (the seven items)

- **Reused holdout:** none read; the hold uses no returns. (It is the reason B-rejudge was not taken.)
- **Hindsight labels:** none; the verdict reads only fields written at judgement time.
- **Small N per cell:** 14 passes in 6 weeks; the verdict is not a statistic over them.
- **Uncounted trials:** the options are named and counted here (A, A', B-rejudge, B-forward, C, void, A-hold,
  A'-record).
- **Cost differences:** none; nothing is priced.
- **A settled ruling it re-opens:** f5c169cc is extended backwards, which is the ruling asked for; T-R11 is not
  touched (the hold reads no returns); 389323d5 is followed in its first half and departed from in its second,
  stated above.
- **An existing module it duplicates:** none; it reuses `batch_control` and the T2 hold path
  (`t2_live_run.py`, HOLDING_AT_T1); `config/void_evidence.yaml` is left as his.

## 10. Step 4 — pre-registration

Committed before its gate exists. **Simulation leg:** scripts/mc_r_cl1184_1_retro.py

**The question the gate answers.** On planted worlds shaped like the six weeks the fourteen came from, what does
each disposition let onward: the share false (FDP) and the true edges kept. It checks the premise of the
recommendation (an uncontrolled per-door selection at these m's is mostly false) and prices its cost (the true
edges A-hold gives up against an on-time control).

**Worlds** (chosen a priori, stated): six weeks with m = 16, 1,663, 780, 1,106, 1,147, 546 (derived from data:
A7's and A2's closer runs, step 1). A share pi1 of each week's tests is a true edge, pi1 in {0.001, 0.01, 0.05}.
A null's p is U(0, 1); a true edge's p is 1 - Phi(z), z ~ N(1.645, 1), so a true edge passes its own 5% door half
the time (chosen a priori: a middling effect). 2,000 worlds per pi1 per seed. Tests are independent within a
week (the BHY of f5c169cc does not assume it; independence is the easier case and is stated as a limit).

**Dispositions**, each applied to the same world:
- **C** — every test with p < 0.05 goes onward (what happened);
- **A-hold** — none of the pre-control passes goes onward (the recommendation's carrier);
- **A'-exact** — `look_ledger.phase_end_control` (BHY, q 0.05) per week on all m with the true p's (the on-time
  control: the healthy twin);
- **A'-replay** — the same BHY with each selected pass's p multiplied by a replay error exp(N(0, (ln 4 / 1.96)^2))
  (A7: every variant moved p by less than 4x) and every non-selected row at p = 1 (no failure p on the stores).

**Metrics:** FDR = mean over worlds of FDP onward (0 where nothing goes onward); POWER = mean true edges onward
per world; ANYFALSE = share of worlds with at least one false onward.

**Criteria**, on each seed:
- **P0 (the RED plant):** C's FDR at pi1 = 0.01 is at least 0.50 (the premise: the control's own measurement,
  55-87% false).
- **P1 (the healthy twin):** A'-exact's FDR is at most 0.06 at every pi1 (q 0.05 plus Monte Carlo error).
- **P2 (the carrier):** A-hold's FDR and POWER are exactly 0 at every pi1.
- **P3 (reported, not deciding):** A'-replay's FDR and POWER at every pi1, and the POWER A-hold gives up against
  A'-exact: the price of p = 1.

**Decision.** GREEN iff P0, P1 and P2 hold on both seeds: A-hold is built PROVISIONAL as section 9 says. AMBER iff
P1 and P2 hold and P0 fails on either seed: the premise is not shown, and only the record (A'-record and the
batch-control state) is built, with no hold. RED iff P1 or P2 fails: the harness is wrong and nothing is built.

**The draws.** Seed 1184, fixed; fresh seed 20261210, declared. One run per seed, no re-runs, no amendments. The
output is kept verbatim in `research/cl1184_runs/mc_r_cl1184_1_run.txt`.

## 11. Results of the pre-registered gate (pre-registration 59713b7c, gate 4ba5d69f)

**Simulation leg:** scripts/mc_r_cl1184_1_retro.py

Run once per seed, output kept verbatim in `research/cl1184_runs/mc_r_cl1184_1_run.txt`: **GREEN** (rc 0), P0, P1 and
P2 hold on both seeds.

| pi1 | disposition | FDR, seed 1184 / 20261210 | true edges onward per world |
|---|---|---|---|
| 0.001 | C | 0.990 / 0.990 | 2.61 / 2.66 |
| 0.001 | A'-exact | 0.056 / 0.043 | 0.018 / 0.020 |
| 0.001 | A'-replay | 0.070 / 0.053 | 0.021 / 0.022 |
| 0.01 | C | **0.909 / 0.909** (P0) | 26.2 / 26.3 |
| 0.01 | A'-exact | 0.044 / 0.049 | 0.185 / 0.181 |
| 0.01 | A'-replay | 0.051 / 0.058 | 0.210 / 0.197 |
| 0.05 | C | 0.655 / 0.654 | 131.5 / 132.0 |
| 0.05 | A'-exact | 0.030 / 0.031 | 1.01 / 1.06 |
| 0.05 | A'-replay | 0.040 / 0.036 | 1.17 / 1.19 |
| every | A-hold | 0 / 0 | 0 / 0 |

**Read.** At these six weeks' m, a per-door selection is 65-99% false (P0, inside and above the control's own
55-87%). The on-time BHY holds q (P1, worst 0.056 at pi1 0.001 on seed 1184, inside the pre-registered 0.06). A
replay with up to 4x error in the selected p's runs above q at the sparse end (0.070 at pi1 0.001): a replayed
reading would be a less reliable decider than the on-time control, which supports A'-record as context only.
**The price of p = 1 (P3):** against an on-time control, A-hold gives up about 0.02, 0.18 and 1.0 true edges per
six weeks at pi1 0.001, 0.01 and 0.05. That is the cost of the recommendation, stated: at a plausible pi1 of 1% or
less it is under one true edge in five such six-week periods, and those would be found again by a controlled
re-pass of the cell in a later week.

**Agreement:** step 1 (every reading of our stores refuses the 12 non-void passes), step 2 (a late BHY is valid on
the judgement's p's, but a forward-only test is a forward discovery, not a replication, and has no power on our
record) and the gate (the uncontrolled selection is 91% false at pi1 0.01; the on-time control holds q; a replay
drifts above q) agree that the fourteen are not controlled evidence and that the replay cannot stand in for the
judgement's own p. **They disagree** on one point, kept: the vault's nearest precedent (389323d5) re-judges the cell
afresh, which our stores show would reuse the holdout for these rows (section 9, Reconciliation). Limits: the
worlds are independent within a week; the true-edge effect is chosen a priori; the gate does not model the
forward record.

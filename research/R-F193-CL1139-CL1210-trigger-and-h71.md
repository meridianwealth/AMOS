# R-F193 (hand 4) — R-F08-2's re-open trigger read by nobody (CL-1139), and H71 never run (CL-1210)

Session A9, worktree wt-A9, begun 2026-12-21. F193-GATE-MEASUREMENT-UNCALLED, hand #4, rows CL-1139 and
CL-1210, dispatched from batch B-2026-12-18 (Hussain, 2026-12-18: "approved"). RULING-HELD on CL-1139
(its row asks a ruling); CL-1210 asks none. FIX_DRILL steps 2 to 10 are in this commit. Nothing is
built. The readings this build self-resolves are R-CL1139-1 and R-CL1210-1; their four steps are in
`research/R-CL1139-1-R-CL1210-1-four-steps.md`, each step its own commit.

**Simulation leg:** scripts/mc_f193_trigger_and_h71.py (the four-step note's gate, pre-registered at
4309d456, committed alone at e04fcb6f, results 06b872cf).

**Agreement:** the three legs AGREE that the ruling's statistic must be read on a population that can move,
that the rise today is a composition rise, and that H71 can classify every refusal and every forward
strategy from records the estate already keeps (code: the built readers; research: Keiding & Clayton,
Cameron & Miller; our stores: 0.242 raw vs 0.217 at the pre-GATE mix, 7,160 refusals, 49 strategies).
They DISAGREE on whether a point or a bound should decide (Xie et al.: a trade, which the ruling's words
settle; both are printed), and on H71's counterfactual source, which the docstring assumes and the stores
do not hold (`data/health/forward_follow` absent, R-CL880-1): stated UNMEASURED, never filled.

## Route (R4)

**CL-1139, the claim:** R-F08-2's re-open condition has no caller.
FILE and QUOTE: `adaptive_apex/research/cross_rule_door.py` lines 120-122, `#: R1 — BASIS: addendum 715,
verbatim: "It re-opens if the own-grid KC4 pass` / `REOPEN_OWN_GRID_PASS_RATE = 0.22`; and
`def own_grid_pass_rate(rows: Iterable[Mapping]) -> dict:`, whose docstring reads *"R-F08-2's re-open
reading: the share of judged rows whose OWN-GRID KC4 passed (`kc4_pass`)."*

1. Our own cached data: `data/loop_state/bg_failures.jsonl` + `bg_passes.jsonl` (live tree, read-only,
   2026-12-21): 7,217 judged rows, 7,013 carrying `kc4_pass`, 1,535 carrying `kc4_cross_rule`, every one
   of them `policy: GATE` (first on run_on 2026-10-13).
2. The docstring: the module docstring says *"It RE-OPENS if the own-grid KC4 pass rate on judged rows
   rises above `REOPEN_OWN_GRID_PASS_RATE` (`own_grid_pass_rate` reads it)"*. It names the reader, not
   a caller.
3. Provenance and scope: RATIFIED, addendum 708 records *"It re-opens if the own-grid KC4 pass rate rises
   above 0.22."* The 0.22 is the break test's simulated own-grid KC4 rate at pi 0.05, sr 1.0 (0.217,
   `artifacts/breaktest_provisionals_2026-10-14/f08/calib_pi.txt`); the 18.2% beside it was measured by
   `measure_rows.py` in the same folder over every row carrying `kc4_spa_p`, all judged before the
   ruling. The scope names the statistic and the threshold; it does not name the row set or the window.
4. Who consumes it: `grep -rn own_grid_pass_rate` over adaptive_apex/, scripts/, tools/: the definition
   and `tests/test_f08_ratified_limits.py` only. Nobody.
5. The store: on today's rows the reading the code would give (all rows) is 0.195; on the GATE-era rows it
   is 0.242 (section "Own measurement").
6. The ledger: addendum 708 (the ruling), addendum 715 (the summary the code cites). No re-open recorded.

The claim SURVIVES at step 4. By clause (a), the two owners of the trigger's population (the ruling's
measurement set, all rows; the policy's own reach, GATE-era rows) disagree, and that disagreement is the
ruling question the row carries.

**CL-1210, the claim:** H71 has never run.
FILE and QUOTE: `adaptive_apex/health/decision_quality.py`, `def classify_outcome(decision:
DecisionRecord,` and `def classify_no_action(instance_id: str, classification: str, basis: str,`;
`adaptive_apex/health/full_assurance.py` line 318, `("decision_quality", ("decision quality apart",)),`.

1. Cached data: `data/health/harness_ledger.jsonl` carries no `"H71` (the row's evidence, 2026-12-09).
2. The docstring: *"the quadrant and no-action classifications are importable vocabulary wiring the
   EXISTING gate ledger and allocator counterfactuals (H71's own no-new-machinery clause)"*. It names
   the inputs; nothing passes them.
3. Provenance: H71 *"ratified 2026-09-09; mechanism adaptive_apex/health/decision_quality.py (v10 step
   32)"* (`amos_health_checker_v10.yaml` line 1968). The scope is every material outcome and every
   material no-action.
4. Consumers: `research/design_sims/v10_build_blindness_sim.py:88` and tests only.
5. The stores: 7,160 creation refusals and 57 passes (judged rows); 2,762 forward-judge verdicts over
   49 paper strategies (`data/tester/telemetry.jsonl`); no counterfactual store for refusals.
6. The ledger: H71 ratified; no disposition of CL-1210.

The claim SURVIVES at step 4.

## Check what exists (S3, S4)

- `tools/capability_inventory.py --check "decision quality"`: one module, `health/decision_quality.py`.
- `--check counterfactual`: 36 modules; the ones that bear are `health/forward_separation.py` (H45's
  live half, my F230 build: the forward record of judged cells, written only when `NIGHTLY_WRITES`) and
  `health/gate_measurement.py` (H45 on the plants). Neither classifies a decision.
- `grep -rn own_grid_pass_rate`: definition and one test. `grep -rln decision_quality` outside tests and
  legend: the module, `class_maturity.py` (a vocabulary name), `full_assurance.py` (a docstring-phrase
  requirement), the design sim.
- Newest-mtime Glob of `data/health/` (2026-12-21 17:36): no `forward_follow/`, no decision-quality store.
- The nightly's receipts are assembled in `scripts/run_health_checker.py` (6zl and 6zm are this
  cluster's earlier wiring, F193 hand 1).

## Differential

**CL-1139.** Candidate gaps:
- (G-a) *a caller is missing*: the reading is right, only nobody calls it. Evidence for: the code reads
  exactly the ruling's words. Evidence against: on today's rows the reading the code gives and the
  reading the policy's own rows give fall on opposite sides of 0.22, so wiring the code as it stands
  silently decides the ruling question.
- (G-b) *the reading's population is unfixed*: the ruling measured all rows when all rows were pre-GATE;
  the GATE now acts on a different and still-growing population, so "rises" has two meanings.
  Evidence for: 0.182 before the GATE's first row, 0.242 since, 0.195 cumulative.
- (G-c) *the rise is composition, not a base-rate change*: the GATE-era rows carry families that did
  not exist at the ruling (rsi2_trend 0.485 over 202 rows, opex_week 0.336 over 128); at the ruling-era
  family mix the GATE-era rate is 0.217. Evidence: section "Own measurement".
Separating evidence: (G-a) alone predicts one number; the store gives three that straddle the threshold.
The gap is (G-a) and (G-b); (G-c) is a finding about what the trigger measures and goes to the ask, not
to the build (R3: nothing about the check is changed to suit the build).

**CL-1210.** Candidate gaps:
- (H-a) *a caller is missing*: the vocabulary exists, wire it nightly over the existing stores.
- (H-b) *an input is missing*: the outcome axis for refusals needs the counterfactual store, which does
  not exist live; for decisions (paper strategies) the forward judge's running score exists.
- (H-c) *the PIT-correctness reading is missing*: the module takes `decision_correct_under_pit` as a
  caller-supplied bool; nothing in the estate computes it.
Separating evidence: every door reading on the judged rows that carries value, threshold and comparison
agrees with its recorded state (8,757 agree, 0 disagree, 20,588 unreadable), so a PIT check by
recomputation can be computed today; the refusal outcome cannot. The gap is (H-a) with (H-c); (H-b) is
stated as UNMEASURED and named, never filled.

## Gap (R3)

**CL-1139.**
- **Missing:** a nightly reading of R-F08-2's re-open condition, on a stated population, and a route
  that tells someone when it is met.
- **Today:** the GATE runs on every judged cell; whether the condition is met is computed by nobody, and
  on one reading it has been met since at least late November.
- **What the mechanism does that the check does not require:** it states the population it read, the
  window, and the rows it skipped; it prints the other readings beside the one it decides on, so a
  reader sees when they disagree; it states the composition-held rate beside the raw one, so a rise
  carried by new families is visible as such; and it never reverts the policy — re-opening a ratified
  ruling is Hussain's.

**CL-1210.**
- **Missing:** any caller of H71; a PIT-correctness reading for a recorded decision; a class for every
  recorded no-action; the luck finding.
- **Today:** no decision, abstention or no-trade is classified; forward outcomes feed the forward judge
  on outcome alone; the assurance counts H71 present from a docstring phrase.
- **What the mechanism does that the check does not require:** it classifies EVERY judged refusal into
  one of the ten ruled classes by its first refusing door, with the door's own recorded reason as the
  basis; it keeps correct no-trades as evidence rows (a count, never an absence); it states the outcome
  axis for refusals as UNMEASURED with the store it waits on; it classifies each paper strategy on both
  axes and names luck (wrong under PIT, good outcome) as a finding. The assurance's presence reading
  (`full_assurance.py` line 318) becomes true because an H71 receipt now exists; making that inventory
  read REACH for every module, not only H71, is wider than this row and is stated as a LIMIT.

## Classification (step 6)

Health measurement. No money, no venue order, no universe or compliance change, no §51/§46.3
amendment, no append-only rewrite, no external send.
- **CL-1139 touches a ratified ruling's trigger.** The build READS it; it never changes `CROSS_RULE_POLICY`
  or the 0.22. Which rows the trigger reads is R-CL1139-1, self-resolved PROVISIONAL with its four steps.
  **Whether R-F08-2 is re-opened now is a KEPT KIND** ("a settled ruling it re-opens"): it goes to
  amos-assistant as an ask and is never built.
- **CL-1210:** the door-to-class table, the PIT-correctness reading and the outcome sign are R-CL1210-1,
  self-resolved PROVISIONAL with their four steps. They decide nothing: the receipt is information.
- **No new number in a decision path.** The receipts are health receipts read by no gate.

## Pre-mortem

"Assume this failed in a month: why?"
1. The trigger receipt fires AMBER every night on a composition effect and is muted as noise, so a real
   rise later goes unread. Guard: the receipt prints the composition-held rate beside the raw one and
   says which one moved.
2. The window changes under the reader: a reading of "rows since the GATE" silently includes rows of a
   later policy if the policy is reverted to RECORD. Guard: the population is rows whose
   `kc4_cross_rule.policy` is GATE, read from the row, not from a date.
3. H71's door-to-class table drifts from the judge: a new door appears and its refusals fall into
   "unattributed". Guard: an unknown door is named in the receipt and counted, never classed.
4. The luck finding reads the forward judge's running score as an outcome before maturity (M-R1: never
   score early). Guard: the outcome axis reads the forward judge's own verdict stage and states
   immaturity; a quadrant is only given where the judge has a matured reading.
5. The assurance keeps counting a module present from its docstring while it goes uncalled again.
   Not guarded here (a LIMIT, see Gap); the H71 receipt's absence on a night is what a reader sees.

## Research (graded)

In the four-step note, step 2 (`research/R-CL1139-1-R-CL1210-1-four-steps.md`), graded A/B/C/E with at
least one source arguing the other way per reading. Summarised here at step 15.

## Reconciliation

- **Code** (what runs): `own_grid_pass_rate` over whatever rows it is handed; `decision_quality` over
  caller-supplied records; neither called.
- **Vault / ledger** (what was ruled): R-F08-2 with its 0.22 re-open (addendum 708); H71 ratified with
  its no-new-machinery clause.
- **Research** (what is known): step 2 of the four-step note.
- **Why they disagree:** an *unbuilt intent* in both rows (the ruling and the ratified health rule each
  named a reader and no caller), and for CL-1139 a *stale document*: the 18.2% the ruling quotes was a
  measurement of a population that no longer receives the policy.

## Own measurement (step 10)

Derived from data: the live tree's stores, read-only, 2026-12-21 at d11b17df. Scripts and outputs
committed: `research/cl1139/measure_step1.py` (+ `.out.txt`), `research/cl1210/measure_step1.py`
(+ `.out.txt`).

**CL-1139** (threshold 0.22; cell-clustered one-sided 95% lower bound in brackets):
| Rows read | n | rate | lower bound | above 0.22? |
|---|---|---|---|---|
| all rows carrying `kc4_pass` (the code's input today) | 7,013 | 0.195 | 0.179 | no |
| GATE-era rows (`kc4_cross_rule`, policy GATE) | 1,535 | 0.242 | 0.2204 | yes (point and bound) |
| before the GATE's first row (the ruling's population) | 5,474 | 0.182 | 0.164 | no |
| last 30 days | 283 | 0.223 | 0.176 | point only |
| last 60 days | 1,504 | 0.243 | 0.222 | yes |
| last 90 days | 3,389 | 0.226 | 0.207 | point only |
| GATE-era rate at the ruling-era family mix | — | 0.217 | — | no |

Monthly: 2026-09 0.166 (4,535 rows), 2026-10 0.236 (675), 2026-11 0.230 (1,216), 2026-12 0.343 (143).
New families since the ruling: rsi2_trend (202 rows, 0.485), opex_week (128, 0.336), volume_spike,
aux_extreme, abnormal_*.

**CL-1210:**
- 7,160 refusals: 6,744 at sample_sufficiency (MinTRL), 196 kc1_risk_gate, 84 parameter_plateau, 69
  cost_speed_limit, 41 kc3_fragility, 17 own-grid KC4, 4 kc2_return_floor, 2 cross-rule, 2 G4, 1
  CANNOT_EVALUATE.
- No Sharia veto reaches the judge as a refusal: screen notes on judged rows are PASS-* or
  RESEARCH-ONLY (§8 Group B, 278 rows) or UNREVIEWED (169); the veto acts before the judge.
- PIT consistency of G1 door records: 8,757 agree, 0 disagree, 20,588 unreadable (no numeric triple).
- Decisions with outcomes: 49 strategies in forward paper (T1); 48 carry a creation pass of record, one
  (BH-ISUS-001) carries none. 2,762 forward verdicts: 2,761 hold, 1 demote.
- Refusal counterfactual store: `data/health/forward_follow` absent.

## Research, graded (summary of the four-step note's step 2)

| Grade | Source | Bears on |
|---|---|---|
| A | Cameron & Miller (2015), J. Human Resources 50(2), https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf | the clustered bound |
| A | Keiding & Clayton (2014), Statistical Science 29(4), https://ar5iv.labs.arxiv.org/html/1503.02853 | standardisation describes, it does not choose |
| B | Xie et al., arXiv:2104.04186 (review preprint; sells nothing) | the other way: a bound trades false triggers for delay |
| B | Chang et al. (2017), Judgment and Decision Making 12(6) (one study) | the other way: outcome over process |

## Contract (step 11)

`fix_loop.py contract CL-1139` REFUSED (*"not a live row in the queue (state absent); only the checker
opens rows"*), as for F230, so the contract is written here and scored by hand at the close:
- **Goes quiet:** nothing alarms today, so nothing goes quiet. Two questions go from absent to present:
  `HC.creation.f08_2_reopen` and `H71`, one receipt each a night (SKIPPED in shadow while the condition is
  met). By 2026-12-28.
- **Must NOT move:** `cross_rule_door.CROSS_RULE_POLICY` (GATE) and `REOPEN_OWN_GRID_PASS_RATE` (0.22);
  every judged row's verdict; `own_grid_pass_rate`'s result; `HC.governance.lens_record` and the `H45.*`
  receipts; the creation loop (no loop code is touched).

## Break-test before adopting (step 14)

- **Reused holdout / hindsight labels:** none are read; the PIT reading refuses a pass judged after the
  first forward period (H3, planted).
- **Small N per cell:** the outcome axis gives no quadrant inside the 95% interval (48 of 49 today); the
  clustered bound is reported beside the deciding point and only at hundreds of cells.
- **Uncounted trials:** no trial is run or counted; the receipts decide nothing.
- **Cost differences:** none; no cost figure is read.
- **A settled ruling it re-opens:** R-F08-2 is READ, not re-opened; the re-open is ASKED (a kept kind).
  H71 is ratified and only called.
- **An existing module it duplicates:** none; `own_grid_pass_rate` is kept and reused for the cumulative
  reading, `decision_quality`'s classifiers are the ones called.

## Triangulation (step 15)

See the Agreement line at the top (restated at this step).

## The build (step 17)

- `adaptive_apex/research/cross_rule_door.py`: `reopen_reading` (with `_gate_era`, `_has_kc4`,
  `_standardised`, `_clustered_lower_bound`); `own_grid_pass_rate` unchanged.
- `adaptive_apex/health/f08_reopen.py` (new): `HC.creation.f08_2_reopen`.
- `adaptive_apex/health/decision_quality.py`: `refusal_class`, `pit_correct`, `outcome_state`, `census`,
  `h71_receipt`.
- `scripts/run_health_checker.py` step 6zm2; `detector_changes.CHANGES` and `shadow_exit.REGISTERED_ON`
  register both questions in shadow; `amos_health_checker_v10.yaml` a dated append.
- Plants and twins: `tests/test_f193_trigger_and_h71.py` (9).

**What the mechanism does that the check does not require:** it names its population and the readings
that disagree with it, names the composition of a rise, classes every refusal and names any door it does
not know (`drawdown_envelope`, 1 row, on the live stores), and states UNMEASURED where a store is absent.

**LIMITS, stated:** (1) the refusals' outcome axis waits on R-CL880-1's forward record; (2) the
assurance inventory (`full_assurance.py`) still counts a module present from its docstring, for every
module, not only H71 (wider than this row); (3) the own-grid rate identifies the base rate only jointly
with the edges' Sharpe (`calib_pi.txt`), a property of the ratified threshold, reported and not changed;
(4) `drawdown_envelope`, a G1 door since RETIRED (ruling_register.py, CL-02), refused one old row; H71 names it and does not class it.

### Break test F193-GATE-MEASUREMENT-UNCALLED#1
- attack the check's own claim :: `artifacts/mc_f193_trigger_and_h71/plant_all-rows_seed_7.json` (the deciding reading made to read every row: T1 RED)
- include files I did not write :: `tests/test_cl219_cross_rule_kc4.py` (with test_cl1054_shadow_exit.py and test_cl1029_nightly_phases.py, it caught three regressions of this build in the focused run, fixed before 4fef6345)
- vary the world size :: `research/cl1139/measure_step1.out.txt` (the trigger read over 42 to 7,013 rows: 7, 30, 60 and 90-day windows, the GATE era, all rows)
- try the obvious fix and show it is wrong :: `research/R-CL1139-1-R-CL1210-1-four-steps.md` section 1.1 (wiring own_grid_pass_rate as it stood, P1: about 410 days before a real rise shows)
- run it where I did not write the tests :: `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state/bg_failures.jsonl` (both receipts read on the live tree's stores; H71 named the retired door drawdown_envelope, which no test of mine planted)
- reproduce on the unchanged code first :: e04fcb6f (the gate on the pre-build code: RED, the code under test absent)
- walk it on the AST, not on a string :: NOT PERFORMED

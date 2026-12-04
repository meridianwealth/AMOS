# R-CL1065-2: which held-out answers does the creation loop read back, and what do they steer, the four steps

Cluster F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-1065. Session A10, worktree wt-A10, 2026-12-04. The
successor to `research/R-CL1065-holdout-wear-four-steps.md` (R-CL1065-1), whose section 7.1 left two things
open: the read-back audit of re-entry and fade, and a successor per-period wear reading. Research first; no
claim held.

**Four-step: step 4 of 4**

## Route (R4, with file and quote)

The claim stands from R-CL1065-1: vault `05-build/open-items.md`, CL-1065, *"the SHARED use of one held-out
period by every candidate across sweeps, families and re-runs is not counted or measured anywhere"*. What this
note adds is the question R-CL1065-1 section 3.3 left unsettled: *"`testing/reentry.py` reads `bg_failures`,
and `family_fade_report` reads forward telemetry. Whether either steers a new candidate onto the same period is
not settled here."* Step 2 of the routing (each reader's own docstring) and step 5 (the stores) answer it,
below. Dwork et al. 2015 (A, R-CL1065-1 section 2) is the reason it matters: reuse is harmless when *"a set
fixed in advance"* is tested and harmful when *"the choice of hypotheses depends on previous analyses performed
on the dataset"*.

## Differential

- **G1, rule-level read-back:** some path chooses a rule's parameters, or which rule to try next on an
  instrument, from that instrument's earlier held-out answers. This is the case R-CL1065-1's plants simulated.
- **G2, allocation-level read-back:** held-out answers, aggregated over many instruments, steer WHERE tries
  are spent (arm, venue class, family order), and so how often a period is used, but never which rule.
- **G3, no read-back:** held-out answers are recorded and counted and read by nothing that chooses tries.

What separates them is each reader's role in code, and whether that role acts today on the stores. Section 1
settles it: G1 has no path, G2 has one live path and two dormant ones, G3 holds for the rest.

## Gap

What is missing: nothing in the estate states which code may read a held-out answer, or for what. Today the
one-way rule exists only per module (`spawn_priors`: *"sets what is TRIED, never what PASSES"*) and per
judge (R-CL1065-1's count). What the system does in its absence: every new reader of `final_pass`,
`g1_state`, `FINAL PASS` or `performance.holdout` is admitted silently, so a G1 path could be added by any
build and nothing would say so.

## Classification

Research and a record. A change to the allocator's yield or focus would change a decision path's number
(HALT, Hussain's); a change to §46.9's cut is §51 (R-d, already with Hussain). A guard that only names readers
moves no decision.

## Pre-mortem

Assume in a month this audit is wrong. The likeliest reasons: (1) a reader was missed because it reads the
held-out through a field name the census did not search (for example a log line or a derived store); (2) a
dormant path (the family prior, the intraday order) began to act after the audit and nobody re-read it; (3) a
re-ask of a passing cell counts its repeat pass as new evidence somewhere that decides. Each is answered below
where the stores allow it, and (2) is the case for a guard rather than a one-time reading.

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL1065-2-gate/step1_measure.py` (read-only, live root, 2026-12-04); output
`research/R-CL1065-2-gate/step1_run.log`. Derived from data. The census of readers is by search: every file under
`adaptive_apex/research`, `adaptive_apex/prospecting` and `scripts/loop_background.py` naming `FINAL PASS`,
`final_pass`, `g1_state` or a `holdout` key (31 files, of which 18 are source), then each reader's role read
in its own code; plus the readers of `bg_passes.jsonl` and `bg_failures.jsonl` by path, which adds
`convention_recheck`, `presample_rejudge`, `creation_gate`, `testing/reentry.py` and `cost_relook`.

### 1.1 The readers, by role (file and quote)

| Reader | What it reads | What it steers | Role |
|---|---|---|---|
| `scripts/loop_background.py` `run_cell_pipeline` | the screen chooses on `dated[:dev_n]` (lines 2745, 2805) | the rule | **no held-out read** |
| `research/hunt_allocation.py` `fold_arms` | *"finds = FINAL PASS rows; looks = spend = ALL rows"* (line 22) | the arm budget and focus (asset class x bar) | **G2, LIVE** |
| `research/spawn_priors.py` `pooled_family_prior` | (arm, family) FINAL PASS rate | family order inside a cell | **G2, DORMANT**: *"COMPUTED every sweep and acts on nothing until"* its registered reading (line 34); live state `acts=False`, `SHADOW` |
| `research/intraday_scope.py` `look_order` | mean `performance.holdout.sharpe_annualised` per venue class | which class OPENS first to a sub-day family; *"Re-read every sweep"* (line 27) | **G2, transient**: `MIN_LOOKS_TO_OPEN = 1` (line 70), so every admitted class opens after one look ahead of it |
| `research/convention_recheck.py` `worst_convention` | holdout bar Sharpe per fill convention | *"The executable convention with the LOWEST holdout Sharpe"* (line 160) | **adversarial**: can only make a pass harder; counted (`-CR`, `-CC`) |
| `research/holdout_discipline.py` (CL-774 retry) | a FAILED held-out answer | a retry of the SAME cell after a MinTRL block of new bars | **counted, bounded** (R-CL774-1, addendum 1542) |
| `research/presample_rejudge.py` | sample-sufficiency failures | a retry on a longer series | **counted, bounded** (`holdout_discipline.PRESAMPLE_RETRY`) |
| `testing/reentry.py` | a failed row and its counted `BOUND_REJUDGE` re-run | admission to FORWARD paper; *"The verdict of record never moves."* (line 23) | **counted; no creation pass**: the evidence is forward, not the held-out |
| `research/cost_relook.py` (CL-802) | a parked cell | the SAME window at a new cost; a relook *"increments a RELOOK counter, never the arm's looks or finds"* (`hunt_allocation`) | **counted apart** |
| `research/premium_stage.py` | the hold screen reads the development window only | a hold nomination, *"ONCE PER INSTRUMENT, EVER"* (line 19) | **no read-back** |
| `research/creation_feedback.py` `family_fade_report` | FORWARD telemetry (`data/tester/telemetry.jsonl`) | which family the yearly convention check looks at first; a proposal only, *"every later version exists only by Hussain's ruling"* (`loop_background._conventions`) | **forward, not held-out; human-gated** |
| `research/creation_feedback.py` `tier_rerule`, `research/creation_route.py` `fold_judged`, `research/cost_sensitivity.py`, `research/cell_prediction.py` (g1 and kc4 heads), `research/queue_ab.py` | FINAL PASS or `final_pass` counts | *"RECORDED"*; *"counts, never a budget key"*; queue_ab uses the STAGE head only (P(judged), a development-side outcome) | **record only** |
| `research/hold_route.py`, `batch_control.py`, `loop_record.py`, `judgement_record.py`, `judged_replay.py`, `fill_convention.py`, `forward_expectation.py` | write, close, journal, replay or count judged rows; `forward_expectation` serves the forward judge | nothing that is tried in creation | **writers and records** |
| `research/creation_gate.py` | failure rows folded into data-gap parks | a cell PARKED until its missing input arrives | **steers away only**: a park reduces uses |

**No G1 path exists.** No code that chooses a rule, its parameters, or the next rule on an instrument reads that
instrument's held-out answer. R-CL1065-1's worn plant (a hill-climb on held-out answers) has no route in the
code today.

### 1.2 The one live G2 path, on the stores

- The allocator has written 413 plans from 2026-09-18 to 2026-12-04. **Its focus changed once, at its first
  plan, to `equity@1d` and `forex@1d`, and has not moved since.** Those are the only two arms with any find.
- Since R-CL475-1 the budget is DAILY at the daily arms' capacity under the 21-bar re-ask floor (plan
  `budget_day` basis), so a focus arm's cells are re-asked at the floor. Focus therefore sets how often an
  arm's periods are used, which is the G2 effect, and it is set by held-out answers.
- **The finds it rests on are re-reads of a few periods.** `equity@1d`: 16 finds on 9 distinct instruments,
  AMD.US 7 of them. `forex@1d`: 7 finds on 3 instruments, MXNZAR.FOREX 4.
- On the pass ledger: 57 judged passes, 34 of them hold-premium (one judgement per instrument ever) and 23
  timing passes; 48 distinct cells, 6 of them passing more than once on an overlapping held-out (AMD.US
  breakout and ma_cross on 2026-08-28, 08-30, 08-31 and 09-01; MXNZAR.FOREX stretch_reversion and stoch_rsi on
  09-09 and again 10-01; CHFZAR.FOREX 09-09 and 10-02; ABBN.SW 09-01 and 09-30).

### 1.3 The options, each broken alone

- **O1, the handed successor: a per-PERIOD wear reading on run 2's calibrated null.** Broken: it reads for a
  G1 mechanism that section 1.1 finds no path for, and at our largest use count (64) run 2 caught only 49-66%
  of worn plants. A median period has 4 uses (R-CL1065-1 step 1). It would be a calibrated instrument pointed
  at nothing the code can do.
- **O2, a per-ARM pooled reading**, where the one live read-back acts. Held: it pools every period of an arm,
  so its use count is the arm's (thousands), not a period's. Not yet broken by a store: whether arm-level
  steering inflates the per-try pass rate at all is a simulation question (step 4), because the rule is still
  chosen on development data only.
- **O3, a structural guard:** a census of every creation-path reader of a held-out answer, each declared with
  its role, failing when an undeclared reader appears or when a rule-choosing module reads one. Held on the
  stores: 18 source readers today, each classifiable from its own code (table 1.1). It answers the
  pre-mortem's (1) and (2). It cannot see a reader outside its search terms, stated as its limit.
- **O4, finds counted per distinct period beside the allocator's finds** (record only). Held: 16 against 9
  and 7 against 3. It moves no focus today, because the two focus arms are the only arms with a find on any
  count. Changing the yield the index uses would be a new number in a decision path, Hussain's.
- **O5, close CL-1065 on the audit alone.** Broken: the guard (O3) is what stops a future G1 path, and the
  dormant family prior is registered to start acting on its own reading, so a one-time audit ages.

## 2. Step 2: sources at the breaks, fetched and quoted

A research leg ran on 2026-12-04 on one question: how much does COARSE, aggregate feedback of held-out answers
(where to spend tries, never which rule) inflate false passes. Its fetch tool cuts quotes to about 125
characters and every PDF failed, so depth is marked per row. R-CL1065-1 section 2's sources stand and are not
repeated except where read further.

| Grade | Source | Depth | Quoted (verbatim) | Bears on |
|---|---|---|---|---|
| A | Dwork, Feldman, Hardt, Pitassi, Reingold, Roth 2015; https://arxiv.org/html/1506.02629 | PRIMARY, partial (100k of 159k characters) | "Taking a union bound over failure probabilities implies generalization with probability at least 1−2^k·β_i."; Theorem 9: "ℙ[𝐒∈R(𝒜(𝐒))]≤\|𝒴\|⋅β" | leakage is set by how many distinct outputs the feedback can take, not by how many tests sit behind it: G2's focus has taken ONE output in 413 plans |
| A | Blum & Hardt 2015, "The Ladder"; https://arxiv.org/html/1502.04585 | PRIMARY for Thm 3.1, Cor 5.2 | "Existing approaches therefore often resort to poorly understood heuristics such as limiting the bit precision of answers and the rate of re-submission." | coarse feedback is the practised defence, and called poorly understood |
| A | Feldman, Frostig & Hardt 2019; https://arxiv.org/html/1905.10360 | PRIMARY, partial | "achieving the same bias requires O(m) more queries than in the binary case." | ARGUES THE OTHER WAY for us: a binary pass/fail is the least protected case |
| A | Roelofs et al. 2019, NeurIPS (Kaggle meta-analysis); https://proceedings.neurips.cc/paper/2019/hash/ee39e503b6bedf0c98c388b7e8589aca-Abstract.html | ABSTRACT | "over one hundred machine learning competitions hosted on the Kaggle platform"; "little evidence of substantial overfitting." | measured reuse with leaderboard feedback did little harm, at large test n |
| A | Recht et al. 2019; https://arxiv.org/abs/1902.10811 | ABSTRACT | "Our results suggest that the accuracy drops are not caused by adaptivity" | the larger risk measured was a shifted test period, not wear |
| A | Mania et al. 2019; https://arxiv.org/abs/1905.12580 | ABSTRACT | "Many proposed models are similar in their predictions and we prove that this similarity mitigates overfitting." | correlated candidates leak less; ours are unmeasured for similarity |
| A | Lo & MacKinlay 1990, RFS (NBER w3001); https://www.nber.org/papers/w3001 | ABSTRACT | "5 percent tests based on sorted portfolio returns may reject with probability one under the null hypothesis." | ARGUES THE OTHER WAY: an aggregate choice made on shared data (which characteristic to sort on) produced false rejections in finance |

**NOT USED:** Gossmann, Pezeshk & Sahiner 2018 (SPIE 10577), not fetched; the leg's search-summary wording is
not verbatim, so it carries nothing here. Allouah & Duchi 2026 (arXiv 2609.32109) and Feng et al. 2022 (arXiv
2203.11377), unrefereed preprints read at abstract depth, fit no grade on the scale and shape nothing.
Sullivan, Timmermann & White 1999: its abstract states an aim and no result.

**The scope gap every source shares:** each bound or measurement is on i.i.d. test sets with n in the
thousands. None covers one small-N, autocorrelated period per instrument; the bounds grow as n shrinks, so
they can be read for direction only. No source counts the bits carried by a pass count per arm or by a venue
order, and none is counted here.

**What step 2 settles for the options:** G1 (rule-level read-back) is the case every source warns of, and step
1 found no path for it, so the protection that matters is that none is ever added (O3). G2's live path has
taken one output in its history, which Dwork's Theorem 9 reads as near-zero leakage today, but the output range
it COULD take is every subset of 15 arms, and Lo & MacKinlay is the finance case where such aggregate choices
on shared data did harm. Nothing found measures O2's effect at our n; that is an experiment (E), not a source.

## 3. Step 3: refined options and the recommendation

### 3.1 What a function-level census adds to step 1

Read with `ast` over every top-level definition in `adaptive_apex/research/*.py`, `adaptive_apex/prospecting/*.py`
and `scripts/loop_background.py` that names a held-out term (`FINAL PASS`, `final_pass`, `g1_state`, a
`"holdout"` key, `bg_passes`, `bg_failures`): ~~56 definitions in 28 files~~ *(corrected 2026-12-04: that probe counted module docstrings; the gate's census, which skips them and adds reads by a bound name, reads 55 readers in 28 files, section 5)*. Four readers step 1's table did not
name, each classified in its own docstring: `fit_arms.ArmScore` (CL-45's measurement on one reserved holdout,
not imported by the loop), `forward_edge_check` (the forward edge lab, *"is a passed strategy's edge still
there on FRESH data?"*), `sufficiency_attribution` (*"WHY the sample-sufficiency door failed"*, a record) and
`performance_profile.record` (*"RECORDED, never SELECTS"*). None chooses a rule. The modules that DO choose a
rule (`screen_core`, `shape_prior`, `parameter_plateau`, `pilot_test`) name no held-out term today. So step 1's
finding holds at function level: no G1 path.

### 3.2 The refined options

- **R-1 (recommended, build PROVISIONAL): the read-back census as a standing guard.** A module
  `adaptive_apex/research/readback_census.py` holding (a) the search terms and scope above, (b) every current
  reader declared by (file, definition) with its role from table 1.1 (ALLOCATION, ADVERSARIAL, COUNTED_RETRY,
  FORWARD, RECORD, WRITER, STEERS_AWAY, JUDGE), and (c) the rule-choosing modules, where any held-out read is
  FORBIDDEN. `check(sources)` returns the undeclared readers, the forbidden ones, and declarations that no
  longer read (stale). A test pins the tree clean. It is the reverse of the valve `spawn_priors` already has
  (`tests/test_overlay_adoption_2026_09_03.py::test_the_judge_has_no_access_to_stamps`, the judge may not read
  the spawner's stamps); this one says the rule-chooser may not read the judge's answers. **What it does that
  no check requires:** it makes every NEW read-back a declared, reviewed act with a role, so a G2 path is
  visible when added and a G1 path is refused, instead of found by an audit months later.
- **R-2 (recommended, record only): finds per distinct instrument beside the allocator's finds.** In
  `hunt_allocation.fold_arms`, each arm also records how many distinct instruments its finds rest on
  (`equity@1d` 16 on 9, `forex@1d` 7 on 3 today). It feeds no index, no focus and no budget; changing the yield
  the index uses would be a new number in a decision path and is not proposed.
- **R-3, the per-ARM pooled wear reading (O2): an experiment, not built.** No source measures it at our n
  (step 2), and the one live path has taken one output in its history. It is owed when either event that makes
  G2 live beyond that one output happens: the allocator's focus moves, or the family prior's reading turns
  ADOPTED and starts ordering families. R-1's census names both paths, so the event is visible.
- **O1 (per-period reading) dropped**: no G1 path to read for (sections 1.1, 3.1), and under-powered where it
  was tested (R-CL1065-1 section 7).

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** R-1 is the mechanism that keeps reuse non-adaptive; R-2 reads existing rows only.
- **Hindsight labels:** none; roles are read from each reader's code at the commit it is pinned on.
- **Small N per cell:** not a statistic. R-3, the one statistical reading, is deferred for exactly this reason.
- **Uncounted trials:** neither adds a trial.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. R-A's yield definition (addendum 289) is untouched by R-2; R-CL-30's
  valve is mirrored, not changed; R-d stays with Hussain.
- **An existing module it duplicates:** `capability_inventory --check` for 'readback', 'one-way valve',
  'holdout reader', 'held-out read' finds only `spawn_priors` (R-CL-30), the opposite direction. R-1 extends
  that pattern rather than duplicating it. **Its limit, stated:** a census by search terms cannot see a
  held-out answer read under another name or through a derived store; and inside `run_cell_pipeline`, which
  both screens and judges, it cannot tell the screen's lines from the judge's, so that definition is declared
  JUDGE and its screen relies on `dated[:dev_n]`, read at step 1.

### 3.4 The recommendation

**R-1 and R-2, built PROVISIONAL; R-3 recorded as the owed experiment with its two triggers.** Step 4
pre-registers R-1's gate: a held-out read planted in a rule-choosing module must be FORBIDDEN, the same plant
reading a development-side field must be silent (the twin), an undeclared reader planted elsewhere must be
named, and the tree as it stands must read clean.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1065_readback_census.py` exists)

The gate is `scripts/mc_cl1065_readback_census.py`, committed alone after this section and not edited before
its results. It carries the census mechanism itself (the terms, the scope, the declarations and `check`), so
the build can move that mechanism into `adaptive_apex/research/readback_census.py` unchanged. Everything
below is fixed now.

### 4.1 The world

The census reads SOURCES IN MEMORY: a mapping {path: text} of every file in the scope (section 3.1) at the
gate's commit. Plants edit the mapping, never a file. Nothing is written.

### 4.2 The arms

- **HEAD:** the tree as committed. Required: no undeclared reader, no forbidden reader, no stale declaration.
- **P-FORBID (red):** a new top-level function appended to one rule-choosing module (chosen by the seed among
  `screen_core`, `shape_prior`, `parameter_plateau`, `pilot_test`), whose body reads `row.get("final_pass")`.
  Required: FORBIDDEN, naming that module and function.
- **T-TWIN (green, the same path):** the same function in the same module, reading `row.get("stage")`.
  Required: silent (no undeclared, no forbidden).
- **P-UNDECLARED (red):** the same function body reading `g1_state`, appended to one research module that
  declares no reader today (chosen by the seed). Required: UNDECLARED, naming it.
- **P-STALE (red):** one declared reader's held-out term removed from its definition (chosen by the seed).
  Required: STALE, naming it.

### 4.3 Seeds

Fixed seeds 1065 and 20261204, and one fresh seed by `--seed`, refused (exit 2) if it equals a fixed seed or
either earlier fresh seed of R-CL1065-1 (2026120414, 2026120416). Each seed draws the plant module, the
plant's function name and the stale declaration.

### 4.4 The decision rule (fixed now)

**ADOPT R-1** if and only if, on every seed, all five arms read as required in 4.2. Any one arm reading
otherwise on any seed is NOT ADOPTED, reported as found, and no second gate is tried in this note. R-2 is a
record field and moves no figure; it is not gated here and is pinned by its own tests at the build.

### 4.5 What is NOT claimed

The gate proves the census sees what its terms name, in the scope it reads. It does not prove that no
held-out answer reaches a rule chooser under another name or through a derived store (section 3.3's limit).

## 5. Step 4 results, against the pre-registration at 8ec7b91b (gate committed alone at e3fb4532)

**Simulation leg:** scripts/mc_cl1065_readback_census.py (R24 literal; run at e3fb4532, output
`research/R-CL1065-2-gate/run_e3fb4532.json`, seeds 1065, 20261204 and fresh 2026120417).

**Verdict by the pre-registered rule: ADOPT R-1.** Every arm read as required on every seed.

| Seed | HEAD (55 readers in 187 files) | P-FORBID | T-TWIN | P-UNDECLARED | P-STALE |
|---|---|---|---|---|---|
| 1065 | clean | FORBIDDEN in `parameter_plateau.py` | silent | UNDECLARED in `trial_registry.py` | STALE `hold_route.judge_hold` |
| 20261204 | clean | FORBIDDEN in `shape_prior.py` | silent | UNDECLARED in `arrival_record.py` | STALE `hold_route.judge_hold` |
| 2026120417 | clean | FORBIDDEN in `pilot_test.py` | silent | UNDECLARED in `cs_momentum.py` | STALE `creation_gate.context` |

**Stated in full:** before the gate was committed, one unscored dry run on seed 99 checked that it ran (all
arms read as required); it chose nothing in the gate and is not a result. Reading by bound name (section 4's
`store_names`) found five readers the literal-term census of section 3.1 missed (`forward_expectation.judged_rows`,
`presample_rejudge._rows`, `sufficiency_attribution.load_rows`, and `loop_background._intraday_order` and `main`);
each was classified in its own code and declared before the gate was committed. None is in a rule-choosing
module.

**Agreement:** the three legs agree. The code (step 1, section 3.1) has no rule-level read-back; the sources
(step 2) say that is the case that matters; the gate shows the census sees a new reader of either kind and stays
silent on a development-side read on the same path. They DISAGREE only on what remains unmeasured: no source and
no gate measures the allocation-level read-back's effect at our n (R-3, owed on its two triggers).

### 5.1 What this does to R-CL1065-2

- R-1 ~~is built~~ *(corrected 2026-12-04: is to be built; written before the build)* PROVISIONAL: the gate's mechanism moves unchanged into `adaptive_apex/research/readback_census.py`
  and a test pins the tree clean.
- R-2 ~~is built~~ *(corrected 2026-12-04: is to be built)* as a record field, pinned by its own tests.
- R-3 is recorded as owed: when `hunt_allocation`'s focus moves, or `spawn_priors.family_prior_reading` reads
  ADOPTED.

*Dated note, 2026-12-04 (records):* the re-fetch record reads all 7 external rows of step 2 SUMMARY-ONLY (the
fetch tool returns extractor summaries, not page text), listed for Hussain; no source decides R-1, which rests
on the code census and the gate. The verify record reads 4 VERIFIED, 14 LEAD, 12 UNVERIFIABLE, 0 WRONG. *(Corrected 2026-12-04: the re-run over this note read 2 WRONG, both corrected in place by strike above: the 3.1 count, and a future build written as done.)*

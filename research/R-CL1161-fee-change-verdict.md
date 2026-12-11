# R-CL1161: the fee-change watcher judged "refused" by one limb of the engine's gate; E1-3 scored 0.0 for sixteen weeks (F74 / CL-1161, CL-1136)

Session A6, worktree wt-A6, 2026-12-11, base 1fbc6563. Hand F74-STANDING-REDS-UNOWNED (amos-assistant, 2026-12-11:
"build CL-1136, CL-1161 and CL-1162"). This note covers CL-1161 and CL-1136. CL-1162 (no production caller) is a
separate build with its own note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/fee_change.py`, `Reconsideration.newly_viable`:
`return (self.was_net_edge_bps < self.threshold_bps and self.now_net_edge_bps >= self.threshold_bps)`, while
`adaptive_apex/runtime/economics.py` `EconomicsEngine.evaluate` refuses first on
`if realistic_edge_to_cost < self.min_edge_to_cost:` (reason `REALISTIC_EDGE_TO_COST_TOO_LOW`) and only then on net
edge. The reconsideration carries a partial copy of the gate.

- Step 1, our own cached data: the weekly gate runs `data/gate/m14_gate_run_2026-12-08.json` (live tree, read-only)
  list "PER-SCENARIO FLOOR: 3 scenario(s) below 60% — §46.5 — E1-3, E2-3, E2-4". E1-3 FAIL in all four runs since
  2026-11-17 (audit V-414, CL-1136).
- Step 2, the failing thing's own docstring: `reconsider` says *"there is no second arithmetic to disagree with the
  first"*. That holds for the figures. It does not hold for the verdict, which was a second, partial rule.
- Step 3, provenance and its scope: `tests/test_scenario_results_apex.py` recorded E1-3's failure on 2026-08-21 as
  *"A LARGER haircut scales `was` upward too, so ... the hypothesis is ALREADY viable before the fee cut"*, and
  `economics.py` said the retune *"BROKE E1-3"* because *"Moving the gate moves which hypotheses are killed"*. Both
  are explanations of the value. Clause (c) applies: they declared a cause and never measured it.
- Step 5, what actually happened: measured below (1.1). The engine still REFUSES before the cut. **The step that
  answered is step 5**, and the answer contradicts step 3's owners. Clause (a): that contradiction is the finding.

### 1.1 Measured on this tree (1fbc6563)

`research/data/R-CL1161/measure_e1_3.py` -> `measure_e1_3_head.json`. E1-3's own fixture, run in memory, no store
written: gross 140.4bp; cost 80.0 -> 16.0bp. Engine before: `pass_trade False`, `REALISTIC_EDGE_TO_COST_TOO_LOW`,
realistic e2c 0.8775, realistic net 30.2bp. Engine after: `pass_trade True`, `OK`, e2c 4.3875, net 62.2bp.
`reconsider` on the same assessment: *"net edge 30.2 -> 62.2bp against a 25.0bp threshold — still below the bar"*,
`newly_viable False`. Events: only `NET_EDGE_RECOMPUTED`. This reproduces A4's audit figures (V-601) exactly.

`research/data/R-CL1161/grid_sweep.py` -> `grid_sweep.json`. The real engine and the real Kraken v1/v2 schedules,
the scenario's dates, 160 gross edges (10 to 1600bp) times 11 fee multipliers (0.05 to 4.0): 1760 cells, two
judgements each. The old net-edge-only verdict disagreed with the engine's own pass/refuse transition in **76
newly-viable and 508 would-demote judgements (584 of 3520)**:

| Old verdict wrong | Engine before | Engine after | Cells |
|---|---|---|---|
| newly viable MISSED | REALISTIC_EDGE_TO_COST_TOO_LOW | OK | 69 |
| newly viable claimed, engine refuses both | REALISTIC_EDGE_TO_COST_TOO_LOW | REALISTIC_EDGE_TO_COST_TOO_LOW | 7 |
| demotion claimed, engine refused already | REALISTIC_EDGE_TO_COST_TOO_LOW | REALISTIC_EDGE_TO_COST_TOO_LOW | 89 |
| demotion MISSED | OK | REALISTIC_EDGE_TO_COST_TOO_LOW | 419 |

The new verdict disagrees in 0 judgements. Every disagreement is the edge-to-cost limb, as the claim predicts.
The miss runs in BOTH directions and on BOTH sides of E1: E1-3's newly-viable (69 missed, 7 false) and E1-1's
demotion (419 missed, 89 false).

## 2. Differential

- (i) R-ECON-1 moved the gate so that no hypothesis is refused before the cut (the 2026-08-21 reading). Against it:
  the engine refuses the scenario's hypothesis before the cut (1.1). Ruled out by measurement.
- (ii) The scenario's stressor is too weak: the cut does not take the hypothesis across the gate. Against it: the
  engine passes after the cut. Ruled out.
- (iii) The reconsideration judges "refused" by its own partial rule (net edge vs `min_net_edge_bps`), not by the
  engine. For it: 1.1, and the 584 disagreements in the grid all sit on the limb the copy omits.
- (iv) The oracle is wrong. Against it: the oracle's detail names the missing `HYPOTHESIS_RECONSIDERED` event, which
  the builder writes only when `newly_viable` is True. The oracle reads the record correctly.

(iii) is the gap.

## 3. Gap (R3)

**Missing:** the fee-change watcher and the reconsideration have no access to the engine's own verdict;
`FeeChangeAssessment` carries net edges and a threshold, not `pass_trade`. **Today, in its absence:** a fee cut
that makes a cost-refused hypothesis tradeable is reported as changing nothing, and a fee rise that breaks only the
edge-to-cost limb is reported as "still clears". This is the R-002 shape (two arithmetics), in the verdict.

**What the build does that the check does not require (R3).**
- It repairs E1-1's side too: `still_clears` and `would_demote` read the engine, so a demotion on the edge-to-cost
  limb is reported (419 missed cells in the grid). E1-3's check needs only `newly_viable`.
- The assessment carries the engine's REASON on each date, so a report says which limb refused
  ("FAILS the engine's gate (REALISTIC_EDGE_TO_COST_TOO_LOW)"), not only that it did.
- Any future limb the engine adds (or a gate switched to the non-realistic branch, which compares
  `expected_net_edge_bps`, not the realistic figure the copy used) is followed with no edit here.
- A caller's explicit `threshold_bps` stays a stricter bar ON TOP of the engine's verdict (twin test).
- The summary no longer prints a false sentence ("30.2 -> 62.2bp against a 25.0bp threshold — still below the bar").

## 4. Classification

Not money, a venue order, the universe or compliance. No §51 or §46.3 amendment: the scenario, its oracle, its
fixture and its threshold are unchanged (R3). No append-only rewrite: the test files' old pins are struck in place
with dated notes. No external send. **No new number in a decision path:** the watcher reports and decides nothing
(its docstring: *"This module does not demote anything — it reports"*), and the verdict it now reports is the
existing engine's, with the existing parameters. No ruling is needed; nothing is provisional.

## 5. Pre-mortem: assume it failed in a month; why?

- (a) Nothing in production calls the watcher (CL-1162), so the repair changes no running decision. True, and
  CL-1162's build is what changes that; this build makes what that build will report correct.
- (b) E1-3 passes on `trend_breakout_v1`'s 140.4bp, an alpha ruled invalid under R-BV-1 (`economics.py`). The pass
  is evidence about the reconsideration mechanism, not about any alpha. Stated in `economics.py`'s dated note.
- (c) A caller builds a `FeeChangeAssessment` by hand without the verdict fields: it falls back to the old net-edge
  reading (defaults `None`). Only `FeeChangeWatch.assess` builds one in the tree (grep), and it sets them.
- (d) The weekly gate still fails (E2-3, E2-4, effective N 66.8 < 80): measure 4 stays blocked by those rows, not
  by E1-3. Re-score below.

## 6. Research, graded

The sources were fetched by a research leg on 2026-12-11. It read abstracts for S1, S2, S3 and S5 and full HTML for
S4. Quotes marked (abstract) were copied from the fetched abstract page.

| Grade | # | Source | Read | Grade detail | Quote (verbatim) | Bears on |
|---|---|---|---|---|---|---|
| A | S1 | Juergens, Deissenboeck, Hummel, Wagner, "Do Code Clones Matter?", ICSE 2009, pp. 485-495 (https://arxiv.org/abs/1701.05472) | abstract | A (peer-reviewed; replicated by S4, which shares an author) | *"Code cloning is not only assumed to inflate maintenance costs but also considered defect-prone."* | Supports: a copy that drifts from its original is where the faults are |
| A | S4 | Wagner, Abdulkhaleq, Kaya, Paar, "On the Relationship of Inconsistent Software Clones and Faults: An Empirical Study", arXiv 1611.08005 (https://ar5iv.labs.arxiv.org/html/1611.08005) | full text | A (replication of S1) | *"Of the type-3 clones, 17 % contain faults."* and *"Nevertheless, we only investigated three systems from one company."* | Supports S1 with a smaller effect, and states its own limit |
| A | S3 | Göde & Koschke, "Frequency and risks of changes to clones", ICSE 2011, pp. 311-320 (https://2011.icse-conferences.org/content/frequency-and-risks-changes-clones.html) | abstract | A (peer-reviewed partial counter-replication) | *"most clones are rarely changed"*; *"the number of unintentional inconsistent changes to clones is small"* | Partly the other way: most clones are harmless, and the risky ones are those whose original changes |
| A- | S5 | Rahman, Bird, Devanbu, "Clones: What is that Smell?", MSR 2010 (https://www.microsoft.com/en-us/research/?p=160137) | abstract | A- (peer-reviewed, journal extension 2012, not replicated) | *"We find that, first, the great majority of bugs are not significantly associated with clones."* | The other way, at population level |
| A- | S2 | Kapser & Godfrey, "'Cloning considered harmful' considered harmful", WCRE 2006 / EMSE 13(6) 2008 (https://swag.uwaterloo.ca/publications/cloning-considered-harmful-considered-harmful.html) | abstract (WCRE version) | A- (peer-reviewed, not replicated) | *"code duplication seems to be a reasonable or even beneficial design option"* | The other way, for deliberate forks |

**Decided on A:** S1/S4's mechanism is that the copies that fail are the ones whose original changed while the copy
did not, which is exactly this history: the engine gained the edge-to-cost limb first in its order (R-ECON-1,
2026-08-21) and the copy in `fee_change.py` did not follow. **S3 and S5 shape the scope:** most duplication is
harmless, so this note does not argue for hunting clones generally; it removes one copy whose original is known to
have changed. S2's beneficial case (a deliberate fork kept stable on purpose) does not fit: nothing here meant the
reconsideration to judge differently from the gate, and the module's own docstring says it should not.
**Scope limit:** none of the five measures a module re-implementing one limb of another component's accept/refuse
rule. The carry-over from code clones is ours, and our own measurement (1.1) is what decides it.

## 7. Reconciliation

- Code: the engine refuses on two limbs; the watcher's verdict copied one.
- Vault: CL-1161 (V-601) and CL-1136 (V-414) state it. The 2026-08-21 test comment and `economics.py` docstring
  attributed E1-3's failure to R-ECON-1 making the hypothesis viable before the cut.
- Research: S1/S4, a copy whose original changes is the defect-prone case.
- **They disagree** on the cause of E1-3's failure: the cause is a stale explanation (the 2026-08-21 reading was
  never measured against the engine's verdict; it reasoned from the haircut). Measured here, it is wrong.

**Own measurement:** measured on this tree at 1fbc6563, derived from data: E1-3's fixture through the real engine
(`research/data/R-CL1161/measure_e1_3_head.json`), a 1760-cell sweep over the real registry and engine
(`research/data/R-CL1161/grid_sweep.json`), and the live tree's `data/gate/m14_gate_run_2026-12-08.json`, read-only.

**Simulation leg (planted run):** tests/test_cl1161_fee_change_engine_verdict.py

No figure, threshold or policy value moves, so no `scripts/mc_` gate is owed. The leg is the planted run: three
plants (E1-3's figures; an edge-to-cost-only demotion; the E1-3 scenario itself), RED on 1fbc6563 on the verdict
assertion, and four twins (cut that leaves the engine refusing; cut on an already-passing hypothesis; rise where both
dates pass; a stricter explicit threshold), GREEN before and after. The grid sweep covers the scenarios the research
names (a copy diverging in either direction): the old copy is wrong in both directions, the new verdict in neither.

## 8. Break test (the seven items)

- **Reused holdout.** The plants use E1-3's own fixture, which is the case that found the defect; they confirm, not
  test out of sample. The grid sweep is the wider check, and it is exhaustive over its grid, not sampled.
- **Hindsight labels.** The grid's truth is the engine's own `pass_trade`, computed independently of the watcher.
- **Small N per cell.** E1-3 is one deterministic observation (n_runs 1). The grid is 1760 cells.
- **Uncounted trials.** One sweep, one gate re-score, run once each after the build. No tuning: there is no
  parameter.
- **Cost differences.** None. The watcher prices through the same `CostModel`; no schedule or figure changes.
- **A settled ruling it re-opens.** R-ECON-1 (haircut 0.5, min e2c 2.0) is untouched. The build corrects a reading of
  its consequences, not the ruling.
- **An existing module it duplicates.** It removes a duplicate: the verdict now comes from `EconomicsEngine`.

**Agreement:** the three legs agree that the reconsideration must take the engine's verdict: code (the engine
refuses on e2c first), vault (V-601's statement of CL-1161) and research (S1/S4, the copy whose original changed).
They DISAGREE with the 2026-08-21 test comment and `economics.py`'s attribution, which the measurement shows were
wrong. S3/S5 disagree with S1 on how often clones matter; that does not bear on a copy already measured as
diverged.

## 9. Re-score (R3, the stage gate)

`scripts/m14_gate_score.py` (no `--run-date`, writes nothing) on this tree after the build, output in
`research/data/R-CL1161/gate_score_after.txt`, against the 2026-12-08 weekly run:

| | 2026-12-08 weekly run | after this build |
|---|---|---|
| per-scenario floor | E1-3, E2-3, E2-4 | E2-3, E2-4 |
| central rate | 0.9796 | 0.9864 |
| lower 95% bound | 0.9524 | 0.9595 |
| gate | FAIL | FAIL (floor: E2-3, E2-4; effective N 66.8 < 80) |

E1-3 leaves the floor list; measure 4's critical path is no longer blocked by it. The gate still fails on rows
that are not this build's (E2-3, E2-4 have their own register rows; effective N is §46.2's design question).

Tests moved, by function identity: `tests/test_scenario_results_apex.py` (E1-3's pin, the pass and substantive
counts, the strategy-independence value pins), `tests/test_scenario_no_false_pass.py` (E1-3's withdrawn negative
control restored, 27 -> 28), `tests/test_prediction_scoring.py` (E1-3 re-enters the M9 divergence set, nine -> ten),
`tests/test_gate_review.py` (concentration 1.50 -> 2.00, still not triggered). Each old value is struck in place with
a dated note. Collected before 266 (the eight files), after 274: seven new tests plus the restored mutation's
parameter.

## 10. Limits

- The production estate still runs no fee-change watch at all (CL-1162). This build makes its verdict correct; it
  does not make anything call it.
- E1-3's pass rests on an alpha ruled invalid (R-BV-1); it is evidence about the mechanism only.
- The research leg read abstracts for four of five sources; the quotes are from the fetched pages.

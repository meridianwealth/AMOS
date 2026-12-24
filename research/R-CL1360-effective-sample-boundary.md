# R-CL1360: a raw count is never stored or read without its effective count (F311-S39-T10-BOUNDARY: CL-1360)

*Session A1, worktree wt-A1, built on 1b82b24c, 2026-12-24. Dispatched from batch B-2026-12-24a. `fix_loop.py
take` and `diagnose` refused the row ("not a live row in the queue (state absent)": logged, not yet folded), so
the cluster board governs, as for CL-1286.*

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/scenarios/gate_artifact.py` at 1b82b24c,
`gate_run_artifact`: the gate block writes `"nominal_n": gate.nominal_n, "effective_n": gate.effective_n` with
no check that the second is present. The row's plant (`nominal_n=147, effective_n=None, passed=True`) returned
a dict and raised nothing. ARCH-06 section 39 (vault `01-architecture/S39-conformance-criteria.md`) T10:
*"passes when an object carrying nominal_n without effective_sample is rejected"*. Fix 4 section 4.2 (vault
`03-decisions/FIX4-effective-N-detection-power.md`): *"An object carrying `nominal_n` and no `effective_sample`
is invalid at the registry boundary, not merely incomplete."*

1. Our own cached data: every stored gate run carries both counts (section 4). That explains why no wrong
   verdict exists today. It does not explain the missing check away.
2. The failing thing's own docstring: `gate_artifact.py` says the artifact carries "Everything the verdict rests
   on". It states no boundary rule. It is silent, and under clause (b) silence is not an explanation.
3. Provenance and its scope: T10 and section 4.2 are ruled architecture (G1: where code and architecture
   disagree, the code changes). Their scope is "an object carrying nominal_n", which in this estate is only the
   gate result and its artifact (section 2).
4. Who consumes the value: `health/milestone_score.read_stage1_gate`, which reads the stored block's `passed`
   for M14 / S1-4 and checks no count. A hand-built record, or one from an older writer, would reach a Stage-1
   reading unchallenged. **The defect claim survives.** It is a not-yet-activated requirement, not a live
   mis-score.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check effective_sample` matched `execution/quote_windows.py` (quote windows,
unrelated; it names the estate's three `effective_n` functions) and `prospecting/capped_credit.py` (a docstring
mention). `--check nominal_n`: no module. `--check "canonical registry"`: `runtime/component_health.py` (G2
availability, not an object registry). No COMP-002 registry object exists to host the property. Grep for
`nominal_n` (adaptive_apex, scripts, tools, tests): `scenarios/apex_gate.py`, `gate_scorer.py`,
`gate_artifact.py`, `scripts/m14_gate_score.py`, `scripts/icc_sensitivity.py` and four tests. None of them
refuses. `governance/hypothesis_registry.py` already enforces Fix 4 **section 5** (the four registration fields)
but not section 4.2. The build adds one module and does not duplicate that one.

## 3. Differential

- **G1: no writer boundary.** The artifact serialises whatever the gate result holds. Evidence: the row's plant
  and the code.
- **G2: no reader boundary.** Even with a writer check, a hand-built record, an older writer's record, or a
  record edited on disk would be read as a verdict. Evidence that separates G1 from G2: the reader opens any
  `m14_gate_run_*.json` under `artifacts/gate` and `data/gate` (CL-747), and nothing ties those files to the
  writer. **Both are real and are built together.** A writer check alone would leave T10's "rejected" true only
  for records this code writes.
- **G3 (rejected): the gate can produce `effective_n` None.** `evaluate_apex_gate` always computes
  `effective_n_on_planning_basis`, so no live path produces a violator. That is why this is a boundary, not a
  repair.

## 4. Gap (R3), and the measurement on our stores

**Missing:** any refusal of a record that states a raw count without its deflated count and the basis that
count rests on. **Today, in its absence:** the writer serialises such a record and the Stage-1 reader would read
its `passed`.

**Measured on this tree** (derived from data: the live stores `artifacts/gate/` and `data/gate/` under
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, read only by `research/data/R-CL1360/measure_gate_runs.py`,
output `measure_gate_runs.txt`, and by `boundary_on_stores.py`, output `boundary_on_stores.txt`, 2026-12-24):
there are six distinct stored runs (2026-08-08: nominal 77, effective 35.0; 2026-11-17 to 2026-12-18: nominal
147, effective 66.82), each with design effect 2.2 and ICC 0.4. **All six pass the built boundary.** The live
Stage-1 reading is unchanged: NOT_MET, FAILED, as of 2026-12-18.

**What the mechanism does that the check does not require (R3):** T10 asks only that a missing effective count
be rejected. The build also (i) refuses at the READER, so no record from any writer reaches a Stage-1 verdict
without it; (ii) refuses a count that is present but not a finite, non-negative real number (NaN, inf, negative,
bool, string), since a NaN serialises and reads as "present"; (iii) requires the deflation basis
(`design_effect`, `icc_criterion`), because Fix 4 section 4.1 records the basis "so that it can be challenged"
and CONSORT's cluster item asks for the ICC beside the sample size (section 7); (iv) names the record and every
reason in the refusal, so `milestone_score.score`'s READER_ERROR integrity line says which file is invalid;
(v) is a reusable boundary (`governance/effective_sample.py`, which reads mappings and objects alike) for the
next object that carries a count.

## 5. Classification

Gate evidence and conformance only. It moves no money, places no venue order, and changes no universe or
compliance decision. It makes no section 51 or section 46.3 amendment, no append-only rewrite and no external
send. **No new number in a decision path:** the boundary compares against presence, finiteness and zero, and it
sets no threshold. No verdict moves (section 4). Not parked. No ruling is needed: T10 and section 4.2 are the
ruling.

## 6. Pre-mortem

*Assume this failed in a month. Why?*
1. A future gate field rename (`effective_n` to `effective_sample`) makes every run raise, and the weekly
   refresh stops writing. **Guarded:** the refusal is loud (no file, a raised error in the refresh row's tail),
   never silent, and the plants pin the key names.
2. A legitimate negative-ICC run gives `effective_n` above `nominal_n` and gets refused. **Not refused:** the
   boundary deliberately sets no upper bound (module docstring).
3. A reader of the scorer sees READER_ERROR and takes it for a broken reader rather than an invalid record.
   **Guarded:** the integrity line carries `EffectiveSampleAbsent` and the file path (pinned by
   `test_plant_the_reader_refusal_names_the_record_and_is_the_boundary_error`).
4. A record states no count at all yet `passed` true. **Not this boundary's object**, and it is carried as a
   limit: such a record claims no sample size, and the reader's own legacy tests use that shape.

## 7. Research, graded

| Grade | Source | Full text read | What it says that bears on this |
|---|---|---|---|
| A | Lewis J, Julious SA, *Sample sizes for cluster-randomised trials with continuous outcomes: accounting for uncertainty in a single intra-cluster correlation estimate*, Stat Methods Med Res 2021;30(11):2459-2470 (peer-reviewed; replication not established) | yes, Europe PMC PMC8649444 full-text XML | **Argues the other way:** *"estimates of ICCs gained from pilot studies are often very imprecise"*. A design computed from one point ICC can lose much of its power. So a stored effective N is only as good as its basis, which argues for carrying the basis beside it (built). It also says the boundary cannot certify the value (R4 (c), section 9). |
| A | Hemming K, Taljaard M et al., *Reporting of stepped wedge cluster randomised trials: extension of the CONSORT 2010 statement*, BMJ 2018;363:k1614 (consensus reporting guideline) | most of it (200k of 259k characters, Europe PMC PMC6225589) | Quotes the 2012 cluster extension's item 7a: sample size with *"a coefficient of intracluster correlation (ICC or k), and an indication of its uncertainty"*, and *"A justification should be provided for all assumed sample size parameters"*. A count travels with its basis, so the basis keys are required. |
| B | PracTools R package vignette, *Design Effects and Effective Sample Size* (CRAN; software documentation, self-published, sells nothing; author not confirmed on the page) | yes | *"A deff is specific to a particular estimator."* The boundary does not re-derive `effective_n` from the basis, since which formula applies is the writer's. It shaped that choice and decided nothing. |
| NOT USED | Campbell, Piaggio, Elbourne, Altman, CONSORT 2010 extension to cluster randomised trials, BMJ 2012;345:e5661 | no: bmj.com and core.ac.uk returned 403, and Europe PMC is not open access | Only the second-hand quote above. **Literature asked for** through amos-assistant (2026-12-22 rule, addendum 1833). |
| NOT USED | Kish, *Survey Sampling* (1965) / *Methods for design effects* (JOS 1995) | no: the scanned PDF had no text layer | Our own `research/R-X07-effective-n.md` section 5 carries Kish's equal-cluster derivation. |

Quotes came back through a fetch summariser and are spot-check items for the blind reader. No source read speaks
to *refusing* records. That design choice rests on the ruled architecture (T10, section 4.2), not the
literature. Decided on A and on the ruling. No C source was used.

## 8. Reconciliation

- **Code** (what runs): the gate always computes effective N, but neither the writer nor the reader enforces it.
- **Vault** (what was ruled): T10 and Fix 4 section 4.2 require rejection at "the registry boundary", owned by
  COMP-002. *Why they disagree:* **an unbuilt intent.** COMP-002 as an object registry was never built (section
  2), so the boundary had no home and the rule lived as a habit of the one writer. The build places it at the
  two boundaries that exist, the artifact writer and the Stage-1 reader, in a module the registry can adopt.
- **Research** (what is known): report the ICC and its uncertainty beside the count (Hemming / CONSORT). A point
  ICC is imprecise (Lewis & Julious).
- **A contradiction carried, not resolved (R4 (a)):** `research/R-X07-effective-n.md` records families of 1 to
  4 (147 / 44 = 3.34 mean), yet the criterion's design effect is evaluated at m = 4. That concerns WHICH count
  the effective N is computed from, which is CL-1253's live dispute. This build does not touch it and reopens no
  ruling.

## 9. Simulation leg

No figure, threshold or numeric policy moves, so no `mc_` gate is owed under step 13. The policy that DOES move
is which records are accepted. It was enumerated exhaustively, not sampled, by
`research/data/R-CL1360/decision_table.py` (output `decision_table.txt`): nominal_n {absent, None, 147} x
effective_n {absent, None, nan, inf, -1.0, True, '66.8', 0.0, 66.82} x basis {both, design_effect absent, ICC
None}, 81 cells. Accept 56, reject 25. That is exactly the a-priori expectation: every no-count cell accepts
(54), and of the 27 count cells only the two finite, non-negative real counts with both basis keys accept. Every
scenario the research covers (count without basis, imprecise basis) is either refused or carried as a stated
limit (sections 6 and 7).

**Simulation leg (planted run):** tests/test_cl1360_effective_sample_boundary.py (the decision table above is
exhaustive, not sampled; no figure moves, so no mc_ gate)

## 10. Plants, build, proof

`tests/test_cl1360_effective_sample_boundary.py`, 16 collected: 12 RED plants and 4 GREEN twins. On HEAD
1b82b24c, 12 failed and 4 passed (`research/data/R-CL1360/plants_on_head.txt`). Built: 16 passed. Focused
(`tools/suite_time.py focused`, test-select-5, 18 files with the store-write census): 258 collected, 258 passed
(`research/data/R-CL1360/focused.txt`). Blind read (step 16): not owed. The row is not in the queue, so it is not
in its top quarter.

## 11. Break-test (step 14)

Reused holdout: none, nothing was fitted. Hindsight labels: none. Small N per cell: none, nothing is estimated.
Uncounted trials: one design only, writer plus reader; G3 records why "repair the gate" was rejected. Cost
differences: none, no cost path. A settled ruling it re-opens: none, and CL-1253's dispute is left as it stands
(section 8). An existing module it duplicates: none. `hypothesis_registry` enforces Fix 4 section 5, not 4.2,
and the boundary does not recompute effective N (no fourth `effective_n`).

**Agreement:** all three legs AGREE that a count must travel with its effective count and basis: the vault
rules it, the research asks for the ICC beside the count, and the code already computes both. They DISAGREE on
where the rule lives. The vault puts it in a registry that does not exist, and the code holds it only as a
habit of the writer. The build puts it at both real boundaries. One limit is carried: the boundary certifies
presence, not value. A wrong ICC passes it (R4 (c); Lewis & Julious), and the m = 4 versus 3.34 question is
CL-1253's.

### Break test F311-S39-T10-BOUNDARY#1
- attack the check's own claim :: `tests/test_cl1360_effective_sample_boundary.py` (T10 says "rejected", not "never written": the reader plants store a hand-built violator no writer made, and each is refused)
- include files I did not write :: `research/data/R-CL1360/boundary_on_stores.txt` (the six stored gate runs written by scripts/m14_gate_score.py and the weekly refresh, all passing; the Stage-1 reading unchanged)
- vary the world size :: `research/data/R-CL1360/decision_table.txt` (81 cells over three count states, nine effective states, three basis states; the stored runs span nominal 77 and 147)
- try the obvious fix and show it is wrong :: `research/data/R-CL1360/breaktest_checks.txt` (a writer-only fix: the pre-build reader reads a hand-built violator as UNMEASURED NO_INSTRUMENT, not refused, so T10 stays open)
- run it where I did not write the tests :: `research/data/R-CL1360/focused.txt` (258 collected, 258 passed, including tests/test_gate_run_artifact.py, tests/test_cl747_gate_refresh.py and tests/test_f53_hand7_stage1_readers.py, written by other sessions)
- reproduce on the unchanged code first :: `research/data/R-CL1360/plants_on_head.txt` (12 plants failed and 4 twins passed on 1b82b24c)
- walk it on the AST, not on a string :: `research/data/R-CL1360/breaktest_checks.txt` (an ast walk of adaptive_apex/, scripts/ and tools/ finds one dict literal keyed nominal_n, adaptive_apex/scenarios/gate_artifact.py:170, the wired writer)

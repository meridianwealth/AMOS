# R-F53 — scoring the current milestone's done-measures (CL-154)

*Research note for cluster F53-MILESTONE-UNSCORED, written 2026-10-08 BEFORE
the build. Sections 1–4 were fixed before any code existed; section 6 records
the simulation's results after it ran, against the expectations section 5
pre-registered.*

## 0. The gap (R3), named before the build

**Missing:** nothing computes whether any of the current milestone's seven
done-measures is met. `data/health/goal_contract.json` (version 5, ratified
by Hussain 2026-09-11, addendum 262) carries `M5.stage1_exit` with seven
`done_measures` and a `negative_clause`; `adaptive_apex/health/checkers/double_loop.py`
`done_measure_findings` reads them only to check the TEMPLATE — *"Four
properties per milestone line: PLURAL ... NEGATIVE CLAUSE ... FIREWALLED ...
A-PRIORI"*.

**What the estate does in its absence:** answers "how far is Stage-1 exit?"
from a ledger sentence — addendum 288, 2026-09-17: *"Stage 1's seven exit
measures: 0 of 7 met (addendum 287's session, earlier today). The full
inventories are chat evidence"*. Measured this session: addendum 287's body
contains no per-measure tally, so the figure has no record behind it at all.

**Absence claim, with its search (station 1, question 2).**
`tools/capability_inventory.py --check` for `milestone`, `stage_exit`,
`exit criteria`, `goal_contract`, `done_measure`, `s41`, `stage1`,
`value-weighted recall`, `adaptation proposal`, `willingness`,
`continuation economics`, `value proposition`, `repeatable paper`, `PRL`, and
a grep for `done_measures|stage1_exit|done_measure_findings` over
`adaptive_apex/`, `scripts/`, `tools/`, `tests/`: the readers are
`double_loop.py` (template only), `scripts/mc_build_order.py` (the seven
names as constants, for a build-order simulation) and two tests. One module
the row does not name, `adaptive_apex/health/milestone_relevance.py`,
DECLARES the milestone's bottleneck and scores nothing. **The row's absence
claim holds.**

## 1. Sources, graded

Every quote below was checked against text extracted from the source PDF
this session (whitespace-normalised search); where that was impossible the
row says so.

| Grade | Source | What it says, verbatim | What it changes in the design |
|---|---|---|---|
| A | Campbell, D. T. (1979) "Assessing the impact of planned social change", *Evaluation and Program Planning* 2(1); reprinted *JMDE* 7(15), 2011, p.34 and p.37 | *"The more any quantitative social indicator is used for social decision-making, the more subject it will be to corruption pressures and the more apt it will be to distort and corrupt the social processes it is intended to monitor."* And: *"the use of multiple indicators, all recognized as imperfect, will alleviate the problem, although Ridgeway (1956) doubts this."* | The readout is a VERIFICATION reading behind the firewall: no learner and no loop may read it; plurality is kept but is not relied on as the cure. The law is grade A as a widely corroborated regularity; the paper's own evidence is, in its author's words, largely anecdotal. |
| A | Denney, Pai & Whiteside (2015) "Formal Foundations for Hierarchical Safety Cases", HASE 2015 (NASA Ames) | *"GSN also provides a graphical '◇' annotation to indicate undeveloped (i.e., incomplete) elements."* | UNDEVELOPED is a third state distinct from FAILED, in a formal assurance-case semantics: **UNMEASURED is a lawful reading and never converts to NOT_MET.** |
| A | Nosek, Ebersole, DeHaven & Mellor (2018) "The preregistration revolution", *PNAS* 115(11):2600–2606, abstract | *"Preregistration distinguishes analyses and outcomes that result from predictions from those that result from postdictions."* | The scorer's MET criteria are fixed in code BEFORE the first scoring, versioned (`CRITERIA_VERSION` on every history row), and changed only by a dated act; this note's section 5 pre-registers the gate's expected results. |
| B | U.S. DoD, USD(R&E), *Technology Readiness Assessment Guidebook*, Feb 2025, pp.35, 40, 12 — authoritative practitioner guidance, not peer-reviewed, sells nothing | *"The TRA team may determine that a TRL rating cannot be assigned because the fidelity of the test article or test environment is insufficient and information and test results are inconclusive."* — *"TRAs are snapshots ... experts generally agree that it can range from 1 to 6 months."* — *"it is not enough to conduct only one or a few demonstrations under only the most favorable conditions"* | (1) A rating that CANNOT BE ASSIGNED is a named outcome, not a fail. (2) Every reading carries the record's own date and a SHELF LIFE; a reading past it is not carried as current. (3) Per-element ratings, never averaged. |
| B | Kujawski, E. (2010) "The trouble with the System Readiness Level (SRL) index", NDIA SE Conference, slides 10, 14 — conference slides | *"multiplying ordinal scale is not an 'admissible transformation.'"* | No arithmetic over readings: no score, no tally, no weighted index. The milestone verdict is NON-COMPENSATORY (one unmet measure is not offset by six met). |
| B | Strathern, M. (1997) "Improving ratings: audit in the British University system", *European Review* 5(3), p.308 — peer-reviewed essay, interpretive | *"When a measure becomes a target, it ceases to be a good measure."* | Same implication as Campbell; recorded as the formulation the estate's own template cites. |
| B | Manheim & Garrabrant (2018/2019) "Categorizing Variants of Goodhart's Law", arXiv:1803.04585v4, p.2 — self-published taxonomy, no empirical test | Regressional Goodhart *"can not be avoided"*; *"Use of multiple metrics and restrictions follows similar dynamics."* | Plural measures and a negative clause REDUCE but do not remove the pressure; the remaining defence is that nothing optimises against the readout. |
| B | Cooper & Edgett (2007) "Stage-Gate and the Critical Success Factors for New Product Development", *BPTrends*, p.5 — **the practitioner is selling** (Stage-Gate Inc., the trademarked process) | gate criteria *"can include must-meet (mandatory) as well as should-meet (desirable) criteria"*; *"gate decisions are made with incomplete information"* | All seven measures are must-meet (§41 calls them "mandatory exit evidence"). The Go decision on incomplete information is a GOVERNANCE act the scorer must not pre-empt: the scorer reports evidence, Hussain declares exit. |

**THE SOURCE THAT ARGUES THE OTHER WAY.** Sethi, R. & Iqbal, Z. (2008)
"Stage-Gate Controls, Learning Failure, and Adverse Effect on Novel New
Products", *Journal of Marketing* 72(1):118–134 — grade A− (peer-reviewed; one
cross-sectional survey of 120 projects, not replicated). Abstract, verbatim:
*"repeated application of strictly enforced and objective evaluation criteria
for improved control makes projects more inflexible. Gate conditionality does
not mitigate the adverse effect of gate review criteria. Project inflexibility
leads to learning failure"*. **It is taken seriously, not merely cited:** the
mechanism they measure is the gate DECIDING (go/kill applied repeatedly). So
this scorer is orchestrate-only — it refuses nothing, gates nothing, freezes
nothing, and no loop reads it — and its receipt colour reflects only whether
the SCORER could read every measure, never the distance itself, so a long
Stage-1 does not become a nightly alarm that pushes work toward the measures.

**CITED AND NOT QUOTED** (let them shape nothing): GAO-20-48G (403 from
gao.gov; the DoD guidebook above defers to it); the GSN Community Standard v3
(gated download); Cooper 1990 and 2008 (paywalled); Olechowski et al. 2020
body text (abstract only).

## 2. Where the sources disagree with the plan, and what was done

1. **Scoring at all invites corruption (Campbell).** Not dismissed. Answered
   by the firewall (a test that derives every reader of the module and the
   store and refuses any outside the declared set), and by refusing to print
   a tally. Residual risk stays: pre-registered below as an E-grade watch.
2. **A per-measure readout still gets counted (Kujawski).** The receipt and
   the CLI print ROWS only; a test asserts no "N of 7" form appears in what
   the scorer emits. The milestone line is words: exit evidence COMPLETE or
   INCOMPLETE.
3. **DoD admits simulation for lower readiness levels.** Consistent with the
   negative clause, which binds at EXIT: *"not on simulation/replay evidence
   alone"*. So the mode rule is applied at the milestone (at least one MET
   reading must rest on paper-or-better evidence) and per measure only where
   the measure's own words name the mode (measure 3, "repeatable PAPER
   outcome"; measure 5, real decisions by a user). Measure 4's own criterion
   — the §46 scenario gate — is simulation by construction and is admissible
   for that measure.
4. **DoD requires evaluator judgement for evidence that fails the literal
   definition.** A scorer cannot judge "value proposition supported" or
   "reliance signal". Those measures (1, 5, 6) read UNMEASURED until §42's
   pre-registered comparison exists — §42's own words, *"Pre-register the
   user problem, decision, baseline, expected value and success/failure
   criteria"*, make the criterion Hussain's, not this build's.

## 3. Reconciliation — code, vault, research

| Measure | The vault (what was ruled) | The code / store (what runs) | The research | Reconciled reading |
|---|---|---|---|---|
| 1 value proposition | §5: *"more reliable ... than the current manual process and credible simple baselines"*; §42 pre-registration | No §42 instrument anywhere; `data/health/findings.jsonl` carries F-VAULT-ARCH-S42 *"cited by no code, no test and no register package"* | DoD: judgement; Nosek: the criterion must precede the evidence | UNMEASURED — no instrument. The vault's intent is unbuilt, not stale. |
| 2 evidence + PRL trail | §25: a run without a prior registered prediction *"is NOT ADMISSIBLE as evidence"* | `data/loop_state/bg_predictions.jsonl` (replay, creation cells); paper seam `adaptive_apex/testing/g3_resolution.py`, record `data/forward/g3_resolutions.jsonl` absent because no strategy has reached its 63-period horizon | GSN: undeveloped ≠ failed | Replay admissibility is MEASURABLE (a violation is a NOT_MET); the paper half is AWAITING its horizon — unmeasured, with the distance. |
| 3 repeatable paper outcome | T-R3's 30-fill floor, pooled per family+venue (T-R12), ratified spec v3 | `data/tester/t2_status.json` `exchange_rates[*].paper_n` | DoD p.12: one favourable demonstration is not enough | Below the floor the gate cannot evaluate: UNMEASURED with n of 30 — never NOT_MET (R4 clause (c)). |
| 4 precision + value-weighted recall | M14 DoD: the §46 gate verdict, ≥300-labelled-positive ground truth, owner-ratified value function | `artifacts/gate/m14_gate_run_2026-08-08.json` `gate.passed: false` | — | NOT_MET on a measured gate run; the only measured fail of the seven. |
| 5 reliance / adoption | §42: *"Test willingness to rely ... only after evidence is available"* | No record | DoD: judgement | UNMEASURED — no instrument, and §42 orders it AFTER evidence exists. |
| 6 continuation economics | §42: *"Continue only where improvement exceeds implementation, complexity and governance cost"* | Per-trade economics only (`runtime/economics.py`); no programme-level record | — | UNMEASURED — no instrument. |
| 7 scored adaptation-proposal record | D7 §4: TWO Stage-1 classes — *"Regime thresholds, volatility-conditioned sizing, signal decay"* and *"Universe and eligibility responses"* | `data/loop_state/bg_proposals.jsonl`; generator `adaptive_apex/research/shadow_proposals.py` raises only the universe response, only on funnel starvation; no generator for the first class anywhere outside the scenario harness | — | UNMEASURED: the universe class has had no occasion (every sweep declined, funnel FLOWING); the regime/sizing/decay class has no instrument. **A disagreement between owners (R4 (a)) and the finding: D7 rules two classes testable, the code can propose in one.** |

## 4. Design decisions (engineering, self-resolved under the 2026-10-01 delegation, provisional until Hussain confirms)

- **R-F53-1 — three states, and what each requires.** MET only where a
  RATIFIED or provisional-and-declared criterion is satisfied on admissible
  evidence; NOT_MET only where a criterion was EVALUATED on admissible
  evidence and failed; UNMEASURED otherwise, always with a reason class
  (`NO_INSTRUMENT`, `NO_RECORD`, `BELOW_FLOOR`, `AWAITING_HORIZON`,
  `NO_OCCASION`, `STALE`, `POSTDATES_RUN`, `READER_ERROR`). Basis: R4 clause
  (c), Denney et al. (A), DoD Option 3 (B).
- **R-F53-2 — shelf life 90 days, chosen a priori.** DoD's experts give 1–6
  months; 90 days is one quarter, the same cadence as `g3_resolution`'s
  63-period horizon. A reading whose record is older becomes UNMEASURED
  `STALE`, carrying the last reading beside it.
- **R-F53-3 — the operational MET criteria for measures 2, 3 and 7**,
  derived from ratified text, never from the evidence (they are written
  before the first scoring): 2 — zero resolved creation predictions without
  a prior registration AND every paper strategy past the g3 horizon carries a
  resolution row, at least one; 3 — a family+venue pool at or above T-R3's 30
  with a strategy in it promoted past T1 by the full gate (T-R7: *"promote
  only on the full gate"*); 7 — at least one SCORED proposal in EACH of D7
  §4's two Stage-1 classes. Measure 4's criterion is M14's own and is not
  this build's. Measures 1, 5, 6 get none: §42 makes their criteria the
  owner's pre-registration.
- **The milestone line is non-compensatory and never a number.** COMPLETE
  only when all seven read MET and at least one MET rests on paper-or-better
  evidence; otherwise INCOMPLETE, with the rows. Declaring the stage exited
  stays Hussain's.

**Checked before adopting:** reused holdout — none (the scorer reads
records; it fits nothing); hindsight labels — the criteria are fixed before
the first scoring and versioned; small N per cell — the floors are the
estate's ruled floors (T-R3), not chosen here, and below a floor the reading
is UNMEASURED; uncounted trials — no selection happens; cost differences — no
cost figure is read; a settled ruling it re-opens — none: the measures, the
template and the firewall are ratified and untouched, and the scorer adds no
authority (H38a orchestrate-only); an existing module it duplicates —
`double_loop.done_measure_findings` validates the template and is kept as
it is; `milestone_relevance.py` declares the bottleneck and is not
re-declared.

## 5. Pre-registered expectations for the simulation (written before it ran)

`scripts/mc_f53_milestone_score.py` builds planted estates whose truth is
fixed by construction and read by an ORACLE that never calls the scorer.
Expected: the real scorer agrees with the oracle on every world; each of
five plants — absence-as-fail, simulation-alone-MET, lookahead past
`run_on`, no shelf life, compensatory tally — disagrees on a non-trivial
share and is caught; two fixed runs byte-identical.

On the live estate, expected on 2026-10-08: no measure MET; measure 4
NOT_MET; the other six UNMEASURED.

**E-grade, pre-registered as a watch, not built:** if the readout changes
behaviour (Campbell), the scored records change SHAPE without their scores
moving — e.g. `bg_proposals.jsonl` `raised` rising with `skill` flat. Read at
the first quarterly review after go-live.

## 6. Results

**Agreement:** the three legs agree on the mechanism. The graded sources
(Denney et al. A, DoD B) say an unassessable element is its own state; the
measurement on our own stores shows six of the seven measures are exactly
that — absent instruments, a sample below T-R3's floor, a horizon not yet
reached — and one is a measured fail; the simulation
(`scripts/mc_f53_milestone_score.py`) shows a scorer that drops the
distinction disagrees with the truth. They DISAGREE with the ledger's
2026-09-17 figure in KIND, not in outcome: nothing is met, but "0 of 7 met"
read six unmeasured measures as unmet. Figures below.

**Simulation (grade D, this estate's own; seeds 20261008, 20261009 fixed,
20261010 fresh; 200 worlds each).** The real scorer disagreed with the oracle
on **0** planted estates and **0** generated verdict worlds. Plants, caught on
EVERY seed: absence_as_fail 200/200 per seed; lookahead 178–186; no_shelf_life
37–40; sim_alone 67; compensatory 113–118. Two fixed-seed runs wrote a
byte-identical artifact (`artifacts/mc_f53_milestone_score.json`).
Pre-registered expectation (section 5): met.

**The gate's own first version was too weak, found by break-testing it.**
`sim_alone` was caught on 1 world and 0 worlds of the two fixed seeds — the
generator almost never drew all-MET on sub-paper modes ((3/7)^7 ≈ 0.3%) — and
the judge summed seeds, so a single fresh seed could have passed it by luck.
Now the verdict worlds are drawn in thirds and a plant must be caught on
every seed. And measure 7's universe-class paths were never reached by the
oracle, because the missing class-1 generator dominated every world: the
class→generator map became a module function (`proposal_generators`) and
half the worlds give both classes a generator. Each repair counted as a trial.

**Measured on the live estate (grade D).** 2026-10-08: measure 4 NOT_MET (gate
run 2026-08-08: *"PER-SCENARIO FLOOR: 2 scenario(s) below 60% … E2-3, E2-4"*,
*"effective N 35.0 < 80"*); measure 2 UNMEASURED AWAITING_HORIZON (replay half
admissible, 19,053 resolved creation predictions, every one registered before
its run; furthest paper strategy S-BG-7903 at 24 of 63 periods); measure 3
UNMEASURED BELOW_FLOOR (largest pooled paper n 4 of 30, stretch_reversion|ibkr);
measure 7 UNMEASURED NO_INSTRUMENT (class 1 has no generator; class 2: 0
raised in 21 sweeps, *"funnel FLOWING: no starvation to respond to"*);
measures 1, 5, 6 UNMEASURED NO_INSTRUMENT. Replayed as of 2026-09-17 — the
day of addendum 288's tally — the scorer reads measure 4 NOT_MET and the other
six UNMEASURED: no MET then either, so the tally's OUTCOME stands and its KIND
does not.

**Its own audit caught its author on the first live run.** The measure-7
reader was keyed on "scored adaptation-proposal record"; the contract says
"…for the testable classes". The receipt read AMBER with both halves named —
no reader for the contract's wording, an orphan reader beside it. Fixed; the
note stays in the code.

**A finding the build did not set out to make (R4 (a), logged as CL-168).**
D7 §4 grades two classes Stage-1 testable; `research/shadow_proposals.py`
reads D7 as grading one. No mechanism can produce measure 7's evidence for
the first class, so that distance never closes until a generator exists.

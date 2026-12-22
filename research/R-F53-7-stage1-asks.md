# R-F53-7 — the seven ruling asks that hold F53-MILESTONE-UNSCORED (hand #7), four steps in one note

Session A1, worktree wt-A1, 2026-12-21. Hand F53-MILESTONE-UNSCORED #7 (batch B-2026-12-18, Hussain
"approved"; handed by the dispatcher at A1's F277 close submit). The claim at build start was REFUSED
because seven rows wait on rulings: CL-1123, CL-1125, CL-1159, CL-1182, CL-1219, CL-1227, CL-1253
(`tools/fold_claim.py claim`, 2026-12-21 ~21:15Z). This note carries the four steps for all seven asks
so the cluster can be built PROVISIONAL (ledger 0766b79b). The asks are named R-CL1123-1, R-CL1125-1,
R-CL1159-1, R-CL1182-1, R-CL1219-1, R-CL1227-1 and R-CL1253-1. None is a Sharia, live-order-or-money or
F203 row: each one changes how a Stage-1 HEALTH measure reads, and none moves an order or capital.

Prior research read first (R2, the record before the ask):
- `research/R-F53-S1-breadth.md` (A10, 2026-11-18) §§2, 7-10: the S1-1 READ RULE, four steps done, the
  recommendation moved from O3 (anytime-valid) to O5 (group-sequential, K = 12 windows). A ledger grep
  for that ask's disposition (Pocock, 2.3371, "S1-1 read") finds NO ruling. CL-1159 is the same
  question seen from the power side, so this note BUILDS ON that study and does not re-run it as new.
- `research/R-F53-cl740-745-746-747.md` §C (A10): S1-1/S1-5/S1-6's provisional choices P1-P5.
- `research/R-CL1262-external-intake-four-steps.md` names CL-1182 only in passing.

## Route (R4), per row

Each claim is the row's own text in vault `05-build/open-items.md`; each was routed through the seven
steps by its auditor, and re-read here at a3675087 (live head) and the live stores.

1. **Cached data first.** Measured below ("Measured on this tree").
2. **The failing thing's own docstring.** `s42_instruments.py` says S1-6 is "the lower bound of S1-1's
   improvement over the better comparator, at the deployed capital" (CL-1122/1182 rest on "deployed");
   `milestone_score.read_stage1_gate` says "M14's definition of done IS the §46 gate verdict, on a
   ground-truth set of >= 300 labelled positives" (CL-1123); `containment.py` says `FLOOR_N = 30` is
   "T-R3's own fill floor" and its result "provisional" until "the ruling that makes containment THE
   gate" (CL-1125).
3. **Provenance and its scope.** The 63-period window is RULED (334496a8) but nothing states the excess
   it was sized to detect (CL-1159, clause (c): a ruled figure explains its existence, not its power).
   T-R8's 0.5 is RULED for the T1 running score (`t1_paper.py` lines 107-112), silent on S1-6 (CL-1182).
   S1-6's £100 is Hussain's statement (513b23c6), scoped "we only pay for eodhd" (CL-1219).
4. **Who consumes.** All seven feed `milestone_score.score` → `HC.milestone.stage_exit` → the Stage-1
   exit verdict.
5. **The store of what happened.** `data/health/s42_asks.jsonl` does not exist (0 asks); the 2026-12-18
   gate run fails; t2 own fills top out at 9.
6. **The ledger.** No disposition for any of the seven, nor for A10's S1-1 read-rule ask.
7. **External research.** Step 2.

Clause (a) is the finding for CL-1182 (T-R8 vs par) and CL-1253 (§46.3 text vs code).

## Differential

- **G-a: the measures are wrong in code** (a bug engineering fixes alone) — true for the 17 mechanical
  rows of this hand, NOT for these seven: each of the seven is a choice between two ruled or rulable
  readings, and the code faithfully implements one of them.
- **G-b: the criteria are under-specified** (the ruling never said which count, which rate, which
  witness, what power) — this is what separates the seven: every one has two defensible readings with
  different verdicts. Evidence: CL-1253's 81.82 vs 66.82; CL-1182's LOW vs LOW/2; CL-1125's 9-of-30 own
  vs 12-of-30 pooled; CL-1159's 0.061 power at IR 1.
- **G-c: Stage 1 is unreachable by construction** — partly true: CL-1123 (§46.7 NOT SATISFIABLE at the
  registered point) is structural, not a reading.

## Gap

What is missing: a RULED reading for seven Stage-1 criteria that currently admit two. What the system
does today in its absence: it scores the reading the code happens to hold, so the Stage-1 exit verdict
silently depends on engineering's choice in seven places, four of them in the direction of NOT_MET
(1123, 1125, 1159, 1227 by absence) and two in the direction of MET (1182 par, 1219 omitted cost).

## Classification

Health-measure criteria. Not money, not a venue order, not the universe, not compliance. Two touch the
architecture (CL-1123 §46.7, CL-1253 §46.3): their recommendations name the §46.3 repair route or the
§51 route and this note does NOT amend the architecture. The figures this note proposes are new numbers
in a HEALTH path, not a decision path that moves capital; each is put to Hussain.

## Pre-mortem

Assume in a month these rulings proved wrong. Why? (1) The power study (CL-1159) used i.i.d. normal
excess and the real book is fat-tailed, so a group-sequential constant calibrated on normal data
leaks false MET. (2) The ask witness (CL-1227) admitted git dates that bound the ask only from below, so
"time to decide" read long and S1-5 read NOT_MET on a reliant owner. (3) T-R8's 0.5 (CL-1182) was
measured by the first pilot at, say, 0.9, and S1-6 had been halving a real improvement. (4) The meter
(CL-1219) counted notional USD the subscription does not charge. Each has a guard in step 3.

## Measured on this tree

Live stores read-only at `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, code at a3675087, 2026-12-21.

- **CL-1123.** `py -3.14 scripts/size_ground_truth_operating_point.py` (exit 0): registered point
  0.40/0.615/10, ceiling at ANY universe size 130.4 / 68.2 / 24.8 effective positives at ICC 0.092 /
  0.176 / 0.484, all FAIL against 300; "across 45 grid points: CONTINGENT 32 REACHABLE 9 UNREACHABLE 4";
  "every REACHABLE point sits at lower = [0.5]". `data/gate/m14_gate_run_2026-12-18.json`: passed
  False, nominal_n 147, effective_n 66.82, reasons "PER-SCENARIO FLOOR: 2 scenario(s) below 60% —
  §46.5 — E2-3, E2-4" and "effective N 66.8 < 80 — §46.2 (planning ICC 0.4)".
- **CL-1125.** `data/tester/t2_status.json` as_of 2026-12-21, 49 strategies: highest OWN n_fills 9
  (S-BG-0239, pooled 11), then 7 (S-BG-10924, pooled 7), 5 (S-BG-7669, pooled 12). Own fill rates from
  `data/tester/t1_state.jsonl` (sum of trades_this_step over first..last dated row): S-BG-0239 9 fills
  in 108 days = 2.54 a month, S-BG-10924 2.42, S-BG-14325 1.79, S-BG-7669 1.57; n = 15 non-hold
  strategies. At 2.54 a month S-BG-0239 reaches 30 own fills in (30-9)/2.54 = 8.3 months (about
  2027-08-30); a projection, not a measurement.
- **CL-1159.** The audit's measurement (row text) stands: excess sd 0.00992 a period over 89 points,
  power 0.061 at IR 1 for one 63-period window. A10's gate (`research/R-F53-S1-gate/
  mc_s11_read_rule_run1_c7f25d02.log`): over 12 windows, O0 as ruled false-passes 0.470-0.480; O5
  group-sequential 0.044-0.053, power 0.389-0.410 at IR 1.
- **CL-1182.** Arithmetic on `s42_instruments.continuation`: LOW scales linearly in the rate, so at
  0.5 the capital clearing GBP 100 a month doubles. No pilot has measured the ratio (CL-1121).
- **CL-1219.** `config/s42_running_cost.yaml`: one row, GBP 100.0, basis "we only pay for eodhd". The
  audit's census (row text, 2026-12-02..09): 29,505 agent calls, 98.5% on claude-opus-5-5; the phone
  tier's notional USD 24.61. No store records the subscription's invoice figure.
- **CL-1227.** `milestone_score.s42_decisions` on the live root at run_on 2026-12-21: 214 decisions,
  84 inside window 1 (decided 2026-11-17 onward): rulings ACCEPT 32 / UNREAD 40 / CHANGE 1, capital
  ACCEPT 5 / UNREAD 2, adoption UNREAD 4. Timed asks: 0 (`s42_asks.jsonl` absent). A git-witnessed
  bound exists for 60 of the 84: the first commit that ADDED a `research/R-CL<n>-*.md` note for the
  decided row. Decided-minus-note-added lag, days: median 0; 3 negative (-10, -10, -1: the note was
  written after the decision), 7 of 60 above 2 (13, 13, 14, 14, 16, 41, 45, 58).
- **CL-1253.** 147 / 2.2 = 66.82; 180 / 2.2 = 81.82; 176 / 2.2 = 80.00 (python). The gate passes
  `base.nominal_n` (147, the scored count) at `apex_gate.py:159-160`.

**Four-step: step 1 of 4**

**Simulation leg:** scripts/mc_f53_7_stage1_asks.py

**Simulation leg:** scripts/mc_f53_7_round2.py

**Agreement:** code, vault and research agree on R-CL1123-1 (46.7's own text refuses an amendment, the sizing script finds no reachable point at the registered detector) and R-CL1253-1 (code, X07 and the design-effect texts read the scored count; only 46.3's sentence disagrees, a sizing statement). They DISAGREE on R-CL1182-1 (T-R8 rules 0.5, the code read par) and R-CL1159-1 (the ruled window leaks to 0.27 over 12 looks in our simulation; A10's 0.47 was measured on a different year length and comparator). Research could not settle R-CL1219-1 or R-CL1125-1: both are his facts.

## 1. Step 1 — break every option alone, on our stores

### 1.1 R-CL1123-1 — measure 4's route through §46.7

- **O1 keep (UNMEASURED until a ground truth exists).** Breaks: the store shows no ground truth can
  exist at the registered point at ANY universe size (ceiling 130.4 < 300 at the best ICC), so
  UNMEASURED is permanent and Stage 1 can never exit. The reading's detail says "has no store", which
  hides that the store is unbuildable.
- **O2 register a REACHABLE operating point.** Breaks: all 9 REACHABLE points sit at lower 0.5, which
  addendum 37 called "stopped being a breadth thrust in any meaningful sense"; it changes the detector
  to reach the floor, the act §46.7 forbids in spirit (choose the point for its countability).
- **O3 a different ground-truth source** (labelled positives not from S023: pooled events of another
  detector, or planted positives). Breaks: planted positives measure recall against what we planted
  (circular, the gate already runs in SIMULATION mode); another detector's events are not this
  detector's ground truth. No store holds such a set today.
- **O4 contract: measure 4 is the §46 gate verdict alone**, with the ground-truth/recall clause moved
  to R-001's edge validation (Stage 2), by the §51 route. Breaks: drops a §46.7 requirement M14 names;
  re-opens addendum 41 (the effective-count ruling) only by scope, not by figure. On the store: measure
  4 would read NOT_MET today on the 2026-12-18 run (gate fails §46.5 and §46.2), so it does not turn
  green by the change.

### 1.2 R-CL1125-1 — which floor binds measure 3

- **O1 own-fill floor (containment `FLOOR_N = 30`, as the T2 gate runs).** Breaks: at the measured
  best rate (2.54 a month) the earliest strategy reaches 30 about 2027-08; buy-and-hold legs (one fill)
  never do (V-605). Pooling, which T-R12 ruled, buys nothing at the gate.
- **O2 pooled floor (T-R3 pooled per T-R12, as the scorer's text reads).** Breaks: the scorer still
  requires a PROMOTED state, which only the T2 gate (own floor) grants, so O2 changes the distance line
  and not the verdict unless containment itself pools; containment pooling is a gate change (§46.3/§51
  not engaged, but T-R3/T-R12's own owner is).
- **O3 report both, own binding** (no criterion change; the distance names the binding count).
  Breaks: none on the verdict; it only makes the wait honest. It leaves the owner question (is the
  provisional containment floor THE exit requirement) unanswered.

### 1.3 R-CL1159-1 — S1-1's power

- **O0 as ruled (one window, lower 95% > 0, read every window).** Breaks: power 0.061 at IR 1 per
  window; read repeatedly it false-passes 0.47 over 12 windows (A10's gate) — weak AND leaky.
- **O1 one look at a fixed end (window K).** Breaks: power 0.52-0.55 at IR 1 at year 3, but no MET
  before then.
- **O3 anytime-valid boundary.** Breaks: false pass 0.006-0.009, power 0.14-0.15 at IR 1 by window 12.
- **O5 group-sequential, K = 12, Pocock constant 2.3371.** Breaks: false pass 0.044-0.053, power
  0.39-0.41 at IR 1; K must be fixed; normal-model calibration.
- **O6 lengthen the window (126 or 252 periods), one look each.** Breaks: power at IR 1 rises with
  sqrt(n) (analytic, Phi(0.0523 x sqrt(n) - 1.96) at IR 1 over 365 periods a year: 0.061 at 63,
  0.085 at 126, 0.129 at 252), still low, and the
  first reading moves to mid-2027 or later; repeated reads still leak.

### 1.4 R-CL1182-1 — the paper-to-live rate in S1-6

- **O1 par (as built).** Breaks: contradicts T-R8, the one ruled rate for a paper pound; the more
  favourable owner wins by default (clause (a)).
- **O2 T-R8's 0.5 until a pilot measures it**, read through `exchange_rate_wire` (the rate's owner),
  so a measured ratio replaces it without touching S1-6. Breaks: halves LOW; doubles the capital that
  clears GBP 100; if the true ratio is near 1 it understates.
- **O3 S1-6 UNMEASURED until a pilot measures the ratio.** Breaks: S1-6 cannot read MET before a live
  pilot, which ties a Stage-1 exit measure to a Stage-2 act.

### 1.5 R-CL1219-1 — what S1-6's running cost includes

- **O1 keep GBP 100 (EODHD only), his statement.** Breaks: the store shows the estate is run by about
  15 concurrent agent sessions; a continuation test that omits the cost of running the estate can read
  MET while the estate costs more than it earns.
- **O2 add the agent subscription at its INVOICE figure** (a dated row in `config/s42_running_cost.yaml`,
  his figure). Breaks: the figure is his fact; no store holds it.
- **O3 add a METERED notional compute cost** (tokens x list price). Breaks: a subscription is not
  billed per token; the notional USD overstates by an unknown factor (the phone tier's cost_usd is "the
  CLI's notional price, not an invoice", row text).

### 1.6 R-CL1227-1 — asks before the first recording

- **O1 back-filled asks count as written.** Breaks: an ask written today with a past date is
  indistinguishable from a contemporaneous one; known-at discipline (§25) is broken.
- **O2 window 1 is UNMEASURED for S1-5.** Breaks: moves the earliest Stage-1 exit to the end of window
  2 (about 2027-03 on the row's projection) though 60 of 84 decisions carry git evidence of when the
  ask existed.
- **O3 git-witnessed bound only.** An ask's date is the first commit that carried it (its four-step
  note added); that bounds the ask from BELOW, so time-to-decide is over-stated, a bias toward NOT_MET.
  Breaks: 3 of 60 notes post-date their decision (lag negative: no bound, drop them); 24 of 84 have no
  note; median measured lag 0 days, so the bias is not large on this store.

### 1.7 R-CL1253-1 — which count §46.3's effective N reads

- **O1 the scored count (as the code, X07 and §46.5 read it).** Breaks: 147/2.2 = 66.82 fails today;
  §46.3's own sentence says the opposite.
- **O2 the registered size (as §46.3's sentence reads).** Breaks: coverage would count scenarios that
  were never scored (33 unscored, CL-1172); the floor would pass on scenarios with no result, which is
  what an effective-N floor exists to prevent. And 46.2 says 176, 46.3 says 180: the "registered size"
  is not even one number.
- **O3 report both, gate on scored.** Same verdict as O1; the second figure explains the gap.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted from full text

External sources were fetched by a research-leg agent on 2026-12-21. Its fetch limits, stated: no PDF
text could be read (FDA 2018 Q&A, MHRA 2018 guide, Lan-DeMets scan), PMC/SSRN/Wiley returned 403, and
quotes were capped at 125 characters. Our own governing texts were read in full from the vault and code.
A source marked ABSTRACT or SECONDARY below is NOT USED to decide anything; it is listed so the next
reader knows it was looked for.

| # | Source | Grade | Read | Quote | Bears on |
|---|---|---|---|---|---|
| V1 | ARCH-06 §46.7, vault `01-architecture/S46-probability-and-stress-assessment.md` | governing text | full | "Where the bound shows a detector cannot reach 300 effective positives at any universe size, the clauses are not satisfiable by that detector. That is a finding about the detector and shall be recorded as one. It is not grounds for amending this section." | 1123 O4 |
| V2 | ARCH-06 §46.3, same note, line 79 | governing text | full | "The register is sized at 180 scenarios in 46 families, and the gate's effective count is computed from it; a register that falls below that size cannot satisfy 46.5 whatever the verdicts." | 1253 |
| V3 | same note, line 179 | governing text | full | "The binding costs are coverage - 176 scenarios scored, each requiring the system to expose a channel through which its stressor can be applied" | 1253 (a second size) |
| V4 | `adaptive_apex/testing/t1_paper.py` `EXCHANGE_RATE_RULING` | ruled (addendum 142) | full | "T-R8 ... paper provisionally 0.5 of live until the first pilot measures the ratio" | 1182 |
| V5 | `config/s42_running_cost.yaml` basis (ledger note 513b23c6) | his statement | full | "monthly cost we only pay for eodhd which is 100 GBP a month" | 1219 |
| V6 | `adaptive_apex/testing/containment.py` | provisional by its own text | full | "the ruling that makes containment THE gate is requested when real paper dispersion exists (addendum 295) — until then this result is provisional" | 1125 |
| T1 | Howard, Ramdas, McAuliffe & Sekhon 2021, *Annals of Statistics*, https://ar5iv.labs.arxiv.org/html/1810.08240 (quoted by A10, `research/R-F53-S1-breadth.md` §7, full text) | A | full | "A confidence sequence is a sequence of confidence intervals that is uniformly valid over an unbounded time horizon." | 1159 O3 |
| G1 | gsDesign technical manual, keaven.github.io/gsd-tech-manual/testing.html | B-like: open-source manual, nothing sold, not peer-reviewed | full | "Thus, we are testing 5 times at a nominal 0.025 level at five equally spaced analyses." / "At 5 equally-spaced analyses, this increases to 0.071, nearly triple the nominal level used for testing at each analysis." | 1159 O0 leak |
| G2 | Lan & DeMets 1983, *Biometrika* 70(3) | A | ABSTRACT, NOT USED | "These methods require that the total number of decision times be specified in advance." | 1159 O5 (K fixed) |
| G3 | Pocock 1977, *Biometrika* 64(2) | A | ABSTRACT, NOT USED | "The design problem of determining the required size and number of groups is also considered." | 1159 O5 |
| G4 | de Heide & Grünwald, https://ar5iv.labs.arxiv.org/html/1708.08278 | E: preprint as fetched | full (first 100k chars) | "resilience to optional stopping can break down" | **the other way**: whether looks must be fixed at all (Bayesian view; not a type-I claim) |
| M1 | MHRA Inspectorate blog, "GMP data integrity: a new look at an old topic, part 2" (2015), https://mhrainspectorate.blog.gov.uk/2015/07/14/good-manufacturing-practice-gmp-data-integrity-a-new-look-at-an-old-topic-part-2/ | A: the regulator's own inspectorate | full | "removes the need for staff to use loose scraps of paper, / or their memory, to retain information for retrospective completion in the official record." / "may result in an incentive for staff to 'back date' the time / of the check" | 1227 O1 |
| M2 | FDA Law Blog (Hyman Phelps) 2018, quoting MHRA 2018 | SECONDARY, NOT USED | secondary | "it is accepted that this countersigning step will be retrospective." | **the other way**: one retrospective step is tolerated (1227 O3) |
| M3 | FDA Data Integrity Q&A 2018 | A | NOT READ (PDF), NOT USED | — | 1227 |
| K1 | Galili et al., "Design effect", WikiJournal of Science, https://en.wikiversity.org/wiki/WikiJournal_of_Science/Design_effect | A-: peer-reviewed, not replicated | full (100k of 130k chars) | "defined by Kish in 1965, is calculated by dividing the original sample size by the design effect." / "Deff may be used when planning a future data collection" | 1253 (both uses exist) |
| K2 | Sarig et al. (Meta) "balance", https://arxiv.org/html/2307.06024v2 | B-like: vendor documents its own free tool | full | Kish's deff is "a widely known and commonly used design effect measure for the potential impact that weights might have" (built from each sampled unit's weight: the realised sample) | 1253 O1 |
| K3 | ESS Round 3 sampling guidelines | A-ish | NOT READ (snippet), NOT USED | "n_net=n_eff*DEFF=1,500*DEFF" | **the other way**: a PLANNED n_eff (1253 O2's reading) |
| P1 | Perold 1988, JPM, "The implementation shortfall: paper versus reality" | A | NOT REACHED, NOT USED | — | 1182 |
| P2 | Frazzini, Israel & Moskowitz, "Trading Costs of Asset Pricing Anomalies", AQR | B: AQR runs money in these styles | ABSTRACT, NOT USED | "our trading cost estimates are many times smaller ... than those claimed in the literature" | **the other way** on 1182: the paper-to-live gap may be small at scale |
| P3 | Arnott, Wu & Kalesnik 2017, Research Affiliates | B: sells factor indices | SECONDARY, NOT USED | "the culprit appears to be the real-world costs of implementation." | 1182 |

### 2.1 What the sources settle at each break

- **R-CL1123-1.** V1 decides it: O4 (amend the measure because the detector cannot reach the floor) is
  the exact act §46.7 says the finding is "not grounds for". The governing route is to record the
  finding ABOUT THE DETECTOR and give M14 a detector that can reach 300 effective positives, whose
  construction method is registered before any run (M14 build step 2, milestone-plan). O2 (a REACHABLE
  point at lower 0.5) is a different detector in name only (addendum 37). O1's detail text hides V1's
  finding: the reading should say NOT SATISFIABLE BY THIS DETECTOR, not "no store".
- **R-CL1125-1.** V6: the own-fill floor is provisional by its own text, awaiting the ruling "that
  makes containment THE gate". No external source settles which floor an exit uses; it is an owner
  question. O3 (report the binding count) is engineering's either way.
- **R-CL1159-1.** G1 (B-like, full text) confirms O0's leak by the arithmetic A10 measured (5 looks
  at 0.025 one-sided → 0.071; 12 looks at 63 periods → 0.47 measured). ~~G2 and G3 (A, abstract only,
  NOT USED) say K is fixed in group-sequential designs;~~ *(struck 2026-12-22, addendum 1833: see §9)* T1 (A) offers the anytime-valid alternative.
  G4 argues looks need not be fixed under a subjective Bayesian reading; it makes no type-I claim, so
  it does not reach a 5% false-pass criterion. The decision stands on T1 + G1 + A10's D measurement.
- **R-CL1182-1.** No external source was reached in full text; the decision rests on V4 alone (a
  ruled owner) and R4 clause (a). P2 (abstract, the other way) is a reason to MEASURE the ratio early,
  not to assume par.
- **R-CL1219-1.** V5 is his own statement and scopes the figure to subscriptions "we pay"; whether
  the agent subscription is in it is his fact. No source can supply the figure.
- **R-CL1227-1.** M1 (A, full) names back-dating as the failure a retrospective record invites, so O1
  is out. M2 (secondary, the other way) shows a regulator tolerating one retrospective step, which is
  O3's shape: a later record admitted on an independent witness. M3 was not read.
- **R-CL1253-1.** K1 and K2 (full): n_eff divides "the sample size" by deff; K2's construction is on
  the realised units, which is O1 (the scored count). K3 (not read, the other way) shows a PLANNED
  n_eff exists as a design target, which is how §46.3's "the effective count this size yields" reads:
  a sizing statement, not the gate's coverage test. That reading reconciles V2 with the code: §46.3
  sizes the register; §46.2/§46.5 test coverage on what was scored. Line 179's 176 is a stale count
  (the register was re-sized to 180 on 2026-08-14 by V2's own bracket).

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation

### 3.1 R-CL1123-1 — RECOMMENDATION: record the finding about the detector; M14 needs a detector that can reach the floor

Measure 4 stays UNMEASURED, and its reading says WHY in §46.7's own words: NOT SATISFIABLE BY THIS
DETECTOR at the registered point (ceiling 130.4 effective positives at the best measured ICC), not "no
store". The route to MET is M14 build step 2 with a detector whose positives can reach 300 effective,
its ground-truth construction registered before any run. **Which detector is Hussain's**; O4 is refused
by V1, O2 is refused by addendum 37. Reason: it is the only option the governing text allows.
Provisional build: the reading's detail cites the sizing finding; no criterion moves.

### 3.2 R-CL1125-1 — RECOMMENDATION: the own-fill floor binds as built; the distance reports it

Measure 3 waits on the T2 gate, and the T2 gate's condition (c) applies `FLOOR_N = 30` on the
strategy's OWN fills, so the honest distance is the leading strategy's own count (9 of 30 today, about
8 months at its measured 2.54 fills a month). Whether that provisional floor is the intended exit
requirement stays with addendum 295's own trigger ("when real paper dispersion exists"); this note does
not pre-empt it. Reason: no option changes the verdict; only O3 makes the wait true. Provisional build:
the BELOW_FLOOR detail names the binding own count beside the pooled one; no criterion moves.

### 3.3 R-CL1159-1 — RECOMMENDATION: A10's O5 (group-sequential, K = 12 windows), read beside the ruled O0 until he rules

This joins A10's unruled S1-1 read-rule ask rather than raising a second one: one question, one ask.
O5 holds 5% over 12 looks and reaches about 0.40 power at book IR 1 (A10, D); O0 as ruled leaks to
0.47 over 12 looks (A10, D; G1's arithmetic). Refinement here: step 4 re-checks O5 on the SHIPPED
`windows` at the measured sd and at rho 0.2, which A10's run did not cover. **What would change it:**
O5's false pass at rho 0.2 above 0.10 → the recommendation adds a long-run variance (HAC) plug-in
before it is put to him. Provisional build: NONE to the verdict. S1-1's ruled criterion stands; the
reading's detail carries O5's verdict as a second, labelled line.

### 3.4 R-CL1182-1 — RECOMMENDATION: O2, T-R8's rate, read from its owner

S1-6 converts paper excess to pounds at T-R8's rate (0.5) read from `t1_paper.PAPER_WEIGHT`, the
ruled owner, so a pilot's measured ratio replaces it in one place. Reason: R4 clause (a): two owners
disagree; the ruled one governs until he says otherwise, and par is the more favourable reading with no
ruling behind it. Cost: the capital that clears GBP 100 a month doubles. Provisional build, proposed:
the criterion text would move, so the build is to bump CRITERIA_VERSION and pin its fingerprint.

### 3.5 R-CL1219-1 — RECOMMENDATION: O2, his invoice figure as a dated cost row; until then the reading names what it excludes

Ask him for the agent subscription's monthly invoice figure, appended to `config/s42_running_cost.yaml`
with its basis (the file's own append rule). O3's notional token price is not a bill. Until he gives
it, S1-6's detail says the cost is "EODHD only, by his 2026-11-16 statement; agent compute not included".
The meter itself is engineering and not ruling-bound (row text); it is a separate build, not this ask.
Provisional build: the detail line only; no figure is invented.

### 3.6 R-CL1227-1 — RECOMMENDATION: O3, a recorded ask carries its own recording day; a back-dated ask counts only on a witness

Proposed: `record_ask` is to write `recorded_on` (passed in at the edge) beside `asked_on`; today it writes no recording day. An ask whose asked_on is
before its recorded_on counts toward S1-5's median ONLY when it names a witness commit (the git commit
that first carried the ask, a four-step note or a ledger note), and is reported as witnessed. A witness
bounds the ask from below, so the time to decide reads LONGER than true, a bias toward NOT_MET (M1
forbids the other direction). Reason: O2 discards 60 decisions that have evidence; O1 is the back-dating
M1 describes. Provisional build: the record field, the witness rule, and a caller for CL-1124.

### 3.7 R-CL1253-1 — RECOMMENDATION: O1, the scored count governs; §46.3's sentence is repaired by the §46.3 repair route

§46.3's "the effective count this size yields is 180 / 2.2000 = 81.82" is a SIZING statement (what a
fully scored register would yield; K3's planned n_eff), and coverage under §46.2/§46.5 is tested on what
was scored (K2; X07; the code). Line 179's "176 scenarios scored" is stale against V2's 180. The repair
is a wording note through §46.3's own route, put to him. Reason: O2 would let unscored scenarios count
toward a floor that exists to measure coverage. Provisional build: none in code; the code already reads
O1.

## 4. Step 4a — pre-registration (committed before any gate code is written)

**Gate:** `scripts/mc_f53_7_stage1_asks.py`, committed ALONE after this section and before any run.
**Seeds:** fixed 20261221; fresh 7731 (chosen now, before any run); Pocock calibration seed 1221 at
4,000 worlds (IR 0, rho 0). 2,000 worlds a cell.

**Leg A (R-CL1159-1).** AR(1) normal excess, sd 0.00992 a period (the audit's measured sd), book IR
0 / 0.5 / 1 / 2 a year over 365 periods, rho 0 and 0.2, 12 windows of 63. O0 through the SHIPPED
`s42_instruments.windows` (MET if any window's lower > 0); O0-1 window 1 alone; O5 Pocock, one look a
window, constant calibrated on its own seed; O6 one look over 252 periods.
- PLANT A (must be RED): O0 read every window false-passes >= 0.30 at IR 0, rho 0.
- H-A1: O5's false pass at IR 0, rho 0 <= 0.06, on both seeds.
- H-A2: O5's power at IR 1, rho 0 >= O0-1's + 0.20, on both seeds.
- TRIGGER (not a pass/fail): O5's false pass at rho 0.2 > 0.10 on either seed → §3.3's recommendation
  adds a long-run variance plug-in before it is put to him.

**Leg B (R-CL1182-1).** One fixed window through the SHIPPED `continuation`; the equity that turns
it MET, by bisection, at par and at 0.5. H-B: the ratio is 2.000 (to 1e-3). An identity check that the
rate enters LOW linearly and nothing else moves.

**Leg C (R-CL1227-1).** 84 decisions a world (window 1's count); the true lag has median 1, 2 or 4
days; 60 of 84 carry a witness note added a gap (exponential, mean 2 days) BEFORE the ask, 3 of 60
post-date the decision and are dropped (all three proportions measured in step 1, the gap chosen a
priori). The shipped median rule (<= 2 days).
- PLANT C (must be RED): back-filled asks dated the day decided read MET >= 0.90 at a true median of 4.
- H-C1: the witnessed bound reads MET <= 0.05 at a true median of 4, on both seeds.
- Reported, not judged: the witnessed bound's MET rate at true medians 1 and 2 (its cost).

**Verdict rule.** A recommendation stands only if its legs' plants are RED and its H's hold on BOTH
seeds. A failure is recorded and the recommendation is withdrawn or restated, never the criterion.
CL-1123, CL-1125, CL-1219 and CL-1253 move no simulable figure (each is a reading of the record), so
no leg tests them; their evidence is steps 1-3.

## 5. Step 4b — results, round 1, against the pre-registration ae3331a6

Gate `scripts/mc_f53_7_stage1_asks.py` at 58ab1371, committed alone after ae3331a6 and not edited
since. Records `artifacts/gate/mc_f53_7_stage1_asks_seed20261221.json` and `..._seed7731.json`. 2,000
worlds a cell; Pocock constant calibrated on seed 1221: 2.7623.

| cell (rho 0) | O0 any of 12 | O0 window 1 | O5 as registered | O6 one look 252 |
|---|---|---|---|---|
| IR 0 | 0.284 / 0.276 | 0.025 / 0.028 | 0.049 / 0.043 | 0.020 / 0.025 |
| IR 1 | 0.553 / 0.548 | 0.068 / 0.059 | 0.138 / 0.133 | 0.119 / 0.125 |
| IR 2 | 0.829 / 0.827 | 0.123 / 0.142 | 0.308 / 0.323 | 0.371 / 0.406 |
| IR 0, rho 0.2 | 0.520 / 0.509 | 0.056 / 0.057 | **0.166 / 0.143** | 0.055 / 0.054 |

(seed 20261221 / seed 7731)

**Read in the pre-registered order:**

- **PLANT A is NOT RED by its letter** on either seed: O0 read every window false-passes 0.284 and
  0.276, below the 0.30 I registered. The leak is real (11 times the 0.025 one-sided per-window rate,
  and 0.51-0.52 at rho 0.2), but my threshold was taken from A10's 0.47, which was measured at 252
  periods a year with the better-of-two comparator; on cash alone and independent windows the
  arithmetic is 1 - 0.975^12 = 0.26. **A mis-set plant threshold: recorded, not re-scored.**
- **H-A1 HOLDS** on both seeds (0.049, 0.043).
- **H-A2 FAILS** on both seeds: O5's gain over window 1 alone at IR 1 is 0.07, not 0.20. **The cause
  is in the gate, and it is mine:** the registered O5 tests EACH WINDOW ALONE against the constant,
  which is a max-over-independent-windows rule, not a group-sequential test. A group-sequential test
  reads the CUMULATIVE data at each look ~~(Pocock's "repeated significance tests of the accumulated
  data", G3's abstract)~~ *(citation struck 2026-12-22, addendum 1833: see §9; the definition stands on G1's full text)*. So round 1 does not test §3.3's recommendation; it tests a weaker rule.
- **TRIGGER FIRES**: O5's false pass at rho 0.2 is 0.166 and 0.143, above 0.10. Even modest positive
  autocorrelation breaks an i.i.d. sd plug-in. §3.3 must add a long-run variance plug-in.
- **H-B HOLDS**: the capital that clears GBP 100 is GBP 1,182.08 at par and 2,364.16 at 0.5, ratio
  2.000 on the shipped `continuation`.
- **PLANT C is RED** (back-filled asks read MET 1.000 at a true median of 4) and **H-C1 HOLDS** (the
  witnessed bound reads MET 0.000 at a true median of 4). **Its cost, reported:** at a true median of
  1 day the witnessed bound reads MET 0.617 / 0.596, and at a true median of 2 days 0.009 / 0.009. The
  bound is safe and very conservative: with a witness gap of about 2 days (a priori), an owner who
  decides in 2 days reads NOT_MET almost always.

**What moves.** R-CL1182-1 stands (identity). R-CL1227-1 stands with its cost stated in the ask: the
witness rule is for window 1 only, and contemporaneous `record_ask` rows (recorded_on equal to
asked_on) carry the measure from now. R-CL1159-1 is NOT yet evidenced: round 2 tests the cumulative
O5 and a long-run-variance variant, registered before its gate.

## 6. Step 4c — pre-registration, round 2 (R-CL1159-1 only: the cumulative test round 1 did not run)

**Gate:** `scripts/mc_f53_7_round2.py`, committed ALONE after this section and before any run. Same
worlds as round 1 leg A (sd 0.00992, 365 periods a year, 12 looks of 63 periods, rho 0 and 0.2, IR 0 /
0.5 / 1 / 2), seeds 20261221 and 7731 (fixed and fresh), 2,000 worlds a cell; calibration seed 1221,
4,000 worlds at IR 0, rho 0.

- **O0** as ruled, through the shipped `s42_instruments.windows` (any window MET).
- **O5c** cumulative Pocock: at look k the t statistic of ALL excess to date (63k periods), MET at the
  first look above a constant c calibrated so the false pass is 5% at IR 0, rho 0.
- **O5h** the same with a Newey-West long-run sd, lag floor(4 (N/100)^(2/9)) (Newey & West 1994's
  rule of thumb; chosen a priori), its own constant calibrated the same way.

Criteria, on BOTH seeds:
- PLANT A2 (must be RED): O0 false pass at IR 0, rho 0 >= 0.20 (the independence arithmetic is 0.26;
  round 1's 0.30 was mis-set, §5).
- H-A1': O5c false pass at IR 0, rho 0 <= 0.06.
- H-A2': O5c power at IR 1, rho 0 >= O0 window 1's + 0.20.
- H-A3: O5h false pass at IR 0, rho 0.2 <= 0.08.
- Reported: O5h power at IR 1, rho 0 and 0.2.

**Decision rule.** All four hold → §3.3 is restated as O5h (cumulative, long-run sd, K = 12). H-A3
fails → the recommendation carries the measured leak at rho 0.2 into the ask. H-A2' fails → no
sequential rule is recommended over the ruled window, and the ask says the power is not there.

## 7. Step 4d — results, round 2, against the pre-registration 5413d001

Gate `scripts/mc_f53_7_round2.py` at 3e117a8d, committed alone after 5413d001, not edited since. Records
`artifacts/gate/mc_f53_7_round2_seed20261221.json` and `..._seed7731.json`. Constants calibrated on seed
1221: O5c 2.3263, O5h 2.3863.

| cell | O0 any of 12 | O0 window 1 | O5c cumulative | O5h cumulative, long-run sd |
|---|---|---|---|---|
| IR 0, rho 0 | 0.269 / 0.269 | 0.021 / 0.035 | 0.049 / 0.046 | 0.048 / 0.052 |
| IR 1, rho 0 | 0.552 / 0.538 | 0.060 / 0.062 | 0.303 / 0.316 | 0.299 / 0.315 |
| IR 2, rho 0 | 0.838 / 0.818 | 0.136 / 0.133 | 0.801 / 0.771 | 0.797 / 0.761 |
| IR 0, rho 0.2 | 0.499 / 0.507 | 0.054 / 0.060 | 0.121 / 0.124 | **0.067 / 0.061** |
| IR 1, rho 0.2 | 0.751 / 0.731 | 0.106 / 0.104 | 0.408 / 0.385 | 0.264 / 0.263 |

(seed 20261221 / seed 7731)

**Read in the pre-registered order:** PLANT A2 is RED on both seeds (0.269, the ruled rule false-passes
over 12 looks at five times its nominal rate). H-A1' HOLDS (0.049, 0.046). H-A2' HOLDS (O5c gains 0.24
and 0.25 over window 1 alone at IR 1). H-A3 HOLDS (O5h 0.067, 0.061 at rho 0.2, where O5c leaks to
0.12).

**By the decision rule, §3.3 is restated: R-CL1159-1 recommends O5h** — one look per 63-period window,
up to K = 12 (three years), each look on ALL the excess to date with a Newey-West long-run sd, against a
Pocock constant calibrated to 5% over the 12 looks (2.3863 on this model, the round-2 record's c_O5h). Its cost, stated with it: at
book IR 1 it reads MET by year 3 about 30% of the time; at IR 2 about 78%. A10's 0.39-0.41 at IR 1 was
measured at 252 periods a year; the book has a date every calendar day (365), which is why ours is
lower. K and the final date remain his to rule ~~(G2, abstract only: "the total number of decision times be
specified in advance")~~ *(citation struck 2026-12-22, addendum 1833: see §9)*. The ruled O0 is left as the verdict; the PROVISIONAL build adds no reading of
O5h (a new criterion is his to adopt), so nothing in the code moves for R-CL1159-1.

## 8. Part 2 — the hand's remaining code rows (2026-12-22, session A1)

Built at the claim of 2026-12-22 on 62616e1b (PROVISIONAL claim on this note; kept-kind words re-cleared by
amos-assistant 2026-12-22 because addendum 1820's vault cells changed the rows' hash). No figure, threshold
or criterion moves in any of these, so no simulation leg is owed beyond rounds 1 and 2 above.

**Route (R4), each row:** step 2 (the failing thing's own docstring) answered every one, and each is a
contradiction between an owner and its reader (clause (a)):
- CL-1337: `s42_instruments.book_series` docstring, "the two sides always hold the same legs", and nothing
  records which legs left; `milestone_score.s1_1_windows` read MET on the survivors.
- CL-1193: `milestone_score.s1_1_windows` comment, "the series T1 replays the leg on ... never the registry
  key", while `t0_parity.scoring_spec` says T1 SCORES a `score_on` leg on its trade route.
- CL-1347: `read_prl_trail`, `str(r.get("resolved_at", "")) <= run_on` admits ''.
- CL-1157: `s42_decisions` docstring, "adoption from the release chain's adopt and rollback acts"; S1-5's
  ruled class is HIS decisions (45e874a0), and `adopt_authority` itself writes FREE_TEXT "a name is not an
  authority".
- CL-1172: `gate_artifact.declines_block` docstring, "silently dropping it would hide exactly what this block
  is for", while `getattr(o, "kind", "RUN")` drops every `ScenarioDecline`.
- CL-1173 / CL-1122: `read_continuation` never compared the snapshot's date with the window; the S1-6
  criterion says "at the deployed capital".
- CL-1125: measure 3's BELOW_FLOOR detail printed the pooled n only; `containment.FLOOR_N` binds own fills.
- CL-1127: `shadow_proposals.claim_can_count` counts only APPLIED_BY_HAND within the horizon; no L.json task
  read the record.

**Differential:** for CL-1337, (i) the drop is intended and only unrecorded, versus (ii) the comparator series
is wrong for the leg. The live store separates them: all 47 legs have a series (CL-1337's own measurement),
so the defect is (i), the missing record and refusal. For CL-1173, (i) the reader picks the wrong field,
versus (ii) no dated equity exists to pick. `data/tester/` holds one overwritten `t2_status.json` and no
history (measured on the live tree 2026-12-22), so it is (ii): the reader can only SAY it; the store is
CL-1502.

**Gap:** a Stage-1 reading that names the evidence it stands on and refuses when the evidence is not the
thing the criterion names: a partial book (1337), the wrong comparator series (1193), an undated
resolution (1347), an act that is not his decision (1157), a decline the block cannot see (1172); and,
where the store cannot answer, the reading says what it priced on (1173, 1122) and the residual is a row
(CL-1502, CL-1503).

**Classification:** eng throughout, no new number in a decision path. CL-1125 is R-CL1125-1's PROVISIONAL
detail line (no criterion moves). The comparator age limit CL-1337 also names IS a new number: not built,
logged as CL-1503 with **YES** in its ruling cell.

**Pre-mortem:** "in a month the partial-book refusal reads UNMEASURED for good": a vendor gap on one leg
inside every window would hold S1-1 off. Mitigation: the reading names each leg-date, so the gap is fixed at
its feed, never hidden. "The ISUS comparator now reads a GBX series against a GBX leg but the book mixes
currencies": returns are unitless, so a per-leg ratio is currency-free.

**Measured on this tree:** plants 10 RED on 62616e1b (`tests/test_f53_hand7_part2.py`, HEAD source swapped in,
then restored), 16/16 on the build. Two tests in `tests/test_cl746_s42_instruments.py` pinned the defects
themselves (a leg with no series still MET; ISUS on SPY.US); amended by function identity with dated strikes,
24 collected before and after.

**Agreement:** code, vault rows and the ruled S1 criteria agree on every row once read together; they
disagree only where a store is missing (CL-1173's equity history), which is recorded, not papered over.

## 9. Dated note, 2026-12-22 (session A1): sources read only in part, under addendum 1833

Hussain's standing rule (addendum 1833, a0c0dc31): *"can we make sure if you need access to literature you
ask instead of reading abstracts"*. Under it a source counts only on its full text. Three passages above
cited G2's or G3's abstract as support. They are struck where they stand. Nothing they supported moves:
- K fixed in advance, and a look reading the cumulative data, stand on G1, the gsDesign manual read in full
  (§2): "we are testing 5 times at a nominal 0.025 level at five equally spaced analyses".
- That K is his to rule stands on the ruling route (S10), not on a source.

The full texts of G2, G3, M2, M3, K3, P1, P2 and P3 were asked of Hussain through amos-assistant on
2026-12-22. Each stays NOT USED until its full text arrives. No option, claim or recommendation rests on any
of them.

**Dated addition, same day (amos-assistant, under FIX_DRILL's dated addition 33009f51):** a source with open
access is read in full by the session, not asked for. Three are now read in full. Each was downloaded to the
session scratchpad, its text extracted with pypdf, and is cited by URL and sha256 prefix. Their NOT USED marks
above are lifted for what each text says:
- **M2**, MHRA (2018), "'GXP' Data Integrity Guidance and Definitions", 21 pages,
  https://assets.publishing.service.gov.uk/media/5aa2b9ede5274a3e391e37f3/MHRA_GxP_data_integrity_guide_March_edited_Final.pdf
  (sha256 e05dda11a93324c4). Grade A: the regulator's own guidance. §5.2: "the recording by the second
  person should be contemporaneous with the task being performed, and the records should identify both the
  person performing the task and the person completing the record. The person performing the task should
  countersign the record wherever possible, although it is accepted that this countersigning step will be
  retrospective." The full text NARROWS what the secondary quote seemed to say. The one retrospective step
  is tolerated only where a contemporaneous record by a second person exists. That is R-CL1227-1's O3 exactly:
  a back-dated ask counts only on a witness commit made at the time. The recommendation stands, now on M1
  and M2.
- **M3**, FDA (2018), "Data Integrity and Compliance With Drug CGMP: Questions and Answers", 17 pages,
  https://www.fda.gov/media/119267/download (sha256 1b5074c592ed7503). Grade A. §1.a: data "should be
  attributable, legible, contemporaneously recorded, original or a true copy, and accurate (ALCOA)", and
  note 5 reads "contemporaneously recorded (at the time of performance)", citing 21 CFR 211.100(b) and
  211.160(a). This supports R-CL1227-1's record field: the day an ask was RECORDED is part of the record,
  so `recorded_on` is written beside `asked_on`.
- **K3**, ESS Round 3 sampling guidelines (one page),
  https://www.europeansocialsurvey.org/sites/default/files/2023-06/ESS3_sampling_guidelines.pdf
  (sha256 fad414c79a3fe6f1). Read whole: "The minimum effective sample size is 1,500 ... n_net=n_eff*DEFF=1,500*DEFF".
  As the table said, this is a PLANNED effective size used to size a sample in advance. It argues the other
  way only for a planning reading of §46.3's sentence. It does not bear on which count a realised gate
  reads, so R-CL1253-1 (O1, the scored count) stands.
- **Still NOT USED:** P2 (both the AQR URL and SSRN's delivery link returned an HTML page, not the paper).
  P3: the exact Research Affiliates article could not be identified from the secondary quote, so no
  citation could be fetched. G2, G3 and P1 are paywalled and were put to Hussain by amos-assistant.

## 10. Dated note, 2026-12-22 (session A1): G2 and G3 read in full

Hussain supplied both through amos-assistant. Each was read whole, from local copies that are **not
committed** (text extracted with pdftotext). Each is cited by path and sha256 prefix:
- **G3**, Pocock (1977), *Biometrika* 64(2), 191-199: `OneDrive/READING LIST FOR EDGE/Statistical and
  sequential/64-2-191.pdf`, sha256 `b80b274fd874`.
- **G2**, Lan & DeMets (1983), *Biometrika* 70(3), 659-663: `OneDrive/READING LIST FOR EDGE/Statistical and
  sequential/70-3-659.pdf`, sha256 `2b7c2e3dda29`.

Their ABSTRACT, NOT USED marks in §3 are lifted, for what each full text says below.

**G2 inverts what its abstract was cited for.** The sentence §3 quoted, *"These methods require that the
total number of decision times be specified in advance"*, describes the methods Lan and DeMets were
REPLACING: *"Pocock (1977), O'Brien & Fleming (1979) and Slud & Wei (1982) have proposed different methods
... These methods require ..."*. Their own method does not need it: *"in contrast to the procedures of
Pocock and O'Brien & Fleming, we do not need to know the values of K or t_{i+1}, ..., t_K."* Their spending
function alpha*_2(t) = alpha log{1 + (e - 1)t} *"gives us a discrete boundary somewhat similar to Pocock's
boundary"* (Table 1; *"We have also compared boundaries for values of K up to 12, with a similar
conclusion"*). And: *"Clearly, choice of alpha*(t) should be made before the data are monitored."* The
citation was already struck (§9), so nothing rested on it. The full text corrects the reading behind it:
**a fixed K is a property of the Pocock design, not of group-sequential testing.**

**G3 supports O5h's shape, within a stated scope.** Pocock's design is *"repeated significance tests of
the accumulated data after each group is evaluated"*, on *"equal-sized groups"*, with a maximum number of
groups N fixed by design (*"a maximum number of groups N whereby one claims no evidence of a treatment
difference if P_i > a' for all i = 1, ..., N"*). That matches O5h: equally spaced 63-period looks, each on
ALL the excess to date, up to K = 12. The quote struck at §401 (*"repeated significance tests of the
accumulated data"*) is in the full text's summary, so that passage now stands on G3 as well as G1.
**Scope:** Pocock's exact results are for *"a normal response with known variance"*, with independent
observations. Simulation extends them to unknown variance, binomial and exponential responses, never to
serially correlated data. His Table 1 is two-sided only (alpha 0.05: N = 12, z = 2.585; alpha 0.01:
z = 3.147). **Neither text gives the one-sided K = 12 constant, so 2.3371 is not confirmed by either.**
O5h's constant, 2.3863, was calibrated by simulation on our own model, with a Newey-West long-run sd for
serial correlation. That is derived from data. It is the route Pocock's scope leaves open, not a figure
he gives.

**R-CL1159-1 (RULED O5h, K = 12, addendum 1845): supported, with one strain.**
- **Supported:** G3 backs every part of O5h's structure (cumulative data, equal spacing, a constant
  nominal boundary, K fixed in the design) and its calibration by simulation.
- **The strain is G2's:** O5h's constant holds only for exactly 12 equally spaced looks. If a look is
  skipped, added, or the horizon runs past year 3, the 5% is no longer what was calibrated. Lan and
  DeMets's Pocock-like spending function alpha*_2(t) keeps the overall level at any number of looks,
  provided it is chosen before monitoring begins.
- **Nothing in the ruling or the code moves** (R-CL1159-1 is ruled, R2). The alternative is recorded
  here. A spending-function version would be a new ask, raised only if K or the final date is ever
  re-ruled.

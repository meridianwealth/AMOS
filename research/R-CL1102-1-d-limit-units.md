# R-CL1102-1: in what unit condition (d) reads "25% of the dial" (F68 / CL-1102), a section 51 question

Session A2, worktree wt-A2, 2026-12-22. Cluster F68-FORWARD-COST-BASIS #2, dispatched from batch B-2026-12-18
(Hussain, 2026-12-18: "approved"). The cluster's drill note is `research/R-F68-2-forward-cost-basis.md`.
A5's lead (`research/R-F68-2026-12-21-station1-leads.md`): the limit is RULED spec text, so the route is
section 51, and a build may only make (d)'s record name both units. That record is built, and changes no
decision (`PrecisionResult.units`).

**Four-step: step 2 of 4**

## 1. The question

* **The ruled words.** `amos_testing_loop_v3.yaml` T1_exit_up says *"95% CI half-width <= 25% of the dial
  with n >= 30 fills"*.
* **How the code reads them.** `promotion_judge.shortfall_ci_gate` sets `limit = 0.25 * cost_dial_bps`.
  `t2_promotion_gate` hands the same `cost_dial_bps` to condition (c), and there
  `containment.contain_cost` reads it as the ROUND TRIP and halves it to per fill.
* **The mismatch.** (d)'s sample is PER-FILL shortfalls. By R4 clause (a), two owners read one value two
  ways. F68 #1 (addendum 691) left (d) as the ruled words, and recorded the consistent-units reading as
  *"50% of the per-fill dial"*.

There is no disposition on the record for CL-1102 (R2): the ledger was searched on 2026-12-22, and the
row's Ruling cell reads "—".

**The options:**

| id | (d)'s limit | in round-trip dials | in per-fill dials |
|---|---|---|---|
| D0 | 25% of the dial read as the round trip (today) | 0.25 | 0.50 |
| D1 | 25% of the PER-FILL dial (the words read in the sample's unit) | 0.125 | 0.25 |
| D2 | D0's number, with the spec text amended to name its unit ("50% of the per-fill dial") | 0.25 | 0.50 |

D1 and D2 both change ruled text, so both need section 51. D0 changes nothing.

## 2. Step 1: each option broken alone on the stores

Measured on 2026-12-22, read-only, on the live tree's stores (`data/tester/t2_status.json`, as_of
2026-12-22, and `data/tester/telemetry.jsonl`), by `research/cl1102/break_cl1102_limits.py`. Its record is
`research/cl1102/limits_2026-12-22.json`. It takes the tree as an argument and reads no clock.

### 2.1 The row's measurement is on a basis the gate no longer reads (a step-1 finding)

The CL-1102 row gives S-BG-7669's (d) limit as 0.338 bps (*"dial_bps 1.3522 ... so the (d) limit is
0.338 bps"*), and says that *"no strategy whose fills carry more than the rates alone can ever pass (d)"*.
That is the RATE dial on raw fills. CL-1086's M4 read the same field. It is the gate's basis only on a
PRE-FRAMEWORK day.

The framework is in force on 2026-12-22 (`capital_framework.framework_in_force` returns True). In that
case `scripts/t2_live_run.py` hands (d) `cost_dial_bps=allin`, the all-in round trip at the deployed
size, with the fills restated (addendum 665, decision 3). The status row records exactly that:
`pool.own.dial_bps` is 47.0697 for S-BG-7669, so its (d) limit is 11.77 bps, not 0.338.

So the row's measurement is a true reading of a basis that no longer decides. Its effect sentence does not
hold today. The finding goes to the register as a dated note on the row, and the cell is not rewritten.

| basis | strategies with 2 or more fills | D0 stop at the 30 floor | D1 stop at the 30 floor | never by n = 100,000 |
|---|---|---|---|---|
| RATE (the row's) | 10 | 8 | 6 | 0 |
| IN FORCE (what (d) reads) | 9 | **9** | **7** | 0 |

### 2.2 D0, broken alone

* **On the basis in force, the 30-fill floor decides every strategy, not the limit.** At the stores'
  dispersions the shipped stopping width is inside 25% of the all-in round trip already at n = 30, for
  all 9.
* **It is the looser reading by a factor of 2.** Against a per-fill sample, a limit of 0.5 per-fill dials
  lets a mean be stated to plus or minus half a fill's modelled cost.
* **Its pairing contradicts (c) in the same gate.** (c) halves the dial and (d) does not. That is the
  clause (a) finding, and it stands whatever the effect.

### 2.3 D1, broken alone

* **It delays the two noisiest strategies, and only them.**

  | strategy | dial (bps) | sd (bps) | fills | D0 stop n | D1 stop n | at its fill rate |
  |---|---|---|---|---|---|---|
  | S-BG-7669 | 47.07 | 10.40 | 5 | 30 | 39 | 1.4 years to 1.8 years |
  | S-BG-7685 | 49.01 | 11.63 | 4 | 30 | 43 | 1.0 year to 1.4 years |

  Every other strategy still stops at the floor.
* **It tightens a limit the evidence never asked to tighten.** No source or measurement on the record
  says 0.5 per-fill dials is too wide for T-R3's purpose. The only argument is that the words read most
  literally in the sample's unit, and that is a reading, not a harm.
* **It makes (d) stricter than (c)'s own contained band.** (c) contains within 1.5 per-fill dials
  (R-F68-1). Under D1, (d) would ask for the mean to a quarter of one.

### 2.4 D2, broken alone

* **It moves no number.** It removes the contradiction in the words: the reader of the spec and the reader
  of the code would see one unit.
* **It is still a section 51 act.** It amends ruled spec text, even though the behaviour is identical. Its
  cost is the amendment's own process, and it has no effect on any strategy.

### 2.5 Limits of this step, stated

* **Small N per cell.** The dispersions come from 2 to 9 paper fills per strategy. Three of the 9 have
  sd 0, a single distinct restated value. The stop-n figures move with the first real dispersion.
* **The width used is the plug-in Robbins boundary**, `containment.uniform_half_width`, on the strategy's
  own restated fills. On a venue with a declared range, the shipped (d) reads the empirical-Bernstein width
  on the POOL (R-CL1086-2, addendum 1654), which is wider at small n. Step 4 must use the shipped width on
  the pooled sample.
* **No live fill exists** (`live_orders.jsonl` is absent). These are paper fills, which charge the twin's
  declared rate (open row G10).

### 2.6 What step 1 settles

* **What is NOT a question.** Whatever the unit, D0 and D2 decide identically, and D1 differs only for
  strategies whose restated fills disperse by more than about a fifth of their per-fill dial. Today that is
  the two CHF crosses, and by months, not years.
* **What IS left.** Is the ruled precision "the mean to 50% of a fill's cost" (D0 and D2) or "to 25%"
  (D1)? That depends on what T-R3 needs the precision FOR, which is step 2's question, answered from
  sources.
* **For the register.** The CL-1102 row's effect sentence is to be corrected by dated note. On the basis in
  force, (d) is decided by the 30-fill floor for every strategy on the stores. "Can ever pass" holds only
  on a pre-framework day.

## 3. Step 2: graded sources, at each break

The research leg ran on 2026-12-22. Its question was what primary sources say about how precisely a mean execution cost must be
estimated, and how a precision target should be chosen. A quote is given only where the source was read at source. "Not read" means
the content came through a search snippet only, and nothing is leaned on it.

| grade | source | what it says | bearing on D0, D1, D2 |
|---|---|---|---|
| A | Lakens 2022, "Sample Size Justification", Collabra: Psychology (book chapter section 8.7, https://lakens.github.io/statistical_inferences/08-samplesizejustification.html; the journal page returned 403) | *"There is no literature that helps researchers to choose a desired width of the confidence interval."* *"one solution might be to rely on a generally accepted norm of precision"* | **No source decides between 25% and 50% of a fill's cost.** Whichever is ruled, the number is "chosen a priori" (R1). The ruled words are the "norm" here |
| A, not read | Maxwell, Kelley & Rausch 2008, Annu. Rev. Psychol. 59:537-563 (AIPE) | plans n so the interval reaches a CHOSEN width (abstract only) | method only; says nothing on the choice |
| A, not read | Julious 2004, Stat. Med.; Flight & Julious 2016, Pharm. Stat. | non-inferiority is a CI bound against the margin (snippet) | that is condition (c) (R-F68-1, margin 0.5). No source states (d)'s half-width as a fraction of the margin |
| A, not read | Lindley 1997, The Statistician 46:129-138 | n from expected utility over coverage, length and sampling cost, not a fixed width (snippet) | the decision-consequence view: X should follow from the harm of a wrong promotion. It gives no number |
| B, AGAINST | Markov 2019, arXiv 1904.01566 (Bloomberg L.P., calibrated on Bloomberg EMSX data; **Bloomberg sells EMSX and TCA**), https://ar5iv.labs.arxiv.org/html/1904.01566 | *"the mean implementation shortfall is small relative to the variance."* *"Fat tails make the convergence of the sample mean to the true mean slow."* *"there are a number of inconsistent results even when a large number of trades are averaged."* | **argues against both readings working at n = 30 on live fills.** On fat-tailed shortfall, a relative-precision target on a MEAN may need far more fills, and the mean may be the wrong estimator. This shapes; it does not decide (B) |
| C, not read | US patent 7110974 | SD of the estimation error 59 bps over 3,500 trades (snippet) | order of magnitude only |
| B, not obtained | Frazzini, Israel & Moskowitz 2018 (AQR, the manager's own executions); Almgren et al. 2005 (Citigroup) | PDFs not decodable, as R-CL1192-1 section 3 found | nothing claimed |

### 3.1 What step 2 settles

* **No source decides D0 against D1.** The literature that addresses choosing a precision width says no
  literature guides that choice (Lakens, A). The decision-theoretic route (Lindley) says X should follow from
  consequence, and gives no number. **So the ruled words are the only basis for the number, and the
  question is only what unit they meant.**
* **What the spec intended can be read from its own text, not from the literature.** "Dial" is defined
  where T1_exit_up is written. That reading is step 3's first act. It is reconciliation with the vault
  (FIX_DRILL step 9), and no source supplies it.
* **The counter-source (Markov, B) points at a different gap, not at D0 or D1.** On live fat-tailed
  shortfalls, any fixed relative width on a MEAN at n = 30 may be reached by luck (the R-CL1086-2 coverage
  finding: BTC store coverage 0.64 at n = 30) or not reached at all. That is CL-1086's ground: R-CL1086-2
  built the empirical-Bernstein width on a declared range for exactly this reason. It is not re-opened
  here (R2).
* **Pre-registration candidate (E).** On the first real live dispersion, bootstrap (d)'s shipped width on
  the pooled fills under D0 and D1, and record the stop-n each reading needs. Step 4 runs this on the
  stores' paper fills and on the CL-1086 worlds.

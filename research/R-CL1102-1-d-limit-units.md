# R-CL1102-1: in what unit condition (d) reads "25% of the dial" (F68 / CL-1102), a section 51 question

Session A2, worktree wt-A2, 2026-12-22. Cluster F68-FORWARD-COST-BASIS #2, dispatched from batch B-2026-12-18
(Hussain, 2026-12-18: "approved"). The cluster's drill note is `research/R-F68-2-forward-cost-basis.md`.
A5's lead (`research/R-F68-2026-12-21-station1-leads.md`): the limit is RULED spec text, so the route is
section 51, and a build may only make (d)'s record name both units. That record is built, and changes no
decision (`PrecisionResult.units`).

**Four-step: step 4 of 4**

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
| A | Lakens 2022 (read in full 2026-12-22, html sha256 e2f84165acef3e37), "Sample Size Justification", Collabra: Psychology (book chapter section 8.7, https://lakens.github.io/statistical_inferences/08-samplesizejustification.html; the journal page returned 403) | *"There is no literature that helps researchers to choose a desired width of the confidence interval."* *"one solution might be to rely on a generally accepted norm of precision"* | **No source decides between 25% and 50% of a fill's cost.** Whichever is ruled, the number is "chosen a priori" (R1). The ruled words are the "norm" here |
| NOT USED (A, not read) | Maxwell, Kelley & Rausch 2008, Annu. Rev. Psychol. 59:537-563 (AIPE) | plans n so the interval reaches a CHOSEN width (abstract only) | method only; says nothing on the choice |
| NOT USED (A, not read) | Julious 2004, Stat. Med.; Flight & Julious 2016, Pharm. Stat. | non-inferiority is a CI bound against the margin (snippet) | that is condition (c) (R-F68-1, margin 0.5). No source states (d)'s half-width as a fraction of the margin |
| NOT USED (A, not read) | Lindley 1997, The Statistician 46:129-138 | n from expected utility over coverage, length and sampling cost, not a fixed width (snippet) | the decision-consequence view: X should follow from the harm of a wrong promotion. It gives no number |
| B, AGAINST | Markov 2019 (read in full 2026-12-22, pdf sha256 799d1528f86c091f), arXiv 1904.01566 (Bloomberg L.P., calibrated on Bloomberg EMSX data; **Bloomberg sells EMSX and TCA**), https://ar5iv.labs.arxiv.org/html/1904.01566 | *"the mean implementation shortfall is small relative to the variance."* *"Fat tails make the convergence of the sample mean to the true mean slow."* *"there are a number of inconsistent results even when a large number of trades are averaged."* | **argues against both readings working at n = 30 on live fills.** On fat-tailed shortfall, a relative-precision target on a MEAN may need far more fills, and the mean may be the wrong estimator. This shapes; it does not decide (B) |
| NOT USED (C, not read) | US patent 7110974 | SD of the estimation error 59 bps over 3,500 trades (snippet) | order of magnitude only |
| NOT USED (B, not obtained) | Frazzini, Israel & Moskowitz 2018 (AQR, the manager's own executions); Almgren et al. 2005 (Citigroup) | PDFs not decodable, as R-CL1192-1 section 3 found | nothing claimed |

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

## 4. Step 3: refine, and the recommendation with its reason (BEFORE any pre-registration)

### 4.1 Reconciliation with the vault: the spec states its own reason

`amos_testing_loop_v3.yaml`, T-R3_measurement_precision:
* value: *"a stage gate needs the 95% CI half-width of mean shortfall to be at most 25% of the F28 cost dial, with an n>=30 floor"*
* basis: *"chosen a priori — **the ruler must be 4x finer than the line it checks**; n>=30 is the standard CLT floor"*

**The ruled thing is the RATIO, 4x, between the ruler and the line. "25%" is that ratio written against "the dial".** The line (d)'s
ruler checks is condition (c)'s line, "paper shortfall inside the F28 cost dial" (T1_exit_up), which the code reads as follows:

| when | (c)'s line, in the sample's unit (per fill) | (d)'s ruler (today, D0) | ruler : line |
|---|---|---|---|
| before F68 #1 (the CL-208 slip) | the round-trip dial, read per fill | 0.25 x round trip | **4x**, as ruled |
| since F68 #1 (addendum 691) | the PER-FILL dial (round trip / 2); the margin 0.5 widens the BAND, not the dial | 0.25 x round trip = 0.5 x per-fill dial | **2x**, half the ruled ratio |

**Why they disagree (FIX_DRILL step 9: a stale reading, not an overturned assumption).** When T-R3 was written, (c) and (d) read the
dial in the same unit, so "25% of the dial" WAS 4x finer than (c)'s line. F68 #1 fixed (c)'s unit, and left (d)'s words read as before.
Addendum 691 recorded *"Condition (d) is the ruled text, not a slip"*, which was right about the words. But the words now produce a
ruler only 2x finer than the corrected line, which the spec's own basis does not allow. **The basis is the ruled intent, and D0
departs from it, so D0 is broken by the spec itself.** D2 writes that departure into the spec, so it is broken the same way.

### 4.2 Refinements the breaks forced

1. **The ruler is measured against (c)'s DIAL, not against (c)'s widened band.** The basis says "the line it checks", and the line is
   the dial. R-F68-1's margin is a containment tolerance on that line (EMA 2005: a margin is not a precision target), so the ruler
   stays dial / 4. Reading it against the band, 1.5 x the per-fill dial, would give 0.375 per-fill dials. That is a new number with no
   ruled basis, and it is not an option.
2. **The cost of the change is step 1's census:** two of 9 strategies stop later (S-BG-7669 from 30 to 39 fills, S-BG-7685 from 30 to
   43), on the plug-in width with 2 to 9 fills each. Step 4 measures it on the shipped empirical-Bernstein width on the pooled
   sample (R-CL1086-2) and in the CL-1086 worlds.
3. **Markov (B) is carried as a risk to the floor, not to the unit.** On fat-tailed live fills any relative width can be met at n = 30
   by luck. That is R-CL1086-2's ground (the EB width), unchanged here.

### 4.3 THE RECOMMENDATION: D1

**(d)'s limit is 25% of the PER-FILL dial**: the dial (c) reads, halved from the round trip `t2_promotion_gate` holds, so that the ruler
is 4x finer than the line, as T-R3's basis rules. **The words of the spec are unchanged.** What changes is the unit "the dial" is read
in, made the same for (c) and (d).

**Why D1.** It is the only option that keeps T-R3's ruled basis (the 4x ratio) true since F68 #1 corrected (c). It removes the clause (a)
contradiction (one value, one unit, in both conditions of one gate). No source decides the number (step 2), so the number comes from
the ruling's own ratio, not from engineering.

**Why not D2.** D2 keeps a ruler 2x finer, and amends the spec to say so. That changes the ruled basis to fit the code: R3's "nothing about
the check may be changed to accommodate the build", in reverse.

**Classification.** This is a decision-path number (the (d) limit halves) and a reading of ruled text. So it goes to Hussain (section 51 / drill
step 6), and is NOT built on this note alone. On his ruling, the build is one line in `promotion_judge.shortfall_ci_gate`
(`limit = 0.125 * cost_dial_bps`, with the round-trip dial still passed), plus the units record. If he reverts, D0 stands, and the units
record (built in F68 #2) states the 2x ratio.

**Break-test before adopting (drill step 14):**
* **Reused holdout:** none.
* **Hindsight labels:** none.
* **Small N per cell:** yes, 2 to 9 fills. Step 4's worlds answer it.
* **Uncounted trials:** none.
* **Cost differences:** none; the dial is unchanged.
* **A settled ruling it re-opens:** addendum 691's "(d) is the ruled text", which was an engineering pre-commitment in F68 #1's note
  (R-F68-1), not a ruling by Hussain. The words stand, and only their unit is asked.
* **An existing module it duplicates:** none.

RULINGS: R-CL1102-1 (D1, the per-fill reading of "25% of the dial"), asked of Hussain after step 4; D0 stays in force until then.

## 5. Step 4: pre-registration (committed before the gate exists)

**Simulation leg:** scripts/mc_cl1102_d_limit_units.py

**The gate** is `scripts/mc_cl1102_d_limit_units.py`. It is committed ALONE after this section and not edited before the results. It
runs on fixed seeds 1102 and 20261222, and on one fresh seed passed as `--seed`, with 500 paths per world.

**Arms.** These are the SHIPPED `promotion_judge.shortfall_ci_gate`, unchanged, with the shipped empirical-Bernstein width on a declared
range (R-CL1086-2):
* **D0** is passed the round-trip dial 2d, so its limit is 0.5 d.
* **D1** is passed the per-fill dial d, so its limit is 0.25 d.

d is the per-fill all-in model, set to 1 without loss of generality. The gate is re-asked after every fill from n = 30, and the arm stops
at the first `met`, up to the horizon H = 480 fills. H is R-F68-1's year at 8 fills a week, rounded up, chosen a priori there.

**Worlds (chosen a priori, grade E: no live dispersion exists).** Per-fill shortfalls are a scaled Beta on the declared range [0, R], with
true mean mu = d (the cost is modelled correctly) and relative sd s:
* **R = 1.5 d.** The strategy is its venue's widest model, as `eb_width.declared_ranges` builds the range. Here s takes 0.25 and 0.5;
  s = 0.707 is the Beta's ceiling at this range.
* **R = 4.5 d.** The strategy's model is a third of its venue's widest. Here s takes 0.25, 0.5 and 1.0.

That makes five worlds. Step 1's stores have restated sd up to 0.22 d, 2 to 9 fills each.

**Metrics, per arm and world:**
* STOP = P(stopped by H).
* N50 = the median stop n among the paths that stopped.
* MISS = P(|sample mean at stop − mu| > 0.25 d) among the paths that stopped: the ruled ratio's own test, the mean to a quarter of the line.

**Bars for D1, the recommendation, decided now:**
* **K1 (D1 does what T-R3's basis rules).** In every world, MISS(D1) ≤ 0.05.
* **K2 (D1 is attainable inside a year).** In every world with s ≤ 0.5, STOP(D1) ≥ 0.95. The s = 1.0 world is reported and does not decide.

D0's STOP, N50 and MISS are reported beside D1's, and decide nothing.

**Plants. Each must be RED on its invariant on every seed, or the gate is broken:**
* **P-D0, the defect.** The shipped gate passed the round-trip dial gives limit / d = 0.5, not the ruled 0.25. This is checked on the
  gate's own `limit` field, so it is deterministic.
* **P-OUT.** A sample with one fill above R is refused (`met` False at every n), never clipped (R-CL1086-2, X1). That shows the arms run
  the shipped range check.

**Twin, which must be GREEN:** the shipped gate passed the per-fill dial gives limit / d = 0.25.

**What follows each outcome, fixed now:**
* **K1 and K2 hold on all three seeds, the plants are RED and the twin is GREEN.** R-CL1102-1 goes to Hussain with D1 recommended. Nothing
  is built until he rules, because this is a decision-path number.
* **K1 fails.** D1's ruler does not hold the mean to a quarter of the line, so the shipped width does not deliver the ruled ratio. That is
  recorded as a finding against R-CL1086-2's width (owner A11, F277), and D1 still goes to him as the reading of the words, with the miss
  stated.
* **K2 fails.** D1 is unreachable inside a year at a dispersion the worlds treat as ordinary. That goes to him as an open trade between
  the ruled ratio and the fill budget (T-R3 against T-R4/T-R6), with D0 as the named alternative. It is NOT a reason to choose D0 here.
* **A plant comes back GREEN.** The gate is broken, and it is repaired under a new pre-registration before anything is read.

## 6. Step 4: results (against the pre-registration 1f1fbfc7; gate 8e650e25)

The gate ran on 2026-12-22 on seeds 1102, 20261222 and fresh 7731102, with 500 paths per world. The records are
`artifacts/mc_cl1102_d_limit_units/seed_<n>.txt` (three). **Disclosed:** one 20-path smoke run on seed 1 was written to scratch before the
gate was committed. It counted nothing, and its numbers match the shape below.

**Verdict: GREEN on every seed.** K1 and K2 hold, P-D0 and P-OUT are RED, and the twin is GREEN.

| world (R / d, s) | D0 N50 | D0 MISS | D1 N50 | D1 MISS | STOP (both) |
|---|---|---|---|---|---|
| 1.5, 0.25 | 30 | 0.000 | 48 | 0.000 | 1.000 |
| 1.5, 0.5 | 30 | 0.002-0.004 | 61-62 | 0.000 | 1.000 |
| 4.5, 0.25 | 68 | 0.000 | 137 | 0.000 | 1.000 |
| 4.5, 0.5 | 70 | 0.000 | 147 | 0.000 | 1.000 |
| 4.5, 1.0 | 81-82 | 0.014-0.030 | 211-213 | 0.000 | 1.000 |

### 6.1 What the results say, including what they say against the recommendation

* **D1 delivers the ruled ratio.** At its stop the mean lies within a quarter of the line on every path (MISS 0.000).
* **D0 nearly delivers it too.** Its MISS is at most 0.030, so on bounded fills the empirical-Bernstein width's own conservatism keeps D0's
  mean mostly within 0.25 d. D0 departs from the RULED RATIO in its limit, which is the defect P-D0 pins. Its realised error is small in
  these worlds. **This weakens the case for D1 on outcome, and leaves it on the ruled basis alone.**
* **The cost of D1 is about 1.6x to 2.6x the fills to stop.** Read against the stores' fill rates (step 1: 17 to 122 a year per strategy,
  around 30 typical), the median strategy at R = 4.5 d stops at about 2.3 years under D0 and about 4.6 years under D1. That is before
  pooling (T-R12, per family x venue), which multiplies n. **H = 480 was chosen a priori in R-F68-1 at 8 fills a week. The stores show
  fewer per strategy, so K2's "inside a year" holds in fills, not in calendar time.** That is stated, and the bar is not moved.

**Agreement:**
* **The stores (step 1):** the floor decides all 9 today under D0, and D1 delays two.
* **The sources (step 2):** none decides the number.
* **The spec's own basis (step 3):** it asks for 4x, which only D1 gives.
* **The simulation (step 4):** D1 does what the basis asks, at about twice the fills. D0 misses the ratio in its limit, but rarely in its
  outcome.

The three legs agree that D1 is the ruled ratio and D0 is not. They DISAGREE on whether the difference matters: on bounded fills D0's
error is already small, and D1's price is years of fills per strategy. **That is a trade between the ruled basis and the fill budget, and
it is his to make.**

RULINGS: R-CL1102-1, recommendation D1 (the ruled 4x ratio, the per-fill dial), with D0 as the named alternative (the words as read since
F68 #1: a smaller realised miss than its limit suggests, at half the fills). Asked of Hussain; D0 stays in force. A separate dated note
corrects the CL-1102 register row's effect sentence (step 1, section 2.1).

## 7. Dated note, 2026-12-22 (A2): the two step-2 sources read in full under addendum 1833

Hussain's standing rule (addendum 1833, a0c0dc31): *"can we make sure if you need access to literature you ask instead of reading
abstracts"*. The refetch record (4cd5d19c) read both step-2 sources as SUMMARY-ONLY. Both are open access, so both were downloaded
raw on 2026-12-22 and read in full. They were set aside first, then restored on their full texts:

* **Lakens.** https://lakens.github.io/statistical_inferences/08-samplesizejustification.html (sha256 e2f84165acef3e37). This is the
  author's open text of the Collabra 2022 article; the journal's own page was not read. Every quote in the section 3 row appears
  verbatim: *"There is no literature that helps researchers to choose a desired width of the confidence interval."* and *"one
  solution might be to rely on a generally accepted norm of precision"*.
* **Markov.** arXiv 1904.01566, the PDF from https://arxiv.org/pdf/1904.01566 (sha256 799d1528f86c091f, 6 pages). Every quote in
  the row appears verbatim, among them *"Fat tails make the convergence of the sample mean to the true mean slow."*

Neither text is committed; each is cited by URL and hash prefix. Nothing in the note changes: the rows were right, and only their
depth is now full text.

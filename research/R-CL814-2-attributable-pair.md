# R-CL814-2 — how the one re-check of a legacy pass attributes a fail to the fill

F03-DATA-GATE-GATES-NOTHING, row CL-814. Session A2, worktree wt-A2,
2026-11-20. Four steps, one commit each (amos-assistant, 2026-11-20: *"run the
four steps for R-CL814-2 now in the new note, one commit a step"*).

## The question

R-CL814-1 is RULED (A) by Hussain, verbatim *"A"* (ledger note fbdf37fe under
addendum 1348). It says the live legacy single-rule passes are re-checked
**once**, **hold-only**, through the loop's own judge, at the worst executable
convention, counted in the KC4 pool, and a failing pass WAITS ON FINER DATA.
That rests on addendum 665: *"a strategy that passes at the decision price but
fails at the first price we could really have traded is never passed on bars
and never refused for it. It WAITS on finer data"*.

The re-check is built (d4fa5470, ledger addendum 1368) and has not been run
counted. The build found that the legacy pass rows carry no consumed identity,
no charged cost, no judged object and no f28. So the re-check can only use
**today's** judge (the legacy configuration, provisional R-CL814-2), and
today's judge is not the judge that passed them. A fail at the fill can then
come from the fill, or from the judge having changed, or both.

**The question for Hussain:** how should the re-check tell a fail caused by
the fill (addendum 665's case) from a fail caused by the judge having changed
since the pass?

This note does not re-open R-CL814-1. Its "once, hold-only, counted" stands
for every option below, except where an option is marked as departing from it.

**Four-step: step 1 of 4**

## Step 1 — each option broken alone on the stores

**The measurement (derived from data; session A2, 2026-11-20).** This was an
UNCOUNTED dry run of `scripts/run_convention_recheck.py`'s own `run()`:
* the live tree's loop code (`scripts/loop_background.py`);
* `as_of` 2026-11-20;
* all 12 owed passes (`convention_recheck.owed_at` on the live root);
* each arm in its own process, writing only to scratch copies of the KC4
  pool, the creation passes ledger and the re-check store.

Its two arms:
* **FILL:** the plan as built, the worst executable convention fixed before
  the look (`choose_plan`);
* **CLOSE:** the same judge on the same series, with the plan replaced by the
  decision close (`same_close`, the legacy fill).

The harness is in the session scratchpad and is not committed. The live
stores were checked after both arms:
* no row in the live pool `data/trials/kc4_pool.jsonl` carries a `-CR` id;
* no live re-check store exists;
* `bg_passes.jsonl` is byte-identical (sha256 a4759651543b1045) before and
  after.

Yesterday's two-arm run (211b036b) gave the same verdict on every strategy.
This run also keeps each door's verdict and value, which yesterday's did not.

| strategy | instrument | close | fill (convention) | doors failing at the close | doors failing at the fill | KC4 p close / fill | holdout bar Sharpe close / fill | fill shift (SE) |
|---|---|---|---|---|---|---|---|---|
| S-BG-0238 | AMD.US | FAIL | FAIL (next_open) | XR | XR | 0.0134 / 0.0175 | 0.0552 / 0.0509 | -0.20 |
| S-BG-0239 | AMD.US | FAIL | FAIL (next_open) | XR | KC4, XR | 0.0122 / 0.0517 | 0.0359 / 0.0387 | +0.13 |
| S-BG-7669 | CHFSGD.FOREX | FAIL | FAIL (next_close) | sample_sufficiency, cost_speed_limit, KC4, XR | the same + kc3_fragility | 0.0639 / 0.0630 | 0.0169 / -0.0043 | -0.89 |
| **S-BG-7685** | CHFZAR.FOREX | **PASS** | **FAIL** (next_close) | none | kc3_fragility | 0.0011 / 0.0200 | 0.0578 / 0.0547 | -0.12 |
| S-BG-8878 | ABBN.SW | FAIL | FAIL (next_close) | sample_sufficiency, KC4, XR | the same | 0.0553 / 0.0848 | 0.0354 / 0.0270 | -0.36 |
| S-BG-10385 | 009150.KO | FAIL | FAIL (next_close) | cost_speed_limit, KC4, XR | the same | 0.1095 / 0.1206 | 0.0460 / 0.0409 | -0.22 |
| **S-BG-10696** | AIQUY.US | **PASS** | **FAIL** (next_close) | none | kc1_risk_gate, kc2_return_floor, kc3_fragility, XR | 0.0001 / 0.0002 | 0.0434 / 0.0481 | +0.18 |
| S-BG-10924 | ATEYY.US | FAIL | FAIL (next_open) | sample_sufficiency, cost_speed_limit, kc1_risk_gate, kc3_fragility, KC4, XR | cost_speed_limit, kc1_risk_gate, kc2_return_floor, kc3_fragility, KC4, XR | 0.1713 / 0.3802 | 0.0151 / 0.0443 | +1.13 |
| S-BG-11265 | CHRW.US | PASS | PASS (next_open) | none | none | 0.0009 / 0.0010 | 0.0447 / 0.0476 | +0.12 |
| S-BG-12567 | DPLM.LSE | FAIL | FAIL (next_close) | sample_sufficiency | sample_sufficiency, kc3_fragility | 0.0014 / 0.0020 | 0.0335 / 0.0311 | -0.11 |
| S-BG-14325 | MCK.US | FAIL | FAIL (next_open) | cost_speed_limit, KC4, XR | the same + kc3_fragility | 0.0848 / 0.1228 | 0.0606 / 0.0627 | +0.10 |
| S-BG-15164 | PSO.US | FAIL | FAIL (next_close) | KC4, XR | sample_sufficiency, kc3_fragility, KC4, XR | 0.0621 / 0.0703 | 0.0386 / 0.0162 | -0.96 |

How to read the table:
* "XR" is the cross-rule KC4 door (`kc4_cross_rule`, state FAILED). "KC4"
  is the candidate's own SPA test at p < 0.05.
* The Sharpe columns are the FILL arm's judged row `fill_convention` readings
  (`same_close` and the judged convention, on the same holdout).
* "Fill shift" is their difference over that row's `se_bar`.
* Effective trials on every row are 16,954 to 16,960. The legacy rows read 2
  to 5.

**What changed in the judge, read from the table:**
* The doors that fail at the decision close itself are the ones added or
  changed since the passes were judged (August and September):
  * XR, on 8 of 12;
  * KC4 at today's trial count, on 6;
  * sample_sufficiency, on 4;
  * cost_speed_limit, on 4.
* Nothing about the fill causes those fails.

**Options, each broken alone:**

* **P0, as built:** one look at the worst executable fill; hold if today's
  judge fails it.
  * Holds **11 of 12**.
  * **Breaks on:** 9 of the 11 also fail at the decision close itself, so
    the hold is the judge's drift, not addendum 665's case.
  * The only way out of the wait (build plan seam 7: a moved series or a
    measured delay) cures neither the drift nor any of those doors. A hold
    that cannot lift is a refusal, and addendum 665 says *"never refused for
    it"*. That is R-CL814-1 step 1's O2 again, which step 3 there ruled out.
* **P1, the attributable pair:** two counted looks on the same day, through
  the same judge and series, at the decision close and at the fill. Hold
  only when the close PASSES and the fill FAILS.
  * Holds **2**: S-BG-7685 and S-BG-10696.
  * **Breaks on:**
    * (i) It departs from "once": two reads of the holdout and 24 counted
      trials, not 12.
    * (ii) **S-BG-7685's flip is a knife edge.** At the fill it fails one
      door: kc3_fragility *"return-per-maxDD 6.4412 against the
      comparator's 6.4641"*, 0.35% short. Its holdout Sharpe moves -0.12
      standard errors.
    * (iii) A pass that fails at both prices is never checked for the fill:
      9 of 12 today.
    * (iv) The verdict compares two threshold crossings. It does not compare
      the size of the change.
* **P2, hold on the measured fill shift (found while breaking P1):** read
  the judged row's own `fill_convention` readings, the holdout bar Sharpe at
  the decision close and at the fill on the same holdout. Hold when the fill
  is lower by at least k standard errors.
  * It costs ONE look, because the FILL arm already computes the close
    reading.
  * On today's stores it holds **0** at any k >= 1. The largest fall is
    -0.96 SE (S-BG-15164).
  * **Breaks on:**
    * (i) k is a new number in a decision path (drill step 6). It must be
      pre-registered and ruled, not chosen here.
    * (ii) **It cannot see what moved S-BG-10696:** its Sharpe RISES
      (+0.18 SE) while the fill takes its total return from +4.43 to +1.69,
      kc1 from 1.61 to 0.60 (gate 1.0) and kc2 from 1.07 to 0.40 (floor
      0.5). The fill costs it return and drawdown against buy-and-hold, not
      Sharpe.
    * (iii) It is not the ruled criterion, which is *"fails at the first
      price"*, a verdict, not a Sharpe shift.
* **P3, attribute door by door:** the pair's two looks as in P1. Hold when
  the fill makes ANY door fail that passes at the decision close, whether or
  not the close passes overall.
  * Holds **8**: S-BG-0239, 7669, 7685, 10696, 10924, 12567, 14325 and 15164.
  * It answers P1's break (iii): a pass that fails both is still checked for
    what the fill alone breaks.
  * **Breaks on:**
    * (i) As P1 (i), two looks.
    * (ii) Six of the eight hold on kc3_fragility alone or with others, and
      kc3 reads close to its bar on several. The knife-edge break (P1 ii) is
      multiplied.
    * (iii) The question becomes whether the fill breaks a door, not whether
      the strategy fails. A strategy that already fails today's judge is
      held "on the fill" for a door it would fail anyway at T2. Since every
      hold is a wait, not a pass, this costs only time.
* **Excluded: release the 12 (no re-check).** It re-opens R-CL814-1, which is
  settled (the pre-adoption checklist's "a settled ruling it re-opens"). It is
  named so that it is not mistaken for P0's opposite.

**Found while measuring, outside the options (logged CL-941, F03, a
ruling):**
* S-BG-11265 is the only strategy that passes at both prices. It stands on
  CHRW.US, whose cached first bar is a junk print 15.8x the next session
  (`data/cache/CHRW_US_ohlcv.csv`: *"1997-10-15,348.0,364.0,336.0,360.0,53.7001"*).
* The kill criteria's buy-and-hold comparator reads *"+0.1845"* at the
  decision close and *"+17.3259"* at the next open, on the same series.
* Its decision-close kc2 ratio is 150.37. That pass stands on a crushed
  comparator.
* Six of the 433 cached daily series carry such a first bar.
* None of P0 to P3 sees it, because each compares two readings of the same
  series.

**What step 1 settles:**
* The holds range from 0 (P2) to 11 (P0), and the options disagree on the
  only two strategies that pass at the close and fail at the fill.
* S-BG-10696 is held by P1 and P3, and missed by P2: its fill effect is
  real and large, but not in Sharpe.
* S-BG-7685 is held by P1 and P3 on a 0.35% kc3 margin.
* Step 2 reads the sources at these breaks: a second look, a changed
  instrument, and a flip between two verdicts.

**Four-step: step 2 of 4**

## Step 2 — graded sources, full text, at each break

**How the sources were read.**
* A research leg (session A2's `research-leg` agent) fetched them on
  2026-11-20. Campbell & Stanley and Gelman & Carlin were refetched as PDFs
  the same day.
* Session A2 then checked every quote below against the saved PDF's own text
  (pypdf extraction, comparing letters and digits). The page given is the
  PDF's page, not the journal's.
* A quote that did not match was dropped, not repaired.
* Grades are on addendum 411's scale: A peer-reviewed and replicated, B a
  practitioner selling something (named), C anecdote, E worth
  pre-registering.

| # | Source (URL read) | Grade | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|---|
| 1 | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth, "Generalization in Adaptive Data Analysis and Holdout Reuse", arXiv:1506.02629 (companion to Science 349:636, 2015). ar5iv.labs.arxiv.org/html/1506.02629 and its PDF | A (Science; the basis of a large literature) | *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself."* (p.1). *"such static approaches do not apply if the estimates or hypotheses tested on the holdout are chosen adaptively"* (p.2). *"Because the predictor is independent of the holdout dataset, such an estimate is a valid estimate"* (p.2). On their mechanism's one-sided variant: *"only one-sided errors will be caught by Thresholdout and only one-sided overfitting will decrease the budget"* (p.19). | Machine learning, where the analyst chooses the next query from earlier holdout answers. Its harm is ADAPTIVITY. It does not analyse a look that can only withhold, nor a decision made from two reads fixed in advance. |
| 2 | Dwork et al., "Preserving Statistical Validity in Adaptive Data Analysis", arXiv:1411.2664 (STOC 2015). ar5iv.labs.arxiv.org/html/1411.2664 and its PDF | A (STOC) | **Argues the other way on a second look:** *"It is well-known that when performing multiple tests on the same data one cannot use significance levels of individual tests"* (p.6). Of their own algorithm: *"the algorithm does not pay for the adaptivity itself but only for the actual harm to statistical validity"* and *"it only pays the price for a round if adaptivity actually causes overfitting"* (p.4). | The statistical-query model. The second and third quotes describe THEIR noise-adding mechanism, which no option here uses. |
| 3 | Bailey & López de Prado, "The Deflated Sharpe Ratio", J. Portfolio Management 40(5), 2014. davidhbailey.com/dhbpapers/deflated-sharpe.pdf (author copy; SSRN returned 403) | A (peer-reviewed and widely adopted. One author was then a practitioner; the paper sells no product) | *"Essentially, DSR is a PSR where the rejection threshold is adjusted to reflect the multiplicity of trials."* (p.9). The expected maximum Sharpe grows *"as the number of independent trials"* N grows (p.8). *"Without this information, it is impossible to assess the relevance of a backtest."* (p.3). | N is the number of INDEPENDENT trials. Whether the pool's 16,954 effective trials are independent is not answered here. Our KC4 is an SPA test, not the DSR. |
| 4 | Harvey, Liu & Zhu, "...and the Cross-Section of Expected Returns", NBER WP 20592 (RFS 29(1), 2016). nber.org/system/files/working_papers/w20592/w20592.pdf | A (RFS; heavily replicated and debated) | **Argues the other way on drift:** *"Our goal is to use a multiple testing framework to both re-evaluate past research and to provide a new benchmark for current and future research."* (p.3). *"For Bonferroni, the benchmark t-ratio starts at 1.96 and increases to 3.78 by 2012."* and *"Both Bonferroni and Holm adjusted benchmark t-ratios are monotonically increasing in the number of discoveries."* (p.23). *"we argue that most claimed research findings in financial economics are likely false."* (p.2). But it also computes a hurdle per year: *"at each point in time, we transform the set of available t-ratios into p-values"* (p.23). | Published cross-sectional equity factors, 1967-2012. It re-evaluates research claims, not a deployed strategy's fill. It supports both readings: "today's hurdle" and "the hurdle of its date". |
| 5 | Campbell & Stanley, "Experimental and Quasi-Experimental Designs for Research" (1963). jwilson.coe.uga.edu/emat7050/articles/CampbellStanley.pdf (a scan) | A (the canonical design text; a framework, so "replicated" does not apply) | Threat 4: *"Instrumentation, in which changes in the calibration of a measuring instrument or changes in the observers or scorers used may produce changes in the obtained measurements."* Threat 1, history: *"the specific events occurring between the first and second measurement in addition to the experimental variable."* (p.11). *"This term refers to autonomous changes in the measuring instrument which might account for an"* O1-O2 difference (p.15). *"Instrumentation is easily controlled where the conditions for the control of intrasession history are met"* (p.20). *"Regression effects are thus inevitable accompaniments of imperfect test-retest correlation for groups"* (p.17). | Experiments on groups of people. "The judge is the measuring instrument" is OUR analogy, not the source's. |
| 6 | Gelman & Stern, "The Difference Between 'Significant' and 'Not Significant' is not Itself Statistically Significant", The American Statistician 60(4), 2006. sites.stat.columbia.edu/gelman/research/published/signif4.pdf | A | **Argues against the rule of P1 and P3:** *"We refer to the fact that changes in statistical significance are not themselves significant."* With *"two independent studies with effect estimates and standard errors of 25"* ± 10 and 10 ± 10, *"the difference is not even close to being statistically significant"*. And *"even large changes in significance levels can correspond"* to small, non-significant changes (p.1). | Two INDEPENDENT studies. Our two arms are paired on the same holdout, so their difference's error is smaller than theirs. Our kc1-kc3 doors are point comparisons with no standard error at all. |
| 7 | Gelman & Carlin, "Beyond Power Calculations: Assessing Type S (Sign) and Type M (Magnitude) Errors", Perspectives on Psychological Science 9(6), 2014. sites.stat.columbia.edu/gelman/research/published/retropower_final.pdf | A | *"Using statistical significance as a screener can lead researchers to drastically overestimate the magnitude of an effect"* (p.7). *"In noisy, small-sample settings, statistically significant results can often be misleading"* (p.1). *"when the preliminary results appear interesting, they are most likely biased toward unrealistically large effects"* (p.2). | Low-power psychology and medicine. Our judge's power is unknown. It bears on every legacy pass, under every option. |

**NOT USED (no full text this run; nothing is quoted from them):**
* Perold (1988): paywalled.
* Zollner & Pritchard (2007): behind a verification wall.
* Shadish, Cook & Campbell (2002) and Holland (1986): not fetched.
* One clause of source 1 (the "overfitting budget" sentence of its §4.1)
  did not match the PDF's text and is dropped.

**What the sources say at each break of step 1:**

* **P0's break: the judge's drift.**
  * Source 5 names it. A changed instrument (*"changes in the calibration of
    a measuring instrument"*) and intervening events (*"history"*; here, the
    costs and a larger trial pool) are each a rival explanation of an O1-O2
    difference.
  * A same-session comparison on a fixed instrument controls both (*"easily
    controlled where the conditions for the control of intrasession history
    are met"*). That is the pair's structure: both arms on the same day,
    through the same judge.
  * **Source 4 argues the other way.** It applies today's grown hurdle to
    past discoveries and counts what falls, so a pass that fails today's
    judge at any price is simply not established. That is P0's reading.
  * Source 3 supports the premise that a fail can come from the trial count
    alone. Its rejection threshold rises with N, and N here went from 2-5 to
    16,954.
  * **The sources do not settle which reading binds; addendum 665 does.**
    665 is about the fill (*"fails at the first price we could really have
    traded"*). The judge's drift is a different question, and R-CL814-1's
    step 3 left it to the existing T2 gates, as its O1 did.
* **Break (i) of P1 and P3: two looks.**
  * Source 1's harm is adaptivity: choosing the next query from earlier
    answers. The pair's two reads are both fixed before either is made, and
    its decision can only withhold.
  * Source 2 argues the other way: several tests on the same data lose their
    individual significance levels.
  * **No source covers a hold-only look.** The leg searched sources 1 and 2
    in full for one. It is grade E, worth pre-registering, and step 4 does.
* **P1's breaks (ii) and (iv): a flip between two verdicts.**
  * Source 6 is direct: a change in significance is not itself significant.
  * It transfers to KC4's p-values, and only partly to the kc doors, which
    are point comparisons with no standard error. S-BG-7685's kc3 is 0.35%
    short of its bar, a margin any cost revision moves.
  * A rule that holds on a flip will hold on knife edges. A rule that holds
    on the SIZE of the change (P2) needs a new number, k.
* **P3's break, and every option's selection.**
  * Sources 5 (regression) and 7 (the significance filter): the 12 were
    selected by passing, so a second, correlated reading of them is expected
    to come out lower whether or not the fill matters. That pushes P0
    toward holding.
  * The pair's close arm is a second reading of the SAME selected set on
    the same day. The regression therefore appears in both arms, and the
    contrast between them removes it.
  * Only the pair-based options (P1, P3) have that control.
* **P2's break (ii): S-BG-10696.**
  * No source bears on it.
  * The kc doors measure return and drawdown against buy-and-hold, which a
    Sharpe shift does not see. That is a property of the judge, measured in
    step 1.

**Four-step: step 3 of 4**

## Step 3 — refine, and the recommendation

**A fact found while refining** (derived from data: the live
`bg_passes.jsonl`, first row of each of the 12). Every legacy pass row
records the door set its judge had in `g1_doors`. All 12 carry the same
eight:
* cost_speed_limit
* drawdown_envelope
* kc1_risk_gate
* kc2_return_floor
* kc3_fragility
* parameter_plateau
* regime_lag
* sample_sufficiency

Each row also carries KC4 (`kc4_spa_p`; legacy p 0.0002 to 0.0474) and
`effective_trials` (2 to 5).

The cross-rule KC4 door ("XR") is on none of them: it was added after the
legacy judgements. drawdown_envelope has since been retired from today's
judge. So the doors a pass was judged on are KNOWN per row and need no
reconstruction.

**P3L, the refined option.** It keeps P3's attribution but restricts it to
the doors the pass was judged on.
* Two counted looks on the same day, through the same judge and series:
  the decision close and the worst executable fill.
* **A pass WAITS when a door named in its own legacy row (its `g1_doors`,
  plus KC4) passes at the decision close and fails at the fill.**
* XR and any other door added since cannot hold it "on the fill". A door
  the row names but today's judge no longer runs (drawdown_envelope) is
  read as absent, not as passing.
* On today's stores P3L holds the same 8 as P3:
  * S-BG-0239 (KC4, p 0.0122 at the close, 0.0517 at the fill);
  * S-BG-7669, 7685, 12567 and 14325 (kc3_fragility);
  * S-BG-10696 (kc1, kc2 and kc3);
  * S-BG-10924 (kc2_return_floor);
  * S-BG-15164 (sample_sufficiency and kc3).
  It would differ from P3 only where XR alone flips, which no row does today.

**Refining each break:**

* **The judge's drift (P0's break).** P3L compares two readings taken by one
  instrument in one session. Source 5's control is *"easily controlled where
  the conditions for the control of intrasession history are met"*. A door
  that fails at both prices is not attributed to the fill. Today that
  releases the 3 that P0 holds for drift alone: S-BG-0238, 8878 and 10385.
  They go on to the existing T2 gates, as R-CL814-1's O1 left the drift
  question.
* **The fails-both hole (P1's break iii).** P3L checks every door
  separately, so a pass that already fails an unrelated door at the close is
  still held when the fill breaks one of its own. 6 of P3L's 8 are such
  passes, and P1 would let all 6 through.
* **Selection and regression (sources 5 and 7).** Both arms read the same
  selected set on the same holdout, so the regression appears in both and
  the contrast removes it. P0 has no such control.
* **Knife edges (source 6; P1's break ii).** These are NOT refined away.
  S-BG-7685 (kc3 0.35% short) and S-BG-0239 (KC4 p 0.0517 against 0.05)
  are held on margins any cost revision moves.
  * This is addendum 665's own criterion: it is written as a verdict at
    two prices (*"passes at the decision price but fails at the first
    price"*), so the knife edge belongs to the ruled rule, not to the
    option.
  * Replacing the verdict with a size-of-change test (P2, with its k)
    would amend that rule. That is §51's route, never taken in the same act
    as a build (R3).
  * Every hold is a WAIT that lifts on finer data or a measured delay
    (build-plan seam 7), never a refusal.
* **Two looks (break i of P1 and P3).** The cost of the second counted look
  is computed, not argued (derived from data: `data/trials/kc4_pool.jsonl`,
  237,373 rows on 2026-11-20, `pool_deflation.expected_bar_change`):
  * 12 trials: 1.0000020;
  * 24 trials: 1.0000041.
  Both reads are fixed before either is made, and both are hold-only.
  Whether a hold-only pair is safe is the grade-E question step 4
  simulates. **It is a departure from the ruled text's "once", and that is
  the main reason this is Hussain's.**
* **What P3L still misses (stated so step 4 can measure it).** Take a
  legacy door that today's judge has made stricter (a moved threshold or a
  larger trial count), so that it fails at the close. If the fill would
  ALSO break it, P3L cannot see the fill there, because the door fails at
  both prices. P0 catches that case, and holds every drift fail with it.

**THE RECOMMENDATION (stated before the pre-registration, and provisional
until step 4): P3L.**
* It is the only option that both separates the fill from the judge's drift
  (P0 cannot) and checks every pass for the fill (P1 cannot).
* It reads only what the legacy row already records, and it sees the
  return-and-drawdown effect P2 is blind to.
* It departs from "once" (two looks, 24 counted trials; bar change
  1.0000041), and it holds knife edges because the ruled criterion does.

**The options as they would go to Hussain:**

| | What a pass waits on | Holds today | Looks |
|---|---|---|---|
| **A (recommended)** | P3L: a door of its own legacy judgement passes at the close and fails at the fill | 8 | 2 |
| B | P1: the whole verdict passes at the close and fails at the fill | 2 | 2 |
| C | P0, as built: the fill fails today's judge | 11 | 1 |
| D | P2: a Sharpe fall of k standard errors (k to be ruled) | 0 at k >= 1 | 1 |

**Step 4 will measure** recall and false holds against the truth addendum
665 defines (a pass the LEGACY judge would fail at the fill). It covers drift
levels from none to large, and fill effects from none to large. It is a
simulation: no live judge, no live store.

**Four-step: step 4 of 4**

## Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_cl814_2_attributable_pair.py`, committed alone after this
section. It prints to stdout only and writes no file. Nothing in it may differ
from this section; where it must, the results say so and why.

**THE WORLD (grade E: a proxy of the judge, not the judge)**, in door-margin
units, where 1 is one holdout standard error. All figures below are chosen a
priori, with the reasoning given; none is derived from data.

* Each candidate has 4 LEGACY doors (proxies for kc1, kc2, kc3 and KC4; door
  4 is KC4) and 1 NEW door (the proxy for XR).
* **Decision-close reading:** c_j = mu_j + e_j, with mu_j ~ N(0.5, 1) and
  e_j ~ N(0, 1). e_j is the holdout's own noise and is SHARED by both arms,
  because both read the same holdout. The 0.5 makes a typical door pass more
  often than it fails, as legacy passes did.
* **Fill effect:** each candidate draws one family.
  * NONE: d = 0, half the candidates.
  * SMALL: d ~ U(0, 0.3), 30%.
  * GAP: d ~ U(0.5, 1.5), 20%.
  The family shapes are R-CL814-1's, carried over; the mix is chosen a
  priori.
* **Fill reading:** f_j = c_j - a_j * d - h_j, with a_j ~ U(0.5, 1.5) per
  door (a fill moves doors by different amounts) and h_j ~ N(0, 0.2^2).
  h_j is the part of the fill reading not shared with the close; it is
  small because both arms read the same bars.
* **Legacy judge:** threshold 0 on each legacy door. A candidate is a
  LEGACY PASS when all four c_j >= 0. Only legacy passes enter; this is the
  selection that sources 5 and 7 warn about.
* **Today's judge, at drift level D in {0, 0.3, 0.6, 1.0}:**
  * each legacy door's threshold is t_j = D * b_j, b_j ~ U(0, 1), so some
    doors are stricter and some barely move;
  * the new door is present when D > 0. Its close reading is
    g_c = nu + e, nu ~ N(1, 1), e ~ N(0, 1). Its fill reading is
    g_f = g_c - a * d - h. Its threshold is 2D, so it fails more often as D
    grows.
* **Truth T665 (addendum 665's literal case):** the LEGACY judge fails the
  fill, meaning some legacy door has f_j < 0. Every candidate passes at the
  close by selection.
* **Null (for C4):** mu_4 < 0, meaning no true KC4 edge.

**THE POLICIES, read on today's judge:**
* **P0:** hold when the fill fails today's judge (any legacy f_j < t_j, or
  g_f < 2D).
* **P1:** hold when the close passes today's judge AND the fill fails it.
* **P3:** hold when ANY door, legacy or new, has close >= threshold and
  fill < threshold.
* **P3L:** as P3, on the four legacy doors only.
* **P2:** hold when f_4 - c_4 <= -k, at k = 1. It is also reported at
  k = 0.5 and k = 2, because k is unruled.
* **ALL (a plant):** hold every pass.

**SEEDS AND SIZE.**
* Fixed seeds 8142, 1120 and 20261120, plus one fresh seed through
  `--seed`, not equal to a fixed one.
* 50,000 candidates per (D, seed), before selection.
* Rates carry Wilson 95% intervals.

**CRITERIA, for P3L. Each must hold at every D, on every fixed seed and on
the fresh seed:**
* **C1, coverage of the ruled case:** recall of T665 (held / T665) >= 0.90.
  Chosen a priori: a re-check that misses more than one ruled case in ten
  is not the ruled re-check.
* **C2, drift is not held:** false-hold rate (held / not T665) <= 0.10.
  Chosen a priori, the mirror of C1.
* **C3, better than the alternatives:** recall minus false-hold rate for
  P3L is at least P1's and at least P0's, at every D >= 0.3.
* **C4, hold-only does no harm:** the share of nulls among the passes left
  UNHELD under P3L is at most the share among all legacy passes, plus 0.01.
  This is the grade-E question of step 2: whether a hold-only pair can
  leave a worse set behind.

**THE PLANTS (R24):**
* **RED:** ALL fails C2 at D = 0. P0 fails C2 at D = 0.6, which is the
  drift hold step 1 measured.
* **GREEN twin:** P3L at D = 0 has recall 1.0 and false holds 0.0. At D = 0
  every threshold is 0, so P3L's rule IS T665. This runs on the same
  `simulate()` path.

**THE DECISION RULE, stated now:**
* If P3L meets C1 to C4 everywhere, the recommendation (A) stands.
* If P3L fails any criterion and another option meets all four, the
  recommendation changes to that option, and the results say so.
* If no option meets all four, A stands as provisional, the failing
  criterion and the D at which it fails go into the ask, and nothing is
  re-tuned to pass.

**WHAT THIS DOES NOT TEST:**
* the real judge;
* the knife-edge question (source 6), which belongs to addendum 665's
  criterion, not to the option;
* the cost of the second look, which is computed in step 3
  (expected_bar_change 1.0000041).

## Step 4 — results

**The run.**
* Pre-registration: **fd123bbd**.
* Gate: `scripts/mc_cl814_2_attributable_pair.py`, committed alone at
  a704d549. It was not edited after; a smoke run at 2,000 rows before that
  commit only checked that it executes.
* Run 2026-11-20 at 50,000 candidates per cell, on the fixed seeds 8142,
  1120 and 20261120 and the fresh seed 74219: 16 cells, 4.3 s.
* Each cell holds 8,160 to 8,428 legacy passes, of which 31.0% to 32.9% are
  addendum 665's case (T665).
* The ranges below span the four seeds.

| Policy | D = 0 recall / false holds | D = 0.3 | D = 0.6 | D = 1.0 |
|---|---|---|---|---|
| P0, as built | 1.000 / 0.000 | 1.000 / 0.514-0.526 | 1.000 / 0.729-0.750 | 1.000 / 0.902-0.908 |
| P1, the pair | 1.000 / 0.000 | 0.342-0.366 / 0.088-0.097 | 0.161-0.171 / 0.073-0.078 | 0.041-0.047 / 0.035-0.036 |
| P3 | 1.000 / 0.000 | 0.764-0.780 / 0.147-0.150 | 0.672-0.708 / 0.186-0.194 | 0.610-0.623 / 0.195-0.207 |
| **P3L (A)** | **1.000 / 0.000** | **0.746-0.769 / 0.112-0.119** | **0.651-0.687 / 0.160-0.166** | **0.587-0.602 / 0.173-0.188** |
| P2, k = 0.5 | 0.491-0.522 / 0.044-0.048 | 0.501-0.529 / 0.047-0.053 | 0.511-0.541 / 0.044-0.050 | 0.497-0.515 / 0.039-0.052 |
| P2, k = 1 | 0.257-0.280 / 0.007-0.010 | 0.256-0.289 / 0.008-0.011 | 0.257-0.282 / 0.007-0.011 | 0.261-0.268 / 0.007-0.012 |
| P2, k = 2 | 0.012-0.020 / 0.000 | 0.016-0.017 / 0.000 | 0.014-0.019 / 0.000 | 0.012-0.017 / 0.000 |
| ALL (plant) | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 |

**Against the pre-registered criteria, for P3L:**
* **C1 FAILS** at every D >= 0.3. Recall is 0.587 to 0.769, against 0.90.
* **C2 FAILS** at every D >= 0.3. False holds are 0.112 to 0.188, against
  0.10.
* **C3 HOLDS.** P3L's recall minus false holds is at least P1's and P0's at
  every D >= 0.3, on every seed.
* **C4 HOLDS.** The share of nulls among unheld passes is at most the base
  share plus 0.01 everywhere (for example, at D = 0.6: 0.1405 against a base
  of 0.1461). A hold-only pair leaves no worse set behind.

**Plants:** all behave.
* RED: hold-all fails C2 at D = 0.
* RED: P0 fails C2 at D = 0.6 (false holds 0.729 to 0.750).
* GREEN: P3L at D = 0 is exact (recall 1.000, false holds 0.000).

**No option meets C1, C2 and C4 everywhere.** The gate prints *"options
meeting C1, C2 and C4 everywhere"* as False for every one. So by the
pre-registered decision rule, **A (P3L) stands as provisional**, and C1 and
C2's failures at D >= 0.3 go into the ask. Nothing was re-tuned.

**What the results say** (grade E, a proxy; the real judge was not run):

1. **Once the judge has drifted, no option built on today's judge
   reproduces addendum 665's own verdict.** The trade is between catching
   the ruled cases and holding drift:
   * P0 catches all of them and holds most drifters: false holds 0.51 at
     D = 0.3, up to 0.91.
   * P1 holds few drifters, but its recall collapses with drift (0.04 at
     D = 1).
   * P3L is the best balance (C3) and still misses a quarter to two fifths
     of the ruled cases, while holding a tenth to a fifth of the rest.
2. **P3L's misses are what step 3 predicted.** A legacy door that today's
   judge fails at both prices hides the fill's effect on that door. On the
   real 12, that is KC4 on the six passes whose KC4 p has crossed 0.05 at the
   decision close since their legacy reading. For example, S-BG-10924:
   legacy 0.0474, today 0.1713.
3. **P2 is not a remedy.** At any k its recall is 0.54 or below, at every D.
4. **The only exact row in the table is D = 0: a judge with the legacy
   thresholds.**
   * This points to an option the four steps did not break: re-check
     through the judge AS IT WAS on the pass's date. That means the loop
     code at the pass's commit, the KC4 pool filtered to rows dated before
     it, and the cost registry resolved at that date (it is bitemporal).
   * That is Harvey, Liu & Zhu's *"at each point in time"* reading.
   * It is NOT recommended here. It is unbuilt and unbroken, and a new
     option needs its own four steps.
   * It goes to Hussain as a named possibility, not as an option.

**THE ASK, as it now stands (R-CL814-2):**
* **Option A (recommended, provisional):** P3L.
  * Holds 8 of the 12 today.
  * In simulation, under drift, it catches 59% to 77% of addendum 665's
    cases and holds 11% to 19% of the rest. It fails the pre-registered 90%
    and 10% bars and is the best of the four.
  * Two counted looks (bar change 1.0000041).
* **Option B:** P1, the whole-verdict pair. Holds 2. Recall 4% to 37%
  under drift.
* **Option C:** P0, as built. Holds 11. Catches every case and holds 51% to
  91% of the rest under drift. One look.
* **Option D:** P2 at a ruled k. Holds 0 today. Recall 54% or below at any
  k.
* **Named, not an option:** the judge of the pass's date, the only exact
  route in the simulation. A new four-step if he wants it.

**Simulation leg:** scripts/mc_cl814_2_attributable_pair.py

**Agreement:** the legs agree on the main finding. A fail at the fill under
today's judge does not by itself show addendum 665's case.
* **The code leg** (the two-arm dry run on the live loop): 9 of the 11
  as-built holds also fail at the decision close.
* **The record leg:** the legacy rows' `g1_doors` and `effective_trials`
  show a judge that has since gained a door and some 16,950 effective
  trials.
* **The research leg:** source 5's instrumentation threat, with source 3
  and source 4's rising hurdle.
* **The simulation:** P0's false holds run from 0.51 to 0.91 under drift.

They DISAGREE on the remedy:
* The research leg points to a same-session paired comparison (source 5).
* The simulation shows that pairing on today's judge still misses 23% to
  41% of the ruled cases once the judge has drifted. Only the judge of the
  pass's date is exact there.
* Source 4 argues that today's hurdle should simply apply, which is P0.
* Source 6 argues against any flip rule, which addendum 665's own criterion
  is.

The real 12 sit where the legs disagree. S-BG-10696's effect is large in
return and drawdown but absent in Sharpe, so a Sharpe-only reading (P2)
would contradict the code leg.

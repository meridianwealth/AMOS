# R-CL140-141 — the holdout's discipline, and the dominance the paper actually defines

*Written 2026-10-08 by the session that folded `F01-JUDGE-VALIDATION-SET`'s
remainder. Companion to `research/R-F01-selection-overfit.md`, which wired the
four validators in SHADOW and left these two rows open by name.*

**SCOPE, and it is narrower than the cluster.** `CL-25`–`CL-29` were folded as
`L28 CR-SELECTION-SHADOW` (ledger addendum 639) and are not re-done here. This
note covers exactly two things: **CL-140**, whose two rulings Hussain gave in
session on 2026-10-08 (addenda 642 and 643) and whose build was explicitly left
undone by the commit that landed the first clause; and **CL-141**, which needed
no ruling.

---

## 1. Station 1 — the rows' own figures, re-measured

The handover records that station 1 has corrected a row's own figure in nine of
nine clusters. Here it does not: **CL-140's figures reproduce, and have drifted
upward because the loop is running.**

Measured by this session on 2026-10-08 over `data/loop_state/bg_passes.jsonl`
and `data/loop_state/bg_failures.jsonl`:

| what | addendum 642 said | this session measured |
|---|---|---|
| rows on the two stores | 5,454 | **5,461** |
| distinct cells | 3,199 | **3,200** |
| cells judged more than once | 899 | **902** |
| most reads of one cell | 19 | **20** |
| final-pass rows from re-read cells | 14 | **15** |
| verdicts that ever flipped from the first read | 1 | **1** |
| flips that were fail → pass | 0 | **0** |

The one flip is `CHFSGD.FOREX stretch_reversion 1d`, PASSED 2026-09-09 and
re-read 2026-10-02 reading FAILED. **No pass on the record was ever won by a
retake**, which is what makes the build below a no-op on the existing book
rather than a re-judgement of it.

**One figure the rows do NOT state, and it decides the whole design.** How much
NEW data a re-read actually sees. Over the 2,261 successive-read pairs, 537
carry an observation count on both rows (the rest predate the `g1_door_values`
field of 2026-09-19), and the holdout rolls forward by a **median of 7
observations** between adjacent reads — min 5, max 122, never zero and never
negative. Against that, the later row's own MinTRL requirement has a **median
of 12,547 bars** over the 1,217 rows where it is finite, and **923 rows carry
an infinite MinTRL** (holdout Sharpe at or below zero). Derived from data, the
stores named above.

---

## 2. CL-140 — the three legs

### Leg 1 — the graded sources

| grade | source | read how | what it settles |
|---|---|---|---|
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth, *Generalization in Adaptive Data Analysis and Holdout Reuse* (arXiv 1506.02629v2) | full text, by the session that wrote addendum 642 | that re-judging until a pass is ADAPTIVE reuse: *"such static approaches do not apply if the estimates or hypotheses tested on the holdout are chosen adaptively"*, naming *"checking a stopping condition"* |
| A | Bergmeir, Hyndman & Koo 2018, *A Note on the Validity of Cross-Validation for Evaluating Autoregressive Time Series Prediction* | full text, by the session that wrote addendum 643 — **the opposing source** | that gapless CV is fine *"as long as the models considered have uncorrelated errors"* and *"In the case of correlated errors, the CV procedure will be biased"*; our overlapping holds are serially correlated, so the embargo stands |
| A | Wald's SPRT, with the Wald–Wolfowitz optimality result | reference summary, by the addendum-643 session | the family the forward e-process belongs to |
| B | López de Prado's purging-and-embargo chapter | **CITED AND NOT QUOTED** — shapes nothing here | — |

**Both A sources were read in full text by the sessions that wrote the
rulings, in this tree, and both reversed that session's first
recommendation.** They are carried forward rather than re-read, and the ledger
addenda are their record. This note adds no new literature on CL-140, because
the question is no longer open: it was ruled.

### Leg 2 — the measurement on our own stores

Section 1 above, plus the decisive replay. Running the shipped
`holdout_discipline.decide` over **every judgement on the record**:

| decision | count |
|---|---|
| `FIRST_READ` | 3,200 — exactly one per cell |
| `UNDECIDABLE` | 1,715 |
| `FAIL_OF_RECORD_STANDS` | 537 |
| `PASS_STANDS` | 9 |
| `RETRY_ALLOWED` | **0** |

and the clamp changes **0** recorded verdicts.

**The before-and-after, stated as a behaviour change and not as a green test.**
2,261 of 5,461 judgements (41.4%) would not have been made. The set of PASSED
CELLS is **identical — 15 either way**. What disappears is 8 duplicate pass
ROWS for cells that had already passed, and **one revocation**, which is
section 4.

**`RETRY_ALLOWED` is 0 and that is the ruling's arithmetic, not a bug.** At 7
new observations a read against a MinTRL in the thousands, a failed cell waits
years for a legitimate retry, and a cell with an infinite MinTRL waits forever
— correctly, since it has no edge to establish. Nothing about the ruling was
adjusted to make this look reasonable (R3). The figure that would change it is
the holdout's SIZE: R-CL-18's MinTRL-sized rolling window is still unbuilt and
the holdout is 25% by count, which `R-F01-selection-overfit.md` already records
as a separate open item.

### Leg 3 — the simulation

`scripts/mc_cl140_holdout_discipline.py`, seeds 7 and 11 fixed plus the run
day. **GREEN: 36 of 36 plants RED across 3 seeds, 9 of 9 twins GREEN**, and the
artifact is byte-identical on a repeat run at one seed (the handover's own
lesson, after a gate's figures moved between runs on `hash()` randomisation).

Nine of the twelve declared plants are CL-140's, every one of them permissive —
the only direction that matters, because a gate that refuses too much loses
nothing the rulings let the estate act on.

**And leg 1b, which nearly was not there.** A gate that refuses EVERYTHING
passes all nine plants, and on the live book this gate's `RETRY_ALLOWED` count
is 0 of 5,461 — so "it never allows anything" is indistinguishable from "it is
broken" on the record alone. Leg 1b constructs the case the ruling does permit
and requires it ALLOWED and COUNTED. That is the handover's §5 I4 lesson:
discrimination is two conditions, and refusals alone are one.

**Agreement:** the three legs agree, and they agree on something sharper than
each says alone. Dwork et al. say adaptive reuse of a holdout breaks the static
multiple-testing account; the stores say the reuse is real (902 cells, up to 20
reads) but that it has not yet cost a false pass (0 fail → pass flips in 2,261
re-reads); and the simulation says the shipped gate catches every permissive
defect while still permitting the retry the ruling allows. The one place they
could have disagreed is the SIZE of the harm, and there the stores explain why
the literature's alarm has not yet materialised: 642's own simulation puts
P(a null cell ever passes) at 0.088 over 19 reads when each read adds one bar
against 0.631 when each adds a fresh 250-bar window, and our reads add a median
of 7 bars. **The estate has been reusing its holdout in the cheap way.** That
is luck about the accrual rate, not a property of the design, which is why the
gate is worth having before the rate changes.

### What broke on the way, and it was load-bearing

**The build measured the roll-forward from the VERDICT OF RECORD instead of
from the most recent read, and that was wrong in the permissive direction.**
Once a cell takes one legitimate retry its distance from the first read only
grows, so every later sweep would clear the bar and the cell would be
re-judged forever on a block of new data it had already spent — CL-140's own
fault, reintroduced one level up. Addendum 643's text is *"applied between
reads"* and R-CL-17's is *"an embargo of one maximum holding period separates
**adjacent** windows"*. Fixed to read `prior[-1]` for the distance, the
requirement and the embargo, and `prior[0]` for the verdict alone.

**It was found by a test whose own arithmetic was wrong.** The test asserted a
refusal where the clauses give a retry; chasing which of the two was wrong
found the module. Recorded because the lesson is not "write more tests" — it is
that a test disagreeing with the build is a question about both, and the
cheaper answer is the one to distrust.

**A second real defect, found by reading rather than by a failure:** a cell's
pass lives in `bg_passes.jsonl` and its fail in `bg_failures.jsonl`. Each file
is append-only and so in order; the CONCATENATION is not. Reading the passes
first makes a cell that failed in September and passed in October read as a
PASS of record — sending it down 643 (1)'s unconditional refusal where the
ruling puts it on 643 (2)'s retry path, and the inverse case makes a passed
cell retryable, which 643 (1) forbids outright. The one case the whole cluster
turns on, inverted by a file-read order. `read_prior` now sorts, and a
hand-assembled out-of-order list raises instead of answering.

**A third, caught by the gate's own anti-vacuity leg rather than by me:** the
loop caches a REDUCED row (five fields) rather than 5,461 deep JSON objects. A
projection that drops a field reads `UNDECIDABLE` and looks conservative, which
is how a gate goes quietly vacuous. Verified decision-identical to the full
rows on all 5,461 — 0 mismatches, every decision, every requirement, every
embargo.

---

## 3. CL-141 — three statistics were shipped as four

### The row holds, and the paper is more explicit than the row says

CL-141: *"`PBOResult.stochastic_dominance` is not stochastic dominance — it is
the sign of `performance_degradation`, so two of CSCV's four statistics are
one."* Confirmed: the shipped field is `median(winner_oos) > median(median_oos)`
and `performance_degradation` is the difference of those same two medians,
measured identical in 200 of 200 random trial sets by the L28 session.

### Leg 1 — the graded sources

| grade | source | read how | what it settles |
|---|---|---|---|
| A | Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting* | **full text, read from source by this session** (fetched, extracted with `pypdf`, 34 pages) | the definition, verbatim: *"first-order stochastic dominance occurs if Prob [Rn* >= x] >= Prob [Mean(R) >= x] for all x, and for some x, Prob [Rn* >= x] > Prob[Mean(R)>= x]"*, and SD2 as *"SD2[x] = integral(-inf,x] (Prob [Mean(R)<=x] - Prob [Rn*<=x])dx >= 0 for all x, and that SD2[x] > 0 at some x"* |
| A | Linton, Maasoumi & Whang, *Consistent Testing for Stochastic Dominance under General Sampling Schemes* | **full text, read from source by this session** — **the opposing source** | that the naive route is not an inference: McFadden's and Barrett & Donald's tests hold *"in the case where the prospects are mutually independent, and the data are i.i.d."*, and of Klecan-McFadden *"the proof that their critical values were consistent is only valid in the i.i.d. over time case"* |
| B | the CRAN `pbo` R package | **CITED AND NOT QUOTED** — the PDF would not extract; shapes nothing | — |

**THE PAPER CONTRADICTS ITSELF, and both readings are shipped rather than one
chosen.** Its §3.3 prose asks *"whether the distribution of Rn* across all
c∈CS stochastically dominates over the distribution of all R"*; its Figure 4
plots *"the cumulative distribution function of Rn* across all c∈CS (red line)
and R (blue line)"*; its §3.4 names the alternative as *"randomly choosing one
model configuration among the N alternatives"*. Three places say **R pooled**.
The formula says **Mean(R)**. Both are defensible — pooled `R` is what a random
pick actually faces, `Mean(R)` is what a random pick is worth in expectation
per split, and `Mean(R)` is the less dispersed — so `first_order_dominance`
takes the three-against-one reading and `first_order_dominance_vs_mean` takes
the formula's. Same precedent as `pbo.py`'s own header, which corrects the
paper's stated 12,780 combinations to the enumerated 12,870 rather than
carrying it.

**THE OPPOSING SOURCE CHANGED THE DESIGN AND IS NOT JUST CITED.** LMW's point
is exactly our situation — *"Accommodating generic dependence between the
variables which are to be ranked is especially necessary in many substantive
empirical settings where ... returns on different funds are compared in the
same or interconnected markets. We are not aware of any evidence suggesting
either that such prospects are independent or exchangeable"* — and CSCV's
12,870 winner scores come from splits that SHARE blocks of one return series.
Their remedy is subsampling critical values. **So no p-value and no critical
value is attached**: the fields report what the paper itself says can be
*"verified visually"*, and `dominance_violation` reports the MARGIN, because a
bare boolean over dependent empirical CDFs carries no size.

### Leg 2 — our own measurement, and leg 3 — the simulation

Grade D, this estate's own simulation, seed 20261008, in
`scripts/mc_cl140_holdout_discipline.py` leg 2 and the build's own break test:

* **`_ecdf_suprema` agrees with a brute-force CDF evaluation exactly** — 0.0
  maximum disagreement over 300 deliberately tie-heavy worlds. Ties are the
  whole difficulty and they are not hypothetical: CSCV's splits share blocks,
  so equal OOS scores are common, and reading mid-tie compares `F_a(x)` with
  `F_b(x-)` and manufactures a violation out of a tie.
* **The paper's own implication holds**: first-order dominance true with
  second-order false, **0 times** in 400 worlds and 0 across every world the
  gate computes. *"First-order stochastic dominance is a sufficient condition
  for second-order stochastic dominance"* — the paper's words, now a pinned
  invariant.
* **It discriminates, which is power AT a controlled size.** At S=8 with 16
  trials over 512 bars, 60 worlds each: SD1 power **0.40–0.53 at size
  0.00–0.02** across three seeds. At the judge's own shape (S=16, 16 trials,
  4,500 bars) a pure-noise world reads SD1 `False` at violation 0.3774 and a
  planted-edge world reads `True` at 0.0000. SD2, the paper's *"less
  demanding"* criterion, reads `True` on 27 of 100 noise worlds against 92 of
  100 planted: real power, and a size a reader must be told about — which is
  why both are reported and neither is called the answer.
* **Identical distributions do not dominate**, so the paper's *"at least for
  one outcome the former is strictly below the latter"* is enforced rather
  than approximated.
* **The fast and exact paths agree** on every new field, 0 disagreements in 25
  worlds, so the opt-in block-moment route did not quietly become a different
  statistic.

**AND THE FINDING THAT MAKES THE CORRECTION WORTH SHIPPING.** Over 240 mixed
worlds, the new field is **strictly stronger than PBO rather than collinear
with it** — which is the very test CL-141 applies to the field it accuses:

* PBO reads OVERFIT while SD1 reads dominance: **0 of 240**. Dominance implies
  PBO clears.
* PBO clears while SD1 refuses: **112 of 240 (47%)**, one example at
  `pbo = 0.057` with a violation of 0.0018 — a backtest PBO calls clean whose
  selected configuration does not dominate a random pick.
* It agrees with the mislabelled `stochastic_dominance` on **124 of 240**, a
  coin toss.

**Agreement:** the paper, the opposing source and our simulation agree on the
shape of the answer and disagree about nothing material. The paper gives the
criterion and contradicts itself about one argument of it, which is settled by
shipping both readings and quoting all four of its statements. LMW says the
criterion cannot be tested here with a valid critical value, and the
simulation does not claim one — it measures a separation instead, and the
separation is real (power 0.40–0.53 at size 0.00–0.02). The one thing that
could have sunk the build is collinearity with PBO, since that is CL-141's own
complaint about the shipped field; measured, it is one-directional and
disagrees on 47% of the cells PBO clears.

**What is NOT done.** The shipped `stochastic_dominance` field is **left
exactly as it is**, and `test_stochastic_dominance_is_the_sign_of_degradation_
and_this_is_pinned` still pins the defect. R3 forbids moving a check to suit a
build, and `tests/test_backtest_measures.py::test_a_clean_sweep_is_not_flagged_
as_overfit` asserts the shipped field. Retiring it is a third act with its own
before-and-after over every recorded row that carries it.

---

## 4. What this build left open, each with its owner

* **`CL-150`, logged through the door this session** (class K03, new cluster
  `F50-PASS-CANNOT-BE-REVOKED`), and it is addendum 643's own stated re-open
  condition: *"forward monitoring found unable to act on a pass the judge
  would have revoked."* The gate above refuses the one revocation on the
  record, and 643 assigns a pass's later life to forward monitoring — but
  `adaptive_apex/testing/promotion_judge.py`, which carries *"promote · hold ·
  demote · retire"* and the `retire_dead_edge` route, has its only
  first-party caller in `scripts/t2_live_run.py`, which is NOT in
  `scripts/daemon_manager.py`'s `LOOPS`. What the tester loop does run is
  `decay_monitor.run_monitor`, and every consumer of the lessons it files is a
  reader or an instrument-level odds input; none changes a strategy's state.
  The revoked cell reached that stage — `data/tester/registry.jsonl` carries
  `S-BG-7669` with `scorecard_status: passed`, `verified_on: 2026-09-11`.
  **Hussain's**: what a forward decay flag DOES to a passed strategy is a
  governance call, and 643's break-test found no policy separates a lucky pass
  from a real one inside three years at these effect sizes, so a default would
  be a fiat. Not built, deliberately.
* **The 1,715 `UNDECIDABLE` reads are a data-shape consequence, not a design
  one.** They are rows written before `g1_door_values` (2026-09-19) and they
  decay on their own as the loop runs: every cell's next judgement carries the
  field. No build is owed; stated so a later session does not read 1,715 as a
  gate that cannot decide.
* **One expected transient, named by a concurrent session rather than found
  here, and it is not open work.** Session -10 is building F43/CL-142
  (R-TB-4's trusted prefix at the sweep's loader), which narrows a cell's
  series to the prefix its own sidecar trusts. Every judged row already on
  disk recorded its holdout length BEFORE that slice existed, so on the first
  sweep after it lands **870 of 5,105 cells** have a series one bar shorter
  than their own last row recorded; the roll-forward goes negative once and
  this gate refuses for a reason that is the truncation rather than a lack of
  new data. **Fail-closed, so it cannot manufacture a permission**, and it now
  has its OWN named state and reason rather than sharing the shortfall
  branch's — a reader meeting "rolled forward -1 observations" would go
  hunting a loader defect. A one-off step, not a standing condition: from the
  second sweep both sides of the comparison are post-change. The other
  direction -10 measured is benign for the opposite reason — a bar withheld
  on run N and admitted on run N+1 makes the holdout grow by more than the
  new bars, but the withheld bar was never consumed by any earlier
  judgement, so it is new data and not a second look.
* **Retiring `stochastic_dominance`** — section 3's last paragraph. Its own
  act.
* **R-CL-18's MinTRL-sized rolling holdout** is still unbuilt, and it is the
  one number that would move `RETRY_ALLOWED` off zero. Carried from
  `R-F01-selection-overfit.md` rather than newly found.

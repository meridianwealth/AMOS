# R-CL722-P1 — where EB_HC lives, and whether its prior is refitted: the four steps

Session A6, worktree wt-A6, F184-FORWARD-EXPECTATION-BASIS, row CL-722. 2026-11-18.

**Why this note exists.** CL-722's build (939e178c, addendum 1260) records EB_HC in the forward judge's verdicts
with the prior REFITTED on every cycle, where R-L02-3 (a) placed it "recorded on the judged row". That placement was
surfaced as provisional P1 (`research/R-CL722-eb-hc-build.md`, Reconciliation). On 2026-11-17 Hussain sent P1 back
for the four steps, *"send the rest for four step method"* (the PROVISIONALS triage note under addendum 1288, 2026-11-17,
`MILESTONE_LEDGER.md`). P1 stays in force until he rules. Each step below is its own commit:

1. break each option ALONE, before any simulation;
2. fetch and QUOTE sources at each break;
3. refine and restate;
4. a pre-registered simulation, committed before its first run, its results citing the pre-registration's hash.

Starting points, read and not redone: `research/R-CL722-eb-hc-build.md` (the build) and
`research/R-L023-forward-expectation.md` (A7's design, graded table and gate).

---

## Step 1 — each option broken alone (2026-11-18, before any source or simulation)

### The options

- **O-A, as built (P1).** Every judge cycle refits the prior `(m, tau2)` over every judged cell carrying a replay
  (`forward_expectation.fit_prior` over `judged_rows`), and records each strategy's EB_HC in that day's verdict row
  (`forward_judge.write_verdicts`, `evidence.expectation`, with the prior's own record).
- **O-B, the ruling's words.** EB_HC is computed once, at judgement, with the prior of that moment, and frozen on the
  judged row (`bg_passes.jsonl`, written by `judge_survivor`). Never revised.
- **O-C, both.** A frozen snapshot on the judged row as the prediction of record, and a refitted figure in the
  verdicts.

### Facts measured on our stores before breaking anything (live tree, read only, 2026-11-18 ~14:40Z)

- Judged rows (`bg_passes` + `bg_failures`): 6,784; by month of `run_on`, 2026-08 386, 2026-09 4,535, 2026-10 879,
  2026-11 926 (to the 18th). **Derived from data:** about 30 judged cells a day at the current rate.
- Judged cells carrying a replay: **0** (`forward_expectation.judged_rows(live)`, `need_replay=True`). The prior is
  unfitted; every expectation today reads `no_replay` or `no_figures`.
- `bg_passes.jsonl`: 57 rows, newest 2026-10-29. Passes are about 1 in 100 judged cells.
- The verdict ledger (`data/tester/telemetry.jsonl`) is append-only and the day's first cycle writes one row per
  strategy, `hold` included (`write_verdicts` docstring, CL-150 / CL-169). **So O-A already stores a dated vintage of
  every strategy's expectation, with the prior that produced it, once a day.** That changes what O-A loses; it is
  used in each break below.
- No session holds a claim on `forward_judge.py`, `forward_expectation.py` or `judge_survivor`
  (`tools/fold_claim.py status`, 2026-11-18). The A3 hold named in the build note is gone.

### O-A broken alone

1. **A strategy's expectation moves with no evidence of its own.** `hc` and `v` are fixed by its creation row;
   `m` and `tau2` move as strangers' cells arrive. Today that is a shadow. The day R-L02-3's basis flips
   (`STOPOUT_BASIS` from `frozen`), the EB_HC stop-out limit (`eb_stopout`, mean = `eb_hc * sd / sqrt(bpy)`) moves
   with it, so **a strategy can cross its limit because other strategies were judged**. A stop that a third party's
   arrival can trigger is hard to defend to the operator and is not a property of that strategy. How large the
   movement is depends on `n`: it is large while `n` is near the floor of 30 and small at `n` in the hundreds. That
   is a magnitude for step 4, not settled here.
2. **The figure scored is not a figure anyone held at the time.** A7 §5 says T1 cannot check EB_HC within a year; when
   it can, the check is "did the expectation predict forward Sharpe". A refitted figure read at scoring time is fitted
   on cells judged after the strategy, which is a retrodiction. Not a leak of the strategy's OWN forward outcome (the
   prior reads dev, holdout and replay only), but the claim "it predicted" needs the figure as it stood. **Weakened by
   the measured fact above:** the strategy's first verdict row carries the figure and its prior on that day, so the
   prediction of record exists in O-A's own store. It is recoverable, not declared: nothing names that row as the
   prediction, and a scorer could read the latest row instead.
3. **Population drift re-anchors old strategies.** The creation loop's mix changes (families, intervals, the F176
   re-judge). A refit pulls an old strategy's expectation toward a population it was not drawn from. The build note
   already names the mixed pool as a limit; refitting makes that limit act on every old strategy, not only new ones.
4. **Cost.** Every cycle re-reads both judged stores (tens of MB) inside the judge. Bounded today by the
   `"paper_sharpe"` line prefilter; it grows with the store.
5. **What survives:** an early strategy judged before the floor is reached gets an expectation once it is reached.
   Under O-B it would not (below).

### O-B broken alone

1. **Strategies judged before the floor never get an expectation.** Frozen at judgement with an unfitted prior, the
   figure stays `prior_unfitted` forever. **Weakened by measurement:** at about 30 judged cells a day, the floor is
   reached in about one day once replays are carried; at about 1 pass per 100 cells, the expected number of passes
   frozen unfitted is near one. Small, but not zero, and it recurs if the floor is ever raised.
2. **A noisy prior frozen forever.** The moment estimate of `tau2` at `n` = 30 is the noisiest it will ever be, and
   `Z = tau2 / (tau2 + v)` inherits that noise for the strategy's whole life. With `tau2` floored at 1e-9, a sampling
   dip puts `Z` near 0: the strategy's expectation is then the population mean, whatever its own tests said. Frozen,
   that is never repaired. How often this happens at `n` = 30 is a step-4 figure.
3. **It moves a computation into the creation loop's write path.** `judge_survivor` would read both judged stores to
   fit the prior at each judgement. The ruling says the figure gates NO creation (a non-zero bar is a new number, his
   to rule later). Placing it on the creation row puts it one line away from becoming a gate, and puts a prior-fit
   failure on the creation loop's path rather than the forward judge's, where "a record never stops the judge"
   already holds.
4. **The stop-out basis would read a figure that never learns.** If the prior at judgement was badly fitted, the limit
   is badly placed for the strategy's whole forward life, with no route to correct it short of a re-judge.
5. **What survives:** the figure is a true prediction of record. It is declared before any forward bar, so scoring it
   later is honest without reconstruction. And a stop decided on it depends only on the strategy's own evidence and
   the prior it was born with.

### O-C broken alone

1. **Two figures, one decision.** The moment the stop-out basis flips, something must name WHICH figure it reads. Two
   values of one quantity in two stores, with no rule binding the consumer to one, is the R-002 defect's exact shape
   (`CLAUDE.md`, Cost: two disconnected sources). O-C is honest only if it declares roles: one figure is the
   prediction of record (scoring), the other is operative (or reverse), and a test pins which the consumer reads.
2. **It inherits O-B's 2 and 3** for the snapshot: noise frozen at `n` = 30, and a computation on the creation path.
3. **It may duplicate what O-A already stores.** The verdict ledger's first row per strategy already IS a dated
   snapshot with its prior. A second frozen copy on the creation row adds a store and a writer for what may only need
   a NAME on an existing row: "the first verdict row's expectation is the prediction of record".
4. **What survives:** it separates the two jobs the figure has, predicting (wants frozen) and deciding (wants the best
   current estimate, or wants stability; that tension is the open question).

### What step 1 leaves for the later steps

- The real tension is between **two jobs**: a prediction of record (frozen wins) and an operative stop-out input
  (refitted is the better estimate; frozen is more stable and depends only on the strategy's own evidence).
- **Two measured facts already narrow it.** O-A's ledger stores a daily vintage, so O-A's loss of a prediction of record
  is a naming gap, not an absence. And the floor is reached in about a day, so O-B's "never fitted" loss is about one
  pass.
- **Step 4 must measure two magnitudes:** (i) how far a fixed strategy's expectation, and its stop-out limit, move
  between `n` = 30 and `n` = 1,000 under the gate's own generator; (ii) how often a frozen `n` = 30 prior puts `Z`
  near 0 or near 1 against the `n` = 1,000 prior's value.
- **A refinement to break in step 3, named here and not yet argued:** O-A plus a declared prediction of record (the
  first `measured` verdict row), plus a prior VINTAGE that the operative figure uses, refitted on a stated schedule
  rather than every cycle.

---

## Step 2 — the sources, quoted at each break (2026-11-18)

Fetched by a research leg (`research-leg` agent, this session) and spot-checked by me: Dean ch. 9's §9.3.1 and §9.6
lines and Croushore & Stark WP 01-10's RMSE line were re-fetched and match. Dean's §9.6.2 VHM line lies past the
re-fetch window (characters 100,000+) and is the leg's fetch only. Quotes from abstract-only fetches are marked
ABSTRACT. Grades on addendum 411's scale; "A" means peer-reviewed, and none is replicated on THIS placement question.

### Graded sources

| Grade | Source | Depth | Quote (verbatim as fetched) | Scope |
|---|---|---|---|---|
| A | Dean, "Credibility", ch. 9 of *Loss Data Analytics* (reviewed open text), openacttexts.github.io/Loss-Data-Analytics/ChapCredibility.html | primary | §9.3.1 "In real world applications of Bühlmann credibility the value of K=EPV/VHM must be estimated." §9.6 "In actual practice the actuary must use real world data and judgment to determine credibility parameters." §9.6.2 (leg only) "formula (9.12) can produce a negative value for VHM" | insurance panels; silent on refit cadence and minimum units |
| B | `actuar::cm()` documentation, rdrr.io/cran/actuar/man/cm.html (open-source; sells nothing, specifies software behaviour) | primary | "negative estimates will be truncated to zero for credibility factor calculations" | software behaviour, not a measurement |
| A | Efron, "Two Modeling Strategies for Empirical Bayes Estimation", *Statistical Science* 29(2), 2014 (ar5iv 1409.2677) | primary | EB is "learning an appropriate prior distribution from ongoing statistical experience"; "the sd(E^) or cv(E^) may easily become unmanageably large"; cv = σ/√N (Theorem 1) | nonparametric priors; its N≈10,000 does not transfer to a two-moment fit |
| A | Chung, Rabe-Hesketh, Dorie, Gelman & Liu, *Psychometrika* 78(4), 2013 | ABSTRACT | "Group-level variance estimates of zero often arise when fitting multilevel or hierarchical linear models" | ML/REML multilevel, not moments |
| A | Croushore & Stark, "Forecasting with a real-time data set for macroeconomists", Phila. Fed WP 01-10 (journal version 2002) | ABSTRACT | "measures of forecast error, such as root-mean-squared error and mean absolute error, can be deceptively lower when using latest-available data rather than real-time data"; "the use of latest-available data is questionable" | revised macro INPUTS, not a revised prior |
| A | Croushore & Stark, "A real-time data set for macroeconomists", *J. Econometrics* 105(1), 2001 | ABSTRACT (WP 99-4) | "vintages, or snapshots, of the major macroeconomic data" | as above |
| A | Nosek, Ebersole, DeHaven & Mellor, "The Preregistration Revolution", *PNAS* 115, 2018 | ABSTRACT (OSF) | "generating hypotheses with existing observations and testing hypotheses with new observations"; "define the research questions and analysis plan prior to observing the research outcomes" | hypothesis tests, not shrinkage forecasts |
| A | Diebold, "Comparing Predictive Accuracy, Twenty Years Later", *JBES* 33(1), 2015 — **argues the other way** | ABSTRACT | "insurance against in-sample over-fitting in model comparisons proves largely false"; "much simpler yet more compelling full-sample model comparison procedures exist" | comparing MODELS by pseudo-out-of-sample tests |
| E | Bastani, Simchi-Levi & Zhu, "Meta Dynamic Pricing" (arXiv 1902.10918; venue not confirmed by the fetch, so E until it is) — **argues the other way, both ways** | primary | prior "learn[ed] ... online while solving a sequence of ... experiments"; "a naive approach of greedily using the updated prior performs poorly when the prior covariance is unknown"; "it is beneficial to widen the estimated prior covariance" | bandit regret, not forecast accuracy |
| E | Dimmery, Bakshy & Sekhon, "Shrinkage Estimators in Online Experiments" (arXiv 1904.12918) | primary | "so long as there are three arms empirical Bayes provides greater accuracy than the MLEs" | arms within one experiment |
| E | "Logistic Credibility with Temporal Decay" (arXiv 2606.08692, unreviewed) | primary | "Under risk drift, old experience can be actively harmful" | fixed commercial panel |

**Not fetched, so not quoted:** Morris 1983 (*JASA*), Efron 2011 (Tweedie), Efron & Morris 1975, Bühlmann 1967,
Bühlmann-Straub 1970, *Loss Models*, Herzog, Nosek's full text. Every PDF came back as binary or behind a login.
**No primary source answers how often practice re-estimates credibility parameters**; one search-summary claim
("computed each year") could not be fetched and is not cited.

### The breaks, with what the sources say

- **O-A 1, the figure moves on strangers' data.** No source argues against a recorded figure that moves; the leg
  searched for one and found none, so this break rests on our own stop-out reading, not on literature. Efron 2014
  (A) supports a prior learnt "from ongoing statistical experience", i.e. refitting. Bastani et al. (E) cut it down:
  greedily using a refitted prior "performs poorly when the prior covariance is unknown", which is our case (`tau2`
  is estimated). **Refitting is supported; ACTING greedily on each refit is not.**
- **O-A 2, the scored figure is not the one held.** Croushore & Stark (A, abstract) is the direct support: error
  measured on latest-available information "can be deceptively lower". Nosek (A, abstract), by analogy: a test
  needs the figure fixed before the outcome. Diebold (A, abstract) argues the other way for MODEL comparison: the
  real-time discipline's protection against overfitting "proves largely false". Its scope is choosing between models,
  not checking one forecast, so it weakens O-B as an evaluation design but not the need for a prediction of record.
  O-A's daily vintage already holds the as-then figure; the sources say it must be the one SCORED, a naming rule.
- **O-A 3, drift.** The temporal-decay preprint (E): "old experience can be actively harmful". This cuts against a
  prior pooled over ALL history as much as against a frozen one; it argues for a window, not for either option.
  Worth pre-registering (E); not tested here.
- **O-B 1 and 2, the noisy prior frozen.** Dean (A): K "must be estimated", and VHM by moments can go negative;
  `actuar` (B) truncates at zero, so Z = 0; Chung et al. (A): zero variance estimates "often arise"; Efron 2014 (A):
  error falls as 1/√N. Together: a snapshot near `n` = 30 is the likeliest moment for `tau2` to sit at its floor and
  Z at 0, and O-B makes that permanent. Dimmery et al. (E) limit the damage: positive-part shrinkage still beats no
  shrinkage with as few as three units. **Supported; magnitude unknown, so step 4 measures it.**
- **O-B 3 and 4 (the creation path; never learns).** Engineering and ruling breaks; no source bears on them.
- **O-C 1, two figures for one decision.** No external source; the estate's own R-002 is the authority. Croushore
  2006 (A, abstract, the leg's reading) says revisions should be modelled, not overwritten, which reads toward keeping
  both, and names no role split.
- **O-C 3, duplication.** No source; the measured fact from step 1 (the verdict ledger's daily vintage).

### What step 2 changes

1. The literature does not pick an option. It separates the figure's two jobs, as step 1 suspected: **scoring wants
   the as-then figure** (Croushore & Stark; Nosek), and **estimating wants the prior refitted as experience accrues**
   (Efron 2014; Dean), but **not acted on greedily while `tau2` is uncertain** (Bastani et al.).
2. A new candidate comes out of Bastani et al.: **widen the early prior** (inflate `tau2`, so Z is less extreme)
   while `n` is small, rather than trusting a moment estimate at `n` = 30. It goes to step 3 to be broken.
3. The floor of 30 has no source behind it (none was found for a moment-fit minimum). It is A7's a-priori choice and
   stays stated as such; step 4 measures what it costs.

---

## Step 3 — refined and restated (2026-11-18)

### The figure has two jobs; the refined options give each its own rule

**Job 1, the PREDICTION OF RECORD (scoring EB_HC on T1 later).** Every option below shares one rule, and it needs no
simulation because it is a naming rule over a store that already exists: **the prediction of record is the
strategy's FIRST verdict row whose `evidence.expectation.state` is `measured`**, with the prior recorded beside it.
That row is append-only (`write_verdicts`), dated, carries no forward information about the strategy (its `hc` and `v`
come from the creation row; the prior reads dev, holdout and replay of judged cells only), and exists before scoring.
Croushore & Stark and Nosek (step 2) are its basis. It answers O-A 2 without O-B's second store, and so removes O-C's
reason to exist (O-C 3, duplication). **O-C is dropped**: what it adds over this rule is a second copy of a figure the
ledger already holds, and its first break (two figures for one decision) is then avoidable only by the same rule.

**Job 2, the OPERATIVE figure (the stop-out shadow today; the basis if a sitting flips it).** This is what step 4
decides. Four candidates go forward:

- **A, refit every cycle** (as built). The prior over every judged cell to date.
- **B, frozen at judgement.** The prior over the cells judged up to the strategy's own, never revised. Built as a
  READING of the verdict ledger (the prediction of record above), not as a write on the creation row, so O-B 3 (the
  creation path) is designed out. What remains of B is its statistics: O-B 1 and 2.
- **V, vintage.** The prior is refitted only when the cell count first reaches 30 x 2^k (30, 60, 120, 240, ...), and
  the operative figure uses the latest vintage. Movement on strangers' data happens on a few known days instead of
  every cycle, and the step sizes shrink as the vintages fill (Efron 2014's 1/√N). **The schedule is a new number,
  chosen a priori**: doubling is picked because each vintage then has at least as many cells as all before it, so a
  vintage change can only follow a doubling of the evidence. No source supports it beyond that.
- **J, small-sample shrinkage (Bastani et al.'s "widen the early prior", in its parameter-free form).** The
  positive-part James-Stein factor, `B = min(1, (k - 3) v / S)` with `S` the sum of squared deviations of `hc` from
  its mean and `Z = 1 - B`, in place of the moment `Z`. At large `k` it equals the moment `Z`; at small `k` it shrinks
  more conservatively and never reaches the `tau2 = 1e-9` floor's hard Z = 0 by a sampling dip alone. **Basis:**
  Efron & Morris 1975, quoted at primary depth in `research/R-F183-shadow-comparator.md` line 191 by an earlier run,
  NOT re-fetched in this one; graded A with that caveat. J is tested in both a refit and a frozen form (A-J, B-J).

### Each refinement broken alone (before the simulation)

- **The prediction-of-record rule.** If the prior is unfitted on the strategy's first verdict days, its first
  `measured` row comes later than its T1 entry. Forward bars between entry and that row are then outside the
  prediction. Honest as long as the scoring window starts at the prediction's date, and the rule says so. If the basis
  ever flips, a strategy whose first measured row is still missing is stopped by the frozen basis, which is today's
  behaviour, so nothing is lost.
- **V.** A new number (the doubling schedule) in what may become a decision path: under FIX_DRILL step 6 a NEW NUMBER
  in a decision path parks for the sitting. Today it is a shadow, so it can be recorded; it is surfaced as a number
  for him and never flipped silently. A vintage day still moves every strategy at once; V only makes it rarer and
  predictable.
- **J.** It changes the gated estimator. `test_plant_shipped_estimator_reproduces_the_gated_eb_hc` pins the shipped
  estimator to A7's EB_HC to 2e-6; J would break that pin and needs the gate re-run. It re-opens the CHOICE of
  estimator only at small `k` (they converge at large `k`), so it is adopted only if step 4 shows it material at small
  `k`, and then it goes to the ruler as a change to R-L02-3's estimator, never in the same act as a build (R3).
- **B (as a reading).** Statistically it is unchanged from step 1: the noisiest prior frozen.
- **A.** Unchanged from step 1: it moves on strangers' data every cycle.

### Restated question for step 4

For the OPERATIVE figure, across the gate's four worlds plus a drifting one: (i) which of A, B, V, A-J and B-J has
the lowest error against the true forward Sharpe over a pass's life; (ii) how often each one's sign flips during a
pass's life (a non-positive expectation is the stop-out calculator's own refusal, so a sign flip turns a limit on or
off); (iii) how often each puts `Z` below 0.05 for a pass judged near the floor. The pre-registration fixes the
criteria before any run.

*Dated correction to step 3, 2026-11-18 (A6, before step 4's first run):* J's basis is overstated above. The Efron &
Morris 1975 row in `research/R-F183-shadow-comparator.md` (S14) quotes their RESULT ("slightly to substantially
better than the MLE"), not the `(k - 3)` factor's form. The form is the standard positive-part James-Stein estimator,
but no fetched source in this estate quotes it. J's basis is therefore **A for the claim that EB shrinkage helps,
and unquoted for the exact factor**. If step 4 makes J material, the factor is fetched and quoted before it goes to
the ruler.

---

## Step 4 — pre-registration (2026-11-18, committed with the script BEFORE its first run)

**Script:** `scripts/mc_cl722_p1_placement.py`, committed in this same commit. It imports A7's `world` and
`candidates` (`scripts/mc_rl023_forward_expectation.py`) and copies neither. Before this commit only `plants()` was
called, to check the instrument; no world was streamed and no figure was seen. All four plants held: red flip
counted, red frozen at the floor, green last-cell identical, green A = the gate's EB_HC to 1e-9.

**Design (every number with its basis, R1):**
- Worlds: MAIN, SPARSE, NOBOUNCE, DECAY (A7's, unchanged), plus DRIFT (first half MAIN, second half SPARSE). DRIFT is
  chosen a priori to test step 2's temporal-decay break (O-A 3).
- 3,000 cells a stream: chosen a priori, about 100 days at the measured 30 judged cells a day (step 1).
- 40 replicates per seed and world: chosen a priori.
- Checkpoints every 30 cells: one day at the measured rate.
- Floor 30: `PRIOR_MIN_CELLS` (A7, chosen a priori). Vintages at 30 x 2^k (step 3, chosen a priori).
- Seeds: 101 and 103 fixed (A7's run-2 seeds), and a fresh one, the ordinal of `--run-on` plus 1.
- Truth: the world's `true_fwd` (the engine's forward Sharpe), as A7's gate scored.

**Criteria, fixed now (MAIN decides; the other worlds are reported, and any reversal in them is named in the
results as a scenario the winner loses, as A7 named DECAY):**
- **C1 (A vs B).** REFIT if A's life RMSE is at least 0.02 below B's on every seed. FROZEN if B is within 0.02 of A on
  every seed AND A flips sign on at least 1% of passes on every seed. Otherwise NO MATERIAL DIFFERENCE.
  Basis for 0.02: A7's gate tolerance (the Spearman `- 0.02` in `mc_rl023`'s `refined_run`), chosen a priori there
  and carried here. Basis for 1%: chosen a priori, as the rate at which stops that strangers' data turn on or off
  stop being rare events.
- **C2 (V).** DROPPED if A flips on under 1% of passes on every seed: then V's new number buys nothing. ADOPTED over A
  only if, on every seed, V's life RMSE is within 0.01 of A's and V's flip rate is at most half of A's. Otherwise
  DROPPED. Basis for 0.01: chosen a priori, tighter than C1 because V adds a number and so must cost almost nothing.
- **C3 (J).** MATERIAL only if, on every seed, A_J or B_J has an early RMSE (passes first measured at n <= 120) at least
  0.02 below its moment form. Then it goes to the ruler as a change to R-L02-3's estimator, with its factor fetched
  first (the correction above). Otherwise DROPPED, and the gated estimator stands.
- Reported, with no criterion attached: `move_p90`, `z_low_early` (moment vs J), and `unfitted_at_judgement`.

**What the result can and cannot decide.** It recommends the OPERATIVE figure's prior source for the ruler. It
changes no code: STOPOUT_BASIS stays `frozen`, P1 stays in force, and the prediction-of-record rule (step 3) is a
recommendation either way. If the plants fail at run time, no figure is read.

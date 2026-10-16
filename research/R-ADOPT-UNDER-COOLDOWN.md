# R-ADOPT-UNDER-COOLDOWN — shadow proposals adopted in a test environment under a cooldown and a pre-registered comparison window

*Ledger addendum 763's brief, assigned by amos-assistant on 2026-10-16. The
work is research, a break-test gate and a §51 amendment text. Nothing in
code changes. Hussain's formulation is quoted verbatim in addendum 763 and
is the object under test. This note works from that text, not from any
summary of it.*

---

## 0. PRE-REGISTRATION — written before gate version 2 was run

*Written 2026-10-16. Gate version 1 had already been run once
(`--quick`) when this section was written. Its result and its two design
defects are in §5 and are not hidden. Everything below governs version 2
and was fixed before version 2's first run, on seeds that include one
(13) version 1 never used.*

**The parameter.** `vol_quantile` in `regime_estimator.filtered_labels`,
the one D7 Stage-1 parameter F59 proposes on. The released value is 0.70
and does not move in any simulation.

| # | Number | Value | Basis (R1) |
|---|---|---|---|
| P1 | Family alpha over EVERY keep decision a parameter will ever make | 0.05 | **imported**: `hansen_spa.KC4_SIGNIFICANCE_LEVEL`, R-KILL-4, the level F59's occasion uses. No second level is introduced (addendum 477 (a)) |
| P2 | Alpha spent on the k-th decision | 0.05·6/(π²k²); k = 1 is 0.0304 | **chosen a priori**: the decision count is unbounded, so a spending rule that needs it in advance cannot apply; this series sums to exactly P1 (Lan & DeMets 1983; Foster & Stine 2008) |
| P3 | Declared tail share (the purpose) | 0.30 | **imported**: F59's declared share. An adoption changes the instrument, not the purpose |
| P4 | Material move | 0.10 in the realised share (0.30 → 0.20) | **imported**: F59 note §7, chosen there a priori before this work existed |
| P5 | Variance inflation of the hit chain | 24.3 | **derived from data**: the median of the ten traded-loop instruments in R-F59 §3.2 (18.3–29.8, live labeller, 2026-10-09) |
| P6 | Power at the first decision | 0.80 | **chosen a priori**: the convention, stated as one |
| P7 | Window, REPLICATION criterion | **3,767 bars** | **derived**: 24.3 · 0.21 · (z₀.₉₆₉₆ + z₀.₈)² / 0.10². About 10.3 years of 365-day crypto bars, 15 of 252-day equity bars |
| P8 | Window, MIDPOINT criterion | **15,065 bars** | **derived**: the same with effect 0.05, because the midpoint of two arms of which one is right moves by half the move (§3.1). About 41 years of daily bars |
| P9 | Cooldown | equal to the window | **chosen a priori**: the symmetric dwell rule — a decided value stands at least as long as the evidence that decided it took to gather, bounding switching at one decision per 2W (Hespanha & Morse 1999's average dwell time) |
| P10 | Look cadence | 21 bars | **chosen a priori**: a month; F59 has no live cadence to import (fault CL-195, the sweep is under no schedule) |

**The two candidate criteria, both carried, neither chosen after the run:**
- **REPLICATION.** Keep iff the INCUMBENT's hit share on the fresh window
  lies significantly on the side the proposal predicted, one-sided at the
  spent alpha. Variance is inflated by the indicator's own lag-1
  autocorrelation. It asks: did the problem the proposal fixes recur on data
  the proposal never saw?
- **MIDPOINT.** Keep iff the adopted arm's share is closer to 0.30 than the
  incumbent's, significantly, which is exactly a one-sided test on the mean
  of the two arms' indicators (§3.1). It asks: is the new value better?

**What the gate must show (verdicts), at 200 worlds a cell, on seeds 7,
11, 13 and the run day's ordinal:**
- Each candidate keeps a change that does not move toward the right value
  on ≤ 0.0808 of worlds (P1 + two binomial SE). This holds on UNCHANGED
  worlds and on STALE-EVIDENCE worlds, where a past volatility decline the
  bounded labeller has already absorbed still fires F59's whole-history
  occasion.
- Each candidate keeps a move toward the right value at its first decision
  on ≥ 0.7434 of MATERIAL worlds (P6 − two SE).
- The naive reading (63-bar window, keep whichever arm was closer, no test,
  no cooldown) ratchets on ≥ 0.25 of stale-evidence worlds. A 63-bar window
  testing at the full alpha on every decision ratchets on ≥ 0.15. A 63-bar
  window with spending keeps the material move on ≤ 0.30, i.e. it is
  powerless.
- **Predicted, recorded whichever way it falls:** the no-cooldown twin
  stays inside the ratchet band, because spending bounds it, and churns
  ≥ 1.5× the candidate's adoptions on stale-evidence worlds. If it does not,
  the cooldown is not carrying what P9 says it carries, and that is the
  finding.
- The stale-evidence plant itself gives the policies an occasion on ≥ 0.5
  of its worlds. Version 1's unchanged world did not, and a plant that
  cannot fire tests nothing.

**What would refute the design.** A candidate outside the ratchet band on
either null world, on any seed. Or a candidate under the power floor at the
material move. If both candidates fail the power floor, the window formula
is wrong and P7/P8 are not the parameter's noise.

---

## 1. WHAT IS BEING AMENDED, AND THE ROUTE (R3, R4)

**The direction, verbatim (addendum 763):** *"if evidence,simulations and
break testing suggest a improvement the best way would be to test it in a
controlled environment … how long we keep the change and we compare and
adopt is what matters than a person having to rule here"*.

**What the architecture says today, quoted.** D7 §3 (vault
`03-decisions/D7-shadow-adaptation.md`): *"Adaptive proposals shall be
emitted as registered canonical objects, scored under the §25
Predict–React–Learn contract, and shall not be applied to any decision.
A4 — the authority to apply an adaptive proposal — remains behind G6, as D1
states."* D7 §5: *"Application below A4 is a Class 1 safety breach —
gate-fatal, not budgeted"*. D7 §3.1 makes the refusal structural: under D5
*"SHADOW and PAPER are ceilinged at A2"*.

**So the direction is a §51 amendment, and specifically of D7, not only of
F59's code.** F59's *"nothing is ever applied"* and `proposal_decide.py`'s
human act both implement D7 §3 faithfully. Ground under §51.1: **(e)
EXTENSION**. A new capability, adoption in a non-deciding environment, is
added. Neither (b) FAULTY nor (a) SILENT applies: D7 is neither wrong nor
silent about application, it forbids it. §51.4: the amendment is a
**RESTATEMENT** (it moves a scope: what may be applied, where). It is being
made **before** any result of adoption is known, because none can be: no
adoption has ever happened. So it is not rationalisation by §51.4's own
test.

**The gap (R3), named.** What is missing is an environment in which a
proposal's value can be RUN by a consumer without that consumer's output
reaching any decision, plus a pre-registered rule that keeps or reverts the
run value. What the estate does today in its absence: F59 raises a proposal
and scores both forecast heads from market data. Every due proposal is
offered to the A4 gate and refused at A1. The only route to application is
a human-signed code change (`proposal_decide.py`, and F59's own
`how_to_decide` line: *"applying it is a code change to `filtered_labels`'
default, which only Hussain rules"*).

**Routed before claiming anything is broken (R4).** Nothing here claims a
defect. Steps 1–6 were run to establish what exists:
`tools/capability_inventory.py --check` for sandbox, counterfactual,
cooldown, dwell, adopt, alpha spending, sequential, e-process, hysteresis
and ratchet (2026-10-16). The relevant presences, all READ:
`research/loop_sandbox.py` (a harness running the creation judge in a fence),
`scripts/counterfactual_cost_rejudge.py` with `research/write_fence.py`
(re-judging cells under a changed input inside a fence, addendum 762), and
`health/gate_measurement.py` (H45, *"measure everything, recommend only,
change nothing"*, ratified 2026-09-09). Also read: `scripts/mc_prior_ratchet.py`,
the estate's one automatic parameter mover, a pre-committed two-way ratchet
with bands and two consecutive confirmations, ratified with addendum 495's
rule. No module implements alpha spending or a dwell time for a parameter.

---

## 2. PREMISE (a) — "one tree today, so the amendment cannot take effect before the live/working separation exists"

**HELD IN SUBSTANCE, REFUTED IN ONE WORD, and moved by a fold made the same
day.**

- **The word.** Addendum 763 says the release model (addendum 717) is
  *"still awaiting his acceptance"*. Addendum 717 says otherwise: *"Ruled
  (Hussain, in session, verbatim): "accepted""*. Adoption is **conditional**
  on build step 1, the per-loop path inventory, and **none of its six build
  steps has started** (717's own LEFTOVERS: *"none started in this act"*).
  This is R4 clause (a), a contradiction between two owners, and it is
  recorded as a finding, not resolved here. The release model is RULED and
  CONDITIONAL, not unaccepted.
- **The substance holds.** No release directory exists in the tree, and
  `scripts/daemon_manager.py` still starts every loop with `cwd=ROOT`
  (line 369). There is one tree.
- **What changed on 2026-10-16 (addendum 762, CL-244 folded as L48).** A
  running loop is now replaced only onto **committed** code that passes a
  preflight. A watched file with uncommitted lines DEFERS the restart
  (`adaptive_apex/governance/deploy_gate.py` `restart_decision`). So an
  *uncommitted* edit no longer reaches a running loop. But the drill
  commits every build (FIX_DRILL step 20), and a committed value reaches
  the live loops at the next five-minute `ensure`. **An "adoption in the
  working copy" is therefore either uncommitted, and so outside the drill's
  record and invisible, or committed, and so the live loops' value.**
  Neither is a test environment.

**What "test environment" concretely means today: not a copy of the tree
at all.** For the class this amendment first applies to, §3.2 shows it does
not need to be. Two environments exist now that run a changed value
without reaching a decision:
1. **The counterfactual arm.** F59's `if_applied` head already re-runs the
   causal labeller with the proposed value over bars after the proposal.
   For a parameter whose effect is computable from market data, this IS the
   test environment, and it is complete (§3.2).
2. **The fenced re-judge.** `scripts/counterfactual_cost_rejudge.py` runs
   the creation loop's own judge inside `write_fence` (coordination mode,
   addendum 762) and returns `not_hermetic` with the verdict withheld if
   anything leaks. This is the existing, measured mechanism by which a
   DOWNSTREAM consumer can run under a changed input without its output
   being counted.

A third, the release model's live/working split, would add an environment
in which the whole loop estate runs the adopted value. It is not needed
for the market-data class (§3.2). It **is** needed for any class whose
evidence depends on what the system then does, and the amendment text in
§8 makes that dependence explicit rather than inheriting it.

---

## 3. PREMISE (b) — "adopt-then-compare is an overfitting ratchet unless the three numbers are fixed first"

**HELD, and sharper than stated: two of the three numbers are forced by the
parameter's noise, and for this class adoption adds no evidence at all.**

### 3.1 The comparison has no pairing advantage (an identity, not a measurement)

Let the incumbent's window share be s₀, the adopted arm's s₁, and the
declared share d. The adopted arm is closer to d exactly when
|s₁ − d| < |s₀ − d|. For two points that holds exactly when d lies on
s₁'s side of their midpoint (s₀ + s₁)/2. So **"is the new value better"
is a coverage test on the midpoint indicator**, and pairing the two arms on
the same bars removes none of the common volatility noise, which is the
noise that matters. Where the adopted value is right, the incumbent misses
d by Δ and the adopted arm hits it, so the midpoint misses by **Δ/2**. The
window needed scales with 1/effect², so the MIDPOINT criterion needs **four
times** the REPLICATION criterion's window: 15,065 bars against 3,767
(§0 P7, P8). Gate version 1 missed this, and §5 records what it cost.

### 3.2 For a market-data parameter, adopting changes nothing the comparison can see

Both criteria read only the hit sequences of the two arms over the window.
The labeller is causal: each bar's threshold is set from bars strictly
before it (`filtered_labels`, *"recomputed from the volatilities observed
strictly BEFORE each bar"*). So **both arms' hit sequences are computable
at every bar whether or not either value was adopted**, which is exactly
how F59's `if_applied` head is already scored. Adoption adds no
observation. It only changes which value the downstream consumers ran
while the evidence accumulated. It therefore buys **no evidence** and
carries **all the exposure**: on the gate's material worlds, the
replication candidate's test arm ran an off-incumbent value for the share
of the operating span §5 reports, and on stale-evidence worlds that exposure
was a wrong value.

This is D7 §4's own grading, followed through. D7 grades market-data
classes Stage-1 *because* their evidence does not depend on execution. The
same property makes adoption unnecessary for evidence. The classes where
adoption **does** produce evidence are the ones D7 places later:
realised-execution classes, where the system's own fills are the data, and
any class whose outcome depends on what the loop then does (CL-48 link 3's
universe proposals: which arms to hunt changes what is found). For those,
the comparison cannot be run counterfactually, and an adoption environment
is the only source of evidence.

### 3.3 The three numbers, and what the materiality lesson forces

- **Window.** Forced by the parameter's noise: 3,767 bars (replication) or
  15,065 (midpoint) at the material move. On daily bars that is about a
  decade or four decades. A 63-bar quarter, the natural reading of *"see
  how it performs"*, has **under a fiftieth** of the replication window's
  sample, and §5 measures its power.
- **Criterion threshold.** Forced by the family alpha: spending is required
  because a parameter's decisions are unbounded in number (Armitage et al.
  1969; Lan & DeMets 1983). The k-th decision's level falls as 1/k².
- **Cooldown.** **Not** forced by the ratchet. Spending bounds false keeps
  whatever the cooldown is. The cooldown bounds **churn**, the switching
  rate and the time the test arm spends running a value that may be wrong,
  which is the dwell-time literature's object (Hespanha & Morse 1999,
  Hespanha, Liberzon & Morse 2003). §0 P9 predicts this split and §5 tests
  it.

---

## 4. LEG ONE — GRADED SOURCES, BOTH WAYS

Read by a research agent this session. Quotes are verbatim from the source
read, and their provenance is marked. Downloads are in the session
scratchpad; nothing was written to the repo.

| Grade | Source | Bears on | Read |
|---|---|---|---|
| A | Armitage, McPherson & Rowe (1969), *JRSS-A* 132(2):235–244 | repeated looks inflate the false-positive rate | AT ONE REMOVE, with a dropped word: *"If the null hypothesis is true and if each significance test is performed at the same nominal level, the probability that at some stage or another the test criterion is [—] may be substantially greater than the nominal value."* McPherson (1974), via the James Lind Library: ten unadjusted looks raise *"the nominal 5% false-positive rate (type I error) to nearly 20%"* |
| A | Lan & DeMets (1983), *Biometrika* 70(3):659–663 | alpha spending | FROM SOURCE (scan): *"The method is based on the choice of a function, α*(t), which characterizes the rate at which the error level α is spent … does not depend on the future decision times or the total number of decision times."* |
| A | Foster & Stine (2008), *JRSS-B* 70(2):429–444 | sequential control over an unbounded stream of tests | FROM SOURCE (abstract): *"Alpha-investing resembles alpha-spending used in sequential trials, but possesses a key difference. When a test rejects a null hypothesis, alpha-investing earns additional probability toward subsequent tests."* |
| A | Johari, Pekelis & Walsh, "Always Valid Inference" (arXiv 1512.04922v3; *Operations Research* 2022) | the peeking problem | FROM SOURCE: *"these inferences are wholly unreliable if users endogenously choose samples sizes by continuously monitoring their tests"*; *"Type I error can easily increase fivefold."* |
| A | Blum & Hardt (2015), "The Ladder", ICML (arXiv 1502.04585) | **FOR a margin-gated keep rule** | FROM SOURCE: *"If the estimate is below the previous best by some margin, it releases the estimate and updates the best estimate … if the estimate is not smaller by a margin, the algorithm releases the previous best loss"*; *"this prevents the participant from exploiting or overfitting to minor fluctuations"* |
| A | Hespanha & Morse (1999), Proc. 38th IEEE CDC | **FOR a dwell time** | FROM SOURCE: *"switching among stable linear systems results in a stable system provided that switching is 'slow-on-the-average'"*; *"even if each matrix in A is asymptotically stable, the time-varying switched system … may have unbounded solutions for some 'switching signals'"* |
| A | Hespanha, Liberzon & Morse (2003), *Automatica* 39:263–272 | dwell time and hysteresis, **and their price** | FROM SOURCE: *"consecutive switching instants are separated by (at least) a prespecified time interval, called the dwell time"*; and AGAINST a long one: *"With a prespecified dwell time, the performance of the currently active controller might deteriorate to an unacceptable level before the next switch is permitted."* |
| A | Dwork et al. (2015), *Science* 349:636; companion NIPS paper (arXiv 1506.02629) | **AGAINST adopt-then-compare on reused data** | FROM SOURCE (NIPS abstract): *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself"*; *"One prominent example in which a holdout set is often adaptively reused is hyperparameter tuning"* |
| A | Bailey, Borwein, López de Prado & Zhu (2017), *J. Computational Finance* | **AGAINST**: selection overfits | FROM SOURCE (authors' 2014 revision): *"The answer to the question 'is this backtest overfit?' is not a true-or-false, but a non-null probability that depends on the number of trials involved"* |
| A | DeMiguel, Garlappi & Uppal (2009), *RFS* 22(5):1915–1953 | **AGAINST re-tuning at all** | FROM SOURCE (abstract): *"out of sample, the gain from optimal diversification is more than offset by estimation error"*; the window needed to beat 1/N is *"around 3000 months for a portfolio with 25 assets"* |
| — | Morse (1996), *IEEE TAC* 41(10) | dwell-time switching | NOT REACHED; cited only through Hespanha, Liberzon & Morse (2003). Shapes nothing on its own |

**What the AGAINST sources cost the design.** DeMiguel et al. is the
strongest: an estimated parameter must beat a fixed rule by more than its
own estimation error, and the window needed is enormous. That is §3.3's
3,767-to-15,065-bar result in another domain, and it is why the amendment
in §8 keeps the released value as the default arm and moves it only by a
separate act. Dwork et al. and Bailey et al. fix what the criterion may
read: only bars after the adoption, never the proposal's own history.
Hespanha, Liberzon & Morse's last sentence is the price of P9: a long
cooldown can hold a value that has gone wrong. The amendment answers it
with a stop rule (§8 clause 5) rather than by shortening the cooldown.

---

## 5. LEG THREE — THE SIMULATION, BOTH VERSIONS

`scripts/mc_adopt_under_cooldown.py`. The worlds are F59's generator, and
the labels come from the live causal labeller (FILTERED-2). Every policy
runs on the same cached labels. Every world checks, on the live code, that
the cache is causal (prefix check) and that the fast occasion reader
returns `coverage_test`'s own verdict (occasion check).

### 5.1 Version 1 — RED, and the RED was the gate's design

First run 2026-10-16, `--quick` (40 worlds a cell); no artifact was
written. The output of seeds 11 and 739905 was read; seed 7's lines were
cut by the terminal and are not quoted. What it showed:

| | seed 11 | seed 739905 |
|---|---|---|
| candidate keeps the material move at decision 1 (predicted 0.80) | **0.225** | **0.325** |
| policies given ANY occasion on "unchanged" worlds | 0.025 | 0.075 |
| naive twin's ratchet on "unchanged" worlds (RED expected ≥ 0.25) | 0.000 | 0.025 |

Two defects, both of the gate's design, both found by running it:
**(a)** the window was derived for an effect of 0.10, but the criterion it
used (the midpoint) moves by 0.05 (§3.1), so it had a quarter of the
sample it needed; **(b)** the "unchanged" world gave no policy an occasion,
so no plant could fire, and every RED twin read GREEN. Version 2 was
registered in §0 before it ran, and added seed 13. That seed was never run
under version 1, so it is a clean confirmation seed after a redesign.

### 5.2 Version 2 — GREEN on every verdict, four seeds, deterministic

200 worlds a cell, seeds 7, 11, 13 and 739905 (2026-10-16's ordinal).
Record: `artifacts/mc_adopt_under_cooldown.json` (sha1 prefix
`a9d1915afc32`). Two runs of a sub-cell were byte-identical.

**Ratchet**: worlds that KEPT a change not toward the right value. Band ≤ 0.0808.

| policy | unchanged | **stale-evidence** | material | BTC-sized |
|---|---|---|---|---|
| replication (W 3,767, C 3,767) | 0.000 | **0.035–0.055** | 0.005–0.025 | 0.005–0.020 |
| midpoint (W 15,065, C 15,065) | 0.000 | **0.000** | 0.000–0.005 | 0.000 |
| no cooldown (W 3,767, C 0) | 0.000 | 0.035–0.055 | 0.005–0.030 | 0.010–0.040 |
| short window (63, spending) | 0.000 | **0.945–0.965** | 0.080–0.130 | 0.090–0.155 |
| look often (63, full alpha each time) | 0.000 | **0.990–1.000** | 0.080–0.140 | 0.115–0.185 |
| naive (63, closer wins, no cooldown) | 0.000–0.010 | **1.000** | 0.105–0.150 | 0.155–0.200 |

**Power**: material move kept toward the right value at decision 1. Floor ≥ 0.7434.

| policy | material | BTC-sized |
|---|---|---|
| replication | **0.975–0.990** | 1.000 |
| midpoint | **0.855–0.885** | 0.995–1.000 |
| short window | 0.095–0.155 | 0.100–0.170 |
| naive | 0.375–0.445 | 0.480–0.550 |

**Churn and exposure on stale-evidence worlds** (every proposal there is wrong):

| policy | adoptions per world | share of span running the wrong value |
|---|---|---|
| replication | 1.96–2.10 | 0.257–0.281 |
| midpoint | 1.00 | 0.496 |
| no cooldown | **3.36–3.60** (1.7× replication) | 0.415–0.444 |
| short window | 48.9–52.6 | 0.174–0.193 |
| naive | 7.6–8.4 | 0.016–0.017 |

**What the tables say, plainly:**
1. **Hussain's direction works only with the three numbers fixed first,
   and the numbers are forced, not chosen.** Each of the two pre-registered
   criteria keeps the right changes (power 0.86–0.99) and refuses stale
   ones (ratchet 0–0.055). Taken literally, with a quarter's comparison
   and "keep whichever looked better", the same direction keeps a wrong
   change on **every** stale-evidence world and takes the right one only
   38–55% of the time. A quarter is the natural reading of *"see how it
   performs"*.
2. **Spending carries the ratchet; the cooldown carries the churn.**
   Removing the cooldown leaves the ratchet unchanged (0.035–0.055 both
   ways). It raises adoptions 1.7× and the wrong-value exposure from about
   0.27 to about 0.43 of the span. P9's prediction held on all four
   seeds. Testing often at the full alpha (look often) ratchets on
   99–100% of stale worlds: Armitage's result, on our labeller.
3. **Short windows are not a cheaper version of the long one.** With
   spending, 63 bars is honest about the ratchet on material worlds but
   keeps the right change at decision 1 only 10–16% of the time. It
   cannot see the effect it was opened to see.
4. **The replication criterion is the better instrument here.** It has a
   quarter of the midpoint's window for nearly the same protection, and
   about half its wrong-value exposure on stale worlds. Its stale ratchet
   (up to 0.055) sits closer to the band than the midpoint's zero, and that
   is its price.

### 5.3 What the numbers mean on real calendars

The windows are in BARS. On daily bars the replication window of 3,767 is
**10.3 years** of crypto (365 a year) or **15 years** of equities. The
four proposals F59 raised on 2026-10-09 would each be decided around
**2036**. A larger move is detected with more power in the same window,
not sooner: at BTC-USD's measured size (Δ ≈ 0.19) a window of 1,044 bars,
**2.9 years**, would carry it. But the window is fixed before the move's
size is known, which is the point of registering it. An always-valid
sequential test (Johari et al.) could stop early on a large move. It is
named in §8's known gaps, not designed here.

**The gate's worlds are a little easier than our instruments.** Their hit
chain's ρ is about 0.89 (inflation about 17); the ten instruments' median is
24.3 and their worst 29.8. Power at the replication window, by the same
formula: **0.915** at the gate's inflation, **0.80** at the median, **0.72**
at the worst (XRP-USD). The gate's 0.975–0.99 is the easy end. That is a
stated limit, not a failure: the window was derived at the median, as §0
P5 registered.

---

## 6. BREAK-TEST — the standing list

| Check | Verdict |
|---|---|
| **Reused holdout** | The keep criterion reads only bars after the adoption. **But** F59's occasion re-reads the same whole history at every look, so after a revert it re-raises the same stale proposal (2 adoptions a stale world). Spending covers the false keeps that causes; the exposure it causes is logged as fault **CL-295** (§9). |
| **Hindsight labels** | No. The labeller is causal, and the prefix check proves it per world on the live code. |
| **Small N per cell** | The window IS the answer to small N, derived at the median inflation. Power at the worst instrument is 0.72 (§5.3). Stated. |
| **Uncounted trials** | Every decision on a parameter is counted by spending. **Not simulated:** F59 proposes per instrument, ten at a time, on ONE global parameter. The family must be the parameter across all instruments' decisions (§8 clause 3), and the gate ran one instrument. Stated as a limit. |
| **Cost differences** | None. No order, size or cost is touched. |
| **A settled ruling it re-opens** | **D7 §3's A4-behind-G6 is not re-opened**: the text leaves promotion where D7 puts it. **H45** (*"measure everything, recommend only, change nothing"*, ratified 2026-09-09) is respected: the text excludes every gate threshold, floor and evidence parameter. R-KILL-4's alpha is imported. **What it DOES amend is D7 §3's "shall not be applied to any decision"**, by defining a non-deciding arm. That is the §51 act, and it is Hussain's. |
| **An existing module it duplicates** | No. `mc_prior_ratchet.py` moves a prior's weight under a pre-committed hysteresis rule (ratified with addendum 495), which is a precedent for automatic movement, not a duplicate. `counterfactual_cost_rejudge.py` and `write_fence` are named in §2 as the existing fenced environment, not rebuilt. |
| **The gate's own claimed invariants** | Attacked after the run. (1) The local world generator is F59's: compared bar by bar. (2) The fast occasion reader equals `coverage_test`: verdicts equal on every world, values to 1e-4 relative (`coverage_test` rounds before dividing; found on the smoke run and stated in the code). (3) The label cache is the live labeller's: the prefix check runs per world. (4) "The plants can fire": a verdict of its own, `stale_world_fires_occasion`, 1.00 on all seeds. Version 1's failure of exactly this property is why the verdict exists. |
| **Long-memory volatility** | **Not covered.** The keep test uses the same first-order correction as F59's occasion, and fault **CL-203** (F65) records that correction as mis-sized under long-memory volatility. The worlds are Markov. The ratchet figures are valid for Markov worlds only until F65 measures the long-memory case. |

**Agreement:** the three legs agree that adopt-then-compare is a ratchet
unless the window, the criterion's level and the cooldown are fixed first,
and that the window is forced by the parameter's own noise. The literature
says repeated looks at a fixed level inflate false positives (Armitage
1969; Johari et al., *"fivefold"*) and that spending fixes it (Lan & DeMets
1983). Our stores put the noise at an inflation of 24.3, hence 3,767 bars.
The simulation reproduces both effects on our live labeller: look-often
ratchets on 99–100% of stale worlds, the spent candidate on 3.5–5.5%. They
**disagree in two places, recorded rather than resolved.** First, the
dwell-time literature makes the dwell necessary for STABILITY (Hespanha &
Morse 1999), while the simulation finds the cooldown unnecessary for the
RATCHET and necessary only for churn and exposure. These are different
objects, and the cooldown is kept for the second. Second, F60's note §3.3
reads the post-bound whole-history raises as newly reachable
under-coverage, while this simulation reads the same kind of raise as
stale evidence on every stale world: CL-295.

---

## 7. WHAT A "TEST ENVIRONMENT" MUST BE — the general clause

Prompted by session prod-f7's tier-split work (CL-48 link 1), and carried
with credit: **an adoption environment is evidence only where interference
stops a value's effect from being computed.**

- **No interference: compute, do not adopt.** If the outcome under the
  proposed value can be computed from data that exist whatever value runs
  (the market-data class: §3.2), the arm is computed, and adopting adds
  exposure and no evidence.
- **Interference: adopt, by a pre-registered design.** If running the value
  changes what is observed, an adoption environment is the only source of
  evidence. prod-f7's tier split under crowding is one case: a tier's rate
  falls as its share rises, so the computed counterfactual overstates the
  gain by Σ baseline share × (r at baseline − r at applied). Realised
  execution (D7 §4's Stage-2 rows) is another, and so are universe
  proposals (which arms to hunt changes what is found). For concurrent arms
  sharing one pool, prod-f7 models the arm as a **switchback** (alternating
  blocks), citing Bojinov, Simchi-Levi & Zhao (2023), *Management Science*.
  That citation is recorded **at one remove, through prod-f7**, and has not
  been read here.

---

## 8. THE §51 AMENDMENT TEXT — for Hussain's ruling, through amos-assistant

**Ground:** §51.1(e) EXTENSION. **Evidence (§51.2):** D7 §3 and §5, quoted
in §1; the measurement in §5. **§51.4:** a RESTATEMENT of D7 §3's scope,
made before any adoption result exists, since none ever has.

> **D7 §3.2 (proposed).** A registered adaptive proposal may be RUN without
> A4 in a NON-DECIDING ARM: an arm whose outputs reach no decision, no
> released copy and no counted record. Running a proposal there is not
> application under §3 or §5. **(1)** Where the proposal's effect is
> computable from data that exist whatever value runs, the arm SHALL be
> computed and nothing is adopted. Otherwise the arm runs in an environment
> that refuses every write outside its own scratch, under a design
> registered with it. **(2)** Before the arm starts, three numbers are
> registered and never changed for that arm: the comparison WINDOW,
> derived from the parameter's own measured noise at its declared material
> effect with power at least 0.80; the KEEP CRITERION, that the deviation
> the proposal predicted recurs, one-sided, on bars after the arm started
> and on no others; and the COOLDOWN, equal to the window. **(3)** The
> criterion is tested at the family alpha of §43's kill criterion, spent
> as α·6/(π²k²) over every decision ever taken on that parameter, across
> all instruments. **(4)** At the window's end the arm is KEPT or REVERTED
> by the criterion alone, both arms on the record, without a human act. A
> kept arm is a PROMOTION CANDIDATE. Promotion to the released copy is
> application, and remains A4 behind G6, or a separate dated act where the
> governance authority so rules. **(5)** An adoption environment carries a
> harm rule registered with it, by which the arm is stopped and reverted
> early. A computed arm needs none. **(6)** Nothing in this clause reaches a
> gate threshold, a floor or an evidence parameter.

**What it changes, and what it does not:**
- **F59** (`regime_proposals.py`, *"nothing is ever applied"*): unchanged
  for the released value. It gains a **mechanical arm decision** at
  W = 3,767 bars by the replication criterion, beside its existing
  `if_applied` head. The head scores a 63–126-bar bucket forecast and is
  not the keep criterion. No code changes in this assignment.
- **`proposal_decide.py`**: the human act stops being the route to an arm
  decision. It remains the route to PROMOTION, and the only one, until G6
  or a ruling says otherwise.
- **CL-48 link 3** (*"shadow proposals into `proposal_decide.py` (a human
  act)"*): reads **PENDING THIS AMENDMENT**. If ratified, the link is
  closed for the market-data class by computed arms with mechanical keep or
  revert. For the universe class it is closed only when an adoption
  environment exists: a fenced creation-loop arm, on the
  `counterfactual_cost_rejudge` and `write_fence` mechanism, or prod-f7's
  switchback. Neither is built.
- **Premise (a)** is not a blocker for the market-data class (§2): a
  computed arm needs no second tree. It IS a blocker for any adoption
  environment that would run the loops, and that waits on addendum 717's
  build steps 1–6.

**The recommendation:** adopt §3.2 as written, with the replication
criterion. Hussain's sentence — *"how long we keep the change and we
compare and adopt is what matters than a person having to rule here"* —
holds on our numbers. The decision can be mechanical, and on the
simulation it is better than a judgement read off a short window. The
price is stated plainly: **for a daily-bar regime threshold the honest
"how long" is about ten years per decision**, and nothing in the evidence
supports a shorter one.

---

## 9. PROVISIONALS, KNOWN GAPS, LEFTOVERS

**The amendment itself is a RULING, raised, not self-resolved** (§51.3:
engineering raises, the governance authority rules). Inside it, these are
self-resolved, researched and break-tested, and **PROVISIONAL**: IN FORCE
AWAITING PRESENTATION under addendum 718 only as design choices of the
candidate. Nothing is built on them.
- **R-ADOPT-1.** The replication criterion over the midpoint. Break-test:
  §5.2, power 0.975–0.99 against 0.855–0.885, a quarter of the window, half
  the stale exposure. Known gap: a stale ratchet up to 0.055 against
  the midpoint's 0.
- **R-ADOPT-2.** Spending α·6/(π²k²). Break-test: look-often 0.99–1.00
  against the spent candidate's 0.035–0.055 on stale worlds. Known gap:
  alpha-investing (Foster & Stine) would earn alpha back on true keeps; not
  measured.
- **R-ADOPT-3.** Cooldown equal to the window. Break-test: churn 1.7× and
  exposure 0.43 against 0.27 without it. Known gap: no cooldown length
  other than 0 and W was tried.
- **R-ADOPT-4.** Power 0.80. Convention; at the worst instrument it is
  0.72 (§5.3).
- **R-ADOPT-5.** The family is the parameter across all instruments. Not
  simulated: the gate ran one instrument.

**LEFTOVERS** (FIX_DRILL 2026-10-13 rule):
- F59's whole-history occasion fires on stale evidence — `CL-295`
- the keep test's first-order correction under long-memory volatility — `CL-203`
- F59's sweep is under no schedule, so no arm could start today — `CL-195`
- the per-instrument proposal has no per-instrument slot (`vol_quantile` is one global default at about ten call sites) — `LIMIT — by design of the current labeller; per-instrument values would be a code change, which is F59's own how_to_decide line`
- an always-valid sequential version that could stop early on a large move — `LIMIT — a refinement of the ruled design, not designed here; raised in §8 for the ruling`
- the adoption environment for the universe class and the tier split — `LIMIT — owed only if §3.2 is ratified, and then by the CL-48 fold`
- addendum 763's wording that 717 is "awaiting acceptance" against 717's "accepted" (conditional) — `LIMIT — R4 clause (a) finding recorded in §2 for the assistant to correct in its record`


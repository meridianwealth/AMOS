# R-F53-S1-breadth — two S1 questions for Hussain: S1-3 n_eff, and S1-1's read rule

Session A10, worktree wt-A10, 2026-11-18. F53's S1 readers (`adaptive_apex/health/milestone_score.py`).
Ordered by amos-assistant (Hussain, "yes"). Each question goes through the four steps, one commit
per step, and ends in an ask. The sources are
`governance/question_register/proposals/r20261111-b88fad4-run3.md` §D and §F, and the answer
record `governance/question_register/answers/r20261111-b88fad4-run3.jsonl` LF04.09. Both feed the
same decision as CL-59 R1 (the breadth of honest evidence).

## 1. S1-3 n_eff — STEP 1 of four, each option broken ALONE on the stores (2026-11-18 ~21:20Z)

### 1.1 What S1-3 reads today (code, not document)

`milestone_score.read_repeatable_paper` asks for a family+venue pool with pooled paper n ≥
`tr3_floor()` = 30, holding a strategy promoted past T1. Its docstring: *"T-R3's fill floor, the
one `promotion_judge.shortfall_ci_gate` applies ... Pinned by a test that runs the gate either
side of it, so this cannot drift from the gate."*

`adaptive_apex/testing/promotion_judge.py:101` gives T-R3's own purpose: *"T-R3: 95% CI half-width
of mean shortfall ≤ 25% of the cost dial"*, and at line 115, `if n < 30: ... "n={n} below the 30
floor (T-R3)"`. **The 30 counts FILLS as COST SAMPLES** (per-fill implementation shortfall, bps).

The live store agrees. `data/tester/t2_status.json` (as_of 2026-11-18), pool
stretch_reversion|ibkr, has `pool_members` {S-BG-15164: 0, S-BG-7669: 3, S-BG-7685: 4} and
`pooled_n` 7. Each member's `fidelity` reads *"n=3 below the 30 floor (T-R3)"* on *"per fill
(one-way): explicit + implicit shortfall, bps"*.

### 1.2 The finding before any option: two owners read the 30 differently (R4 clause a)

- **Code** (T-R3): 30 independent COST observations, enough for a CI on mean shortfall.
- **Hussain's ruling** R-F53-3 (b), 2026-11-16, quoted in the reader's docstring: *"buy and hold
  shouldnt count as 30 strategy threshold was for system finding edge through our gates and
  testings 30 times"*. He reads the 30 as thirty EDGE-FINDING occasions.
- **live-review's n_eff** (LF04.09) discounts the fill count by the members' correlation of daily
  RETURNS: *"n_eff = n / (1 + (m-1) rho_bar), m = members with fills, rho from paper daily returns
  (forward_exposure.bar_returns ...)"*.

These are three different objects. The ask to Hussain cannot be "read n_eff, yes or no" until it
names WHICH 30 S1-3 is.

### 1.3 The options, each broken alone

- **N0, as ruled:** raw pooled fills ≥ 30.
  - It counts correlated fills as independent. Measured by live-review: the leading pool's two
    members are CHFSGD and CHFZAR, rho 0.574 over 54 days, and 0.739 on a 30-day window in
    batch 2. For an EDGE count (Hussain's reading), 7 fills from two near-twin CHF crosses are
    not 7 findings. For a COST count (T-R3's reading), the break does not apply: cost samples
    can be independent even when returns correlate.
  - **N0 breaks under Hussain's reading only.**
- **N1, live-review's design effect:** n / (1 + (m−1)·ρ̄), m = members, ρ̄ = cross-member
  daily-return correlation.
  - **Breaks on its own terms (wrong object).** Kish's design effect is 1 + (m̄−1)·ρ, where m̄
    is the CLUSTER SIZE (observations per cluster) and ρ is the INTRA-cluster correlation of the
    observations counted. N1 puts the number of clusters (members, 2) where the cluster size
    belongs (fills per member, 3 to 4). It also takes ρ from returns, not from the counted
    observations (fills' shortfall). The formula is sourced at step 2; the misplacement is
    readable now.
  - **Breaks on noise.** ρ on 34 to 54 common days moves 0.57 to 0.74 between windows
    (live-review's own caveat). At m = 2 that moves n_eff from 4.45 to 4.02 on the same 7 fills.
  - **Breaks on sync.** S1-3 alone would read n_eff while T-R3 (the gate S1-3 mirrors, pinned by
    test) reads raw n. The milestone and the gate would disagree on the same pool.
- **N2, n_eff in T-R3 itself** (the gate discounts correlated cost samples; S1-3 inherits it).
  - It stays in sync. Its object is right only if the correlation is of SHORTFALLS.
  - **Breaks on data:** the leading pool's members have 3 and 4 fills with no common fill dates
    to pair. A cross-member shortfall correlation is not computable on today's stores, so N2
    cannot be measured on the case it is for.
  - It also re-opens T-R3, a gate figure. That is §46.3 or §51 territory, not an S1 reader
    change.
- **N3, count independent EDGE FINDINGS** (Hussain's reading made literal): S1-3 counts
  independent bets, meaning pools or members whose return streams are not near-duplicates (for
  example by participation ratio), against a floor of 30 FINDINGS, and leaves T-R3's 30 fills as
  the gate's own precondition.
  - It matches the ruled words and needs no change to T-R3.
  - **Breaks:**
    - it is a NEW NUMBER in a decision path (the drill's step-6 stop): a second floor, and its
      unit must be ruled;
    - the participation ratio on a 2-member pool is unstable;
    - today's book has 8 families and 3 multi-member pools (LF04.09). 30 independent findings is
      far off: no pool reads more than about 4.5 even discounted.
- **N4, report both, gate on N0** (record n_eff beside the raw count, change no verdict).
  - It holds on every store and re-opens nothing.
  - **Breaks:** it does not answer Hussain's reading. A recorded n_eff that never gates is the
    kind of trail §D keeps for S1-1's 63-period rows: honest, but it decides nothing.

### 1.4 Where step 1 leaves S1-3

- No option survives whole.
- The question that must go to Hussain FIRST is the one 1.2 names: is S1-3's 30 the gate's 30
  COST samples (then N0 stands, and n_eff belongs to T-R3 by §46.3) or 30 EDGE FINDINGS (then
  N3, with a new floor to rule)?
- live-review's N1 is broken on its own formula, whichever reading wins.
- Step 2 fetches Kish (the design effect) and an effective-sample-size source for correlated
  returns, quoted from full text.

## 2. S1-1 read rule — STEP 1 of four, each option broken ALONE (2026-11-18 ~21:45Z)

### 2.1 What S1-1 reads today (code)

- `adaptive_apex/health/s42_instruments.py`: `WINDOW = 63`, `WINDOW_START_AFTER = "2026-11-16"`.
  Windows are consecutive, non-overlapping blocks of book dates. The lower bound is
  `mean - Z_95 * sd / sqrt(n)` over the per-date excess over the better of cash and equal-weight
  buy-and-hold.
- `milestone_score.read_value_proposition` reads the LATEST window: `w = ws[-1]`. MET iff its
  lower bound is > 0.
- So the rule is "the latest of repeated 63-period looks". A Stage-1 exit taken on the first MET
  inherits every earlier look's chance of a false pass. live-review's LF05.07 puts that at
  18.5% over 4 windows and 46% over 12, analytic.

### 2.2 The options (run3 §D), each broken alone

The arithmetic below uses a normal approximation, 252 periods a year, one-sided α = 0.05, and
80% power. It is derived from the formula, not the stores: the book has under one window since
2026-11-16.

**Option 0, as ruled (63-period windows, latest decides).**

- Breaks on power: 0.08 / 0.10 / 0.13 at book IR 0.5 / 0.75 / 1.0 (LF05.07, reproduced here).
- Breaks on repeated looks: the false-pass rate grows with every window.

**Option 1, one cumulative pre-registered window, a single look.**

- 5% false pass, by construction.
- Breaks on time: 80% power needs 6,233 / 2,770 / 1,559 days at book IR 0.5 / 0.75 / 1.0, which
  is 24.7 / 11.0 / 6.2 years.
- Breaks on discipline: the date of the look must be fixed in advance. A look taken early is a
  peek, which brings back Option 0's inflation.

**Option 2, "pool the book's ~6 independent bets over one cumulative window".**

- **Breaks on its own arithmetic: it mixes units.** S1-1 already tests the BOOK's excess. Pooling
  the book over one cumulative window IS Option 1's statistic.
- §D's 1,039 / 462 / 260 days are Option 1's days divided by 6. That holds only if the IR column
  is per BET, with the book's IR being √6 times larger. Read as a book IR, Option 2 is Option 1.
  Read as a per-bet IR, its "IR 1.0" is a book IR of about 2.45, which no stored strategy shows.
- The 6.45 participation ratio is batch 2's, on a different window. Pre-registering a breadth of
  6 for a future book is a forecast, not a measurement.
- **What survives:** "pool" adds nothing that Option 1 lacks. The question is only which IR the
  ask is written in.

**Option 3, the anytime-valid boundary** (Robbins normal mixture, ρ = 1/30, α = 0.05; the
estate's own, `adaptive_apex/testing/containment.py` and addendum 294 arm 7).

- 5% overall, and peeking every window is safe. Its scope was checked and HOLDS:
  `containment.py` tunes ρ = 1/30 for T-R3's n ≥ 30. Under its own formula, `hw_n` is smallest
  near nρ ≈ 30, about n ≈ 900, which is S1-1's horizon. ρ = 1/30 is tighter than ρ = 1/n at
  n = 63, 260, 462, 1,039 and 1,558 (width ratios 0.83 to 0.89, computed here).
- **Breaks on cost, which §D understated as "somewhat slower".** 80% power needs about 19,286 /
  8,104 / 4,376 days at book IR 0.5 / 0.75 / 1.0, against Option 1's 6,233 / 2,770 / 1,559. That
  is about 2.8 to 3.1 times longer, the price of anytime validity.
  - Method: first n where IR/√252 > hw_n + z_.80/√n, with the mixture width at unit variance. It
    is an approximation to be replaced by step 4's simulation.

**Option 4, lower the confidence.** It breaks as a test: at 63 periods, 80% power needs
confidence 28 to 37% (LF05.07). Not carried forward.

**Option 2+3, §D's recommendation.** Given the unit break, this is Option 3 with a breadth claim
attached. **§D's "about 9 to 12 months to detect IR 1.0" follows only if the IR is per bet with
breadth 6.** On a book IR of 1.0 the anytime-valid read needs about 17 years for 80% power.

### 2.3 Where step 1 leaves S1-1

- No option detects a realistic BOOK IR (≤ 1.0) at 80% power within a Stage-1 horizon.
- The honest choice is between:
  - (1) a single pre-registered look, 5% false pass, 6 to 25 years for 80% power;
  - (3) an anytime-valid read, 5% false pass however often it is read, about 3 times longer.
  - Option 0 is fast to read but mostly noise: power about 0.1, and a false pass that grows with
    each window.
- The question Hussain must answer first: **is S1-1 meant to DETECT edge, or to REFUSE a book
  without it?**
  - A refusal rule is cheap and honest at any horizon: "not MET" means "not shown", never
    "shown absent".
  - A detection rule at Stage-1 timescales is not available from any option.
- Step 2 sources the anytime-valid boundary (Howard et al. 2021), repeated-looks inflation
  (Armitage, McPherson & Rowe 1969), and IR power (Grinold & Kahn) from full text.

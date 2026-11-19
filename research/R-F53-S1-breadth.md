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

## 3. S1-3 n_eff — STEP 2 of four, sources fetched and QUOTED at each break (2026-11-18 ~22:05Z)

A research leg searched. Its central quote was re-fetched by me before use, because CL-767's step
2 found a leg's summary over-read.

| # | Source | Grade | Quoted from full text | Bears on |
|---|---|---|---|---|
| S1 | "Design effect", *WikiJournal of Science* (peer-reviewed), https://en.wikiversity.org/wiki/WikiJournal_of_Science/Design_effect, fetched by A10 2026-11-18 | A as a venue; SECONDARY on Kish 1965, p. 162 | "When clusters are all of the same size n∗, the design effect Deff, proposed by Kish in 1965 ... Deff=1+(n∗−1)ρ". The notation table: "n∗, b̄ \| Average cluster size", "K \| Total number of clusters". The condition: "every pair of observations from the same cluster is correlated with an intra-class correlation of ρ" | N1 |
| S2 | Stan Reference Manual, "Effective sample size", https://mc-stan.org/docs/2_33/reference-manual/effective-sample-size.html | B: self-published by the Stan developers; free software, nothing sold; not peer-reviewed | "The effective sample size of N samples generated by a process with autocorrelations rho_t is defined by" N_eff = N / (1 + 2 Σ ρ_t) | N2's object |
| S3 | the same manual, **arguing the other way** | B | "Because of the noise in the correlation estimates rho-hat_t as t increases, a typical truncated sum of rho-hat_t is used." An estimated n_eff inherits the noise of its correlations | N1, N2 at small n |
| S4 | Polakow & Gebbie, "How many independent bets are there?", *J. Asset Management* 9 (2008), arXiv physics/0601166 | A (venue); ABSTRACT only, the full text was not extractable | "Breadth is correctly thought of as the number of independent bets available to an investor." | N3 (Hussain's reading) |
| S5 | Sneddon 2020, "Strategy design and the fallacies of breadth", *J. Asset Management* 21(7) | ungradable from the ABSTRACT; the author is at an investment firm, so a possible B interest | argues that correlated bets can improve active performance, against the breadth view | N3, **the other way** |
| — | Kish 1995 (JOS, a scanned PDF with no text layer); Kish et al. 1975 (403); Bayley & Hammersley 1946; Thiébaux & Zwiers 1984 (403); Buckle 2004; Grinold 1989 | — | **not reached in full text; not leaned on** | — |

### 3.1 What the sources settle at each break

- **N1 (live-review's formula) is broken by S1.** Kish's n∗ is the CLUSTER SIZE (observations
  per cluster) and ρ is the correlation between OBSERVATIONS IN THE SAME CLUSTER. N1 uses the
  number of clusters (members, m = 2) and a correlation between DIFFERENT clusters' return
  series. Under Kish, for fills clustered by member, n∗ ≈ 3.5 (fills per member) and ρ is the
  within-member correlation of SHORTFALLS.
- **The estate already applies Kish correctly elsewhere.** `research/R-X07-effective-n.md` §5
  uses DEFF = 1 + (m−1)ρ with m = scenarios per FAMILY, which is a cluster size. N1 duplicates
  the name of an existing module's method with a different meaning. That is checklist item
  "an existing module it duplicates", in a form that misleads.
- **Every source reached uses the correlation OF THE QUANTITY BEING AVERAGED** (S1, S2). None
  discounts a count of cost samples by a correlation of returns. This confirms §1.2's object
  split: under T-R3's reading, any n_eff belongs to the shortfalls, and that cannot be computed
  on today's 3 + 4 fills (§1.3, N2).
- **Under Hussain's reading (edge findings), S4 is the right frame:** independent bets, counted
  from a correlation matrix of RETURNS. That is N3, not N1. S5 argues the other way: breadth is
  not simply "more uncorrelated is better". Its abstract cannot be leaned on (grade unknown),
  but it is recorded as the contrary view.
- **S3 bounds every estimated n_eff at our sizes.** On 34 to 54 common days, ρ̂ moved 0.57 to
  0.74 for the CHF pair between windows (LF04.09). An n_eff that gates on it moves the verdict
  with the window.

### 3.2 Where step 2 leaves S1-3

- **N1 is dropped:** it is broken by its own source.
- The live alternatives are:
  - **N0:** cost samples, raw count, T-R3 in sync;
  - **N3:** edge findings, counted as independent bets from return correlations against a floor
    Hussain would rule;
  - **N4:** report an n_eff beside N0 without gating.
- Step 3 restates them and recommends.

## 4. S1-3 n_eff — STEP 3 of four, refined and restated, with the RECOMMENDATION (2026-11-18 ~22:20Z)

### 4.1 The question, restated

live-review asked: "should S1-3's floor read n_eff?" Steps 1 and 2 show that question has a prior
one inside it, and **the prior one is a READING OF HUSSAIN'S OWN RULED WORDS**:

- **The code's 30:** T-R3's floor, 30 independent COST samples (fills) for a 95% CI on mean
  shortfall. S1-3 mirrors it, pinned by test.
- **His 30, R-F53-3 (b), 2026-11-16:** *"buy and hold shouldnt count as 30 strategy threshold was
  for system finding edge through our gates and testings 30 times"*. That is thirty EDGE FINDINGS.

These cannot both be what S1-3 measures. He ruled on what may COUNT toward the 30 (hunted
members, not buy-and-hold). He did not rule on what the 30 IS, and his words read it as edge
findings. **Because it is a reading, the ask is carried as one, with the quote.**

### 4.2 The options left after step 2

- **N0:** S1-3 stays T-R3's cost floor, raw fills, in sync with the gate. "Edge found 30 times"
  is a different measure.
- **N3:** S1-3 becomes Hussain's reading: independent edge findings (independent bets, S4),
  counted from return correlations, against a floor he rules. T-R3's 30 fills stay the gate's
  precondition for each finding's cost evidence.
- **N4:** N0, plus an n_eff recorded beside it that does not gate.
- **N1** was dropped at step 2, broken by Kish.

### 4.3 Refinements from the breaks

- **R-a.** Any n_eff on the COST reading uses the within-member correlation of SHORTFALLS (Kish
  S1, Stan S2). It cannot be computed until a member has fills on shared dates. Until then it
  reads UNMEASURED, never discounted by a proxy.
- **R-b.** On the EDGE reading, "independent" is measured on the members' RETURNS (S4), with the
  window stated. S3's noise caveat means the count is reported with the window it was read on,
  and with the 0.57 to 0.74 spread LF04.09 saw.
- **R-c.** The EDGE reading is the subject of CL-59 R1 ("the breadth of honest evidence"), which
  amos-assistant says this feeds. **S1-3 should not invent its own breadth count beside CL-59's.**
  That would be the "existing module it duplicates" item, ahead of the module.

### 4.4 RECOMMENDATION

**Ask the reading first, and recommend N0 + N4 for S1-3, with Hussain's "30 edge findings" routed
to CL-59 R1's breadth measure:**

- S1-3 stays the gate's 30 cost samples (N0). It does NOT read live-review's n_eff, which is
  broken by its own source.
- Beside it, S1-3 records the correctly built n_eff (R-a). That reads UNMEASURED until the
  shortfalls are pairable.
- "Did the system find edge 30 times" is CL-59 R1's breadth count, read on returns (R-b), not
  S1-3's.

**The reason, in one line:**

- it keeps the milestone in sync with the gate it mirrors;
- it uses no formula its own source contradicts;
- it puts Hussain's evident meaning (thirty findings) in the one measure built for breadth,
  instead of a second, competing count.

**What would change it:** step 4 showing that a correctly built within-member n_eff changes the
T-R3 verdict's coverage materially at our pool shapes (2 to 3 members, 3 to 15 fills each). Then
n_eff belongs IN T-R3, by §46.3, and N4 becomes a gate-change proposal.

## 5. S1-3 n_eff — STEP 4 of four, PRE-REGISTERED. The simulation is committed with this section BEFORE its first run (2026-11-18 ~22:35Z)

**Script:** `scripts/mc_s13_neff.py`. It is compile-checked only and has NOT been run. Its
docstring carries the model and its `R24` literal carries the decision.

**The model.** A pool's per-fill shortfalls carry a member effect with intraclass correlation
ρ_w (Kish's object). The members' returns carry a cross-correlation ρ_r (N1's object), which by
construction does not enter the shortfall.

**Three 95% intervals on the mean shortfall, scored by coverage:**

- RAW, T-R3 today;
- N1, live-review's widening by ρ̂_r from 54 return days;
- KISH, widening by the within-member ANOVA ICC, truncated at 0.

**Figures, each with its basis (R1):**

| figure | value | basis |
|---|---|---|
| seeds | 7, 11, 767, 31117 | the usual |
| draws per cell | 4,000 | a priori: SE ≈ 0.0035 at 0.95 |
| pool shapes (m members × k fills) | 2×15, 3×10 | the leading pools' member counts, scaled to n = 30 |
| ρ_w | 0, 0.05, 0.10, 0.30 | a priori. Today's paper shortfalls have zero dispersion (`containment.py`: *"every paper shortfall is the same number and s^2 = 0"*), so ρ_w cannot be measured |
| ρ_r | 0, 0.57, 0.74 | LF04.09's CHF pair |

**Hypotheses:**

- **Plant first:** RAW at ρ_w 0.30 (2×15) must cover < 0.90. If not, the model does not reach
  clustering and no verdict is read.
- **H1:** RAW coverage at ρ_w 0 is ≥ 0.93 for every ρ_r. Return correlation does not hurt T-R3.
- **H2:** N1 at ρ_w 0, ρ_r 0.74 covers ≥ 0.98 (it discounts with no cause). N1 at ρ_w 0.30,
  ρ_r 0 equals RAW within 0.01 (it repairs nothing).

**Decision, pre-registered:**

- If the plant is RED and H1 and H2 hold on every seed, N1 stays dropped.
- **Overturn of §4.4:** if RAW coverage at ρ_w 0.10 is < 0.90 at either shape, the
  recommendation moves. n_eff (Kish, within-member) then belongs IN T-R3, by §46.3, as a
  gate-change proposal, not as an S1-3 reader change.

## 6. S1-3 n_eff — STEP 4, the FIRST RUN of the pre-registered gate (ac44f1fa): NOT CONFIRMED. H2 FAILS by its letter; the OVERTURN TRIGGERS, and §4.4's recommendation MOVES (2026-11-18 ~22:50Z)

The full log is `research/R-F53-S1-gate/mc_s13_neff_run1_ac44f1fa.log`, 105 lines, 4 seeds. Key
cells, as coverage of the true mean shortfall by a 95% interval:

| cell | seed 7 | seed 11 | seed 767 | seed 31117 |
|---|---|---|---|---|
| 2×15, ρ_w 0, ρ_r 0.74: RAW / N1 | 0.942 / 0.987 | 0.935 / 0.984 | 0.943 / 0.985 | (H1 True) |
| 2×15, ρ_w 0.10, ρ_r 0: RAW / N1 / KISH | 0.775 / 0.788 / 0.861 | 0.775 / 0.786 / 0.862 | 0.773 / 0.784 / 0.850 | 0.776 / 0.786 / 0.858 |
| 3×10, ρ_w 0.10, ρ_r 0: RAW / KISH | 0.839 / 0.907 | 0.817 / 0.882 | 0.824 / 0.890 | 0.831 / 0.892 |
| 2×15, ρ_w 0.30, ρ_r 0: RAW / N1 / KISH | 0.568 / 0.581 / 0.768 | 0.569 / 0.578 / 0.759 | 0.559 / 0.571 / 0.764 | 0.547 / 0.559 / 0.761 |

**Read in the pre-registered order:**

- **Plant RED** on every seed. RAW at ρ_w 0.30 covers 0.55 to 0.57, so the model reaches
  clustering.
- **H1 HOLDS** on every seed. Return correlation does not hurt T-R3: RAW at ρ_w 0 covers 0.93 to
  0.95 at every ρ_r. live-review's premise that correlated RETURNS overstate T-R3's evidence is
  refuted for the object T-R3 measures.
- **H2 FAILS, by its letter, on every seed.**
  - Its first half holds: N1 over-discounts, at 0.984 to 0.997 with no clustering.
  - Its second half fails: N1 at ρ_w 0.30, ρ_r 0 differs from RAW by 0.009 to 0.016, against
    a bar of 0.01. The cause, read from the model: ρ̂_r on 54 independent noise days, truncated
    at 0, averages above 0, so N1 always widens a little.
  - N1 still repairs nothing material (0.56 to 0.58 against 0.95). But the bar was 0.01 and it
    is missed. **Recorded as a failure, and the threshold is not moved after the fact.**
- **OVERTURN TRIGGERS** on every seed. At ρ_w 0.10, RAW covers 0.77 to 0.84, below 0.90 at both
  shapes.

**Pre-registered consequence, APPLIED: §4.4's recommendation MOVES.**

- Within-member clustering of shortfalls, at a modest ρ_w of 0.10, takes T-R3's raw-count CI
  from 95% to about 78 to 84% coverage at our pool shapes.
- So an n_eff DOES belong, but **IN T-R3, as Kish's within-member form**, by §46.3's repair
  route. It does not belong in S1-3's reader, and it is NOT live-review's return-correlation
  form, which H1 refutes and which N1's cells show repairing nothing.
- KISH itself repairs only in part with 2 to 3 clusters: 0.85 to 0.91 at ρ_w 0.10, and 0.76 to
  0.84 at 0.30. With so few clusters the ICC estimate is noisy (S3) and z is too narrow; the
  standard remedy is t with (clusters − 1) degrees of freedom. That is a design point for the
  §46.3 proposal, not tested here.

**Limits, stated:**

- ρ_w is UNMEASURED on our stores, because paper shortfalls have zero dispersion today
  (`containment.py`). The overturn rests on ρ_w 0.10 being plausible, which was chosen a priori.
  Real fills will measure it.
- The gate shows the exposure is real if ρ_w ≥ 0.10. It does not show that ρ_w is 0.10.

**The S1-3 ask, therefore, is two items:**

- **(a) The reading** of his 30: cost samples (the gate's) or edge findings. Edge findings route
  to CL-59 R1's breadth measure.
- **(b) A proposal, through §46.3 and not decided here:** T-R3 counts fills with Kish's
  within-member design effect, using t with (clusters − 1) degrees of freedom, once shortfalls
  carry dispersion. live-review's N1 is dropped (H1).

## 7. S1-1 read rule — STEP 2 of four, sources fetched and QUOTED at each break (2026-11-18 ~23:05Z)

| # | Source | Grade | Quoted from full text | Bears on |
|---|---|---|---|---|
| T1 | Howard, Ramdas, McAuliffe & Sekhon 2021, *Annals of Statistics*, https://ar5iv.labs.arxiv.org/html/1810.08240; the quotes were re-fetched by A10 | A | "A confidence sequence is a sequence of confidence intervals that is uniformly valid over an unbounded time horizon." "It is perhaps surprising that these four properties come at a numerical cost of less than doubling the fixed-sample, asymptotic interval width". "there is a unique time m at which u(v)/√v is minimized; m is proportional to tuning parameter ρ" | Option 3 |
| T2 | Johari, Pekelis & Walsh, "Always valid inference", arXiv 1512.04922 | B: the authors built Optimizely's always-valid product, which they sell | "Even with 10,000 samples ... Type I error can easily increase fivefold." | Option 0, peeking |
| T3 | Sokolova & Sokolov 2026, arXiv 2602.06379 | E: a preprint, unreplicated, clinical setting | "the group sequential rule substantially outperforms the e-value (87% vs 69% power with 5 looks)"; it reverses under continuous monitoring (200 looks: GS 10.0% vs 75.0%) | **the other way**: O5 |
| T4 | Spotify Confidence docs, https://confidence.spotify.com/docs/experiments/stats/sequential-tests.md | B: Spotify sells the platform | "Group sequential tests tend to have higher power compared to always-valid tests." "If you can give a reasonable estimate, then you should use a group sequential test." | **the other way**: O5 |
| — | Armitage, McPherson & Rowe 1969; Pocock 1977; O'Brien & Fleming 1979; Lan & DeMets 1983; Grinold 1989; Grinold & Kahn | — | **not reached in full text**. The IR t-statistic IR·√years used in §2 is a standard identity that NO source fetched here states, so it is marked unsourced | — |

### 7.1 What the sources settle at each break

- **Option 3's cost is bounded by T1.** "Less than doubling" the width is up to about 4 times
  the days at equal power. Our measured 2.8 to 3.1 times sits inside that bound. T1 also
  confirms ρ sets where the boundary is tightest, matching §2.2's scope check.
- **Option 0's inflation:** T2's fivefold is for continuous monitoring and does not transfer to
  63-day windows. Our own 18.5% over 4 windows and 46% over 12 (LF05.07, analytic) stand on the
  formula, not on T2.

### 7.2 A NEW OPTION from the sources that argue the other way, broken ALONE (step 1's rule: options that appear later)

**O5, group-sequential:** pre-plan K looks, one per 63-period window, with an α-spending boundary
(Pocock or O'Brien-Fleming shape, Lan-DeMets spending).

- **For:** S1-1's looks ARE scheduled, one per window, which is the case T3 and T4 say favours
  GS (T3: 87% against 69% power at 5 looks). 5% overall.
- **Breaks:**
  - **K must be fixed in advance.** Stage-1 has no ruled end date. With an open-ended number
    of windows, an α-spending plan must either name a maximum (say 12 windows, 3 years) and
    stop there, or it degrades towards the always-valid bound. T3's own reversal at 200 looks
    shows that direction.
  - The power gain T3 measures is at clinical effect sizes. At book IR ≤ 1.0 every option is
    slow (§2.2), and how much of T3's gap survives is unknown. Step 4 measures it.
  - **The sources are E and B.** Pocock, O'Brien-Fleming and Lan-DeMets (A) were not reached in
    full text, so O5 cannot be decided on A today. B shapes it, per the method.

### 7.3 Where step 2 leaves S1-1

- Option 2 stays broken (units, §2.2).
- Options 1, 3 and O5 are live. All give 5% false passes and differ only in power and
  discipline:
  - **1:** a single fixed look date;
  - **3:** read any time, about 3 times longer;
  - **O5:** a fixed maximum number of looks, and plausibly between 1 and 3 in power.
- Option 0 stays as ruled until Hussain rules otherwise. Its false pass grows with each window.
- Step 3 restates and recommends. Step 4 simulates 1, 3, O5 and 0 at book IR 0, 0.5 and 1.0,
  with looks every 63 periods.

## 8. S1-1 read rule — STEP 3 of four, refined and restated, with the RECOMMENDATION (2026-11-18 ~23:15Z)

### 8.1 The question, restated

S1-1 as ruled (334496a8, e58697b6): the lower 95% bound of the book's net excess over the better
of cash and equal-weight buy-and-hold is above 0, over a 63-period window, and the latest window
decides. Read every 63 periods, its false-pass rate grows with each window (46% by 12). Its power
per window is about 0.1 at book IR ≤ 1.0.

**The question for Hussain:** how should S1-1 be read across windows so that "MET" keeps a 5%
false-pass rate, given that no rule DETECTS a book IR ≤ 1.0 within a few years?

### 8.2 The options after step 2

| option | false pass | power | discipline | basis |
|---|---|---|---|---|
| 0, as ruled | grows with each window: 18.5% by 4, 46% by 12 | ~0.1 per window | none | LF05.07 analytic |
| 1, single pre-registered look | 5% | the highest at its date | the date fixed in advance; no peeking | A (standard) |
| 3, anytime-valid (Robbins, ρ 1/30) | 5%, however often read | ~1/3 the speed of option 1 (§2.2) | none; reuses `containment.py` | A (T1) |
| O5, group-sequential, K looks | 5% over K | between 1 and 3 (T3, T4) | K and a final date fixed in advance | E and B only (T3, T4); A not reached |
| 2 | — | — | — | broken (units, §2.2) |
| 4 | — | — | — | not a test |

### 8.3 Refinements from the breaks

- **R-a.** Keep the 63-period rows as a recorded TRAIL. They decide nothing, the same way S1-2
  keeps its rows (run3 §D).
- **R-b.** Say plainly what NOT MET means under any 5% rule: "not shown", never "shown absent".
  At book IR 1.0, option 3 needs about 12 years for 80% power, and option 1 needs about 6.2.
  S1-1 will read NOT MET for most of Stage-1 whatever the rule.
- **R-c.** Reuse, do not duplicate. Option 3's boundary is `containment.py`'s, one owner, with
  ρ = 1/30. Its scope at S1-1's horizon was checked in §2.2.

### 8.4 RECOMMENDATION

**Option 3, the anytime-valid boundary, read at every window, with the 63-period rows kept as a
trail.**

**The reason, in one line:**

- it is the only option that keeps 5% however often S1-1 is read, without fixing an end date
  Stage-1 does not have;
- it is decided on an A source (T1);
- it reuses a built mechanism.

**Its cost, stated with the recommendation:** about 3 times slower to detect than one fixed look
(§2.2). §D's "9 to 12 months at IR 1.0" does not hold for a BOOK IR (§2.2, the unit break).

**What would change it:** step 4 showing that O5, with K = 12 windows (3 years), reaches at least
0.10 more power than option 3 by window 12, at book IR 1.0 or 2.0, at 5% overall. Then O5 is
recommended instead, with K and the final date put to Hussain as a ruling.

## 9. S1-1 read rule — STEP 4 of four, PRE-REGISTERED. The simulation is committed with this section BEFORE its first run (2026-11-18 ~23:25Z)

**Script:** `scripts/mc_s11_read_rule.py`. It is compile-checked only and has NOT been run. O3
calls the SHIPPED `containment.uniform_half_width` (ρ 1/30).

**The model.** The book's daily excess is i.i.d. N(IR/√252, 1), at book IR 0, 0.5, 1.0 and 2.0.
It is read once per 63 periods for 12 windows (3 years). An option passes a path the first time
it reads MET.

**The options:** O0 (as ruled, MET on any window), O1 (one look at window 12), O3 (step 3's
recommendation) and O5 (Pocock constant, calibrated to 5% under IR 0 on a separate seed,
20261118).

**Figures, each with its basis (R1):**

| figure | value | basis |
|---|---|---|
| paths per cell | 4,000 | a priori |
| windows K | 12 (3 years) | a priori: the horizon §D quoted |
| Pocock calibration | 20,000 null paths | a priori |
| IR 2.0 | included | brackets the edge of plausibility; no stored strategy shows it |

**Hypotheses:**

- **Plant:** O0's false pass by window 12 is ≥ 0.30. It must be RED, or no verdict is read.
- **H1:** O1, O3 and O5 each read ≤ 0.065 false pass on every seed.

**Decision, pre-registered:**

- Recommend O3, unless O5's power by window 12 beats O3's by ≥ 0.10 at IR 1.0, or at IR 2.0, on
  every seed. That is the §8.4 overturn. In that case O5 is recommended, with K and the final
  date put to Hussain as a ruling.

## 10. S1-1 read rule — STEP 4, the FIRST RUN of the pre-registered gate (c7f25d02): the plant is RED, H1 HOLDS, and the OVERTURN TRIGGERS. §8.4's recommendation MOVES from O3 to O5 (2026-11-18 ~23:45Z)

The full log is `research/R-F53-S1-gate/mc_s11_read_rule_run1_c7f25d02.log`. O5's Pocock constant,
calibrated under IR 0 on seed 20261118, is 2.3371. The table gives the probability of reading MET
by window 12 (3 years), with ranges over the 4 seeds:

| book IR | O0 as ruled | O1 single look | O3 anytime-valid | O5 group-sequential |
|---|---|---|---|---|
| 0 (false pass) | **0.470–0.480** | 0.046–0.054 | 0.006–0.009 | 0.044–0.053 |
| 0.5 | 0.647–0.667 | 0.212–0.222 | 0.032–0.038 | 0.150–0.164 |
| 1.0 | 0.809–0.814 | 0.516–0.547 | 0.143–0.149 | **0.389–0.410** |
| 2.0 | 0.973–0.978 | 0.963–0.972 | 0.706–0.714 | 0.905–0.913 |

**Read in the pre-registered order:**

- **Plant RED** on every seed. As ruled, a book with NO edge reads MET at least once in 3 years
  about 47% of the time. That reproduces LF05.07's analytic 46% by simulation.
- **H1 HOLDS.** O1, O3 and O5 each keep the false pass at or below 0.054.
- **OVERTURN TRIGGERS** on every seed. O5 beats O3 by 0.24 to 0.26 at IR 1.0 and by about 0.20
  at IR 2.0. **§8.4's recommendation (O3) is WITHDRAWN, and O5 is recommended**, with K and the
  final date put to Hussain as a ruling.

**What else the run shows, stated so the ask is honest:**

- **O3 is far more conservative than its 5% at 12 looks** (0.6 to 0.9% false pass). It pays for
  validity at every possible look, while S1-1 only looks 12 times. That is T4's point ("group
  sequential tests tend to have higher power") measured on our shape.
- **O1 (one look at year 3) has the most power at that date:** 0.52 to 0.55 at IR 1.0. But it
  cannot read MET before then. O5 trades some of that for the right to stop at any window.
- **No rule gets near 80% at book IR ≤ 1.0 in 3 years.** O5 reaches about 0.40 at IR 1.0 and
  0.16 at IR 0.5. NOT MET will mostly mean "not shown" (§8.3 R-b).
- **§2.2's analytic O3 days were an approximation.** The simulated O3 power at IR 1.0 over 756
  days (0.15) confirms that O3 is slow, so that section's conclusion stands.

**The limits of O5, carried into the ask:**

- **K must be fixed.** The constant 2.3371 is valid for EXACTLY 12 looks at 63 periods. Reading
  past window 12 needs a new plan, and that act needs a ruling.
- **The sources for O5 are B and E** (T3, T4). The A sources (Pocock 1977, Lan-DeMets) were not
  reached in full text. This gate is our own measurement (D) on our shape, and it agrees with
  T3 and T4.
- **The model is i.i.d. normal excess.** Real excess is fat-tailed and autocorrelated. The
  per-window sd plug-in is the same for every option, so the ranking is likely robust, but the
  levels are not claims about the book.


## R-24 (c) graded leg, restated (dated addition, 2026-11-19, session A10)

*Added at amos-assistant's word after CL-863 (21097e96): `tools/r24_conformance.py` reads a graded row only when the GRADE is the row's first cell. The sources below are already in this note above, with their grades; they are restated here in that form, nothing is re-graded upward, and where an earlier grade sits above the A/B/C/E scale (addendum 411) it is corrected here and said.*

| Grade | Source | Quoted | Where above |
|---|---|---|---|
| A | Howard, Ramdas, McAuliffe & Sekhon 2021, Annals of Statistics (arXiv 1810.08240) | "these four properties come at a numerical cost of less than doubling the fixed-sample, asymptotic interval width" | section 7, T1 |
| A | "Design effect", WikiJournal of Science (peer-reviewed venue; SECONDARY on Kish 1965, p. 162) | quoted in section 3, S1 | section 3, S1 |
| B | the same manual as section 3's S3, arguing the other way | "Because of the noise in the correlation estimates rho-hat_t as t increases, a typical truncated sum of rho-hat_t is used." | section 3, S3 |


**Agreement:** S1-3: the research (Kish's design effect, A) and the measurement on our stores agree that raw fills overcount independent bets. The pre-registered run (a040c38e) DISAGREED with step 3's placement and overturned it: the within-member n_eff belongs in T-R3 via 46.3, and H2 failed by its letter (disclosed in section 6). S1-1: the research (Howard 2021, A: a confidence sequence costs "less than doubling" the width) and the simulation agree that always-valid monitoring is slower than one fixed look. They DISAGREE on which rule wins at Stage 1's horizon. The run (0552f3e4) found O5, group-sequential at 63-day looks, beat step 3's O3 (Robbins mixture) by 0.20 to 0.26 power on every seed, so the recommendation moved to O5 (section 10), with K put to Hussain.

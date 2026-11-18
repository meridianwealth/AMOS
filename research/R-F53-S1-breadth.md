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

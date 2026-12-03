# R-CL799-1: which breadth is "the measured effective breadth" in Z3's done-when, the four steps

Cluster F13-BREADTH-AND-THEME, row CL-799 (register row Z3 `M14-BREADTH-RESTATED`). Session A10,
worktree wt-A10, 2026-12-03.

**Four-step: step 1 of 4**

Why this note exists. Addendum 1327 (2026-11-19) put R-CL799-1 IN FORCE as built, "per amos-assistant
2026-11-19", owing the four steps before any ask. Its note `research/R-CL799-breadth-restated.md` is not a
four-step note, and F13's close F13-20261119T123023Z-278 came back NOT CLOSED on check A (F272 / CL-1043).
Before writing this note, `adopt_authority.ruled_index` was run over `MILESTONE_LEDGER.md` (2026-12-03, at
amos-assistant's word): it holds no R-CL799 id, and every ledger line naming R-CL799 sits inside addendum
1327. The reading is self-resolved, not his, so the four steps are owed (not a CL-1051 case).

The reading under test, verbatim from addendum 1327: *"R-CL799-1: the measured breadth is the held book's
representative rank, with D-a and the floor beside it."*

## Route (R4, with file and quote)

The claim: vault `05-build/open-items.md`, row CL-799, *"M0's years-to-evidence figures (67.7 / 30.1 / 10.8 /
4.2) still rest on breadth forced to 1 and have not been restated at the measured effective breadth."* The
question this note answers is narrower: WHICH measured breadth. Steps 1 to 5 were run in the earlier note
(section 1) and are not repeated here. Step 4 answers what governs: `research/detectability.years_to_evidence`
computes *"portfolio_sharpe = single_sharpe * math.sqrt(max(eff_breadth, 1e-9))"*. So B is whatever number
makes ONE stream's Sharpe times sqrt(B) equal the book's Sharpe. That is the consumer's own definition, and
every reading below is held to it.

## Classification

A record read by people. No money, venue order, universe, compliance, §51/§46.3 amendment, external send or
new number in a decision path. `EFFECTIVE_BREADTH_TODAY` (read by `runtime/power_gate.py` for one candidate)
is R-CL799-3's matter and is not touched here.

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL799-1-gate/step1_measure.py` (read-only, live root
C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod, 2026-12-03T10:15Z, tree at 832dbb53); output
`research/R-CL799-1-gate/step1_run.log`. Every figure below is derived from data, from that log, unless it
says otherwise.

### 1.1 What the stores say today

- **The held book has changed since the reading was made.** On 2026-11-19 it held 5 members. Today
  `load_held_book` admits **24** of 49 (25 excluded). 19 HOLD-* strategies that were excluded on 11-19 as
  *"declared absence (13A): T1: 14 bar points < the 20-point floor"* now carry scores. S-BG-0239 is now OUT
  (*"negative score is not a weight"*). The earlier note's pre-mortem named exactly this (*"The held book
  changed ... it is a snapshot, not a standing number"*), and it has happened inside two weeks.
- The earlier measurement script no longer runs on this book: its fixed 3,300-bar window is longer than the
  24 members' common history (2,886 dates, 2014-12-24 to 2026-12-02): `IndexError` at line 80.
- **An identity, checked on the stores.** For an equal-risk book (each stream scaled to unit volatility, then
  averaged), the book's Sharpe is Σsᵢ / sqrt(1ᵀR1). So (S_book / s̄)² = n² / 1ᵀR1 **for any Sharpe vector**,
  equal or not. That is the §18 count computed from the full correlation matrix. The log shows it to three
  decimals in every window (common: 4.295 = 4.295; last 756: 6.828 = 6.828; each half likewise). So M0's B
  has an exact measured counterpart for the equal-risk book, and it is not an eigenvalue rank.

| Window (24 members) | n²/1ᵀR1 (= realised equal-risk scaling) | 1ᵀR⁻¹1 (optimal, equal Sharpes) | representative rank | effective rank | participation ratio | realised optimal (in-sample Sharpes) |
|---|---|---|---|---|---|---|
| common, 2,886 days | **4.295** | 6.699 | 12.805 | 15.862 | 9.571 | 8.794 |
| last 756 | 6.828 | 9.792 | 17.476 | 18.569 | 14.044 | 10.910 |
| first half, 1,443 | 3.671 | 5.960 | 11.079 | 14.342 | 7.835 | 14.093 |
| second half, 1,443 | 5.323 | 8.756 | 16.348 | 17.247 | 11.573 | 9.527 |

Also: pairwise date-aligned ρ̄ 0.158, so §18's n/(1+(n-1)ρ̄) is 5.187; on co-active days ρ̄ 0.173, so 4.830.
The traded pair (BTC-USD, XRP-USD): ρ 0.459, so 1.371 on full history; ρ 0.724, so 1.160 on the last 756.
R5's yearly record (`artifacts/breadth/breadth_2026-10-13.json`, its own `due` flag reads True) gives a
representative rank of 2.72 to 3.58 per reference instrument (AMD 2.721, XAUUSD 2.823, BTC 2.842, SPY 3.350,
EURUSD 3.577).

### 1.2 (a) The reading as built: the held book's representative rank (headline), with D-a and the floor beside it

**Breaks.** At n=5 it was 5–11% above the realised scaling (earlier note, section 3). At n=24 it reads 12.8
against a realised 4.3, which is **3.0x generous**, and the gap moves with the window (2.6x to 3.0x). The
cause is structural. The representative rank counts *how many distinct directions* the correlation matrix
has. M0's B counts *how much the book's Sharpe exceeds one stream's*. With many weakly correlated members
plus one strong common factor (first eigenvalue 6.58 of 24), the first number grows with n and the second
saturates near 1/ρ̄. The years-to-evidence at this B would be read about 3x too short. **The reading fails on
the consumer's own definition once the book is not small.**

### 1.3 (b) D-a, the traded pair's §18 count (M0's literal quantity re-read)

**Breaks.** 1.16 to 1.37. It is a true measurement of an instrument pair, but the held book holds neither BTC
nor XRP (both excluded, negative score). It answers what `traded_universe` declares, not what is held. As a
headline it understates the book's breadth 3x to 5x.

### 1.4 (c) D-b, R5's yearly per-instrument family breadth

**Breaks.** 2.72 to 3.58 per reference instrument. It measures what the creation loop COULD express on one
instrument, gross of cost (`cost` 0.0 in the record), and it is an eigenvalue rank, so it carries break (a)'s
structural fault too. The record is also overdue by its own flag. It cannot be the book's B.

### 1.5 (d) The §18 count n²/1ᵀR1 on the held book (equal-risk scaling)

**Holds on the identity, breaks on stability.** It IS M0's B for an equal-risk book, exactly. It moves from
3.67 to 5.32 between halves and to 6.83 on the last 756 days, so one figure is a window choice. Its pairwise
form (5.19) uses different dates per pair and is not the same object: the matrix form on aligned dates is
the one the identity holds for. Weights: the held book carries score weights (0.025 to 2.289), not equal
risk. So the identity holds for the equal-risk book, not for the book as weighted. Named and not fixed here.

### 1.6 (e) 1ᵀR⁻¹1, the optimal equal-Sharpe book

**Breaks as a headline.** 5.96 to 9.79. It assumes weights chosen with the correlation matrix known, which no
held-book weighting does (scores are not R⁻¹-derived). It is a ceiling, not what the book earns.

### 1.7 (f) The realised optimal scaling, s'R⁻¹s / s̄², on the members' own Sharpes

**Breaks.** 8.79 on the common window, 14.09 on the first half, 9.53 on the second. It is driven by in-sample
Sharpe dispersion (first half: s_min −0.019, s_max 1.378), on the same history the members were admitted on.
It is a reused holdout by construction and moves 60% between halves.

### 1.8 (g) No single figure: a dated table of every form, no headline

**Breaks on use.** A reader of M00-notes needs one horizon. A table with 4.3 and 12.8 side by side and no
rule invites the shorter horizon. Kept as the FORM the record takes, not as the answer.

### 1.9 What survives step 1

Only (d) survives as the headline candidate, because it is the consumer's quantity exactly. Two faults stand
against it: window dependence (3.67 to 6.83), and weights that are not equal risk. (a), the reading in
force, fails at today's n by 3x. The step-2 sources must answer three questions:
1. Does the literature define breadth for the sqrt(B) law as an eigenvalue count or as the variance-ratio
   count?
2. How is a breadth figure stabilised across windows?
3. Does anything argue that eigenvalue-based effective-bet counts ARE the right scaling?

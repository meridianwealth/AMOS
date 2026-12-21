# R-CL1398-1: CL-1143's cross-instrument half. Repair the check by §46.3 before a third trial, or accept a known detection limit? The four steps

F13-BREADTH-AND-THEME / CL-1398, session A13, worktree wt-A13, 2026-12-21. Dispatched from batch B-2026-12-18
(Hussain, 2026-12-18: "approved"). The cluster waits for Hussain whatever this note recommends (CL-1399 in the
same cluster is a structural kept kind; see `research/R-CL1399-1-partial-coverage-four-steps.md`). Prior
research, read and not repeated: `research/R-CL1143-CL1144-exposure-and-coverage.md` (A10, sections 10-16:
trial 1 Pearson bound, trial 2 rank bound, both NOT ADOPTED). Measurement script and log:
`research/R-F13-four-steps-gate/step1_measure.py`, `step1_measure.log` (live stores, tree b4b4d6ee,
2026-12-21).

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The claim, with file and quote: CL-1398, *"a copy of one exposure on ANOTHER instrument is surfaced by nothing:
BH-ISUS-001 and HOLD-ASML.AS-1d run at paper rank correlation 0.914 over 26 shared days"*; the code,
`adaptive_apex/testing/exposure_overlap.py`: *"Only `instrument_overlaps` is wired (the tester's intake
sweep). The behavioural readings are NOT wired"*.

1. Our data: answered at step 1 (paper returns and the instruments' vendor histories).
2. The docstring declares the absence and both trials' verdicts. Declared, so the absence is not in question.
3. Provenance and scope: the bar *">= 95% of rho-0.95 copies at n 26 under t3"* is A10's pre-registered
   adoption criterion (R-CL1143-CL1144 section 10, "Decision, ADOPT the rule iff"), chosen a priori for the
   simulation. Its scope is the gate, not a registered scenario: Grep of vault `02-scenarios/` for exposure,
   duplicate, near-dup, cross-family finds one line, G4-3 *"measures concentration on **effective** exposure
   rather than position count"*, which states no detection bar.
4. Consumers: none decide on it. The docstring of `scripts/loop_tester.py` rules near-duplicates *"ADMITTED
   but SURFACED"*; T-R15..T-R18's slot allocation is the reader the row names.
5. What happened: `data/tester/loop_progress.jsonl` carries the intake sweep's same-instrument overlaps only.
6. Ledger: addendum 1672 carries the question to the sitting; no ruling.

Clause (c) is the one that bites, in the other direction: the row's EXAMPLE is a measurement, and step 1
re-measures it.

## Differential

- **G-A, no rule meets the bar at n 26** (A10's reading): the check is infeasible at the paper window, so the
  check must be repaired or the limit accepted.
- **G-B, the wrong data for the question:** a 26-34 day paper window in a sell-off measures the REGIME, not
  sameness (Longin & Solnik 2001; Forbes & Rigobon 2002, both in A10's table), so a rule on it is wrong
  whatever its power; for strategies whose paper return IS an instrument's return, a long instrument history
  answers the question at an n where the bar is attainable.
- **G-C, the row's premise:** BH-ISUS-001 and HOLD-ASML.AS-1d may not be one exposure at all.
Separating evidence: for every pair the paper rule surfaces, the same pair's correlation on a year of vendor
history. G-A predicts the year agrees (a copy stays a copy); G-B and G-C predict it does not.

## Gap

**Missing:** a reading of whether two admitted strategies on DIFFERENT instruments are one exposure. **Today in
its absence:** the intake sweep names same-instrument overlaps only (CL-1143's build), and two cross-instrument
records of one bet would read as two pieces of forward evidence.

## Classification

Surfacing only; decides nothing; touches no money, order, universe or compliance verdict. The QUESTION asked of
Hussain is whether the check (a pre-registered gate criterion) may change, which R3 reserves. No new number in
a decision path in any option below.

## Pre-mortem

Assume the recommendation was taken and failed in a month. (i) The long-history lens surfaced sector neighbours
(waste haulers, auto-parts retailers) as "one exposure" and the field was ignored. (ii) The lens read hold
strategies only, and an active copy across instruments went unseen. (iii) A third trial run on the same worlds
with a relaxed bar passed by construction (a reused holdout). Each is tested at step 3's break-test.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show

`research/R-F13-four-steps-gate/step1_measure.log`: 49 strategies with paper returns (35 buy_and_hold, 14
active), 1,066 cross-instrument pairs with at least 10 shared days, n 11 to 83; 49 pairs at n >= 60.

Trial 2's rank rule (`exposure_overlap.spearman` / `rank_lower`, lower bound > `CLUSTER_LINKAGE` 0.70) on
today's paper returns surfaces 5 pairs, every one a buy_and_hold pair; the same pair on each instrument's last
252 vendor returns (`data/cache/<SYM>_daily.csv`, joined on dates):

| Pair | Paper n | Paper r_s (lower) | Vendor n | Vendor r_s (lower) |
|---|---|---|---|---|
| BH-ISUS-001 / HOLD-ASML.AS-1d | 26 | 0.914 (0.811) | 240 | **0.646** (0.563) |
| HOLD-RSG.US-1d / HOLD-WM.US-1d | 34 | 0.893 (0.791) | 252 | 0.821 (0.775) |
| HOLD-ADI.US-1d / HOLD-CAT.US-1d | 34 | 0.883 (0.772) | 252 | **0.675** (0.599) |
| BH-ISUS-001 / HOLD-DPLM.LSE-1d | 26 | 0.881 (0.744) | 243 | **0.479** (0.372) |
| HOLD-ADI.US-1d / HOLD-LRCX.US-1d | 34 | 0.855 (0.721) | 252 | **0.683** (0.609) |

Four of the five fall below 0.70 on a year of the instruments' own returns; the row's own example, ISUS / ASML,
is 0.646. The vendor lens alone, over every hold pair (last 252, lower > 0.70), surfaces 2: RSG / WM (0.821)
and AZO / ORLY (0.808, which the paper rule misses today).

### 1.2 The options, each broken alone

- **P1, repair the check by §46.3's route, then a third trial.** Broken: §46.3 governs registered scenarios
  (four fields S1-S4, *"frozen before any run"*); the 95% bar is no scenario (1.1, route step 3). The route the
  question names has no object, and a bar relaxed after two failures and re-run on the same worlds is a reused
  holdout.
- **P2, accept the known detection limit and wire trial 2's rank rule on paper returns.** Broken on our stores:
  4 of its 5 live surfacings are not one exposure by a year of the same instruments' returns, including the
  row's example. Its simulated false rate held (at most 0.075) because the worlds held correlation constant;
  the live book's window is a sell-off, where correlation rises (G-B). It would cry wolf where it matters.
- **P3, surface only at n >= 60 paper days.** Broken: 49 of 1,066 pairs qualify today; a copy is unseen for
  its first three months, and a 60-day window in one regime carries P2's defect at lower power.
- **P4, a long-history lens: for two buy_and_hold strategies (whose paper return is the instrument's return),
  the rank rule on the instruments' last 252 vendor returns.** Surfaces RSG / WM and AZO / ORLY, each a pair of
  one-industry names. Broken: it reads 35 of 49 strategies only (an active strategy's return is not its
  instrument's), and it carries P2's linkage line (0.70), so sector neighbours above it are surfaced. And it
  is untested by any gate: its false rate under a regime world is unknown.

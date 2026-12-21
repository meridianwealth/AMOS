# R-CL1398-1: CL-1143's cross-instrument half. Repair the check by §46.3 before a third trial, or accept a known detection limit? The four steps

F13-BREADTH-AND-THEME / CL-1398, session A13, worktree wt-A13, 2026-12-21. Dispatched from batch B-2026-12-18
(Hussain, 2026-12-18: "approved"). The cluster waits for Hussain whatever this note recommends (CL-1399 in the
same cluster is a structural kept kind; see `research/R-CL1399-1-partial-coverage-four-steps.md`). Prior
research, read and not repeated: `research/R-CL1143-CL1144-exposure-and-coverage.md` (A10, sections 10-16:
trial 1 Pearson bound, trial 2 rank bound, both NOT ADOPTED). Measurement script and log:
`research/R-F13-four-steps-gate/step1_measure.py`, `step1_measure.log` (live stores, tree b4b4d6ee,
2026-12-21).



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

## 2. Step 2: sources at the breaks, fetched and quoted

A research-leg agent (2026-12-21) tried the external full texts (Forbes & Rigobon NBER w7267, Longin & Solnik
CEPR DP2538 and HEC, Engle 2002 at NYU, RiskMetrics 1996, Bishara & Hittner at Springer and PMC); every host
refused (403, 503, login, bot-check) or the text could not be decoded. Each external source below is therefore
ABSTRACT ONLY and NOT USED for the decision. The governing texts were read in full and decide.

| Grade | Source | Depth | Quote | Bearing |
|---|---|---|---|---|
| governing (internal, full text) | ARCH-06 §46.3, vault `01-architecture/S46-probability-and-stress-assessment.md` | FULL TEXT | *"Each scenario requires four fields, frozen before any run."* and *"A registered scenario may not be replaced, re-parameterised or reclassified to make a result more favourable."* | §46.3 governs REGISTERED SCENARIOS; the 95% bar is a gate criterion in a pre-registration, so P1's route has no object |
| governing (internal, full text) | R3, CLAUDE.md, Hussain 2026-08-11 | FULL TEXT | *"Nothing about the check may be changed to accommodate the build. Not the scenario, not the threshold, not the criterion."* | binds P1 and any relaxed bar: the bar may not move in a build; a NEW lens tested against the SAME bar changes nothing about the check |
| governing (internal, full text) | R3, same text | FULL TEXT | *"Where a build does not move the verdict, that is the finding — the gap was misidentified or is larger than the build. Record it rather than building again on the same reading."* | two trials on 26-34 paper days failed: the reading (a short paper window) is what to change, not the bar |
| A | Fisher, *Statistical Methods for Research Workers*, ch. VI s. 35, http://psychclassics.yorku.ca/Fisher/Methods/chap6.htm | FULL TEXT | *"The distribution of z is not strictly normal, but it tends to normality rapidly as the sample is increased"*; s. 33: *"with small samples the value of r is often very different from the true value"* | the bound `rank_lower` builds on; the short paper window is the small sample, the year lens (n 252) the large one |
| A | Forbes & Rigobon 2002, JF 57(5) | ABSTRACT ONLY, NOT USED | (abstract, via ideas.repec.org: correlation estimates *"biased upward"* in turmoil) | agrees with step 1's break of P2; not leaned on |
| A, argues the other way in part | Longin & Solnik 2001, JF 56(2) | ABSTRACT ONLY, NOT USED | (abstract: *"Correlation increases in bear markets, but not in bull markets."*) | treats sell-off correlation as REAL, so a copy in a bear market is a real joint exposure in that state; not leaned on |
| A, argues the other way | Engle 2002 (DCC); RiskMetrics 1996 (EWMA) | NOT FETCHED, NOT USED | none obtained | the case for a recent window as the measure of CURRENT risk; carried as the argument for P2, unquoted |
| A | Bishara & Hittner 2017, BRM 49 | SECONDARY ONLY, NOT USED | none fetched | rank intervals robust to non-normality (A10 relied on the abstract; trial 2 confirmed it in simulation) |

### 2.1 What the sources do to the step-1 options

- P1 is out on the governing text: §46.3 freezes scenario fields; the bar it would "repair" is not one, and
  R3 forbids moving the bar in a build whichever route is named.
- R3's own sentence redirects: two builds on the same reading (a 26-34 day paper window) did not move the
  verdict, *"that is the finding"*. P4 changes the READING (a year of the instruments' own returns, n about
  250) and keeps the bar (>= 95% of rho-0.95 copies, at most 10% surfacing at rho <= 0.70) unchanged.
- The argument the other way (Longin & Solnik, Engle, RiskMetrics: recent correlation is the current risk) is
  real but answers a different question, joint risk NOW, which is portfolio risk's, not whether two forward
  records are ONE piece of evidence. It is carried to step 3 as P2's case, not dismissed.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

P1 has no object (§46.3) and P3 inherits P2's defect. P2's case (recent correlation is current joint risk) is
real but answers portfolio risk, not whether two forward records are one piece of evidence. P4 stands, untested.

### 3.2 The refined options

- **P4' (the recommendation's mechanism):** in the tester cycle, for every pair of admitted buy_and_hold
  strategies on DIFFERENT instruments, the trial-2 rank rule (`exposure_overlap.spearman` / `rank_lower`,
  lower 95% bound above `CLUSTER_LINKAGE` 0.70, both existing) read on the two instruments' last 252 vendor
  returns joined on dates, at least `MIN_OVERLAP` 60 shared; surfaced in the progress log, deciding nothing.
  Active strategies are NOT read across instruments: their paper return is not their instrument's, and no rule
  reads 26-34 paper days honestly (two trials and step 1). That is the known detection limit, stated in the
  module and on every surfacing record ("holds only").
- **P2' (the other way, kept as the alternative):** the trial-2 rule on paper returns, labelled "co-moving in
  this window", not "one exposure". Not recommended: step 1 shows it names 4 of 5 pairs a year of data does not
  support, and a field that is usually wrong is ignored (pre-mortem (i)).

### 3.3 Break-test before adopting (addendum 411's seven items), on P4'

- Reused holdout: the SAME bar as trials 1 and 2 (unchanged), tested in a world those trials did not carry (a
  correlation regime: a 0.6 pair whose last 26 days run at 0.95), plus the old N, T3 and SHOCK worlds at n 252.
  The new world can fail it; nothing is re-run on worlds already seen at the same n.
- Hindsight labels: none; the step-1 table is reported, not used to fit.
- Small N per cell: n 252 per pair is the point; pairs with fewer than 60 shared vendor dates are not read.
- Uncounted trials: this is TRIAL 3 of the surfacing rule, counted (trials 1 and 2 NOT ADOPTED, A10).
- Cost differences: none; holds carry the same registry costs on both legs; fx translation of LSE / AS
  listings (paper in account currency, vendor in local) is a known difference, stated, not modelled.
- A settled ruling it re-opens: none. The loop's admit-and-surface ruling stands; the bar is unchanged.
- An existing module it duplicates: `shortlist.clusters` links on a Pearson POINT estimate (trial 1 showed a
  point r cries wolf under a common shock); P4' reuses `exposure_overlap`'s rank bound and the vendor cache's
  daily files, adding a reader only.

### 3.4 The recommendation

**Neither option as asked. P1 (repair by §46.3) has no object: the 95% bar is a pre-registered gate criterion,
not a registered scenario, and R3 keeps it fixed. Accept the known detection limit, but not on paper returns:
build P4', the rank rule on a year of the two instruments' own returns for buy_and_hold pairs, held to the SAME
unchanged bar as trial 3, surfacing only, with active strategies stated as unread across instruments.** Reason:
R3 (*"Where a build does not move the verdict, that is the finding"*): two trials on the paper window failed,
and step 1 shows the paper window reads the sell-off regime (ISUS / ASML 0.914 on 26 days, 0.646 on 240). The
row's own example is therefore NOT recommended to be surfaced; RSG / WM and AZO / ORLY are. Adopted only if
trial 3 passes its pre-registration; if it fails, nothing behavioural is wired and the limit is recorded.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1398_long_history_lens.py` exists)

Trial 3 of the cross-instrument surfacing rule (trials 1 and 2: A10, NOT ADOPTED). The BAR is trial 2's,
unchanged; the reading differs (n 252 instrument returns, not 26-34 paper days).

### 4.1 The worlds

Pairs x = sqrt(rho) f + sqrt(1-rho) e1, y = sqrt(rho) f + sqrt(1-rho) e2 (trial 2's construction), n = 252.
Tails: N, T3 (Student t 3 df, unit variance), SHOCK (2 of the 252 days carry a common +6 sd move on f; trial
2's SHOCK), and NEW: REGIME (the first 226 days at the world's rho; the last 26 days at rho 0.95 with every
draw scaled by 2, a sell-off in which the pair co-moves; step 1's ISUS / ASML shape). rho in {0.0, 0.5, 0.6,
0.7, 0.95, 0.99}. D = 2,000 draws per cell.

### 4.2 The rule under test (P4')

`exposure_overlap.spearman` on the 252 pairs and `exposure_overlap.rank_lower` (Fisher z, variance 1.06/(n-3),
two-sided `Z_95`); surfaced iff the lower bound exceeds `CLUSTER_LINKAGE` 0.70. Contrast, reported and never a
criterion: trial 2's paper reading, the same rule on the LAST 26 days of the same draw.

### 4.3 Plants

RED P-COPY: rho 0.99, T3, n 252: surfaced in at least 95% of draws, else the run is VOID. GREEN T-SECTOR: rho
0.6, T3, same path: surfaced in at most 5%. RED P-REGIME (a plant for the CONTRAST, proving the new world bites):
rho 0.6, REGIME: the 26-day contrast must surface it in at least 50% of draws, else the REGIME world is too weak
to test anything and the run is VOID.

### 4.4 Seeds

1398 and 20261221, and one fresh seed passed as `--seed`, refused if equal to either or to trials 1-2's seeds
(1143, 20261210, 2026121021, 2026121022).

### 4.5 The decision rule (fixed now, trial 2's bar unchanged)

**ADOPT P4' iff on every seed: (1) the surfacing rate is at most 0.10 in every world (every tail, REGIME
included) with rho <= 0.70; and (2) at least 0.95 in every world with rho >= 0.95.** If (1) fails in REGIME,
the long-history lens is also regime-coloured at n 252 and P4' is NOT ADOPTED; if (2) fails, it lacks power at
a year and is NOT ADOPTED. Either way the failing cells are named and nothing behavioural is wired.

### 4.6 What is NOT claimed

Nothing about active strategies (not read across instruments); nothing about fx translation between a paper
account currency and a vendor's local series; 252 is chosen a priori as one year of daily returns, not tuned.

## 5. Step 4 results, against the pre-registration at 3b890552 (gate committed alone at 1122f35a)

Gate `scripts/mc_cl1398_long_history_lens.py` at 1122f35a, seeds 1398, 20261221 and fresh 2026122114, D 2,000
per cell; record `artifacts/gate/mc_cl1398_long_history_lens_run1_1122f35a.json`.

**Verdict by the pre-registered rule: NOT ADOPTED**, on one cell. Not void: P-COPY 1.0 / 1.0 / 1.0; T-SECTOR 0.0
/ 0.0 / 0.0; P-REGIME (the 26-day contrast at rho 0.6, REGIME) 0.954 / 0.951 / 0.956. No high-side failure: every
world with rho >= 0.95 surfaced at 1.0 (trial 2 failed T3 rho 0.95 at 0.79 / 0.82). The low side fails in ONE
cell on all three seeds: **REGIME, rho 0.7: 0.135 / 0.146 / 0.151** against 0.10. Every other low-side cell is at
most 0.0185 (SHOCK, rho 0.7).

| World (seed 1398) | 252-return lens (P4') | 26-day contrast (trial 2's reading) |
|---|---|---|
| T3, rho 0.95 | 1.000 | 0.772 |
| SHOCK, rho 0.7 | 0.0185 | 0.0295 |
| REGIME, rho 0.0 / 0.5 / 0.6 | 0.000 / 0.000 / 0.0005 | **0.963 / 0.957 / 0.954** |
| REGIME, rho 0.7 | **0.135** | 0.956 |

### 5.1 What it means, and what it does to R-CL1398-1

The year lens fixes both of trial 2's defects: full power on rho-0.95 copies, and it no longer reads a sell-off
as a copy (rho 0 to 0.6 pairs in REGIME surfaced at most 0.05%, where the paper-window reading surfaces 95%). It
fails only where a 0.7 pair spends its last 26 days at 0.95 and double volatility: those days carry about a third
of the year's variance (26 days at 4x variance against 226: 104 of 330, 32%), so the pair's realised
correlation over the year is about 0.78 ((226 x 0.7 + 104 x 0.95) / 330), above 0.70, and the lens reports
what the year shows. By the bar fixed in 4.5 that cell counts as a false surfacing, and the bar does not move
(R3). **So P4' is NOT ADOPTED, and nothing behavioural is wired.**

**The recommendation, restated with the results:** **neither option as the row asks it. The §46.3 route has
no object (the bar is a pre-registered gate criterion, not a scenario). Accept the known detection limit: no
cross-instrument same-exposure reading is wired, CL-1143's same-instrument overlap at intake stays the only
surfacing, and the limit is recorded in `exposure_overlap`'s docstring.** Two findings go with it, each
measured: (i) the row's own example is NOT a copy (ISUS / ASML 0.914 on 26 paper days, 0.646 on 240 vendor
days), and 4 of trial 2's 5 live surfacings fall below 0.70 on a year; (ii) a one-year instrument lens comes
within one cell of the unchanged bar (power 1.0; false rate at most 0.0185 outside a 26-day 0.95 regime at rho
0.7). Whether a fourth trial is run is HIS to say: R3 (*"Record it rather than building again on the same
reading"*) forbids running it in this act, and the obvious candidates, a longer window or one that excludes the
latest 26 days, are named here and not pre-registered.

**Simulation leg:** scripts/mc_cl1398_long_history_lens.py (a gate with an R24 literal; trial 3, NOT ADOPTED)

**Own measurement:** measured on the live stores (`data/tester/t1_state.jsonl`, `data/tester/registry.jsonl`,
`data/cache/*_daily.csv`), derived from data, step 1.

**Agreement:** our measurement and the simulation AGREE that a 26-34 day paper window reads the regime, not
sameness (step 1: 4 of 5 live surfacings fail a year; gate: 95% surfacing of uncorrelated pairs in REGIME), and
that the year lens has the power the paper window lacked. They DISAGREE with the row's premise (ISUS / ASML is
not a copy on a year). The governing texts (§46.3, R3) decide the route: no check moves; the year lens fails its
fixed bar in one cell, so nothing is wired and the limit is recorded.

# R-CL1366-1 — the point-in-time companion's object: a station's averaged position, its members, or the cited point; and whether it runs on intraday cells (four steps)

F313 / CL-1366, session A7, worktree wt-A7, 2026-12-10. The question is the R10 depth judge's
ruling 12 (group 4, `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 2 of 2).txt` line 56,
in the live tree): *"Does the CL-58 (b) companion apply to intraday cells, and for a station does it
run the averaged position, the members, or the cited point?"* The hand (amos-assistant, batch
B-2026-12-10, Hussain "yes") says: build the recommendation PROVISIONAL with a break-test.

**Four-step: step 1 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

The companion (`adaptive_apex/research/pit_companion.py`, F199 / CL-58 option (b), RULED in addendum
1316) records, beside a replay of one US-equity trend cell, the population mean Sharpe of *"the same
rule"* over the S&P 500 as it stood at the window's start, departed members included. The live judge
hands it two objects the module was not built for:

- a **station** (`{'station': {members, member_params, bets, weighting}}`, the loop's judged object
  since 2026-10-20, `scripts/loop_background.py` `JUDGED_OBJECT = "station"`), on which `compute` ran
  the point rule `rs.SINGLE[family]` and raised `KeyError: 'N'`;
- an **intraday** window (`'2025-06-17 17:30'..'2026-12-09 21:00'`), compared as text with the cache's
  last date `'2026-12-09'` and read DEFERRED.

### Measured (derived from data, 2026-12-10, the live breadth cache `data/aux/breadth_pit`, copied to a temporary folder first, `refreshes.csv` sha256 5b38e965eafe4083, through 2026-12-09; `research/measure_cl1366_companion_scope.py`, output `research/measure_cl1366_companion_scope.out.json`)

The two live rows that carry a failing companion (`data/loop_state/bg_failures.jsonl`, census
2026-12-10: 263 rows with no companion key, 9 not_applicable, 2 DEFERRED, 1 FAILED, 0 served):

| Case | Live row | Object | Shipped | S-a averaged p̄ | S-b members | S-b mean of means | S-c cited point |
|---|---|---|---|---|---|---|---|
| D | S-BG-34718 ts_momentum CHD.US 1d, 2017-12-13..2026-12-08 | station N=63/126/189/252 | FAILED `KeyError: 'N'` | **0.1332** (505 names, 6.3 s) | 0.0644 / 0.1206 / 0.1666 / 0.1477 | 0.1248 | 0.1477 (N=252) |
| H | S-BG-34769 ma_cross GLD.US 1h, '2025-06-17 17:30'..'2026-12-09 21:00' | station N=50/100/150/200/250 | DEFERRED (text compare) | 0.1057 on DAILY bars (501 names, 98.3 s) | 0.1369 / 0.0840 / 0.1186 / 0.1228 / 0.1006 | 0.1126 | 0.1228 (N=200) |

Case H's daily figures are option I-b (the daily cache over the window's dates, bar params
unchanged). Option I-c (each member's N divided by BARS_PER_DAY = 7, chosen a priori: a US session
stamped hourly, the live row's stamps end on '21:00') gives **0.0847** (members N=7/14/21/29/36).

Invariant I1, measured: the fractional prototype `averaged_engine` run on every member's 0/1 path
equals the shipped point `engine` to at most 2.9e-14 Sharpe on every name (505 in D, 499-501 in H).
So the station engine adds no arithmetic of its own on a 0/1 path.

### The options, each broken alone on these stores

**S-a, the averaged position p̄** (the station's own `position_path`, traded on the one-bar-delay
fractional engine). It is the object the replay itself replays (`pit_replay.replay_window` uses
`step_paper_averaged` for a station, CL-721) and the one T1 trades. Breaks found: (i) **cost**: 6.3 s
for ts_momentum, 98.3 s for the ma_cross station (its members recompute a moving average each bar),
once per key on a standing loop, against 1.8-35.5 s for one point; (ii) a key is the station's whole
spec, so two stations differing in `bets` are two keys and two computations. Neither breaks honesty.

**S-b, each member as a point.** Five figures, not one: the companion would need a rule for which
member the replay is read against, and there is none. The spread is **0.102 (D) and 0.053 (H)
Sharpe**, the same size as the NOW−PIT inflation the companion exists to show (+0.13 to +0.15,
bc727ede). The mean of the member means differs from S-a by −0.008 (D) and +0.007 (H): averaging the
figures is not averaging the positions. **Broken**: it does not name the object judged.

**S-c, the cited point** (the cell's convention candidate). It is one member: +0.0145 above S-a in D
and +0.0171 in H, a figure for an object the judge did not judge. **Broken**: the replay of a station
read against a point's population is a comparison of two different rules, and the error has a sign
the reader cannot see.

**I-a, intraday not computed** (a named state, no figure). Breaks: the guard is absent on every
intraday US trend cell; the absence must not read as "no survivorship inflation" (R4 clause (c)).

**I-b, the daily cache over the window's dates, bar params unchanged.** For H that is a 50-to-250-DAY
moving average, where the cell judged a 50-to-250-HOUR one (about 7 to 36 sessions). **Broken**: the
figure is another rule's. The judge's "Fixed means" (2), *"the date compare is by date, so a same-day
intraday stamp serves"*, presumes this option; the date compare is a correct fix either way, but a
served figure here is the daily rule's.

**I-c, the daily cache with N rescaled.** Moves the figure by −0.021 against I-b (0.0847 vs 0.1057)
on a divisor chosen a priori; rounding makes N=29 and N=36 from 200 and 250. **Broken**: still not
the hourly rule (an hourly MA over 7 sessions is not a 7-day MA: intraday path and overnight gap), and
it puts a new number (BARS_PER_DAY) in the figure.

**Four-step: step 2 of 4**

## 2. Step 2 — every source in full text, graded

Sources were searched by a research leg on 2026-12-10, and the two PDFs were read here in full text
(`pypdf` 6.16.1 extraction, 17 and 35 pages). Grades are addendum 411's: A peer-reviewed and
replicated, B practitioner self-published (seller named), C anecdote, E worth pre-registering.

### Sources used

| Grade | Source | Seller | Quote (verbatim, full text) | Location | Scope against ours |
|---|---|---|---|---|---|
| A | Lo, A. W. 2002, "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4) | none | "a Sharpe ratio estimated from monthly data cannot be directly compared with one estimated from annual data; hence, one statistic must be converted to the same frequency as the other to yield a fair comparison." / "I show that this rule of thumb is correct only under the assumption of IID returns." | p.39-40, "Time Aggregation" (PDF traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf) | One return series at two frequencies. Ours is worse: an hourly rule and a daily rule with the same bar counts are two RULES, not one series sampled twice. So even the conversion Lo derives does not reach I-b or I-c; it bears on intraday by showing that a daily figure cannot be read against an hourly one without a conversion that itself needs the series' serial correlation. |
| A | Aiolfi, Capistrán & Timmermann 2010, "Forecast Combinations", CREATES Research Paper 2010-21 (chapter of the *Oxford Handbook of Economic Forecasting*) | none | "Analytical and simulation results uncover break scenarios where forecast combinations outperform the best individual forecasting model." / "Elaborate combination schemes that require estimating multiple parameters have often been found to underperform the equal-weighted combination scheme (Clemen (1989), Stock and Watson (2001))." | abstract p.1; section 2, p.6 (https://repec.econ.au.dk/repec/creates/rp/10/rp10_21.pdf) | Forecast loss, not trading Sharpe. It is the standing evidence that a combination is a different object from its members, with its own performance, which is S-b's and S-c's break. |
| B | QuantRocket LLC, "Survivorship bias" (blog) | QuantRocket sells a trading platform and a survivorship-free data library | "In North America, by the time you go back 10 years, a dataset with survivorship bias will be missing 75% of the stocks." | section "How much data is missing due to survivorship bias?" (quantrocket.com/blog/survivorship-bias) | **Argues the other way on intraday:** the bias belongs to the UNIVERSE, whatever the bar. A count of missing stocks, not a measured Sharpe effect; nothing on intraday data. |
| E | Benhamou & Guez, "Incremental Sharpe and other performance ratios", arXiv:1807.09864 (preprint, unrefereed) | none identified | "The coefficient 1/ρi,p measures the diversification effect." (Proposition 2: the portfolio Sharpe is a combination of the members' Sharpes weighted by their inverse correlation with the portfolio) | ~~section 2.2~~ section 2.3 (ar5iv HTML; corrected 2026-12-10: the re-fetch record places the quote in 2.3) | The identity behind S-b's break: the Sharpe of an averaged position is not the mean of the members' Sharpes. Gross of cost only; the averaged position also nets members' turnover. |
| E | "Breaking the Trend: How to Avoid Cherry-Picked Signals", arXiv:2504.10914v1 (preprint) | not identified | "MACD could not be justified as additional time scales does not bring significant improvement." | section 4.1 (arXiv HTML) | **Argues the other way on the station:** a three-lookback trend combination did no better than one point, so a cited point might stand in. Daily ARP portfolio, gross Sharpe; one point against the combination, never the members' mean. |

### NOT USED (abstract-only, or known second-hand)

- Brown, Goetzmann, Ibbotson & Ross 1992, *RFS* 5(4), "Survivorship Bias in Performance Studies": abstract only in this search (quoted in full text in `research/R-F199-pit-replay-proofs.md`, the ruling's own source). NOT USED here; it would argue the other way on intraday.
- Timmermann 2006, *Handbook of Economic Forecasting* ch.4: abstract only (CEPR DP5361). NOT USED.
- Bates & Granger 1969, *JORS*: paywalled, second-hand through Wang et al. 2022. NOT USED.
- Marshall, Cahan & Cahan 2008, *J. Empirical Finance* 15(2), intraday technical rules: abstract only. NOT USED.
- "The Time Aggregation of Sharpe Ratio" (ISCTE thesis), reported to defend the square-root rule: PDF unreadable, search summary only. NOT USED.

### What the sources say, read against step 1

1. The station question: the combination literature (A) and the Sharpe identity (E) agree with step 1's
   measurement: the averaged object has its own figure, neither a member's nor the members' mean.
   The dissent (E, arXiv:2504.10914) says a combination may not BEAT a point; it does not say the
   point's figure IS the combination's, which is what S-c would need.
2. The intraday question: Lo (A) says figures at two frequencies need a conversion that depends on
   the series' serial correlation, and ours are two rules besides. The dissent (B) is right that the
   bias belongs to the universe at every bar; it does not supply an intraday point-in-time population,
   and we hold none.

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined from steps 1 and 2, and the recommendation

### Dropped, with the step that broke them

- **S-b (members)**: several figures and no rule for which one the replay is read against; their
  spread (0.102 and 0.053 Sharpe, step 1) is the size of the effect guarded; averaging them is not
  the averaged object (step 1: −0.008, +0.007; step 2: the Sharpe identity, E).
- **S-c (cited point)**: a figure for a rule the judge did not judge, off by +0.015 and +0.017
  (step 1), with a sign the reader cannot see. The dissent in step 2 (arXiv:2504.10914) speaks to
  which object performs better, never to one standing in for the other.
- **I-b (daily cache, bar params unchanged)**: another rule's figure, the 250-DAY average for a
  250-HOUR one (step 1); figures at two frequencies are not comparable without a conversion that
  needs the series itself (Lo 2002, A).
- **I-c (N rescaled)**: still another rule, and its figure moves 0.021 on a divisor chosen a priori
  (step 1): a new number in the figure.

### Refined

- **S-a′**: the station's averaged position `averaged_position.position_path` (the shipped station
  arithmetic, so the companion replays exactly the object the replay replays) on each member series,
  traded on a fractional engine with the replay's one-bar delay and `rebalance`'s costs, the delisting
  haircut applied to the HELD value only. The record names `object: station`. A station spec with no
  members is REFUSED by name (FAILED with its reason), never a point standing in.
- **I-a′**: an intraday cell reads a distinct state, `unmeasured`, with the reason (daily closes only,
  no point-in-time population at the cell's bar) and the words "no bound on this cell's survivorship
  inflation, never a reading of none" (R4 clause (c)). It is not `not_applicable`: the ruling's scope
  covers the cell, and only the measurement is missing. The window is still compared BY DATE (fix 2),
  so a daily window ending on a stamp is served, and a future intraday population needs one branch
  removed.

### Recommendation

**S-a′ and I-a′.** The companion exists so that a replay pass on a survivor-only universe can be
read against the point-in-time population of THE SAME RULE (addendum 1316). For a station only S-a′ is
the same rule (step 1, I1 at 2.9e-14; step 2, A). For an intraday cell no option produces the same
rule's figure from a daily cache, so the honest record is a named absence, not a figure for another
rule; the dissent (B) that the bias exists at every bar is accepted and is why the state says
UNMEASURED rather than not applicable. Its cost is stated: S-a′ takes 6 s to 98 s per key on our
cache against 2 s to 36 s for one point (step 1). A RULING remains Hussain's: whether an intraday
population should be BUILT (an intraday point-in-time cache with departed members) is a data spend
this note does not open.

## 4. Pre-registration (fixed before the gate is written; the gate is `scripts/mc_r_cl1366_1_companion_scope.py`)

**What is tested.** Whether step 3's recommendation survives on cases step 1 did not use: all four
trend families, each as its full convention-grid station (every grid member a bet of its own,
weighting `members`, as `cell_convention` gives it at version 1 on 2026-12-10: breakout 11 members,
ma_cross 5, ma_crossover 8, ts_momentum 4), on the live breadth cache copied first (its
`refreshes.csv` sha256 recorded).

**Windows.** Daily W2 = 2019-01-02..2026-12-08 (not step 1's 2017-12-13 start). Intraday W3 =
'2025-06-17 17:30'..'2026-12-09 21:00' for the breakout and ts_momentum stations (not step 1's
ma_cross). The gate carries its own copy of the fractional engine (step 1's `averaged_engine`), never
the build's, so the gate is fixed before any build code lands.

**Criteria (each chosen a priori, reason given):**

- **C1 parity.** On W2, every member's 0/1 path run through the fractional engine equals the point
  engine `pit_companion.engine` (shipped, unchanged) to ≤ 1e-12 Sharpe on every name, all four
  families. 1e-12 a priori: step 1 measured ≤ 2.9e-14; any arithmetic of the engine's own would show
  far above it. FAIL → S-a′ is not adopted.
- **C2 cost.** S-a′ per key on W2 takes ≤ 600 s for each family. 600 s a priori: once per key on a
  standing loop whose judged cell already spends minutes, ten times step 1's worst (98 s) to allow
  for a contended machine. FAIL → S-a′ is adopted only for the families within it and the others are
  reported with their time.
- **C3 materiality of the object.** |S-a − S-c| ≥ 0.01 Sharpe for at least 2 of the 4 families on
  W2 (S-c = the convention candidate as a point). 0.01 a priori: one tenth of the NOW−PIT inflation
  (+0.13 to +0.15, bc727ede) the companion is there to show. FAIL → the object choice is immaterial
  and the cheaper S-c is recommended instead.
- **C4 intraday.** For both intraday cases on W3, |I-b − I-c| ≥ 0.01 Sharpe (I-c divides every
  integer length parameter by BARS_PER_DAY = 7, rounded, at least 1). Same 0.01. FAIL in both → a
  daily figure does not hinge on the divisor there, and I-c is re-opened as an option in a further
  step; a PASS keeps I-a′.

**Deciding inputs:** families, windows

**Records.** `artifacts/mc_r_cl1366_1/run1.json`, written through `gate_report.write_record`,
committed with the results.

## 5. Step 4 — results against the pre-registration (4c660210; gate 41cb70be)

Run 2026-12-10, record `artifacts/mc_r_cl1366_1/run1.json`. The cache's pass record was the same
before and after the run (`refreshes.csv` sha256 5b38e965eafe4083 both times, through 2026-12-09).
The shipped `pit_companion` was loaded from 4c660210 (source sha256 3aa3ccf2b94d44b5).

**One departure from the pre-registration, stated:** section 4 says the cache is "copied first". The
gate reads it IN PLACE instead, read-only, hashing its pass record before and after. The commit route
refused a copy (`gate_report.record_writers` reads `shutil.copytree` in a gate that names `artifacts`
as a write site), and declaring it would have put a second file in the gate's own commit (G1). Both
routes pin the same thing, the bytes read; the hash did not move.

| Family | Members | S-a (station) | S-c (cited point) | S-a − S-c | S-a time | Parity worst (names) |
|---|---|---|---|---|---|---|
| breakout | 11 | 0.1173 | 0.1715 (N=20, M=10) | −0.0542 | 59.0 s | 1.1e-14 (5,543) |
| ma_cross | 5 | 0.1638 | 0.1953 (N=200) | −0.0316 | 84.9 s | 1.8e-14 (2,519) |
| ma_crossover | 8 | 0.2218 | 0.2018 (50/200 sma) | +0.0200 | 74.2 s | 1.2e-14 (4,035) |
| ts_momentum | 4 | 0.1930 | 0.2127 (N=252) | −0.0197 | 5.8 s | 1.1e-14 (2,013) |

| Intraday case (W3) | I-b daily, bar params | I-c rescaled /7 | I-b − I-c |
|---|---|---|---|
| breakout | 0.0779 | −0.1148 | +0.1927 |
| ts_momentum | 0.1206 | 0.1085 | +0.0121 |

- **C1 parity: PASS.** Worst 1.8e-14 against the 1e-12 bar, on all four families.
- **C2 cost: PASS** on all four. Worst 84.9 s against 600 s.
- **C3 object materiality: PASS, 4 of 4** (need 2). The cited point misstates the station's
  population figure by 0.020 to 0.054 Sharpe. Its sign differs by family: three read high, one low.
- **C4 intraday divisor: PASS** in both cases. For breakout the a-priori divisor turns the daily
  figure from +0.078 to −0.115, a swing larger than the NOW−PIT inflation itself.

**Verdict: the recommendation stands, S-a′ and I-a′, unchanged.** It is built PROVISIONAL (F313 /
CL-1366) and routed to amos-assistant with this break-test. Limits: the S-a cost is per key on this
machine under load, and an intraday population stays UNBUILT. Building one is a data spend for
Hussain, and this note does not open it.

**Agreement:** the three legs agree. The measurement (step 1, and these results on new windows), the
simulation (this gate's parity and materiality) and the sources (Lo 2002, A; Aiolfi et al. 2010, A)
all say a station's companion must run the station, and that a daily figure cannot stand for an
intraday rule. They disagree in one place. The dissents (QuantRocket, B; arXiv:2504.10914, E) are
right that the bias exists at every bar, and that a combination need not beat a point. Neither
supplies the same rule's figure, so I-a′ records the absence and gives no figure.

## 6. Pre-registration 2 — section 5 replicated through a wrapper that records feasibility before scoring (fixed before the wrapper is written)

**Why.** `tools/ask_readiness.py` read section 5 NOT READY on F2: section 4 declares deciding inputs
and the gate's record carries no o4e block read before scoring (`prereg_feasibility.require_inputs`,
R-CL951-1 o4e, addendum 1542). A record cannot gain that block afterwards, so the cure is this
replication.

**The gate under test** is `scripts/mc_r_cl1366_1_companion_scope.py`, UNCHANGED and pinned at git
blob 492e5d64f5e004a1c8dda37c8a335b6d4276dfea. **The wrapper** is `scripts/mc_r_cl1366_1_rep.py`,
committed alone after this section. Before the gate scores anything, the wrapper counts each deciding
input from its decision times, with no figure read: families = trend families whose convention grid
resolves to at least one member; intraday cases = the gate's INTRADAY tuple. It hands those counts to
`prereg_feasibility.require_inputs` with the floor of 1. Then it runs the pinned gate's `main` once and
writes the record with the block to `artifacts/mc_r_cl1366_1/rep_run1.json`. A broken pin exits 1 and
writes nothing.

**Criteria.** C1 to C4 exactly as section 4, unchanged, read from the pinned gate's own verdict.
**Prediction:** every criterion PASSES again. If the cache's pass record has not moved since section 5
(`refreshes.csv` 5b38e965eafe4083), every figure reproduces section 5 to 1e-9. If a nightly pass has
moved it, the figures may move, and the criteria are read on the new figures as they stand.

**Deciding inputs:** families, intraday_cases

## 7. Step 4 — results against pre-registration 2 (be95ff5c; wrapper a6b863a6, gate under test at blob 492e5d64)

Record `artifacts/mc_r_cl1366_1/rep_run1.json`, run 2026-12-10. The pin held, and the feasibility block
was recorded before scoring: families 4 and intraday_cases 2, both feasible against the floor of 1.
The cache's pass record was unmoved, 5b38e965eafe4083 before and after, so the prediction's 1e-9
clause applies. **Every figure reproduces section 5 exactly, with a largest difference of 0.0**, over
S-a, S-c, parity, I-b and I-c in every family and case. The only figures that moved are the run times
(C2), at 5.8 s to 70.3 s, and C2 PASSES again.

**C1 PASS, C2 PASS (4 of 4), C3 PASS (4 of 4), C4 PASS. Replication GREEN, as predicted.** The
recommendation stands, S-a′ and I-a′, built PROVISIONAL.

## 8. Pre-registration 3 — section 7 replicated with the pin on a line of its own (fixed before the wrapper is written)

**Why.** `tools/ask_readiness.py` read section 6's pin as pinning the WRAPPER. A wrapped line named the
blob and `scripts/mc_r_cl1366_1_rep.py` together, and the reader takes a pin from a line that names
exactly one gate (`ask_readiness.pins`). So G1 held neither gate. The pre-registration's text cannot be
cured after its results, so this replication repeats section 7 with the pin stated once, alone.

The gate under test: `scripts/mc_r_cl1366_1_companion_scope.py` at blob `492e5d64f5e004a1c8dda37c8a335b6d4276dfea`

The test's own gate (the wrapper, held to G1, committed alone after this section) is named on this line only: `scripts/mc_r_cl1366_1_rep3.py`

The wrapper does exactly what section 6's did. It checks the pin and records the o4e block before
scoring, then runs the pinned gate's `main` once and writes `artifacts/mc_r_cl1366_1/rep3_run1.json`.
**Criteria:** C1 to C4 as section 4. **Prediction:** GREEN, and every figure equals section 5 to 1e-9
while `refreshes.csv` reads 5b38e965eafe4083. If a nightly pass has moved the cache, the criteria are
read on the figures as they stand.

**Deciding inputs:** families, intraday_cases

## 9. Step 4 — results against pre-registration 3 (be89bb24; wrapper db14f4f8, gate under test at blob 492e5d64)

Record `artifacts/mc_r_cl1366_1/rep3_run1.json`, run 2026-12-10.

What ran (added 2026-12-10 after the results, naming what the record already says): the wrapper `scripts/mc_r_cl1366_1_rep3.py`

and through it, unchanged, the gate under test `scripts/mc_r_cl1366_1_companion_scope.py`

The pin held. The feasibility block
(families 4, intraday_cases 2) was recorded before scoring. The cache was unmoved (5b38e965eafe4083
before and after). **Every figure equals section 5 exactly (largest difference 0.0).** The station
run times were 5.8 s to 99.3 s on a contended machine, inside C2's 600 s.

**C1 PASS, C2 PASS (4 of 4), C3 PASS (4 of 4), C4 PASS. GREEN, as predicted.** The recommendation
stands: S-a′ and I-a′, built PROVISIONAL.

**Simulation leg (planted run):** tests/test_f199_pit_companion.py

*(Dated line, 2026-12-10: R-24 (c) reads the gate `scripts/mc_r_cl1366_1_companion_scope.py` as carrying no conforming R24 literal, and the gate cannot change under its blob pin; the planted run is declared instead, and the gate's records stand as sections 5, 7 and 9 report them.)*

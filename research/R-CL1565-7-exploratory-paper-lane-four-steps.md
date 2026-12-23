# R-CL1565-7 — an exploratory paper lane: which candidates enter, what bar replaces the luck correction, what capital, what label, and how anything ever crosses to the live gates (F04 / CL-1565, ledger addendum 1958 part 2; session A11, 2026-12-23)

**Four-step: step 1 of 4**

The question. Hussain, 2026-12-23 (ledger addendum 1958), verbatim: *"we are at a
stage where we have now built a powerful machine and need to find the right
balance between being too strict and lenient. we have been strict throughout im
happy to over look the luck problem because worst coms worst a strategy wouldt
perform well on paper its not costing me real money still but atleast we're
trying different things"*. The addendum carries it as a direction whose exact
terms are NOT read from those words alone: *"which candidates enter, what bar
replaces the luck correction there, the lane's paper capital (none, or notional),
how its results are labelled so that no lane result is ever read as edge, and how
a lane strategy would ever cross to the ruled live gates, which stay unchanged.
Until he rules that formulation, candidates reach paper by the existing gates."*
This note formulates it and puts it to him. Nothing is built before his ruling.

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live stores, 2026-12-23, read-only. Derived from data:
`data/loop_state/bg_failures.jsonl` (7,163 rows; 6,993 carry a KC4 p),
`bg_passes.jsonl` (57), `bg_pending.jsonl` (2), `data/tester/registry.jsonl` (49),
`data/tester/t1_state.jsonl` (49 distinct strategies). Script
`research/data/R-CL1565-lane/measure_step1.py`, output
`research/data/R-CL1565-lane/step1_counts_2026-12-23.json`. The route to paper
was read in code (2026-12-23 at 176cdb49a): creation gate, cell gate, screen,
spawn, holdout discipline, `judge_survivor` (G1 doors, then `judge()`, then KC4's
SPA over the cell's grid, `final = state == "PASSED" and kc4`, cross-rule KC4 may
only lower it), then the week's BHY (`research/batch_control.py`), then T1 intake
(`testing/intake.py` `verify` + `admit`, `scripts/loop_tester.py` `intake_sweep`).

**What the store says the "luck problem" is, before any option.**
- Of 6,993 judged rows, **22 pass every G1 door**; **18 of those fail KC4**. So
  removing the multiple-testing corrections alone (KC4's SPA, cross-rule KC4,
  BHY) adds about **18 candidates over the four months** the store covers
  (judged rows by month: Aug 380, Sep 4,521, Oct 672, Nov 1,216, Dec 146).
- **The binding bar is a G1 door, not the luck correction.** 2,088 rows have
  KC4 p ≤ 0.10; the doors they fail: sample_sufficiency 1,878, kc3_fragility
  1,705, kc1_risk_gate 1,403, kc2_return_floor 1,282, cost_speed_limit 524,
  parameter_plateau 123. **170 fail exactly one door, and it is
  sample_sufficiency** (23 only kc3, 9 only cost).
- sample_sufficiency is MinTRL at 95%, which the code says *"is identically
  p <= 0.05 at the door's 95%"* (`research/batch_control.py:106`): a
  SINGLE-test significance bar, not a multiple-testing correction. Among rows
  with p ≤ 0.10 that carry its values, observations / threshold has median
  **0.25** (quartiles 0.06, 0.25, 0.58; n 902): most would need about four times
  their data.
- **No paper result today carries an "edge" field** (`research/forward_judge.py`:
  T-R11 *"does NOT re-verify edge"*). T1 paper capital is normalised, not money
  (`testing/t1_paper.py:454` equity starts at 1.0; `scripts/t1_paper_run.py:609`
  `capacity_signal="paper size: none"`).
- **The T2 promotion gate's checks are execution checks, not edge checks**
  (`testing/promotion_judge.py` `t2_promotion_gate`: parity streak, shortfall
  containment, pooled shortfall CI, live route, measured delay, horizon, measured
  spread, first-tradable re-check). The pilot (`data/tester/t2_envelope_v1.json`,
  GBP 25) needs Sharia authority (`t2_live_gate.require_authority`) but no edge
  bound; G6-2's bound applies only above the pilot (`require_g62_for_scale`).
- **Two precedents exist.** CL-520's T1 re-entry (`testing/reentry.py`): a FAILED
  row enters paper through its OWN admission record, its registry status is
  `"reentered (verdict of record FAILED, CL-520)"`, *"never 'passed'"*, so
  *"every reader that asks 'did this pass creation?' still hears no"* — scoped by
  ruling to delay-bound failures only. And `research/sesoi.py`'s EXPLORATORY /
  CONFIRMATORY label, which *"gates nothing … nothing here reads the label"*,
  with a recorded, unresolved owner contradiction: §18 says an exploratory result
  *"cannot promote an edge through section 19"*, and every single-instrument
  strategy is exploratory at the SESOI.

**Q1, which candidates enter.**

- **E0, no lane (today).** BREAKS: nothing new is tried on paper; the direction
  is not met. Measured cost of strictness: 2,088 rows with p ≤ 0.10 never reach
  paper, though 1,878 of them stop at a single-test door, not at the luck
  correction.
- **E1, drop the multiple-testing corrections only** (KC4 SPA, cross-rule KC4,
  BHY); every G1 door, including MinTRL, still applies. BREAKS: (a) it admits
  about 18 rows in four months — the direction's "trying different things" is
  barely moved, because the correction was not the binding bar; (b) it reads the
  words literally and misses their purpose.
- **E2, E1 plus a liberal single-test bar** in place of MinTRL's 95% (for
  example KC4 p ≤ 0.10 with every other G1 door kept). BREAKS: (a) **a new number
  in a decision path** (step 6): the level is Hussain's; (b) on the store it
  admits up to about 170 rows (the p ≤ 0.10 rows whose only failed door is
  sample_sufficiency) — eight times E1 and about 3.5 times today's 49-strategy
  paper book; (c) kc3_fragility and kc1 stay, so it is not "everything".
- **E3, every judged row with completed round trips.** BREAKS: (a) thousands of
  strategies (6,993 judged rows), against a 49-strategy paper book whose state is
  already 6.6 MB — compute on an overloaded machine, the cost he was told of;
  (b) a lane that admits everything carries no information about which ideas are
  worth paper time; (c) the trial count of whatever crosses later becomes the
  whole book.
- **E4, E2 restricted to NEW technique families** (the mined rules and RL agents
  of addendum 1958 part 1, and any family the creation loop does not yet run).
  BREAKS: (a) "different things" may also mean existing families on new
  instruments, which E4 excludes; (b) it needs a per-family entry flag the
  creation loop does not carry today (`family_scope.py` holds per-theme family
  sets, not lane membership).

**Q2, what bar replaces the luck correction in the lane.**

- **B0, no bar at all.** BREAKS: identical to E3's breaks.
- **B1, uncorrected one-sided t ≥ 1.645 on the candidate's own development
  record** (the reading simulations 6 and 7 report as `EXPLORATORY — NOT EDGE`).
  BREAKS: a new number (step 6); and on a search of 2,170 rules about 5% of noise
  rules clear it by construction.
- **B2, KC4 p ≤ a liberal level** (0.10 or 0.20) — the judge's own statistic,
  loosened. BREAKS: a new number; but it keeps the SEARCH in the statistic (the
  grid stays in the pool), so it is looser without forgetting what was tried.
- **B3, a capacity cap**: at most N lane strategies at once, ranked by the
  judge's own g2 score (which *"gated nothing"*, `research/judge.py:669`).
  BREAKS: a new number (N); ranking by g2 makes g2 gate something for the first
  time — a change to a ruled role (addendum 621), so it needs his word.

**Q3, the lane's paper capital.**

- **C1, none: normalised equity, exactly as T1 today** (`paper size: none`).
  BREAKS: nothing new found; lane and T1 results are both unitless, so the
  label (Q4) is the only thing that separates them.
- **C2, a notional GBP figure.** BREAKS: a new number with no consumer (nothing
  sizes at T1; `evidence_sizing` feeds only T2's budget and G6-2), so it would be
  a figure read as meaning something it does not.

**Q4, how lane results are labelled so no lane result is read as edge.**

- **L1, reuse CL-520's pattern**: an own admission record, a registry status
  that is never "passed" (for example `"exploratory lane (verdict of record
  FAILED)"`), the verdict of record untouched. BREAKS: every reader that counts
  T1 strategies, telemetry or forward stage events must be checked to honour the
  status; CL-520 did this for the readers of its time, and readers added since
  must be re-read (the census is step 4's to run).
- **L2, write lane rows into the passes ledger with a flag.** BREAKS: every
  reader that asks "did this pass creation?" hears yes unless it is changed;
  BHY's m, the creation score, the cross-rule pool and the forward judge all
  read that ledger. This is the defect L1 exists to avoid.
- **L3, wire `sesoi.py`'s EXPLORATORY label.** BREAKS: the label is per-strategy
  power, a different quantity, and wiring §18's "cannot promote" clause is the
  recorded architecture question (§51's route); using it here would resolve that
  contradiction by the back door.

**Q5, how a lane strategy would ever cross to the live gates.**

- **X1, never: the lane is information only.** BREAKS: a lane strategy that
  truly has edge can never be traded; the lane then only re-ranks ideas.
- **X2, cross only by passing the UNCHANGED creation gates again on data dated
  after its lane entry** (its forward paper record as a fresh sample), with the
  luck correction counting every lane strategy forwarded. BREAKS: (a) slow —
  MinTRL already needs about four times the data at the median (above), so a
  crossing takes years at plausible Sharpe; (b) a re-judgement route is new code
  in a decision path (the judge's inputs change from a development span to a
  forward record), so it is his to rule and §43's to check.
- **X3, cross through T2's existing gates on the forward record alone.**
  BREAKS, load-bearing: T2's gates check execution, not edge; the GBP 25 pilot
  needs Sharia authority but no edge bound. A lane strategy would reach live money
  without ever passing a luck control — exactly what the addendum says must not
  change. **X3 is ruled out by the addendum's own terms.**

Steps 2 to 4 follow in their own commits. **Step 3 comes in its own commit,
before the step-4 pre-registration.**

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833);
quotes are the leg's, checked against the PDF text it fetched, page as given. The
R1/V1 refetch runs before this note is presented. Store checked first:
`research/R-CL1269-split-reliability-and-holdout-design.md` already uses Bailey &
López de Prado's eq. 13 for holdout sizing, and `research/R-CL774-gate/mintrl_window.json`
exists; no store held Skol, Harvey & Liu's out-of-sample remarks, or McLean & Pontiff.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A (peer-reviewed; replication not checked in this run) | Skol, Scott, Abecasis & Boehnke 2006, "Joint analysis is more efficient than replication-based analysis for two-stage genome-wide association studies", Nature Genetics 38:209, doi 10.1038/ng1706 (author PDF with corrigendum, https://csg.sph.umich.edu/abecasis/publications/pdf/Nat.Genet.vol.38-pp.209.pdf) | Stage 2 tests the forwarded markers at "the Bonferroni-corrected significance level of α_genome/(π_markers × M)" (p.2); joint analysis's threshold, conditional on stage-1 selection, is "approximately α_genome/M" (p.2, eq. 2); power "increased from 26% for replication-based analysis to 74% for joint analysis" (p.2); "Replication-based analysis is preferable only when genetic effects are much larger in the stage 2 than in the stage 1 sample" (p.2). GWAS, 300,000 independent markers, i.i.d. samples, stage-1 threshold fixed in advance | Q2 and Q5: a LIBERAL stage-1 screen is honest if stage 2 is independent and corrects for what was forwarded (replication) or for what was searched (joint). The lane is stage 1; X2 is stage 2 |
| A (peer-reviewed; the second author's employer then was Tudor Investment Corp., an investment manager) | Bailey & López de Prado, "The Sharpe Ratio Efficient Frontier", Journal of Risk 15(2), 2012 (SSRN version, https://www.davidhbailey.com/dhbpapers/sharpe-frontier.pdf) | MinTRL, eq. 13 (p.11): daily i.i.d. normal returns at 95%, observed Sharpe 1.0 against 0 needs **2.71 years**, observed 0.5 needs **10.83 years** (Fig. 8, p.37); with skew −0.72 and kurtosis 5.78, 3.62 and 12.30 years (Fig. 11). A shorter record means "we do not have enough confidence that the observed SR̂ is above the designated threshold" (p.11). One strategy, no multiple-testing term | Q5: how slow stage 2 is. Our sample_sufficiency door IS this test (step 1) |
| A for the haircut method; **E** for the two-stage idea it floats | Harvey & Liu 2015, "Backtesting", Journal of Portfolio Management, Fall 2015, pp.12–28 (author PDF, https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF) | "first run the IS tests with a lenient cutoff (e.g., p-value = 0.2) and use the OOS tests to see which strategy survives… We leave the details of this approach to future research" (p.18); "This trial and error approach is not truly OOS" (p.17); a short OOS window "provides too little information to truly discriminate among the factors that are found significant in-sample" (p.18); "true out-of-sample tests… (not a holdout sample of historical data) is a cleaner way" (p.22). US equity factors | Q1, Q2: the lane's shape is named in the literature but untested (E). Re-screening after a forward failure breaks independence |
| A (97 predictors from 79 studies) — **ARGUES THE OTHER WAY** | McLean & Pontiff 2016, "Does Academic Research Destroy Stock Return Predictability?", Journal of Finance 71(1):5–32, doi 10.1111/jofi.12365 | "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication" (p.5); "The decay in portfolio returns is larger for predictor portfolios with higher in-sample returns and higher in-sample t-statistics" (p.7). US cross-sectional anomalies, CRSP to 2013, before costs | Against reading any lane result at face value: out-of-sample decay is the norm and is largest for the most impressive in-sample results (the winner's curse), so lane entrants' paper Sharpe should be expected below their development Sharpe |

**Derived, not stated in a source (R1: derived from Bailey & López de Prado eq. 13):**
a Bonferroni bar over k = 10 forwarded strategies multiplies MinTRL by about
(2.576 / 1.645)² ≈ 2.45, so about 27 years at an observed Sharpe of 0.5. At
exactly MinTRL the power against that Sharpe is only about 50%.

**No source tests a paper-trading lane for trading strategies with costs** (Harvey
& Liu leave it "to future research"); the lane's design is grade E: worth
pre-registering, which step 4 does.

NOT USED (full text not readable this session; DOIs Crossref-checked by the leg):
Aggarwal & Jorion 2010, "Hidden Survivorship in Hedge Fund Returns", FAJ 66(2),
doi 10.2469/faj.v66.n2.1 (no free full text); Bailey, Borwein, López de Prado & Zhu
2014, "Pseudo-Mathematics and Financial Charlatanism", Notices AMS 61(5):458,
doi 10.1090/noti1105 (HTTP 403); Satagopan et al. 2002, Biometrics 58:163–170,
doi 10.1111/j.0006-341X.2002.00163.x (not read). No source on paper-trading or
incubation selection was found.

## 3. Step 3 — options refined, and the recommendation

**Recommendation (PROVISIONAL, Hussain's to rule): a two-stage lane. Stage 1 is
the lane: E2's entry with B2's bar at one liberal level, α1 = 0.20, applied to the
two statistical doors only; capital C1 (none); label L1 (CL-520's pattern). Stage 2
is the only way out: X2 in its JOINT form — a lane strategy crosses only by
passing the UNCHANGED creation gates on its development record plus its forward
paper record, with its search counted exactly as today. T2's gates and the live
gates are untouched.**

Reasons, from steps 1 and 2:
- **The words "overlook the luck problem" are met where the luck problem actually
  binds.** Step 1: the multiple-testing corrections bind on 18 rows; the
  single-test MinTRL door binds on far more. Relaxing only the corrections (E1)
  would honour the words and not their purpose. So stage 1 loosens BOTH
  statistical doors — KC4 at p ≤ α1 (the search stays in the statistic, B2) and
  MinTRL at confidence 1 − α1 — and **BHY does not run in the lane**.
- **The economic doors stay** (kc1 risk, kc2 return floor, kc3 fragility, cost
  speed limit, parameter plateau). They ask whether a strategy is worth paper
  time at all, not whether it is luck; loosening them is not what he asked.
- **α1 = 0.20: primary source cited** — Harvey & Liu 2015 p.18 name *"a lenient
  cutoff (e.g., p-value = 0.2)"* for exactly this stage-1 screen. It is a new
  number in a decision path (step 6), so it is his. Measured volume on the store
  (`research/data/R-CL1565-lane/measure_step3.py`, output
  `step3_volume_2026-12-23.json`): **at α1 = 0.20 at least 54 entrants** over the
  four months (Sep 27, Oct 9, Nov 10, Dec 7; one 2023 row), **at 0.10 at least 19**;
  "at least" because 149 (resp. 107) rows failing sample_sufficiency carry no door
  values and are skipped. MinTRL's threshold scales by (z_{1−α1} / z_0.95)², eq.
  13's own dependence on z: 0.262 at 0.20, 0.607 at 0.10. The lane would roughly
  double the 49-strategy paper book in four months at 0.20; that is the compute
  cost he was told of, and it is bounded.
- **Capital C1.** Nothing sizes at T1 (step 1); a notional figure (C2) would be a
  number with no consumer.
- **Label L1.** CL-520 already solved "on paper but never a pass" in code
  (`testing/reentry.py`): an own admission record, a registry status that is never
  "passed", the verdict of record untouched. L2 contaminates every pass reader;
  L3 resolves §18's recorded owner contradiction by the back door.
- **Crossing X2-joint, not X2-replication, not X3.** X3 is ruled out (step 1: T2
  checks execution, not edge). Between the two X2 forms, Skol et al. find joint
  analysis far more powerful unless the effect is LARGER at stage 2, and McLean &
  Pontiff find it is usually SMALLER out of sample — so replication-only would be
  the weaker test here. Joint analysis needs a threshold near α over everything
  SEARCHED (Skol p.2): that is what our unchanged creation gates already apply, so
  **the crossing needs no new number** — the strategy simply meets today's bar on
  more data. The forward record is dated after lane entry, which is what makes it
  independent (Harvey & Liu p.22).
- **Expected outcome, stated now:** crossings will be slow and rare. MinTRL at an
  observed Sharpe of 0.5 is about 11 years (Bailey & López de Prado Fig. 8), and
  lane entrants' paper Sharpe should be expected BELOW their development Sharpe
  (McLean & Pontiff: decay is largest for the best in-sample results). The lane's
  value is information about which ideas hold up on paper, not a fast route to live.

Refinements:
1. **A lane strategy is retired from the lane** by T-R14's existing forward edge
   check (`research/forward_edge_check.py`, PRESENT / ABSENT / UNDECIDED), so the
   lane does not grow without bound; no new retirement number.
2. **No re-screening.** A lane strategy retired by T-R14 does not re-enter the lane
   on the same cell (Harvey & Liu p.17: trial-and-error after a forward failure is
   not out of sample).
3. **The lane's own trials are counted**: entry is by judged creation rows, which
   the creation loop already counts; the lane adds no uncounted search.
4. **Mined rules and RL agents (addendum 1958 part 1) enter the lane only through
   the creation loop's judged rows**, never from a simulation's record directly.

The questions put to Hussain, in order: (1) the two-stage form; (2) α1 = 0.20 (or
0.10); (3) BHY off in the lane; (4) X2-joint as the only crossing.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1565_lane.py`, committed ALONE after this section and
before its results. It simulates step 3's two-stage lane on synthetic strategy
populations and decides whether the recommendation stands, needs its look
schedule refined, or fails. It reads no store and changes nothing.

**World (all chosen a priori unless cited).** Each week W = 400 candidates are
judged (derived from data: 6,993 judged rows over about 17 weeks of
Aug–Dec 2026, step 1). Each candidate is a grid of G = 9 variants with pairwise
correlation ρ = 0.8 (a priori; the cells' grids are neighbouring parameters).
True annual Sharpe θ = 0 with probability 1 − π, else θ ~ Uniform(0.3, 1.0), with
π = 0.02 (a priori; the creation record has 57 passes in 7,163 rows, under 1%, so
2% is generous to the lane). Development record 4 years of daily bars (a priori).
Returns are i.i.d. normal; statistics are computed from sufficient statistics (the
grid's mean vector is multivariate normal), so a variant's t is exact under the
model. Stage-2 decay: θ_fwd = θ·(1 − δ), δ ∈ {0, 0.26} (0.26: McLean & Pontiff's
26% out-of-sample decline, cited in step 2). Cohort: 52 weeks of entrants, each
followed 5 years forward. Seeds 1565 and 15657 fixed, plus one fresh `--seed`.

**Stage 1 (the lane).** Selected variant = the grid's best t. KC4 is modelled as
the grid-max p (the null distribution of the max of G correlated z's, 200,000
draws); MinTRL as the one-sided z of the selected variant. Enter when KC4 p ≤ α1
and z ≥ z_{1−α1}, α1 ∈ {0.10, 0.20}. **Status quo E0:** pass at development when
KC4 p ≤ 0.05 and z ≥ z_0.95 (today's statistical doors). BHY is NOT modelled; it
only makes the real gates stricter, so the false-crossing readings here are upper
bounds.

**Stage 2 (crossing), the arms.**
- **X3:** cross after 6 months of paper if the forward mean is > 0 (T2's
  execution gates check no edge; this models "no edge check"). Expected RED.
- **XR:** replication — forward record alone, one-sided z ≥ z_{1−0.05/k}, k = the
  cohort's lane entrants, one look at 3 years.
- **XJm:** joint — the unchanged statistical doors (KC4 ≤ 0.05 over the grid,
  MinTRL z ≥ z_0.95) on development + forward, looked at MONTHLY for 5 years.
- **XJa:** joint, looked at once a year (5 looks).
- **XJs:** joint, once a year, each look at 0.05/5 (Bonferroni over the looks).

**Measures, per arm and α1, over the cohort.** M1 false crossings per null lane
entrant within 5 years (and per null CANDIDATE, for comparison with E0's false
pass rate per null candidate); M2 share of true-edge candidates that reach live
within 5 years (E0 counts its development passes; an arm counts E0's passes plus
its own crossings), and the median years to cross; M3 lane size at week 52.

**Invariants (the gate's own checks).**
- **K1 generator:** a single-variant null z at 0.05 rejects at 0.05 ± 3 binomial se
  over 20,000 draws.
- **K2 independence:** replacing every forward return leaves every stage-1
  decision unchanged.
- **P1 plant, X3 (RED as expected):** M1 for X3 > 0.2 per null entrant.
- **T1 twin:** with π = 0 (no edge anywhere) E0's false pass rate per null candidate
  is ≤ 0.05 + 3 se.

**Verdict rule, fixed now.** The recommendation STANDS for a look schedule if,
at α1 = 0.20 and δ = 0.26 on both fixed seeds, (i) that joint arm's M1 per null
CANDIDATE is ≤ E0's false pass rate per null candidate + 3 se (the lane adds no
false live strategies beyond today's rate), and (ii) its M2 exceeds E0's by more
than 3 se (the lane finds true edge today's gates miss). If XJm fails (i) and XJa
or XJs passes, the recommendation is REFINED to the passing schedule (annual
looks first, spent looks second). If every joint arm fails (i), the
recommendation FAILS and step 3 returns to the options. (ii) failing alone is
reported as "the lane is safe but adds nothing": a reading for Hussain, not a
failure.

**Materiality:** a difference in M1 smaller than 1 false live strategy per year
of cohort is reported as immaterial whatever its t.

## 5. Results (gate 559741e9b, pre-registration 64f4da0ca)

**Simulation leg:** scripts/mc_cl1565_lane.py

Run 2026-12-23 on seeds 1565 and 15657 (fixed) and 2026122320 (fresh, the run
hour). Records `research/data/R-CL1565-lane/gate_559741e9b_seed{1565,15657,2026122320}.json`.
**Gate GREEN on all three seeds:** K1 generator size 0.048 / 0.050 / 0.052; K2
stage-1 decisions unmoved by the forward stream; T1 E0's false pass rate with no
edge anywhere 0.049 / 0.051 / 0.050; **P1 RED as expected** — X3 (cross on a
positive 6-month paper record, no edge check) sends **49–50% of null lane
entrants** to live.

The deciding cell (α1 = 0.20, δ = 0.26), per 20,800-candidate cohort, three seeds:

| arm | false live per null candidate (lane only) | true-edge reach added to E0's 0.38–0.39 | median years to a true crossing | rule (i) | rule (ii) |
|---|---|---|---|---|---|
| E0 (today, for comparison) | 0.049 / 0.051 / 0.051 (its own false pass rate) | — | at development | — | — |
| XJm (monthly joint looks) | 0.061 / 0.063 / 0.064 | +0.19 / +0.24 / +0.22 | 0.6–1.0 | **FAILS** | passes |
| XJa (annual joint looks) | 0.040 / 0.042 / 0.043 | ~~+0.16~~ +0.15 / +0.21 / +0.18 | 2.0 | passes | passes |
| XJs (annual, each look at 0.05/5) | 0.006 / 0.006 / 0.006 | +0.07 / +0.06 / +0.08 | 3.0 | passes | passes |
| XR (replication, forward only, Bonferroni over k) | 0 | 0 | none crosses | — | — |
| X3 (no edge check) | 0.076 / 0.074 / 0.077 | +0.16 / +0.17 / +0.19 | 0.5 | plant | — |

Lane size at week 52: 3,206–3,288 entrants at α1 = 0.20 (1,057–1,117 at 0.10).
α1 = 0.10 passes (i) and (ii) for all three joint schedules on every seed.

**Verdict by the fixed rule: REFINED.** XJm fails (i) at α1 = 0.20 on every seed;
XJa passes, so the recommendation is refined to **annual crossing looks**. Stated
plainly for the ruling, because the rule's bar is "no worse than today's rate", not
"no added false live strategies": **under XJa the lane roughly doubles the model's
false-live rate** (0.05 today plus about 0.04 from the lane), for about +0.18 of
true-edge reach. **XJs adds about an eighth** of today's false-live rate (0.006)
for about +0.07 of reach, three years later. That trade — reach against false
live strategies — is the choice the sim puts to Hussain; both schedules pass the
pre-registered rule.

**What the model leaves out, each making the real figures LOWER than these:**
BHY across the week's judged rows (not modelled, step 4), and the economic G1
doors (on the store only 22 of 6,993 judged rows pass them all). So these
false-live figures are upper bounds; their RATIOS between arms are the reading.
XR's zero is Skol et al.'s finding reproduced: replication over thousands of
forwarded candidates has no power.

**Agreement:** the three legs agree that a liberal paper screen is honest only if the crossing is strict, independent and counted. The code (step 1) shows T2 checks execution, not edge, and the sim's X3 plant confirms it would send half of null entrants live. The record shows the binding bar is MinTRL, not the multiple-testing correction. The research (Skol et al.; Harvey & Liu p.18) says a lenient stage 1 is sound when stage 2 corrects properly, and joint analysis beats replication — reproduced here (XR never crosses). They DISAGREE on one point the literature does not settle: Skol's joint threshold is conditional on selection over everything SEARCHED, while our unchanged gates correct over the cell's grid and, through BHY, the week; the sim omits BHY, so its false-live figures are upper bounds and the size of BHY's cut is our own measurement to make (grade E) before any lane is built. And repeated looks matter: monthly looks break rule (i), a finding no source read named.

**Revised questions for Hussain, in order:** (1) the two-stage form; (2) α1 = 0.20
or 0.10; (3) BHY off in the lane; (4) crossing only by the unchanged creation gates
on development plus forward record, looked at **once a year** (XJa: more reach,
about double today's false-live rate in the model) or **once a year at 0.05/5 a
look** (XJs: about an eighth more false-live, less reach). PROVISIONAL engineering
recommendation: **XJs**, because the addendum says the live gates "stay
unchanged", and XJs is the schedule under which the lane adds least to what reaches
them.

*Dated correction, 2026-12-23 (session A11):* the XJa row of section 5's table
said "+0.16" for seed 1565's added true-edge reach; the record
(`gate_559741e9b_seed1565.json`, `a1=0.2,delta=0.26`, `XJa` `M2_added`) reads
0.1546, which is +0.15. Struck and corrected in place. Found by `verify_claims`
(V1), not by reading. The "about +0.18" mean over the three seeds stands
(0.155, 0.213, 0.176). No verdict moves.

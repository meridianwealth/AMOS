# R-CL1440-1 — the attention index's life-remaining term (C-O9) has no edge life to take the pipeline latency from: what can be measured, and what is built (F321-INDEX-EXTRACTABILITY-UNMEASURED, CL-1440): four steps

Session A5, worktree wt-A5, 2026-12-18. Handed by amos-assistant the same day; A8's research for CL-1433 (`research/R-CL1433-1-life-and-diversification-four-steps.md`, addendum 1735) is read and not repeated. C-O9 is a RULED contract row; every new number below is PROVISIONAL R-CL1440-1 with its break test.

~~**Four-step: step 3 of 4**~~ *(struck 2026-12-18: step 4 run, section 6)*

**Simulation leg:** scripts/mc_cl1440_edge_life.py

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/prospecting/life_remaining.py` `H_UNMEASURED`: *"edge half-life UNMEASURED: no source gives one in days for a daily single-asset rule and no store can yet (repeat screens overlap)"*; `scripts/run_prospecting.py` passes no `life_remaining=` to `PatchEvidence`, so `attention_index` applies 1.0. Contract `research/R-FABRIC-CONTRACT-2026-12-10.md` C-O9: *"multiply the index by the fraction of edge life left after the measured pipeline latency for the family"*.

1. **Our own cached data.** Section 1 (live stores, read only).
2. **The failing thing's own docstring.** `life_remaining.py`: *"So this module does NOT produce the factor. It measures L per patch and says ... that H is unmeasured."* It names the absence; R4 clause (c): that explains the absence of a measurement, never the value 1.0.
3. **The provenance and its scope.** A8's "no store can" was scoped to the KC4 pool's repeat screens (overlapping development spans). It did not read the FORWARD stores: `research/forward_edge_check.py` (T-R14's edge lab) already replays each admitted strategy's frozen rule GROSS on bars strictly after its verdict of record, purging the straddling trade. That is forward evidence of edge after discovery, and nothing folds it by age. The claim survives, narrowed: the store exists, its fold does not.
4. **Who consumes the value.** `attention_index` multiplies extractability by it; `focus_allocator` and `level_move` read the index level.
5. **The store that records what happened.** `data/tester/t0_frozen.jsonl` (49 frozen rules), `data/loop_state/bg_passes.jsonl` + `bg_failures.jsonl` (verdict of record, `forward_edge_check.verdict_dates`), the research series cache; `data/tester/telemetry.jsonl` carries each day's T-R14 reading (`evidence.edge_check`) but only its summary, not per-bar ages.
6. **The ledger.** C-O9 ruled; CL-1433 FIXED PROVISIONAL (addendum 1735, R-CL1433-1) with C-O9 left on its prior; CL-1440 OPEN, no disposition.
7. External research: section 2.

## Differential

- **G1 — edge life is unmeasurable on any store** (A8's reading, `H_UNMEASURED`). For: repeat screens overlap (A8, section 1 L-O3).
- **G2 — forward evidence exists and is not folded by age.** For: `forward_edge_check.check` already yields fresh gross returns after each verdict; `capability_inventory --check edge_decay` finds `research/edge_decay.py` (sub-period `trend()` and McLean-Pontiff `three_plateau()`, both over ONE strategy's own history, neither by age since discovery, neither read by the index).
- **G3 — the forward evidence exists but cannot resolve a HALF-LIFE in any horizon the estate has; it can resolve a BOUND on the loss over a short latency.** For: section 1's power arithmetic.
- **G4 — the latency L itself is missing.** For: section 1, 0 of 134,735 REGISTERED pool rows carry `registered_on`.

**What separates them:** section 1. G1 is wrong as scoped (the forward store exists); G2 holds for the fold; G3 decides the FORM the fold can take; G4 is a separate input the factor also needs (CL-1415's field, written in code at `scripts/loop_background.py` 5318 and 5386, absent from every live row read today).

## Gap (R3)

**Missing:** a fold of the forward evidence by age since discovery into a measured loss of edge per day of delay, with its uncertainty, and a rule that turns it into C-O9's factor only where the uncertainty is small enough to move the index honestly.
**What the system does today:** `life_remaining` is None on every patch; the index applies 1.0; the basis says the half-life is unmeasured and no store can measure it, which section 1 shows is not true of the forward store.
**What the mechanism does that the check does not require:** it states, per tick, how much forward evidence it holds and the interval it reaches at each patch's latency, so a reader sees how far the factor is from being measured; and it enforces C-O9 automatically, without a rebuild, the day the latency and the interval allow.

## Classification (drill step 6)

Not money, not a venue order, not the universe, not compliance. New numbers in a decision path: the interval width at which the factor is emitted and the cluster floor — **PROVISIONAL R-CL1440-1**, self-resolved under "a ruling never parks a build", routed to amos-assistant with this note and its break test.

## Pre-mortem — "this was built and failed within a month: why?"

1. A dozen strategies' forward returns, heavy-tailed and serially dependent, give a slope whose interval is too narrow; the factor fires on noise. The gate must test coverage at a dozen clusters with dependence.
2. The fresh LEVEL falls below the dev level because the backtest was overfitted (McLean & Pontiff's out-of-sample drop) and is read as time decay. The estimator must use the slope in age, not the level ratio; a level-ratio plant must fail.
3. A strategy whose dev edge is near zero normalises to huge values and dominates the pooled slope. Exclusions must be counted.
4. The replay of 49 frozen rules makes the fabric tick slow. Measure in the gate; compute once per tick.
5. A linear slope is extrapolated past the ages observed. Refuse an L beyond the oldest age read.

## 1. Step 1 — each option broken alone, on the live record (2026-12-18)

Measured on this tree's code against the live stores of `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` by `research/R-CL1440-gate/measure_forward_life.py` (derived from data; output `research/R-CL1440-gate/step1_forward_life.out`). Each frozen rule is replayed gross through `forward_edge_check`'s own `positions`, `fresh_window` and `verdict_dates`; "in-market" bars are those the rule holds a position over.

    admitted with frozen params 49, read 49
    fresh in-market bars: median 0 per strategy, max 40, total 284
    verdict days 2026-08-28 .. 2026-10-29; series last 2026-12-17 .. 2026-12-18
    buy_and_hold 35 strategies, 0 fresh bars (always in market: the straddle purge never closes)
    dev in-market sd/|mean| per bar: median 23.3 (IQR 17.0..25.3)
    in-market bars per age bucket for a +/-0.12 interval on the normalised edge (iid): 145,195
    O4 pooled slope: 284 bars, 12 strategies, sd(age) 28.4 days;
      beta -0.0431/day of the dev edge, cluster se 0.0250
      L=1: life 0.957, 95% half-width 0.049;  L=2: 0.914, 0.098
      L=5: 0.784, 0.245;                       L=10: 0.569, 0.490
    REGISTERED pool rows carrying registered_on: 0 of 134,735

- **O1 carried 1.0 (today):** no measurement. Breaks C-O9's acceptance (*"its latency is measured ... not assumed"*) and R4 (c).
- **O2 2^(-L/H), H a priori from literature (years):** with H >= 2 years and L <= 10 days the factor is >= 0.99 — it moves nothing and rests on no measurement; and L is unmeasured on every patch today (0 of 134,735 rows carry `registered_on`). Breaks on the store and on R4 (c) in reverse.
- **O3 fit a half-life H on the forward evidence:** a level per age bucket to +/-0.12 needs ~145,000 in-market bars per bucket (iid, median cv 23.3); the store holds 284 in all, accrued over ~50-110 days of fresh data. At that rate a single bucket takes on the order of a century. Breaks on small N, permanently at this estate's scale.
- **O4 a BOUND on loss over the latency:** the slope beta of the normalised fresh edge on age since the verdict, life(L) = clip(1 + beta L, 0, 1), emitted only where the interval on beta L is narrow. The interval scales with L, so a short latency is measurable on little data: today +/-0.049 at L = 1 and +/-0.098 at L = 2, on 12 clusters. Holds on the store — but its interval is a cluster-robust SE on 12 clusters (pre-mortem 1) and its reference is the dev edge (pre-mortem 2); both are the gate's to test. Today it emits nothing live, because L is unmeasured (G4).
- **O5 historical pseudo-discovery on the screened pool** (select a rule on a trailing window at date t, read its returns at age a after t, over decades): plenty of bars, but the rules were admitted on their full history, which contains every pseudo-forward window (hindsight), and a trailing-window screen is not the pipeline's discovery act. Breaks on hindsight labels and on measuring a different object. Grade E: worth pre-registering on the unadmitted screened rules.
- **O6 report and keep None (today's L-O5):** honest, and leaves C-O9 inert where section 1 shows a bound is available. Breaks the row (CL-1440: *"nothing collects it in the form C-O9 needs"*).

## 2. Step 2 — the sources, graded (2026-12-18; one research leg, plus A8's six decay sources of 2026-12-11, cited and not repeated)

A8's table (`research/R-CL1433-1-life-and-diversification-four-steps.md` section 2: Neely, Weller & Ulrich 2009; McLean & Pontiff 2016; Chordia, Subrahmanyam & Tong 2014; Penasse 2022; Jacobs & Müller 2020; Bajgrowicz & Scaillet 2012) stands: every decay figure there is over years, from publication or a market-structure break. New here:

| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|---|
| A | Falck, Rej & Thesmar 2022, "When do systematic strategies decay?", Quantitative Finance 22(11):1955-1969 | https://arxiv.org/abs/2105.01380 | ABSTRACT | "Every year, the Sharpe decay of newly-published factors increases by 5ppt." | 72 published stock anomalies; decay = in-sample vs out-of-sample Sharpe, not a curve in event time |
| B | Wiecki, Campbell, Lent & Stauth 2016, "All that glitters is not gold", SSRN 2745220 (Quantopian: sold a crowdsourced algorithm platform and allocated capital to it); argues the other way | https://quantopian-archive.netlify.app/forum/threads/q-paper-all-that-glitters-is-not-gold-comparing-backtest-and-out-of-sample-performance-on-a-large-cohort-of-trading-algorithms | ABSTRACT | "commonly reported backtest evaluation metrics like the Sharpe ratio offer little value in predicting out of sample performance (R² < 0.025)" | 888 algorithms, >= 6 months out of sample, US equities |
| B | Rej, Seager & Bouchaud 2019, "How should you discount your backtest PnL?", arXiv 1902.01802 (Capital Fund Management: sells systematic funds); argues the other way | https://ar5iv.arxiv.org/html/1902.01802 | FULL TEXT | "we have defined the overfitting factor which should be used to discount in-sample P&Ls" | overfitting as a fixed in-sample/out-of-sample discount (typically about 2), not a decay in time; "for a SR=0.5 P&L one needs 43 years of backtest data in order to be 99.9% confident" |
| A | Bailey & López de Prado 2012, "The Sharpe ratio efficient frontier", Journal of Risk 15(2) | https://www.risk.net/journal-risk/2223785/sharpe-ratio-efficient-frontier | ABSTRACT | "it allows us to establish the track-record length needed for rejecting the hypothesis that a measured Sharpe ratio is below a certain threshold" | minimum track-record length for one Sharpe level; not a slope |
| B | Di Mascio, Lines & Naik 2017, "Alpha decay", SSRN 2580551 (Inalytics: sells trade-level performance analytics to managers) | https://jhfinance.web.unc.edu/wp-content/uploads/sites/12369/2016/02/Alpha-Decay.pdf | SECONDARY, NOT USED (the PDF did not decode) | none | institutional stock picks, decay over months |
| C | Lee 2025, "Not all factors crowd equally", arXiv 2512.11913 (WITHDRAWN by its author) | https://arxiv.org/abs/2512.11913v2 | ABSTRACT, NOT USED | "hyperbolic decay alpha(t) = K/(1+lambda*t)" | Fama-French factors, years; withdrawn because its empirics "do not support the global applicability claims" |

### 2.1 What the sources settle, and what they do not

- **No source gives a decay rate in days for a privately found daily rule** (the leg's searches for persistence of selected technical rules over days to months, and for hazard models of strategy death, returned nothing at that horizon). Any H in days is unsourced: O2 has no A basis.
- **The level drop after selection is settled as the larger effect (A, B):** Falck et al. attribute part of decay to overfitting; Wiecki et al. and Rej et al. find the out-of-sample shortfall is a level discount driven by search, not a slow decay. **This is the argument the other way, and it bears directly on the design:** a forward-vs-dev LEVEL ratio would read that discount as edge life lost to latency. Only a slope in age since discovery separates the two; pre-mortem 2 and a level-ratio plant carry it.
- **Identifiability is weak (B, A):** a Sharpe level needs decades to pin (Rej et al.; Bailey & López de Prado's minimum track record); a slope is harder. Consistent with section 1's ~145,000 bars per bucket for a level. No source states a sample size for a pooled decay curve; the gate measures coverage instead.
- **Form:** Penasse (A, via A8) says a constant exponential is the wrong form; the only sourced alternative here is withdrawn (C, not used). A local linear slope over the ages observed, never extrapolated beyond them, assumes no global form.

## Reconciliation (code, vault, research)

- **Code** has the forward evidence (`forward_edge_check.check`: fresh gross returns after the verdict of record, straddle purged) and per-strategy decay tools (`edge_decay.trend`, `three_plateau`) that work over ONE strategy's own history, not by age since discovery, and nothing that folds forward evidence across strategies by age; `life_remaining.py` measures L only and says no store can give H.
- **Vault / contract** rules C-O9 as a multiplier on the index: *"the fraction of edge life left after the measured pipeline latency"*; it presumes an edge life can be read.
- **Research** gives no decay rate in days, and says the shortfall after selection is mostly a level discount (section 2.1).
- **Why they disagree:** the contract's wording presumes a half-life (an assumption the research does not supply at this horizon); `H_UNMEASURED` is a stale scope (it read the pool, not the forward store); and the fold is an unbuilt intent. Reconciled: C-O9 can be served by a measured BOUND on the loss over L, which is what "fraction of edge life left after L" asks for, without a half-life.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-18)

**Recommendation: O4, PROVISIONAL R-CL1440-1.** Broken alone in section 1, kept because it is the only option that is measured and can reach C-O9's factor; O1, O2, O3 and O6 break on the store or on R4 (c), O5 is grade E (worth pre-registering on unadmitted screened rules, not built here).

1. **A new `adaptive_apex/prospecting/edge_life.py`.** Forward points: for each admitted strategy, its frozen rule replayed gross by `forward_edge_check`'s own arithmetic; each fresh IN-MARKET bar's return divided by that strategy's dev in-market mean, with its age in calendar days since the verdict of record. A strategy is excluded and counted where its dev in-market mean is <= 0 (no edge to lose) or it held fewer than 30 dev in-market bars (chosen a priori, the measurement's own floor). Fit: pooled OLS slope beta of the normalised return on age, standard error clustered by strategy (CR1), critical value Student t with G - 1 degrees of freedom.
2. **The factor.** life(L) = clip(1 + beta L, 0, 1) for the patch's measured creation latency L (`life_remaining.creation_latency`). **None**, with the reason in the basis, where: L is unmeasured; L exceeds the oldest age read; fewer than 10 strategies contribute (chosen a priori, the gate measures coverage at 8 and 12); or the interval's half-width t·se·L exceeds **0.12** (chosen a priori: the level-error bar R-CL1433-1's sibling term C-O10 was held to, so the two multipliers meet one standard). A positive slope gives 1.0, never more.
3. **The basis** of every patch carries the fit (bars, strategies, excluded, beta, se) and, where None, which condition withheld it and the half-width reached at that L. `H_UNMEASURED` is retired in favour of that text: it said no store can measure, which section 1 shows is not so.
4. ~~**Wired once per tick** in `scripts/run_prospecting.py` as `life_remaining=`; an unreadable store gives None with its reason, never 1.0 silently.~~ *(Struck 2026-12-21 by A5. The V1 checker read this WRONG: "no life_remaining= wiring". This was step 3's proposal. The results below DROPPED the factor, so no `life_remaining=` is passed. As built, at build part 2: `life_remaining.forward_fold` is called once per tick in `scripts/run_prospecting.py` and passed to every patch's `life_basis` as `forward=` / `forward_why=`. An unreadable store gives None with its reason, never a fit of nothing.)* **Live effect today: none** — L is unmeasured on every patch (0 of 134,735 REGISTERED rows carry `registered_on`), so every patch keeps its prior, now with the fit in its basis. It enforces itself when latency rows arrive.

### 3.1 The seven-item break test

- **Reused holdout:** forward bars are strictly after the verdict of record, never the holdout (addendum 643 (1)), by `forward_edge_check.fresh_window`. Holds.
- **Hindsight labels:** none; age and verdict day are as recorded. The normaliser is the dev mean, which is in-sample and inflated by selection: that moves the LEVEL (section 2.1), and the factor reads only the slope. Disclosed: an inflated normaliser shrinks beta toward 0, i.e. under-states decay.
- **Small N per cell:** 12 strategies today, one pooled fit across families (the contract says "for the family"; no family holds more than 4 strategies with fresh bars). Pooled and declared; the 10-cluster floor and the gate's coverage arm carry it.
- **Uncounted trials:** opens no trial and judges no strategy.
- **Cost differences:** gross by construction (T-R14's statistic); a cost constant per round trip moves the level, not the slope in age. Declared.
- **A settled ruling it re-opens:** none. C-O9's form ("fraction of edge life left after the measured pipeline latency") is used as ruled; R-CL1433-1's C-O10 is untouched; T-R14's forward window is read, not changed.
- **An existing module it duplicates:** none; it calls `forward_edge_check`'s `positions`, `fresh_window`, `verdict_dates` and `life_remaining.creation_latency` rather than copying them. `edge_decay.trend` is per-strategy sub-period decay over its own history, a different question.

## 4. Step 4a — pre-registration (2026-12-18; committed alone, before the gate script and before any code)

Gate: `scripts/mc_cl1440_edge_life.py`, committed alone after this section, R24 literal: red "plant C: the carried 1.0 prior; J3 must fail" and "plant P: the forward/dev LEVEL ratio read as life; J2 must fail"; green "arm A (the shipped `edge_life.fit` + `edge_life.life`) holds J1, J2, J3 and J4 on every seed". No feasibility probe was run: these worlds and bars are fixed before any code exists.

**Worlds** (chosen a priori; shaped by section 1's live figures). One world per cell of G in {8, 12, 30} strategies x beta in {0, -0.002, -0.01, -0.03} per day x level k in {1.0, 0.74} x lag-1 dependence rho in {0, 0.3} x L in {1, 2, 5} days, each cell twice: **288 worlds per seed**. Per strategy: dev in-market mean mu ~ U(0.5, 2.0) x 1e-3, cv ~ U(17, 25) (section 1: median 23.3, IQR 17.0-25.3), a fresh window of U{50..120} calendar days after the verdict, each day in market w.p. 0.35 (section 1: 284 bars over 12 strategies), and 400 dev in-market bars; the fresh return at age a is k mu (1 + beta a) + sd e, e a unit-variance AR(1) Student-t(4) series over the in-market bars. k = 0.74 is McLean & Pontiff's out-of-sample level (primary source, A8's table) and plants pre-mortem 2. **Truth:** life(L) = clip(1 + beta L, 0, 1).

**Arms:** A the shipped estimator on the drawn points; C 1.0 (plant); P the pooled fresh/dev mean ratio, clipped to [0, 1] (plant). Common random numbers across arms.

**Criteria, fixed now** (over the worlds where A emits a value, "measured"):
- **J1** coverage: the truth lies in A's interval clip(1 + beta L ± t·se·L, 0, 1) in >= 0.90 of measured worlds.
- **J2** bias: |mean(arm - truth)| <= 0.03.
- **J3** level where decay is real: over measured worlds with truth <= 0.95, mean |arm - truth| strictly below C's.
- **J4** identity: on fixed probes, A emits clip(1 + beta L, 0, 1) exactly; None at 9 strategies, at L beyond the oldest age, at L None, and where t·se·L > 0.12; a positive slope gives 1.0.
- **Reported, not bars:** measured share by G and by L; mean |A - truth| and |C - truth| over all measured worlds.

Plants: C must FAIL J3; P must FAIL J2. **GREEN** = A passes J1, J2, J3 and J4 on every seed and both plants fail. Seeds 1440 and 20261218 (fixed) and 14401218 (fresh, never run). Records `artifacts/mc_cl1440_edge_life_seed<seed>.json`, run with `--prereg` naming this section's commit. Before any world is drawn the gate writes `prereg_feasibility.require_inputs` over J1, J2, J3 (`times_entry(288, 30)` each; measured worlds are a subset, reported) and J4 (`times_entry(6, 6)`).

Deciding inputs: J1, J2, J3, J4

## 5. Step 4a — pre-registration, round 2 (2026-12-18; committed alone, before the gate is changed)

**Why a second round.** The gate 345c9ffd crashed on its first world, before any world was scored, on every seed: plant P's `arm_p` unpacked each strategy as (mean, n, id, bars) where the gate's own `draw_world` builds (id, mean, n, bars), and summed the ids (`TypeError: unsupported operand type(s) for +: 'int' and 'str'`). No arm, criterion or number was read. No record was written that survives; the partial outputs were deleted unread.

Gate: `scripts/mc_cl1440_edge_life.py`. Its ONLY change, committed alone after this section: `arm_p` unpacks (id, mean, n, bars). No world, arm, criterion, plant, seed or feasibility entry changes.

Criteria restated VERBATIM from section 4 (1ab30a23), nothing moved: **J1** coverage >= 0.90 over measured worlds; **J2** |bias| <= 0.03; **J3** over measured worlds with truth <= 0.95, mean |arm - truth| strictly below C's; **J4** identity. Plants: C must FAIL J3; P must FAIL J2. GREEN = A passes J1, J2, J3 and J4 on every seed and both plants fail. Seeds 1440 and 20261218 (fixed) and 14401218 (fresh, never scored). Records `artifacts/mc_cl1440_edge_life_seed<seed>.json`, run with `--prereg` naming this section's commit.

Deciding inputs: J1, J2, J3, J4

## 6. Step 4 — results, against the pre-registration round 2 c2117a32, gate 043cb0b1 (2026-12-18)

Records: `artifacts/mc_cl1440_edge_life_seed1440.json`, `artifacts/mc_cl1440_edge_life_seed20261218.json`, `artifacts/mc_cl1440_edge_life_seed14401218.json`; each names prereg c2117a32. **RED on two seeds of three** (GREEN on 1440 only). One disclosure about the run itself: the first run of the round-2 gate stopped in J4 because the probe calls `fit(points, excluded)` positionally while the uncommitted module took `excluded` by keyword only. The MODULE's signature was changed to accept it (the gate was not touched) and the three seeds were run again; the crashed run wrote no record and printed no score.

| seed | A measured (of 288) | J1 coverage (>= 0.90) | J2 bias (<= 0.03) | J3: A vs C error where truth <= 0.95 | J4 | plant C: J3 (must fail) | plant P: J2 bias (must fail) | measured share G=8 / 12 / 30 | L=1 / 2 / 5 | mean abs error, A / C, all measured (reported) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1440 | 26 | 0.962 | -0.008 | 0.034 vs 0.060 (n 2) | holds | fails as planted | -0.593, fails | 0.00 / 0.11 / 0.16 | 0.24 / 0.03 / 0.00 | 0.021 / 0.014 | GREEN |
| 20261218 | 25 | 1.000 | -0.025 | no measured world with truth <= 0.95 (n 0): J3 fails | holds | fails as planted | -0.508, fails | 0.00 / 0.08 / 0.18 | 0.21 / 0.05 / 0.00 | 0.030 / 0.009 | RED |
| 14401218 (fresh) | 23 | 0.957 | -0.010 | n 0: J3 fails | holds | fails as planted | -0.512, fails | 0.00 / 0.03 / 0.21 | 0.19 / 0.05 / 0.00 | 0.018 / 0.009 | RED |

**Read with the numbers, not past them:**
- **The interval is honest:** coverage 0.957-1.000 and bias within 0.025 on every seed, at 12 and 30 strategies with Student-t tails and lag-1 dependence 0.3. The level-ratio plant is 0.51-0.59 too low on every seed, as pre-mortem 2 and section 2.1 said it would be: it reads the overfitting discount as decay.
- **The factor fires only where it cannot help.** Under the 0.12 width it is emitted in 8-9% of worlds, almost all at L = 1 and none at L = 5; the worlds where it fires are those where the true loss is a few percent. Where it fires, its error (0.018-0.030) is ~~two to three times~~ 1.5 to 3.3 times the carried 1.0's (0.009-0.014): 1.5 on seed 1440 (0.021 / 0.014), 3.3 on 20261218 (0.030 / 0.009), 2.0 on 14401218 (0.018 / 0.009), the table's last figure column *(corrected 2026-12-21 by A5: the V1 checker run read the claim WRONG, "ratio 1.5x on seed 1440"; recomputed here from the table above; no reading moves, the factor stays dropped)*. J3 has two qualifying worlds on one seed and none on the others. **The bound-based factor would move the index on noise, by more than the prior it replaces.** That is the finding R3 asks to be recorded rather than built over: section 1's arithmetic was right that the interval narrows with L, and wrong to read that as usefulness — the interval is narrow exactly where the decay it could show is smaller than its own error.
- **Live, on this tree** (`edge_life.strategies_from_stores` on the live stores, 8.6 s): 284 bars from 12 strategies (36 excluded), slope -0.0431/day, se 0.0250, oldest age 111 days, reproducing section 1. At L = 1 it would emit 0.957 (interval 0.902-1.000); at L = 5 it withholds (half-width 0.275). Every live L is unmeasured today, so nothing would be emitted either way.

### Scenarios the research covered, checked against the gate

- Overfitting level discount (McLean & Pontiff; Wiecki et al.; Rej et al.): planted by k = 0.74; the slope is unbiased under it, and the level ratio fails by 0.5-0.6.
- Few clusters, heavy tails, serial dependence (pre-mortem 1): planted (G 8/12/30, t4, rho 0.3); coverage held, and G = 8 never fires (floor).
- Non-stationary decay (Penasse): NOT planted; the worlds' decay is linear in age. The local slope is never extrapolated past the oldest age read (J4 pins it).
- Decay on a scale of years (A8's sources): beta = -0.002/day is the nearest cell; the factor cannot tell it from zero at any L tested.

### What is built (decided by the results, PROVISIONAL R-CL1440-1)

**The factor is DROPPED** ("drop the fix if it cannot be made honest"): `life_remaining` stays None on every patch, so the index keeps its 1.0 prior. **The measurement is built and reported:** `adaptive_apex/prospecting/edge_life.py` (the fold, the fit and `life()`, pinned by the gate) runs once per fabric tick, and each patch's C-O9 basis carries the fit and the bound at its latency instead of `H_UNMEASURED`'s "no store can". The basis also says why no factor is applied and names this gate. The fold is what CL-1440 names as missing (*"nothing collects it in the form C-O9 needs"*). Making it a factor waits on forward evidence the estate accrues at about 3 in-market bars a day; the gate's own figures say how much that is. No number from the gate enters a decision path: `MAX_HALF_WIDTH` and `MIN_STRATEGIES` label the basis only.

**Agreement:** store, gate and research agree that forward evidence measures a slope without the overfitting bias that a level ratio carries (bias within 0.03 against 0.5-0.6), and that its interval covers (0.96-1.00). They DISAGREE with the contract's premise that C-O9 can be a factor today: the gate shows that at the estate's scale the bound is narrow only where the loss is below its own error, so applying it would add error (0.018-0.030 against the prior's 0.009-0.014). The factor stays on its prior, with the measured bound in its basis.

## Build part 2, 2026-12-21 (session A5): the fold wired into the tick

`life_remaining.forward_fold(repo, reader=None)` reads `edge_life.strategies_from_stores`, then `normalise`, then `fit`. It returns `(fit, None)`, or `(None, why)` where the store is unreadable or the reader raises. `scripts/run_prospecting.py` calls it ONCE per tick, after `creation_latency`. It prints the fit and passes `forward=` / `forward_why=` to every patch's `life_basis`. The factor stays dropped: no `life_remaining=` reaches `PatchEvidence` (plant e).

Measured on the live stores (derived from data, `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-21; t0_frozen.jsonl, bg_passes.jsonl, bg_failures.jsonl, data/cache):
- **Fit:** "forward evidence 286 in-market bar(s) from 12 strategies (36 excluded); slope -0.0361/day of the dev edge, cluster se 0.0238, oldest age 112 day(s)".
- **Cost:** 7.7 s per tick.
- **A patch at latency 1 day:** its basis reads "life at latency 1 day(s) 0.964 (interval 0.912..1.000, PROVISIONAL R-CL1440-1); NOT APPLIED as the factor".

Plants f, g and h in `tests/test_cl1440_edge_life.py` are RED on 9df15a71 and GREEN after; file 10/10.

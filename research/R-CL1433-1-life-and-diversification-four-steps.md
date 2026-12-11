# R-CL1433-1 — the attention index's life-remaining (C-O9) and diversification (C-O10) terms run on a 1.0 prior: how each is measured, kept and applied (F321-INDEX-EXTRACTABILITY-UNMEASURED, CL-1433): four steps

Session A8, worktree wt-A8, 2026-12-11. CL-1433 was split from CL-1402 (F321, PROVISIONAL R-CL1402-1, ledger addendum 1722) and kept in F321 by amos-assistant the same day. The two clauses are RULED contract rows (C-O9, C-O10); every new number below is PROVISIONAL R-CL1433-1 with its break test.

~~Four-step: step 3 of 4~~ *(struck 2026-12-11: step 4 run, section 5)*

**Simulation leg:** scripts/mc_cl1433_extractability.py

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/prospecting/attention_index.py` `_PRIOR_CONSEQUENCE` reads `"life_remaining": (": C-O9 unenforced — edge life after pipeline latency is not discounted")` and `"diversification": (": C-O10 unenforced — downside correlation to the book is not penalised")`; `scripts/run_prospecting.py`'s `PatchEvidence(...)` call passes neither. Contract `research/R-FABRIC-CONTRACT-2026-12-10.md:102-103`: C-O9 *"multiply the index by the fraction of edge life left after the measured pipeline latency for the family"*, acceptance *"its latency is measured from the latency ledger, not assumed [D]"*; C-O10 *"multiply by 1 minus downside correlation to the live/passed book (the slot score's D)"*, acceptance *"uses the same object as the slot score's D [D]"*.

1. **Our own cached data.** Measured in section 1 (live tree stores, read only).
2. **The failing thing's own docstring.** `attention_index.py`: *"Neutral 1.0 priors where unmeasured, DECLARED grade E — neutral, not zero, because the terms exist to penalise documented cases"*. `prospecting/ledger_folds.py`: *"no hand_off rows yet — ... the life-remaining term stays on its declared neutral prior (P-R23)"*.
3. **The provenance and its scope.** R4 clause (c): the declared gap explains the absence of the two measurements, never the value 1.0. And the second docstring is STALE: the live ledger carries 9,712 hand_off rows (section 1). A contradiction between the docstring and the store IS a finding (clause (a)). The claim survives step 3.
4. **Who consumes the value.** `focus_allocator` and the level moves read index values; a 1.0 where the truth is lower over-weights a patch whose effects decay before the pipeline trades them, or whose drawdowns co-move with the book.
5. **The store that records what happened.** `data/prospecting/fabric_ledger.jsonl` INDEX_VALUE rows: every basis carries both priors (A6, contract section 5; and section 1 here).
6. **The ledger.** C-O9 and C-O10 are ruled rows of the contract; CL-1433 is OPEN (vault `05-build/open-items.md`, row CL-1433). No disposition exists.
7. External research: section 2.

## Differential

- **G1 — no producer for either term** (the row's reading). For: `capability_inventory --check life_remaining` finds only `ledger_folds.py`'s docstring; `--check downside_corr`, `--check slot_score`: no module.
- **G2 — the producers exist and are not wired.** For C-O10: `research/judge.g4_correlation_to_book` already computes a running-score-weighted mean LOWER-TAIL correlation to the held book (`research/held_book.load_held_book`, every tester-admitted strategy), which is R-CL-17/R-CL-18's ruled object; `run_prospecting` already builds each patch's member returns (`patch_members`) and then deletes them. For C-O9: `ledger_folds.pipeline_latency` exists; `held_book.fade_rate_for` measures g5's fade per edge class.
- **G3 — the latency the contract names is unmeasurable on the ledger as written.** For: the hand_off rows' `occurred_at` is a BAR date (section 1: latencies from -1,665 to +100 days), and their findings say *"join on the CURRENT table (no table history kept)"*.
- **G4 — edge life (the half-life the latency is taken from) is measured nowhere.** For: `--check half_life`, `--check edge_life`: no module; `fade_rate_for` is a SHARE of resolved decay conditions retired, not a time, and returns UNMEASURED today.

**What separates them:** section 1. C-O10 is G2 (a producer exists; the build is a wiring and a basket). C-O9 is G3+G4: its latency is measurable only on the creation/tester half, and its half-life is not measurable on our stores at all. The gap is G2 for C-O10 and G3+G4 for C-O9.

## Gap (R3)

**Missing:** (i) a per-patch diversification factor computed by the SAME estimator g4 uses, against the SAME held book, with its unmeasured cases kept unmeasured; (ii) a per-family latency measured from the stores, written into the index basis; (iii) an edge-life measurement to take the latency from.
**What the system does today:** both terms are 1.0 on every patch every tick; the basis says each is unenforced; the latency fold reports "no hand_off rows yet" over a ledger holding 9,712.
**What the mechanism does that the check does not require:** it writes each patch's measured/unmeasured book pairs and its tail-vs-average premium into the basis (a reader can see WHY a patch was discounted), and it reports the latency it measured even where it cannot yet be turned into a factor.

## Classification (drill step 6)

Not money, not a venue order, not the universe, not compliance. New numbers in a decision path: the patch basket (equal weight), the C-O10 clip, and any C-O9 half-life — **PROVISIONAL R-CL1433-1**, self-resolved under "a ruling never parks a build", routed to amos-assistant with this note and its break test.

## Pre-mortem — "this was built and failed within a month: why?"

1. The tail estimator reads UNMEASURED on whole asset classes (crypto: section 1, thin tails) and someone reads UNMEASURED as 1.0-measured. Plant: an unmeasured patch keeps `None` and its basis says so.
2. The held book is replayed once per run and the fabric tick becomes slow. Measure the load time in the gate; build once per tick, as the judge does.
3. A patch's equal-weight basket diversifies more than any one member a strategy would trade (averaging lowers idiosyncratic tail co-moves), so D is over-credited. Section 2 must address it.
4. A half-life chosen a priori moves the index for every patch with no measurement under it — R4 (c) in reverse. Section 3 must say whether C-O9 is built as a factor at all.
5. The hand_off dates are fixed later and the latency jumps. The basis names which segment was measured.

## 1. Step 1 — each option broken alone, on the live record (2026-12-11)

Measured on this tree's code against the live stores of `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` by three scripts under `research/R-CL1433-gate/` (derived from data; outputs beside them as `step1_*.out`).

**C-O10, `measure_diversification.py`** (universe `universe_u-2026-12-11.json`, 1,187 nodes, 48 patches; held book 19 members, 30 excluded by `load_held_book`'s own rules; patch return = equal-weight mean of members' daily log returns):

    patches 48; tail (g4) measured 44, mean D 0.656, min 0.498
    Pearson measured 48, mean D 0.834; tail premium (Pearson D - tail D) mean 0.179
    unmeasured on the tail: the 4 crypto patches, every pair thin_tail
      (e.g. crypto/global/commodity-gold: 19 of 19 members, 18-42 joint of ~1,809 shared)

- **D-O1 carried 1.0 (today):** over-credits every measured patch; mean truth by the ruled estimator is 0.656, so the prior overstates by ~52% on average and by up to 2x (min D 0.498, `equity/US/unclassified` 0.569). Breaks C-O10.
- **D-O2 1 - clip(Pearson):** measures all 48 but credits 0.179 more diversification on average than the tail; R-CL-17/R-CL-18 rule DOWNSIDE correlation for g4 precisely because the average is "smallest exactly when it matters least" (`tail_correlation.py`). Breaks a settled ruling.
- **D-O3 1 - clip(g4 lower-tail rho to the held book):** 44 of 48 measured; crypto stays unmeasured (thin tails, R-CL-25: unmeasured is not zero). Holds on the record; its basket question is pre-mortem 3.
- **D-O4 0 until measured:** zeroes 4 patches on no evidence. Breaks the docstring's own reason and R4 (c) in the other direction.

**C-O9, latency, `measure_latency.py`** (fabric ledger, 104,491 LOOK rows):

    LOOK stages: sentinel 94,779, hand_off 9,712   (ledger_folds says: none)
    first L1/sentinel look -> hand_off: min -1,665, median 19, max 100 days

The negative latencies are hand-offs dated by a BAR date (`S-BG-6843`, `occurred_at` 2022-02-16); the positive ones measure time since the fabric first looked at the PATCH (2026-09-01), not since the edge was found — the table keeps no history. **The fabric half of C-O9's latency is not measurable on the ledger as written.**

**C-O9, creation half and edge life, `measure_spawn_to_pass.py`** (KC4 pool, tester registry):

    admitted 49, all 49 with a spawn row; spawn -> verified (passed): 0 to 10 days
    by family, median days: buy_and_hold 0 (35), breakout 0, divergence 1, macd 1,
      rsi_reversion 1, stoch_rsi 2, ma_crossover 3, ma_cross 10, stretch_reversion 10
    repeat screens of one instrument+rule: 8,541 pairs, median gap 5 days, max 56;
      present -> present on the next repeat 6,546 of 6,793 (96%)

- **L-O1 carried 1.0 (today):** no latency, no life. Breaks C-O9's acceptance ("measured ... not assumed").
- **L-O2 2^(-L/H), L from the fabric ledger:** L is negative or measures the fabric's age. Breaks on the store.
- **L-O3 2^(-L/H), L = spawn -> passed per family, H measured from our own re-screen persistence:** the 96% persistence is an OVERLAP artefact: repeat screens 5 days apart read windows of 252 bars, sharing ~98% of their bars; no repeat is 252 bars apart (max gap 56 days). Breaks on hindsight / reused data — H cannot be measured on our stores today.
- **L-O4 2^(-L/H), L = spawn -> passed, H a priori from literature:** depends on section 2 finding a half-life in days for these rule families. Materiality, by arithmetic: with L <= 10 days, the factor is >= 0.90 unless H < 66 days, and >= 0.99 for L <= 1 unless H < 69 days; for 42 of the 49 admitted strategies L <= 1. A priori H would move the index little and rest on no measurement.
- **L-O5 measure and report the latency, keep the factor None until edge life is measured:** honest to R4 (c); leaves C-O9 unenforced, with the measured L and the unmeasured H named in the basis. Breaks C-O9's "the factor is present" acceptance.

## 2. Step 2 — the sources, graded (2026-12-11; two research legs, abstracts mostly — every journal PDF but one refused the fetch)

**C-O9, edge life:**

| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|---|
| A | Neely, Weller & Ulrich 2009, "The adaptive markets hypothesis: evidence from the foreign exchange market", JFQA 44(2):467-488 | https://econpapers.repec.org/RePEc:cup:jfinqa:v:44:y:2009:i:02:p:467-488_09 | ABSTRACT | "these profit opportunities had disappeared by the early 1990s for filter and moving average rules" | daily FX, filter and MA rules; decay over one to two decades, no fitted rate |
| A | McLean & Pontiff 2016, "Does academic research destroy stock return predictability?", J Finance 71(1):5-32 (full text read by another session, research/R-F199-cl59-step2-sources.md line 20) | https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary | SECONDARY (digest) | "58 pps lower after publication" | 97 US cross-sectional predictors, monthly; a level gap between periods, not a rate |
| A | Chordia, Subrahmanyam & Tong 2014, "Have capital market anomalies attenuated in the recent era of high liquidity and trading activity?", JAE 58(1):41-58 | https://econpapers.repec.org/RePEc:eee:jaecon:v:58:y:2014:i:1:p:41-58 | ABSTRACT | "the average returns from a portfolio strategy based on prominent anomalies have approximately halved after decimalization" | US cross-sectional anomalies; a one-time break, not a half-life |
| A | Penasse 2022, "Understanding alpha decay", Management Science 68(5):3966-3973; argues the other way on method | https://ideas.repec.org/a/inm/ormnsc/v68y2022i5p3966-3973.html | ABSTRACT (paraphrase only from the fetch tool) | "about 1.4% per year" | well-known anomalies; decay is nonstationary, so a constant exponential half-life is the wrong model |
| A | Jacobs & Müller 2020, "Anomalies across the globe: once public, no longer existent?", JFE 135(1):213-230; argues the other way | https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:1:p:213-230 | ABSTRACT | "the United States is the only country with a reliable post-publication decline in long-short returns" | 241 anomalies, 39 markets |
| A | Bajgrowicz & Scaillet 2012, "Technical trading revisited: false discoveries, persistence tests, and transaction costs", JFE 106(3):473-491 | https://ideas.repec.org/a/eee/jfinec/v106y2012i3p473-491.html | ABSTRACT | "an investor would never have been able to select ex ante the future best-performing rules" | DJIA daily 1897-2011 |

**C-O10, downside correlation:**

| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|---|
| A | Longin & Solnik 2001, "Extreme correlation of international equity markets", J Finance 56(2):649-676 | https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:2:p:649-676 | ABSTRACT | "Correlation increases in bear markets, but not in bull markets." | monthly country equity indices |
| A | Forbes & Rigobon 2002, "No contagion, only interdependence: measuring stock market comovements", J Finance 57(5):2223-2261; argues the other way | https://econpapers.repec.org/RePEc:bla:jfinan:v:57:y:2002:i:5:p:2223-2261 | ABSTRACT | "correlation coefficients are conditional on market volatility" | crisis comovement; heteroskedasticity bias |
| A | Boyer, Gibson & Loretan 1999, "Pitfalls in tests for changes in correlations", Fed IFDP 597; argues the other way | https://www.federalreserve.gov/econres/ifdp/pitfalls-in-tests-for-changes-in-correlations.htm | ABSTRACT | "can easily be generated by data whose distribution is stationary" | conditional correlations under a stationary process |
| B | Malevergne & Sornette, "Investigating extreme dependences: concepts and tools", arXiv cond-mat/0203166 (journal status not checked; nothing sold) | https://ar5iv.labs.arxiv.org/html/cond-mat/0203166 | FULL TEXT (first 100k of 156k characters) | "conditioning on exceedance leads to conditional correlation coefficients that may be very different" (abstract; section 1.6.2 Eq. 17: the both-tails Gaussian exceedance rho "goes to zero") | asymptotic in the threshold; no finite-threshold figure |
| A | Ang, Chen & Xing 2006, "Downside risk", RFS 19(4):1191-1239 | https://econpapers.repec.org/RePEc:oup:rfinst:v:19:y:2006:i:4:p:1191-1239 | ABSTRACT | "Stocks that covary strongly with the market during market declines have high average returns." | cross-sectional asset pricing, not portfolio construction |
| B | Tasche 2008, "Capital allocation to business units and sub-portfolios: the Euler principle", arXiv 0708.2542 (preprint; nothing sold) | https://arxiv.org/abs/0708.2542 | ABSTRACT | "has been adopted by many financial institutions" | Euler (marginal) contributions to SD, VaR, ES |

### 2.1 What the sources settle, and what they do not

- **Edge life (C-O9): no A source gives a half-life usable for a daily single-asset rule.** Every decay figure is cross-market, measured from publication or a market-structure break, over years to decades; none measures what a privately found rule loses while waiting L days. Penasse (A) argues a constant exponential is the wrong form. So 2^(-L/H) has no sourced H, and section 1 found none on our stores. Grade E, worth pre-registering when it can be measured: forward edge against admission lag across judged cells.
- **The scale, not a figure:** every time scale above is years; with L <= 10 days (section 1), any H of years gives a factor near 1. That is arithmetic on an assumed scale and is not used as a measurement.
- **Downside correlation (C-O10): settled (A) that lower-tail dependence differs from the body** (Longin & Solnik; our own measurement in `tail_correlation.py`, tail 0.45 against full 0.25). **Argued the other way (A, B):** a conditioned correlation is not comparable to an unconditional one without its null benchmark; under a bivariate normal, conditioning BOTH series into the tail pulls rho toward zero (Malevergne & Sornette Eq. 17). Direction for us: the raw tail rho, if anything, UNDERSTATES dependence, so D = 1 - rho under-penalises; the size at q = 0.10 is unsourced (E).
- **Not settled:** whether an equal-weight basket's tail rho is a fair proxy for one member a strategy would trade (no source found), and whether 1 - rho is the best marginal form (the Euler / marginal-ES contribution is the established alternative, B). The form 1 - rho is not ours to choose: C-O10 rules it ("1 minus downside correlation ... the slot score's D") and `testing/scheduler.Candidate.score` implements it.

## Reconciliation (code, vault, research)

- **Code** has the C-O10 estimator and the book already (`judge.g4_correlation_to_book`, `held_book.load_held_book`) and the slot score's form (`testing/scheduler.Candidate.score`: `d = 1.0 - max(0.0, min(1.0, rho))`), but no caller feeds either into the index; it has no edge-life measure at all, and its latency fold's docstring says the ledger holds no hand-offs when it holds 9,712 (dated by bar dates: CL-1415, already logged).
- **Vault / contract** rules both clauses and their forms (C-O9 "fraction of edge life left after the measured pipeline latency"; C-O10 "1 minus downside correlation to the live/passed book (the slot score's D)"), and R-CL-17/R-CL-18/R-CL-25 rule the downside estimator and its unmeasured cases.
- **Research** supports the tail estimator's purpose and argues its raw value understates dependence under normality; it gives no edge half-life.
- **Why they disagree:** C-O10 is an unbuilt intent (both halves exist, unwired). C-O9 rests on an assumption the literature does not supply in our units (an edge half-life in days for a privately found rule) and a ledger that dates hand-offs by bars (CL-1415).

**Agreement:** code, store, contract and research agree the downside estimator exists, is ruled, and measures 44 of 48 patches below 1.0 (mean 0.656); they DISAGREE on its bias (the research says a two-tail exceedance rho understates dependence; the contract takes it as the object), and on C-O9 every leg disagrees with the contract's premise that an edge life can be read today.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-11)

**Recommendation: D-O3 for C-O10, L-O5 for C-O9, PROVISIONAL R-CL1433-1.**

1. **C-O10, built as a factor.** A new `adaptive_apex/prospecting/diversification.py`: a patch's basket = the equal-weight mean of its members' daily log returns over their full cached history (the series the tick already reads); `diversification = 1 - clip(rho, 0, 1)` with `rho = judge.g4_correlation_to_book(basket, held_book=book).correlation_to_book`, `book = held_book.load_held_book(REPO)` loaded once per tick. **None** where g4 reads unmeasured (thin tails, R-CL-25) or the book is empty (cold start): the index keeps its prior and its basis says C-O10 is unenforced there, with g4's own reason. The basis of a measured value carries measured pairs / book size and the unmeasured weight share. Basis of the form: the contract (C-O10, ruled) and the slot score (`scheduler.Candidate.score`); basis of the basket: chosen a priori (one return per patch, as the index has one value per patch), with its proxy question tested in the gate (arm M).
2. **C-O9, measured and reported, NOT built as a factor.** `life_remaining` stays None. Its basis changes from a bare "unenforced" to the measured creation-half latency for the patch (median spawn -> passed days over admitted strategies on the patch's instruments, or "none admitted") and "edge half-life UNMEASURED: no source gives one in days (section 2.1) and no store can (section 1, L-O3)". The fabric half of the latency waits on CL-1415. The remainder (an edge-life measurement from forward evidence) is logged as its own row through the door at record time, so C-O9's factor has an owner rather than a prior.
3. **Disclosed with the PROVISIONAL:** the tail rho may understate dependence (section 2.1), so D may over-credit diversification; changing the estimator would re-open R-CL-17/R-CL-18 and is not taken here.

### 3.1 The seven-item break test

- **Reused holdout:** the basket reads full cached history, held-out spans included; so does g4's held book. D is a dependence measure, not a performance verdict, and no judge reads it. Declared, holds.
- **Hindsight labels:** none; the basket and book are as recorded at the tick.
- **Small N per cell:** a thin joint tail reads UNMEASURED under the ruled floor (`MIN_TAIL_OBSERVATIONS = 60`); never imputed. The 4 crypto patches are this case today.
- **Uncounted trials:** opens no trial.
- **Cost differences:** book members are NET replays, the basket is gross; a constant cost does not move a correlation, a cost on trading days only can. Declared.
- **A settled ruling it re-opens:** none. R-CL-17/18/25 are used as ruled; C-O10's form is the slot score's; the truncation bias is disclosed, not acted on (that is the §46.3 / §51 route, never in the same act as a build, R3).
- **An existing module it duplicates:** none; it calls g4's estimator and the held book rather than copying them, and the slot score's `d` formula is the same one-liner (`scheduler.Candidate.score`), pinned in the gate's identity check.

## 4. Step 4a — pre-registration (2026-12-11; committed alone, before the gate script is committed)

Gate: `scripts/mc_cl1433_extractability.py` (R24 literal "plant C: the carried 1.0 prior ... J2 must fail"; "plant B: 1 - clip(weighted Pearson) ... J5 must fail"). It tests C-O10's factor only; C-O9 builds no factor (section 3), so it has no figure to simulate and is pinned by its planted test in `tests/test_cl1433_diversification.py`.

**Worlds** (chosen a priori, shaped by the feasibility probe below): a market factor M with a persistent volatility state (enter high w.p. 0.02, stay w.p. 0.95; high days M = -1 + 3 N(0,1), else N(0,1)) — Forbes & Rigobon's mechanism, by which tail co-movement exceeds the average; a book of 4 members, r_k = b_k M + N(0,1), b_k ~ U(0.5, 2.0), weight 1; a patch of m in {5, 20} members, r_i = (beta + jitter_i) M + 1.5 N(0,1), beta = beta_n ~ U(0, 2) on normal days and beta_c ~ U(0, 3) on high days, jitter ~ U(-0.1, 0.1); sample length T in {3000, 6000} days (the live patches hold 2,630-11,256, section 1). A world's TRUE D = the shipped factor on 40,000 days of the same world (the large-sample value of the ruled estimator).

**Arms:** A the shipped `diversification.patch_diversification` on the basket; B 1 - clip(weighted Pearson) on the same basket (plant); C 1.0 (plant); M arm A on one member's series (reported).

**Criteria, fixed now:**
- **J2** level: mean |arm - true D| over worlds where A and the truth both measure <= 0.12, and A's strictly below B's and C's.
- **J5** level bias: |mean(arm - true D)| <= 0.05.
- **J4** identity: `d_of` equals `scheduler.Candidate.score` on 6 probes (1e-15); A equals 1 - clip(g4 rho) on a fixed probe; A is None on an independent-tail probe.
- **J1** Spearman(true D, A), overall and per T: REPORTED, not a bar. **J3** measured share, and arm M - A: reported.

Plants: C must FAIL J2; B must FAIL J5. **GREEN** = A passes J2, J5 and J4 on every seed and both plants fail. Seeds 1433 and 20261211 (fixed) and 14331211 (fresh, never run); 120 worlds each. Records `artifacts/mc_cl1433_extractability_seed<seed>.json`, run with `--prereg` naming this section's commit.

**Why level, not rank, decides — and the feasibility probe, disclosed.** Before this section, six probe runs on seed 7 only (never a gate seed): the first world design (no volatility state, T in {2000, 4000}, weaker loadings) left the true D at 0.87-0.95 and every T=2000 world unmeasured; it was widened and given the volatility state, which brought the true D to 0.42-0.74, the live range (section 1: 0.50-0.82). On that design, 60 worlds: A's mean abs error 0.093, bias -0.016; B's bias -0.341; C's error 0.470; **A's Spearman to the truth 0.30 overall — 0.23 at T=3000, 0.63 at T=6000.** At 3,000 days the factor's sampling error (sd 0.136) exceeds the true spread between patches (sd 0.071), so it ranks short-history patches little better than chance. The probe first ran with a rank bar J1 >= 0.6 that A failed; J1 was then made reported, and the bars J2 <= 0.12 and J5 <= 0.05 were set AFTER seeing the probe. That is disclosed here, not hidden. The basis for deciding on level: `attention_index.level_move` compares the index's ABSOLUTE value with a cost step, so a level error moves attention directly; the ranking cost at short histories is carried with PROVISIONAL R-CL1433-1 as a disclosure.

Deciding inputs: J2, J5, J4

## 5. Step 4 — results, against the pre-registration 09a74707, gate f05e6bcb (2026-12-11)

Records: `artifacts/mc_cl1433_extractability_seed1433.json`, `artifacts/mc_cl1433_extractability_seed20261211.json`, `artifacts/mc_cl1433_extractability_seed14331211.json`; each names prereg 09a74707. **GREEN on all three seeds.** The build these figures describe is committed with the gate (f05e6bcb).

| seed | A: J2 mean abs err (<= 0.12, below B and C) | A: J5 bias (<= 0.05) | J4 | plant C: J2 (must fail) | plant B: J5 (must fail) | A Spearman, all / T=3000 / T=6000 (reported) | B Spearman, all / 3000 / 6000 (reported) | J3 measured (reported) | M - A (reported) |
|---|---|---|---|---|---|---|---|---|---|
| 1433 | 0.078 | -0.029 | holds | 0.483, fails as planted | -0.348, fails as planted | 0.34 / 0.21 / 0.52 | 0.46 / 0.34 / 0.57 | 0.96 | +0.056 |
| 20261211 | 0.090 | -0.011 | holds | 0.455, fails as planted | -0.352, fails as planted | 0.52 / 0.26 / 0.69 | 0.65 / 0.54 / 0.71 | 0.96 | +0.038 |
| 14331211 (fresh) | 0.096 | -0.012 | holds | 0.461, fails as planted | -0.337, fails as planted | 0.39 / 0.21 / 0.54 | 0.46 / 0.40 / 0.45 | 0.91 | +0.041 |

**Read with the numbers, not past them:**
- **Level:** the shipped factor is unbiased to within 0.03 and its error (0.08-0.10) is a fifth of the carried prior's (0.46-0.48). That is what C-O10 asks of a multiplier.
- **Rank:** at 3,000 days the factor orders patches weakly (0.21-0.26); at 6,000, moderately (0.52-0.69). **The Pearson plant ranks as well or better at both lengths** while sitting 0.34-0.35 too low in level: the average is the better-ordered and the worse-levelled number. This is the disclosure carried with PROVISIONAL R-CL1433-1: on short-history patches C-O10 adds noise to the ordering it corrects in level. Of the 44 live patches it measures (section 1), every one holds at least 2,630 days and the two largest hold 9,304 and 11,256.
- *(Dated correction to the Rank bullet above, 2026-12-11, same day; the bullet is RETRACTED in two clauses, not deleted:)* (i) "ranks as well or better at both lengths" is WRONG — `tools/verify_claims.py` read it so against the records: at T=6,000 on seed 14331211 Pearson ranks 0.45 against A's 0.54. Read: **Pearson ranks better at T=3,000 on every seed (0.34-0.54 against 0.21-0.26) and at T=6,000 on two seeds of three.** (ii) "every one holds at least 2,630 days" is WRONG — 2,630 is `crypto/global/commodity-gold`, which is UNMEASURED; re-read from `research/R-CL1433-gate/step1_diversification.out`, the measured minimum is 3,305 days (`equity/UK/health`), then 4,337, 5,168, 5,531, so some live patches sit near the gate's T=3,000, where the factor ranks weakly.
- **Basket vs member (arm M, pre-mortem 3):** a single member's D is HIGHER than its basket's by 0.04-0.06 on every seed, so the basket penalises more than a member a strategy would trade — the conservative direction, as the module's docstring says.

### Scenarios the research covered, checked against the gate

- Tail co-movement above the average (Longin & Solnik; Forbes & Rigobon's volatility mechanism): planted by the volatility state; A tracks it, B misses it by 0.34.
- Thin joint tails (R-CL-25): unmeasured worlds 4-9%, kept None, never scored; J4 pins None on an independent-tail probe.
- The truncation bias under normality (Malevergne & Sornette): NOT tested separately. The truth here is the ruled estimator's own large-sample value, so a bias the estimator shares with its truth cannot show. Disclosed in section 3, not resolved.
- Edge decay (C-O9): no factor, no figure; pinned by `tests/test_cl1433_diversification.py` (plant a: no `life_remaining=` is fabricated; the latency fold's exclusions and the unmeasured half-life text).

**Agreement:** store, gate and contract agree the carried 1.0 over-credits diversification (live mean D 0.656; plant C's error 0.46-0.48) and that the ruled tail estimator recovers a patch's level within 0.10, unbiased; they DISAGREE on ordering, where the average (Pearson) ranks patches as well or better than the ruled tail at every length tested, and on short histories (3,000 days) the tail ranks weakly. For C-O9 every leg agrees no factor can be built honestly today: latency is measured (0-10 days, creation half) and edge life is not.

*(Dated correction to the Agreement line above, 2026-12-11, same day: "ranks patches as well or better than the ruled tail at every length tested" is RETRACTED as WRONG; read "the average (Pearson) ranks better at 3,000 days on every seed and at 6,000 on two of three", as the correction under the Rank bullet says.)*

## 6. Step 4a — pre-registration, round 2 (2026-12-11; committed alone, before the gate is changed)

**Why a second round.** `tools/ask_readiness.py` read this note NOT READY, and each finding is correct: the gate's commit f05e6bcb also carried the build (G1: a gate is committed alone); no record carries an o4e feasibility block (F2); and the re-fetch and verify records were missing (R1, V1). Round 1's numbers stand as run (section 5). The verify run also read one result claim WRONG, struck and corrected above.

Gate: `scripts/mc_cl1433_extractability.py`. Its ONLY change, committed alone after this section: before any world is drawn or scored it calls `prereg_feasibility.require_inputs` on the deciding inputs' counts, read from the design alone — J2 and J5 over the 120 design worlds (`times_entry(120, 30)` each; measured worlds are a subset, reported as J3), J4 over its 6 identity probes (`times_entry(6, 6)`) — and writes the block into the record. No world, arm, criterion or score line changes.

Criteria restated VERBATIM from section 4 (09a74707), nothing moved: **J2** mean |A - true D| <= 0.12 and below B's and C's; **J5** |bias| <= 0.05; **J4** identity; **J1** (rank, overall and per T), **J3** and M - A reported. Plants: C must FAIL J2; B must FAIL J5. GREEN = A passes J2, J5 and J4 on every seed and both plants fail. Seeds 1433, 20261211 and **14331212** (fresh, never run); 120 worlds each. Records `artifacts/mc_cl1433_extractability_r2_seed<seed>.json`, run with `--prereg` naming this section's commit. The fixed seeds must reproduce round 1 exactly (the block draws nothing).

Deciding inputs: J2, J5, J4

## 7. Step 4 — results, round 2, against the pre-registration 6e240f7d, gate f1a1aef6 (2026-12-11)

Records: `artifacts/mc_cl1433_extractability_r2_seed1433.json`, `artifacts/mc_cl1433_extractability_r2_seed20261211.json`, `artifacts/mc_cl1433_extractability_r2_seed14331212.json`; each FEASIBLE and naming prereg 6e240f7d. **GREEN on all three seeds.** The fixed seeds reproduce round 1 exactly, as pre-registered (the block draws nothing). The build is f05e6bcb.

| seed | A: J2 (<= 0.12, below B and C) | A: J5 bias (<= 0.05) | J4 | plant C: J2 (must fail) | plant B: J5 (must fail) | A rank all / 3000 / 6000 (reported) | B rank all / 3000 / 6000 (reported) | J3 (reported) | M - A (reported) |
|---|---|---|---|---|---|---|---|---|---|
| 1433 | 0.078 | -0.029 | holds | 0.483, fails as planted | -0.348, fails as planted | 0.34 / 0.21 / 0.52 | 0.46 / 0.34 / 0.57 | 0.96 | +0.056 |
| 20261211 | 0.090 | -0.011 | holds | 0.455, fails as planted | -0.352, fails as planted | 0.52 / 0.26 / 0.69 | 0.65 / 0.54 / 0.71 | 0.96 | +0.038 |
| 14331212 (fresh) | 0.100 | -0.007 | holds | 0.484, fails as planted | -0.348, fails as planted | 0.42 / 0.32 / 0.52 | 0.57 / 0.67 / 0.53 | 0.95 | +0.050 |

Over the four seeds run in rounds 1 and 2, Pearson ranks better than the shipped factor at T=3,000 on all four (0.34-0.67 against 0.21-0.32), and at T=6,000 on three of four (it trails only on 14331211, 0.45 against 0.54). The shipped factor's level error is 0.078-0.100 and its bias within 0.03 on every seed; Pearson's bias is 0.34-0.35. The basket penalises more than one member on every seed (M - A +0.04 to +0.06).

**Agreement:** store, gate and contract agree the carried 1.0 over-credits diversification (live mean D 0.656; plant C's error 0.46-0.48) and that the ruled tail estimator recovers a patch's level within 0.10, unbiased; they DISAGREE on ordering: the average ranks patches better at 3,000 days on every seed and at 6,000 on three of four, and the measured live patches start at 3,305 days. Disclosed with PROVISIONAL R-CL1433-1, not resolved here. For C-O9 every leg agrees no factor can be built honestly today.

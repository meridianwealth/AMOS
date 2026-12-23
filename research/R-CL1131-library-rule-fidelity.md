# R-CL1131 — library rule fidelity, wave 2: StochRSI's entry (CL-1131), MACD's signal line (CL-1132), breakout's tie (CL-1133), and a check of rule against mechanism (CL-1295)

Cluster F67-LIBRARY-RULE-FIDELITY, hand of 2026-12-21 (batch B-2026-12-18,
Hussain "approved"), session A11, tree wt-A11. RULING-HELD on CL-1131 only:
its register row says *"whether the level form is the intended rule is an
owner ruling; engineering raises it and does not pick it"*. The ruling this
note asks is **R-CL1131-1**. CL-1132, CL-1133 and CL-1295 are eng, no ruling
(their rows), and are researched here because they share the files and the
stores. Wave 1 of this cluster is `research/R-F67-library-rule-fidelity.md`
(CL-206, CL-297), read before this one.

Measurement scripts and their output: `research/data/R-CL1131/`
(`measure_step1.py`, `ties.py`, `stoch_prop.py`, `step1_measure.json`), run
read-only against the live tree's cache
(`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`, daily files as
of 2026-12-21) with this tree's `scripts/run_specifications.py` at 35a5b886.

**Four-step: step 4 of 4**

## Route (R4)

**CL-1131.** Claim, file and quote: `scripts/run_specifications.py`
`r_stoch_rsi` enters on `if not pos and k_val < lo:` (a level), while
`data/specifications/section_e_sample_2026-08-25.json` S226 reads
*"Stochastic RSI: Stochastic-RSI oversold cross in cyclical pullbacks |
Params: StochRSI(14); oversold cross-up"* and its E9 reads `"RSI(n) < lower
with RSI(14"`, precedence `"SPEC"`, basis `"the strategy's own words"`.
- Step 1 (our cached data): `research/data/R-CL1131/step1_measure.json`, below.
- Step 2 (its own docstring): `r_stoch_rsi`'s docstring QUOTES the spec,
  *'S226 specifies "StochRSI(14), oversold cross-up"'*, and then codes a
  level. The docstring does not say the level was chosen.
- Step 3 (provenance and its scope): the creation loop's OWN hypothesis for
  the family, `scripts/loop_background.py` `KU_HYPS["stoch_rsi"]`, reads
  *"oversold cross-up as short-term reversal"*; the same file's
  `E_FIELDS["stoch_rsi"]["E9_entry"]` reads `"StochRSI(14) K < 0.2
  (oversold)"`, under the comment *"entries transcribed from each rule's own
  implementation"*. **Two owners in one file disagree (clause a), and the E9
  owner says of itself that it was copied from the code**, so it is not
  independent evidence for the level form. Every judged stoch_rsi row carries
  both in its `form` (read on the newest row of
  `data/loop_state/bg_failures.jsonl`, 2026-12-20: `E9_entry.value` "StochRSI(14)
  K < 0.2 (oversold)", basis text ending "oversold cross-up as short-term
  reversal").
- Step 4 (who consumes it): the creation judge (`SINGLE["stoch_rsi"]`), and the
  tester through `adaptive_apex/testing/t0_parity.py` `_rule_signals`
  (`fn = rs.SINGLE[family]`), which drives the paper legs S-BG-7903
  (MXNZAR.FOREX) and S-BG-14325 (MCK.US), both frozen at
  `{"n": 14, "lower": 0.2, "upper": 0.8}` in `data/tester/t0_frozen.jsonl`.
- Step 6 (the ledger): no ruling on the level form; the 2026-10-19 note on
  CL-328 records that the Section E library's false "SPEC" labels are an owner
  contradiction "never rewritten (the library is ratified)"
  (`loop_background.py` FORM_BASIS comment) — the route for E9's label.
- **The defect survives the routing.** Nothing explains it away.

**CL-1132.** Claim: `r_macd` computes `signal = sum(hist) / len(hist)`, an SMA
of the last `signal` MACD values; its docstring is silent on the signal line.
`KU_HYPS["macd"]` reads *"Appel's MACD (grade B/C practitioner): fast-slow EMA
differential above its signal marks momentum inflection"* — it attributes the
indicator to Appel and does not state the signal line's form. E9 reads
`"MACD(12,26) above signal(9)"`. Consumer: the paper leg S-BG-10924
(ATEYY.US, `{"fast": 12, "slow": 26, "signal": 9}`). Survives: the code's
choice is stated nowhere.

**CL-1133.** Claim: `r_breakout` enters on `px >= max(...)` and exits on
`px <= min(...)`. Step 3: **the code agrees with its ratified convention** —
`Strategy-Intake-Feasibility-Checklist.md` §E15a item 1 reads *"entry | close
≥ highest close of the prior N bars"* and E9 reads `"close >= 20-bar high
(E15a)"`; the same section cites as its R1 basis *"Donchian channels as
operationalised by the Turtle trading rules"*. Whether the Turtle source says
"exceeds" is step 2's question; if it does, the convention and its own cited
source disagree (clause a). Consumers: S-BG-0238 (AMD.US, paper) and S-BG-10385
(009150.KO, DEMOTED 2026-11-20 per `data/tester/stage_events.jsonl`). Survives.

**CL-1295.** Claim: nothing compares what a rule does with what its mechanism
says; `adaptive_apex/research/judge.py` `_mechanism_for` records the family's
ruled mechanism, *"Recorded, never gating"*, and
`adaptive_apex/research/edge_decay.py` `contradicts_durability_claim` has no
caller. Re-checked here: `tools/capability_inventory.py --check` "rule
fidelity", "spec drift", "formalis", "property test" each return no module;
"mechanism" returns 184 modules that use the word, none of which executes a
rule against a statement of what it should do (the family-mechanism table is
a CLASS label — `time_series`, `mech-v9` — not a behaviour). Survives.

## 1. Step 1 — each option broken alone, on our stores

### 1.1 What the stores say before any option

| Measure | Store / basis | Figure |
|---|---|---|
| StochRSI level vs cross-up, S-BG-7903 (last 3,000 daily bars, 2,748 scored) | MXNZAR_FOREX_daily.csv, `measure_step1.py` | positions agree 84.75% (last 250 bars 76.0%); entries 65 coded vs 56 cross-up; in market 26.3% vs 13.3%; 10 of the last 20 bars differ |
| same, S-BG-14325 | MCK_US_daily.csv | agree 79.18% (last 250: 77.2%); entries 116 vs 113; in market 50.0% vs 30.0%; 10 of last 20 differ |
| Where coded StochRSI entries happen | 102 daily files (every 13th, a fixed sample), last 1,500 bars, n=14 0.2/0.8, `stoch_prop.py` | 4,532 entries: 4,511 on the bar K falls THROUGH the lower line (K(i-1) ≥ 0.2 > K(i)), 21 while K was already below; **0 are a cross up**, by construction |
| MACD SMA-signal vs EMA-signal, S-BG-10924 | ATEYY_US_daily.csv | agree 92.54% (last 250: 93.6%); entries 113 vs 116; in market 50.1% vs 51.2%; 1 of last 20 differs |
| breakout `>=` vs `>`, S-BG-0238 | AMD_US_daily.csv | agree 99.93% (2 of 2,748 bars; last 250: 100%); 55 vs 55 entries |
| same, S-BG-10385 | 009150_KO_daily.csv | agree 99.49%; 62 vs 60 entries; last 250: 100% |
| breakout ties across the cache, N=20 M=10, last 2,000 bars | 1,333 daily files, `measure_step1.py` + `ties.py` | 54,965 entries under `>=`, 48,488 under `>` (11.8% fewer); 7,658 entries are exact ties, in 457 files; **5,892 (77%) are a STALE repeat (close equal to the previous close)**, 1,766 a genuine return to the high. Stale ties by class: FOREX 3,383, CC 2,176, US 321; returns: FOREX 992, US 522, CC 128 |
| Judged rows per family | `data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl`, counted 2026-12-21 | stoch_rsi 3 passes, 474 failures; macd 1, 289; breakout 4, 432 |
| Formalisation drops of "cross" | the ratified Section E sample (25 specs) | 5 spec texts say "cross" and their E9 does not: S226 (SPEC-labelled, coded wrong — this row); S171, S172 (SPEC-labelled; ALREADY caught and re-filed to `ma_crossover` by `scripts/reclassify_misfamilied.py`); S258 (Williams %R cross-up, labelled CONVENTION, honest); S240 (a false match, "across") |
| Hypotheses that say "cross" | `KU_HYPS` vs `E_FIELDS` | 4 families: ma_crossover, macd and hull_ma code a two-line STATE that equals a cross system's position; stoch_rsi alone has separate entry and exit lines, where a level and a cross give different positions |

**What the last two rows teach.** "Cross" and "level" give the SAME position
only where entry and exit are one line (a state: above or below). Where the
rule has HYSTERESIS — enter at one line, exit at another — they differ, and
only there. That is why the census finds four hypotheses that say "cross" and
one rule that drifts.

### 1.2 CL-1131 — options broken alone

| Option | What it is | Breaks, measured |
|---|---|---|
| **S-A** level stays; E9's "SPEC" recorded as an owner contradiction, `KU_HYPS` text left | the code is ruled the intent | (1) The hypothesis that the family is judged under, in its own record, says cross-up; leaving it makes every verdict a verdict on a rule nobody stated (the row's harm, unremoved). (2) Rewriting `KU_HYPS` to say "level" instead makes the hypothesis match the code — changing the stated test to fit the build, which R3 forbids. (3) It needs the owner's word, which is the ruling. |
| **S-B** cross-up in place in `r_stoch_rsi` | fix the code | (1) **Moves two live paper legs**: in market 26.3%→13.3% and 50.0%→30.0%; 10 of the last 20 bars differ on each, so a paper record accrued on one rule continues on another with no marker. (2) Judged rows carry no rule-code digest (read: the newest `bg_failures.jsonl` row's keys — `form`, `record.run_id`, `convention_version`, none of them the rule's code), so every past stoch_rsi verdict silently becomes a verdict on a rule the code no longer runs. (3) `TURNOVER_TRACE["stoch_rsi"]` pins the rule's source digest; it moves and must be re-measured (`tests/test_cl965_turnover_remeasure.py`). |
| **S-C** cross-up as a NEW entry form beside the level form, chosen by a param `entry` (absent = level); creation spawns the cross-up form from an effective date; legacy rows and frozen legs keep the level form, their E9 contradiction recorded | version the rule | (1) A param added to the family's grid changes `GRIDS`, which `config/family_conventions.yaml` calls version 1, "the book"; a later version "exists ONLY as a hand-written entry … naming Hussain's ruling". So S-C's creation half is a convention change and needs the ruling either way. (2) New params mean new candidate ids: the cross-up form's trials are NEW trials, counted (honest, but the family's trial count grows). (3) The frozen legs keep `{"n","lower","upper"}` with no `entry`, so they read the level form unchanged: measured 0 bars moved on both legs by construction. |
| **S-D** %K crosses above %D inside the oversold zone | the other reading of "oversold cross-up" | (1) Needs a %D smoothing length the spec does not state: a NEW NUMBER in a decision path (drill step 6: stop). (2) Not the audit's reading and not the docstring's; which reading Chande & Kroll meant is step 2's question. |

### 1.3 CL-1132 — options broken alone

| Option | What it is | Breaks, measured |
|---|---|---|
| **M-A** state the SMA signal in the docstring and E9, behaviour unchanged | document the choice | (1) If the stated hypothesis ("Appel's MACD") means Appel's EMA signal, documenting the SMA documents a drift rather than curing it; whether Appel's signal is an EMA is step 2's question. (2) Moves `TURNOVER_TRACE["macd"]` (the digest includes the docstring) — re-measure, no behaviour change. |
| **M-B** EMA signal in place | fix to the standard | Moves the paper leg S-BG-10924 on 7.5% of bars (1 of the last 20); same silent-restatement break as S-B for every judged macd row (1 in `data/loop_state/bg_passes.jsonl`, 289 in `bg_failures.jsonl`, counted 2026-12-21). |
| **M-C** EMA signal as a new form beside SMA | version it | Same convention-version break as S-C: a new grid key is a ruled convention. |

### 1.4 CL-1133 — options broken alone

| Option | What it is | Breaks, measured |
|---|---|---|
| **B-A** strict `>` entry in place, exit unchanged | the row's own fix | (1) Removes 6,477 of 54,965 cache entries (11.8%) — 5,892 stale and **1,766 genuine returns to the high**, so it also changes the rule on real data, not only on stale bars. (2) Contradicts §E15a's ratified text ("close ≥ highest close"); the text needs a dated correction, or the code departs from its convention. (3) The two legs: 2 of 2,748 bars on AMD (0 in the last 250), 009150.KO is demoted — the live paper effect is nil today. (4) Past breakout verdicts become verdicts on `>=`, with no code marker (as S-B). |
| **B-B** `>=` unless the close repeats the previous close | refuse only the stale tie | (1) Keeps §E15a's text whole and removes exactly the 5,892 stale ties. (2) "Equal to the previous close" is also a real event on a coarse-tick or illiquid series (an unchanged close is not always stale); the 4-decimal FX files (MXNZAR at 0.0009) repeat because of the vendor's rounding, which is a data defect, not a market one — a rule patch over a data fault. |
| **B-C** keep `>=`, document it | nothing moves | Leaves 5,892 stale-repeat entries that pay a round trip for no move — the row's harm, unremoved. |

### 1.5 CL-1295 — options broken alone

| Option | What it is | Breaks, measured |
|---|---|---|
| **C1** a behavioural property per family, written from the family's STATED hypothesis (`KU_HYPS` / spec words), run against the rule's own path; recorded, never gating | test the mechanism | (1) Measured hit power on the three drifts: the property "every entry is a cross up through `lower`" fails on 4,532 of 4,532 sampled coded entries; "every entry is a strict new high" fails on 7,658 of 54,965 cache entries. It catches what it is written for. (2) **Its blind spot is the writer's reading**: a property written from E9 (which was transcribed from the code) would pass the drifted rule. The properties must be written from the hypothesis text, not E9, and each must have a planted violation it catches. (3) A definitional choice that changes no observable event (MACD's SMA vs EMA signal) is not a property of entries at all: C1 cannot catch CL-1132's class. |
| **C2** a lexical census: spec or hypothesis words ("cross", "break", "above") against E9 | test the transcription | Measured on the 25 ratified specs: 5 hits, of which 1 is the live uncaught drift (S226), 2 were already caught another way (S171, S172), 1 is honestly labelled (S258), 1 is a false match (S240, "across"). Precision 1 in 5 on this sample; it finds transcription loss, never a coding error. |
| **C3** C1 and C2 together | both legs | Inherits both: C2's false matches need reading; C1's properties need a plant each. |
| **C4** an independent re-implementation (oracle) per family, compared position by position | the audit's method (V-207/208) | Duplicates the rules (an "existing module it duplicates" break by construction — a second copy of every rule that must be kept in step), and an oracle written from the same misreading agrees with it. |

## 2. Step 2 — research at each break, graded, quoted

Three research legs (`research-leg`, web only), 2026-12-21, one per question.
**Every quote below reached this session through a fetch tool's summariser**;
none has yet been checked byte for byte, which is what `tools/refetch_check.py`
does for this note's ask (obligation R1). Grades by addendum 411: A
peer-reviewed and replicated, B practitioner-measured and self-published by
someone selling something (named), C marketing, vendor documentation or
anecdote, E worth pre-registering. **Only sources read in FULL TEXT are used.**
Those reached only at abstract depth are listed at the end as NOT USED and
carry no weight.

| Grade | ID | Source | Seller | Depth | Quote | Bears on |
|---|---|---|---|---|---|---|
| A | T1 | Chong, T.T.-L., Ng, W.-K. & Liew, V.K.-S. (2014), "Revisiting the Performance of MACD and RSI Oscillators", *Journal of Risk and Financial Management* 7(1), 1-12, https://www.mdpi.com/1911-8074/7/1/1 | none | full text (HTML) | RSI Rule 4: *"When RSI falls below oversold zone (RSI < 30) and rises above 30 again, a buy signal is obtained."* MACD: *"The MACD is constructed based on exponential moving averages"*; the signal rule *"crosses the nine-day EMA of the MACD from below"* | S-A..S-D: a peer-reviewed test codes the OVERSOLD entry as a cross back UP, on RSI (not StochRSI). M-A..M-C: its signal line is an EMA(9). A by venue; it is the same authors' follow-up to their 2008 paper, which is not an independent replication |
| C | T2 | Fidelity Learning Center, "StochRSI", https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/stochrsi | Fidelity (a broker) | full page | *"A buy signal would be generated when StochRSI advances from oversold (below 20) to above 20."* | S-B/S-C: the cross-up reading of StochRSI, not attributed to Chande & Kroll |
| C | T3 | StockCharts ChartSchool, "StochRSI", https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/stochrsi | StockCharts (charting subscriptions) | full page | *"A move above .80 is considered overbought, while a move below .20 is considered oversold."* | Describes CONDITIONS (levels), names no entry trigger |
| C | T4 | TradingView Help, "Stochastic RSI (STOCH RSI)", https://www.tradingview.com/support/solutions/43000502333-stochastic-rsi-stoch-rsi/ | TradingView (subscriptions) | full page | *"%K ... 3 is the default"*, *"%D ... 3 is the default"* | S-D: the %K/%D pair and its 3/3 smoothing appear in a platform's implementation; nothing read ties them to Chande & Kroll |
| C | T5 | StockCharts ChartSchool, "RSI(2)" (Connors), https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2 | StockCharts | full page | *"should look for buying opportunities when 2-period RSI moves below 10"* | **ARGUES THE OTHER WAY** for S-A: buying WHILE oversold (a level) is an established practitioner convention, on RSI(2), not StochRSI |
| C | T6 | MetaTrader 5 Help, "MACD", https://www.metatrader5.com/en/terminal/help/indicators/oscillators/macd | MetaQuotes (licenses the platform) | full page | *"SIGNAL = SMA(MACD, 9)"* | **ARGUES THE OTHER WAY** for M-B: a widely used implementation builds the signal as an SMA, so the code's form has a named precedent; it is a platform convention, not Appel |
| C | T7 | eSignal help, "MACD", https://download.esignal.com/products/workstation/help/charts/studies/macd.htm | eSignal (charting software) | full page | *"A third Exponential Moving Average, MACD.EMAOSC, (the signal line) is then plotted on top of the MACD.OSC."* | M-A..M-C: vendor documentation citing Appel (1985) in its bibliography gives an EMA signal |
| C | T8 | The Original Turtles (foreword by Curtis Faith), *The Original Turtle Trading Rules* (2003), mirror https://pdfcoffee.com/turtle-rules-pdf-free.html of https://www.tradingblox.com/originalturtles/originalturtlerules.pdf | released free; the foreword says to counter a former Turtle who was selling them | full text (mirror; the official copy exceeded the fetch limit) | *"A breakout is defined as the price exceeding the high or low of a particular number of days."* *"Turtles entered positions when the price exceeded by a single tick the high or low of the preceding 20 days."* *"Turtles always traded at the breakout when it was exceeded during the day, and did not wait until the daily close"* | B-A: the source §E15a cites is STRICT (exceed by a tick). Its scope is intraday HIGH/LOW with intraday entry, not daily closes, so it does not settle a close equal to the prior close-high |
| C | T9 | TradeStation, EasyLanguage reserved word "Buy", https://help.tradestation.com/10_00/eng/tsdevhelp/elword/word/buy_reserved_word_.htm | TradeStation (brokerage and platform) | full page | *"If the stock or future trades at 50 or higher, a buy arrow is placed on the next bar at the first tick price of 50 or higher."* | **ARGUES THE OTHER WAY** for B-A: a stop order AT the channel high fills on a touch, so platform channel systems often count a tie. Order mechanics, not a close-based signal |
| A | T10 | Arnott, R., Harvey, C.R. & Markowitz, H. (2019), "A Backtesting Protocol in the Era of Machine Learning", *Journal of Financial Data Science* 1(1), 64-74, https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf | none sold; authors disclose Research Affiliates roles | full text | p.68: *"The hypothesis provides a discipline that reduces the chance of overfitting. Importantly, the hypothesis needs to have a logical foundation."* p.69: *"It is also almost always a mistake to create an economic story—a rationale to justify the findings—after the data mining has occurred."* p.72: *"It cannot be a black box."* | S-A (rewriting KU_HYPS to the code's level form is a story fitted after the verdicts) and C1 (a rule must do what its stated hypothesis says). A by venue; it is a protocol and measures nothing. **Our own notes grade it A (R-CL1112, R-CL1134, R-CL1269) and B (R-CL910 §9, R-CL941): an R4(a) contradiction between our notes, carried here, not resolved** |
| A | T11 | Claessen, K. & Hughes, J. (2000), "QuickCheck: A Lightweight Tool for Random Testing of Haskell Programs", Proc. ICFP '00, 268-279, https://www.cs.tufts.edu/comp/150FP/archive/john-hughes/quick.pdf | none | full text | §6.6: *"the errors we find are divided roughly evenly between errors in test data generators, errors in the specification, and errors in the program."* §5.1.4: *"over 95% of test cases had this property. Although QuickCheck succeeded in `verifying' every property, we can hardly consider that they were thoroughly tested."* §6.2: compare with *"a simpler, slower, but `obviously correct' version."* | C1: executable properties catch code that departs from a stated specification, and a property on a rare condition can pass vacuously. Each property therefore needs a plant it catches, and a count of how often its condition is met |
| A | T12 | Segura, S., Fraser, G., Sanchez, A.B. & Ruiz-Cortés, A. (2016), "A Survey on Metamorphic Testing", *IEEE TSE* 42(9), 805-824, https://eprints.whiterose.ac.uk/110335/1/segura16-tse.pdf | none | full text (accepted manuscript) | §4.1: *"Defining good metamorphic relations requires knowledge of the problem domain."* Citing Mayer & Guderlei: relations *"close to the implementation strategy have limited effectiveness ... good metamorphic relations are usually strongly inspired by the semantics of the program under test."* | C1: write each property from the rule's STATED meaning (the hypothesis), not from its implementation or from E9 (which was transcribed from the code) |
| B | T13 | Knight, J.C. (1986), "Detection of Faults and Software Reliability Analysis", NASA grant NAG-1-605 annual report, https://ntrs.nasa.gov/api/citations/19870002808/downloads/19870002808.pdf | unrefereed grant report; nothing sold | full text | §V: *"Comparison testing will not reveal faults that cause identical wrong outputs"*; §VIII: separate development *"is intended to eliminate the sharing of (mis)understanding"*, and *"unbiased errors do not, in general, cause independent failures."* | **ARGUES THE OTHER WAY** for C1 and C4: a check written from the same misreading shares the fault. Bounds what a property can prove |
| B | T14 | Chen, A.Y., Lopez-Lira, A. & Zimmermann, T., "Does Peer-Reviewed Research Help Predict Stock Returns?", arXiv:2212.10317v7, https://arxiv.org/pdf/2212.10317v7 | preprint; nothing sold | full text | p.3: *"Research that takes a stand on the theoretical origin of predictability shows little, if any, outperformance."* p.26: *"we cannot identify the economic mechanism behind the lack of outperformance."* | **ARGUES THE OTHER WAY** for T10: a stated mechanism does not by itself predict better post-sample. Bears on C1 only as a reason NOT to make the check gate a verdict (the CL-1295 row already says record, never gate) |
| E | T15 | NOT USED as a source: an experiment, run as this note's gate (no external locator) | — | — | — | How often a property written ONLY from the hypothesis text catches a planted spec-violating mutant of each rule, vs one written from E9. No source measures it; step 4's gate does, on our rules |

**NOT USED (abstract or secondary depth only, no weight):** Chande & Kroll
(1993), *Stocks & Commodities* V.11:5 (publisher's abstract only — **the
primary for StochRSI was not reached**); Appel (2005) and Appel (1985) (not
reached — **the primary for MACD was not reached**); Chong & Ng (2008),
*Applied Economics Letters* 15(14); Brock, Lakonishok & LeBaron (1992), *JF*
47(5) (secondary only; its comparator is not established); Lesmond, Ogden &
Trzcinka (1999), *RFS* 12(5); Bandi, Pirino & Renò (2017), *Econometrica*
85(6); Lo & MacKinlay (1990), *J. Econometrics* 45; Chen et al. (2018), *ACM
Computing Surveys* 51(1); Knight & Leveson (1986), *IEEE TSE* 12(1) (abstract
via a third-party page).

### 2.1 What the research does to each break

- **CL-1131.** No primary reached says what Chande & Kroll prescribed. The
  readings split three ways: level (T3 as a condition, T5 by analogy, the
  code), cross back up (T1 on RSI, peer-reviewed; T2 on StochRSI), and %K/%D
  (T4, a platform). **Our own record is not split: `KU_HYPS["stoch_rsi"]` and
  S226 both say cross-up**, and T10 is the reason the hypothesis governs: a
  rationale rewritten after the verdicts is a story fitted afterwards. So S-A's
  break (1)-(2) stands; S-D stays a new number with no reached source (T4 is a
  platform default). The evidence favours cross-up as the stated rule. Whether
  the level form was nonetheless intended is the owner's, which is why
  R-CL1131-1 stays a ruling.
- **CL-1132.** Every source read that names the signal form gives an EMA
  (T1, peer-reviewed; T7), except one platform (T6, SMA). The hypothesis names
  "Appel's MACD"; Appel was not reached. **M-A's break (1) is upheld in part**:
  documenting the SMA without saying it departs from the peer-reviewed form
  would document a drift as if it were a choice. M-B's break (silent
  restatement of 290 judged rows, one live leg) is untouched by research.
- **CL-1133.** The convention's own cited source is strict (T8), on intraday
  highs; the platform stop-order convention counts a touch (T9). On daily
  CLOSES, which neither source addresses, a tie with the prior close-high has
  no source on either side; our measure (step 1) is that 77% of such ties are
  a repeated close. The stale-price literature reached only at abstract depth
  (NOT USED) is not leaned on.
- **CL-1295.** T11 and T12 support C1 (executable properties, written from the
  stated meaning); T11 §5.1.4 and T13 bound it (vacuous passes; shared
  misreadings). C4 is weakened by T13 directly. T14 supports the row's own
  "record, never gate".

## 3. Step 3 — refine, and the recommendation

### 3.1 Differential (drill step 4)

Two candidate gaps, and what separates them:

- **G-1, three coding slips.** Each rule was mistyped against a clear intent;
  fixing three lines cures the class. *Against it:* the S226 drift was copied
  INTO the record (E_FIELDS' own comment: *"entries transcribed from each
  rule's own implementation"*), so the record cannot see a slip; and step 1
  found the breakout "slip" is the ratified §E15a text, not a typo.
- **G-2 (chosen), no route to change a rule without restating its past, and
  nothing that tests a rule against its stated hypothesis.** A rule's form
  lives only in code: judged rows carry no rule-code marker (step 1, S-B (2)),
  frozen legs and DERIVED re-derivations read whatever the code says today
  (`adaptive_apex/testing/averaged_position.py` `params_basis`: a row with no
  stored params is `BASIS_DERIVED`, re-derived from `GRIDS`), and the one
  statement of intent (`KU_HYPS`, spec text) is checked by nothing.
  *For it:* every fix option that edits a rule in place broke on exactly this
  in step 1 (S-B, M-B, B-A), and the drift reached 477 + 290 + 436 judged rows
  unseen.

### 3.2 Gap (drill step 5, R3)

**Missing:** (a) a way for a library rule to take a corrected FORM while every
verdict, frozen leg and re-derivation made on the old form keeps reading the
old form; (b) a check that executes each rule against a property written from
its STATED hypothesis. **Today, in their absence:** a fix either is not made
(the drift stands, as for 2.5 months on stoch_rsi) or silently restates every
past verdict and moves live paper legs; and a drift is found only by an
outside audit (V-207..209).

**What the mechanism does that the check does not require (R3):** the form
key keeps every past verdict and live leg byte-identical while the corrected
form is spawned, so a ruling on CL-1131 either way costs no restatement; and
the property table is written from the hypothesis text with a plant per
property and a vacuity count, so it catches the NEXT drift of this class, not
only these three.

### 3.3 Classification (drill step 6)

- Money, a venue order, the universe, compliance: **no** (paper legs are held
  unchanged by construction; no live order path reads these rules).
- A §51 or §46.3 amendment: **no**.
- An append-only rewrite: **no**. §E15a's breakout comparator is corrected by
  strike and dated note; the ratified Section E sample (`data/specifications/`)
  is NOT edited — its false "SPEC" label is recorded as an owner contradiction,
  the CL-328 route.
- A NEW NUMBER in a decision path: **no**. The form key's values are words.
  C1's vacuity floor is a number, but C1 records and never gates.
- **The ruling:** CL-1131's intended rule is the owner's (its row). Built
  PROVISIONAL on R-CL1131-1; the build is reversible by one grid edit.

### 3.4 Pre-mortem (drill step 7)

"It failed in a month. Why?"
1. A reader re-derived params from `GRIDS` and a live leg silently switched
   form → **gate invariant I1** enumerates every admitted row of the three
   families through `forward_params` and every frozen leg through
   `_rule_signals`, before and after.
2. The new form key changed a station's member keys and a forward station no
   longer reproduces → I1 covers station rows (`StationUnreproducible` is a
   failure).
3. A property passed vacuously on a rare condition (T11 §5.1.4) → I4, a
   condition count per property, UNEXERCISED below the floor.
4. The properties were written from E9 and pass the drifted rule (T12, T13) →
   each property quotes its hypothesis text, and I3 requires it to fail its
   planted mutant on every seed.
5. `TURNOVER_TRACE` moved and the cl965 test went red for every peer → the
   build re-measures with its own script and re-pins in the same commit.

### 3.5 Reconciliation (drill step 9)

- **Code** runs a level entry, an SMA signal, and a tie entry.
- **Vault and record** say: S226 and `KU_HYPS` say cross-up (ratified sample,
  2026-08-25); §E15a says `≥` (ratified), citing Turtle; `KU_HYPS` says
  "Appel's MACD" with no signal form.
- **Research** says: the peer-reviewed form of an oversold entry is a cross
  back up (T1, on RSI) and of the signal line an EMA (T1); the Turtle source is
  strict (T8). Practitioner conventions exist for each coded form (T5 level,
  T6 SMA, T9 touch).
- **Why they disagree:** (i) an **unbuilt intent** — S226's cross-up was
  stated and never coded; (ii) a **stale document** — E_FIELDS' E9 was
  transcribed from the code, so it records the code, not the intent; (iii) for
  breakout, the convention transcribed "exceeds" as `≥` on closes, a reading
  of an intraday rule its source does not address. No literature assumption
  has been overturned here.
- **Reconciled picture:** for stoch_rsi and breakout the record's own stated
  hypothesis/source and the research agree against the code; for MACD the
  record is silent and the research favours EMA, with a named SMA precedent.

### 3.6 The recommendation, and its reason

**One mechanism, three uses, and a check. All behaviour on past verdicts and
live legs unchanged.**

1. **Rule forms (CL-1131, CL-1133).** `r_stoch_rsi` reads
   `p.get("entry", "level")`; `"cross_up"` enters only on the bar K crosses up
   through `lower` (K(i-1) < lower ≤ K(i)). `r_breakout` reads
   `p.get("tie", "enter")`; `"strict"` enters only on `px > max(...)`. **The
   default is the legacy form**, so every frozen leg (`t0_frozen.jsonl` params
   carry no key) and every stored judged param reads unchanged. `GRIDS` and
   each family's candidate gain the corrected form (`entry: "cross_up"`,
   `tie: "strict"`), so new spawns run the stated rule as NEW candidates with
   NEW trial ids, counted. `E_FIELDS` E9 states the corrected forms;
   `FORM_BASIS` records, per family, an owner contradiction naming the legacy
   form, the commit and the date (the CL-328 route), so every pre-cutover row
   names the rule it was judged on. §E15a gets a dated note striking `≥` for
   `>` on entry, citing T8.
   - **Reason:** of the step-1 options this alone keeps S-B's and B-A's fix
     while removing their measured breaks (two live legs moved; 477 and 436
     verdicts restated). It does not re-open a settled ruling (none exists on
     either form), and the provisional half (CL-1131) reverts by one grid edit.
   - **Not adopted:** S-A (leaves the stated hypothesis unrun, or rewrites it
     after the verdicts — T10); S-D (a %D length is a new number with no
     reached source); B-B (patches a vendor rounding fault inside a rule, and
     keeps a tie the cited source does not count); M-B and M-C (see 2).
2. **MACD (CL-1132), M-A refined.** Behaviour unchanged. The docstring and E9
   state the signal line IS an SMA of the last `signal` MACD values, that this
   is a platform convention (T6) and NOT the EMA form of the peer-reviewed test
   (T1) or, as reported, of Appel (not reached); `FORM_BASIS["macd"]` carries
   that as an owner contradiction against `KU_HYPS`' "Appel's MACD".
   - **Reason:** the row is eng/no ruling and its audit disposition is
     NO_ACTION beyond the statement. Switching moves a live leg (7.5% of bars)
     with no ruling to stand on; the form key from 1 is available if the owner
     later wants the EMA form, at no restatement.
3. **Mechanism check (CL-1295), C1 refined.** A new module,
   `adaptive_apex/research/rule_mechanism.py`, holds one executable property
   per covered family. Each property quotes the words it is written from, never
   E9: `KU_HYPS` where the family has one (stoch_rsi, ma_crossover,
   bollinger_squeeze), else the ratified §E15a convention's text and its cited
   source (breakout, rsi_reversion, ma_cross, whose `KU_HYPS` entry is None,
   read 2026-12-21). Each carries a planted mutant that
   must violate it, and counts how often its condition was met. A runner
   (`scripts/run_rule_mechanism.py`) executes each family's live
   `SINGLE` rule at its candidate params on deterministic seeded series and
   appends one row per family to `data/research/rule_mechanism.jsonl`:
   PASS, FAIL or UNEXERCISED. **It records and never gates** (row CL-1295;
   T14). First coverage: stoch_rsi (cross-up), breakout (strict new high),
   rsi_reversion, ma_cross, ma_crossover, bollinger_squeeze. MACD's signal form
   is a definition, not an observable entry event, so C1 cannot test it: a
   stated limit, named in the module.
   - **Reason:** T11 and T12 (A) support executable properties written from the
     stated meaning; T11 §5.1.4 and T13 bound them, and the plant and the
     vacuity count are the bounds' answer. C2 is dropped: precision 1 in 5 on
     the ratified sample and blind to coding errors. C4 is dropped: it
     duplicates every rule, and T13 says a copy shares the misreading.
   - **Criterion pooling, fixed here before any prediction:** every invariant
     of the gate is scored PER family and PER seed; nothing is pooled.

## 1a. Step 1 — a break found after step 3, measured on the stores (supersedes 3.6's claim that frozen legs "read unchanged")

Found while designing step 4's invariant I1. Section 3.6 said every frozen leg
reads the legacy form because `t0_frozen.jsonl` params carry no form key. That
holds for `t0_parity._rule_signals` on frozen params, and **it is false for the
live paper path.**

- `scripts/loop_bars.py` `decide` (the broker-bar decision) calls
  `_rule_signals(family, forward_params(dict(row)), series)`, and
  `adaptive_apex/testing/holder_restatement.py` calls `forward_params(s)` per
  registry row.
- Measured 2026-12-21 with `averaged_position.params_basis` on
  `data/tester/registry.jsonl`: **all 5 registry rows of the three families
  (S-BG-7903, S-BG-14325, S-BG-10924, S-BG-0238, S-BG-10385) read
  `BASIS_DERIVED`** — *"re-derived from family, instrument and interval — a
  row admitted before the store"* — and `forward_params` returns exactly the
  family candidate (`{'n': 14, 'lower': 0.2, 'upper': 0.8}`,
  `{'N': 20, 'M': 10}`, `{'fast': 12, 'slow': 26, 'signal': 9}`).

| Option | Break, measured |
|---|---|
| **3.6 item 1 as written** (candidate gains `entry: "cross_up"` / `tie: "strict"`) | **Switches all 5 live paper legs to the new form** on their next broker bar, through `forward_params`' DERIVED branch — exactly S-B's and B-A's break (1), which the option claimed to remove. Not adoptable as written. |
| **Q — a re-derivation is pinned to the rule form in force when the row was admitted.** A table `RULE_FORMS = {family: {key, legacy, form, effective}}`; `derived_params` (the DERIVED branch) adds `key: legacy` for a row whose admission date (`verified_on`, read on every registry row above) is before `effective`, else `key: form`. Stored and station params are untouched and read legacy by the rule's default. | (1) A row with no readable admission date: must REFUSE, never guess (the module's own *"Never a guess"* in `loop_bars.decide`); counted by the gate. Measured: 5 of 5 rows carry `verified_on`. (2) Pins by DATE, the `convention_as_of(on=...)` precedent in the same module; a row admitted on the cutover day itself takes the new form, so `effective` is the first day after the build lands. (3) Adds one reader of `verified_on` to the forward path; the gate must hold every DERIVED row's path byte-identical. |
| **P — the new form in the sweep only, the candidate left legacy** | The candidate stops being a member of its own grid's form: `family_convention.convention()` reads the candidate as the family's convention, so the convention and every spawned member would disagree on the rule. Not adoptable. |

## 3a. Step 3 — refined after section 1a (supersedes 3.6 item 1's "frozen legs read unchanged"; items 2 and 3 stand)

**Recommendation, item 1 refined: rule forms with Q.** Everything in 3.6 item
1 stands (the `entry` / `tie` keys, legacy defaults, the corrected forms in
`GRIDS` and the candidate, E9, the FORM_BASIS contradictions, the §E15a note),
plus one module that pins every RE-DERIVATION to the form in force when the
row was admitted:

- `adaptive_apex/research/rule_forms.py`: `RULE_FORMS = {"stoch_rsi": {"key":
  "entry", "legacy": "level", "form": "cross_up", "effective": D},
  "breakout": {"key": "tie", "legacy": "enter", "form": "strict",
  "effective": D}}`, D = the first day after the build lands (chosen a
  priori: a row verified on the landing day was judged on the old code).
- `pin(family, params, row)`: a row with a `strategy_id` and a `verified_on`
  before D gets `key: legacy` written explicitly; on or after D, `key: form`.
  A row with a `strategy_id` and no `verified_on` REFUSES
  (`RuleFormUnpinned`), never guesses. A dict with no `strategy_id` is an
  intake question about what would be traded NOW (`pit_replay`,
  `forward_separation` pass `{"family", "instrument", "interval"}`) and gets
  the current form.
- `legacy_grid(family, grid)`: the grid with the form key removed from every
  member and duplicates dropped, so a station judged before D re-derives its
  members from the grid it was judged on (`station_spec` matches member keys,
  which carry no form key).
- `averaged_position.derived_params` calls `pin` on the candidate path and
  hands `station_spec` the legacy grid for a pre-D row. Stored params and
  frozen params are not touched: they carry no form key and the rule's default
  is the legacy form.

**Reason it beats 3.6 as written:** 1a measured that 3.6 switches all 5 live
legs; Q holds them by the same dated-version logic the module already uses for
conventions (`convention_as_of(on=...)`), and P breaks the convention. **Its
cost:** one more reader of `verified_on` on the forward path, held by gate
invariant I1 over every admitted row of the two families.

## 4. Step 4 — pre-registration (written and committed before the gate exists or runs)

**Gate:** `scripts/mc_f67_rule_forms.py`, committed ALONE after this section,
with a module-level `R24` literal, then run, then its results committed
separately. It PROTOTYPES the recommendation (3.6 items 1-3 as refined by 3a)
inside the gate process — patched `GRIDS`, wrapped rules, the `pin` and
`legacy_grid` functions, the six properties — and changes no repository code.

**Seeds:** fixed, 20 seeds 20261221 to 20261240; fresh, one seed = the run day
as YYYYMMDD. A failure on any seed is RED, and the seed count is not raised
after a RED.

**Synthetic series (chosen a priori):** per seed, 1,500 daily closes of a
geometric random walk (daily sigma 2%) with alternating 120-bar
mean-reverting and trending stretches, so both oscillator extremes and new
highs occur; then a STALE-PLANT copy in which 5% of bars (seeded positions)
repeat the previous close for 1 to 3 bars.

**Invariants — scored PER family and PER seed (I2-I4) or PER row (I1), zero
tolerance, nothing pooled (fixed in 3.6):**

- **I1, live and judged rows held (real stores, not seeded).** For every row of
  stoch_rsi, breakout and macd in `data/tester/registry.jsonl` and
  `data/loop_state/bg_passes.jsonl` (live tree, read-only): under the
  prototype with D = 2026-12-22, `forward_params` returns the baseline's
  params plus, at most, the explicit legacy form key; and `_rule_signals` on
  the row's cached daily series (last 3,000 bars) gives a position path
  identical to the baseline's on every bar. A station row must re-derive
  without `StationUnreproducible`.
- **I2, the corrected forms do what they say.** On every seed: every
  `entry: "cross_up"` entry is a bar with K(i-1) < lower ≤ K(i); every
  `tie: "strict"` entry has close > the prior N-bar max; on the stale-plant
  series no strict entry falls on a repeated close.
- **I3, each property catches its plant and passes its twin.** For each of the
  six covered families, on every seed: the property FAILS its planted mutant
  (stoch_rsi: the legacy level rule; breakout: the `>=` rule; rsi_reversion,
  ma_cross, ma_crossover, bollinger_squeeze: a mutant that inverts or drops the
  stated trigger) and PASSES the rule as the build would ship it. **RED plant:**
  a property that passes its mutant on any seed is vacuous.
- **I4, no vacuous pass.** Each property's condition (the bars it inspects) is
  met at least 5 times per seed (chosen a priori: fewer than 5 cannot tell a
  rule from a coin), else UNEXERCISED, which fails I4.
- **I5, the two other doors of `pin`.** A dict with no `strategy_id` derives
  the corrected form; a dict with a `strategy_id` and no `verified_on` raises
  `RuleFormUnpinned`.

**What would refute the design:** I1 failing on any row (Q does not hold the
live legs: drop it and re-plan, never widen the tolerance); I3's mutant
passing (the property is vacuous: fix the property, record that, never weaken
the plant); I2 failing (the form code is wrong).

**Then check it misses no scenario the research covered:** T8's intraday-high
scope (not simulated: a stated limit, closes only), T5's level convention
(kept reachable as the legacy form), T6's SMA (unchanged), T11 §5.1.4 (I4),
T13 (I3's plants are written from the hypothesis words, and a shared misreading
remains a stated limit).

The simulation leg is declared on its own line with the results, once the gate exists in the tree (the commit route refuses a declared leg whose file is absent).

**Agreement:** before the simulation, the record's stated hypothesis or cited source and the graded research AGREE against the code for stoch_rsi (cross-up: KU_HYPS, S226, T1, T2) and breakout (strict: T8); they DISAGREE for MACD (the record names no signal form, T1 and T7 give an EMA, T6 an SMA), which is why MACD's behaviour is left unchanged; our own measurement (step 1) agrees with the audit's figures in direction and size (StochRSI 79-85% agreement vs the audit's 82.2-92.5%; MACD 92.5% vs 92.5-94.8%). The simulation leg's agreement is stated with its results.

**Not changed by the gate or the build:** no threshold, no check, no gate, no
candidate NUMBER, no KC4 rule; the ratified Section E sample is not edited.

## 4a. Step 4 — pre-registration amended BEFORE any run (supersedes 3a's "a `verified_on`" as pin's only date; invariants, seeds and refutation unchanged)

Read on the store while writing the gate, before any gate code ran: the
newest `data/loop_state/bg_passes.jsonl` row carries `run_on` (its judged
date) and no `verified_on`; tester registry rows carry `verified_on`. As
pre-registered, `pin` would REFUSE every bg_passes row and I1 would fail on a
date field, not on the design. **Amended:** a row's form date is its
`verified_on`, else its `run_on`; a row with a `strategy_id` and neither
REFUSES. Both are the date the row's rule was last judged or admitted, so a
row dated before D keeps the legacy form. Nothing else changes, and no result
has been seen.

## 4b. Step 4 — pre-registration amended again BEFORE any run, gate `scripts/mc_f67_rule_forms.py` (adds a plant series; invariants, seeds and refutation unchanged)

Reasoned from the rule's mechanics while writing the gate, before any gate
code ran: under `>=`, a tie ENTRY needs the position flat while the close
equals the prior N-bar max, and a 1-3-bar repeat right after a new high finds
the position already long. So section 4's stale plant almost never makes the
`>=` mutant enter on a tie, and I3's breakout plant could pass for want of a
tie, not for a vacuous property. Step 1's own measure says where cache ties
come from: coarse-tick series (MXNZAR.FOREX at 0.0009; 3,383 FOREX stale
ties). **Added:** a COARSE-TICK plant copy of each seed's series, closes
rounded to steps of 1% of the series' first close (chosen a priori to give
long flat runs, as in the 4-decimal FX files). I2's strict check and I3's
breakout plant run on the stale AND coarse-tick copies; every other family
and invariant runs on the plain and stale copies as pre-registered. The I3
RED rule is unchanged: the property must FAIL the `>=` mutant on every seed.

## 5. Results of the pre-registered gate (pre-registration f579c036, amended fd95cbc6 and cb57e510; gate d11b17df, seeds written as a literal at a6f10c97)

**Simulation leg:** scripts/mc_f67_rule_forms.py

First run on d11b17df; the commit route then refused the gate's `R24` (its fixed seeds were spelled `list(range(...))`), so a6f10c97 writes the same 20 seeds out, alone, with no behaviour change, and the gate was RE-RUN on a6f10c97: exit 1, the same verdict, and the record reproduced BYTE-IDENTICAL (`cmp` against the first run's copy).

Run 2026-12-21 on 21 seeds (20261221-20261240 fixed, 20261221 fresh = the run
day), record `artifacts/gates/r_cl1131_1_rule_forms_2026-12-21.json`, exit 1.
**Outcome: FAIL — I4 fails for bollinger_squeeze; every other invariant
passes.**

| Invariant | Result |
|---|---|
| I1, live rows held | **PASS, 13 of 13 rows**: 5 `data/tester/registry.jsonl` rows (S-BG-0238, S-BG-10385, S-BG-10924, S-BG-14325, S-BG-7903) and 8 `data/loop_state/bg_passes.jsonl` rows (adds S-BG-0835, S-BG-1673, S-BG-17971); params identical and every position identical on each row's last 3,000 cached daily bars |
| I2, corrected forms | **PASS, 21 of 21 seeds**: every cross_up entry a cross up, every strict entry above the prior max, 0 strict entries on a repeated close |
| I3, plant caught and twin passes | **PASS, 6 of 6 families on 21 of 21 seeds**. Fewest plant violations on a seed: stoch_rsi 45, rsi_reversion 7, ma_cross 1,248, ma_crossover 1,248, bollinger_squeeze 15; breakout's `>=` plant 12-27 on the coarse-tick copy and **0-1 on the stale copy** — 4b's a-priori reasoning held: a 1-3-bar repeat almost never makes `>=` enter on a tie |
| I4, condition met ≥ 5 | **FAIL for bollinger_squeeze on 4 of 21 seeds** (20261224, 20261233, 20261234, 20261236: 4 entries on one copy each); passes for the other five families (fewest: stoch_rsi 44, breakout 26, rsi_reversion 7, ma_cross 428, ma_crossover 485) |
| I5, pin's other doors | **PASS**: an intake question derives `entry: "cross_up"`; an admitted row with no date raises `RuleFormUnpinned` |

**Reported, not scored, and a limit of this gate:** the `params_hold` column
was called with `frozen=` the derived params rather than the T0 frozen record,
so it reads "frozen None" on every row, base and prototype alike; it says
nothing about T1 holds. The build's own test reads `params_hold` against the
real frozen record instead.

**What the FAIL decides (drop what cannot be made honest; never widen the
floor or add seeds after a RED):** the bollinger_squeeze property is NOT in
the first coverage. Its condition (a squeeze break) is too rare on the
pre-registered series to tell the rule from a coin on 4 seeds in 21, so a PASS
from it would be the vacuous pass T11 §5.1.4 warns of. The runner covers five
families: stoch_rsi, breakout, rsi_reversion, ma_cross, ma_crossover;
bollinger_squeeze is listed in the module as NOT COVERED, with this result as
the reason. Everything else in 3.6 and 3a is built as recommended.

**Scenario check (section 4's list):** T8's intraday-high scope is not
simulated (closes only, a stated limit); T5's level form stays reachable as
the legacy form; T6's SMA is unchanged; T11 §5.1.4 is I4, and it bit;
T13's shared misreading stays a stated limit (each plant is written from the
hypothesis words, which a misreading of those words would share).

**Agreement:** the three legs AGREE that the corrected forms do what their
stated hypothesis or cited source says (research T1, T2, T8; the record's
KU_HYPS and S226; the simulation's I2 and I3), and that the dated pin holds
every live and judged row unchanged (simulation I1 on 13 rows; step 1's
measure of what moving them would cost). They DISAGREE in two places, carried
as stated limits: for MACD the record names no signal form while the research
gives an EMA and one platform an SMA, so MACD's behaviour is not changed; and
for bollinger_squeeze the simulation could not exercise the property often
enough, so the check does not cover it.

## 3b. Step 3 — refined at build, after two breaks found on the record (2026-12-21, session A11; supersedes 3.6 item 1's edit of `GRIDS` and 3a's `rule_forms.py`; the rule forms, the MACD statement and the check stand)

Section 14's break test was run again against the record as the build began.
Two of its items broke the recommendation as 3.6 and 3a wrote it.

- **A settled ruling it re-opens.** `config/family_conventions.yaml` reads
  *"Version 1 of every family is the book: `scripts/run_specifications.py`
  GRIDS ... A later version exists ONLY as a hand-written entry below, naming
  Hussain's ruling on that one convention"*. This is addendum 1075 (iv), which
  says a proposal *"CHANGES NOTHING until he rules on that one convention"*.
  3.6 added the corrected forms to `GRIDS` and its candidate. That rewrites
  version 1 in place, outside the ruled route. **The same holds for breakout**,
  which section 3.3 read as eng: `tie: "strict"` in its candidate is a
  convention change, so CL-1133's corrected form also waits on a ruling.
- **An existing module it duplicates.** 3a's `RULE_FORMS = {..., "effective":
  D}` and `pin` re-implement `averaged_position.convention_as_of(on=...)`,
  which already versions a convention by its `effective` date (CL-663). The
  break 1a measured is in that module's FORWARD caller.
  `forward_params` called `derived_params` with no `on`, so a row admitted
  before the store re-derived from the NEWEST version. Today there is no
  version, so nothing has moved. But the first ruled version of any family
  would have switched every such live leg.

**The build, refined:**

1. The rule forms, as 3.6: `r_stoch_rsi` `entry` ("level" by default,
   "cross_up") and `r_breakout` `tie` ("enter" by default, "strict"). An
   unknown form value raises; it is never read as legacy. `GRIDS` is NOT
   edited, so version 1 stays the book.
2. `forward_params` passes `on = averaged_position.admitted_on(row)`: the
   row's `judged_on`, else its `verified_on`, else its `run_on`. A dict with no
   `strategy_id` (an intake question) reads the newest version. An admitted row
   with no date also reads the newest version, exactly as before. *(Built
   2026-12-21 after the focused set:)* the refusal 3a and I5 pre-registered is
   NOT built. CL-663's own plant
   (`tests/test_cl663_params_provenance.py::test_plant_the_fallback_reads_the_ruled_convention_version`)
   pins that an undated admitted row reads the ruled version, so refusing would
   re-open a settled behaviour. Every real row carries a date (5 of 5 registry
   legs `verified_on`, every pass row `run_on`), so the refusal would guard a
   path no real row takes. It is dropped as a fix that cannot be made honest
   without re-opening a ruling, and is stated here as a limit.
   This applies to every family, which is CL-663's own rule (*"a version whose
   effective date is after `on` was not what the judge ran"*) applied where it
   was missing.
3. `E_FIELDS` is not edited, because its E9 still describes what runs.
   `FORM_BASIS` records an owner contradiction for stoch_rsi, breakout and
   macd. §E15a carries a dated note.
4. `adaptive_apex/research/rule_mechanism.py` and `scripts/run_rule_mechanism.py`
   cover five families, as section 5 decided. The runner checks each family at
   the convention in force on its `--run-on`. **Until the ruling, it records
   stoch_rsi and breakout as FAIL**, because the drift stays visible.
5. `TURNOVER_TRACE` is re-pinned for breakout, macd and stoch_rsi. Each
   re-measured SAME with `scripts/measure_turnover_table.py`, recorded in
   `artifacts/cl1131_turnover/remeasure_2026-12-21.json`.

**What the ruling would do (a PROPOSAL; nothing is written yet).** If
R-CL1131-1 is ruled yes, the act is two NEW hand-written entries, which the
file does not hold today (its `versions` is empty). Each would set `effective`
to the day after the ruling, so a row admitted before it keeps the legacy form
through item 2. The proposed entries are: for stoch_rsi, version 2 with the
book's candidate and four grid members each plus `entry: cross_up`; for
breakout, version 2 with the book's candidate and eleven grid members each plus
`tie: strict`; each with `ruling: ADD-n` and `effective` as above.

Declining either leaves the book, with its contradiction recorded and its
check reading FAIL.

**What still holds from the gate.** I2, I3 and I4 tested the same rule
forms and the same properties, and their results stand. I1 and I5 tested the
prototype pin. The build's own tests show the same two things on the pin as
built (`tests/test_cl1131_rule_forms.py`):
- with a planted version 2 for both families, all four live legs of stoch_rsi
  and breakout re-derive their pre-version params;
- a row admitted on the effective day reads the new form, an intake question
  reads the newest version, and so does an undated admitted row, as CL-663
  pins. ~~an undated admitted row refuses~~ *(struck 2026-12-21: not built,
  see item 2)*.
- The focused set also found three things, now fixed. The mechanism runner
  stepped rules on the whole series, so `run_rule` now hands each bar F199's
  `StepView`. The gate `scripts/mc_f67_rule_forms.py` had been red on
  `tests/test_cl699_hermetic_aux.py` since d11b17df, and is now declared
  price-only there. `tests/test_f92_candidate_basis.py` pinned stoch_rsi with
  no contradiction, and is edited by function identity: still no
  candidate-label contradiction, and now one entry-form contradiction.
Same params give the same positions, so I1's path equality follows.

### Break test F67-LIBRARY-RULE-FIDELITY#1
- attack the check's own claim :: `py -3.14 research/data/R-CL1131/bt_callers.py` (output `research/data/R-CL1131/bt_callers.txt`). Every runtime caller of a derivation either goes through `forward_params`, which is now pinned, or passes its own `on` (`intake.py:452`, `pit_replay.py:788`, `forward_separation.py:379`), so no path re-derives an admitted row from the newest version.
- include files I did not write :: `py -3.14 -m pytest tests/test_cl663_params_provenance.py tests/test_cl671_scoped_convention.py tests/test_cl847_holds_after_admission.py tests/test_f102_averaged_trading.py tests/test_cl965_turnover_remeasure.py tests/test_f88_creation_form.py tests/test_f92_candidate_basis.py -q`. These are the peers' pins on the pinned module, the trace and the form record, and they are in the focused set.
- vary the world size :: `research/data/R-CL1131/bt_world_size.txt`. At 400 bars, breakout read VACUOUS on a seed, but its plant was silent only because there were too few entries. **Caught in test.** It is fixed in `rule_mechanism.check_seed`: too little to judge now reads UNEXERCISED first. The output after the fix is `research/data/R-CL1131/bt_world_size_after.txt`, and `tests/test_cl1131_rule_forms.py::test_plant_a_short_series_reads_unexercised_never_vacuous` pins it.
- try the obvious fix and show it is wrong :: `py -3.14 research/data/R-CL1131/bt_obvious_fix.py` (output `research/data/R-CL1131/bt_obvious_fix.txt`). Editing the book in place, as 3.6 wrote it, moves 4 of the 5 live legs.
- run it where I did not write the tests :: `tests/test_cl1131_rule_forms.py` run in a `git archive` export of the base ba8c79d2, outside this tree, with the new module copied in: 11 failed, 22 passed (33 collected; in this tree 33 of 33 pass). Every failure is a plant on the forms or the pin, and no twin fails. The module is new, so all of its tests fail by absence on the true base.
- reproduce on the unchanged code first :: `git archive --format=tar ba8c79d23 adaptive_apex scripts config`, the same export, at commit ba8c79d23. On that code, `test_plant_a_ruled_version_does_not_move_a_leg_admitted_before_it` fails for all four stoch_rsi and breakout legs, which reproduces 1a's break on the unchanged code.
- walk it on the AST, not on a string :: `research/data/R-CL1131/bt_callers.py` walks `ast.Call` nodes, not text. The trace re-pin uses `turnover_basis.rule_trace`, which hashes the AST.

RULINGS: R-CL1131-1 (CL-1131's intended rule) is the only one, raised by
this note; it is not answered here. Since section 3b, it also covers
CL-1133's strict tie: both corrected forms reach a spawn only as ruled
convention versions (addendum 1075 (iv)).

*Dated note, 2026-12-23 (session A11; raised by amos-assistant from A13's CL-1524 collision census, `research/data/R-CL1524/collision_census_2026-12-23.txt`; checked by reading this note's own run record and `scripts/mc_f67_rule_forms.py` lines 43-44 and 459):* **the 2026-12-21 run had NO fresh leg.** The gate's fresh seed is the run day as YYYYMMDD and its fixed seeds are 20261221-20261240, so on every run day from 2026-12-21 to 2026-12-31 the "fresh" seed is one of the fixed seeds. The run recorded above as "21 seeds (... 20261221 fresh = the run day)" ran fixed seed 20261221 twice: **20 distinct seeds, not 21, and no fresh seed.** Every "21 of 21" in the results table reads "20 distinct of 20". The verdict is not moved by this (FAIL on I4 for bollinger_squeeze stands, on fixed seeds 20261224, 20261233, 20261234, 20261236), but no figure from a run of this gate dated 2026-12-21 to 2026-12-31 may be cited as fresh-seed evidence. The seed list is pre-registered, so it is NOT changed here. The repair, if this gate is run again, is a fresh seed outside the fixed range (for example the run day x 100), made and disclosed as a deviation from the pre-registration in its own dated note before that run.

## 3c. The ruling applied (2026-12-23, session A1; R-CL1131-1 RULED by Hussain, ledger addendum 1926)

**The ruling.** Hussain, 2026-12-23: *"yes to all provisionals which have been through th four step method"*. Addendum 1926 names R-CL1131-1 in the segment the register reads, "confirmed as built, addendum 1815". **The reading taken here:** section 3b's ask was the two version-2 entries ("If R-CL1131-1 is ruled yes, the act is two NEW hand-written entries"), and this note is READY, so a yes to the provisional is a yes to them. Addendum 1923 excludes R-CL859-1 because "the built option is not the recommendation". R-CL1131-1 is not such a case: the build and the recommendation are the same route. The act reverts by deleting the two entries.

**The gap (R3), named before the build.** Two things were missing.
- `config/family_conventions.yaml` held `versions: {}`. So every spawn still ran the level entry and the tie, and `scripts/run_rule_mechanism.py` read both families FAIL.
- `loop_background.form_record`, written on every judged row, takes E9 from `E_FIELDS` and the owner contradiction from `FORM_BASIS`, and both describe the BOOK. A row run on the ruled form would have recorded the legacy rule as its rule and a contradiction the ruling had settled. That is CL-1131's own defect (a formalisation recording a rule other than the one run) reproduced in the record.

**Built.**
1. Two hand-written entries in `config/family_conventions.yaml`, exactly section 3b's drafts:
   - version 2, the book's candidate and every grid member plus `entry: cross_up` (stoch_rsi, 4 members) or `tie: strict` (breakout, 11 members);
   - `ruling: ADD-1926`, `effective: '2026-12-24'` (the day after the ruling, chosen in 3b so that a row admitted before it keeps the legacy form through `averaged_position.admitted_on`).
   - No number moves. R1: every value is the book's own.
2. `loop_background.RULED_FORMS` and `ruled_form`. A candidate carrying the exact (family, key, value) a ruling named records that form's E9, quoting its owner, and no owner contradiction. `E_FIELDS` and `FORM_BASIS` are unchanged, because rows judged on the book still exist.
   - What this does that the check does not require: the record states what ran for any row on a ruled form, and only the exact ruled value is read as ruled. The legacy value, an absent key or another family's key reads the book (guard test).

**Measured on this tree (derived from data).**
- Turnover of the ruled candidates, by `turnover_basis.flips_per_bar` on each entry's own basis:
  - stoch_rsi (live cache, 6 names, 45,356 bars): 0.074291 → 0.073869 flips/bar, −0.6%;
  - breakout (frozen ETF basket, 24,000 bars): 0.047833 → 0.047583, −0.5%.
  - Both are inside the table's own stated data drift (R-CL955 E3 D1, 2.64% a year). So `TURNOVER` and `TURNOVER_TRACE` are NOT re-pinned. They are keyed to the book candidate (`stale_traces` reads `GRIDS`), stated here as a limit.
- The mechanism check at `--run-on 2026-12-24`, seed 20261221: stoch_rsi and breakout read version 2, PASS (`tests/test_cl1131_ruled_versions.py`).
- The five live legs (S-BG-0238, -7903, -10385, -10924, -14325) re-derive the same params under the live record as under none.

**Break test (the seven items, on this act).**
- Reused holdout: none. No figure is fitted.
- Hindsight labels: none. Both forms are the owners' own words, written before any data: S226 (2026-08-25) and the Turtle rules E15a cites.
- Small N per cell: not applicable. No per-cell figure is produced.
- Uncounted trials: none. The ruled candidates carry a key the book lacks, so `family_convention.key_of` differs and a spawn is a new trial id.
- Cost differences: the turnover above. Cost per trade is unchanged.
- A settled ruling it re-opens: none.
  - Addendum 1075 (iv)'s route is followed: a hand-written entry naming the ruling.
  - CL-663's undated-row behaviour is untouched.
  - CL-671's scope merge applies, and neither family is scoped.
- An existing module it duplicates: none. `creation_form` has no version-aware statement (grep `convention|version` in `adaptive_apex/research/creation_form.py`: only its own FORM_VERSION).

**Found while routing, logged, not built.** The creation loop spawns on the NEWEST version whatever its `effective` date:
- `family_convention.convention` takes `entries[-1]`;
- `scripts/loop_background.py:2855` passes no `run_on`;
- the forward and the check honour the date.

It is drafted at `research/data/R-CL1131/fault_draft_spawn_effective.json` for F17-CREATION-FEEDBACK-CIRCUIT (K05). Rows admitted since CL-663 store their judged params, so no live leg moves. A release adopted before 2026-12-24 would spawn version 2 a day early.

**Agreement:** the three legs agree. The code now runs what the owners' words state (S226, the Turtle rules), the vault's ruled route is followed (addendum 1075 (iv), ADD-1926), and the measured cost of the switch is within the turnover table's own drift. They DISAGREE in one place, logged and not resolved here: on which day a ruled version applies, creation and the forward read the record differently.

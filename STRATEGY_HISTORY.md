# Phase 0 Pre-Registration — v4 Crash-Protection (SMA-50 Long/Cash Regime Allocation)

**Status:** **SUPERSEDED** — v4 withdrawn pre-test 2026-07-28, see Decision Record 01 (§13).
*(Corrected in place from "DRAFT — not frozen"; original wording preserved in this note.)*
**Date drafted:** 2026-06-09.
**Authorship:** Claude drafted the scaffold and the mechanical sections (rule mechanics,
benchmark, kill criteria, multiple-comparisons bar, data plan). **Meridian owns Section 4
(Mechanism & Counterparty) and ratifies the kill thresholds in Section 6.** The document is
not frozen — and v4 is not eligible to test — until both are done (see freeze block, §12).

The purpose of this document is to commit *what* will be tested, *how*, and *what result
kills it* — **before any clean validation data is touched.** Anything decided after looking
at the validation data is in-sample optimisation, not a test.

---

## 1. Purpose

Test whether a long/cash regime allocation that exits to cash below a 50-day moving average
delivers better risk-adjusted return than simply holding — i.e. whether the "crash-protection"
property observed on BTC is a real, repeatable edge or was path-luck.

This is the first candidate after three kills (v1, v2, v3) and one diagnostic illustration
(SMA-50 on BTC). It is **attempt #4+** at finding edge — see §7.

---

## 2. The Frozen Rule (exact specification)

- **Instrument basis:** daily spot bars. One decision per daily close. Spot-only, long-only,
  no leverage, no shorting (Sharia).
- **Indicator:** `SMA_50(t)` = simple mean of the 50 most recent daily closes, through and
  including close of day *t*.
- **Target state for day *t+1*:** `LONG` if `close(t) > SMA_50(t)`; otherwise `FLAT` (cash).
- **Comparison is strict** (`>`). On exact equality → `FLAT`.
- **Execution / lookahead safety:** the decision at `close(t)` uses only data up to `close(t)`.
  The chosen state is held over day *t+1*, and day *t+1*'s close-to-close return is attributed
  to it. No intrabar logic.
- **Cash leg:** quote currency, **0% return** (no interest — Sharia, and conservative).
- **Position size:** binary — 100% allocated in `LONG`, 0% in `FLAT`. No sizing,
  no conviction-weighting. (Sizing is a later layer and is explicitly **out of scope** for v4
  validation; v4 tests the raw allocation rule only.)
- **Transaction cost:** charged on every state change. One change = one market order =
  **40 bps** (measured per-side taker, Kraken). A full `FLAT→LONG→FLAT` cycle = **80 bps**
  round-trip. The figure is the centralised measured cost in config — not re-typed here.
- **Filters:** none. Exactly one parameter (the 50-day lookback), committed at **50**. Frozen.

---

## 3. Why 50 — and why BTC cannot validate this

The 50-day lookback was chosen by **eyeballing BTC daily candles over roughly 2023–2026**.
It was not derived from data and not swept. That is acceptable as a *hypothesis source* — but
it means **BTC over any window overlapping the eyeball period is in-sample and contaminated.**

**Consequence (hard rule):** BTC is the hypothesis generator only. It **cannot** serve as a
validation asset for v4. Validation must run on assets/periods the eye never trained on —
ETH in Phase 1, the remaining qualifying coins in Phase 2.

---

## 4. Mechanism & Counterparty — **ANSWERED 2026-07-28 from the Strategy Library**

> Per the v2 lesson, this section is not Claude's to fill. A Claude-proposed hypothesis was
> the documented mistake in v2. A blank or a hand-wave here means **v4 is not ready to test.**

**How the authorship rule is satisfied.** The answers below are **transcribed**, not
originated. Source: `Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`, entry **MAF01 · v1.7 —
"Price-vs-MA Regime Gate (crash-protection)"** (row 225), assessed 2026-07-20/21 by five
blind LLM judges under prompt MP-2.0 / rubric RB-1.0, with desk-side Claude permanently
recused from judging. Every claim below carries its source field or judge ID. Nothing here
is Claude's proposal.

**Read the answers before reading the verdict.** They are the reason v4 was withdrawn
(§13), not a justification written after the decision.

---

**Q1 — Mechanism.** Why should "exit to cash when price is below its 50-day average" produce
better return-per-drawdown than holding? State the behavioural or structural reason.

> **Answer (transcribed).** The structural claim is that a price-above-MA gate avoids
> *persistent* declines — it does not predict a crash, it exits after one is underway and
> stays out while it continues. The payoff is truncation of the left tail, not superior
> return. Panel scores on negative-skew/short-vol payoff are correspondingly high (0.70,
> 0.70, 0.50, 0.90, 0.50), confirming the mechanism is understood as tail-truncation.
>
> **The mechanism is judged real but generic.** Plausibility scores: 0.67, 0.70, 0.50,
> 0.60, 0.30 (mean 0.55). JUDGE_A: *"A price-above-MA gate plausibly avoids persistent
> declines, but it is generic trend timing and supplied crypto history is contradictory."*
> JUDGE_D: *"a standard risk-off tool that truncates tail risk, its standalone alpha is
> questionable and it failed crypto baseline tests."*
>
> **Load-bearing caveat.** Factor-spanning scores (0.05, 0.30, 0.20, 0.30, 0.10 — mean 0.19,
> confidence to 0.93) mean the panel judges this **beta, not alpha**. The mechanism exists;
> it does not represent an independent return stream.

**Q2 — Counterparty.** When the rule sells on the cross-down and rebuys on the cross-up, who
is on the other side of those trades, and why do they persistently take the losing side?

> **Answer (transcribed) — and the panel does not agree.** Library col Q states:
> *"Counterparty — counter-trend traders [under-reactors / disposition-biased holders +
> late trend-chasers]. Countermove — ride the move they under-react to; trail out as late
> chasers pile in."* The behavioural claim is the disposition effect: holders under-react
> to bad news and hold losers too long, and late chasers supply the exit.
>
> **The five judges split three ways on whether we are paid, taking, or racing:**
>
> | Judge | Edge type | Stated counterparty |
> |---|---|---|
> | A | **paid** | contrarian and constrained holders fund trend protection during persistent declines |
> | B | **taken** | trend-following / hedge-fund crowd provides insurance against sell-offs |
> | C | **taken** | counter-trend traders providing liquidity during trend continuations |
> | D | **paid** | long investors seeking tail insurance during prolonged contractions |
> | E | **raced** | signal is widely known and competed |
>
> **This is the weakest answer in the section.** *Paid* means a premium is collected;
> *taken* means liquidity is consumed; *raced* means competing against others on the same
> signal. These imply different edges, different capacity limits and different decay rates.
> A mechanism whose assessors cannot agree which of the three applies does not have a
> counterparty story — it has three incompatible ones, and no basis to choose.

**Q3 — Crowding.** Trend-following / crisis alpha is a known, published phenomenon already
harvested by managed-futures funds. Given that, why is any edge left for a retail spot-only
long/cash version, and why isn't it arbed away?

> **Answer (transcribed): no satisfactory answer exists, and this is the finding that
> withdrew v4.** Redundancy / marginal-novelty scores: **0.04, 0.25, 0.10, 0.15, 0.10**
> (mean 0.13) at confidence up to **0.95** — the most confident and most unanimous judgment
> in the entire record for this strategy.
>
> JUDGE_E, directly on the question: *"Trend gates are widely used; any protection is priced
> in."* JUDGE_C: *"Price-versus-moving-average gates are simplistic and often fail to
> protect against crashes, as noted."*
>
> **No judge offered a reason why edge would remain for a retail spot-only version.** The
> question was put to five independent assessors and returned nothing. That is not a low
> score to be argued with — it is the absence of an answer.

**Q4 — Mechanism-level falsification.** State the observation that would convince you the
mechanism is *absent* — independent of the statistical kill criteria in §6.

> **Answer (transcribed).** The mechanism is absent if **whipsaw cost in range-bound
> conditions exceeds crash-avoidance benefit across a full cycle.** This is structural, not
> statistical: it says the gate's exits are noise rather than signal, and it is observable
> without reference to KC1–KC5.
>
> All five judges independently named this as the largest threat:
> A — *"whipsaws can sell lows and rebuy highs during volatile range-bound markets"*;
> B — *"reduce drawdowns but also cap upside; may underperform buy-and-hold over full
> cycles"*; C — *"lagging indicators will result in buying high and selling low during
> volatile reversals"*; D — *"chronic whipsawing around the moving average during extended
> sideways or choppy markets"*.
>
> **Concrete falsifying observation:** over a window containing both a ≥30% drawdown and an
> extended sideways regime, decompose the gate's P&L into crash-avoided and whipsaw-lost.
> If whipsaw loss ≥ crash-avoidance gain net of the 80bps round trip, the mechanism is
> absent regardless of the headline ratio.
>
> **The panel's stated flip conditions** (what would change their verdict) are recorded as
> the reciprocal test: crash reduction surviving costs, lagged signals **and nearby MA
> lengths** (A); risk-adjusted improvement across multiple asset classes and regimes (B);
> drawdown reduction versus unconditional holding (C); positive out-of-sample results in any
> liquid multi-asset universe (E).
>
> **JUDGE_D raised a specification defect rather than a falsification**, and it is the
> sharpest observation in the record: *"Specification of whether this is an overlay to an
> existing portfolio or evaluated solely as an independent trend-following asset."* §5 above
> benchmarks v4 standalone against buy-and-hold. If the mechanism is a protective **overlay**,
> that is the wrong test, and both a pass and a fail under it would be uninformative.

---

**Section verdict.** Q1 is answered and the mechanism is real but generic and judged beta
rather than alpha. Q2 has three mutually incompatible answers. Q3 has no answer. Q4 is
answered, and Q4's own answer identifies that §5's benchmark may not test the right thing.

**A pre-registration whose mechanism section reads like this is not ready to test.** Per the
rule at the head of this section, that is the intended outcome of asking the questions
honestly — see §13.

---

## 5. Benchmark

- **Comparator:** buy-and-hold of the same asset over the same window. B&H pays one entry
  cost (negligible amortised) and is otherwise cost-free; v4 pays cost on every switch. This
  is the honest, hard comparison — the passive option is nearly free.
- **Primary metric:** return-per-max-drawdown = `total_return / |max_drawdown|`, computed on
  the **equity curve**, net of cost.
- **Secondary metric:** total net return.

Note: a result *within noise* of buy-and-hold is a **fail**, not a pass. In the SMA-50 split
test, the eyeballed 2023–2026 window produced a tie (3.44 vs 3.43) — that outcome would fail.

---

## 6. Pre-Committed Kill Criteria — *[ PROPOSED: ratify or adjust before freeze ]*

§6 ratified and generalized, 29/07/2026. Operator (Hussain) ratifies the thresholds below as proposed, with the original v4/ETH-specific wording replaced by general terms so this section governs any future candidate and validator asset without requiring a rewrite each time. Original v4/ETH text preserved above for the record; this entry is the governing version going forward.

- **KC1** (primary, Phase 1): net of cost, the candidate's return-per-maxDD must be ≥ 1.25× the buy-and-hold comparator's, on whichever asset serves as that phase's validator. Within ±25% or below = FAIL (a tie is a fail).
 
- **KC2** (raw-return floor): the candidate's net total return must be ≥ 50% of the comparator's net total return.

- **KC3** (single-episode robustness): remove the single largest drawdown-avoidance episode; if the candidate's return-per-maxDD then falls below the comparator's, FAIL.

- **KC4** (multiple-comparisons haircut): the KC1 margin must survive deflation for the number of ideas tried so far (§7's ledger count, never reset). Clearing only the naive bar = FAIL.

- **KC5** (cross-asset, Phase 2): the candidate must clear KC1 on a majority of qualifying crash-inclusive assets, with correlated assets down-weighted as fewer than one independent vote each.

Applies to the next candidate the library queue surfaces, and every one after it — not to v4 specifically, which is withdrawn and will not be tested against these criteria.

---

## 7. Multiple-Comparisons Ledger

Rules tested in the edge search so far:

1. v1 — trend_breakout (killed)
2. v2 — mean_reversion (killed)
3. v3 — SMA-200 regime allocation (killed)
4. SMA-50 on BTC (diagnostic illustration; in-sample)
5. **v4 — this candidate**

Commitment: this count is **never reset**. Every additional rule tried raises the bar the
next winner must clear. The KC1 margin is read against this count, not against a single
isolated test.

---

## 8. Data Plan

- **Phase 1 validator:** ETH — the cleanest long, crash-inclusive second asset, and **not**
  the eyeball source.
- **Phase 2 universe:** qualifying top-10 coins by history length. Flag SOL / AVAX / and other
  late listings as **too young for the 2018 and 2022 crashes** → weak tests, recorded as such.
- **Source:** Binance daily **spot** OHLCV, full history (BTC/ETH from 2017; alts from listing).
- **Granularity:** daily. Justified — the signal is a 50-*day* average; finer data adds noise
  and overfitting surface, not signal.
- **Integrity gate (every series, before any committed run):** re-pull the missing **Nov-2025**
  month in the BTC archive; verify no missing days, monotonic timestamps, no zero or duplicate
  bars. A series that fails integrity is not used.
- **Sharia screen:** Meridian screens the nine alts (business activity + financial ratios;
  exclude interest-/staking-yield-bearing or screen-failing tokens) **before** they enter the
  universe. *(Corrected in place 2026-07-30: read "non-compliant tokens". A screen produces
  a screening result, not a compliance ruling — no authority has ruled on any of these. Per
  ARCH-06's ratified screened/compliant claim split, §6's sweep list.)*

---

## 9. Falsification & Kill Handling

Any KC failure → v4 is **killed**, logged in `STRATEGY_HISTORY.md` with the measured numbers
(no vague language), and the project returns to the B-vs-C fork (new owned hypothesis, or stop).

**Banned:** "if we had used 45 / 55 it would have worked." That is in-sample optimisation, not
learning. Record what was committed and what happened.

---

## 10. Standing Discipline (restated)

- Parameters committed before measurement; no in-sample optimisation.
- Validation only on clean, held-out assets; **BTC is contaminated** and is generator-only.
- Costs measured, not assumed (80 bps round-trip, centralised in config).
- Full file contents when sharing code, not diffs. One thing at a time; one commit per phase.

---

## 11. Implementation Note (built only *after* this doc is frozen)

v4 becomes a **registered strategy** defined once against the system's strategy interface; the
new allocation-eval path in `strategy_testing/` consumes that one definition plus the
centralised cost model. **No re-implementation in throwaway scripts** — that is the drift bug
this is designed to remove. Backtests run through Apex, reproducibly. Walk-forward and the
parameter sweeper stay out until Phase 3.

---

## 12. Freeze Block

v4 is eligible to test only when all three are signed and dated:

- [ ] **Rule frozen** (§2) — date: ____________
- [ ] **Mechanism & counterparty committed by Meridian** (§4) — date: ____________
- [ ] **Kill thresholds ratified** (§6) — date: ____________

Until all three are checked, status remains **DRAFT** and no clean validation data is touched.

---
---

# DECISION RECORD 01 — v4 withdrawn pre-test; library adopted as selection process

**Date:** 2026-07-28
**Ruled by:** Hussain
**Status of this record:** appended. Sections 1–12 above are preserved verbatim as the
record of what was proposed on 2026-06-09 and are **not** edited. The Status line at the
head of this document has been corrected in place from *"DRAFT — not frozen"* to
*"SUPERSEDED"*, per the standing rule that entries are corrected in place where genuinely
wrong and never rewritten wholesale.

---

## 13. v4 is WITHDRAWN, not killed

**Withdrawn** — retired before testing, on evidence that did not require touching clean
validation data. This is distinct from **killed**, which means tested against a
pre-registered criterion and failed. v1, v2 and v3 were killed. v4 was never run against
ETH or any other validation asset.

The distinction is load-bearing for §7 — see §15.

### The evidence

The Adaptive Apex Strategy Library (`Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx`,
pre-screen complete 2026-07-21) contains v4's mechanism as an independently specified entry:

**MAF01 · v1.7 — "Price-vs-MA Regime Gate (crash-protection)"**
*Hold only when price is above the MA (crash-protection regime gate).*

It was assessed by five blind LLM judges under prompt version MP-2.0, rubric RB-1.0, with
desk-side Claude permanently recused from judging.

| Measure | Result |
|---|---|
| Aggregated verdict (col T) | **reject — 3/5** |
| Backtest priority (col V) | **P166 of 244** |
| Control flag (col W) | **control** — sampled from rejects to test whether rejections were correct |
| Spec note (col B) | *"History: Contradicted — crypto trend gates ran negative in your tests"* |

Per-dimension panel scores, all five judges:

| Dimension | Scores | Reading |
|---|---|---|
| Redundancy / marginal novelty | 0.04, 0.25, 0.10, 0.15, 0.10 | Near-unanimous at high confidence (to 0.95): **not novel** |
| Factor-spanning (alpha-vs-beta) | 0.05, 0.30, 0.20, 0.30, 0.10 | **Beta, not alpha** — does not span existing factors |
| Not-contradicted vs history | 0.48, 0.40, 0.30, 0.45, 0.15 | All below 0.5: **history contradicts it** |
| Mechanism plausibility | 0.67, 0.70, 0.50, 0.60, 0.30 | Plausible but generic |

### Why this is decisive rather than merely discouraging

**The conviction score is a trap and was read correctly.** Column R shows 0.92, which reads
as high conviction. It is a *family percentile*: raw score 0.468, ranked within a family of
13 defensive strategies. It is the best of a weak family, not a strong candidate.

**The crowding question (§4 Q3) is answered, and answered against v4.** Judge E: *"Trend
gates are widely used; any protection is priced in."* The novelty scores above are the
quantified version of the same finding.

**The counterparty question (§4 Q2) has no settled answer.** The panel split on edge type:
two judges say *paid*, two say *taken*, one says *raced*. A mechanism whose own assessors
cannot agree whether it collects a premium, takes liquidity, or races a crowded signal does
not have a counterparty story — it has three incompatible ones.

**A better version of the same hypothesis is already queued.** S096 · v1.7 — **Faber
Tactical Asset Allocation** — is the published, documented form of "hold when above the
moving average". It ranks **P14, slot verdict, and is in wave 1.** Testing MAF01 as well
would spend a comparison on a redundant, worse-pedigreed instance of a hypothesis already
under test.

**The parameter differs from what §2 froze.** The library entry specifies ~200d; §2 above
commits to SMA-50. Judge A's flip condition requires robustness across *"nearby MA
lengths"* — so the two are not interchangeable, and neither has been shown robust to the
other.

---

## 14. §4 is answered — and the answers are the withdrawal reason

§4 above was **filled on 2026-07-28** by transcription from the library, not left blank.
This matters for the record: the four questions were put, answered from an independent
five-judge assessment, and the answers are what withdrew v4. The sequence was
question → answer → withdrawal, not withdrawal → justification.

Summary of what §4 now contains:

- **Q1 Mechanism** — a price-above-MA gate plausibly avoids persistent declines, but is
  generic trend timing (panel plausibility 0.30–0.70).
- **Q2 Counterparty** — contested. Library col Q: *counter-trend traders — under-reactors
  and disposition-biased holders, plus late trend-chasers; countermove is to ride the move
  they under-react to and trail out as chasers pile in.* Panel split paid / taken / raced,
  2 / 2 / 1.
- **Q3 Crowding** — no satisfactory answer exists. Novelty 0.04–0.25 at confidence to 0.95.
- **Q4 Falsification** — five flip conditions were supplied by the panel. The sharpest is
  Judge D's, which is a specification defect rather than a falsification: *"whether this is
  an overlay to an existing portfolio or evaluated solely as an independent trend-following
  asset."* §5 above benchmarks v4 standalone against buy-and-hold, which may be the wrong
  test for a protective overlay.

This satisfies the §4 authorship rule. The mechanism material originates from the blind
panel and the library's own fields, not from Claude, and it is recorded as evidence for a
withdrawal rather than as a hypothesis for a test.

---

## 15. Multiple-comparisons treatment — a decision requiring ratification

§7 commits that the comparisons count is never reset. The question this withdrawal raises:
**does v4 consume a comparison?**

**Proposed treatment: no.** Multiple-comparisons bias arises from selecting on *observed
results*. v4 was never run against validation data, so no result was observed and no
selection occurred. The SMA-50 look at BTC that generated the hypothesis is already counted
as ledger entry 4 and remains counted.

Revised ledger:

1. v1 — trend_breakout — **killed**
2. v2 — mean_reversion — **killed**
3. v3 — SMA-200 regime allocation — **killed**
4. SMA-50 on BTC — diagnostic illustration, in-sample — **counted**
5. v4 — SMA-50 long/cash — **WITHDRAWN, untested against clean data — consumes no comparison**

**This is a proposal, not a settled fact.** The conservative alternative is to count it
anyway. Ratify one or the other; do not leave it ambiguous, because the next candidate's
deflation bar depends on the answer.

> Ratified by: Hussain  Date: 29/07/2026
> Treatment chosen:  ☑ v4 consumes no comparison

---

## 16. Governing selection process from this point

**Candidate selection is no longer ad hoc. It is the library's pre-screen output.**

The library screened 244 strategies against five blind judges (1,220 judgments), producing
56 slot / 107 review / 81 reject and a pre-registered backtest priority queue. Its grading
contract was **signed before the ranking existed**: k=20, null = random-shuffle ordering,
control rate 10%, and outcomes landing only in the Post-test sheet with n-trials Bonferroni,
out-of-sample and deflated t-statistics, PBO, and net-versus-gross gap.

That contract **supersedes the KC1–KC5 structure in §6 above** for library-sourced
candidates. §6 was written for a single candidate tested in isolation; the library tests a
queue with its own multiple-comparisons treatment, which is stricter and already
pre-registered.

§§2, 5, 9, 10 and 11 above remain in force as standing discipline: parameters committed
before measurement, clean held-out validation only, measured costs from config, no
re-implementation in throwaway scripts, and the ban on *"if we had used 45 instead"*
reasoning.

### Correction to §16, appended 29/07/2026 — the governing contract's cited parameters could not be located

The text above states the library's grading contract *"supersedes the KC1–KC5 structure in
§6 above... its own multiple-comparisons treatment, which is stricter and already
pre-registered,"* citing k=20, null = random-shuffle ordering, and control rate 10%.

On inspection: **control rate 10% is independently confirmed** — the Strategy scorecard's
`control_flag` column and its README (row 81, col 23) both describe a seeded 10% draw of
rejects sent to backtest as controls, and MAF01's own row shows this mechanism executed
(seed 20260721). **The k=20 and null-model parameters are not locatable in any workbook
sheet**, and the document referred to as their source (the workbook's README calls it "the
Bible," v1.7) could not be found.

A pre-registration that cannot be produced carries no more weight than no pre-registration —
the whole reason §6's KC1–KC5 are load-bearing in this programme is that they exist in
writing, dated, before any result. **§16 is therefore corrected: the library's control-flag
mechanism is a real, demonstrated safeguard against meta-survivorship bias and may inform
future candidate screening. It does not supersede §6.** §6's KC1–KC5 (ratified and
generalized above) remain the only pre-registered kill criteria in this programme that can
be shown to have existed before any result, and govern any future candidate — library-sourced
or otherwise — until a locatable, dated multiple-comparisons contract replaces them.

If the source document is later found, this correction should be revisited against its
actual text, not reversed on the strength of the claim alone.

### Second correction to §16, appended 2026-07-29

The prior correction's claim that the k=20/null-model/control parameters were "not
locatable in any workbook sheet" is **factually wrong**. They exist verbatim in the
Strategy scorecard sheet's **W1 cell comment**, owner-signed 2026-07-21, referencing
"locked decision 8 / defect 5.6." That "not locatable" language is **struck**; the
parameters are real and dated.

However, read in full, W1's contract validates the **screening panel's own ranking
accuracy** against a random-shuffle null (k=20 as a grading checkpoint on the pre-screen
itself, not a scoring rule for an individual candidate) — a materially different
function from §6's KC1–KC5, which judge a **tested candidate's own measured performance
net of cost**. The two are complementary, not substitutable. **W1 does not supersede §6**
— not for the reason originally given (unlocatable), and not for the reason now available
(the two govern different questions). §6 remains the sole governing kill-criteria
authority for any tested candidate. No change to open items #20 or #24 — both rest on
this conclusion, which stands.

---

## 17. Sequencing constraint — wave 1 is not runnable at current scope

Verified against the library workbook, 2026-07-28. Of the 20 wave-1 strategies:

| | Count |
|---|---|
| Pass the mandate gate (long-only, spot, no leverage, no shorting) | **20 of 20** |
| Crypto spot | **1 of 20** (P18 · S267, and its data gate reads *"Review — intraday/multi-venue"*) |
| Equities, multi-asset, commodities, index/ETF | 19 of 20 |
| Data gate requiring external feed procurement | 8 of 20 |

Apex trades BTC-USD on Kraken. **Wave 1 cannot be executed against Apex's current data.**

The constraint is data, not compliance — every wave-1 strategy is structurally compatible
with the mandate. The library's own Module 3 (market data system: pre-register symbols,
venue, granularity, windows, gap and split conventions **before any fetch**) is therefore a
hard predecessor to any wave-1 backtest.

**This independently confirms the Milestone 0 finding.** M0 measured that BTC-USD alone
gives effective breadth 1.00 and requires roughly 30 years of evidence at Sharpe 0.3 — that
single-instrument scope is structurally insufficient, and that breadth is the only
legitimate lever (ARCH-06 §43, G6-2). The library, screening on entirely different criteria,
independently ranked a multi-asset universe as carrying nearly all the testable value. Two
methods, one conclusion.

---

## 18. Revised freeze block

The §12 freeze block is **void** — it gated v4, which is withdrawn. Replaced by:

- [x] **v4 withdrawn** (§13) — date: 2026-07-28
- [x] **Multiple-comparisons treatment ratified** (§15) — date: 29/07/2026
- [x] **§16 corrected — does not supersede §6** (governing contract's cited parameters not
      locatable; control-flag mechanism confirmed but does not on its own supersede §6; see
      correction appended to §16 above) — date: 29/07/2026
- [x] **§6 ratified and generalized** — KC1–KC5 confirmed as the sole governing,
      pre-registered kill-criteria authority for any future candidate — date: 29/07/2026
- [ ] **Module 1 complete** — 64 family disputes ruled, R and V recomputed — date: __________
- [x] **Module 1 complete — CORRECTED WORDING, 2026-07-29** — 64 family disputes ruled
      (20 reclassified · S047 held · 43 unchanged), **R recomputed** on the
      within-family/post-move basis; **V deferred to open item #26**, to be recomputed
      once together with #25's tie-handling fix — date: 2026-07-29
      *(supersedes the line above, which asserted "R and V recomputed"; V was not
      recomputed, by deliberate decision — see #26)*
- [ ] **Module 3 complete** — market data system spec signed, data validated — date: __________

**Module 3's spec now exists as its own document**, vault-held at
`05-build/Module-3-market-data-spec.md` (not repo-tracked, per the standing repo/vault
split — this is methodology, not evidentiary record). Status as of 2026-07-29: scope
phasing, adjustment convention, universe methodology, and stress-regime windows are
ratified (4 of 6). **Vendor sample-pull verification (EODHD, CSI Data) is not yet
complete — Module 3 itself is not complete, and this line should not be checked until
the vendor checks land.**

No backtest of any library candidate begins until the last two are signed. Until then the
strategy programme status is **AWAITING DATA INFRASTRUCTURE**, which is a real state, not a
stall: nothing in the Stage-1 governance build depends on it.

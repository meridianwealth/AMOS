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

## 6. Pre-Committed Kill Criteria — ~~*[ PROPOSED: ratify or adjust before freeze ]*~~ **RATIFIED**

*Heading corrected 2026-09-24 (open item #29a, raised by the 2026-07-29 M13 re-audit). The `PROPOSED` marker was struck, not deleted, per this file's append-only rule. It had stood for two months after ratification, and the ratification is recorded on the very next line — so a reader arriving at §6 directly read a proposal while the line beneath it said otherwise. §18's checked box (line 526) reads "§6 ratified and generalized — KC1–KC5 confirmed as the sole governing" authority.*

*Checked at the same time and NOT a defect: §12's unchecked box `[ ] Kill thresholds ratified (§6)` stands, because DR01 voided the §12 freeze block entirely and §18 replaces it. That box is in a void section and must not be "fixed".*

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
- [x] **Module 3 complete — SIGNED, scope ruled, 2026-08-05** — ruling by Hussain:
      **the EODHD-verified scope satisfies this line**, with CSI Data/S049's deferral
      recorded rather than counted as met. This resolves the open question §19 raised
      and deliberately left undecided ("Read as 'the 11 non-commodity wave-1 rows have
      a verified data source' — the condition this build's stated scope actually needs
      — it is met as of this entry. Read as 'every vendor in the original handover,
      including CSI' — it is not... a programme-status call, not an engineering one").
      The first reading governs. Evidence: §19's live sample-pull verification
      (Lehman/JCP/AAPL, all read as passes against actual returned data).
      **CSI Data / S049 remains deliberately deferred, not silently absorbed** — it is
      not covered by this signature and S049 cannot be treated as data-ready.
      *(Supersedes the unchecked line above, same convention as the Module 1 pair.)*
      — date: 2026-08-05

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

---

## 19. Module 3 — EODHD sample-pull verification, logged 2026-07-31

**Appends to §18 — the `[ ] Module 3 complete` line above is not edited in
place; this section is the evidence that line's own text said must exist
before it can be checked.** Per the 2026-07-30 addendum to
`Module-3-market-data-spec.md` (vault), the EODHD paid tier ("EOD Historical
Data — All World") was purchased 2026-07-30 and CSI Data/S049 was
deliberately deferred, not pending — logged in full there, not repeated
here. Logged here, not in the vault, per the repo/vault split above (§18's
own text calls this line's target "evidentiary record") — the addendum's
own suggested location (`Module-3-market-data-spec.md` §4a) both conflicts
with that split and does not actually exist as a located section in any
copy of that document found; flagged rather than invented.

Ran `scripts/eodhd_sample_pull_verification.py` against the live paid-tier
key, 2026-07-31. Startup connectivity smoke test passed. Actual returned
data, not a summary:

### Lehman Brothers (LEH.US), 2007-01-01 .. 2008-12-31 — delisted-security coverage

431 bars returned. First 5:

| date | close | adjusted_close |
|---|---|---|
| 2007-01-03 | 78.63 | 78.63 |
| 2007-01-04 | 76.84 | 76.84 |
| 2007-01-05 | 76.74 | 76.74 |
| 2007-01-08 | 78.18 | 78.18 |
| 2007-01-09 | 78.24 | 78.24 |

Last 5 (data ends here — consistent with the real 2008-09-15 Chapter 11
filing, not a vendor gap):

| date | close | adjusted_close |
|---|---|---|
| 2008-09-11 | 4.22 | 4.22 |
| 2008-09-12 | 3.65 | 3.65 |
| 2008-09-15 | 0.21 | 0.21 |
| 2008-09-16 | 0.30 | 0.30 |
| 2008-09-17 | 0.13 | 0.13 |

**Read: PASS.** Real price history through the actual collapse, not empty/absent.

### J.C. Penney (JCP.US), 2019-01-01 .. 2020-12-31 — delisted-security coverage

347 bars returned. First 5:

| date | close | adjusted_close |
|---|---|---|
| 2019-01-02 | 1.14 | 1.14 |
| 2019-01-03 | 1.06 | 1.06 |
| 2019-01-04 | 1.10 | 1.10 |
| 2019-01-07 | 1.28 | 1.28 |
| 2019-01-08 | 1.21 | 1.21 |

Last 5 (data ends here — consistent with the real May 2020 bankruptcy filing):

| date | close | adjusted_close |
|---|---|---|
| 2020-05-12 | 0.1989 | 0.1989 |
| 2020-05-13 | 0.2228 | 0.2228 |
| 2020-05-14 | 0.1949 | 0.1949 |
| 2020-05-15 | 0.2363 | 0.2363 |
| 2020-05-18 | 0.1819 | 0.1819 |

**Read: PASS.** Real price history through the actual bankruptcy, not empty/absent.

### AAPL.US, 2020-08-01 .. 2020-09-15 — adjusted-close scaling sanity check

31 bars returned (full range logged, not excerpted — small enough to log
whole). Corporate actions returned in range: 1 split (2020-08-31, factor
4.0), 1 dividend (2020-08-07, $0.205).

| date | close | adjusted_close |
|---|---|---|
| 2020-08-03 | 435.75 | 105.4763 |
| 2020-08-04 | 438.66 | 106.1807 |
| 2020-08-05 | 440.25 | 106.5656 |
| 2020-08-06 | 455.61 | 110.2836 |
| 2020-08-07 | 444.45 | 107.7762 |
| 2020-08-10 | 450.91 | 109.3427 |
| 2020-08-11 | 437.50 | 106.0909 |
| 2020-08-12 | 452.04 | 109.6167 |
| 2020-08-13 | 460.04 | 111.5567 |
| 2020-08-14 | 459.63 | 111.4572 |
| 2020-08-17 | 458.43 | 111.1663 |
| 2020-08-18 | 462.25 | 112.0926 |
| 2020-08-19 | 462.83 | 112.2332 |
| 2020-08-20 | 473.10 | 114.7236 |
| 2020-08-21 | 497.48 | 120.6356 |
| 2020-08-24 | 503.43 | 122.0785 |
| 2020-08-25 | 499.30 | 121.0770 |
| 2020-08-26 | 506.09 | 122.7235 |
| 2020-08-27 | 500.04 | 121.2564 |
| 2020-08-28 | 499.23 | 121.0600 |
| 2020-08-31 | 129.04 | 125.1654 |
| 2020-09-01 | 134.18 | 130.1511 |
| 2020-09-02 | 131.40 | 127.4545 |
| 2020-09-03 | 120.88 | 117.2504 |
| 2020-09-04 | 120.96 | 117.3280 |
| 2020-09-08 | 112.82 | 109.4324 |
| 2020-09-09 | 117.32 | 113.7973 |
| 2020-09-10 | 113.49 | 110.0823 |
| 2020-09-11 | 112.00 | 108.6371 |
| 2020-09-14 | 115.36 | 111.8962 |
| 2020-09-15 | 115.54 | 112.0708 |

Raw `close` jumps $499.23 → $129.04 on the real 2020-08-31 split date
(≈4:1, consistent with the split factor EODHD itself returned);
`adjusted_close` stays continuous across that boundary (121.06 → 125.17,
an ordinary day's move, no discontinuity) — the vendor's own retroactive
adjustment is sane.

**Read: PASS.**

### Verdict

All three sample-pulls read as passes against the actual data above. This
is Claude Code's read of the printed evidence, presented for review — per
the master build prompt's own rule, the determination belongs to a human
reviewing the actual returned data, not to an automated check.

- [x] **Module 3 (EODHD, 11 non-commodity wave-1 rows) sample-pull
      verification complete** — Lehman/JCP/AAPL all read as passes per the
      data above — date: 2026-07-31. **CSI Data/S049 remains open,
      deliberately deferred per the 2026-07-30 addendum (Part C) — not
      folded into this line as if both vendors were equally verified.**

**Open question this entry surfaces rather than resolves:** §18's original
`Module 3 complete` line above predates the EODHD/CSI split the 2026-07-30
addendum made explicit, and read literally names both vendors. Read as
"the 11 non-commodity wave-1 rows have a verified data source" — the
condition this build's stated scope actually needs — it is met as of this
entry. Read as "every vendor in the original handover, including CSI" — it
is not, and won't be while CSI stays deferred. Whether that satisfies
§18's "no backtest... until the last two are signed" gate for the
non-commodity rows specifically is a programme-status call, not an
engineering one — surfaced here, not decided here.

---

## 20. Kraken cost-measurement redo, through the compliance pipeline — logged 2026-07-31

Open item #37 (vault). Authorized by Hussain, 2026-07-31, exact parameters:
BTC-USD/Kraken, £10 GBP-equivalent sizing, market order, real fill confirmed
before liquidation, routed through `EligibilityRegistry` →
`ShariaComplianceGate` → `LiveKrakenAdapter.submit_order()` — the same real
path `runtime/live_bot.py:247` uses for live strategy trades, not a separate
placement path.

**Pre-trade checks, all live:** `ShariaComplianceGate.evaluate()` re-run
fresh as of 2026-07-31 immediately before submission — `allowed=True`,
BTC-USD's existing `CONDITIONAL` record (assessed 2026-05-31, expires
2026-11-30) still current. Account balance confirmed via Kraken's real
`Balance` endpoint (amounts only, no credential values logged): ZGBP 35.0674,
ZUSD 19.5978, XXBT ~0 — sufficient for the trade. Sizing: £10 ×
Kraken's own live GBPUSD rate (1.34798) = $13.48 notional ÷ live BTC-USD
($63,054.60) = 0.00021378 BTC, under the adapter's 0.001 BTC defensive cap.

**Execution — both legs confirmed FILLED, not just accepted:**

| Leg | Order ID | Qty (BTC) | Avg fill price | Notional | Fee |
|---|---|---|---|---|---|
| Buy | OTRFZM-3WSY3-3UH74O | 0.00021378 | $63,054.50 | $13.4798 | $0.10784 |
| Sell | OBNR7X-OAM3J-ORP4Y7 | 0.00021378 | $63,051.50 | $13.4792 | $0.10783 |

Position held ~2 seconds between confirmed fills (buy `close_time`
1785524197.38, sell `close_time` 1785524199.45) — no unhedged exposure
beyond confirmation latency.

**Measured cost: 80.00bps per side (0.10784/13.4798 = 0.10783/13.4792 =
0.0080 exactly, both legs independently), 160bps round trip.**

**Discrepancy flagged, not resolved:** the existing `CostRegistry` schedule
(`KRAKEN_BTC_USD_SPOT_TAKER`, measured 2026-05-31, commission_bps=40.0)
records 40bps/side, 80bps round trip. This redo measured **double** that —
80bps/side, 160bps round trip — through the real compliance pipeline this
time, with a real fill confirmation at each leg. Two real measurements now
exist and disagree by a factor of 2. Possible causes not yet checked:
Kraken's 30-day-volume fee tier may have shifted between 2026-05-31 and
2026-07-31 (fee tiers are volume-based; a quiet account moves to a higher
default tier over time), a difference in how the two measurements were
executed, or something else not yet identified. **Not silently reconciled
into `execution/cost_registry.py` here** — updating the registry's canonical
figure is a decision with downstream effects on every cost estimate the
system produces, and picking which of two disagreeing real measurements to
trust is exactly the kind of call this project's standing rule reserves for
Hussain, not something to resolve by code edit. `cost_registry.py`'s
registered schedule is left untouched pending that decision; this section is
the evidence for it.

Item #37 status: **measurement complete, pipeline-clean** (real
`EligibilityRegistry`/`ShariaComplianceGate`/`submit_order()` path exercised
end-to-end for the first time) — but **not closed**, since the 2x
discrepancy against the original figure is an open question of its own,
not a footnote on it.

---

## 21. Wave-1 validation sequencing — logged 2026-07-31

Authorized by Hussain, 2026-07-31 (M13 Section I). Rationale: S267 (BTC-USD)
is the only genuine crypto candidate in wave-1 (confirmed: 1 of 20 rows —
the "two crypto candidates" premise was checked earlier and found
incorrect) and has the fewest remaining blockers of any candidate in the
batch (Kraken already validated live, cost schedule now measured twice —
see §20 — Sharia record already exists), so it goes first, alone. The
remaining 18 equity candidates then run in contamination-aware order: every
candidate with no crypto-origin story first, in EVoI-rank order (scorecard
col 22 / this build's own `rank` field) since no other tiebreak was
specified; MAF04, MAF05 and S054 last, since all three carry an explicit
"aligns with your crypto dip-buy result" origin note, and testing them last
preserves the same discipline the original "ETH first, not BTC" rule was
built to enforce, now applied to candidate order rather than asset order.

**Queue:**

1. S267 (BTC-USD) — alone, first.
2. S076, S207, S098, S251, S137, S096, S166, S210, S169, S154, S136, S209,
   S023, S099, S193 — EVoI-rank order, no crypto-origin story on any of
   these 15.
3. MAF04, MAF05, S054 — last, in that order.

**Flagged, not resolved:** the relative order among MAF04/MAF05/S054
(step 3) was not specified by Hussain beyond "last, order not specified —
flag if a tiebreak is needed." The order shown (MAF04, MAF05, S054) is this
build's own EVoI-rank default (ranks 7, 16, 18 respectively) applied for
lack of any other instruction — an arbitrary tiebreak among these three,
not a reasoned one, and should not be read as a judgment that MAF04 is
safer to test first than S054 within this trio.

**Gate, unchanged:** per Section I's own text, no candidate's real backtest
begins until the Section A–H decisions affecting it are confirmed applied
— all now logged above and in the scorecard (cols 27–39) as of this entry.

**R/V/T/U recompute, forced by the D4/S054 family reclassifications —
logged 2026-07-31.** Reclassifying S123's and S054's archetype family (col
24, §"Section D"/"Section G" above) changes arena membership for
`tools/scorecard_rank.py`'s R computation (R is an averaged-rank percentile
within the row's family; V depends on R) — col 24 is a genuine ranking
input, not decoration, per that tool's own header comment ("R = percentile
rank of R_raw within the row's archetype family"). Caught by
`python -m pytest tests/ -q`: 6 tests failed
(`test_scorecard_ranking.py`, `test_counterparty_column_excluded.py`,
`test_dissent_shadow_excluded.py`) with 211 rows disagreeing against the
pre-registered rules. Verified this was caused by this session's edits, not
pre-existing, by running the same tests against the HEAD (pre-edit) copy of
the workbook — 18/18 passed there. Fix, per the sheet's own stated
convention ("Do not hand-edit — recompute from the log"): ran
`python tools/scorecard_rank.py --write`, which recomputed R/V/T/U for all
244 rows (211 corrected). Full suite re-run clean: **690 passed, 0
failed.** Confirmed the wave-1 cutoff (top 20 by V) is unaffected — the
same 19 candidates listed in the queue above are still exactly the top 20
by V (alongside one non-wave-1 row), and the 15-candidate EVoI sub-order
inside that queue is unchanged by the recompute (S054/MAF04/MAF05's already
-flagged, admittedly-arbitrary internal order is the only place fresh V
numbers would suggest a different sequence - S054 now ranks P5, MAF04 P8,
MAF05 P16 - not touched here since Section I already explicitly overrides
raw rank for these three and the arbitrariness of their mutual order is
already disclosed above).

---

## 22. Kraken redo — realized-cost data point, recorded separately from item #37 — logged 2026-07-31

This is a standalone realized-measurement record. It does not edit §20 or
open item #37 in place — both stay exactly as written there.

- **Trade:** Kraken BTC-USD, £10-equivalent buy + immediate liquidating
  sell, 2026-07-31, executed through the real compliance pipeline
  (`EligibilityRegistry` → `ShariaComplianceGate` → `submit_order()`). Full
  execution detail (order IDs, fills, timestamps): §20 above.
- **Realized cost measured this trip:** 80bps/side, 160bps round trip.
- **Existing `CostRegistry` figure (unchanged, not overwritten):**
  40bps/side, 80bps round trip (`KRAKEN_BTC_USD_MEASURED_2026_05_31`,
  `execution/cost_registry.py`).
- **Sample size: n=1, at minimum trade size (£10).** This is explicitly a
  single small-size data point, not yet sufficient to confirm or override
  the existing registry figure — small trades may be disproportionately
  affected by minimum fee floors, tick-size rounding, or
  spread-as-percentage-of-notional effects that would not scale to a
  realistically-sized strategy trade.
- **Status:** logged as a realized measurement under open item #37, pending
  a second trade at a larger, more representative size before any decision
  on updating `CostRegistry`.

---

## 23. IBKR/SPUS probe (open item #36) — three live-discovered connector
    defects, a regulatory rejection, and the SPUS→ISUS instrument
    revision — logged 2026-07-31

Attempting the already-authorized item #36 IBKR probe trade (Section J2)
surfaced real problems only a live gateway could expose — exactly the risk
the connector's own "not yet exercised against a live gateway" comments
flagged. None of this was assumed or guessed; every finding below was
confirmed against the real IBKR Client Portal Gateway before being acted
on.

**Three code defects found and fixed, in order, each with its own
regression test, each verified against the live gateway before and after:**

1. **`connect()` called a nonexistent REST endpoint.**
   `LiveIBKRAdapter.connect()` (`execution/live_ibkr_adapter.py`) called
   `heartbeat()`, which hit `GET /v1/api/iserver/heartbeat` — a genuine
   404 against the real gateway (confirmed via direct curl, not assumed).
   IBKR only exposes heartbeat as a WebSocket keepalive message, not a
   REST endpoint. Fix: removed the `heartbeat()` call from `connect()` —
   `tickle()` + `is_authenticated()` already establish and verify the
   session. Regression test:
   `test_connect_succeeds_via_tickle_and_auth_status_only`. Grepped the
   full active codebase for other `heartbeat()` call sites: one other
   exists, in `legend/connectors/ibkr_smoke.py` — out of scope per the
   standing "never touch `legend/`" rule, left untouched.

2. **`submit_order()` POSTed to the wrong endpoint shape.** It wrapped
   the order body as `{"orders": [{...}]}` and POSTed to the *singular*
   `/iserver/account/{accountId}/order` path — IBKR's documented path for
   *modifying* an existing order, not placing a new one. Live A/B
   differential test (read-only, no `confirmed:true` sent): singular
   endpoint rejected the wrapped body with a genuine 400 (`"conid or
   conidex is required"`); the documented-correct combination — plural
   `/iserver/account/{accountId}/orders` + the same wrapped body — returned
   a valid, structurally identical confirmation question. Fix: changed the
   endpoint in `IBKRAdapter.place_order()` from singular to plural; body-
   wrapping logic was already correct and untouched. Regression test:
   `test_submit_order_posts_wrapped_body_to_plural_orders_endpoint`.

3. **`conid` was sent as a JSON string; IBKR's `/orders` POST body
   requires a number.** `submit_order()` forwarded `conid` from
   `order_request` with no type coercion. This codebase deliberately types
   conid as a string everywhere else (`symbol_to_conid: dict[str, str]`,
   GET-based endpoints) — correct there. But the `/orders` JSON body
   specifically requires a number: live A/B test showed a string conid
   rejected with `"orders request includes parameter with incorrect
   type"`, an integer conid accepted. Fix: `int(conid)` at the one point
   the value enters the JSON payload; no other type convention changed.
   Regression test: `test_submit_order_sends_conid_as_int_not_string`.

Each fix ran the full suite before moving to the next (591 → 691 → 692 →
693 passed, always exactly baseline+1, zero regressions at any step) and
was re-verified live against the real gateway before proceeding — a buy-
path recheck and, per explicit instruction after fix #3, a **sell-path
dry-test** (same instrument/size, `side="SELL"`, no `confirmed:true`) run
specifically to catch a sell-specific defect *before* any capital was
deployed, given the authorized sequence requires immediate liquidation
with no position held beyond minimum confirmation time. The sell dry-test
returned the same valid confirmation shape as the buy path — no
sell-specific defect found, with the honest caveat that this can't fully
prove behavior against a real held position, only the request shape/typing,
since no shares were held at dry-test time.

**With all three fixes verified, the real buy attempt was made — and was
rejected by IBKR itself, not by this codebase:**

```
"BUY 0.2318 SPUS ARCA"
No Trading Permission, Customer Ineligible; Ineligibility reasons:
This product does not have a KID in English or in a language approved for
your country. Retail clients can trade packaged retail products only if an
appropriate KID is available.
```

A PRIIPs KID block: SPUS (US-domiciled) has no Key Information Document
filed for UK distribution, so this UK IBKR account (`U-REDACTED`, Meridian
Wealth Limited, IB-UK) cannot be sold it as a retail/institutional
product. The order never received a real order ID (`UNKNOWN` throughout)
and was never filled — **no capital moved, nothing was liquidated.** This
is not SPUS-specific: it is categorical for any US-domiciled ETF sold
into a UK PRIIPs-governed account, later confirmed by clearing a UCITS
alternative below.

**Resolution — S023/S054 traded instrument revised, SPUS → ISUS
(Hussain, 2026-07-31, ratified — supersedes Sections E and G):**

- **New instrument:** ISUS (iShares MSCI USA Islamic UCITS ETF), GBP
  share class, IBKR conid **59731455**, ISIN **IE00B296QM64**. Confirmed
  via `/iserver/secdef/search` and cross-verified by searching IBKR
  directly by the ISIN, which returned exactly ISUS (conid 59731455, GBP)
  and its USD share class ISDU (conid 68489971) — no ambiguity.
- **Live eligibility dry-test** (same read-only method used to catch the
  SPUS block: build the order, POST it, do not send `confirmed:true`):
  ISUS returned a normal "no market data" confirmation question, the same
  shape every clean dry-test produced — **no PRIIPS_KID rejection.**
  Ireland-domiciled (UCITS), it carries a compliant KID; SPUS does not.
- **DISCLOSED LIMITATION, carried in this same entry, not a separate
  footnote:** ISUS is more tech-concentrated than SPUS (~36-54%
  technology sector depending on classification source; Microsoft alone
  >12% of the fund). The S023 breadth-signal mismatch already on record
  for SPUS (breadth computed on the full S&P 500 PIT universe while the
  traded instrument excludes/over/underweights differently; 2022: SPUS
  -22.75% vs S&P 500 -18.11%) applies to ISUS with at least equal, likely
  **greater**, force — a broad advance driven by sectors ISUS
  underweights could confirm the breadth signal while ISUS's own return
  only partially reflects it. This caveat carries into S023's and S054's
  eventual backtest write-ups verbatim, per instruction.
- **EODHD coverage CONFIRMED live 2026-07-31** (`/api/eod/ISUS.LSE`):
  3,674 daily bars, 2008-01-22 through 2026-08-03, `adjusted_close`
  present throughout — re-queried with an explicit `2007-01-01` to
  `2008-02-01` window to rule out a default-range artifact (returned only
  the single 2008-01-22 row, confirming genuine earliest-data, not a
  truncated default). **~18.5 years of history, but does NOT reach a 2007
  start** — falls short by ~10 months. Reported exactly, not rounded
  either direction.
- **New finding, flagged not absorbed:** EODHD lists ISUS's currency as
  **GBX (pence), not GBP** — `{'Code': 'ISUS', 'Exchange': 'LSE',
  'Currency': 'GBX', 'Isin': 'IE00B296QM64'}` — consistent with the
  pence-denominated live quote (~7650) also seen via IBKR. Any eventual
  backtest/execution pipeline touching ISUS needs to handle this GBX/GBP
  distinction explicitly (divide by 100), not assume EODHD prices are
  already in GBP.
- Section F (S096 basket — EFA/IEF/GSG/VNQ for S076/S207/MAF04/MAF05)
  remains explicitly **OPEN** — this ISUS clearance does not extend to
  those four legs; each needs its own UCITS-eligible substitute checked
  separately, not assumed resolved by this entry.
- Scorecard columns 27-39 updated for S023 (row 114) and S054 (row 102)
  to reflect ISUS in place of SPUS, with the disclosed limitation carried
  into Feasibility item 1; feasibility level unchanged (both remain Level
  2 — the PIT-constituents engineering gap, not instrument choice, is the
  floor). Full suite re-run clean after the write: 693 passed, 0 failed.

**Status: open item #36 (IBKR probe trade) remains un-executed** — SPUS
is confirmed structurally ineligible from this account; ISUS is
eligibility-cleared but no trade has been attempted with it yet. The
connector code itself is now demonstrably more correct than this morning
(three real, live-verified bugs fixed), but the actual probe trade is a
separate, still-open action.

---

## 25. S023 (Breadth Advance/Decline — Zweig Breadth Thrust) — first M13
    candidate to reach a real, measured backtest verdict — logged 2026-08-05

**Build.** Implemented once against Apex's real strategy interface, not a
throwaway script: `adaptive_apex/alpha/breadth_thrust_v1.py`
(`BreadthThrustModel`, a `BaseAlphaModel`), `adaptive_apex/replay/
breadth_replay_adapter.py` (`ISUSBreadthReplayAdapter`,
`BreadthAwareStrategyTester`, `build_backtest_cost_model`), a new
`breadth_advance_pct` field on `DailyFeatures`/`DailyFeatureBuilder`, and
a new interim ISUS/ibkr `CostSchedule` (`ISUS_IBKR_INTERIM_UNMEASURED`,
`execution/cost_registry.py`). 4 new test files, 11 new tests, full suite
593→707 across the build (never more than the day's own additions at any
single step; final run 707/707, no regressions in existing strategies).

**Params locked (Hussain, 2026-07-31):**
- Entry: standard Zweig Breadth Thrust — 10-day EMA of Advances/(Advances+
  Declines) across the S&P 500 (current 503-constituent list applied
  retroactively; PIT constituents remain unbuilt, the same disclosed gap
  as every other cross-sectional candidate this session). Fires long when
  the EMA crosses from below 0.40 to above 0.615 within a 10-trading-day
  window.
- Traded instrument: ISUS (conid 59731455), per the S023/S054 revision (§23).
- Cost: ISUS/ibkr interim schedule, 5bps commission + 20bps spread
  placeholder = 25bps/side, 50bps round trip — explicitly unmeasured
  (Decision 2).

**Not locked by Hussain — my own engineering choice, flagged explicitly:**
exit mechanics. Nothing in the spec, gate notes, or any decision this
session specifies stop/target/horizon for the post-thrust long. Gate 13
passes this candidate as "bounded (single-entry, not a stop/target
number)". Chose stop_bps=800, target_bps=1200, horizon_days=90 — the same
author-discretion convention `trend_breakout_v1`/`mean_reversion_v2`
already use for these three fields. **The backtest result below tests
"Zweig entry + these exit choices" as a package, not the entry signal in
isolation** — a different exit choice would move the numbers.

**Real data used, not synthetic:** ISUS daily OHLCV 2015-01-02 to
2026-08-04 (EODHD `ISUS.LSE`, GBX→GBP conversion applied); S&P 500 daily
advance/decline breadth computed from all 503 current constituents' real
EODHD daily closes, 2015-01-05 to 2026-08-03 (503/503 tickers, zero
fetch failures). Both under `data/backtests/s023/` with their own README
documenting provenance and the PIT-constituent limitation.

**New finding during the build (real, not anticipated going in): the
Kernel's EQS/tradeability gate structurally blocks ISUS regardless of
alpha quality.** `EQS = 100 - spread_bps × 2.2`, gate requires `EQS >= 65`
(`config/system.yaml gates.execution_quality.eqs_trade_min`) — the
maximum spread that clears it is ~15.9bps, but ISUS's own cost schedule
(Decision 2, grounded in this session's directly-observed illiquidity —
empty bid/ask, orders sitting unfilled for minutes, §23/24) assumes
20bps. This threshold was evidently calibrated for Kraken's tight crypto
spreads, not equity/ETF microstructure. Confirmed by running the real
"gated" pipeline path, not inferred.

**Backtest result — ran BOTH `StrategyTester` modes for a documented
reason:**

- **"gated" (the real kernel/economics path): 0 closed trades.** Blocked
  by `EQS_BLOCK` on every candidate day, exactly per the finding above —
  not a statement about S023's edge, a statement about this pipeline's
  crypto-tuned tradeability threshold never being satisfiable by ISUS's
  own disclosed spread.
- **"shadow_alpha" (real costs, kernel/EQS bypassed — the tester's own
  documented "research diagnostics" mode, the real signal-quality read
  given the above): 16 closed trades, 2015-2026.**
  - Win rate 93.75% (15/16), profit factor 39.3, total net PnL 15,784bps,
    avg net PnL/trade 986.5bps, avg realistic edge-to-cost 3.98-4.16 on
    winners (clears the pipeline's own `min_edge_to_cost=3.5` threshold),
    max drawdown 412bps.
  - 14/16 exits by TAKE_PROFIT (full 1200bps target), 2/16 by TIME_EXIT
    (90-day horizon): one modest +178.6bps (2023-08-30 entry), one real
    loss of -412.2bps (2022-09-12 entry — a false-recovery signal into
    the continuing 2022 decline, the kind of failure this candidate would
    be expected to have).
  - Entries: 2015-07-14, 2015-09-16, 2015-10-05, 2015-10-07, 2015-10-09,
    2015-12-23, 2015-12-29, 2018-02-15, 2018-02-26, 2018-11-07, 2019-01-08,
    2019-02-06, 2020-10-05, 2022-09-12, 2023-08-30, 2025-04-24.
  - Note: the well-known March-April 2020 COVID V-recovery does NOT
    register as a trade here — the breadth low (ratio ~0.014-0.016,
    mid-March) and the EMA's crossing above 0.615 (mid-April) are more
    than 10 trading days apart in this real, honestly-computed series, so
    the strict Zweig window rule correctly excludes it. Not a bug — a
    genuine window-sensitivity finding worth knowing about, since that
    episode is often informally cited as a textbook thrust elsewhere.

> ### ⚠ STRIKE — 2026-08-18: THE EXIT FIGURES ABOVE REST ON A MIXED PRICE BASIS
>
> **The text above STANDS as written and is not rewritten.** What follows is
> what was checked, how, and what the figures become on one basis.
>
> **WHAT IT RESTS ON.** `breadth_replay_adapter.py` took `open`, `high` and
> `low` from the RAW EODHD series and `close` from `adjusted_close`. Those are
> two different series: measured on `data/backtests/s023/isus_daily.csv`,
> **2702 of 2928 bars (92.3%) carried a close outside their own day's
> high-low range**, the adjusted series sitting ~13% below raw across early
> ISUS history. The raw close violates the range on **zero** bars.
>
> **No OHLC validity check existed anywhere in the estate** — confirmed
> against `data_vendors/quality_checks.py`, which compares no price to
> high/low — so the out-of-range close reached ATR, the 20-bar breakout
> window and the exit logic unchallenged. The visible symptom is in the
> figures above: every one of the 14 TAKE_PROFIT exits returns an identical
> **1144.1bps**, because the +1200bps target was tripped ON THE ENTRY BAR,
> before the market moved.
>
> **THE TWO BASES, BOTH RE-RUN 2026-08-18 THROUGH THE REAL
> `scripts/s023_backtest.py`, shadow_alpha:**
>
> | basis | trades | win rate | total net | exits |
> |---|---|---|---|---|
> | MIXED (as recorded above) | 16 | 93.75% | **15,784.4 bps** | 14 TAKE_PROFIT, 2 TIME_EXIT |
> | CONSISTENT RAW (repaired) | 8 | 62.5% | **425.4 bps** | 2 STOP_LOSS, 5 TIME_EXIT, 1 TAKE_PROFIT |
>
> **The mixed run reproduces the record above exactly — 16 / 93.75% /
> 15,784 / 14+2 — and that is what validates the method**: the reconstruction
> is the shipped path, not a hand-rolled substitute. **The overstatement is
> ~37x.** Max drawdown moves 412bps → 1164.6bps; profit factor 39.3 → 1.19;
> edge-capture 5.29 → 0.28.
>
> *(An earlier hand-rolled figure of 10 trades / 60.0% / 880.6bps was WRONG
> and is struck here rather than carried forward — it did not go through the
> real tester.)*
>
> **THE ENTRY SIGNAL IS UNAFFECTED, AND THIS IS THE ONE THING THE STRIKE DOES
> NOT TOUCH.** `breadth_thrust_v1.forecast()` reads
> `features.daily.breadth_advance_pct` and nothing else — verified by source
> inspection: it mentions no `close`, `high`, `low`, `open`, `atr`, `ema` or
> `price` at all. It cannot see ISUS's own price on either basis, so the
> entry dates listed above stand. **What changed is what happened after
> entry.** The trade count falls 16 → 8 for the same reason: instant
> take-profits freed the position immediately, so later signals opened new
> trades, where real exits hold the position through the 90-day horizon and
> absorb them.
>
> **The verdict below was reached on the struck figures.** It is left standing
> and unedited; whether PROVISIONAL PROMOTE survives 425.4bps and a 62.5% win
> rate is a fresh judgement on the corrected evidence, and it is not taken
> here.
>
> Repaired in act 1b-ii: one basis for all four OHLC fields, plus the
> `OHLCInvalid` check whose absence let this live. Ruled by Hussain
> 2026-08-18 on §18 (replay and paper stand as separate evidence), REQ-008
> (the tiers stay distinct) and the estate's own recurring objection to costs
> applied to a number that never traded (`sizing.py:177`).
>
> **PROVISIONAL PROMOTE DOES NOT STAND — RULED BY HUSSAIN, 2026-08-19.** This
> answers the question this block explicitly deferred above — *"whether
> PROVISIONAL PROMOTE survives 425.4bps and a 62.5% win rate is a fresh
> judgement on the corrected evidence, and it is not taken here"* — and it is
> placed HERE, beside the strike, rather than in an entry of its own, because
> this is where the question is posed. Anywhere else and a reader finds it open
> in one place and settled in another.
>
> **IT REVERSES NO LIVE PROMOTION, AND THAT FRAMING IS THE POINT.** The
> governing verdict was **ALREADY NOT PROMOTED** before this ruling was made:
> §28 superseded §25's framing on 2026-08-05, and §34 recorded the final
> verdict the same day. What this settles is §25's own WORDING, which the
> strike above left standing and unresolved. The distinction is not cosmetic —
> "reversed" would imply capital exposure was authorised on the struck figures
> and later pulled back, and **none ever was**.
>
> **THE GROUND, RESTATED SO IT TRAVELS WITH THE RULING.** The recorded
> 15,784.4 bps overstates the corrected 425.4 bps by **37.1×**, because **2702
> of 2928 ISUS bars (92.3%)** carried a close outside their own day's high-low
> range. **The signature is the fourteen identical 1144.1 bps TAKE_PROFIT
> exits.** A real market cannot produce fourteen separate exits at the same
> figure to one decimal place; fourteen identical numbers are a MECHANISM, not
> a result. That uniformity sat in the table above from the day it was written
> and was read past — which is the part worth carrying forward, because the
> tell was in the record, not in the code.
>
> **REPLACED BY ANNOTATION. NO STATE IS INVENTED TO HOLD IT.** This record has
> no strategy-verdict vocabulary to vacate into: `WITHDRAWN` exists only as
> `RulingStatus.WITHDRAWN`, which is for RULINGS, and strategy verdicts here
> are prose. Minting a strategy-verdict state for one use would create a second
> vocabulary that nothing reads and nothing checks. So the estate's established
> strike-and-append form is used instead, and **everything below in §25 that
> asserts PROVISIONAL PROMOTE stands UNEDITED and is superseded by this
> note** — both the verdict block immediately following and the closing line of
> the 2026-08-05 addendum at the end of the section, which repeats it. A test
> pins that both still read PROVISIONAL PROMOTE, on the same discipline as
> `ruling_register.py:654-655`: a later tidy-up must not erase what was
> superseded, because the superseded text is the only evidence the supersession
> happened.
>
> **WHAT IS NOT TOUCHED.** The ENTRY SIGNAL is unaffected, as the strike above
> already records: `breadth_thrust_v1.forecast()` reads
> `features.daily.breadth_advance_pct` and cannot see ISUS's price on either
> basis, so the entry dates stand. What does not survive is the PROMOTE.

**Verdict: PROVISIONAL PROMOTE of the entry signal — explicitly NOT a
promotion to deploy real capital on ISUS via this account, which this
session's own live evidence argues against.** The signal shows a large,
statistically-interesting edge in this backtest (93.75% win rate, ~986bps
avg net edge against ~50bps assumed costs). But:
1. n=16 over 11 years is a small sample — one realized loss is not enough
   to calibrate real downside risk.
2. The 50bps round-trip cost is an explicitly UNMEASURED assumption
   (Decision 2) — no real fill has ever confirmed it (both probe trades
   this session self-cancelled with zero fill, §23/24).
3. PIT-constituent gap: current 503-name S&P 500 applied retroactively,
   not true historical membership.
4. Exit mechanics (stop/target/horizon) were my own engineering choice,
   not locked — this result is a joint test of the entry signal AND those
   choices, not the entry signal alone.
5. Most materially: as CURRENTLY CONFIGURED, this pipeline's own EQS gate
   means the "gated" (real, capital-facing) path produces zero trades for
   ISUS regardless of signal quality — and independent of that gate, this
   session's own two live attempts on ISUS both sat unfilled for minutes
   before self-cancelling, the same thin-liquidity behavior the 20bps
   spread assumption tries to price in. A backtest's idealized fill model
   cannot see that friction. Whatever the paper edge, this specific
   instrument/venue pairing has not yet demonstrated it can actually be
   traded at all.

Item #36 (the ISUS probe trade) and the EQS-threshold question both
remain open, separate governance/engineering calls — not resolved or
silently worked around by this entry.

**Addendum, 2026-08-05 — caveat 5 (partially) resolved, not a rewrite of
the original entry.** §26 retired the Kernel's EQS/tradeability gate.
Re-ran this exact backtest post-removal: **"gated" mode now produces the
same 16 trades as "shadow_alpha", not zero.** The "structurally blocked
in gated mode regardless of signal quality" half of caveat 5 above is
resolved and should not be read as still current — economics alone now
correctly admits these trades through the real, capital-facing path.

This does **not** upgrade S023 to a clean promote. The rest of caveat 5
stands unchanged: this account has twice failed to get a real fill on
ISUS at all (both probe attempts self-cancelled with zero fill), and a
backtest's idealized fill model still can't see that friction. Caveats
1-4 (n=16 sample, unmeasured 50bps cost assumption, PIT-constituent
approximation, exit mechanics as an engineering choice rather than a
locked parameter) are likewise untouched by the EQS removal. Verdict
remains PROVISIONAL PROMOTE of the entry signal, not a promotion to
deploy real capital — one blocking reason removed, the others still open.

---

## 26. EQS/tradeability gate retired, consolidated on the economics engine's
    existing cost-to-edge ratio — logged 2026-08-05

Followed the S023 backtest's own finding (§25): the Kernel's EQS gate
(`eqs_trade_min=65`, `EQS = 100 - spread_bps*2.2`, max tradeable spread
~15.9bps) blocked ISUS regardless of alpha quality, while the economics
engine's own `edge_to_cost`/`realistic_edge_to_cost` check (already
`min_edge_to_cost=3.5` on the realism-adjusted figure) would have passed
the same trades cleanly (3.90-4.16). Investigated before building, same
discipline as every other shared-code change this session.

**Investigation (Step 1)**: `AlphaForecast.gross_edge_bps` already carries
a real edge magnitude (not a probability — `confidence` is the separate,
correctly-distinct field); `CostEstimate.round_trip_cost_bps` already
resolved before the kernel runs. Found the threshold duplicated in THREE
independent places — `features/execution.py::ExecutionFeatureBuilder`,
`runtime/kernel.py::Kernel`, and `research/historical_features.py::
HistoricalFeatureBuilder` (calibration-only, not the live gated path) —
and found `config/system.yaml`'s entire `gates.execution_quality` block
(`eqs_trade_min`, `eqs_market_min`, `spread_bps_hard_block/soft/soft2`)
is **never actually read by any code** — the real enforcement was
`Kernel.__init__`'s hardcoded `eqs_trade_min: float = 65.0` default, with
the config value coincidentally matching it.

**Backward-compatibility investigation (Step 2a), empirically verified
against real historical data, not assumed**: ran the current (EQS-active)
Kernel through `trend_breakout_v1` and `mean_reversion_v2` against real
BTC daily data (`data/BTCUSDT_1d_full.csv`, 3,180 bars, 2017-2026).
`EQS_BLOCK`/`TRADEABILITY_BLOCK` fired **zero times** for either strategy
— every NO_TRADE was `NO_LONG_DIRECTION`, `REALISTIC_EDGE_TO_COST_TOO_LOW`,
or `CONFIDENCE_TOO_LOW`. EQS was never actually load-bearing for the two
pre-existing strategies (same root cause as ISUS's original false-pass:
`ReplayFeatureEnricher` defaults `spread_bps` to 5.0 when an event
doesn't supply one, and neither strategy's replay path ever did). Clean
result — no discrepancy, stop condition not triggered. Cost-incorporation
check: economics correctly prices ISUS's real 20bps spread (registered on
the schedule); Kraken's registered schedule prices spread at 0.0
(pre-existing, already-disclosed gap, `_KRAKEN_STATED_GAPS` — not created
or worsened by this change).

**Data-validity finding (Step 2b), confirmed with a concrete reproducible
case**: `ExecutionFeatureBuilder` has no bounds/finiteness check on
`spread_bps` — `spread_bps=-5.0` produces `eqs=111`, clipped to `100.0`,
a clean pass; malformed input reads MORE favorably, not less. Logged as
vault open item #39 (not #38 — that number was already in use for the
IBKR market-data-subscription item, logged 2026-08-01; used the next free
number rather than overwrite). **Deliberately not fixed here** — separate
code path, separate change, per this project's own verification
discipline.

**Removal (Step 3)**: `Kernel.decide()` (`runtime/kernel.py`) no longer
reads `features.execution.tradeability_ok`/`.eqs` — the two lines
removed outright, `eqs_trade_min` removed from `Kernel.__init__` entirely
(not deprecated-and-ignored). `ExecutionFeatureBuilder`/`ExecutionFeatures`
left computing `eqs`/`tradeability_ok` as informational-only fields
(cheap, still useful for diagnostics; removing them would have broken
several existing test fixtures for no behavioral gain).
`research/historical_features.py` untouched — confirmed already outside
the live gated path, nothing to retire there. 5 new regression tests
(`tests/test_kernel_eqs_retirement.py`): wide-spread/high-edge now clears
(the actual behavior change), tight-spread/low-edge still blocks (proves
economics remains the operative gate), wide-spread/low-edge still blocks
via economics not EQS, tight-spread/high-edge unaffected (the case EQS
was never blocking), and `eqs_trade_min` confirmed genuinely removed from
`Kernel.__init__`'s signature. Full suite 707→712, zero regressions.
Re-ran S023's backtest post-removal: "gated" mode now matches
"shadow_alpha" exactly (16/16 trades) — economics alone now correctly
lets S023's already-qualifying trades through, the intended effect.

---

## 27. Open items #25 and #26 closed — the full 244-row R/V audit §18's
    Module 1 line deferred — logged 2026-08-05

**Appends to §18 — the Module 1 lines above are not edited in place**,
same convention §19 set for the Module 3 line. §18's corrected Module 1
entry (2026-07-29) states plainly: *"**V deferred to open item #26**, to
be recomputed once together with #25's tie-handling fix."* This section
is the evidence that deferral is now discharged.

**#25 (R tie-handling contradicts its own pre-registered rule).** The
item required a *"full 244-row audit before any of the untouched rows' R
values are relied on for a real backtest decision."* That audit has now
run: `python tools/scorecard_rank.py` (read-only verify mode) reports
**"244 rows checked; 0 disagree with the pre-registered rules."**

Spot-checked all 8 tied pairs the item named individually. Seven now
share an averaged R exactly as R1's header comment specifies:

| Pair | Raw | R (both) |
|---|---|---|
| S086 / S088 | 0.571 | 0.81 |
| S089 / S085 | 0.530 | 0.36 |
| S217 / S065 | 0.408 | 0.53 |
| S043 / S190 | 0.379 | 0.76 |
| S021 / S199 | 0.286 | 0.38 |
| S211 / S155 | 0.448 | 0.76 |
| MAF02 / S168 | 0.441 | 0.70 |

The eighth, **S260 / S157** (both raw 0.305), now shows *different* R
values — 0.14 and 0.22 — and this is correct, not a surviving defect.
The two rows no longer share a ranking arena: S260's family reaches the
`FAMILY_FLOOR` (n=8) and ranks within-family, while S157's falls back to
the global arena. Averaged-rank ties are defined *within* an arena; two
rows in different arenas are not tied for ranking purposes. This is a
downstream consequence of this session's own family reclassifications
(M13 Sections D/G — S123 and S054), and `verify()` reports no
disagreement for either row, which is the check that would have caught it
had the arena split been wrong.

**#26 (V stale across all 244 rows).** Resolved in exactly the sequence
the item itself demanded — *"recompute V once, after the tie-handling
audit, not before"* — because the recompute happened only after the audit
above passed. `tools/scorecard_rank.py --write` recomputed R, V, U and
the dissent shadow together in one pass (211 of 244 rows corrected; the
run and its cause are logged at §21's addendum, where it was caught as a
test regression rather than performed speculatively). Post-write
verification is the same clean 244/0 result. Wave-1 membership (top 20 by
V) was re-checked after the recompute and is unchanged.

Both items are marked **☑ Resolved** in the vault register
(`05-build/open-items.md`), with this evidence cited there rather than
only in conversation.

**Scope note, stated rather than assumed:** this closes the *ranking
integrity* question — R and V now provably follow their own
pre-registered rules. It does not upgrade what any V value means for
capital: no wave-1 candidate has yet been tested against §6's KC1–KC5,
which remain (per §16's twice-corrected finding) the sole governing
kill-criteria authority for any tested candidate.

---

## 28. S023 vs §6's KC1–KC5 — the first candidate ever run against the
    ratified kill criteria. KC1–KC3 PASS; KC4 and KC5 NOT EVALUATED
    — logged 2026-08-05

**This supersedes §25's ad-hoc "PROVISIONAL PROMOTE" framing as the
governing verdict**, and closes the gap §27 named: until now no wave-1
candidate had ever been run against §6 at all. §25's own measurements
(win rate, profit factor, edge-to-cost) stand as recorded — they were
real — but they were never the criteria this programme pre-registered.

**Method.** New module `adaptive_apex/strategy_testing/kill_criteria.py`
(9 named tests). It does **not** re-run or re-implement S023: it consumes
the closed-trade ledger the real pipeline already produced (compliance →
features → alpha → cost registry → economics → kernel) and converts it
into the daily equity curve KC1–KC3 are written against — §11's "no
re-implementation in throwaway scripts" left intact. `equity_curve_tester.py`
was **not** reused: its own docstring says it is *"NOT the right tool for
trade-by-trade entry/exit strategies"*, and S023 holds positions across
many bars after entry, which that module's bar-by-bar direction model
cannot represent.

Cash leg 0% while flat, per §2's stated convention. Cost carried exactly
once, via the tester's own cost-inclusive fill prices.

**Validator asset: ISUS**, the traded instrument (§23's revision).
Comparator: buy-and-hold ISUS over the identical window — asset, window
and data source held fixed, only the allocation rule varies. Note ISUS is
**not** contaminated the way §3 rules BTC was for v4: the Zweig Breadth
Thrust is an externally published indicator with fixed thresholds
(0.40/0.615), not a rule eyeballed from this asset's own chart.

**Result — 2015-01-05 to 2026-08-03, 2,859 bars, 16 trades, 10.0% time in
market:**

| | Candidate (net of cost) | Buy-and-hold ISUS |
|---|---|---|
| Total return | **+344.69%** | +258.56% |
| Max drawdown | **9.53%** | 24.48% |
| Return / MaxDD | **36.16** | 10.56 |

| Criterion | Threshold (§6) | Measured | Verdict |
|---|---|---|---|
| **KC1** | ≥ 1.25× comparator's return-per-maxDD | **3.423×** | **PASS** |
| **KC2** | ≥ 50% of comparator's net total return | **1.333×** | **PASS** |
| **KC3** | survive removing largest drawdown-avoidance episode | 36.16 → **27.34** vs B&H 10.56 | **PASS** |
| **KC4** | KC1 margin survives deflation for cumulative idea count | — | **NOT EVALUATED** |
| **KC5** | clears KC1 on majority of qualifying cross-asset validators | — | **NOT EVALUATED** |

KC3's removed episode: bars 131–172 (42 bars, B&H −6.2%) — forced long
through it, and the edge survives comfortably.

**Verified independently rather than trusted.** Three checks, all clean:
(a) the equity curve's total return reproduces the ledger's own compounded
`net_pnl_bps` to 1e-6 — the curve invents no return; (b) B&H matches the
raw first/last close exactly; (c) the 24.48% B&H max drawdown is
identifiably the Feb–Apr 2020 COVID crash, not a data artifact — and
2022's milder 10.47% is explained by ISUS being GBP-denominated while
sterling fell against the dollar that year, cushioning a GBP investor.

**Three caveats stated plainly, because a formal PASS carries more weight
than §25's provisional language did:**

1. **The exit mechanics that produce this result were my engineering
   choice, not pre-registered.** Target 1200bps, stop 800bps, horizon 90d
   (§25 flagged this). 14 of 16 exits are take-profits at exactly that
   target, so the target dominates the return. Verified they were fixed
   before the first backtest ran and never adjusted afterwards (single
   write, no subsequent edit) — so this is **not** post-hoc optimisation,
   and §9's ban is not breached. But KC1–KC3 test "Zweig entry + these
   exits" as a package, not the entry rule alone.
2. **Return-per-maxDD structurally favours low-exposure strategies.** At
   10% time in market, maxDD is mechanically small. §6 chose this metric
   deliberately for a long/cash allocation shape and S023 is that shape,
   so it is being applied exactly as written — but the 3.42× margin should
   be read with that property understood, not as 3.42× the risk-adjusted
   skill.
3. **The 50bps round-trip cost remains unmeasured** (interim ISUS
   schedule), and this account has still never achieved a real fill on
   ISUS (§23/§24). Both untouched by this result.

**KC4 is now decisive, not moot — and it cannot be computed as specified.**
A real KC1 margin exists (3.423×), so KC4's deflation has something to act
on. But §6 says only that the margin "must survive deflation for the
number of ideas tried so far" without naming a deflation function. The
vault's FIX4 §3.1 does govern deflation programme-wide (`k_eff`,
cumulative, monotonic, never reset) — but expresses it in Sharpe /
t-statistic space, while KC1's margin is a return-per-maxDD ratio. **No
bridge between the two is specified in §6, in FIX4, or anywhere in the
vault.** Not invented here — surfaced, exactly as S267's missing ATR
multiplier and S054's stress-indicator set were.

For the record, §7's ledger stands at **4 consumed comparisons** (v1, v2,
v3, the SMA-50 BTC diagnostic; v4 consumes none per §15's ratified
treatment). S023 would be the 5th.

**KC5 is now live work rather than hypothetical**, since Phase 1 passed.
§8's Phase 2 was written for crypto ("the remaining qualifying coins");
what constitutes a qualifying cross-asset validator set for an
equity-breadth strategy is undefined and is a design decision, not an
engineering one.

**Status: S023 PASSES Phase 1 (KC1–KC3). It is NOT promoted** — two of
five pre-registered criteria remain unevaluated, one of them blocked on a
specification gap only the operator can close.

---

## 29. Open item #37's cost discrepancy explained — Kraken's taker fee
    genuinely doubled between the two measurements. Neither was wrong;
    the registry's 40bps is now stale — logged 2026-08-05

Item #37 named an unchecked candidate cause for the 40bps-vs-80bps
disagreement: *"Kraken's 30-day-volume fee tier may have shifted between
the two measurement dates — not checked."* Checked now, read-only, no
capital deployed: Kraken's private `TradeVolume` and `TradesHistory`
endpoints, queried live 2026-08-05.

**Every BTC-USD fill this account has ever made, dated:**

| Date (UTC) | Pair | Side | Order type | Notional | Realized fee |
|---|---|---|---|---|---|
| 2026-06-01 17:45 | XXBTZUSD | buy | **market** | $7.16 | **40.01 bps** |
| 2026-06-01 17:54 | XXBTZUSD | sell | **market** | $7.16 | **40.00 bps** |
| 2026-07-31 18:56 | XXBTZUSD | buy | **market** | $13.48 | **80.00 bps** |
| 2026-07-31 18:56 | XXBTZUSD | sell | **market** | $13.48 | **80.00 bps** |

**Both pairs of fills are `ordertype=market` — both taker, same pair,
same trivial size. The fee doubled.**

Kraken's live fee schedule for this account today:

```
fees.XXBTZUSD       fee 0.8000  minfee 0.0500  maxfee 0.8000   <- TAKER
fees_maker.XXBTZUSD fee 0.4000  minfee 0.0000  maxfee 0.4000   <- MAKER
30-day volume: $26.96    tiervolume: 0.00000    nextvolume: $2,500
```

**Answer to #37: neither measurement was wrong. Both were correct on
their own date.** The 2026-06-01 fills really were charged 40bps; the
2026-07-31 fills really were charged 80bps; and the venue's own API now
reports 80bps as the current taker rate. The disagreement is a real
change in the world, not a measurement or pipeline defect.

**The tier hypothesis the item proposed is ruled out**, on evidence
rather than assertion: the account sits at the **bottom** tier now
(`tiervolume: 0.00000`, `maxfee: 0.8000` — 0.80% *is* the worst rate
available), and improving one tier requires $2,500 of 30-day volume. This
account's entire lifetime trade history totals under $100 of notional, so
it cannot have occupied a better-than-bottom tier on 2026-06-01 either.
Fee tiers only improve with volume; they cannot explain a fee that
*doubled*. The remaining explanation consistent with the evidence is that
**Kraken changed its published fee schedule** for this account/pair
between the two dates.

**A near-miss worth recording, because it would have produced a
confident wrong answer.** The current *maker* rate (0.4000) is exactly
the old *taker* rate (40bps), which makes "the original measurement
mislabelled a maker fee as taker" look like an elegant explanation — it
was the hypothesis forming here before the fills were pulled. The fill
records refute it outright: both 2026-06-01 legs are `ordertype=market`,
i.e. genuinely taker. Checking the actual fills rather than stopping at
the fee schedule is what caught it.

**Consequence: `cost_registry.py`'s `KRAKEN_BTC_USD_SPOT_TAKER` schedule
(commission_bps=40.0) is now STALE and understates real taker cost by
exactly 2×**, per the venue's own live API. This is R-002's shape —
a registered cost figure contradicted by the venue — and it is the one
thing #37 exists to prevent. **Not changed unilaterally**: raising it to
80bps also requires `config/system.yaml`'s `round_trip_cost_bps: 80.0`
(the duplicated second source R-002 warns about) to move to 160.0, and
re-prices every Kraken-denominated backtest. Recommended, and put to the
operator rather than applied.

**Impact check, so the recommendation can be judged:** no recorded verdict
reverses. S023's KC1–KC3 result (§28) prices against the ISUS schedule,
not Kraken — untouched. `trend_breakout_v1`'s recorded MEASURED NULL

> **MEASURED NULL RESULT — ANNOTATED 2026-08-13.** **`trend_breakout_v1`'s null IS SOURCED.** Commit `87724ee` (2026-05-22) carries the full verdict in its message: 255 candidate entries, +5.12 bps net, realization ~0.28, concluding *"retire v1, design v2 from a different premise."* It ran through the NON-FABRICATING research path — `run_calibration.py:361-362` fetches two genuinely separate series (1d and 4h JSONL), and `HistoricalFeatureBuilder.build` computes daily features from daily bars and 4H features from 4H bars, with no cross-assignment. The verdict was recorded as a COMMIT MESSAGE rather than a ledger entry, which is why a search of documents missed it: the earlier finding searched documents and not git history. **`mean_reversion_v2`'s nullity remains genuinely UNSOURCED** — no commit, no artifact, no numbers anywhere — and stands as PRE-DISCIPLINE HISTORY per the ruling of 2026-08-13, not struck because it may well be true and not relied upon because nothing can check it. **D-1 (ratified 2026-08-13)**: R-BV-1 is scoped BY ITS GROUND — invalidity attaches where the fabrication mechanism operated, both families computed from one series, not merely wherever a strategy read both. The calibration run is outside the ruling, so v1's null is **sourced AND VALID** and the v1 kill is well-supported. **D-3**: in the cost-impact argument this sentence belongs to, the `trend_breakout_v1` limb is valid and the `mean_reversion_v2` limb is unsourced — the argument rests on one sound limb and one that cannot be checked.
>
> **STRUCK 2026-08-19 — `87724ee`'s FIGURES ARE NOT REPRODUCIBLE UNDER R-TB-3.
> THE RETIREMENT STANDS. ONLY REPRODUCIBILITY IS STRUCK.** The 255 candidate
> entries, +5.12 bps net and ~0.28 realization cited above were measured
> through `run_calibration.py` → `RealCalibrationBuilder` →
> `HistoricalFeatureBuilder` — the very path this annotation vouches for —
> whose daily slice admitted bars on `b.ts <= current_h4_bar.ts` against an
> OPEN-stamped daily series. Measured at that call site and recorded there:
> **6163 of 7395 decision moments — 83.3% — read a daily bar that had not yet
> closed, reaching up to 20 HOURS ahead.**
>
> **THIS IS NOT THE DEFECT THE 2026-08-13 ANNOTATION CLEARED, AND THE TWO MUST
> NOT BE CONFLATED.** That annotation cleared **R-BV-1** — the fabrication of
> two bar families from ONE series — and it was CORRECT: the 1d and 4h series
> are genuinely separate, D-1's scoping-by-ground stands exactly as written,
> and nothing above is retracted. **R-TB-3 is a DIFFERENT defect**: two real
> series, one of them read before it had closed. *"Sourced AND VALID"* was a
> true finding about R-BV-1 and does not reach this.
>
> **THE BIAS RAN IN THE STRATEGY'S FAVOUR, SO THE NULL IS A STRONGER NULL.**
> `trend_breakout_v1` gates entry on `features.daily.trend_up` and
> `features.daily.adx_14` — a regime FILTER. Admitting an unclosed daily bar
> lets that filter select on up to 20 hours of the day it is about to trade,
> which for a long breakout is HELP, not noise. A strategy handed part of the
> answer still returned +5.12 bps net at ~0.28 realization; correcting the bias
> can only make that worse. **The v1 kill is better supported after this strike
> than before it.** *(Provenance: this direction is an a-priori argument from
> the mechanism — a filter selecting on partially-known outcomes — NOT a
> re-measurement. `87724ee` has not been re-run. Re-running it is not required
> for the retirement to stand; it would be required to state a FIGURE, which is
> why no corrected figure is stated here.)*
>
> **WHAT IS STRUCK, EXACTLY.** The three figures may not be cited as
> measurements of v1's edge, quoted into a later argument, or used as a
> baseline. Everything else in this annotation — the sourcing, the commit, the
> separateness of the two series, D-1, D-3 — is untouched, as is the retirement
> itself.
>
> **`MULTIPLE_COMPARISONS_LEDGER` ENTRY 1 IS UNAFFECTED — VERIFIED, NOT
> ASSUMED.** `kill_criteria.py:111-116` records the entry as the literal string
> *"v1 — trend_breakout — killed"* and **carries no numbers at all**. It
> records that a comparison was CONSUMED, not what the trial measured, and a
> consumed comparison stays consumed whatever its figures turn out to be.
> `comparisons_count()` returns `len(MULTIPLE_COMPARISONS_LEDGER) + 1` and
> reads no figure, so k does not move and the tests pinning
> `comparisons_count(True) == 5` are untouched.

RESULT and `mean_reversion_v2` were already null; doubling cost only
deepens a null, never revives it.

**Separate, smaller provenance defect found in the same pull, flagged not
fixed:** `cost_registry.py`'s constant is named
`KRAKEN_BTC_USD_MEASURED_2026_05_31` and sets the schedule's
`effective_from`/`recorded_at` to 2026-05-31 — but **no BTC-USD trade
occurred on that date.** The only 2026-05-31 fill was a USDT/USD limit
sell; the BTC measurement fills are both dated **2026-06-01**. The
schedule is misdated by one day. Immaterial to any number, but it is a
provenance claim that the venue's own record contradicts, so it is
recorded rather than quietly corrected.

---

## 30. #37's 80bps update APPLIED — bitemporally, not as an overwrite
    — logged 2026-08-05

Operator ratified the recommendation in §29. Applied, with one deliberate
departure from the literal instruction, stated here rather than buried:

**The 40bps figure was NOT overwritten.** §29 established that both
measurements were correct on their own date. Overwriting 40 → 80 in place
would have made every already-recorded June 2026 decision re-price at a
cost it did not pay — a cost figure that does not match what actually
happened, which is R-002's own defect shape and precisely what this
registry's rule 2 exists to prevent (*"every lookup carries a date... it
returns the fee that applied then"*). So the change is modelled the way
the registry was built to model it:

| Schedule | Version | Effective | commission_bps |
|---|---|---|---|
| `KRAKEN_BTC_USD_SPOT_TAKER` | 1 | 2026-05-31 → 2026-07-31 | 40.0 |
| `KRAKEN_BTC_USD_SPOT_TAKER` | 2 | 2026-07-31 → open | **80.0** |

Verified resolution across the boundary — no gap, no overlap (`effective_to`
exclusive, `effective_from` inclusive):

```
2026-06-15 -> v1   40.0 bps/side ( 80.0 round trip)
2026-07-30 -> v1   40.0 bps/side ( 80.0 round trip)
2026-07-31 -> v2   80.0 bps/side (160.0 round trip)
2026-08-05 -> v2   80.0 bps/side (160.0 round trip)
```

`config/system.yaml`'s `round_trip_cost_bps` updated **80.0 → 160.0**, and
both cost sources now agree on the current figure (160.0 each) — R-002's
invariant intact.

**A real structural limitation this exposed, made explicit rather than
left implicit.** `config/system.yaml`'s `round_trip_cost_bps` is a single
**undated scalar**, while the registry is bitemporal. Now that the fee has
actually changed once, that scalar can only ever match the *current*
schedule — it structurally cannot express "80 before 2026-07-31, 160
after". A June-dated decision therefore resolves to 80 round trip while
the config constant reads 160, and **that divergence is the registry being
right and the scalar being date-blind, not a resurgence of R-002.** Pinned
by a named test (`test_the_undated_config_scalar_cannot_match_a_superseded_
schedule`) so it stays visible; if the config scalar is ever made
date-aware, that test should start failing and be retired deliberately.

**5 new tests** (734 total, from 731, zero regressions): the boundary-date
resolution across the fee change, the non-overlap guard (`CostRegistry`
raises on overlapping schedules — *"a registry defect, not a tie to
break"*), the R-002 same-number invariant re-pinned to a current-dated
event, and the undated-scalar limitation above. Notably
`test_t3_identical_arguments_return_identical_results` — which asserts
40.0 at `AS_OF = 2026-06-15` — **passed untouched throughout**, which is
the clearest confirmation that historical pricing was preserved rather
than silently rewritten.

**No recorded verdict reverses**, as predicted in §29 and re-confirmed
after the change: S023's KC1–KC3 pass (§28) prices against the ISUS
schedule, not Kraken; `trend_breakout_v1`'s MEASURED NULL RESULT and

> **MEASURED NULL RESULT — ANNOTATED 2026-08-13.** **`trend_breakout_v1`'s null IS SOURCED.** Commit `87724ee` (2026-05-22) carries the full verdict in its message: 255 candidate entries, +5.12 bps net, realization ~0.28, concluding *"retire v1, design v2 from a different premise."* It ran through the NON-FABRICATING research path — `run_calibration.py:361-362` fetches two genuinely separate series (1d and 4h JSONL), and `HistoricalFeatureBuilder.build` computes daily features from daily bars and 4H features from 4H bars, with no cross-assignment. The verdict was recorded as a COMMIT MESSAGE rather than a ledger entry, which is why a search of documents missed it: the earlier finding searched documents and not git history. **`mean_reversion_v2`'s nullity remains genuinely UNSOURCED** — no commit, no artifact, no numbers anywhere — and stands as PRE-DISCIPLINE HISTORY per the ruling of 2026-08-13, not struck because it may well be true and not relied upon because nothing can check it. **D-1 (ratified 2026-08-13)**: R-BV-1 is scoped BY ITS GROUND — invalidity attaches where the fabrication mechanism operated, both families computed from one series, not merely wherever a strategy read both. The calibration run is outside the ruling, so v1's null is **sourced AND VALID** and the v1 kill is well-supported. **D-3**: in the cost-impact argument this sentence belongs to, the `trend_breakout_v1` limb is valid and the `mean_reversion_v2` limb is unsourced — the argument rests on one sound limb and one that cannot be checked.
>
> **STRUCK 2026-08-19 — `87724ee`'s FIGURES ARE NOT REPRODUCIBLE UNDER R-TB-3.
> THE RETIREMENT STANDS. ONLY REPRODUCIBILITY IS STRUCK.** The 255 candidate
> entries, +5.12 bps net and ~0.28 realization cited above were measured
> through `run_calibration.py` → `RealCalibrationBuilder` →
> `HistoricalFeatureBuilder` — the very path this annotation vouches for —
> whose daily slice admitted bars on `b.ts <= current_h4_bar.ts` against an
> OPEN-stamped daily series. Measured at that call site and recorded there:
> **6163 of 7395 decision moments — 83.3% — read a daily bar that had not yet
> closed, reaching up to 20 HOURS ahead.**
>
> **THIS IS NOT THE DEFECT THE 2026-08-13 ANNOTATION CLEARED, AND THE TWO MUST
> NOT BE CONFLATED.** That annotation cleared **R-BV-1** — the fabrication of
> two bar families from ONE series — and it was CORRECT: the 1d and 4h series
> are genuinely separate, D-1's scoping-by-ground stands exactly as written,
> and nothing above is retracted. **R-TB-3 is a DIFFERENT defect**: two real
> series, one of them read before it had closed. *"Sourced AND VALID"* was a
> true finding about R-BV-1 and does not reach this.
>
> **THE BIAS RAN IN THE STRATEGY'S FAVOUR, SO THE NULL IS A STRONGER NULL.**
> `trend_breakout_v1` gates entry on `features.daily.trend_up` and
> `features.daily.adx_14` — a regime FILTER. Admitting an unclosed daily bar
> lets that filter select on up to 20 hours of the day it is about to trade,
> which for a long breakout is HELP, not noise. A strategy handed part of the
> answer still returned +5.12 bps net at ~0.28 realization; correcting the bias
> can only make that worse. **The v1 kill is better supported after this strike
> than before it.** *(Provenance: this direction is an a-priori argument from
> the mechanism — a filter selecting on partially-known outcomes — NOT a
> re-measurement. `87724ee` has not been re-run. Re-running it is not required
> for the retirement to stand; it would be required to state a FIGURE, which is
> why no corrected figure is stated here.)*
>
> **WHAT IS STRUCK, EXACTLY.** The three figures may not be cited as
> measurements of v1's edge, quoted into a later argument, or used as a
> baseline. Everything else in this annotation — the sourcing, the commit, the
> separateness of the two series, D-1, D-3 — is untouched, as is the retirement
> itself.
>
> **`MULTIPLE_COMPARISONS_LEDGER` ENTRY 1 IS UNAFFECTED — VERIFIED, NOT
> ASSUMED.** `kill_criteria.py:111-116` records the entry as the literal string
> *"v1 — trend_breakout — killed"* and **carries no numbers at all**. It
> records that a comparison was CONSUMED, not what the trial measured, and a
> consumed comparison stays consumed whatever its figures turn out to be.
> `comparisons_count()` returns `len(MULTIPLE_COMPARISONS_LEDGER) + 1` and
> reads no figure, so k does not move and the tests pinning
> `comparisons_count(True) == 5` are untouched.

`mean_reversion_v2` were already null, and higher cost only deepens a
null.

The one-day provenance misdating flagged at the end of §29
(`KRAKEN_BTC_USD_MEASURED_2026_05_31` vs actual fills on 2026-06-01) is
**still not corrected** — deliberately. Moving v1's `effective_from`
would change the answer for any lookup dated 2026-05-31, which is a
behaviour change nobody asked for. It is now recorded in the schedule's
own `stated_gaps`, so it surfaces on every estimate that carries it
rather than living only in this log.

---

## 31. Open item #1 (Sharia authority) formally DEFERRED with a disclosed
    limitation — explicitly not closed — logged 2026-08-05

Closing #1 was requested, considered, and **refused**, then deferred
instead at the operator's direction. Recording both the refusal and the
reasoning, because the refusal is the substantive part.

**Why it could not be closed.** The item's own Owner column reads
*"External — cannot be self-appointed."* Marking it resolved would not
appoint anyone; it would make the register assert something the code
actively contradicts:

- `EligibilityRegistry.g1_ready()` returns `False` while **any** record
  carries `ruling_authority=None` — and all three do (BTC-USD/kraken,
  SPUS/ibkr, ISUS/ibkr).
  > **[SUPERSEDED — dated correction appended 2026-08-05, original wording
  > above left intact.]** This was true of the code in front of me when §31
  > was written, and it was already wrong about the architecture. The
  > ratified ARCH-06 amendment (`d302b0f`, 2026-07-30) and its consequent
  > fix (`18c6d5e`) moved the ruling-authority requirement OFF G1 and onto
  > **G1-CERT**. §43 as redefined: *"G1 does NOT require `ruling_authority`
  > to be populated."* Master was running pre-amendment eligibility logic on
  > an unmerged branch divergence, so the behaviour quoted above was real
  > but superseded. **An empty `ruling_authority` costs certification, not
  > screening.**
- `register()` raises `RegistryMisuse` on any `APPROVED` claim without a
  named authority.
- `test_production_registry_g1_is_unpassable` asserts this deliberately;
  its own docstring says *"This is deliberate (DR02 S1), not a gap to
  close here."*

That is the same defect class this programme keeps catching — item #34's
*"an owner-signed rule silently contradicted by the values recorded"* —
and precisely what the milestone plan's M14 entry warns against in
advance: *"report this limitation explicitly rather than silently
substitute the interim DR02 scaffolding for a ruling it was never meant
to be."*

**What deferral means concretely.** Proceeds: backtests, KC evaluation,
Stage-1 scenario work, and — per M14's own text — even a full Stage-1
gate run, which *"can still execute and score everything except claim
Sharia conformance with a real ruling behind it."* Does not proceed: G1,
purification, Stage 0 exit, any `APPROVED` eligibility status, and any
Sharia-conformance claim.

**The limitation is mechanically disclosed, not merely documented** —
which is what makes deferral honest rather than convenient. Verified
live against the production registry:

```
g1_ready() -> False
  blocker: 3 of 3 records carry no ruling authority — the register is interim

resolve(BTC-USD/kraken) exclusions:
  - no Sharia authority appointed — this record is interim and cannot support G1
```

> **[SUPERSEDED — dated correction appended 2026-08-05, transcript above left
> intact as the genuine output of the code as it then stood.]** Post-merge,
> the same two calls return:
>
> ```
> g1_ready() -> (False, ['2 of 3 records carry no screening record —
>                        no sourced, versioned methodology is stored against them'])
>
> resolve(BTC-USD/kraken) exclusions:
>   - no Sharia authority appointed — nothing on this record is certified.
>     G1 approves the screening record and does not require this field;
>     G1-CERT does, and cannot be satisfied while it is empty
> ```
>
> Two things changed and they are separate. **(a)** The blocker is now about
> *screening records*, not rulings — the amendment's intended effect.
> **(b)** It reads "2 of 3", not "0 of 3", because the SPUS and ISUS records
> added during M13 were authored against the pre-amendment model and carry
> `certification_level=INCOMPLETE`. That is a live open question, not part of
> this correction — see the g1_ready() scoping proposal.

Every record answers with that exclusion attached; none can read as
`APPROVED`. **One real gap was found and closed while checking this:** the
pre-existing E10 test pinned the disclosure only on a *test* fixture
registry, not on `build_default_registry()` — the one the pipeline
actually uses and the one a gate run would report from. Added
`test_open_item_1_deferral_is_safe_only_while_production_discloses_it`,
which walks every production record and asserts the disclosure is present
and the status is not `APPROVED`. If that test ever fails, the deferral
has stopped being honest. 735 tests, zero regressions.

**To actually close #1:** a named authority, a date, and a scope. Then
`ruling_authority` gets set on the interim records, each record is
re-assessed for CONDITIONAL → APPROVED (**the authority's call, not
engineering's**), and `g1_ready()`'s tests are updated to the new truth.
Until then the item stays open in substance, whatever its label.

> **[PARTIALLY SUPERSEDED — dated correction appended 2026-08-05.]** The
> first two sentences stand: closing #1 still needs a named authority, and
> setting `ruling_authority` is still the authority's call. What changes is
> the *consequence* — populating it satisfies **G1-CERT**, not G1, which the
> amendment already released from that requirement.
>
> **FLAGGED FOR RULING, NOT RESOLVED HERE:** the clause *"and `g1_ready()`'s
> tests are updated to the new truth"* is now ambiguous rather than simply
> wrong. Written pre-amendment it meant "when an authority is appointed."
> Post-amendment it could mean that, or it could mean the tests already
> needed updating when the amendment landed — which they did, and two of
> them are now failing. The two readings imply different work and different
> owners. Not choosing between them.

---

## 32. IBKR session keepalive added, and the ISUS probe trade FILLED —
    the first real equity execution on this account (open item #36)
    — logged 2026-08-05

### The keepalive, and why it came first

Three consecutive live attempts had failed. Diagnosing the third showed
the iserver session is **not durable**: it reported `authenticated: true`
immediately after a gateway restart and `authenticated: false` a few
minutes later, with `POST /iserver/reauthenticate` returning `"triggered"`
without reviving it — only a fresh browser login restored it.

Root cause: `/tickle` is the documented keepalive, and the adapter called
it **exactly once**, in `connect()`, then never again. Nothing held the
session open. Notably the `heartbeat()` method removed earlier this day
(§26's fix) was almost certainly intended as this keepalive — it was just
pointed at `/iserver/heartbeat`, which does not exist. Removing it was
still correct (it 404'd and blocked `connect()` outright), but it explains
why nothing was holding the session: the intent existed, the endpoint
never did.

**This was treated as a precondition for the trade, not a follow-up**, on
a safety argument: the authorized sequence is buy → confirm fill →
immediately sell, and a session lapsing *between* a filled buy and its
liquidating sell would strand a real open position with no working
connection to close it — strictly worse than the stalls already seen.

Added `IBKRAdapter.keepalive()` (tickles only once the interval has
elapsed; cheap to call every poll iteration), `seconds_since_tickle()`,
and on the wrapper `LiveIBKRAdapter.keepalive()` plus `is_session_live()`
— the latter because *keeping a live session alive* and *resurrecting a
dead one* are different things, and that distinction is what all three
failures turned on. The clock is injected, so interval logic is
deterministic and the 10 new tests never sleep. Two of my own errors were
caught by those tests (an off-by-one in expected tickle count, and an
assertion written to read after the loop's final advance); both are
corrected with the reasoning left in place.

### The trade

Pre-flight, as instructed, before submitting anything: a fresh snapshot
showed a genuine two-sided quote — **bid 7674 × 23, ask 7686 × 365** —
materially unlike the two prior attempts, where both sides were empty
strings. Proceeded.

Routed through the real compliance path (`EligibilityRegistry` →
`ShariaComplianceGate` → `submit_order()`) and the corrected connector.
Compliance returned `allowed=True, reason='OK'` against ISUS's CONDITIONAL
interim record.

| Leg | Order ID | Result |
|---|---|---|
| BUY 1 share MKT | `561153232` | **Filled @ 7681.00 GBX**, confirmed t+5s |
| SELL 1 share MKT | `561153233` | **Filled @ 7668.00 GBX**, confirmed t+5s |

Both legs confirmed by a *real* fill (`cum_fill` moved to 1.0 with an
average price returned), not merely `PreSubmitted` — the distinction the
instruction specifically required after the earlier attempts sat at
`PreSubmitted` indefinitely.

**Position confirmed FLAT.** Authoritative from IBKR's own ledger, not
inferred: cash £5,000.00 → **£4,993.87**, `stockmarketvalue: 0.0`,
`position: 0.0`, `realizedpnl: -6.13`.

### Realized cost — and why the headline number must NOT be used

```
Notional (1 share @ 7681 GBX)  : £76.81
Realized all-in loss           : £6.13   -> 798 bps round trip (399 bps/side)
  price legs (7681 -> 7668)    : £0.13   ->  16.9 bps round trip (8.5 bps/side)
  implied commission (residual): £6.00   -> £3.00/side = 391 bps/side
```

Commission is not itemised by the Client Portal API, so the split is
arithmetic — but it lands on **exactly £3.00 per side**, which is
precisely IBKR's published UK minimum that Decision 2 already cited
(*"£3 flat under £6,000 / 0.05% above"*). That is a clean confirmation of
the commission **model**, not a coincidence.

**798 bps round trip is a fixed-fee artifact of a £77 trade, not ISUS's
cost.** The same £3/side scales as:

| Notional | Commission |
|---|---|
| £1,000 | 30.0 bps/side |
| **£6,000** | **5.0 bps/side** |
| £10,000 | 3.0 bps/side |
| £50,000 | 0.6 bps/side |

At £6,000 it is 5.0 bps/side — **exactly** the figure Decision 2 registered
on the reasoning that it "converges to 5bps at realistic size". The
interim schedule's commission assumption is therefore confirmed correct
for realistic size by this measurement rather than contradicted by it.

Spread came in **better** than assumed: ~8.5 bps/side realized against the
schedule's conservative 20 bps/side placeholder.

**So this measurement does NOT replace the interim ~25 bps/side ISUS
schedule, and the schedule is left untouched.** It is n=1, at a size where
the minimum-fee floor dominates — the same distortion already logged for
Kraken's own small measurements. What it *does* establish, and this is the
transferable part: the commission structure is a **£3 flat fee**, not a
percentage, and the schedule currently models commission as flat bps —
which is only right at one notional.

**Recommendation, not applied:** `CostSchedule` already has a
`commission_flat_usd` field that `price()` amortises correctly over size
(`flat_bps = commission_flat_usd / size_usd * 10_000`). Modelling ISUS's
£3 as a flat fee rather than 5 fixed bps would make its cost correct at
*every* size instead of only at £6,000. Blocking detail worth naming: that
field and `size_usd` are USD-denominated while ISUS trades in GBP — the
registry has no currency dimension, so this needs a decision, not a quiet
edit.

### Status

Open item #36 is **substantially advanced but not closed here.** Its own
text asks for *"a real IBKR account, real fills, at whatever tier/commission
structure is actually used"* — that now exists, and the commission
structure is known. Whether one £77 fill constitutes a *measured equity
cost schedule* is a judgment call, and the honest answer is that the
commission model is measured while the spread component rests on a single
observation. Left open pending that call and, ideally, one
realistically-sized fill.

---

## 33. §18's Module 3 line SIGNED — scope ruled to the EODHD reading,
    CSI deferral recorded — logged 2026-08-05

**Ruling (Hussain, 2026-08-05): the EODHD-verified scope satisfies
"Module 3 complete". CSI Data / S049's deferral is recorded, not counted
as met.** §18's checkbox is signed accordingly — by appending a
superseding `[x]` line beneath the original, the same convention the
Module 1 pair already established in that block, rather than editing the
unchecked line in place.

This closes the question §19 raised and expressly declined to answer:

> *"Read as 'the 11 non-commodity wave-1 rows have a verified data
> source' — the condition this build's stated scope actually needs — it
> is met as of this entry. Read as 'every vendor in the original
> handover, including CSI' — it is not, and won't be while CSI stays
> deferred. Whether that satisfies §18's 'no backtest... until the last
> two are signed' gate for the non-commodity rows specifically is a
> programme-status call, not an engineering one — surfaced here, not
> decided here."*

**The first reading governs.** Evidence is §19's live sample-pull
verification against real returned data (Lehman through the actual 2008
collapse, J.C. Penney, Apple across its 4:1 split with `adjusted_close`
continuous) — presented there for human determination, which this ruling
supplies.

**What this signature does NOT cover, stated so it cannot be read
broadly later:** CSI Data remains deferred. S049 (Copper/Gold Ratio
Macro) is not data-ready and is not made so by this ruling. Any future
claim that "Module 3 is complete" means the EODHD scope only.

**Freeze-block status after this signature.** §18's two outstanding
lines were Module 1 and Module 3. Module 1 was signed 2026-07-29 (in its
corrected form, with V deferred to open item #26 — since **resolved**,
see §27). Module 3 is signed here. **Both are now signed**, so §18's
condition — *"No backtest of any library candidate begins until the last
two are signed"* — is satisfied going forward, and the programme status
of **AWAITING DATA INFRASTRUCTURE** set in §18 no longer holds.

**Sequencing point recorded rather than glossed:** S023's backtest
(§25/§28) ran *before* this signature, i.e. while §18's Module 3 line
was still unchecked. The evidence S023 produced is unaffected — it was
directed work, run against real data through the real pipeline, and the
data source it used is precisely the EODHD scope this ruling now
confirms as sufficient. But the freeze block's own precondition was not
formally signed at the time the backtest began, and the order in which
those two things happened is recorded here rather than left for someone
auditing the sequence later to discover. This is a governance-sequencing
note, not a finding against the result.

**Still open before M13 can close:** the final KC1–KC5 verdict. KC1–KC3
PASS (§28); KC4 and KC5 remain unevaluated, KC4 blocked on an unspecified
deflation function and KC5 on an undefined equity validator set. §18's
freeze block is now fully signed, but the milestone's Definition of Done
requires both a signed freeze block *and* a final verdict.

---

## 34. FINAL VERDICT — S023's Phase-1 result is the recorded outcome.
    NOT PROMOTED. Milestone 13 closes — logged 2026-08-05

**Ruling (Hussain, 2026-08-05): S023's Phase-1 result IS the recorded
outcome.** M13's Definition of Done — *"a dated, signed freeze block and
a final KC1–KC5 verdict, recorded either way"* — is satisfied: the freeze
block was signed at §33, and this is the verdict.

### The verdict

**S023 (Breadth Advance/Decline — Zweig Breadth Thrust): NOT PROMOTED.**

| Criterion | Bar (§6) | Measured | Verdict |
|---|---|---|---|
| KC1 | ≥ 1.25× comparator return-per-maxDD | **3.423×** | **PASS** |
| KC2 | ≥ 50% of comparator net total return | **1.333×** | **PASS** |
| KC3 | survives removing largest drawdown-avoidance episode | 27.34 vs 10.56 | **PASS** |
| KC4 | KC1 margin survives deflation for §7's ledger count | — | **NOT EVALUATED** |
| KC5 | clears KC1 on a majority of qualifying cross-asset validators | — | **NOT EVALUATED** |

Measured on ISUS, 2015-01-05 → 2026-08-03, 2,859 bars, 16 trades, 10.0%
time in market: candidate +344.69% return / 9.53% maxDD / 36.16
return-per-maxDD against buy-and-hold ISUS +258.56% / 24.48% / 10.56.
Full method, verification and caveats at §28.

**Not promoted, and the reasoning is not "it failed".** It cleared every
criterion that was actually evaluable. It is not promoted because **two
of five pre-registered criteria could not be evaluated at all** — and §6
is explicit that clearing only the naive bar is a FAIL (KC4's own
wording). A candidate that has passed 3 of 5 has not passed §6. Promotion
on a partial verdict would be precisely the restatement-after-the-fact
that §46.11 warns of and that §9 bans.

### Why KC4 and KC5 were not evaluated

Neither is an engineering gap and neither was skipped for convenience.
Both are bars written without a method:

- **KC4** requires the KC1 margin to *"survive deflation for the number
  of ideas tried so far"* but names no deflation function. FIX4 §3.1
  governs deflation programme-wide via cumulative `k_eff`, but in
  Sharpe/t-statistic space, while KC1's margin is a return-per-maxDD
  ratio. **No bridge is specified in §6, in FIX4, or anywhere in the
  vault.** Inventing one would have manufactured a pass or a fail out of
  a choice nobody registered. For the record, §7's ledger stands at 4
  consumed comparisons (v1, v2, v3, the SMA-50 BTC diagnostic; v4
  consumes none per §15's ratified treatment); S023 would be the 5th.
- **KC5** requires clearing KC1 on *"a majority of qualifying
  crash-inclusive assets"*, but "qualifying" was defined for the crypto
  phase (§8's *"remaining qualifying coins"*). S023 trades ISUS, an
  equity ETF. No equity validator set exists.

Both remain open and are the first thing any future candidate hits.

### What this outcome is worth

Per the milestone plan, *"a killed v4 is exactly as valid an outcome as a
promoted one"* and §46.1's framing that *"a run that correctly refuses to
trade is a PASS"*. This is that shape of result. Concretely, M13
produced:

- The first candidate ever built against the real strategy interface and
  run through the real pipeline end to end — compliance → features →
  alpha → cost registry → economics → kernel.
- The first candidate ever measured against §6 at all.
- A real, verified measurement (§28) that survives three independent
  cross-checks.
- Two specification gaps (KC4, KC5) surfaced as *blocking* rather than
  papered over — which is the mechanism working, since a candidate that
  looked good was the thing that exposed them.

### Caveats carried forward, not discharged by this ruling

Recorded at §25/§28 and unchanged: the exit mechanics (1200bps target,
800bps stop, 90d horizon) were an engineering choice, not pre-registered
— verified fixed before the first run and never adjusted after, so §9 is
not breached, but KC1–KC3 test entry-plus-those-exits as a package.
Return-per-maxDD structurally favours a strategy in the market 10% of the
time. The 50bps cost is an unmeasured interim figure. PIT constituents
are approximated by the current S&P 500 list applied retroactively. And
this account has never achieved a fill on ISUS at a realistically-sized
trade.

**S023 is not killed either.** It is recorded as **not promoted, with
KC4/KC5 outstanding** — available to complete if those two are ever
defined, without re-running Phase 1.


---

## §33 — The strength problem, measured: why #54 refuses, and what would change it

**Date:** 2026-08-21. **Not a promotion, not a backtest.** A search across the
244-row library for a strategy able to clear `economics.py`, followed by two
probes on data the estate already holds. Every figure below is on the
DEVELOPMENT span with the §46.9 holdout reserved first and untouched.

### THE BAR IS TWO-DIMENSIONAL, AND THAT WAS NOT WRITTEN DOWN ANYWHERE

`economics.py` refuses on the FIRST limb that fails, so the surviving record
named only one of them. There are two, and they pull in opposite directions:

    edge limb        gross_edge_bps  >=  (min_edge_to_cost / haircut) x cost
                                     =   (2.0 / 0.5) x cost  =  4.0 x cost
    confidence limb  confidence      >=  min_confidence  =  0.55

and `confidence` is not a free parameter: `EmpiricalBucketForecastModel` sets
it to `hit_target_rate`. **So the second limb is a hit-rate floor of 55%.**

R1 — BASIS: `config/system.yaml` (min_edge_to_cost 2.0 per R-ECON-1, haircut
0.5, min_confidence 0.55); `alpha/empirical_bucket_forecast.py` for the
confidence identity.

### WHAT THE BAR IS, IN BPS, BY VENUE

| Venue | Round-trip cost | Gross edge required |
|---|---|---|
| kraken BTC-USD (v2, 80bps/side) | 160 bps | **640 bps — 6.40% per round trip** |
| ibkr ISUS @ £5,000 notional | 52 bps | 208 bps |
| ibkr ISUS @ £500 notional | 160 bps | **640 bps** |

**The equity bar moves with account size**, because the ibkr commission is a
FLAT £3/side that the registry models as fixed bps — the limitation already
pinned by `test_isus_ibkr_interim_resolves_to_25bps_per_side_with_stated_gaps`,
here showing what it costs. Below ~£1,200 notional the equity venue is no
cheaper than Kraken. **The gate's verdict is therefore partly a
capital-allocation fact, and nothing in the system expresses that.**

### THE SEARCH

Screened on TRADE SHAPE rather than on the panel's conviction, because
conviction records panel agreement and the gate asks about edge per round
trip. Slow-clock timing-shape strategies with a slot verdict: **three**, of
which one is neither rates nor credit — **S096 Faber TAA**. Crypto has
nineteen candidates on a weekly-or-slower clock and the best carries
conviction 0.45; none is slot-verdict at a slow clock.

### PROBE 1 — S096 FABER TAA ON ISUS (n=11 round trips, 104 dev months)

Parameters a priori: Faber's published 10-month MA, monthly check, cash
default. Nothing fitted.

    mean gross edge  +277.0 bps      median  -177.5 bps
    hit rate          4/11 = 36%     mean hold 6.5m, 1.27 trades/yr
    best +2694.4      worst -621.7

**Clears the edge limb at 2.77x realistic (bar 2.0x) and FAILS the confidence
limb at 0.36 (bar 0.55).** The system would refuse it on
`CONFIDENCE_TOO_LOW`, and would be right to:

    drop the single best trade -> mean +35.3 bps
    drop the best two          -> mean -227.2 bps  (NEGATIVE)
    the top trade is 88% of the summed edge

Both winners are 19-month holds; nine of eleven trades are <=8 months and
seven of those lose. **The mean describes none of the trades.** It does not
clear on Kraken at any reading.

### PROBE 2 — MAF04 PRICE-TO-MA STRETCH ON ISUS (2195 dev bars)

The mirror shape. Nine a-priori configurations (MA {20,50,100} x entry z
{-1.5,-2.0,-2.5}), **all nine recorded, losers included**, so the selection
is itself measurable.

    confidence limb: cleared by 9 of 9   (hit rates 0.61 - 0.84)
    edge limb      : cleared by 1 of 9
    BOTH           : ma100_z1.5 only - mean +255.2 bps, hit 0.70,
                     realistic edge-to-cost 2.45x, n=20 trades

**And it does not survive deflation.** Measured through the layer built the
same day:

    PSR = 0.974  ->  DSR = 0.814  (NOT significant at the paper's 95%)
    deflated against E[max SR] = 0.274 over N=9 trials, T=20
    return_shape: n=20, LOW CONFIDENCE (n<70), worst trade = 52% of all loss

The winner is the best of nine tries, and the multiplicity correction says so.
**This is the first result in the programme that the raw numbers passed and
the measurement layer refused.**

### THE FINDING

**No strategy tested clears the bar on evidence that survives deflation** —
but the failure is now specific rather than general:

1. **Kraken/crypto is structurally closed to strategy selection.** 640 bps
   gross per round trip is beyond every slow-clock candidate in the library.
   The lever there is COST, not signal, and no search will change that.
2. **The two limbs select opposite payoff shapes.** Trend clears edge and
   fails hit rate; mean reversion clears hit rate and mostly fails edge. The
   gate admits only the corner where both hold, and one configuration of one
   strategy reached it.
3. **n is the binding constraint, not edge.** MAF04's winner fails on 20
   trades from 9 trials. The fix is more trades and fewer trials — a WIDER
   UNIVERSE, not a better signal. That is the cross-asset loop, and it is
   built.

### NOT DONE, AND WHY

- **Nothing promoted.** MAF04 is a candidate, not a strategy. The holdout is
  still unread and stays that way.
- **The notional is not chosen.** It changes the verdict and it is a
  capital-allocation act — the same class as the registered cross-class
  universe ruled on 2026-08-13, and not mine to take.
- **`_ORDER_BLOCKED_TRANCHE`'s note says "14x round-trip cost"**, which
  matches neither the current 4.0x nor the pre-R-ECON-1 7.0x. Stale; flagged,
  not yet struck.
- **PEAD (S086/S088/S193, slot verdicts, conviction 0.81-0.89)** is the
  strongest untested candidate in the right corner — high hit rate AND
  concentrated per-event drift — and is BLOCKED ON DATA: the estate holds no
  earnings dates or estimates. EODHD is already wired for bars and actions.

---

## §34 — S023's breadth was survivorship-biased. Measured 2026-08-24: real, directional, and it did not move the signal.

> **FIGURES SUPERSEDED 2026-08-24 — see §36.** The parser that built
> this measurement was itself dropping companies that left the index (41
> of 407 change rows), so the departed population was under-counted on
> BOTH sides of the comparison. The conclusion below — real, directional,
> too small to move the signal — is unchanged and the thrust counts are
> identical, but every figure in this section is superseded by §36's.
> Read them there.

**The measurement, first.** Three breadth series over the same 2,922 days,
differing only in which names are members on each date:

| definition | mean ratio | Zweig thrusts 2015-2026 |
|---|---|---|
| current roster applied backwards (biased) | 0.5258 | 14 |
| Wikipedia point-in-time | 0.5226 | 14 |
| hanshof 2015 snapshot | 0.5220 | 15 |

rho 0.9967 against the Wikipedia reconstruction, 0.9898 against hanshof.

**The bias was real and it pointed the predicted way.** The biased series
reads high by 0.32 percentage points against BOTH independent
reconstructions. Names leave the index for underperforming, so a ratio
computed over survivors is inflated. Direction confirmed, not assumed.

**And it was far too small to matter.** The thrust count — the thing S023
actually trades — is unchanged. Breadth is a ratio over ~490 names; the
correction adds and removes a handful per date and they largely cancel.

**The check on the reconstruction is that the two independent histories agree
with each other more closely than either agrees with the biased build**:
0.5226 and 0.5220, against 0.5258. Two differently-sourced membership
histories converging is evidence the reconstruction works rather than merely
runs.

**So the PIT series is adopted because it is correct and free, NOT because it
changed a verdict.** Under R3, where a build does not move the verdict, that
is the finding — and the finding here is that S023's breadth signal was not
inflated in any way that mattered. That is now measured, in both directions,
rather than assumed in either.

### What made the defect survivable, which is the more useful part

The builder's README disclosed the bias honestly. Three things let it reach a
scored result anyway:

1. **The caveat lived only in prose.** The provenance sidecar — the artefact a
   consumer actually reads — said nothing. It now carries the bias, the
   measurement, and a `superseded_by`.
2. **The tell reads as a quality signal.** *503 of 503 tickers succeeding,
   zero failures.* A survivorship-free build of the same window fails on ~5 of
   726, because delisted names genuinely stop reporting. **Zero failures was
   the fingerprint of the defect, not assurance against it.**
3. **A guard built to catch missing data was blocking the fix.** EODHD's
   truncation check refuses a short series and cannot tell a page cap from an
   acquisition — so it refused exactly the 233 departed names whose collection
   removes the bias. `expect_delisting=True` now separates the two.

**Also corrected: the reconstruction's own horizon.** Its first draft returned
the log's oldest row, 1976-07-01, which would have let `members_on("1980")`
answer confidently with something close to today's roster — the survivorship
bias reappearing through the very property built to bound it. The horizon is
measured from log density instead and computes to 2011-01-01. A second draft
set the density threshold at 10 and admitted 2009 and 2010 on 13 and 11
recorded changes against a real turnover of ~20-25 names a year; 15 is about
two thirds of true turnover and is the threshold that stands.

Full measurement, stated gaps and rename drift:
`artifacts/breadth_survivorship_measurement_2026-08-24.md`.
Pinned by `tests/test_index_membership.py` (23 tests). Suite 2,879 collected,
2,873 passed, 6 skipped.

---

## §35 — S023 KILLED. Zweig breadth thrust on ISUS fails KC1, KC2, KC3 and KC4 unanimously.

**Verdict: KILL.** Every criterion that could be evaluated fails, and they
fail in agreement.

| criterion | result |
|---|---|
| KC1 return-per-maxDD | **FAIL 0.19×** — 2.20 vs buy-and-hold ISUS 11.57, floor 1.25× |
| KC2 return floor | **FAIL** — ratio 0.209 over 6 closed trades |
| KC3 episode robustness | **FAIL** — evaluated, does not survive |
| KC4 Hansen SPA vs buy-and-hold | **FAIL** — p_consistent 1.0000 against α=0.05 (R-KILL-4) |
| KC5 cross-asset | not evaluated — one instrument; KC5 needs three |
| PBO | 7.7% (not overfit) |
| edge decay | 65% of early edge gone · MATERIAL |

**Not one configuration in the grid clears the floor.** hold63 0.65, hold126
2.20 (the pre-registered candidate), hold189 2.09, hold252 4.76 — against a
buy-and-hold comparator of 11.57. The best configuration in the sweep is still
less than half the comparator, so this is not a parameterisation that was
badly chosen; the rule loses to holding at every horizon tested.

**Why it loses is not mysterious.** Ten thrusts fire after warmup, merging
into 6 held positions. The rule is out of the market roughly two thirds of a
window in which ISUS rose 267%. A long-only timing rule that sits out most of
a bull market cannot beat holding on return-per-maxDD, and KC1 is exactly the
question of whether timing beat holding.

### What was and was not Zweig's

R1 — BASIS: primary source cited, with one substitution and one construction,
both named at the site.

- **Zweig's:** the 10-day EMA, the 0.40 and 0.615 thresholds, the 10-day
  travel window (*Winning on Wall Street*, 1986).
- **Substituted, stated:** Zweig defines the indicator on **NYSE** breadth;
  this measures **S&P 500** breadth, a narrower large-cap universe. The
  thresholds were NOT re-fitted — re-fitting them on the data that scores the
  result is the overfit the apparatus exists to deflate.
- **Constructed, stated:** Zweig specifies **no exit**. He reported forward
  returns at 6 and 12 months. The holding period is therefore a swept
  parameter with 126 bars pre-registered as the candidate, and the exit rule
  is this programme's, not his.

**This kill is against the rule as specified.** A different exit — a trailing
stop, a breadth-based exit, a regime overlay — is a different strategy and
would need its own mechanism, its own pre-registration and its own run.

### The survivorship correction did not save it and did not sink it

S023 was the reason the breadth series was rebuilt: its `Feasibility 3` floor
held it at Level 2 on exactly one blocker, *"PIT-derived breadth data,
point_in_time_constituents not built"*. That gap closed 2026-08-24 (§34), and
the correction moved the thrust count by nothing (14 vs 14 over the full
series). **S023 was then killed on its own merits, over clean data.** Both
halves matter: the strategy did not die of a data defect, and it was not
rescued by removing one.

### Two recording defects found and fixed in the course of it

Both were in how the result was written down, not in the result. KC1, KC2 and
KC3 are identical across every row.

1. **KC1 never reached the permanent record — on ANY run this programme has
   made.** `measurement_runner` reads `kc1_ratio`; both runner scripts passed
   `kc1_return_per_maxdd`, which is its OUTPUT name. The verdict was dropped
   silently and the record then read *"no kill_criteria result supplied for
   this run"* — indistinguishable from a run that never computed it. Every
   kill in this programme rests on KC1, and the machine-readable record of
   those kills said the field was absent. S076, S096, MAF04 and S207 have been
   re-run and now carry theirs.
2. **KC4's benchmark defaulted to cash.** `spa_test` defaults
   `benchmark_returns` to a zero series, so the first run reported KC4
   p=0.0295 "superior" directly beneath KC1 FAIL at 0.19×. Both were true and
   they answered different questions — the rule beats cash and loses to
   holding ISUS. Re-scored against buy-and-hold: p=1.0000, FAIL.

Superseded rows are retained and marked (`S023-SUPERSESSION-2026-08-24`);
pinned by `tests/test_kill_criteria_reach_the_record.py` and
`tests/test_strategy_library.py::test_s023s_two_superseded_rows_are_marked_as_superseded`.

Suite 2,888 collected, 2,882 passed, 6 skipped.

---

## §36 — CORRECTION to §34: the reconstruction had a survivorship bug of its own, found only by cross-reference

**§34's headline conclusion survives. Its figures do not, and the reason it
survived is worth more than the figures.**

On 2026-08-24, challenged on why the membership list had been cross-referenced
against only one source, a proper comparison was run against `hanshof`'s full
daily history (1996-2025, 3,483 rows) rather than the two snapshots used
before. Agreement degraded monotonically going back — 96.5% in 2025 to 76.2%
in 2011 — and diagnosing it found a parser defect.

### The defect

Wikipedia's change log has columns
`date | added | added-name | removed | removed-name | reason`. **A removal with
no replacement leaves the two added cells empty:**

```
|| June 30, 2026 || || || CAG || [[Conagra Brands]] || Market capitalization changes.
```

`_cells` ended with `[c for c in out if c != ""]`, which dropped empty cells
and shifted every later cell left. `cells[1]` — the ADDED column — picked up
the REMOVED ticker. **A company that LEFT the index was recorded as having
JOINED it**, so the walk backwards discarded it before that date instead of
restoring it, and the name vanished from every historical roster.

**41 of 407 rows took that path.** Conagra, Eastman Chemical, Gap, CarMax,
Macy's, VF Corp, Vornado and Dentsply among them — every one a company that
left the index, which is to say precisely the population whose absence IS
survivorship bias. The module built to remove survivorship bias was
reintroducing it through its own parser.

### Why nothing internal caught it

**The rosters were the right size and every ticker in them was real.** 492
against a true ~503 is a 2% shortfall, well inside anything a size check would
tolerate. The fingerprint was elsewhere and was not being looked at: the log
parsed to 42 add-only rows and **exactly zero remove-only rows** — an
asymmetry no real index history produces. That is now asserted against the
live page.

*This is the answer to "why cross-reference at all".* Every internal check
passed. Only an independently-sourced membership history exposed it, and only
after the comparison was done properly rather than at two dates.

### Corrected figures

| | §34 (buggy parser) | corrected |
|---|---|---|
| departed companies fetched | 233 | **251** |
| universe | 726 tickers | **744** |
| members per date | 490–502 | **502–507** |
| wiki PIT mean ratio | 0.5226 | **0.5223** |
| mean difference vs biased | +0.00320 | **+0.00359** |
| rho | 0.9967 | **0.9964** |
| Zweig thrusts (biased / PIT / hanshof) | 14 / 14 / 15 | **14 / 14 / 15** |

Agreement with hanshof improved in **every** year of the window — 2011 rose
76.2% → 78.6%, 2015 81.2% → 83.9%, 2025 96.5% → 97.6%.

### What the conclusion was and still is

**Unchanged: the bias is real, directional, and too small to move the signal.**
The thrust count is identical, and the mean difference moved from 0.32pp to
0.36pp — slightly larger, in the same direction, which is what closing a
survivorship hole should do.

**But note how it survived.** The parser bug removed companies that left the
index — the same population, in the same direction, as the bias being
measured. Both the biased series and the "corrected" one were under-counting
departures, so the difference between them was understated. **The conclusion
held because the error was in the direction that shrinks the measured gap, not
because the measurement was sound.** Had it gone the other way, §34 would have
reported a clean result over broken data.

### Also fixed

Two remaining disagreement classes were diagnosed rather than assumed:

- **Renames are benign.** 16 pairs confirmed the same company by identical
  EODHD closes (ANTM/ELV, ABC/COR, CTL/LUMN, MYL/VTRS, FB/META and others).
  EODHD backfills a renamed company's full history under its CURRENT ticker,
  our reconstruction uses current tickers, and the old symbols never enter our
  universe — so each company is counted once, correctly. Verified: **zero
  double-counted pairs** at 2015, 2018 and 2021.
- **hanshof is the incomplete one early**, not us. Its roster is 447 names in
  2011 against a real index of ~500, which is most of what still shows as
  "ours only".

`STRATEGY_HISTORY.md` §35's S023 kill was re-run on the corrected series:
**KC1 0.182 (was 0.19), KC2 0.200, KC3 FAIL, KC4 p=1.0000. The kill stands
unchanged.**

Pinned by five new tests in `tests/test_index_membership.py`, including the
remove-only-rows assertion against the live page. Suite 2,893 collected,
2,887 passed, 6 skipped.

---

## §37 — S054 DECLINED on evidence, not killed on performance: 3 crisis episodes in 13.9 years

**Verdict: NOT SCOREABLE.** S054 is the first strategy tested on FRED macro
data and the point-in-time universe, and it does not fail — it cannot be
measured.

### What fires, and how rarely

| trigger | source | days | episodes |
|---|---|---|---|
| T1 VIX > 40 | FRED VIXCLS | 45 | 6 |
| T2 HY OAS > 800bps | FRED BAMLH0A0HYM2 | **unavailable** | — |
| T3 >80% of PIT universe below 200d MA | built in-house | 69 | 8 |
| **≥2-of-3 FIRES** | | **32** | **3** |

The three episodes: **2011-08-08→10-03** (euro crisis / US downgrade),
**2020-03-09→04-21** (COVID), **2025-04-07→08** (tariff shock). Over 13.9
years.

**Three independent episodes cannot carry KC1–KC3.** KC1 would describe
whichever crisis dominates; KC3 removes the largest episode and re-measures,
which here deletes a third of the evidence by construction. The floor is
declared a priori at five episodes and stated in the runner, because the
threshold decides the outcome.

### The missing trigger is bounded, not guessed

FRED's keyless endpoint serves 793 rows from 2023-08-25 for BAMLH0A0HYM2
**whatever window is requested** — `cosd` and `coed` are ignored for this
series, while VIXCLS honours them and returns 7,732 rows to 1997. The ICE BofA
family appears licence-restricted on the public graph endpoint; the
authenticated FRED API needs a free key nobody has registered.

**No substitute was made, and that is the point.** The 800bps threshold is
calibrated to high-yield OAS; a Baa-spread stand-in sits near 2% and would
never reach it, so swapping the series would silently change the ruled
strategy. Hussain's Section G names BAMLH0A0HYM2 by ID.

**What T2 could do is bounded WITHOUT the credit data.** T2 fires the rule only
by pairing with T1 or T3, so S054 can never fire outside their union. That
union is **10 episodes** — so obtaining T2 *might* lift S054 over the floor,
and this decline is one a data decision can reverse. That distinguishes it
sharply from a kill.

### Descriptive only, and labelled as such in the record

| hold | trades | ret/maxDD | total | worst trade |
|---|---|---|---|---|
| 21 | 3 | 3.75 | 42.9% | +10.2% |
| 63 | 3 | 3.83 | 53.5% | +14.9% |
| 126 | 3 | 11.12 | 90.0% | +18.8% |
| 252 | 3 | 13.59 | 161.8% | +33.7% |
| *buy-and-hold ISUS* | — | *19.67* | *481.4%* | — |

**Every trade was profitable at every horizon** — worst +10.2%. That is
suggestive and it is not evidence: three observations, all crisis entries,
in a window whose benchmark returned 481%. Recorded so the hypothesis survives
for retesting, explicitly not as a result.

### The window was too short and nobody had noticed

The stack ran from 2015 for no reason beyond when the ISUS file was first
pulled, and that discarded **four VIX>40 crisis episodes** including the GFC
and August 2011.

- **Prices** now start 2010 (ISUS.LSE reaches 2008-01-22). Verified against the
  existing file bar-for-bar: 2,928 common bars, **worst relative difference
  0.00e+00** — the same series, not a re-based one.
- **The window** now starts at the *membership horizon*, 2011-01-01, not at a
  round number. The GFC stays out of reach and that is a real limit, honestly
  bounded: Wikipedia's change log is too sparse before 2011, so a 2008 breadth
  figure would be today's roster applied backwards — the bias the whole PIT
  rebuild exists to remove.
- Universe grew 744 → **806 tickers**; breadth series 2,922 → **3,926 rows**.

**S023's kill was re-run on the longer window and stands**: KC1 0.273 (was
0.182), **9 closed trades over 15.6 years** instead of 6 over 11, KC2 0.224,
KC3 FAIL, KC4 p=1.0000. Better-supported, same verdict.

### New derived series

`%-of-PIT-universe-below-200-day-MA`, 3,932 days from 2011-01-03. Median
34.7%, range 3.2%–96.8%. Built over point-in-time membership, so it does not
inherit the survivorship defect of the current-roster build. It is trigger 3
here and is reusable by any strategy conditioning on participation.

Suite 2,893 collected, 2,887 passed, 6 skipped.

---

## §38 — The 144 unassessed, triaged: the bottleneck is rulings, not data

**The premise was wrong and measuring it was the point.** 244 strategies, 7
tested, and the assumption was that data and vendor cost were the constraint.
They are not. Of 244: **81 rejected, 19 in the assessed queue, and 144 never
adjudicated or feasibility-assessed at all** — 107 at verdict `review`, 37
slotted with no feasibility level.

Worse, the 37 slotted ones were assessed against a stack that held no
point-in-time membership, no survivorship-free breadth, no participation
series and no macro data. Their assessments went stale in the direction that
matters.

### What actually stands in the way, across the 144

| bucket | n | who unblocks it |
|---|---|---|
| **needs adjudication first** (`review`) | 84 | the panel — has not decided to pursue |
| **needs an instrument ruling** (`slot`) | 25 | Hussain — one ruling each |
| **read the spec** (classifier abstained) | 21 | a human read |
| **blocked on a vendor** | 14 | a purchase |

**Only 14 of 144 are blocked on data.** 109 are blocked on a decision nobody
has made.

### What the stack was MEASURED to hold, 2026-08-24

Probed against the live subscription, not recalled — the S023 README's
*"confirmed unavailable from EODHD"* is what recalling produces.

| requirement | held | evidence |
|---|---|---|
| OHLCV | **yes** | 806 PIT tickers cached 2010-2026 |
| BREADTH | **yes** | built this week: 3,926-row PIT series + participation |
| MACRO | **partial** | FRED wired; BAMLH0A0HYM2 licence-restricted |
| EVENTS | **partial** | `/div` and `/splits` REACHABLE (dividends carry declaration/record/payment dates to 2012); `/calendar/earnings` **403** |
| SENTIMENT | **partial** | `/sentiments` REACHABLE — 2,181 daily rows/symbol from 2016-02-19; `/news` ignores `from`, so no headline history |
| FUNDAMENTALS | no | 403 — plan limit, not data limit |
| INSIDER | no | 403 |
| INTRADAY | no | 403, EOD-only plan |

**Two of these were surprises and both widen what is testable:** dividends and
splits are available, and daily aggregate sentiment is available back to 2016.
Neither had been established.

### The shortlist is 25 and I do not trust 25 of it

`library_data_requirements.py` validates at 89% against 19 human assessments,
so ~11% error was expected. **Reading the 25 by hand found at least 8
misclassified, all in the optimistic direction:**

- **S009** analyst EPS revisions → needs estimates. No vendor identified;
  Sharadar lacks them too.
- **S084, S085** → need earnings dates. `/calendar/earnings` is 403.
- **S117** guidance-raise events, **S028/S215** buyback announcement dates →
  no source in the stack; `/div` and `/splits` do not carry them.
- **S063** on-chain MVRV/NUPL, **S237** token-unlock calendars → separate
  vendors entirely.

And two err the other way: **S012 (TRIN)** and **S245 (up/down volume ratio)**
are computable from EODHD, but the price cache stores only `adjusted_close`,
so they need volume added to it — engineering, not a purchase.

**So the honest shortlist is ~15, not 25**, and it is recorded as ~15. A clean
list of 25 would have been the more impressive artefact and the less true one.

*This is the same failure shape as everything else found this week: a
plausible, well-formed output that nothing internal would flag. The classifier
did not error; it matched "revision breadth" to BREADTH and "earnings gap" to
OHLCV, and both readings look reasonable until someone reads the spec.*

### The cheapest unblock in the library

**25 strategies carry a `slot` verdict and need only an instrument cell.** The
panel already wants them; the stack already holds what they read. That is one
ruling each against a purchase decision that unblocks 14.

Suite 2,893 collected, 2,887 passed, 6 skipped.

---

## §39 — Conviction becomes a hypothesis: the register, and the two things that would have made it lie

**Ruled by Hussain, 2026-08-24:** every strategy in the library is tested in
descending conviction order, and the whole exercise is recorded so conviction
can be checked against outcome. Conviction stops being a filter that is
trusted and becomes a claim that is measured.

This dissolves the adjudication decision entirely. There is no slot/reject
cut-off to set — **all 244 are in the order, rejects included** — and the
ranking itself is now under test.

`data/conviction_register.json` is registered on 2026-08-24, covering all 244,
with the order, the outcome vocabulary and the statistic fixed BEFORE the
outcomes. Rebuilding it is refused while the file exists: an order re-derived
after outcomes are known can be made to fit them, which is the failure the
register exists to prevent.

### Two things that would have made the answer wrong

**1. Seven outcomes were already known.** S076, S096, MAF04, S023, S207, S054
and MAF05 were tested before the register existed, so they cannot test a
prediction the register had not yet made. They are flagged
`known_at_registration` and excluded from the statistic.

**2. Testability is not independent of conviction — and the check fired
immediately.**

| | mean conviction |
|---|---|
| tested (5 scoreable) | **0.956** |
| untested (237) | **0.482** |

The seven tested are not a random seven: they are the ones that happened to
carry a ruled instrument cell, and they sit almost entirely in the top band.
Scoring a calibration on them would measure the top decile with no variance in
the predictor. **This is the survivorship defect from the breadth series, one
level up** — and the register reports the check beside any coefficient, or the
coefficient is void.

`NOT_TESTED` is therefore a first-class outcome carrying its reason; an entry
constructed without one is refused. Current reasons: 107 `review` with no
instrument cell, 81 panel REJECT, 46 slotted with no instrument cell, 3 queued.

### Three things fixed in advance rather than chosen later

- **`NOT_SCOREABLE` is not a failure.** S054 ran and could not be judged.
  Scoring it as a KILL would punish a strategy for the window's shortness,
  which is a fact about the data.
- **Both conviction figures are kept.** The displayed figure is
  family-normalised and sets the order per the ruling; the raw one rides along
  so "which of the two predicted anything" stays answerable. Measured: they
  correlate at **0.772**, and **none of the top 25 by displayed sits below the
  raw median** — the normalisation is not distorting the head of the order.
  *(An earlier note in this session implied it might be; measuring it showed
  otherwise.)*
- **No coefficient below 20 scoreable outcomes.** A Spearman on a handful
  swings on one reclassification.

### The ceiling is not 1.0, and reporting it as though it were would understate a good result

Spearman against a BINARY outcome cannot reach unity — the outcome column is
one block of KILL and one of PASS, all ties, so even a ranking that separates
them perfectly tops out near **0.87** for a balanced split and lower as the
split gets lopsided. `achievable_maximum()` computes the ceiling for the actual
pass/kill counts and travels with the coefficient, so a result reads as a
fraction of what was attainable rather than of an unreachable 1.0.

*Found by a test asserting a perfect ranking scores 1.0, which failed at
0.867. The test was wrong, not the code — and it is the one arithmetic trap in
this design that would have made a strong ranking look mediocre.*

### Current state

244 registered · 1 PASS · 4 KILL · 1 NOT_SCOREABLE · 1 RETRACTED · 237
NOT_TESTED · **0 counting toward the calibration** (all five scoreable
outcomes predate the register). No coefficient is reported and none should be.

Next in the ruled order: S024, S049, S053, S098, S120, S134, S136, S201, S210,
S251 — all at conviction 1.00, and **nine of the ten are blocked only on an
instrument cell.**

Suite 2,912 collected, 2,906 passed, 6 skipped.

---

## §40 — S210 KILLED on significance, not on direction. The first strategy with real statistical power.

**Verdict: KILL on KC4.** Hansen SPA p=0.1453 against α=0.05 (R-KILL-4),
pool of 6 configurations.

**First strategy tested under the conviction-order ruling, and the first with
a sample that can carry a verdict.** 261 index-addition events over 2011–2026,
13–27 per year, against the 2-to-9 trades every earlier run rested on.

### The index effect is there, in both directions

| entry | exit | n | mean abnormal | hit rate | ret/maxDD |
|---|---|---|---|---|---|
| **T-5** | **T+0** | 261 | **+0.61%** | 54.4% | 6.81 |
| T-5 | T+5 | 261 | +0.39% | 52.5% | 2.48 |
| T+0 | T+5 | 261 | −0.33% | 47.5% | −0.78 |
| T+0 | T+21 | 261 | −0.97% | 47.5% | −0.97 |
| T+0 | T+63 | 261 | **−1.51%** | 47.5% | −0.99 |

**Run-up into the effective date, reversal after — exactly the shape Shleifer
(1986), Harris & Gurel (1986) and Chen, Noronha & Singal (2004) describe.**
Both signs are right and the reversal corroborates the mechanism rather than
merely mirroring it.

**The pre-registered window was the best of the seven.** (−5, 0) was fixed
before any of these numbers existed, on the literature's canonical
announcement-to-effective trade. That it also topped the sweep is evidence the
pre-registration was not fitted — the one thing that would have made this run
worthless.

### Why it dies anyway

**Raw t = 1.57 on n=261, before any deflation.** Mean +0.613%, sd 6.298%. It
is already below 1.96 unadjusted; SPA's correction for the seven-configuration
search takes p to 0.1453. **This is not a marginal miss** — the effect is real
in direction, small in magnitude, and not distinguishable from zero.

Which is what the post-2000 literature predicts: the index effect decayed once
it was widely known and front-run.

### Two things done right that would each have faked a pass

- **Returns are MARKET-ADJUSTED against the equal-weight POINT-IN-TIME
  universe**, subtracted per event over identical calendar days. Raw returns
  would have credited the strategy with whatever the market did while it
  happened to be long — and 2011–2026 was a bull market.
- **The benchmark is point-in-time, not today's roster.** A survivorship-biased
  benchmark understates the market and flatters every event measured against
  it. Using the biased series here would have inflated the abnormal return by
  roughly the 0.36pp/day gap measured in §36.

### Stated gap: measurability is not tradeability

The added names are arbitrary S&P 500 constituents, and **Apex cannot
Sharia-screen individual US equities** — the §4 ratio screen does not exist in
this codebase; only §8's structural screen for crypto does. An edge measured
here would not have been cleared to trade even had it been significant. The
run records that rather than implying clearance.

### What it needed, and what closed it

S210's feasibility floor read *"Level 2, principally item 5 (PIT constituents
— a real, named adapter capability gap)"*. **That gap closed 2026-08-24.**
This is the first strategy the point-in-time work actually unblocked, and the
first tested with no instrument ruling required — its cell is one of only two
in the library where the SELECTION RULE itself is named.

### Calibration state

1 of 244 now counts toward the conviction calibration. **Selection bias
unchanged and still severe:** tested mean conviction 0.963 against untested
0.480. No coefficient reported, and none should be until 20 outcomes exist.

Suite 2,912 collected, 2,906 passed, 6 skipped.

---

## §41 — S024 and S162 KILLED. The breadth family, and the pre-registration doing its job.

Two strategies, one runner, both dead. First tests under the conviction order
after S210.

| | S024 new 52w highs | S162 McClellan oversold |
|---|---|---|
| conviction | 1.00 | 0.75 |
| KC1 | **0.576x** (11.33 vs 19.67) | **0.371x** (7.30 vs 19.67) |
| KC2 | 0.407 over 6 trades | 0.325 over 15 trades |
| KC3 | not evaluated | **FAIL** |
| KC4 vs buy-and-hold | p=0.2655 | p=0.6989 |

**NO CONFIGURATION IN EITHER GRID CLEARS THE FLOOR.** S024's best (5% / 63
bars) reaches 20.08 against buy-and-hold's 19.67 — a 1.02x ratio against a
1.25x floor. S162's best (-50 / 63) reaches 19.77, a 1.01x. Twelve and nine
configurations swept respectively; the ceiling is buy-and-hold, not the
parameterisation.

### The pre-registration earned its place here

**Neither pre-registered candidate was the best configuration.** S024's
candidate (10% / 63) scored 11.33 where the grid's best scored 20.08; S162's
(-100 / 63) scored 7.30 against 19.77. Had either been chosen after the sweep,
the reported KC1 would have been roughly double.

This is the first run in the programme where pre-registration visibly COST
something — and it is the run that most demonstrates why it is there. S210's
candidate happened to top its sweep, which proved the pre-registration was not
fitted; these two prove it was not free.

### What was and was not the literature's

- **S024** — "new 52-week highs" is the standard measure; the THRESHOLD is
  not, and 10% was pre-registered as the round number the indicator is usually
  discussed at. Constructed, and stated as constructed.
- **S162** — the McClellan Oscillator is defined (McClellan, 1969) as EMA-19
  minus EMA-39 of advances minus declines. Implemented **ratio-adjusted**,
  because the raw form scales with the number of issues and the conventional
  −100 line is NYSE-wide while this universe is the S&P 500. The line is swept
  around the convention rather than trusted.

### The instrument is PROVISIONAL and every record says so

Neither strategy has a ruled instrument cell; both say only *"index proxy"*.
ISUS is implemented as the stated default on the 2026-07-31 precedent that put
S054 on ISUS *"same vehicle as S023, for batch consistency"*, under the
standing universe ruling. **A ruling naming a different proxy invalidates
these two runs and nothing else** — recorded in each `kc1_ratio` string, not
just here.

### Two siblings NOT built, and the reason is data

**S012 (TRIN)** and **S245 (up/down volume ratio)** share the family's shape
and need advancing/declining VOLUME. The point-in-time cache stores
`adjusted_close` only. Named in the runner at the site where it bites rather
than omitted, so the gap is visible to whoever asks why the family has two
members and not four.

### Calibration

**3 of 244 now count** toward the conviction calibration (S210, S024, S162 —
all kills). Twenty are needed before a coefficient is reported. Selection bias
unchanged and still severe: tested mean conviction 0.941 against untested
0.476.

Suite 2,981 collected, 2,975 passed, 6 skipped.

---

## §42 — I reproduced MAF05's defect 74 times. All 72 batch results retracted.

**Asked to classify and test everything testable. The classification is
sound; the testing was not, and I caught it in my own output rather than
shipping it.**

### The classification (this part stands)

`scripts/classify_testability.py` splits the 234 untested strategies on two
gates — does the estate hold the DATA, and does the spec name a computable
MECHANISM:

| | n |
|---|---|
| **RUNNABLE** | **82** |
| BLOCKED_DATA | 78 |
| NOT_SPECIFIED | 74 |

Blocked by cause: fundamentals 33, on-chain/crypto-alt 25, insider 10,
intraday 8, earnings dates 8, options 7, analyst estimates 5, PIT volume 2,
credit spreads 1.

Not specified: 62 name no computable trigger; 12 name an intention rather
than a trigger (*"hold X for stable income"*).

### What I then did wrong

`backtest_all_runnable.py` ran 72 of the 82 and recorded a verdict for each.
**74 strategies produced 19 DISTINCT KC1 values. 63 shared a result with at
least one other.**

- 17 strategies returned KC1 **1.443** — S198 *ROC Momentum*, S211 *SPY trend
  200dma*, S168 *Momentum 20d high* among them.
- 13 returned **−0.038**. 12 returned **0.796**. 10 returned **1.419**.

The family classifier mapped every one of those specs to `ts_momentum` and ran
a single 252-bar rule on a single basket. **They agreed to the decimal because
they were the same computation.**

This is exactly what MAF05 was retracted for on 2026-08-21 — *"a strategy
tested as something else is not a weak result; it is not a result"* — and I
did it 74 times, four days later, having written that ruling into two other
files in between.

**All 72 rows are retracted.** Each carries a `*-BATCH-RETRACTION-2026-08-25`
record naming the defect, not merely the fact, and the register moves them
back to NOT_TESTED rather than KILL: they were not killed, they were not
tested.

### A second defect, found and fixed mid-run

The runner recorded `PASS` on **KC1 alone**. Thirty-five strategies were
marked PASS while **every one of them failed KC4 at p=1.0000**.

That p is not a bug and the finding inside it survives the retraction: these
are long/flat rules, so sitting out a bull market **improves return-per-
drawdown while lowering mean return**. KC1 and KC4 answer different questions
and both were answered honestly; recording only the first would have promoted
strategies that earn less than holding. A pass now requires both.

### What the batch did establish, and it is not nothing

**The selection bias closed.** Before: tested mean conviction 0.963 against
untested 0.480 — we were only ever testing the top of the ranking. The batch
swept the whole range, and had the results been valid the calibration would
have had 75 rows against a floor of 20.

**And it showed the calibration's shape.** Every scoreable outcome was a KILL,
so the outcome column had NO VARIANCE. A rank correlation against a constant
is undefined, not zero — and reporting 0.0 would have read as *"conviction
predicts nothing"* when the truth is *"nothing has succeeded yet to
predict"*. `achievable_maximum` returning None is that distinction working.

### Pinned so it cannot recur silently

`tests/test_no_shared_backtest_results.py` fails when two strategies claim an
identical KC1. It forbids IDENTICAL, not similar — two genuinely different
rules can land close, and a tolerance would be a guess; a shared code path
agrees to every decimal.

**The rule already existed and I broke it anyway.** MAF05's retraction states
it plainly. A failing test is not more virtuous, only harder to walk past.

*(The test's own first run reported every strategy as a clash: its extractor
matched `1.25x floor` instead of the ratio. Fixed, and recorded here because
a guard that fires on everything is a guard nobody keeps.)*

### Where the tally actually stands

**9 strategies validly tested of 244.** 7 kills, 1 KC1-pass that is not
tradeable (S207), 1 not-scoreable (S054), 1 retracted (MAF05). **3 count
toward the conviction calibration**, against 20 needed.

### What testing the 82 properly requires

Each needs its mechanism read from its OWN spec — S198's ROC threshold,
S211's 200-day line, S168's 20-day high are three different rules — and its
universe from its own instrument cell, which 82 of 82 lack. That is 82 small
builds, not one classifier, and the classifier is what produced the defect.

Suite 2,985 collected, 2,979 passed, 6 skipped.

---

## §43 — The weaponry, and what it found: 75 specifications are 33 tests, and none survives

**Built before testing, at Hussain's direction — "make sure we have all the
tools in our weaponry before we go around testing strategies."** Four gaps
closed, and closing them changed the answer.

### What was missing, and is not now

| gap | closed by |
|---|---|
| nothing read the specification file | `scripts/run_specifications.py` — reads Section E, obeys it |
| `rsi_reversion` unimplemented | Wilder's RSI, with the smoothing that makes 30/70 mean anything |
| 4 price series absent | USO, FXE, CEW, BTC-USD fetched |
| duplicates found only in the OUTPUT | a **pre-flight** signature check |

### The pre-flight check is the finding

**75 specifications describe 33 distinct tests.** Detected before a single
computation, by grouping on (family, instrument) — what actually determines
the answer.

    ts_momentum   GTAA5 basket   x10   S198 S168 S156 S227 S204 S188 ...
    breakout      GTAA5 basket   x5    S143 S148 S127 S192 S206
    ma_cross      GTAA5 basket   x5    MAF01 S155 S172 S242 S171
    stretch       BTC-USD        x5    S030 S021 S223 S002 S123

Ten strategies are all *"252-bar momentum on a five-asset basket"*. They are
one test. **The retracted batch of 2026-08-25 discovered this in its results
and reported it as 74 findings; this discovers it in the specifications and
reports it as 33.** Same fact, caught two steps earlier and at no compute cost.

9 of the 33 were degenerate — cross-sectional momentum on a single instrument
has no cross-section — and were refused rather than run.

### 24 tests, 75 specifications, ZERO survivors

Seven cleared KC1. **None cleared KC4.** The closest to significance:

| test | KC1 | SPA p |
|---|---|---|
| BTC-USD breakout | **11.85** | 0.3300 |
| DBC ts_momentum | 2.46 | 0.2712 |
| GTAA5 xs_momentum | 1.96 | 0.2878 |
| USO breakout | — | **0.0875** |
| GTAA5 ma_cross | 1.72 | 1.0000 |

BTC breakout at 11.85× return-per-drawdown is the largest KC1 this programme
has measured, and it is **not significant after deflating for the twelve
configurations swept**. That is what deflation is for: the number is real, the
edge is not distinguishable from the search that found it.

### The calibration now has 62 rows and still cannot be computed

62 scoreable outcomes against a floor of 20 — the sample size problem is
solved. **Every one is a KILL**, so the outcome column has no variance and a
rank correlation against a constant is undefined, not zero.

The selection bias has also closed: tested mean conviction 0.533 against
untested 0.476, where it was 0.963 against 0.480 three days ago.

**So conviction remains unmeasurable, and the reason has changed** — it was
"we have only tested the top"; it is now "nothing has survived to correlate
against."

### Where the library stands

| | n |
|---|---|
| tested | **69** |
| runnable, not yet run | 0 |
| specified, blocked on data | 30 |
| no mechanism in the spec | 122 |
| rule but no instrument | 7 |

**69 of 244 tested — 68 kills, 1 KC1-pass that is not tradeable.** The 69
covers 24 genuinely distinct tests; the rest are strategies sharing one.

### Recorded, not hidden

Every strategy sharing a test carries that in its note: *"IDENTICAL TEST
shared with N other specification(s) — same family and same universe, so one
computation. They are ONE strategy for coverage purposes."* A coverage figure
that counted them separately would be the retracted batch wearing better
manners.

Suite 2,996 collected, 2,990 passed, 6 skipped.

---

## §44 — The walk-forward was built all along, and its result was being dropped

**Hussain: "make sure you double check again as i think its built already."**
It was. `tools/capability_inventory.py --check "walk.?forward"` found it in one
command — the fifth thing this session would have rebuilt.

### What actually existed

`research/walk_forward.py`: folds, purge and embargo as **separate** concepts,
anchored-vs-rolling comparison, and the five reporting requirements a
reproducible walk-forward must state. It was WIRED: every runner passes
`walk_forward_steps=5`, and `measurement_runner.run()` calls it.

**And the payload mapping had no entry for it.** So it computed a fold summary
on every run and dropped it before the record — `oos_split` read null on all
83 rows, and the estate reported itself as having no out-of-sample validation
while performing the splitting.

**Identical in shape to the KC1 defect fixed the day before**: a measurement
taken, then lost between the runner and the record. Both invisible because a
null field and an unrun measurement look the same from outside. One line fixed
it.

### What was genuinely missing

The fold machinery was complete; `compare_windows()` has always accepted a
`score` callable and **nothing ever supplied one**. So the estate could
describe folds it had not scored. `run_specifications.walk_forward_score()`
now evaluates each strategy fold by fold on the TEST slice only, inside the
development span, with the holdout untouched.

### 24 tests, now with per-fold evidence

| test | KC1 | SPA p | folds positive |
|---|---|---|---|
| BTC-USD breakout | 11.85 | 0.3300 | **4/5** |
| BTC-USD ts_momentum | 4.20 | 0.3115 | **5/5** |
| GTAA5 xs_momentum | 1.96 | 0.2878 | **5/5** |
| QQQ ts_momentum | 0.75 | 1.0000 | 5/5 |
| DBC ts_momentum | 2.46 | 0.2712 | 3/5 |
| GTAA5 ts_momentum | 1.44 | 1.0000 | 3/5 |
| FXE breakout | — | 0.2229 | **0/5** |
| SLV stretch | −0.06 | 1.0000 | 1/5 |

**The per-fold column separates things the aggregate hides.** QQQ ts_momentum
is positive in 5 of 5 sub-periods and still fails KC1 — consistently mediocre
rather than occasionally lucky. FXE breakout is positive in 0 of 5 and its SPA
p of 0.2229 is among the lowest, which is a warning about reading p-values
alone.

**No verdict changed.** All 24 remain kills; the walk-forward adds evidence
about stability, not a new gate.

### A limitation, stated because it would otherwise look like a result

**Anchored versus rolling is degenerate here, in 24 of 24 tests.** The
diagnostic only discriminates when a strategy is REFIT on each fold's training
window. These parameters are pre-registered and cited — Donchian 20/10, the
200-day line, RSI(14) at 30/70 — so nothing is fitted, the training window is
unused, and both configurations score identically by construction.

That is a property of testing cited parameterisations, not a defect. It will
start discriminating the moment anything here is fitted, which is exactly when
it matters.

Suite 2,996 collected, 2,990 passed, 6 skipped.


## §45 — The second real fill: SGLN at IBKR, £1,140, one round trip, the London flat fee measured at a size where the spread shows under it

**Ruled by Hussain, 2026-09-17** (ledger addendum 291): "let's just do one
fill and measure the costs" — "ruling sgln.L" — "go". One instrumented
round trip, market orders, buy then immediate sell, under the dated probe
authority `PROBE_RULINGS["2026-09-17"]` (£1,200 bound, one authorised,
SGLN only, London session). Class physical_metal, signed 2026-09-01.

### What IBKR's own trade record says

| leg | time (UTC) | size | price (GBX) | commission | net (GBP) | venue |
|---|---|---|---|---|---|---|
| BUY | 2026-09-17 15:06:49 | 18 | 6329.59 | £3.00 | 1,139.33 | TRWBUKETF (Turquoise UK ETF book, SMART-routed; listing LSEETF) |
| SELL | 2026-09-17 15:06:51 | 18 | 6328.52 | £3.00 | 1,139.13 | same |

Execution ids 00015269.6aaba9b2.01.01 / 00015269.6aaba9b3.01.01. Two
seconds between fills. Position after: 0 (read back from
/portfolio/…/positions, not assumed).

### The measurement, decomposed

| component | figure | basis |
|---|---|---|
| commission, round trip | **£6.00 = 52.6 bps** of £1,139.33 (26.3 bps/side) | IBKR trade record; the UK fixed tariff's £3 minimum per order, paid twice |
| price paid to cross, round trip | **1.07 GBX = 1.69 bps** (£0.19 on 18 shares) | buy 6329.59 vs sell 6328.52, two seconds apart — the realised bid-ask gap, ~0.85 bps/side |
| total realised round trip | **£6.19 = 54.3 bps** at this notional | sum |
| the same £6 at £6,000 notional | 10.0 bps + 1.7 = **~11.7 bps** round trip | arithmetic on the flat fee |
| quoted spread at decision | 3.16 bps | IBKR snapshot, field 6509 = "D": **DELAYED** — the account has no LSE subscription |
| "effective vs quoted" per `execution_quality` | +12.46 bps worse than quoted | **NOT a finding**: the reference mid is 15 minutes stale; the monitor's comparison is unusable here and is recorded only so nobody reads it later as a measurement |

**What generalises and what does not.** The £3/side is IBKR's UK
tariff and applies to every London order whatever the instrument; that
half of the cost is now MEASURED, not published-tier. The 1.69 bps
crossing cost is SGLN's own, one observation (n=1), and generalises to
nothing — ISUS keeps its interim 25 bps/side schedule until ISUS is
traded. Both fills went to Turquoise, not the LSE main book; the
crossing cost is that book's.

### What this changes, and what it deliberately does not

- The estate's cost objection was right in both directions: at £77 the
  flat fee was 391 bps/side (§32); at £1,140 it is 26 bps/side; at
  £6,000 it would be 5 bps/side — the figure Decision 2 registered. The
  fee is a FLAT AMOUNT and the registry expresses per-side bps, so no
  bps schedule for SGLN is registered from this fill: it would be
  correct at exactly one notional, the limitation CLAUDE.md's cost
  section already names for ISUS. The flat-fee-aware dial (paper-stage
  fix 3, this session) is the build that lets the registry say "£3 per
  order", and it carries this row as its first measured input.
- n=1: no precision claim (T-R3 needs 30); the number is the first
  observation, recorded as such.
- Delayed quotes: the £1/month LSE L1 subscription (research 2026-09-17)
  would make the effective-spread comparison meaningful; without it the
  probe measures realised cost only, which is what was asked.

### Three defects the live run found on the way, all fixed before the order

1. The live IBKR adapter buried bid/ask under `raw_event.quote`; the
   probe reads them at the top level. Refused with NO_TWO_SIDED_QUOTE
   against a live two-sided book. Fixed: bid/ask/quote_mode at top level.
2. The adapter's `submit_order` demanded a `conid`; the probe submits by
   symbol. A probe leg would have raised before reaching IBKR — safe and
   useless. Fixed: symbol resolves through `symbol_to_conid`.
3. `submit_order` returned only an id and a status word; the probe needs
   `filled` and `avg_fill_price`. A FILLED buy would have read as "did
   not fill" and the probe would have stopped with a real position open
   and no sell. Fixed: opt-in bounded fill polling on the order's own
   status endpoint (the probe asks for it; every other caller keeps the
   immediate acknowledgement). The full suite pins all three.
4. (found, not a defect) The session calendar's `ibkr` venue is New York
   hours; a London instrument now asks the new `lse` calendar.

Source of every figure above: IBKR /iserver/account/trades and
/portfolio positions read at 15:07 UTC; the probe's own run output in
the ledger; snapshot field 6509.

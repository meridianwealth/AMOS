# R-CL801-1 — G10 `CP-PAPER-SIG`, ruling 737's condition 3 and the paper twin's registry rate (F95, CL-801): the four steps

Session A3, worktree wt-A3, 2026-12-02. Ask id R-CL801-1. Hand: F95-PAPER-FX-NOTIONAL-FREE, row CL-801, dispatched
from batch B-2026-12-02, RESEARCH ONLY to station 3 (ruling-blocked). `tools/fold_claim.py claim` refused the
cluster on 2026-12-02: *"ruling-blocked by CL-801 ... no ruling given yet: YES — condition 3 of ruling 737 only"*.
Earlier research this note builds on and does not repeat: `research/R-F95-paper-fx-notional.md` (prod-07,
2026-10-20, addendum 824). No code is written before the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-02)

### 1.1 The route (R4, in order; the step that answered)

The defect claim, with its file and quote. CL-801 (vault `05-build/open-items.md`): *"Paper still charges a
size-blind class fraction per side (fx at the widest cross's full spread, equity with no minimum) instead of a
notional plus fee resolved through the registry on the bar date; ruling 737's build trigger (Z01's first sized
row) has now fired."* The code it names: `adaptive_apex/testing/asset_access.py` line 134,
`SIDE_COST_BY_CLASS = {"equity": 5.51 / 1e4, "crypto": 80.0 / 1e4, "fx": widest_open_fx_side_cost_bps() / 1e4}`,
read by `scripts/t1_paper_run.py` (`side_cost = SIDE_COST_BY_CLASS.get(cls or "")`) and passed to
`adaptive_apex/testing/t1_paper.py` `step_paper(..., cost_side: float, ...)`.

1. **Our own cached data.** Every paper fill in the live `data/tester/telemetry.jsonl` carries
   `"venue_fees_bps": 5.51` (equity) or the fx class figure: the claim holds on the store.
2. **The failing thing's own docstring.** `cost_dial.py`: *"`dial_bps` is the RATE round trip (size-invariant
   components ...), which is the quantity the paper twin charges (`asset_access.SIDE_COST_BY_CLASS`, a per-side
   RATE)"*. The docstring says the twin and the dial are the same quantity; the store shows they are not (1.2).
   A contradiction between two owners is the finding (R4 clause a).
3. **Provenance and scope.** The 5.51 figure predates the per-instrument registry; G10's register row says *"paper
   prices equity by a convention the registry has superseded"*.
4. **Who consumes the value.** Paper equity (the forward score), `containment.contain_cost` (T2 condition c: the
   paper shortfall inside the dial), and `evidence_sizing` (paper returns, netted by CL-346's fix, addendum 840).
5. **The store of what happened.** 1.2 below.
6. **The ledger.** Addendum 737 (ruled): G10 built at Z01's first sized row or by 2026-11-30; condition 2 *"the
   twin charges the registry RATE at the fill's notional, and T2 keeps adding the flat and impact"*; condition 3
   *"the instruments G10 cannot price (5 ABSENT, plus ISUS and MXNZAR x2 unpriced at the deployed size) get
   registrations or a ruling before the build. A class-rate fallback would be a silent default."* Z01's first
   sized row appeared 2026-11-17 (S-BG-0239, register row Z01), so condition 1 has fired, and the 2026-11-30
   date has passed as well.

Answered at step 6: the build is ruled and due. The open question is condition 3 only.

### 1.2 What the records show (measured 2026-12-02, derived from data)

The script is `research/cl801/measure_cl801.py` and its output is `research/cl801/measure_cl801.out.json`. It
reads the live `data/tester/t2_status.json` (as_of 2026-12-02), `registry.jsonl` and `telemetry.jsonl`, and the
registry through `build_default_registry()` at the synced HEAD d955ce73.

- **Every live paper strategy now resolves a registry rate.** All 46 of 46 HOLDING_AT_T1 strategies have
  `dial.resolved` True, with a schedule named. The 2026-10-15 list of eight has dissolved:
  - The 5 ABSENT are registered: AMD v2, CHRW v2, CHFSGD v3 and CHFZAR v3 are on the board, and the rest of the
    book through R-CL694-1 / CL-504 (2026-11-04 and 2026-11-16).
  - MXNZAR x2 (S-BG-7900, S-BG-7903) are VOID.
  - ISUS resolves `ISUS_IBKR_MEASURED@3`.
- **"Unpriced at the deployed size" no longer bears on condition 2.** `cost_dial._rate_and_size_terms` rounds
  the rate *"to 9 dp ... the rate dial must be EXACTLY size-invariant"*. The rate a twin charges therefore needs
  the instrument, the bar date and, for a per-share leg, the share price, but no notional. Two strategies still
  have deployed `UNMEASURED`:
  - BH-ISUS-001: *"no cached daily series for 'ISUS' to measure its risk"*;
  - HOLD-005930.KO-1d: *"series REFUSED: a one-day 10x move (unit seam)"*.

  Both resolve a rate (15.285 and 40.76 bps a side). Under condition 2 they are priceable. Under the all-in
  variant ruling 737 rejected, they were not.
- **The class figure is wrong in both directions, and mostly permissive.** Of 43 equity strategies:
  - **41 are under-charged.** The class 5.51 bps a side sits below the registry rate, from LIN 5.55 up to
    DPLM.LSE 41.93 (7.6x).
  - 2 are over-charged: AMD S-BG-0238 and S-BG-0239, at 4.82.
  - The fx pair is over-charged, as R-F95 found: 6.20 against 0.68 and 0.85.
  - Crypto is equal: BTC 80.0 against 80.0.

  Over the recorded fills, the registry rate would move paper equity by these first-order factors (no fill row
  records a side): ATEYY x0.98856 over 5 fills, DPLM.LSE x0.99636, 005930.KO x0.99647, 1308.HK x0.99712,
  CHFSGD x1.00221, CHFZAR x1.00214.
- **T2's condition (c) is vacuous for 41 equity strategies.** A paper shortfall of 5.51 a side always sits inside
  a dial of 6.8 to 83.9 round trip, so containment passes on the twin's cheapness. This is the exact failure
  `cost_dial`'s own docstring guards against for fx (*"the gate would pass on the pilot's smallness"*).
- **The new residual is TEMPORAL, not instrumental.** The registry is bitemporal, and a lookup known by the bar
  date returns ABSENT before a schedule was recorded.
  - 39 of 46 live strategies paper-stepped before their schedule was recorded: from 6 to 50 days, median 18.
    Most HOLD-* strategies began on 2026-10-29 and were registered on 2026-11-16.
  - 41 of the 68 live paper fills are dated before their schedule's `recorded_at`, across 38 strategies.
  - A twin that charged "the registry rate known on the bar date" would have had no rate for those fills.
  - Future admissions have the same shape. R-CL694-1 registers a hold-route pass only after T2 has refused it
    for want of a schedule. Paper therefore steps before registration by construction.
- **Stale preconditions on the row.** CL-801's text says *"Ruling 737 condition 3 ... and CL-346 (F101) stand
  before the build"*. CL-346 has read FIXED since 2026-10-20 (F101, addendum 840: *"the evidence sizer nets the
  deployed size's per-fill fixed fee before sizing"*). Only condition 3 stands. The row's "Needs a ruling" cell
  already says *"condition 3 of ruling 737 only"*, which agrees.

### 1.3 The gap (R3)

**What is missing:** a paper charge resolved per instrument, through the registry, on the fill's bar date. Today
the system charges one convention per asset class, which the registry superseded for 43 of 46 live strategies.
The consequences are a forward score overstated for 41 of them, T2 containment that passes on the twin's
cheapness, and fx over-charged. **What condition 3 asks before that is built:** what the twin does when a bar has
no schedule known for it. Today that is no instrument of the live book. It is every pre-registration bar, and
every new admission until its registration lands.

### 1.4 Differential

- **G1: the instrument gap of 2026-10-15 is still open.** Separated by the census: 46 of 46 resolve today. Refuted.
- **G2: the gap is the deployed notional (ISUS, 005930.KO).** Separated by the rate's size invariance, which the
  module pins. Refuted under condition 2, which is the ruled specification.
- **G3: a bar with no schedule known on its date (temporal).** Measured in 41 of 68 fills and recurrent by
  construction. **Stands.** This is the residual condition 3 must answer.

### 1.5 Classification

The build moves a cost in a decision path (paper equity, containment, sizing). The figures are the registry's
existing ones, so no NEW NUMBER is introduced. No money moves, no venue order is placed, and the universe, Sharia
status and append-only records are untouched. The build is ruled (737 condition 2). Condition 3 is a ruling
under the direction of 2026-11-20 (ledger 0766b79b) and the 2026-12-01 word: build the recommendation PROVISIONAL
once this note reads READY. No live act waits on it.

### 1.6 Options for condition 3, each broken alone on the records

- **K: keep the class figure (no build).**
  - Broken by ruling 737 condition 1, which has fired, and by 1.2: 41 forward scores overstated and condition
    (c) vacuous for 41.
  - Out.
- **F: class-rate fallback where no schedule is known.**
  - Broken by 737's own words, *"a class-rate fallback would be a silent default"*.
  - Broken by the registry's three rules: no default, no nearest match, no silent zero.
  - Out, unless Hussain re-opens 737.
- **B: Blocked. Paper does not step a strategy on a bar with no schedule known.**
  - Broken on the record: 39 of 46 live strategies would have lost from 6 to 50 days of forward bars (median
    18), including 41 of the 68 fills.
  - Admission therefore becomes gated on registration. That moves the universe door, which is Hussain's
    (delegation interval).
  - Its costs are lost observations and a new gate.
- **P: priced at the registry as known NOW, restating earlier bars.**
  - The registry's own correction rule (POINTERS 584, addendum 677) lets a `known_by` after the fact resolve a
    figure for an old range only when a schedule CORRECTS an earlier one. A first registration has nothing to
    correct.
  - Charging a pre-registration fill with a rate recorded later is a hindsight label in a decision-time store,
    which `step_paper`'s contract names as the violation.
  - Broken as written. It survives only as a SHADOW reading, never in the decision store.
- **U: step and record the fill, charged nothing and marked UNPRICED with `CostDialAbsent`'s reason; T2,
  containment and the sizer read an UNPRICED fill as a gap, never as zero.**
  - Keeps every observation. Rule signals do not depend on the charge (R-F95's W5), so the position path is
  unchanged.
  - Broken in part: until registration, paper equity runs gross, and a reader that does not know the mark reads a
    gross return as net. That is the silent zero by another route, so it survives only if every reader refuses
    UNPRICED.
  - Not yet measured: how many readers that is.
- **M: forward-only.** The registry rate is charged from the build date on. Fills already recorded keep their
  recorded class charge (append-only), and a bar with no schedule known takes U's mark.
  - It combines U for the temporal gap with no restatement of the past.
  - Broken in part: the forward record holds two bases with no window restart. R-F95 §5 states that this is a
    property of G10's build, not a reason to act.
  - The exposure is the 68 fills already recorded.

**Open for step 2:** the bitemporal literature on first-registration versus correction (P's break); "unknown
cost" handling in backtest and paper-trading practice (U's break); and at least one source arguing that a
conservative fallback is better than a refusal (against U/M, for F).

## 2. Step 2 — research at each break, graded (2026-12-02)

A research-leg agent found, read and graded the sources this session, on the four questions section 1.6 left
open.

**How the text was read.**
- The fetch tool's extractor caps each quote near 125 characters, so no quote below was compared against raw
  bytes.
- PDFs could not be read on this machine, so every PDF source is NOT USED, including the A-grade finance cost
  papers.
- Grades are on addendum 411's scale.

| Grade | Source | Verbatim (as extracted), location | Bears on |
|---|---|---|---|
| A (general, not cost-specific) | Sterne et al. 2009, *Multiple imputation for missing data ...*, BMJ 338:b2393 (Europe PMC full text, PMC2714692) | "Statistical methods to handle missing data", on single-value fills: *"None of these approaches is statistically valid in general, and they can lead to serious bias."*; *"Single imputation of missing values usually causes standard errors to be too small."*; *"it is not possible to distinguish between missing at random and missing not at random using observed data."* | **Against F**, where one class figure stands in for an unknown cost. On B and U: dropping a value, or marking it missing, biases results only when the missingness relates to the outcome. Here the missingness is set by a registration date, which the data cannot clear. Scope: clinical data; no cost figure. |
| B (QuantConnect sells the LEAN cloud platform and brokerage access) | LEAN docs, *Transaction Fees, Key Concepts* (quantconnect.com/docs/v2/writing-algorithms/reality-modeling/transaction-fees/key-concepts) | the default is *"the ConstantFeeModel with no fees for Forex, CFD, and Crypto assets"*; *"The fee that the brokerage charges can differ from the modeled fee."* | **Argues the other way:** a major engine fills an unknown per-instrument cost with a class default, which is zero for fx and crypto. That is practice evidence for F. It is also the silent zero that U exists to prevent. It shows practice, not accuracy. |
| B (Quantopian ran a hosted platform; the ml4trading fork is a book author's) | zipline API reference (zipline.ml4trading.io/api-reference.html) | PerShare: *"This is zipline's default commission model for equities."* *"Default is one tenth of a cent per share."* | Argues the other way: a class-wide default, unless overridden, is established backtester practice (F). The figure has no stated basis. |
| C | backtrader, *Commission Schemes* | `commission` *"(default: 0.0)"*; *"If left unset, the scheme will apply to any data present in the system."* | Practice: either zero, or one scheme for every instrument. |
| C (secondary: Palomar, *Portfolio Optimization* 8.2, crediting Luo et al. 2014, which was not fetched) | portfoliooptimizationbook.com/book/8.2-seven-sins.html, Sins 2 and 5 | *"Look-ahead bias is the bias created by using information or data that were unknown or unavailable at the time when the backtesting was conducted."*; *"Backtesting is often conducted in an ideal world: no transaction cost ..."* | **On P:** look-ahead is using what was unavailable at the time. The text does not settle whether a cost used only for evaluation counts. It names zero cost as a sin, which argues against a naive reading of U. |
| C (Fowler sells consulting and books) | Fowler, *Bitemporal History* (martinfowler.com/articles/bitemporal-history.html) | *"There is a difference between the actual history, and our record of the history."*; *"Retroactive changes are a problem when actions are based on a past state that's retroactively changed."*; *"However record history itself is append only."* | **On P:** pricing a past fill from a schedule recorded later uses actual (valid) time, not record time. He places the harm where *actions are based on* the earlier state. A judge-time reading that is re-derived each time and never written back is not that case. |
| C (secondary) | Wikipedia, *Temporal database* (rev. 1371187726) | *"Transaction time is the time at which a fact was recorded in the database."*; two-axis example: *"the existing entry ... must be split into two separate records."* | **First registration versus correction.** A correction supersedes an existing record at a transaction time; a newly learned fact only adds a record. So a first registration has no earlier record, and as of the fill date the answer to "what did we know" is *nothing*, not another figure. This is the agent's inference from the definitions and is flagged as such. It agrees with the registry's own correction rule (POINTERS 584, addendum 677). |
| B (XTDB sells the bitemporal database) | XTDB docs, *Key concepts* | *"'Valid time' is a user-managed dimension."*, used for *"out of order updates, backfilling data"* | Backfilling valid time is a supported use. The system-time row still shows that the record arrived late. |
| NOT USED | Chen & McCoy 2022 (arXiv 2207.13071, abstract only); Novy-Marx & Velikov 2016 RFS; Chen & Velikov 2023 JFQA; Jensen et al. *Consensus Glossary*; Snodgrass TR-4rev; Lopez de Prado, AFML ch. 11 | PDF unreadable, abstract only, or paywalled | Search snippets suggest Chen & Velikov fall back to an average of low-frequency spread proxies where high-frequency spreads are missing. That would be F-like practice in the A-grade cost literature. **It is unverified and not leaned on.** |

**What the research settles, and what it does not.**
- **F.** Practice favours it (three engines, graded B and C). The only A source argues against it as a general
  method. With 737's words on top, F stays out. The source arguing the other way is recorded: a proxy fallback
  is common, and may be A-grade practice in the cost papers, though that is unverified here.
- **P.** The temporal sources agree on the mechanics: pricing a past fill from a schedule first recorded later
  is a reading in VALID time, with no support in record time.
  - Written into the decision store, it is look-ahead.
  - As a judge-time reading, it is what T2's `restate` already does: `framework_deployment` resolves the dial
    `on=as_of`, the judge day, and restates every earlier fill with it.
  - No source rules on evaluation-only use, so that reading is ours, graded E.
- **B.** No source endorses skipping bars as practice. Sterne makes complete-case analysis unbiased only when the
  missingness is unrelated to the outcome, which cannot be shown here.
- **U.** Sound in principle (mark missing, never zero), with support from Sterne and from Palomar's zero-cost
  sin. Broken in our code: `scripts/t2_live_run.py` `_paper_fills_bps` counts `explicit` only
  `if isinstance(v, (int, float))`, so an UNPRICED mark reads there as 0.0, the silent zero.

## 3. Step 1 again — the refined options, broken on our records (2026-12-02)

### 3.1 Three facts measured after step 2

- **A schedule is registered by a ruled act, not by a tool.** The 32 hold-route schedules came from R-CL694-1
  (addendum 1252, Hussain's *"yes"*). `tools/capability_inventory.py --check "register schedule"` finds no
  module, and the registry's figures are numbers in a decision path. Registration therefore cannot be moved to
  admission without a ruling per batch. The temporal gap recurs for every new admission, as long as its
  registration takes. The last batch took 6 to 50 days, median 18 (section 1.2).
- **T2 already prices at the judge day.** `adaptive_apex/testing/framework_deployment.py` resolves
  `resolve_cost_dial(instrument=..., on=as_of, ...)`. `restate` adds `per_fill_restatement_bps` from that dial to
  every paper fill, whatever the fill's date. A strategy with no schedule on the judge day gets no
  `dial_at_deployed`, and T2 cannot judge it: *"None where the deployment has no dial — never the unrestated fills
  under the restated name"*. An unpriced bar therefore never reaches a T2 verdict while its instrument is
  unregistered. It does so only after registration, and then through a judge-day read.
- **The sizer already has a per-fill netting seam.** `evidence_sizing.fixed_fee_series` with `net_of_fixed_fees`
  is used by `scripts/t2_live_run.py` (F101 / CL-346). It refuses a negative figure
  (*"flat_per_side must be finite and >= 0"*). Correcting an over-charge (AMD, the fx pair) needs a signed
  series. That is a variant of the same seam, not a new module. Three readers call `evidence_sizing` with no fee
  series at all: `budget_estimator`, `dynamic_envelope` and `reporting/trading_headline`.

**Correction to section 1.2, by its own owner.** Section 1.2 said condition (c) is "vacuous for 41 equity
strategies". That is true, but it is not the harm. Under ruling 737's condition 2 the twin charges exactly the
dial's rate, so (c) is a ruler check by design (`t2_live_run._paper_fills_bps`: *"the CI gate is measuring the
RULER until live fills arrive, which is the point"*). The decision harm is the forward score and the evidence
sizer, both read from paper equity, which the class figure overstates for 41 strategies.

### 3.2 The refined options

- **T: forward rate, UNPRICED never zero, judge-time pricing.**
  - From the build, `step_paper` charges the registry rate known on the bar date (instrument, bar date, and the
    bar's close as share price for a per-share leg).
  - Where none is known, the fill is written UNPRICED, with `CostDialAbsent`'s reason and no charge.
  - Every reader that turns a fill or a paper return into a decision prices an UNPRICED fill at the judge-day
    registry, or reads UNMEASURED: `_paper_fills_bps` and the sizer's three callers.
  - Fills recorded before the build keep their stored class charge (append-only). Judge-time readers price them
    the same way, through a signed per-fill difference.
- **T-F:** as T, except that an unpriced bar charges the class figure, marked `CLASS_FALLBACK`, and judge-time
  readers replace it.
- **T-B:** as T, except that a bar with no schedule known is not stepped (B).
- **M0:** the plain build with no residual rule. It raises at the first unpriced bar, because the registry has no
  default.

### 3.3 Each broken on the records

- **T.**
  - *Reused holdout:* none. Paper is forward-only, and nothing selects on it here.
  - *Hindsight label:* the judge-day price of an earlier fill is a valid-time reading (section 2), never written
    into the decision store. T2 does the same today, so this re-opens nothing. Graded E: no source rules on
    evaluation-only use.
  - *Silent zero:* an UNPRICED mark read numerically is 0.0 in `_paper_fills_bps` today. A plant must show that
    reader refusing it.
  - *Duplicated module:* none; the F101 seam is reused.
  - *Settled ruling:* 737's condition 2 is kept for every priced bar, and there is no class fallback.
  - *Cost difference:* the forward score stays gross on unpriced bars, which is the exposure.
  - **Measured exposure on the records:** 41 of 68 live fills (38 strategies) are pre-registration. A judge-time
    reader prices every one of them today, because all 46 resolve now.
- **T-F.** The fallback sits in the decision store, and it is what 737 calls *"a silent default"*. Marking it
  makes it declared, not silent, but it still re-opens the ruled specification. Broken unless Hussain re-rules.
- **T-B.**
  - It would have lost 6 to 50 forward days on 39 of 46 strategies, median 18.
  - Every future admission waits on a ruled registration.
  - The admission door is the universe, which is Hussain's.
  - No source endorses the practice (section 2).
  - Broken.
- **M0.** The first new admission halts the paper loop's step for that strategy. That is the crash route,
  refused by the drill (no silent zero, no crash).

**Survives into step 3:** T.

**The questions its gate must answer:**
1. Do the judge-time readers see the same priced charge whether a fill was priced at the bar or later?
2. Does any reader read UNPRICED as zero?
3. Under the registration lags observed (6 to 50 days), how much error does the gross stretch put into the
   forward score and the sizer before the judge-time price arrives, compared with the class figure today?

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-02)

**RECOMMEND T.** Condition 3 is answered with no new number, as follows.

1. **Condition 3 is MET for the instruments.** All 46 of 46 live paper strategies resolve a registry rate
   (section 1.2). The list of eight from 2026-10-15 is dissolved by registration (the five ABSENT), by void
   (MXNZAR x2), and by the rate's size invariance (ISUS). Nothing is left to register before the build.
2. **The residual is ruled as "UNPRICED, never zero, priced at the judge day".**
   - A paper bar with no schedule known on its date steps as usual. Its fill records an UNPRICED charge, carrying
     the registry's reason.
   - Every decision reader either prices that fill from the registry as of the judge day, or reads the strategy
     UNMEASURED.
   - The decision readers are: `t2_live_run._paper_fills_bps`; the three `evidence_sizing` callers without a fee
     series (`budget_estimator`, `dynamic_envelope`, `trading_headline`); and the T2 sizer's own call.
   - There is no class fallback and no skipped bar.
3. **The build follows ruling 737's condition 2.**
   - `step_paper` and `step_paper_averaged` take the per-instrument registry RATE a side, resolved on each fill's
     bar date. The registry call is `cost_dial.resolve_cost_dial`, with the bar's close as the share price for a
     per-share leg. The notional is a placeholder: the rate is size-invariant by the module's contract.
   - T2 keeps adding the flat and the impact (`restate`), unchanged.
4. **The fills recorded before the build stay as stored (append-only).** Judge-time readers apply a signed
   per-fill difference (judge-day rate minus recorded charge) through a signed variant of F101's
   `fixed_fee_series` seam.

**The basis of each choice (R1).**
- **Judge day as the price date for an unpriced fill:** derived from the code. It is what `framework_deployment`
  already does for every fill, so no new convention is introduced.
- **Bar close as the share price:** chosen a priori. The fill is at the bar, and paper's pessimistic fill price
  is derived from that close.
- **Placeholder notional:** cited. `cost_dial._rate_and_size_terms` says *"the rate dial must be EXACTLY
  size-invariant"*. The gate must show that the rate is equal at two notionals.

**What T does that the check does not require (R3).** Condition 3 asks only that unpriceable instruments be
registered or ruled. T goes further in two ways:
- it gives a rule for every FUTURE admission that precedes its registration;
- it corrects the 41 overstated forward scores already on the record, at read time, without rewriting a stored
  row.

**What stays Hussain's.** This is a provisional build, under the directions of 2026-11-20 (0766b79b) and
2026-12-01. Two things remain his:
- **re-opening 737 for a declared class fallback (T-F)** instead of UNPRICED;
- **whether the 68 recorded fills should instead restart the forward window.** Addendum 789's rule restarts
  nothing, because rule signals are unchanged (R-F95 W5).

## 5. Step 4 — pre-registration (2026-12-02; committed before any gate code is written or run)

**Gate:** `scripts/mc_cl801_paper_rate.py`. It is written after this section is committed and is committed
alone. Its record goes to `artifacts/mc_cl801_paper_rate/` through `gate_report`.

**Worlds.** 2,000 worlds per seed. Each world draws one paper strategy:
- **Registry rate a side** `r`: resampled from the 46 live rates in `research/cl801/measure_cl801.out.json`.
  Derived from data.
- **Class figure** `c`: from the same strategy's class. Derived from data.
- **Registration lag** `L` days after the first paper bar: resampled from the 39 live lags of 6 to 50 days, with
  `L = 0` in the remaining 7/46 of worlds. Derived from data.
- **Horizon:** 120 daily bars. Chosen a priori: four times Z01's 30-observation floor.
- **Fills:** at each bar with probability 68/2,020. Derived from data: 68 live fills over the 2,020 calendar
  days the 46 live strategies have paper-stepped, first to last paper day, summed.
- **Gross bar returns:** N(0, 0.015). Chosen a priori: a daily equity scale. The invariants are identities
  and do not depend on it.
- **Version step:** in 20% of worlds the schedule has a step on a random day, from `r` to `r x U(0.5, 2)`.
  Chosen a priori, after Kraken's 40-to-80 step.
- **Judge day:** a random bar, either before or after registration.

**Policies.**
- **CURRENT:** the class figure on every fill.
- **T:** as section 4.
- **T-F:** the class fallback is stored, and the judge replaces it.
- **T-B:** bars are skipped until registration.
- **M0:** raises at the first unpriced bar.

**Reference net path.** Each fill is charged the rate in force on its bar date where a schedule covers that date.
Where none does, it is charged the judge-day rate. That is the estate's convention (`framework_deployment` on
`as_of`), graded E.

**Invariants. All must hold on every seed.**
- **I1, exactness.** Where the judge day is on or after registration, T's judge-read net equity equals the
  reference to within 1e-9 in 100% of worlds. Two readers are checked: the exact multiplicative replay, and
  the sizer's additive signed netting. For the sizer, the bar is a per-step difference from the exact path
  under 0.5 bps (chosen a priori, at about 1/10 of the smallest live rate gap).
- **I2, never zero.** No reader under T turns an UNPRICED fill into a number before registration. Where the
  judge day is before registration, the strategy reads UNMEASURED in 100% of worlds.
- **I3, bar date in the store.** In worlds with a version step, every charge T stores for a priced bar equals the
  rate in force on that bar's date, never the judge day's.
- **I4, no lost bars.** T keeps every bar. T-B loses exactly the pre-registration bars, and their count is
  reported.
- **I5, size invariance.** On the real registry at the synced HEAD, `resolve_cost_dial` for each of the 46 live
  instruments returns the same `dial_bps` at USD 100 and USD 10,000, exactly. Instruments are dated 2026-12-02,
  and per-share legs use the share price stored on the row.
- **I6, materiality.** Over the worlds with `r != c`, T's mean absolute error in the forward score against the
  reference is at most half of CURRENT's. The bar is chosen a priori: one half, so a build that fixes less than
  half the error does not count.

**Plants. Each must go RED on its named invariant, on both fixed seeds.**
- **P1 `numeric_reader`:** `_paper_fills_bps`'s numeric-only read is applied to an UNPRICED fill. Must fail I2.
- **P2 `fallback_kept`:** T-F with no judge replacement. Must fail I1.
- **P3 `judge_day_in_store`:** the store charges the judge-day rate for a priced bar. Must fail I3.
- **P4 `size_variant`:** the I5 check run against a dial whose rate takes in the flat. Must fail I5.

**Seeds.** Fixed seeds 801 and 20261202, plus one fresh seed drawn from `os.urandom` and recorded in the record.

**Decision rule, fixed here.**
- Every invariant GREEN on all three seeds, with every plant RED on its own invariant on both fixed seeds:
  **build T PROVISIONAL**, with this note as the `--provisional` note.
- Any invariant RED: T is not built. The failure is reported with the ask.
- A plant GREEN: the gate is void, and is repaired before any verdict.

### 5.1 Amendment, after run 1 and before run 2 (2026-12-02)

**Run 1** was the gate alone at b4fa0acf, with records in `research/cl801/r1_*.json`. Fresh seed 3837874470.
It is **VOID** under the rule above, and it carries one finding.

- **The VOID: plant P3 `judge_day_in_store` went GREEN** (I3 0 bad on both fixed seeds). The plant was built
  wrong: it stored `rate_on(w, i, HORIZON)`, which for a bar before the version step is that bar's own rate.
  That is the bar-date rate, not the newest. **Repair:** the plant stores the newest rate known at the horizon,
  `rate_on(w, HORIZON, HORIZON)`, for every priced bar. This is what "the store charges the newest rate for a
  priced bar" means.
- **The finding: I1's sizer clause went RED on all three seeds** (max 1.80, 2.04 and 1.04 bps a step, against
  0.5). I1's exact clause held: 0 bad in 3,474 and 3,448 judged readings (T and T-F, per fixed seed).
  - The miss is second order. An additive per-fill netting cannot carry the cross term `g x (ref - stored)`
    on an exit fill held over a moving bar.
  - **This is a property of F101's additive seam (`net_of_fixed_fees`), not of T**, and it is recorded as a
    finding. Under the decision rule, T **as worded with additive netting is not built.**
- **Unchanged and GREEN in run 1:**
  - I2: 0 bad. P1 is RED on I2, 263 and 276.
  - I3 (unplanted): 0 bad.
  - I5: 46 of 46 equal. P4 is RED on I5, 45 of 46 unequal; the one equal instrument has no flat.
  - I6: T 0.0 against CURRENT 0.0022 mean absolute error.
  - P2 is RED on I1: 677 and 644.

**The amended option T′, fixed before run 2.** T′ is T, except that the sizer's reader replays the paper path
EXACTLY from the stored fills with the judge-time charges. It uses `t1_paper.step_paper`'s multiplicative
identity (entry x 1/(1+c), exit x (1-c)), the same identity R-F95's W4 used. It does not net an additive
per-fill series.
- **I1's sizer clause becomes:** the sizer's replayed per-step returns equal the reference path's to within
  1e-9, in every judged world.
- The 0.5 bps bar is not loosened. It is replaced by the exact bar, which is stricter.
- Every other invariant, plant, seed and the decision rule is unchanged.
- The additive reader stays in the gate and is reported beside T′, so run 2 restates the finding.

Run 2 uses fixed seeds 801 and 20261202 and a new fresh seed, with each plant run again.

## 6. Step 4 results (2026-12-02; these answer the pre-registration committed at b6f24992 as amended at 30673be5, gate alone at b4fa0acf, amended gate at 244c0f4a)

**Simulation leg:** scripts/mc_cl801_paper_rate.py

**Run records.** Run 1 is VOID (section 5.1) and is kept in `research/cl801/r1_*`. Run 2 is the result. Its
outputs are in `research/cl801/r2_*`, with the fresh seed in `r2_fresh_seed.txt`.
- Fixed seeds 801 and 20261202: **PASS**, sha1 adac522e8801.
- Fresh seed 3034705327: **PASS**, sha1 5484fa8736e5.

Two smoke runs are disclosed in their commit messages: 100 worlds on seed 1, before the gate commit, and 50
worlds on seed 2 with P3, before the amended gate commit. Neither is a result.

| Invariant (as pre-registered and amended) | Seeds 801, 20261202 and 3034705327 |
|---|---|
| I1 exactness after registration (T and T-F) | **holds**: 0 bad of 3,474, 3,448 and 3,450 readings |
| I1 sizer, T′ exact replay (amendment 5.1) | **holds**: maximum difference 0.0 on all three seeds |
| I1 sizer, additive netting (run 1's clause, reported) | **fails the 0.5 bps bar**: 1.80, 2.04 and 1.82 bps |
| I2 UNPRICED never a number | **holds**: 0 of 263, 276 and 275 pre-registration judgements read a number |
| I3 bar-date rate in the store | **holds**: 0 bad |
| I4 no lost bars | **holds** for T. T-B loses 17.0, 17.0 and 16.8 bars a world; M0 raises in 823, 799 and 812 of 2,000 worlds |
| I5 size invariance, real registry | **holds**: 46 of 46 instruments give an equal `dial_bps` at USD 100 and USD 10,000 |
| I6 materiality | **holds**: mean absolute forward-score error 0.0 for T against 0.00219, 0.00225 and 0.00216 for CURRENT (1,711, 1,693 and 1,683 worlds) |

Each plant reads RED on its own invariant, on both fixed seeds:

| Plant | Fails |
|---|---|
| P1 numeric_reader | I2: 263 and 276, every pre-registration judgement |
| P2 fallback_kept | I1: 677 and 644 |
| P3 judge_day_in_store, as repaired | I3: 709 and 776 |
| P4 size_variant | I5: 45 of 46 unequal |

P1 and P3 also fail I1, which is consistent: a wrong store, or a wrong read, also misprices the judged path.

**The verdict, by the pre-registered rule as amended: PASS. Build T′ PROVISIONAL.** Two things follow.

1. **The additive finding stands.** Additive per-fill netting, the shape of F101's `net_of_fixed_fees`, misses
   the exact path by up to about 2 bps a step at these rates. The build therefore uses the exact replay for the
   rate difference.
2. **F101's existing flat netting is not touched by this build.** It nets a flat fee, not a rate. The same cross
   term applies there, scaled by the flat: up to `g x flat`, which is of the order of 0.4 bps a step at a
   100 bps flat and a 1.5% bar. It is a LIMIT of that seam, to be logged as a fault through the door, not fixed
   here.

**Check against the scenarios the research covered.**
- Look-ahead: I3 holds, and P3 is the hindsight plant.
- The silent zero: I2 holds, and P1 is today's reader.
- A class fallback: P2.
- Complete-case loss: T-B's 17 bars a world.

One scenario is NOT simulated:
- **What it is:** a strategy whose schedule never arrives.
- **How T treats it:** T reads UNMEASURED for as long as it lasts, which is the registry's no-default rule.
- **Why it is unsimulated:** it waits on a ruled registration, as R-CL694-1 did.

**Agreement:** the three legs agree that the registry rate belongs on every priced bar, and that an unpriced bar
is a gap and never a number. The code says so through the registry's three rules and through T2's judge-day dial.
The record says so through 737's condition 2 and its *"silent default"*. The research says so through Sterne and
through the temporal sources' separation of first registration from correction.

The simulation confirms T′ exactly and refutes the additive reading. **They disagree in two places:**
- **Practice.** Every engine read (LEAN, zipline, backtrader) uses a class or zero default, which is option F.
  It is rejected here on 737's words and on the A source. The other-way case is that this may also be A-grade
  cost-paper practice; that is unverified, because the PDFs were NOT USED.
- **The judge-day price of an earlier unpriced fill rests on our own reading.** No source rules on
  evaluation-only valid-time pricing, so it is graded E. It is the convention T2 already applies to every fill.

## 7. LEFTOVERS (2026-12-02, session A3. On amos-assistant's word the hand is released. R-CL801-1 is READY and with Hussain.)

- RULING CL-801: R-CL801-1 is Hussain's. `fold_claim.py claim --provisional` REFUSED the build before 17:49Z, because CL-801 is a kept kind ("live orders or money (notional)", ledger 0766b79b). T′ is NOT built. The build design is in the builder log, progress row of 17:49:14Z.
- DRAFT F101 cross-term LIMIT: `research/cl801/f101_cross_draft.json` (uncommitted, in wt-A3). It is the door row for F101-SIZER-OMITS-DEPLOYED-FLAT (K05). The door REFUSED it OWNER_UNNAMED, and it is held by amos-assistant until the pool-owner door fix lands.

# R-F57 — the ISUS research proxy: what it is, how far it is from the holding, and who decides

*Fault CL-164, cluster `F57-ISUS-RESEARCH-PROXY`, folded 2026-10-09. Ledger
addendum: the one naming F57. Gate: `scripts/mc_f57_proxy_fidelity.py`.
Tests: `tests/test_f57_isus_research_proxy.py`. Module:
`adaptive_apex/testing/proxy_fidelity.py`, runner
`scripts/measure_proxy_fidelity.py`, wired into `scripts/loop_tester.py`.*

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/testing/t0_parity.py`
line 47 (pre-fix): `SERIES_SPEC = {"ISUS": {"symbol": "SPY.US", "field":
"adjusted_close"}}` under *"research series per registry instrument, where
they differ"* — no basis, no fit.

1. **Our own cached data.** `data/cache` holds SPY.US (adjusted, USD, to
   2026-10-08), GBPUSD.FOREX, SPUS.US, HLAL.US and ISUS.LSE — the last as a
   `close`-only daily file fetched 2026-09-19 and last bar 2026-09-18, i.e.
   20 days stale on 2026-10-08 because **nothing in the estate reads it**. A
   fresh vendor read (2026-10-09) shows ISUS.LSE **distributes twice a year**
   (adjusted/close ratio steps every May and November) and that the cached
   close drifts **1.2%/yr** below the adjusted series since 2016.
2. Docstring — none for the declaration; `research_symbol` (F47) says the
   proxy's fidelity is *"the declaration's own question"*.
3. **Provenance and its scope — this is where the basis was found.** Commit
   `f5b446f` (2026-08-30, addendum 145) added it without a basis. But
   addendum 130 records BH-ISUS-001 as *"buy and hold the S&P 500"*, JUDGED on
   S&P history 1993-2026 (8/8 doors, SPA p=0.0064), with ISUS as its **trade
   route**. So SPY.US is not an arbitrary stand-in: it is the **research
   object** that passed. The declaration conflated two objects.
4. **Who consumes the value.** T0 parity (does the rule compute — the
   research object is right), T1 paper (the running score), the strategy
   metrics, the watcher's freshness, and since F47 the held book.
5. **The store that records what happened.** `data/tester/t1_state.jsonl`
   BH-ISUS-001 `hold_px` 762.2 (SPY scale), equity 1.0179 on 2026-10-08; the
   newest period row's score 1.0044.
6. **Ledger — and a contradiction between two owners (clause (a)).** The
   ratified testing spec `amos_testing_loop_v3.yaml` T-R2 says *"the paper
   twin runs for the life of every live strategy; implementation shortfall =
   live minus twin, decomposed per Perold"* and *"the same signals trade in
   both worlds"*. Live would trade ISUS in GBP; the twin runs SPY in USD. On
   that twin, "shortfall" would carry the proxy's whole tracking error. The
   code and the ratified spec disagree, and that disagreement IS the finding.

## Station 1 — the row's figures, re-measured

| Row says | Measured 2026-10-09 |
|---|---|
| weekly corr in GBP 0.82 since 2016, TE 9.3% | **holds**: 0.822 / 9.36% on the adjusted series (561 weeks) |
| "corr 0.62 since 2008" USD | 0.605 (885 weeks) on close-only; the row's figure is close |
| annual gaps 13-16 points 2020, 2024 | **holds, and the cause is located**: they are in ISUS's own **NAV** (issuer: 7.11% vs SPY 18.33% in 2020, 8.88% vs 24.89% in 2024), so they are index composition, not LSE trading noise |
| ISUS.LSE "3 weeks stale" | holds (20 days); the cause is that no consumer reads it, not the vendor — a fetch on 2026-10-09 returned bars to 2026-10-08 |
| not in the row | ISUS distributes: the close-only series understates return by 1.2%/yr; the row's ISUS figures were computed on it |
| not in the row | **the published score is not reproduced by the same engine on the same series**: live 22 bar points, series 28 — the store stepped 09-01 -> 09-10 in one call before per-bar points existed (pre-L12, CL-08's history) |

## Gap (R3)

**Missing:** a basis for the declaration and any record of how far the
research object sits from the instrument the account would hold. **What the
system did in its absence:** published BH-ISUS-001's T1 score on SPY.US in
USD with nothing beside it — while, over the same forward window, the held
instrument returned **+8.3%** in GBP against the proxy's **+1.2%**.

**What the mechanism does that the check does not require:** (1) the
declaration names its ROLE (research object), its TRADE ROUTE (ISUS.LSE,
adjusted, GBX, account GBP) and its BASIS (R1), read through one resolver
`t0_parity.trade_route`; (2) `proxy_fidelity.fidelity_row` replays the REAL
`step_paper` on three series — research object, research object in the
account currency, trade route — so a difference between shadows is the
series and nothing else; (3) the weekly fit is carried with its n and window;
(4) a stale or absent route reads UNMEASURED with the reason; (5) the record
says whether the research shadow REPRODUCES the published score and, when
not, why — which surfaced the 22-vs-28 bar path no one had named; (6) it runs
every tester cycle and writes `data/tester/proxy_fidelity.jsonl`, which no
decision path reads (pinned by test).

## Classification

**Switching the series T1 scores on is HALT class 7** (`config/
delegation_interval.yaml`: *"any number a decision path newly reads"*, and *"A
CORRECTED number counts"*). It is NOT done: ruling **R-F57-1** for the
sitting, with the recommendation below. Everything built here is shadow:
added declaration keys no fetch reads (`get_daily` reads `symbol`, `source`,
`field` only), a new store nothing decides on, and an additive
`ISUS_LSE_ohlcv.csv` cache no loop reads for ISUS.LSE (searched: the creation
loop, prospecting and the sweep do not touch it). Not money, not a venue
order, not the universe or compliance (ISUS's CONDITIONAL screening status is
untouched), no amendment, no append-only rewrite, no external send.

## Research — three legs, graded

Primary sources gathered by a delegated research pass (scratch file; PDFs
read with `pypdf` where available). "CITED AND NOT QUOTED" shapes nothing.

| Grade | Source | Verbatim | For us |
|---|---|---|---|
| A | Kothari & Warner (2001), J. Finance 56(5):1985-2010 (read in the 1998 MIT working paper) | *"the performance measures are badly misspecified. Regardless of the performance measure, there are indications of abnormal fund performance ... when none exists."* | A holding scored on a benchmark with different characteristics produces a spurious verdict either way |
| A | Campbell, Serfaty-de Medeiros & Viceira (2010), J. Finance 65:87-121 (NBER WP 13088) | investors *"receive the foreign-currency excess return on their foreign assets, plus the return on foreign currency"* | An unhedged GBP holder's return includes GBPUSD; a USD score omits a leg the account bears |
| A | Ho, Abd Rahman, Yusuf & Zamzamin (2014), Pacific-Basin FJ 28:110-121 (abstract) | *"Islamic indices outperformed their conventional counterparts during crisis periods but results are inconclusive for the non-crisis periods."* | The gap is state-dependent, not a constant: a proxy is biased by regime |
| A | Sherif (2016), Investment Management and Financial Innovations 13(2) (full text) | *"While Islamic indexes are growth focused, conventional indexes are value focused ... Islamic indexes are sector oriented."* | Different style and sector exposure; ISUS's top 10 is 51.9% of the fund |
| A | Hayat & Kraeussl (2011), Emerging Markets Review 12(2):189-203 (abstract) | *"Muslim investors might improve their performance by investing in index tracking funds or ETFs"* | Treats Islamic and conventional benchmarks as different yardsticks |
| A | Lo & MacKinlay (1990), J. Econometrics 45:181-211 (abstract) | *"the effects of infrequent trading on ... the variance, autocorrelations, and cross-autocorrelations of returns"* | ARGUES THE OTHER WAY for co-movement: the London close lags New York (our lag-1 cross-corr 0.24); a reason to fit WEEKLY, not to score a different index |
| A | Petajisto (2017), FAJ 73(1):24-54 (abstract) | ETF prices *"can deviate significantly from their net asset values ... larger in funds holding international or illiquid securities"* | ARGUES THE OTHER WAY: ISUS's price carries premium noise — but that noise IS the price the account trades at, so for a P&L score it is truth, not error |
| A | Engle & Sarkar (2002 WP; 2006) (full WP) | *"For international ETFs ... Premiums and discounts are much larger and more persistent, frequently lasting several days."* | Transient: small against a multi-point annual index gap over a scoring window |
| B | iShares MSCI USA Islamic UCITS ETF factsheet, Sep/Oct 2026 (BlackRock sells the fund) | *"Use of Income : Distributing"; "Distribution Frequency : Semi-Annual"*; tickers *"ISUS / ISDU"*, listing currency *"GBP / USD"*; 2024 *"8.88"* vs benchmark *"8.99"* | ISUS is the GBP line; adjusted close is required; the fund tracks its own index to ~15bp, so the SPY gap is the index |
| B | MSCI Islamic Index Series Methodology, Oct 2024 (MSCI licenses the index) | *"uses Total Assets as the denominator"*; receivables plus cash *"33.33%"* | A book-denominator screen unlike S&P's market-cap screen — why SPUS (S&P Shariah) is no closer: 17.6 points from ISUS in 2024 |
| B | FTSE Yasaar Shariah Ground Rules v4.6, Feb 2026 (FTSE Russell sells the index) | *"accounts receivable and cash are less than 50% of total assets"* | HLAL's screen is looser again; HLAL is the least-bad proxy and still ~9% TE |
| E | the research pass's pre-registrations | (1) constituent check of the 2020/2024 reviews; (2) ISUS LSE vs NAVxGBPUSD premium budget; (3) verdict stability at daily/weekly/monthly scoring | Pre-registered here; (3) is a T1-wide scorer change and another cluster's |

Roll (1978) is quoted only second-hand; Solnik (1974), Scholes & Williams
(1977), Hussein & Omran (2005), Girard & Hassan (2008) and Charles, Darné &
Pop (2015) are CITED AND NOT QUOTED and shape nothing.

## Measured on this tree (derived from data, `data/cache` + a 2026-10-09 vendor read)

| Figure | Value |
|---|---|
| weekly 2016-2026, ISUS.LSE adjusted vs SPY.US USD / GBP | corr 0.695 / **0.822**; beta 0.63 / 0.78; TE 12.6% / **9.4%**; drift −1.3% / −2.2% a year |
| weekly 2020-2026 vs SPUS GBP / HLAL GBP | corr 0.822 / 0.855; TE 10.3% / 9.1% — **no Islamic proxy beats SPY in GBP materially** |
| ISUS.LSE close-only vs adjusted | drift **−1.2%/yr** (semi-annual distributions) |
| forward window since admission (27 returns), the real engine | score on SPY.US **0.868**, SPY in GBP **1.936**, ISUS.LSE **2.898**; each se ≈ 1.6 |
| published score vs the same engine on the same series | 1.004 on **22** bar points vs 0.868 on **28** — not reproduced; the live store's bar path, not the series |

## Simulation

`scripts/mc_f57_proxy_fidelity.py`, five arms × seeds 7, 11 and the run day,
read through the shipped `fidelity_row` replaying the real `step_paper`:
DIVERGENT-INDEX, CURRENCY-BLIND, DIVIDEND-BLIND, STALE-ROUTE, COLLAPSED-LIVE.
**15 of 15 plants alarmed, 0 of 15 twins**, two runs byte-identical. **Its
first version was FALSE**: COLLAPSED-LIVE alarmed on the SIZE of the score gap,
and at a 60-bar window six collapsed bars moved it only 0.02-0.05, under the
arm's own 0.05 line — the plant passed. Re-thresholding would have tuned the
check to the build; the record now carries a structural reproduction check
(bar count and score), which the arm reads.

**The decision evidence (`--decision`)** — 2,000 block-bootstrapped forward
windows (block 10 days) per length, on 2,656 joint days since 2016 and 1,667
since 2020: how far each candidate's running score sits from the score on the
held instrument, and how often its sign disagrees.

| window (bars) | SPY.US USD med err / sign flips | SPY.US GBP | HLAL GBP (2020+) | ISUS close-only |
|---|---|---|---|---|
| 20 | 0.95 / 22.1% | 0.61 / 13.7% | 0.58 / 13.7% | 0.00 / 0.8% |
| 60 | 0.50 / 18.9% | 0.33 / 12.3% | 0.34 / 12.0% | 0.00 / 1.2% |
| 120 | 0.35 / 16.8% | 0.24 / 12.0% | 0.23 / 9.8% | 0.04 / 1.5% |
| 250 | 0.24 / 13.7% | 0.16 / 9.4% | 0.16 / 10.1% | 0.04 / 2.1% |

A score at the T1 horizon is wrong in sign about one time in five on the
current declaration, and one in eight even converted to GBP.

## Break test of the recommendation

* **Reused holdout** — none: no parameter is fitted; the bootstrap measures
  error against a target fixed by definition (the held instrument).
* **Hindsight labels** — the switch would RAISE BH-ISUS-001's current score
  (0.87 → 2.90). **That is not the reason and must not be read as one**: the
  bootstrap's error is absolute and sign-symmetric, and in 2020 and 2024 the
  same switch would have LOWERED it by 10-16 points of return. Pre-registered.
* **Small N per cell** — one 27-return window has se ≈ 1.6, so today's gap
  (−2.03) is about 1.3 se; the decision stands on the 2,000-window bootstrap,
  never on today's row.
* **Uncounted trials** — five candidate series were measured; the
  recommendation is not the best-scoring of them but the series the account
  holds, chosen by definition before measuring. No selection inflation.
* **Cost differences** — every shadow charges the same equity class cost
  (5.51 bps/side); the GBP 1.00 minimum is the registry's, unchanged.
* **A settled ruling it re-opens** — addendum 130's judgement stays on the
  research object: T0 keeps SPY.US. ISUS's CONDITIONAL screening status is
  untouched (HALT class 3, not entered). T-R2 SUPPORTS the switch.
* **An existing module it duplicates** — `capability_inventory --check`
  "fidelity", "tracking error", "proxy", "series_spec", "own series":
  nothing measures a declared proxy; F42's `sim_calibration` checks a
  simulation constant and F47's resolver is the key, not the fit.

## Reconciliation

**Code** scores the holding on its research object in USD. **Vault/ledger**
ratified ISUS (GBP line) as the trade route, judged the strategy on SPY, and —
in T-R2 — defined the paper twin as the baseline of live-minus-twin
shortfall. **Research** says a proxy with a different index, currency and
style misstates the holder's return (A), that the gap here is index-level
(B, the issuer's NAV), and that the instrument's own price is noisy for
co-movement (A) but is, by definition, the price the account earns. Why they
disagree: the declaration was data plumbing written before T-R2's shortfall
had a live leg, and it named one object where there are two. Decided on the
reconciled picture: **two objects, both declared**; T0 keeps the research
object (it asks whether the rule computes); the scoring series for the twin is
R-F57-1. **Recommendation for R-F57-1: score T1, the strategy metrics and the
T-R2 twin for BH-ISUS-001 on the trade route — ISUS.LSE adjusted close in
GBP — by re-basing the paper state from admission; keep the research object
for T0, and leave the held book's co-movement series to its own question
(asynchrony argues for a US-close series there).** Until ruled, the shadow
runs beside the published score every cycle.

**Agreement:** all three legs agree that SPY.US in USD is not the holder's
return — the literature on currency and benchmark choice (A), the issuer's
NAV gaps (B), our weekly fit and the bootstrap (D) — and that no USD Islamic
ETF is a closer proxy than SPY in GBP. They DISAGREE only on the own series'
noise: the asynchrony and premium literature (A) treats it as measurement
error, which is right for co-movement and wrong for P&L, where the traded
price is the target. That is why the recommendation is per-purpose.

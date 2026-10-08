# R-CL147 — the held book reads the series its sibling DECLARES

*Fault CL-147, cluster `F47-HELD-BOOK-SERIES-KEY`, folded 2026-10-08. Ledger
addendum: see `MILESTONE_LEDGER.md` (the addendum naming F47). Gate:
`scripts/mc_f47_held_book_series.py`. Tests: `tests/test_f47_held_book_series.py`.*

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/held_book.py`
`load_adjusted_series` builds the cache stem from the argument —
`safe = instrument.replace("/", "-").replace(".", "_")` — and `load_held_book`
passes it the REGISTRY instrument; `adaptive_apex/testing/t0_parity.py` line
47 declares `SERIES_SPEC = {"ISUS": {"symbol": "SPY.US", "field":
"adjusted_close"}}` under *"research series per registry instrument, where
they differ"*.

1. **Our own cached data — answered.** `data/cache` holds `SPY_US_daily.csv`
   (8,480 bars, 1993-01-29..2026-10-07, sidecar field `adjusted_close`) and
   `ISUS_LSE_daily.csv` (3,707 bars, last 2026-09-18, sidecar field `close`);
   there is no `ISUS_daily.csv` and no `ISUS_ohlcv.csv`. Measured on this tree:
   `load_held_book` returns 3 members of 15 admitted with BH-ISUS-001 excluded
   *"no cached series for 'ISUS'"*; `load_adjusted_series("ISUS")` 0 rows,
   `("SPY.US")` 8,480. The row's figures reproduce exactly.
2. Docstring — `held_book.py` says the book is *"every strategy the tester has
   ADMITTED"* replayed *"over the same cached adjusted-close series"*. "The
   same" as what the tester uses is SPY.US for ISUS; the loader used something
   else.
3. Provenance and scope — SERIES_SPEC entered at commit `f5b446f`
   (2026-08-30, addendum 145) with no stated basis (R1-blank: logged as
   CL-164, below).
4. **Who consumes the value — this is where the contradiction is (clause (a)).**
   Five modules read the declaration by hand (`scripts/t0_parity_run.py`,
   `scripts/t1_paper_run.py`, `scripts/measure_strategy_metrics.py`,
   `adaptive_apex/health/watcher.py`, `scripts/mc_live_edge_monitor.py`); two
   readers of registry instruments did not — `held_book.load_held_book` and
   `scripts/loop_background.py` `_forward_regime`'s `series_fn`. The second is
   NOT in the row and was found here.
5. The store that records what happened — `data/tester/t1_state.jsonl`
   BH-ISUS-001 `hold_px` 762.2 (SPY scale; ISUS.LSE trades near 7,868 GBX), and
   its newest period row's running score 1.2686. The weight is earned on SPY.US.
6. Ledger — addendum 644 (F42) found and handed this off; addendum 648 (F43)
   logged it and recorded that `load_adjusted_series` is not the sweep's loader.

## Differential

| Candidate gap | Evidence that separates |
|---|---|
| **G1 — the held book never reads the declaration** (a join key: registry instrument vs research series) | Passing the declared symbol yields 8,479 returns and the member enters; nothing else changes. CONFIRMED. |
| G2 — the ISUS data are genuinely absent / stale | Refuted: SPY.US is present and fresh to 2026-10-07; ISUS.LSE is also present. The absence was produced by the key, not the cache. |
| G3 — the declaration itself is wrong, and the loader was right to find nothing | Not the cause (the loader did not consult it at all), but the declaration's FIT is a real, separate question: measured below and logged as CL-164, not folded here. |
| G4 — the member should be replayed on ISUS.LSE, its own traded series | Rejected for THIS fold by the research and our measurement (Reconciliation): the weight is earned on SPY.US, and ISUS.LSE's daily series is clock-asynchronous to most candidates. |

## Gap (R3)

**Missing:** one reader of `SERIES_SPEC` for callers holding a REGISTRY
instrument. **What the system did in its absence:** each consumer re-derived
`SERIES_SPEC.get(inst, {}).get("symbol", inst)`; two forgot, so the held book
dropped its only buy-and-hold member as "no cached series" and the forward
regime read BH-ISUS-001 as *"no labelled returns"* — both absences that were a
lookup under the wrong key, worded as absences of data.

**What the mechanism does that the check does not require:** (1)
`t0_parity.research_symbol` is the one reader beside the declaration, and
`held_book.load_research_series` returns the symbol and whether it was a
declared substitute, not just rows; (2) the book's report names, per member,
the series it stands on and whether that is a declared proxy (`report["series"]`)
— visible rather than silent; (3) an exclusion under a declared key names both
keys and the declaration, so the next genuine absence cannot read as the
instrument's own; (4) the forward-regime labels — a consumer the row did not
name — go through the same resolver; (5) a ratchet pins the set of hand-readers
of `SERIES_SPEC` so it may shrink and never grow.

## Classification

Not money, not a venue order, not the universe or compliance, no amendment,
no append-only rewrite, no external send. **Is it a new number in a decision
path?** g4 is RECORDED and never gates (`adaptive_apex/research/judge.py`:
*"g3 and g4 record; their unruled thresholds cannot fail anything"*), so no
verdict can move; the forward-regime weight for BH-ISUS-001 stays
non-estimable (20 observations against a floor of 30). The recorded g4 value
changes, measured below. Delegated: engineering, no ruling.

**Station-1 restatements of the row.** *"makes g4 easier to pass"* — g4 has no
line; nothing passes or fails on it. *"every candidate's correlation to it is
understated"* — false as a universal: over 14 measured candidates the mean
change is **−0.016** (max |Δ| 0.133); the AMD candidates read HIGHER without
the market leg (1.000 → 0.867–0.927 with it), MXNZAR moves −0.034 → +0.012,
and DPLM.LSE and MCK.US go from unmeasured to measured. Direction is
candidate-dependent.

## Pre-mortem

*Assume this failed in a month.* (a) A new consumer reads `SERIES_SPEC` by
hand again and forgets — closed by the hand-reader ratchet test. (b) Someone
"fixes" `load_adjusted_series` itself to substitute, breaking the seven callers
that pass SWEEP symbols and `mc_live_edge_monitor`'s proxy flag — the
docstring says why not, and the twin test pins identity for undeclared keys.
(c) The proxy is quietly treated as the instrument — the report now says
`declared: true`, and CL-164 carries the measured fit. (d) F50 (session -1d)
imports the loader for T-R14 with registry keys — told in session to use
`load_research_series`.

## Research — three legs, graded

Primary sources gathered by a delegated research pass (scratch file, quoted
where read; "CITED AND NOT QUOTED" lets a source shape nothing).

| Grade | Source | What it says | For us |
|---|---|---|---|
| A | Martens & Poon (2001), J. Banking & Finance 25:1805-1827 | *"The use of close-to-close returns underestimates returns correlation because international stock markets have different trading hours"*; quoted via Schotman & Zalewska (2006, p.466): S&P 500 vs FTSE 100 *"increases from 0.37 to 0.63"* on synchronous 16:00 GMT prices | Our pair is this city pair. ISUS.LSE's daily series understates co-movement with US-close candidates |
| A | Schotman & Zalewska (2006), J. Empirical Finance 13:462-494 | *"using weekly frequency does not sidestep the consequences of the time-match problem but leads to significant loss of information"* | Weekly aggregation is not a free fix, and costs tail observations |
| A | Lo & MacKinlay (1990), J. Econometrics 45:181-212 | abstract: a model of *"nonsynchronous asset prices based on sampling with random censoring"* with implications for *"cross-autocorrelations of returns"* | Thin trading (ISUS: empty book observed) attenuates correlation even without a clock offset |
| A | Campbell, Serfaty-de Medeiros & Viceira (2010), J. Finance 65:87-121 | *"the US dollar ... ha[s] moved against world equity markets"* | ARGUES THE OTHER WAY: a USD proxy misstates a GBP holder's tail — logged as CL-164 |
| A | Roll (1977), JFE 4:129-176 | *"any valid test presupposes complete knowledge of the true market portfolio's composition"* | ARGUES THE OTHER WAY: a stand-in answers a question about the stand-in — so it must be RECORDED as one |
| A | Ho, Abd Rahman, Yusuf & Zamzamin (2014), Pacific-Basin FJ 28:110-121 | *"Islamic indices outperformed their conventional counterparts during crisis periods"* | The conventional proxy is least faithful in the tail g4 reads; contested (Hussein & Omran 2005, CITED AND NOT QUOTED) |
| A | Petajisto (2017), Financial Analysts Journal 73(1) | ETF prices *"can deviate significantly from their net asset values"* | ISUS's own price carries premium noise a co-movement estimate does not want |
| B | MSCI USA Islamic Index factsheet, Sep 2026 (MSCI sells the index licence) | beta 0.92, tracking error 4.84% (monthly, USD), 139 constituents vs 513 | Index-level divergence is about half our traded-series 9.3% |
| B | Burns, Portfolio Probe blog (2011; sells portfolio software) | *"the diversification of portfolios will look too good"* under asynchrony | Shapes, does not decide: states the consequence for a diversification statistic |
| E | Usman et al. (2019) vs Houidi & Ellouze (2022) | lower-tail decoupling of Islamic stocks: asserted vs not upheld | Pre-register; do not assume |

Epps (1979), Scholes & Williams (1977) and Burns, Engle & Mezrich (1998) are
CITED AND NOT QUOTED and shape nothing here.

## Measured on this tree (derived from data, `data/cache`, 2026-10-08)

| Figure | Value |
|---|---|
| SPY(USD) vs ISUS(GBX), daily since 2008 | 0.51; lag-1 cross-correlation 0.22 |
| same, weekly since 2008 / with SPY in GBP | 0.62 / 0.77 |
| weekly, SPY in GBP, since 2016 | 0.82, annualised tracking error 9.3% |
| daily, GBP, since 2016: lag 0 / ISUS lags SPY / SPY lags ISUS / sum (E-3) | 0.475 / 0.232 / 0.047 / **0.754** — most of the daily gap is the clock |
| joint-lower-decile, daily GBP since 2016 (E-1) | 0.719 on 106 joint observations (full-sample 0.475) |
| ISUS member's g4 pair measured, proxy vs own, 14 candidates (E-2) | 6 vs 5 measured; US candidates measure more on the proxy, ABBN.SW on the own series — the research's clock precondition, on our data |
| held book before / after | 3 / 4 of 15 admitted; BH-ISUS-001 weight share 12.7% |
| g4 Δ (after − before), 14 candidates measured both ways | mean −0.016, max \|Δ\| 0.133 |
| forward regime, BH-ISUS-001 | before *"no labelled returns"*; after 20 observations join LOW_VOLATILITY_RANGE, below the 30 floor; the other 14 strategies byte-identical |

## Simulation

`scripts/mc_f47_held_book_series.py`, four arms × seeds 7, 11 and the run day:
KEYED-ON-REGISTRY, SILENT-ABSENCE, OVER-SUBSTITUTE and ASYNC-MEMBER. **12 of 12
plants alarmed, 0 of 12 twins**, two runs byte-identical, five fresh days
GREEN. ASYNC-MEMBER simulated the research's leg 1 on g4's OWN statistic:
a member observed ~5 hours earlier with 20% stale prints reads a lower-tail
correlation **0.23–0.27 below** the synchronous truth on average over 40 worlds,
twin within ±0.03. **The gate's first version was FALSE** — one draw per seed
and a twin hard-coded `False`; given a real twin, one draw's gap reached 0.20
and a twin alarmed. It now reads the mean over replications.

## Break test

* **Reused holdout** — none: the book replays full history, as before; the
  candidate's held-out map is unchanged.
* **Hindsight labels** — the forward-regime labels are the loop's own
  `filtered_labels` (causal), unchanged.
* **Small N per cell** — the ISUS pair is unmeasured on 8 of 14 candidates
  (tail floor 60); recorded as unmeasured by g4 itself, never averaged in.
* **Uncounted trials** — none: no selection is made on the new member.
* **Cost differences** — `cost_of("ISUS")` resolves to equity 5.51 bps/side,
  the class T1 charges; unchanged.
* **A settled ruling it re-opens** — none. R-CL-17 (*"held book = ALL passed
  strategies weighted by running score"*) is what this restores.
* **An existing module it duplicates** — `capability_inventory --check`
  "series_spec", "research series", "resolve series", "series symbol":
  only `t0_parity` holds the declaration; F43's trusted-series module (its
  resolve_cache_read, on disk and uncommitted when this was written) maps
  SWEEP symbols to files and is not a registry resolver. The resolver sits beside the declaration rather than duplicating
  the five hand derivations; migrating them is left (behaviour-identical) and
  the ratchet stops new ones.

## Reconciliation

**Code** runs SPY.US for ISUS in T0, T1 and the metrics, and ran NOTHING for
it in the held book. **Vault/ledger** ratified ISUS (GBP share class) as the
traded instrument on 2026-07-31 and never ruled which series the tester
replays it on. **Research** says the instrument's own London series would
understate co-movement with US-close candidates (A) and that a USD,
conventional-index proxy misstates a GBP Islamic holding (A). Why they
disagree: the declaration was written as a data-plumbing choice in the
tester's P2 build and never carried a basis. Decided on the reconciled
picture: the held book reads the DECLARED series — the one the member's weight
was earned on, so returns and weight are one object — records it as a proxy,
and the proxy's fidelity becomes CL-164 for the declaration's owner. The
research's own premise that g4 GATES is wrong for this estate (it records),
which is why its "conservative direction" argument shapes and does not decide.

**Agreement:** the three legs agree that ISUS's own series and SPY.US are not
interchangeable and that a member must be replayed on ONE series its weight
was earned on and say which; they DISAGREE on whether the proxy is good enough
— asynchrony literature and our lead-lag sum say most of the daily gap is the
clock (for the proxy), the currency and Islamic-index legs say a real residual
remains (against). That disagreement is CL-164's, recorded with its measured
fit, and is not settled by this lookup.

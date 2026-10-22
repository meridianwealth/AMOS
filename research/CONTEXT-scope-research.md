# CONTEXT: is the estate's scope too broad? (asset selection and strategy family/shape selection)

> ## AUTHORITATIVE: what "tier 1 and tier 2 fixes" means (confirmed by Hussain, 2026-10-22; supersedes every other reading in this document)
>
> The tiers are the ones defined on each cluster in `tools/fold_clusters.py` (the `Cluster.tier` field and its comment, also stated a priori in vault `05-build/fault-build-order.md`):
>
> | Tier | Definition |
> |---|---|
> | 1 | On the money path, or the binding constraint. |
> | 2 | Frees another cluster, or is undetectable by the health estate. |
> | 3 | Everything else. |
>
> Counted from the module on 2026-10-22: 100 clusters, 13 in tier 1, 51 in tier 2, 36 in tier 3. Each cluster is a mechanism with an owner surface and the fault rows (CL ids) that name its gap; a cluster is "folded" when its rows are folded into the register. Which clusters are open or done is read with `tools/fold_clusters.py --status` and `tools/assignments.py status`; this document does not restate that, because it changes daily.
>
> **Tier 1 clusters (13):** F01-JUDGE-VALIDATION-SET, F02-GATES-THAT-CANNOT-FAIL, F03-DATA-GATE-GATES-NOTHING, F04-SHAPE-MAP-COVERAGE, F08-HUNT-BY-SHAPE, F10-LOOP-COST-INPUT, F16-PAPER-AND-FORWARD-EVIDENCE, F21-GOVERNANCE-TOOLING, F25-GOV-CITED-RULINGS, F27-FAULT-INTAKE, F73-KILL-SWITCH-MISSING-DEFAULT, F91-SESSION-ACCOUNTABILITY, F97-SCORECARD-TRUNCATED.
>
> **Tier 2 clusters (51):** F05-SPAWN-ROUTE-AND-EDGE-MAP, F06-TRIAL-REGISTRY-BLANK-SLOTS, F07-HUNT-ALLOCATOR-LEARNER, F09-LOOP-RECORD-UNTIMED, F12-ENSEMBLE-STATION, F13-BREADTH-AND-THEME, F14-VENDOR-FETCH-AND-TIME, F15-PREMIUM-AND-BUCKET-ROUTE, F17-CREATION-FEEDBACK-CIRCUIT, F19-LOOP-MAIN-REFACTOR, F20-HEALTH-ESTATE, F22-HARNESS-HYGIENE, F23-TESTING-ENGINE-LOG, F26-ORDER-RACE-CLASSIFIER, F28-LIVE-PATH-RESIDUE, F29-RESTATED-CACHES, F33-CROSS-ASSET-PANEL-OWNERS, F34-LIVENESS-SCOPE, F35-SITTING-RULING-ROUTE, F43-TRUSTED-PREFIX-UNENFORCED, F44-LEDGER-CORRECTION-MERGED, F46-REGISTER-SHAPE-UNWATCHED, F47-HELD-BOOK-SERIES-KEY, F50-PASS-CANNOT-BE-REVOKED, F52-EXECUTOR-ACCESS-DENIED, F53-MILESTONE-UNSCORED, F54-OPPORTUNITY-STAGE-MOVED, F55-WORK-ORDER-DUPLICATES-REGROW, F56-DONE-CREDITED-TO-ANY-COMMIT, F57-ISUS-RESEARCH-PROXY, F58-TRACKED-LIVE-STORES, F59-D7-CLASS-UNPROPOSED, F60-REGIME-WINDOW-UNBOUNDED, F62-BOUNDARY-OWNER-CALLERS, F63-EXECUTION-LATENCY-UNMEASURED, F64-RCL16-RETURN-UNITS, F66-ARTIFACT-RECORDS-UNGUARDED, F68-FORWARD-COST-BASIS, F69-GHOST-MATCH-UNANCHORED, F70-DATA-GAP-OPEN-ITEMS, F72-FILL-CAPTURE-UNSCHEDULED, F77-BREADTH-RECORD-UNSCHEDULED, F78-ASK-TIER-RATCHET, F81-US-EQUITY-SPREAD-POINT, F86-WORK-ORDER-RETIREMENT, F88-CREATION-E-FORM, F93-FX-CONVERSION-UNCHARGED, F95-PAPER-FX-NOTIONAL-FREE, F98-IN-PLACE-STORE-WRITES, F100-VAULT-READERS-UNPINNED, F102-FORWARD-AVERAGED-TRADING.
>
> Any other sense of "tier" below (the register's Tier column, Hussain's 2026-10-06 and 2026-09-24 rulings, the T0/T1/T2 tester ladder) is background and is NOT what "the tier 1 and tier 2 fixes" means in the task for which this document was written. The two mitigation approaches are for the case where these tier 1 and tier 2 cluster fixes do not bring the estate closer to its next milestone. Do not draw conclusions from a cluster's NAME alone; a cluster's note and rows say what it actually fixes.


Written 2026-10-22 by a read-only research pass over the repo `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` and the vault `~/Documents/AMOS-vault/`. Nothing was run that writes. This document supplies context and evidence; it makes no recommendation. Where a figure could not be found it says UNVERIFIED and names what was looked at.

Provenance labels used throughout (CLAUDE.md rule R1): **MEASURED** = computed by this pass from a named store, or read from a record that states it was measured; **SIMULATED** = the record says a simulation produced it; **ASSERTED** = a document or ruling states it and this pass did not reproduce it; **A PRIORI** = chosen by ruling or design with stated reasoning. Paths are relative to the repo root unless prefixed `vault:`. "Addendum N" means `MILESTONE_LEDGER.md` (88,502 lines at the time of reading; line numbers given where useful).

## Table of contents

1. Purpose, how to use this, and what "tier 1 and tier 2 fixes" refers to
2. The milestone in plain terms, and where each measure stands
3. The current scope, measured (assets)
4. The strategy side (families, shapes, themes, variants, routes, allocator)
5. The funnel and where it chokes
6. Multiple-testing price of breadth, and sample sufficiency
7. Cost and execution side of scope
8. Paper book, forward evidence, release lag
9. What has already been tried on scope
10. Bottlenecks as the record states them (labelled)
11. Measuring instruments available (and their limits)
12. Constraints that bound any narrowing
13. Glossary
14. What could not be verified

---

## 1. Purpose, how to use this, and "tier 1 and tier 2 fixes"

**Purpose.** A later research agent must judge whether the estate's search scope is too wide on two axes, and whether, when, where and how-to-verify a narrowing would be right. This document does not judge. It reports the build's current scope, where candidate strategies die, what each constraint costs, what was already tried, and which measuring tools exist. Section 14 lists what could not be verified; read it before trusting any single number.

**How to use it.** Sections 3 to 8 are the evidence. Section 10 collects the bottlenecks as the record itself states them, each labelled by grade. Section 11 lists tools. Section 12 lists the rules that bound any change. If a number here disagrees with a live store, the store is right (CLAUDE.md: "Before treating a document claim as fact about the code, check the code").

**What "tier 1 and tier 2 fixes" most probably refers to (ambiguity flagged).** The phrase is not defined in the user's brief, so I searched the record. The strongest match is the **Tier column of the one register**, `vault:05-build/open-items.md` (the `Seq` table, read with `tools/register.py --tier N`). The tiering was ruled by Hussain on 2026-09-24 in `vault:05-build/cost-and-paper-build-order.md` ("THE ORDERING RULE ... THREE TIERS"):

- **Tier 1 = MULTIPLIERS**: change HOW we build; test: "does it change the reliability of ALL future work, rather than the outcome of one milestone?"
- **Tier 2 = MILESTONE-AFFECTING**: on the current milestone's path; "boils on the NEXT check ... regardless of severity".
- **Tier 3 = EVERYTHING ELSE**: climbs on persistence.

Reading `tools/register.py --tier N` on 2026-10-22 (read-only) printed: tier 1 = 14 of 258 rows shown, tier 2 = 30, tier 3 = 15 (the tool's default is "everything outstanding"; I did not verify the default filter beyond that docstring). Tier-1 rows still shown: I59 HC-ZERO-TOLERANCE-RAISE, I60 HC-LEFTOVER-GATE, L01 CR-PILOT-TRADE-UNIT, L02 CR-PIT-REPLAY, L03 CR-BOUNDARY-OWNER, L04 CR-BARCLOSE-OWNER, L09 CR-SCREEN-CORE, L10 CR-GOV-READINGS, L12 CR-FORWARD-EXPOSURE, L14 CR-CHECK-CAN-ANSWER, L22 CR-HUNT-BY-SHAPE, L28 CR-SELECTION-SHADOW, L32 CR-HOLDOUT-DISCIPLINE, L53 CR-DATA-GATE. Tier-2 rows include D9 (BTC archive missing November 2025), D10, G10 (paper engine size-blind), G24, G35, G36, G38, G40 (traded_universe is a second source), H2, I30, I32, I50 to I52, I57, I61, L06, L13, L19, L23, L27, L31, L41 (ISUS proxy fidelity), L42 (regime proposals), L44, L58 (data-gap acts), Y03, Z01 (evidence sizing, "not one strategy has the observations to be sized"), Z02. Tier-3 rows include Z3 M14-BREADTH-RESTATED, G39 CP-PRICEABLE-SPAN, G23 CP-RELOOK, and the Hussain-owned governance rows X01, X08 to X11, X12, X14, X17. (Source: `py -3.14 tools/register.py --tier 1|2|3`, run 2026-10-22.)

**Other, different "tier" usages in the record** (do not conflate): (a) the hunt's knowledge tiers KK / KU / UU (known-known, known-unknown, unknown-unknown) with the ruled R-CL-14 split 0.50 / 0.35 / 0.15 (`data/loop_state/bg_hunt_allocation.jsonl` newest plan row, `tier_split`); (b) the data-gap ranking labels "TIER 1 — FIX NOW, WORTH THE DATA" (own near-miss) versus "TIER 2" in `data/loop_state/bg_data_gap_state.json`; (c) the live risk switch Tiers 1 to 3 in `adaptive_apex/testing/risk_switches.py`; (d) ledger line 25425 "tier-1/tier-2 seeding" in the prospecting presence work. If the user means something else (for example "tier 1 and tier 2" as groups of the fix-loop queue), that is not established here.

**Observation about the register tiers that bears on the question** (MEASURED from the row titles above): almost every tier-1 and tier-2 row is about how evidence is built, checked, costed and routed (data gate, holdout discipline, screen core, forward exposure, cost registration, health visibility). Only a few change what the search covers: L22 (hunt by shape), L53/L58 (data gate and data acts, which decide which cells can be judged), Z3 and G39 (re-measure years-to-evidence at the real breadth, and the priced span), and G40 (`traded_universe` second source). None of the listed rows proposes shrinking the universe or the family set.

---

## 2. The milestone in plain terms, and where each measure stands

**Current milestone.** Goal contract version 5, ratified by Hussain 2026-09-11 (ledger addendum 262), `data/health/goal_contract.json` (a list of 5 versions; the last is version 5). Its stage-scoped line `M5.stage1_exit`: "CURRENT MILESTONE: Stage-1 exit (Early Proof of Value)". Done-measures are ARCH-06 section 41's Stage-1 row, seven elements: principal value proposition supported; complete evidence and PRL (prediction-registered-before-run) trail; repeatable paper outcome; precision and value-weighted recall gates passed; user reliance or adoption signal; continuation economics credible; scored adaptation-proposal record for the testable classes (v1.4 / D7). Its negative clause: "NOT exited by assertion: not on simulation/replay evidence alone (s27 modes), not with recall gates waived, not without the baseline comparison s42 pre-registers, not with the adaptation record missing". The horizon line `HZ2.100k` (GBP 100k matured NET capital in live modes only) sits beyond Stage 2.

**Where each measure stands**, from the newest saved score `data/health/milestone_scores.jsonl` (14 daily rows, 2026-10-09 to 2026-10-22; `adaptive_apex/health/milestone_score.py` reads each measure from its own record; I read the saved output only):

| # | Measure | State 2026-10-22 | Reason / detail (quoted from the row) |
|---|---|---|---|
| 1 | principal value proposition supported | UNMEASURED | NO_INSTRUMENT: no section 42 comparison record exists |
| 2 | complete evidence and PRL trail | UNMEASURED | AWAITING_HORIZON: replay half admissible (20,783 resolved, every one registered before its run); paper half awaits first 63-period g3 horizon; furthest paper strategy S-BG-0238 at 31 of 63 |
| 3 | repeatable paper outcome | UNMEASURED | BELOW_FLOOR: largest pooled paper n is 4 of 30 (stretch_reversion on ibkr) |
| 4 | precision and value-weighted recall gates passed | NOT_MET | gate run 2026-08-08 failed: per-scenario floor (E2-3, E2-4 below 60%) and effective N 35.0 < 80 |
| 5 | user reliance or adoption signal | UNMEASURED | NO_INSTRUMENT |
| 6 | continuation economics credible | UNMEASURED | NO_INSTRUMENT |
| 7 | scored adaptation-proposal record | UNMEASURED | AWAITING_HORIZON: 4 raised, none scored in the regime-threshold class; 1 scored in the universe class |

`exit_evidence_complete` is false. The same states repeat on all 14 saved days (no movement in the saved history). The score tool never prints a count of measures met by design.

**Plain reading.** Of the seven measures only one has been evaluated at all and it failed; five have no instrument; the two that do have instruments (2 and 3) are waiting on elapsed paper time or paper sample size. The measure that scope most obviously touches is #3 (paper n per pool). G6-2 of section 43 (the later capital gate) says the lever for shortening the evidence window is breadth, and it is capped; see section 12.

---

## 3. The current scope, measured (assets)

### 3.1 What names an instrument (four places)

1. `config/instrument_universe.yaml` (hand file, 244 lines). MEASURED count 173 entries: crypto 50, equities_screened 5, equities_research_proxies 4, commodities 17, research_only 7, fixed_income 2, real_estate 2, forex 28, equities_singles 58. Header: "Adding an entry is an edit with a basis"; the loop visits classes round-robin so "TRADABILITY NEVER DELAYS DISCOVERY" (operator concern 2026-08-30).
2. `data/prospecting/instrument_universe_synced.yaml` (machine-written, 1,103 entries: crypto 502, equities_singles 597, research_only 4 after dedup against the hand file; the file itself has 1,256 rows: crypto 552, equities_singles 700, research_only 4). Crypto rows are bridged from the fabric screening board ("fabric universe bridge, addendum 210").
3. `data/prospecting/instrument_universe_discovered.yaml` (machine-written by `adaptive_apex/prospecting/catalogue_discovery.py`, 521 rows: commodities 4, equities_singles 466, forex 51). Equities come from certified-index holdings snapshots (SPUS and SPWO) and are routed to exchange suffixes (`EXCHANGE_ROUTES`: LON, ETR, EPA, AMS, SWX, TYO, KRX, TSX, ASX, CPH, HKG, SGX and others); forex is bounded to pairs whose both currencies already appear in the ruled hand pairs.
4. `config/system.yaml` `traded_universe`: **two members, BTC-USD and XRP-USD** (expanded 2026-08-20, ratified by Hussain; XRP derived as lowest correlation to BTC, 0.466, of section 8's ten Group A). The file says it is a second place instruments are named (register row G40 CP-UNIVERSE-TWO-SOURCES; its revisit trigger "has now fired").

**Merged hunted universe (MEASURED 2026-10-22, union of 1 to 3 with hand file senior):** **1,276 unique symbols**, matching register row Z3 ("1,276 hunted and 2 traded"). By suffix class: crypto (.CC) 556, forex and spot metals (.FOREX) 157, equity/ETF 563. These equal the allocator's `queued_cells` per class on the newest plan row (crypto 556, equity 563, forex 157). The prospecting fabric keeps a separate graph snapshot `data/prospecting/universe_u-2026-10-22.json` with 1,205 nodes (crypto 556 all Kraken; equity 549, forex 79, commodity 21, all IBKR; market field: global 656, US 406, HK 26, JP 25, CA 25, CH 12, KR 11, AU 10, UK 9, EU 9, others small). It is a different layer from the creation loop's list; the numbers differ (1,205 versus 1,276) and I did not reconcile them.

**How instruments enter.** Ruled sequence (ledger): addendum 132 (universe contract, 2026-08-28); 134 (all fifty crypto ratified 2026-08-30); 135 (fifty equities screened by business activity plus certified-index membership, ratios not computed in house because the fundamentals feed returned 403); 136 and 137 (commodity form and spot forex class rule, bay al-sarf: swap-free, no leverage, no rollover); **229 (delegated admissions, 2026-09-09: the operator's per-instrument review is not required; "the SCREENS still decide, fail-closed")**; 231 (catalogue discovery); 236 (international equities, operator: "get international equities as well"). Hunt directive 2026-09-01 "hunt all timeframes for all approved contracts" and 2026-09-19 "flip it so it can read these assets for intraday as well" (`config/hunt_config.yaml` comments).

### 3.2 Sharia screening state (screened, never "compliant")

Estate claim posture: `config/system.yaml` `claim: NONE`, `external_capital: false`. Modules: `adaptive_apex/compliance/` (`crypto_screening.py` section 8 structural screen; `equity_screen.py`, `ratio_screen.py`, `instrument_screening.py`, `screening_store.py`, `g1_cert.py`).

- Crypto: `GROUP_A_SPOT_ROUTE` = BTC, ETH, XRP, SOL, ADA, LINK, AVAX, DOT, ATOM, XLM; `GROUP_B_RESEARCH_ONLY` = ICP, SUI, RENDER, DOGE (research only). Group A membership confers S4 (house determination, time-limited), not S3, unless the national ruling and venue route are stored. A "ratified extension" of 2026-08-30 covers the other hand-file crypto names.
- Screening verdict store `data/prospecting/screen_buckets.json` (MEASURED 2026-10-22): 1,279 verdicts: approved 1,252 (ibkr 700, kraken 552), rejected_permanent 16 (all ibkr), pending_screen 11 (ibkr 7, kraken 4). Basis strings: 466 "catalogue discovery (addendum 231): PASS-business+index"; **284 "screening board: UNREVIEWED - OPERATOR RULING 2026-09-08: admitted pending review - NO FUNCTION SCREEN HAS RUN on this token"** (crypto); 153 hand-ruled (addenda 136-137); smaller groups for L1, GAMING_INFRA, STABLE NEEDS_LOOKTHROUGH, DEX_SPOT NEEDS_LOOKTHROUGH, DJIM member.
- Whether a crypto outside Group A and the 2026-08-30 ratified list is Sharia-acceptable is therefore not established by a function screen for those 284 names; they are admitted under a dated operator ruling pending review. Any narrowing or widening must keep this honest (screened, not compliant).
- Open governance row X01 GOV-Q6: ETH screening "the owner is the Sharia authority, neither Hussain's nor engineering's to decide" (register, tier 3).
- Instrument forms excluded by class: futures (AAOIFI SS-20 quoted in addendum 703; also `PROHIBITED_INSTRUMENT_TYPES`; owners disagree, CL-221), interest-bearing fixed income (FAIL-riba, IEF replaced by sukuk SPSK), rollover carry (USDZAR riba note applies to every forex pair: spot price strategies only). Out of mandate themes: carry (rates are riba; basis needs futures), size, and nine accounting themes (CL-247, Hussain's).

### 3.3 Asset classes reachable by the account (permission and venue)

- Crypto trade route: Kraken spot (`trade_via: "X-USD @ kraken"`); a few names are "NOT LISTED on kraken USD spot - research until a venue route exists" (THETA, EOS, IOTA, CKB). Four hand-file crypto names carry a `data_warning` that vendor inception predates the chain (TON, APT, ARB, and one more; MEASURED by reading the hand file).
- Equities, ETFs, forex, metals: Interactive Brokers (IBKR). Account facts the record states (addendum 838, read-only account read by session prod-7a): **a CASH account in GBP, autoFx field off, manual FX conversion allowed, no margin, no foreign balance**; so a non-GBP buy needs an explicit FX order first, charged max(USD 2.00, 0.20 bps), then about one business day to settle (the settlement lag "rests on one IBKR staff reply", addendum 838 LEFTOVERS). Addendum 844: Hussain reports from IBKR that AutoFX is already on for his cash account, which contradicts the account's own autoFx field; ruling 3 is moot as a choice and "which route the account takes is settled by a real fill".
- Capital: `config/capital_framework.yaml` and the T2 limits (`data/tester/t2_status.json` `framework.venues.ibkr.limits`) carry `capital_gbp: 10000.0` "per venue GBP 10,000, his words". **The user's figure of about GBP 4,988 was not found** (grep of the ledger for "4,988"/"4988": no hit). UNVERIFIED which is the live balance.
- Short selling: not available (long-only is an identity anchor: goal-contract `register_notes` "identity anchors (Sharia, long-only, no leverage) are never cost-reviewable").
- IBKR order interface: what-if preview only (`scripts/ibkr_cost_preview.py`, per CLAUDE.md); no US realtime quote entitlement (quotes delayed: memory note, and addendum on F81: "this account has no US realtime entitlement"); some symbols, notably London ETFs, cannot be sized by the preview (register G38) and some hunted names (KRX, HK) have no registered cost schedule.
- Asset-class assignment for paper: `adaptive_apex/testing/asset_access.py` resolves class from the schedule first, the suffix second; commodity is BLOCKED("cost schedule absent") in its own docstring (that docstring predates the XAUUSD registration of 2026-10-16; I did not re-check the code path).

### 3.4 Data depth and vintage per asset class and interval

MEASURED 2026-10-22 from `data/cache/*.csv` first and last rows (read-only; per file span = last date minus first date; depth in years; 2026-10-22 newest bar):

| Class | Interval | Files | Median span (yrs) | p10 | p90 | Newest last bar |
|---|---|---|---|---|---|---|
| equity/ETF | 15m | 793 | 6.02 | 1.85 | 6.02 | 2026-10-22 |
| equity/ETF | 1h | 796 | 6.02 | 1.85 | 6.02 | 2026-10-22 |
| equity/ETF | daily | 1,180 | 17.99 | 3.20 | 36.80 | 2026-10-22 |
| fx + metals | 15m / 1h | 153 / 152 | 6.03 | 6.03 | 6.03 | 2026-10-22 |
| fx + metals | daily | 157 | 36.80 | 24.46 | 36.80 | 2026-10-22 |
| crypto | 15m / 1h | 269 / 269 | 4.39 | 1.03 | 7.25 | 2026-10-22 (max span 9.18) |
| crypto | daily | 354 | 5.43 | 1.47 | 9.27 | 2026-10-22 (max span 16.28) |

(4h and 8h are resampled from the cached 1h, per `config/hunt_config.yaml`.) `_ohlcv` companion files (equities 132, fx 4, crypto 53) are a one-off fetch that nothing refreshes; the median last bar for equity ones is 2026-09-01 (fault CL-259; `adaptive_apex/series/adjusted_source.py` now picks the newest adjusted source, CL-279 moved the money-path readers onto it per CLAUDE.md).

Vendor facts the record states: EODHD intraday is split-UNADJUSTED; `.US` daily is adjusted; 5m/1h begin about 2020-10 (about 6 years); crypto depth varies by listing date; FX 1m is a different feed (memory notes, ASSERTED); London ETFs return 404 for intraday; spot metals (XAU/XAG/XPT/XPD) served no hourly bars (`hunt_config.yaml` comments, 2026-09-19, MEASURED then). Pre-1990 daily exists for old tickers. Split records for 826 symbols were cached 2026-10-13 (addendum 695); a **pre-sample block** route fetches history before the loop's series into its own store (`adaptive_apex/series/presample.py`, `tools/data_acts.py`), with seam checks (INTACT / REBASED / RESPANNED) added 2026-10-16 (addendum 770). Data fingerprints per series and a vintage ledger exist from 2026-10-16 (`adaptive_apex/series/fingerprint.py`, addendum 761). Measured then: 2.84% of real (pair, family) cells flip the direction screen between two fetches six weeks apart (restatement risk).

Nightly "DATA HAVE vs NEED" line (`data/health/full_assurance_report.txt`, 2026-10-22): of 4,991 (instrument, interval) rows: SATISFIED 3,783; SHORT 240; INTERVAL_UNREADABLE 960; HAVE_UNREADABLE 8; 2,432 rows measured against an interval-blind requirement ("504 bars is two years daily and five days at 15m").

### 3.5 Which instruments the creation loop actually reaches, and where it stops

The visit ledger `data/loop_state/bg_progress.jsonl` has 372,895 rows, but only 94,872 are in the current format (they carry `t`, `run_id`, `seq`; from 2026-10-13 to 2026-10-22, 55 run ids); the rest are legacy seeded rows. Restricting to the current format (MEASURED, instrument-by-interval gate rows plus family-cell rows). A row is a VISIT, not a unique cell, and cells inside the 21-bar re-ask floor are not revisited, so this is not a coverage table:

| Outcome category (current-format rows, 2026-10-13..22) | Rows | Crypto | Forex+metals | Equity/ETF |
|---|---|---|---|---|
| gate: history floor | 51,444 | 4,509 | 523 | 46,412 |
| no data (vendor error, malformed, misuse) | 29,298 | 28,496 | 0 | 802 |
| gate: data defect (stale, splice seam, identity, frozen, quantised) | 7,501 | 6,454 | 734 | 313 |
| vendor-blocked (intraday refused or none served) | 4,733 | 0 | 875 | 3,858 |
| gate: screening FAIL | 690 | 0 | 0 | 690 |
| toll gate (cost) | 643 | 0 | 0 | 643 |
| pilot (killed or refused) | 142 | 0 | 0 | 142 |
| infeasible window ex ante | 139 | 0 | 0 | 139 |
| holdout discipline | 137 | 0 | 0 | 137 |
| screen | 110 | 0 | 0 | 110 |
| judged | 35 | 0 | 0 | 35 |
| distinct instruments visited | 2,095 | 441 | 33 | 1,621 |

(Distinct-instrument count sums per-class sets, includes some symbols in several forms, and the class split is by suffix. Treat 2,095 as an upper bound; the universe has 1,276 members.) Over the whole older file the largest categories were the same: history floor 29.6%, no data 27.7%, toll gate 22.7% (84,637 rows, mostly older sweeps), stale 5.5%, infeasible window 4.2%, vendor-blocked 4.1%, judged 1.6%.

**Reading, as measured:** in this window no crypto row got past the data layers; every row that reached a family cell was an equity/ETF (and forex cells appear in earlier windows; see 5.2). The current sweep budget is 83 family cells (`budget_per_sweep` on the newest plan row, "mean family cells per data day over 13 dated day(s) in 2026-10-08..2026-10-22 on bg_progress (measured throughput)").

**Parked cells** (`data/loop_state/bg_data_gap_state.json`, as_of 2026-10-22; the newest per-cell state in `bg_parked.jsonl` reads 17,283 cells, close to the state file's 17,159 = 508 + 341 + 16,310):

| Kind (open item) | Cells | Instruments | What is missing |
|---|---|---|---|
| MORE_HISTORY (CL-212) | 16,310 | 964 | calendar history (checks: variant_cap 8,024; depth_park 6,021; history_floor 2,265); median shortfall 507 bars = 2.214 years; judged SHORT 782; "tier 1" near-misses 9, every one DAILY |
| AUX_FEED (CL-214) | 508 | 452 | a current non-price series (hash rate, NYSE TRIN, VIX, a leader's price, own volume); no producer was running when parked |
| CLEAN_SERIES (CL-213) | 341 | 178 | stale age (228), splice seam (79), identity (17), frozen feed (15), quantised (2) |

Latest-state parked cells by class and kind (MEASURED from `bg_parked.jsonl` latest row per cell): crypto MORE_HISTORY 7,235, CLEAN_SERIES 299, AUX_FEED 48; equity/ETF MORE_HISTORY 3,002, AUX_FEED 460, CLEAN_SERIES 18; forex+metals MORE_HISTORY 6,181, CLEAN_SERIES 40. By interval: MORE_HISTORY is 15m 4,128, 1h 4,243, 4h 4,181, 8h 2,204, 1d 1,662. The 9 tier-1 near-misses (own near-miss, never FAIL-screened): FUJIY.US rsi_reversion 1d (needs 1.14x its holdout span), COHR.US stoch_rsi 1d (1.25x), CHFSGD.FOREX stretch_reversion 1d (1.40x), SKFRY.US stoch_rsi 1d (1.67x), FUJIY.US stoch_rsi 1d (1.79x), TRI.TO rsi_reversion and stretch_reversion 1d (2.30x, 2.31x), CTAS.US stoch_rsi 1d (2.39x), EQIX.US stoch_rsi 1d (2.51x).

---

## 4. The strategy side

### 4.1 Vocabulary (counts verified in code and config)

- **Families admitted** (`config/family_admissions.yaml`): **22** (MEASURED by parsing): 6 from the first daemon commit 2026-08-30 (ts_momentum, stretch_reversion, seasonality, rsi_reversion, breakout, ma_cross); 10 from the 2026-09-01 widening ("widen families, not lower bars", ma_crossover, stoch_rsi, bollinger_squeeze, macd, hull_ma, log_corridor, vcp, divergence, dead_cat, martingale_dca); 6 admitted 2026-10-12 by later rulings (aux_trend, lead_lag, aux_extreme, volume_spike by CL-11; vrp_timing, low_vol_rank by CL-23). Admission rule since 2026-10-03 (addendum 533 R2, CL-35): a family enters only if it passed CL-76's screen on at least one cell AND raises the book's effective rank by at least 0.5, or by a later dated ruling by name. The R2 screen conjunct as worded admits a null family with probability 0.644 to 0.957 at 60 cells (addendum 703, SIMULATED; Hussain's ruling CL-246 pending).
- **Open to the hunt right now:** 21 of 22. `config/theme_variants.yaml` `first_pass`: momentum 8 (ts_momentum, breakout, ma_cross, ma_crossover, macd, hull_ma, bollinger_squeeze, vcp), short_term_reversal 6 (stretch_reversion, rsi_reversion, stoch_rsi, log_corridor, divergence, dead_cat), seasonality 1, low_risk 1 (low_vol_rank), liquidity 1 (volume_spike), regime_fragility 2 (vrp_timing, aux_extreme); plus two admissions beyond the cap (aux_trend, lead_lag; momentum). **Shut/parked:** martingale_dca PARKED 2026-10-19 (R-F67-1, Hussain "yes for both", addendum 797): untestable under E13, its 63 past judged rows kept as verdicts on a different rule. Not hunted at all: xs_momentum and vol_target (themed, never spawned).
- **Themes** (`shape_family_map.THEMES`, ratified 2026-10-03 addendum 533 R1): momentum, short_term_reversal, seasonality, low_risk, skewness, liquidity, regime_fragility. Per `theme_coverage` at addendum 703: five LIVE, liquidity LIVE_PARKED (volume_spike, CL-214), skewness REACHABLE_NO_FAMILY, carry blocked, nine accounting/size themes OUT_OF_MANDATE (a vocabulary act owed, CL-247).
- **Shapes:** 11 (`SHAPE_BIAS` keys in `adaptive_apex/research/shape_family_map.py`): breakout, ma_cross, trend, stretch, oscillator_extreme, cross_sectional, threshold, inverse_volatility, calendar, ratio, dated_event. `FAMILY_SHAPE` (version 2) maps every family to a shape; six of the version-2 mappings (aux_trend, lead_lag, aux_extreme, volume_spike, vrp_timing, low_vol_rank) are PROVISIONAL (R-F04-2).
- **Variants per theme per instrument:** the closed set is `config/theme_variants.yaml`. The cap was **2** (addendum 533 R3, ratified 2026-10-03, SIMULATED: family-wise power peaks at k=2 at 63% and falls to 28% at k=12 while the undeflated pass rate climbs to 88% on nothing) and was **raised to 8 on 2026-10-15** (CL-254, addendum 723, Hussain "cl 254 8", on the bar that the family false pass stays under 0.05; measured 0.025 / 0.030 at 8 against 0.015 at 2; power 0.39 / 0.40 against 0.11, addendum 720). The pre-registered "no measurable rise" rule read 3 and was not the bar used.
- **Creation routes** (`adaptive_apex/research/creation_route.py`, `route-v1`): OPEN: sweep (the standing loop's fixed sweep), uu_lead, hold_premium, bucket_verdict, cross-sectional (conditional), harness. SHUT: regime-conditioned, re-entry ("stay shut until forward evidence exists", addendum 533 R4). UNRULED: pooled-fit (CL-45), ensemble (CL-51; the F12 station is built but its route status is not ruled), risk-reward-variant.
- **Cell structure:** a cell is (instrument, family, interval, parameter point); keys read like `XAUUSD.FOREX@8h@eodhd` for the data-gate stage and `BTC-USD.CC|faber_sma|@8h|2026-09-01 11:00` for family cells (legacy format). Intervals hunted for every class: 1d, 8h, 4h, 1h, 15m (`config/hunt_config.yaml`). Each cell passes: data gate, history floor (504 trading days' span carried to each interval: 12,096 bars at 1h), toll gate (measured capture per trip at least 1.0x the registry round-trip cost), pilot, screen, then the judge (G1 doors, KC1 to KC4, holdout). Family-specific scoping of non-price families: `adaptive_apex/research/family_scope.py` (all at 1d only; aux_trend Bitcoin only; lead_lag a crypto follower; aux_extreme US equities; volume_spike own volume; vrp_timing SPUS/HLAL/ISUS; low_vol_rank single-company PASS equities with at least 10 peers).

### 4.2 How a strategy is spawned and judged (as built)

`adaptive_apex/research/spawn.py` (route a required keyword with no default) -> pilot (`pilot_test.py`) -> screen (`edge_screen.py`, `screen_core.py`) -> `scripts/loop_background.py judge_survivor` -> G1 doors (sample_sufficiency = MinTRL, parameter_plateau, regime_lag, drawdown_envelope, cost_speed_limit, KC1 risk gate, KC2 return floor, KC3 fragility) -> KC4 (Hansen SPA over the pool: `adaptive_apex/research/hansen_spa.py`) -> G2/G3 -> registry. The holdout is "a contiguous most-recent holdout of at least 25% of the span" (ARCH-06 section 46.9; `adaptive_apex/research/holdout.py`), reserved first; a thin holdout is reported, not resized. Holdout re-reads are limited by `holdout_discipline.py` (CL-140: before the fix a cell's holdout was re-read up to 20 times unchecked; register L32 still tier 1). A pass is admitted to the tester via `data/tester/registry.jsonl`. Since 2026-10-20 the judged object is the **station** (an averaged ensemble position, addendum 843); a station pass WAITS ON AVERAGED TRADING at forward intake because the forward stage trades a single grid point as a 0/1 signal (CL-348; pre-registration `research/R-F102-forward-averaged-trading.md` committed 9141f0d, nothing built).

### 4.3 The hunt allocator (the estate's existing automatic narrowing)

`adaptive_apex/research/hunt_allocation.py` (R-A, addendum 289) budgets cells across arms (class x interval) using a sliding-window UCB attention index; yield is "passes per cell" (finds = FINAL PASS rows; looks = all rows for the arm). Its docstring records the situation before it existed: about 88% of every sweep was spent on crypto intraday arms that had never produced a pass (94,580 family-cell rows, 12 passes, all on the two daily arms). Rules: 10% shadow slice always spent outside the current focus so no arm is closed; MVT (marginal value theorem) leaving rule; focus arms are those above the pool average.

Newest plan row (`data/loop_state/bg_hunt_allocation.jsonl`, 2026-10-22, tick 264, phase 2026-Q4; MEASURED): budget 83 cells per sweep; pool yield per cell 6.2155e-05 (derived: about one final pass per 16,000 cells); **focus = equity@1d and forex@1d only**; class mix equity 0.377, forex 0.587, crypto 0.036. Selected arms:

| Arm | Looks | Finds | Yield per cell | Share of budget | Role |
|---|---|---|---|---|---|
| forex@1d | 5,085 | 7 | 0.001377 | 0.555 | focus |
| equity@1d | 13,145 | 16 | 0.001217 | 0.345 | focus |
| crypto@1d | 12,024 | 0 | 0 | 0.0036 | shadow |
| crypto@1d@eodhd | 18,045 | 0 | 0 | 0.0036 | shadow |
| crypto@15m / 1h / 4h / 8h | 35,809 / 35,498 / 21,537 / 18,870 | 0 each | 0 | 0.0036 each | shadow |
| equity@1h / 4h / 8h / 15m (plain arms) | 1,551 / 1,448 / 1,516 / 1,530 | 0 | 0 | 0.0036 | shadow |
| equity@1h@eodhd etc. | about 27,000 each | 0 | 0 | 0.0036 | shadow |
| forex intraday arms | 919 to 1,144 | 0 | 0 | 0.0036 | shadow |

Notes: arm names with and without a vendor suffix both appear (separate arms in the file; I did not establish whether they double count looks). Tier split R-CL-14: KK 0.50, KU 0.35, UU 0.15 reported only; the loop has no UU lane (CL-21, row L22 still tier 1). The queue holds 556 crypto, 563 equity, 157 forex cells for each interval arm that has `queued_cells`. P-R37 quota rows ("at least one spawn per untried family per phase") are charged to the KU+UU share; matrix_cells 49, queue 8.

---

## 5. The funnel and where it chokes

### 5.1 Counts by gate (current format, last sweeps)

Nightly creation funnel (`data/health/funnel_history.jsonl` newest row, day 2026-10-22; `adaptive_apex/health/creation_funnel.py`): state STARVING: **0 passes in 7 days over 27 judged**, last pass 2026-10-02 (18 days earlier); toll gate killed 0.93% of the last 3,000 cells; failing doors over the window: kc3_fragility 26, sample_sufficiency 25, kc1_risk_gate 24. Intake admitted 0; registry rows 15; parity rows 401; T1 n toward the 30 floor per strategy: [4, 4, 2, 2, 1, 1, 0]; T2 states HOLDING_AT_T1 10, REFUSED 5.

Judged rows over all time (MEASURED from `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl`, current-format rows with an `interval` field): 5,042 failures plus 17 passes (the passes file holds 23 rows; six are legacy duplicates of AMD and others).

| Class | Judged | Final passes | Note |
|---|---|---|---|
| crypto | 2,072 | 0 | 0 passes at any interval in these two files |
| equity/ETF | 2,118 (2,108 failures + 10 passes) | 10 | |
| forex+metals | 869 (862 + 7) | 7 | |

By interval: failures 1d 2,377; 4h 912; 1h 788; 8h 647; 15m 318; **all 17 passes are 1d**. By month the failures are overwhelmingly September (4,443) and October (529) 2026 (the loop's busy period); earlier months are legacy rows with a bar timestamp in `run_on`.

The 17 passes (instrument, family, date): AMD.US ma_cross 2026-09-01 (earlier AMD breakout/ma_cross duplicates 08-28/30/31 in the file are legacy), CHFSGD.FOREX stretch_reversion 09-09, CHFZAR.FOREX stretch_reversion 09-09 and 10-02, MXNZAR.FOREX stretch_reversion 09-09 and 10-01, MXNZAR.FOREX stoch_rsi 09-09 and 10-01, ABBN.SW ma_cross 09-01 and 09-30, 009150.KO breakout 09-18, AIQUY.US divergence 09-17, ATEYY.US macd 09-17, CHRW.US rsi_reversion 09-18, DPLM.LSE ma_crossover 09-18, MCK.US stoch_rsi 09-22, PSO.US stretch_reversion 09-24. By family: stretch_reversion 6, ma_cross 3, stoch_rsi 3, breakout/divergence/macd/rsi_reversion/ma_crossover 1 each (these counts include the duplicate dates above). Twelve distinct instruments. The two MXNZAR passes of 2026-09-09 were later voided as not evidence (CL-40, addendum 665, ruled by Hussain) and left the forward book, while repeats on 2026-10-01 exist in the file.

Judged failures by failing door (current-format failures; one row can fail several doors): sample_sufficiency FAILED 4,766; kc3_fragility FAILED 3,638 (+32 CANNOT_EVALUATE); cost_speed_limit FAILED 3,333; drawdown_envelope CANNOT_EVALUATE 2,885; kc1_risk_gate FAILED 2,599; kc2_return_floor FAILED 2,357; parameter_plateau FAILED 2,114. By family (failures): ma_crossover 858; ts_momentum 440; rsi_reversion 405; stretch_reversion 381; divergence 378; ma_cross 365; log_corridor 365; breakout 354; seasonality 302; stoch_rsi 299; bollinger_squeeze 254; macd 192; vcp 176; hull_ma 163; martingale_dca 63; dead_cat 44; lead_lag 2; volume_spike 1.

Fourteen failure rows have `judgement` PASSED and `final_pass` false: they cleared G1 and died at KC4 (Hansen SPA p-values 0.050 to 0.27, for example MU.US stoch_rsi p 0.0629, SBGSY.US stretch_reversion p 0.0501, SGDCAD.FOREX p 0.2686, JUP-USD p 0.124). Passes carry SPA p between 0.0000 and 0.0474 and `effective_trials` of 2 to 5 (the deflation count).

### 5.2 Where candidates die (stated shares, with their date and basis)

- Pool-level: addendum 614 (2026-10-07, MEASURED on `bg_failures.jsonl`, 5,402 rows, 2,267 with a MinTRL door record): the sample-sufficiency door FAILED 94.1%; of failing rows **NEVER 893 (39.4%)** (holdout Sharpe at or below zero: no amount of data at any frequency passes), **SHORT 1,206 (53.2%)**, SUFFICIENT 168; of SHORT rows 496 need more than 10x their holdout's calendar span and only 239 are within 2x. The median calendar multiple a SHORT cell needs: 1d 4.49x, 1h 5.15x, 4h 7.73x, 8h 5.41x, 15m 3.26x. Conclusion the addendum draws: MinTRL is a CALENDAR requirement; more bars of the same span never reach it (the door passes 42% / 40% / 39% at 1d / 1h / 15m over one span). Routes named: more calendar or low-correlation breadth, not finer bars. `adaptive_apex/research/sufficiency_attribution.py` reads each row NEVER / SHORT / SUFFICIENT.
- Per the allocator docstring (2026-09-18): about 88% of sweep effort once went to crypto intraday arms with 0 passes (94,580 rows, 12 passes, all on two daily arms). Addendum 378 (cited in `scripts/loop_background.py` comments): 23,058 intraday cells, 98.1% dying on DATA and zero ever reaching a gate, while liquid majors had not been tried.
- Cost: the toll gate (capture per trip vs registry round trip) killed 0.93% of the last 3,000 cells on 2026-10-20 (nightly funnel statement); over the older progress file it accounts for 22.7% of rows, mostly earlier sweeps. The judged `cost_speed_limit` door fails on 3,333 of 5,042 failures.
- Nightly adaptive-proposal line (2026-10-21): "failing door kc3_fragility on 23 of 23 judged: a judge-door criterion is section 46.3's repair route with its own evidence and ruling - never an adaptive proposal (R3)".
- Regime threshold proposals (F59, addendum 667): the bound binds on 6 of 10 instruments, and those 6 are DECLINED with the contradiction written. Scored proposals: 4 raised, none scored (measure 7).

### 5.3 Is there a measured relation between scope size and pass rate?

Partial, and I found no study that varies scope as the independent variable.
- Across arms the allocator measures yield per cell (table in 4.3): forex@1d 0.00138 and equity@1d 0.00122 against 0 for all crypto and all intraday arms; the pooled yield is 6.2e-05. That is MEASURED over the arm's recorded looks (not a controlled comparison; arms differ in data depth, cost class and screening).
- Theme/variant breadth: addendum 533 (SIMULATED on a book built to CL-18's breadth): a NEW theme raises effective rank by 0.76 and a VARIANT by 0.02 against sampling noise 0.10; with the trial count deflated, family-wise power peaks at k=2 variants (63%) and falls to 28% at k=12 while the undeflated pass rate rises to 88% on nothing. Addendum 720/723 re-measured at cap 8 (false pass 0.025/0.030; power 0.39/0.40).
- Addendum 530 (2026-10-03): a book-level live-edge monitor has no power at the book's correlation: at rho 0.3 a weak book was flagged 4 to 9% of the time in two years (43% if independent); "breadth, CL-18 and CL-35, is the binding constraint on EVIDENCE as well as on return".
- F04 break test: universe-wide admission of non-price families cut the existing families' discoveries 0.358 -> 0.304; the scoped form 0.343 (`artifacts/f04_rulings_2026-10-09/`, quoted in `family_scope.py`). This is a measured cost of un-scoped breadth in a planted setting.
- Addendum 481 (2026-10-02, SIMULATED on an 80-instrument universe with planted unknown edges): hypothesis-first hunting 55% recall, naive data mining 9% with 23 false instruments, data mining under the reality check 1%.
- UNVERIFIED: whether any record varies the NUMBER of instruments or families and reports a pass rate. I did not find one; the STRATEGY_HISTORY §43 (2026-08-26) is the nearest, and it is about duplicate specifications (75 specifications = 33 tests = 24 distinct tests, zero survivors).

---

## 6. Multiple-testing price of breadth, and sample sufficiency

- **Trial counting.** The KC4 trial pool `data/trials/kc4_pool.jsonl` (105 MB, 172,247 event rows; MEASURED): REGISTERED 86,078, RESOLVED 86,031, REGISTERED_RETROSPECTIVELY 138. Registered by type: episode 30,906; sweep variant 30,600; pilot adjustment 18,712; held-out batch 5,980; estimator config 18. By registration month: 2026-08 10,888; 2026-09 64,897; 2026-10 (to 22nd) 9,494; the rest are earlier rows. Fields: event, trial_id, date, trial_type, strategy_id, family, instrument_bar_size, regime_label, cluster_id, held_out_batch_id, result_summary, basis, retrospective. The pool is the denominator of KC4's Hansen SPA test (`adaptive_apex/research/hansen_spa.py`, `spa_decompose` says which model won and how far short the bar was) and of the deflated Sharpe (`adaptive_apex/research/deflated_sharpe.py`, whose `minimum_detectable_sharpe` is MinTRL's exact inverse).
- **Effective number of bets (breadth).** `adaptive_apex/research/family_collinearity.py` reports the participation ratio and Meucci's ENB, which differ by about three bets on real spectra. MEASURED 2026-10-13 on CL-18's five reference series at 3,300 bars, gross (`artifacts/breadth/breadth_2026-10-13.json`): effective rank AMD 3.72, BTC 3.69, EURUSD 4.06, SPY 3.60, XAUUSD 3.83 (sd 0.06 to 0.10); on cluster representatives 2.72, 2.84, 3.58, 3.35, 2.82. The 16 pre-F04 families' effective rank was 6.9 to 7.7; the capped hunted price book 3.6 to 4.1 (addendum 703). The same module counted a constant stream as a perfectly independent bet (`_pearson` returned 0.0 for zero variance), inflating the rank (`dead_cat` flat on EURUSD, SPY, XAUUSD added about 0.8); fixed in F13 (constant streams excluded and named). Discounting correlated looks: use the tail-exact Slepian block count, not the participation ratio, which is anti-conservative at the tail (addendum 720; memory note).
- **Noise ceiling.** Addendum 640 (2026-10-08, MEASURED): CL-18's breadth figure reproduces to 0.01 and "sits 2,355 to 4,140 sd below a measured noise ceiling"; the five fitting arms (pooled, ensemble and others) "reproduce and invert at registered costs". Per CLAUDE.md: a breadth figure means nothing without the noise ceiling at the same (N, T); "assuming it is N is worth 6.6 spurious bets at T=24 and is invisible at T=3,300"; the unselected holdout pass rate is 19.4% at 750 bars and 38% at 100.
- **Admission measurement** `adaptive_apex/research/breadth_admission.py` and `tools/breadth.py` (`coverage`, `check`, `admit`, `record`): R5 yearly never-fall record on representatives; the R3 cap lowers R5's statistic by about 3.3 on every reference series (addendum 703); the cap reads FALL even on representatives on all five series (delta -1.01 to -2.25), losing bollinger_squeeze and vcp everywhere (exposure 3 to 18%). Raised for Hussain: CL-246 (R2's screen conjunct), CL-247 (accounting themes), CL-221 (futures owner).
- **Sample sufficiency / MinTRL** is the dominant door (section 5). 2026-08-28 (addendum 128): on EFA, GSG, IEF, VNQ, 0 of 11 pilot survivors passed; "sample_sufficiency - ALL ELEVEN. MinTRL at 95% exceeds the ~920-bar holdout at every candidate's net holdout Sharpe". Years-to-evidence at n=1 (M0, register Z3; ASSERTED, premise now stale): 67.7 / 30.1 / 10.8 / 4.2 years for Sharpe 0.2 / 0.3 / 0.5 / 0.8. ARCH-06 section 43 G6-1 states 10.8 years of operation are needed for retention alone to evidence a true Sharpe of 0.5; G6-2 states window lengths of 4.2 years at low exposure to 30.1 at high under impact. These are architecture statements (ASSERTED here, derived in the architecture).
- **Holdout window sizes.** Section 46.9: at least 25% most-recent; for daily data with 504-bar minimum the holdout is about 126 bars minimum on the shortest series, and the typical rows in the milestone record use a ~920-bar holdout (addendum 128, 2026-08). `holdout_reservations.jsonl` records reservations. The reader should check `adaptive_apex/research/holdout.py` and `holdout_discipline.py` for the current partition rule rather than rely on these older numbers (UNVERIFIED for 2026-10).
- **Cell predictions** (nightly 2026-10-22): registered 20,890, resolved 20,832; skill vs pool: stage +0.376 (n=20,638), kc4 +0.193 (n=2,533), g1 -0.015 (n=2,533). The G1-stage predictor has no skill over the pool.

---

## 7. Cost and execution side of scope

### 7.1 Registry (MEASURED by building the default registry read-only, 2026-10-22)

`adaptive_apex/execution/cost_registry.py` `build_default_registry()` holds **24 schedules**, of which **13 are currently effective** (no end date). Every schedule has an instrument, venue, version, effective range and recorded date; resolution is bitemporal; an unregistered (instrument, venue, account_class) raises `CostScheduleAbsent` (no default, no nearest match, no silent zero). Currently effective (components as stored; the round trip adds both legs; flat minimums are USD):

| Instrument | Venue | Class | Version | Commission | Minimum | Spread (bps) | Other |
|---|---|---|---|---|---|---|---|
| BTC-USD | kraken | crypto | 2 (2026-07-31) | 80 bps taker | none | 0.0 stored (spread std 0.0782) | n=1 at USD 13.48 notional plus Kraken's published tier; spread/slippage not separately measured |
| XRP-USD | kraken | crypto | 1 (2026-09-26) | 80 bps taker | none | 0.0 | tier published; not verified on a fill of this pair |
| ISUS | ibkr | equity (LSE ETF) | 3 (2026-10-05) | 5.285 bps | USD 1.00 min | 20.0 | interim, unmeasured spread |
| CHFSGD.FOREX | ibkr | fx | 3 (2026-10-19) | 0.4 bps | USD 4.00 | 0.5522 | CORRECTION restated over v2 range |
| CHFZAR.FOREX | ibkr | fx | 3 | 0.2 bps | USD 2.00 | 1.309 | quote-measured |
| MXNZAR.FOREX | ibkr | fx | 3 | 0.2 bps | USD 2.00 | 6.00 | Roll on 15-minute closes |
| EURUSD.FOREX | ibkr | fx | 1 (2026-10-16) | 0.2 bps | USD 2.00 | 1.4 | Roll-15m point |
| XAUUSD.FOREX | ibkr | commodity | 1 (2026-10-16) | 1.5 bps | USD 2.00 | 6.48 | one-sided 99% upper bound, not a point |
| AMD.US | ibkr | equity | 2 (2026-10-16) | USD 0.0035 per share | USD 0.35 | 9.14 | tick floor USD 0.01; SELL regulatory 0.206 bps |
| CHRW.US | ibkr | equity | 2 | USD 0.0035 per share | USD 0.35 | 16.11 | tick floor USD 0.01 |
| AIQUY.US | ibkr | equity | 1 (2026-09-22) | per share | USD 0.35 | 14.91 | |
| ATEYY.US | ibkr | equity | 1 | per share | USD 0.35 | 56.0 | |
| SPY.US | ibkr | equity | 1 (2026-10-16) | per share | USD 0.35 | 7.11 | one-sided 99% upper bound |

`fx_conversion_bps` is 0.0 on every one of these 13 schedules (MEASURED). The CL-330 rulings (addenda 838, 839) decided that the currency conversion is to be charged in creation and the registry together, sized to the order, for non-GBP listings, and that proceeds are held in the foreign currency; the latest addendum read (845) does not record the build as done. So as of this reading conversion cost is NOT in any registered schedule (the ledger says this in a LEFTOVER: "the conversion's own FX spread is not charged"). The simulation in addendum 838 (SIMULATED, 4,000 worlds a strategy): median round trip by explicit conversion both ways is about 5.7 to 8.5 bps for US names, 3.0 bps for fx crosses at GBP 10,000, and 29.8 bps for everything at GBP 1,000.

Key facts: the BTC-USD schedule is "a floor, not an all-in central estimate" (stated gap in the registry). `config/system.yaml`'s `round_trip_cost_bps` is 160.0 (undated scalar; CLAUDE.md). The Kraken fee schedule is tiered by account volume; X17 CP-KRAKEN-TIER (the AoP-conditional tier) is Hussain's (tier 3). Nightly COST DRIFT (2026-10-22): ibkr ABSENT 1 (SGLN.LSE), DRIFT 1 (EURUSD spread measured 0.089 versus registered 1.4), EQUAL 6, UNMEASURED 9; kraken EQUAL 3.

### 7.2 What can and cannot be priced

- Priced by the registry: the 13 above. All other hunted instruments are priced in creation by `adaptive_apex/research/cell_cost.py` through (1) the registry via T2's own oracle, (2) a venue-measured block, (3) a declared interim keyed on asset class (crypto 2 x 80 bps; equity 2 x 5.51 bps (ISUS v2's rate); fx interim from the registry's fx builder), with derived interims for unregistered US equities (`derive_us_equity`: commission and fees plus one tick, LIQUID/THIN split; CL-284 removed the LIQUID_TICK case) and non-US equities (`derive_non_us_equity`, twelve exchanges, grade secondary, IBKR pages returned 403, addendum 811).
- **Creation can price a cell that T2 cannot.** T2 refused 5 of 15 strategies "cost dial ABSENT: no cost schedule on any venue": 009150.KO (Korea), DPLM.LSE, MCK.US, PSO.US, ABBN.SW (`data/tester/t2_status.json` 2026-10-22). Those five were judged, passed and paper-traded before anyone asked for their schedule (cell_cost docstring, addendum of 2026-10-12). Cost registration for the 5 refused is named as "the faster route" in addendum 717's note.
- **Priceable span.** The earliest registered schedule begins 2026-05-31 (BTC v1); roughly 8.8 years of BTC history cannot be costed (register G39, CP-PRICEABLE-SPAN, tier 3, MEASURED at 2026-10-06). Backward extension is a HALT-class act (Hussain's).
- Spread measurement is bounded: Roll on 15-minute closes is UNIDENTIFIED for SPY and gold (upper bounds used); daily-bar estimators were refuted at gold's volatility on planted worlds (addendum on F12 registrations); noise floor about 20 bps on volatile names (CLAUDE.md, MEASURED). Delayed US quotes only; Kraken book walk measured but a visible lower bound. The US spread v2 point (F81) is the p90 of delayed regular-hours quotes of 2026-09-30, n=17 and n=5 (addendum on F81), one day; CL-286 is Hussain's.
- Minimum-notional effects: the fixed minimum is a flat fee, so cost in bps scales as 1/size. T2 sizing for ISUS: floor GBP 1,815 at 5.51 bps (CLAUDE.md); an `ibkr` strategy's range is "[cost floor, min(capital, 1% ADV)]", e.g. BH-ISUS-001 budget "cost floor GBP 487, ceiling GBP 1,000". The USD 2.00 fx minimum costs about 15 bps at GBP 1,000 and 1.5 bps at GBP 10,000 (addendum 838, SIMULATED). With GBP 10,000 per venue (config) or about 4,988 (UNVERIFIED user figure) and long-only, position count is bounded by capital over per-order cost floor.
- Crypto at 160 bps round trip means the toll gate asks a cell to capture more than 1.6% per trip on the development window; `bg_data_gap_state` and the funnel show the crypto cells never get that far (they die on data), so the cost effect on crypto is not directly observed in the current window. Cost sensitivity (nightly, 2026-10-20): crypto toll half-cost 69.14 bps, judged leg censored at 6 points; equity and fx not measured.

### 7.3 Account constraints summary

IBKR cash account in GBP, no margin, no short selling, no leverage (identity anchors); Kraken spot (long-only). Settlement lag for foreign-currency purchases about one business day (one staff reply); US equities settle T+1 (ASSERTED common knowledge; not read in the record: UNVERIFIED in the repo). Paper engine charges pessimistic fills (`order_route: paper-pessimistic-v1`).

---

## 8. Paper book, forward evidence, release lag

**Paper book.** `data/tester/registry.jsonl` holds 15 admitted strategies (MEASURED): S-BG-0238 breakout AMD.US; S-BG-0239 ma_cross AMD.US; BH-ISUS-001 buy_and_hold (a control); S-BG-7669 stretch_reversion CHFSGD.FOREX; S-BG-7685 stretch_reversion CHFZAR.FOREX; S-BG-7900 stretch_reversion MXNZAR.FOREX; S-BG-7903 stoch_rsi MXNZAR.FOREX; S-BG-8878 ma_cross ABBN.SW; S-BG-10385 breakout 009150.KO; S-BG-10696 divergence AIQUY.US; S-BG-10924 macd ATEYY.US; S-BG-11265 rsi_reversion CHRW.US; S-BG-12567 ma_crossover DPLM.LSE; S-BG-14325 stoch_rsi MCK.US; S-BG-15164 stretch_reversion PSO.US. All are daily bars. T2 status 2026-10-22: HOLDING_AT_T1 10, REFUSED 5 (cost dial ABSENT). Rates: every `exchange_rates` pool shows provisional 0.5 standing (T-R8) with paper n below the 30 floor (T-R3): breakout|ibkr n=2, buy_and_hold n=1, divergence n=0, ma_cross n=1, macd n=2, rsi_reversion n=1, stoch_rsi n=2, stretch_reversion n=6. T2 limits: capital GBP 10,000, loss limit L=30% (framework version 1, effective 2026-10-09), half-position at GBP 1,500, hard stop GBP 3,000, circuit breaker day GBP 436.45, kelly cap 0.2128, vol budget annual 0.1386, binding economic: "vol budget", gross <= 1. The ibkr fill capture has a HOLE from 1970-01-01 to 2026-10-13 (R-F72-3), so the book's drawdown reads UNMEASURED.

**Trades.** Addendum 364 (2026-09-23): "THE PAPER BOOK HAS PRODUCED SIX TRADES IN TWENTY-TWO DAYS ... at the measured rate 1.8 YEARS per strategy" with fill starvation "the binding constraint on the whole testing side". Partly struck by addendum 378 the same day: the rate over strategy-days is 14.3 trades per strategy per year, "the natural frequency of a daily-bar strategy, not a pathology", and the cause is "a mismatch between the floor and the BAR SIZE". Later figure: "19 paper trades since 2026-09-01; largest pooled sample 3 of 30" (addendum 717, about 2026-10-14). Today (MEASURED): `data/tester/telemetry.jsonl` holds 22 rows of shape `trade` dated 2026-09-01 to 2026-10-20 (2 each for nine strategies, 1 each for four; the unit of a "trade" row, fill or round trip, is not established here); milestone score: largest pooled paper n 4 of 30. The telemetry file holds three row shapes (period 13,537; bucket_fields 13,457; verdict 225; trade 22): count rows by shape, never by row (a 650x overcount nearly entered addendum 364).

**Evidence sizing** (`adaptive_apex/testing/evidence_sizing.py`, nightly 2026-10-22): "1 NO_EVIDENCE; 2 SIZED; 7 UNSIZED_BELOW_FLOOR; shrink 0.21..0.50 on t^2 0.3..1.0; every bet <= 0.124x full Kelly; PROVISIONAL (item 11 ruling open)". Register row Z01 (older) reads 5 NO_EVIDENCE, 5 UNSIZED; the nightly line is newer. The MIN_FORWARD_OBS floor is 30; the floor counts trades (a flat twin step is not evidence). `adaptive_apex/testing/forward_exposure.py` reduces the paper store to one point per bar per leg and classifies periods ACTIVE / QUIET / WAITING / STALE / BLOCKED / STUCK; only ACTIVE and QUIET are exposure. T1 cycle-level n toward the floor from the funnel record: [4, 4, 2, 2, 1, 1, 0].

**Release lag.** The standing loops run a frozen non-git release, not the working tree (CL-244, addenda 717 and 835). `data/governance/releases.json`: current = `r20261017-556c49d`, adopted 2026-10-19 by Hussain ("R-CL244-10 go now, 2026-10-18"); commit 556c49d is dated 2026-10-17 18:07 +0100; HEAD 9141f0d is dated 2026-10-22 11:18 and is **148 commits later** (MEASURED with `git rev-list`). Two newer releases were built on 2026-10-20 (`r20261020-0f2d6e1`, `r20261020-2cda514`) and not adopted; their gate records list failures (MC gates failing on `mc_adopt_under_cooldown`, `mc_barclose` and others for one; new test failures for the other). So any code change made after 2026-10-17 (the F10 cost fold, F12 station, F13/F81/F82 and others) is not running in the loops unless included in 556c49d; the station fold (addendum 843, 2026-10-20) is after that commit, so the live creation loop is judging on the old object (UNVERIFIED which of those folds are in 556c49d; read the release's `RELEASE.json`). A release restarts a strategy's evaluation window only where a replay shows its decisions changed (ruling in addendum 717).

---

## 9. What has already been tried on scope

Chronology from the record (dates are the addenda's):

- 2026-07/08, STRATEGY_HISTORY §13 to §18: single-strategy era (S023 Zweig breadth thrust on ISUS); v4 withdrawn; "wave 1 is not runnable at current scope" (§17). §35 S023 KILLED (fails KC1 to KC4); §40 S210 killed on significance; §41 S024, S162 killed. §43 (2026-08-26): weaponry built before testing; 75 specifications are 33 tests; 24 distinct tests; zero survivors; the closest SPA p was USO breakout at 0.0875.
- 2026-08-20: traded universe expanded from 1 to 2 (XRP-USD).
- 2026-08-28 (addendum 128): the open universe (EFA, GSG, IEF, VNQ) swept: 0 of 11 pilot survivors at the judge; "the bind narrowed to MinTRL"; route taken: source longer history (panel from 2006).
- 2026-08-28 to 30: universe contract (132); fifty crypto ratified (134); fifty equities screened (135); commodity/forex classes (136 to 137).
- 2026-09-01: "widen families, not lower bars" (16 families); all timeframes for all approved contracts.
- 2026-09-09: delegated admissions (229), catalogue discovery (231), international equities (236): the universe widens from 173 hand entries to 1,276.
- 2026-09-18: hunt allocator R-A wired (289) after the finding that about 88% of effort went to crypto intraday arms that had never passed.
- 2026-10-02/03 (481, 529, 530, 533): unknown-unknown finder battery (SIMULATED; "the unknown edges were reached only by the universe search"); edge thread reviewed; breadth rulings: themes (R1), admission bar (R2), two variants per theme (R3), route statuses (R4), yearly never-fall rank (R5).
- 2026-10-07 (614, 626): MinTRL as a calendar requirement; outlier policy; the regime loops put under the daemon manager.
- 2026-10-08/09 (640, 667): evidence-not-in-tree fold; D7 first adaptation class generator.
- 2026-10-12 (665): CL-11 and CL-23 admit six non-price families "tried only where mechanism applies"; MXNZAR passes voided; capital words recorded; rulings on gate authority.
- 2026-10-13 (695, 703): data acts (splits, pre-sample, refetch); F13 breadth measurement; coverage by theme.
- 2026-10-15 (720, 723): cap raised 2 -> 8 variants by Hussain ("cl 254 8").
- 2026-10-16 to 19: cost registrations (SPY, EURUSD, XAUUSD, US-equity v2 spread, fx crosses v3 as floors); non-US equity derivation (F82).
- 2026-10-19 (797): martingale_dca parked.
- 2026-10-20 (843): F12 ensemble station built; replayed on 110 real cells it passes 4 against 2 for the cited point, none flipping to fail (replay scope bounds the live loop's from above because it consults neither the holdout discipline nor the cross-rule pool).
- 2026-10-22 (9141f0d): F102 pre-registration (forward averaged trading) committed, nothing built.

**Narrowing precedents.** (1) The allocator's focus on equity@1d and forex@1d (an automatic, evidence-led, result-reversible narrowing: 10% shadow slice keeps every arm measured). (2) `martingale_dca` parked (a family narrowed by ruling). (3) The Group-B crypto research-only list and the research_only / research_proxies classes (instrument forms narrowed by Sharia screening). (4) `family_scope` (non-price families scoped by mechanism and data). (5) The earlier cap of 2 variants per theme (narrowed), raised to 8 on 2026-10-15 (widened). (6) MXNZAR voided passes. No record I found proposes narrowing the instrument universe itself on yield grounds; the movement has been widening (173 -> 1,276 instruments; 6 -> 22 families) with the allocator narrowing the effort.

---

## 10. Known bottlenecks as the record states them

Each line gives source and grade.

| # | Bottleneck | What the record says | Source | Grade |
|---|---|---|---|---|
| B1 | Paper-book throughput / fill starvation | 6 trades in 22 days (2026-09-23); 19 since 2026-09-01 (~10-14); largest pooled n 4 of 30 (2026-10-22); the natural frequency of daily-bar strategies; floor of 30 against a daily bar | addenda 364, 378, 717; `milestone_scores.jsonl` | MEASURED |
| B2 | Sample sufficiency (MinTRL is calendar) | 94.1% fail the door; 39.4% NEVER, 53.2% SHORT; more bars at the same span do not help | addendum 614 | MEASURED |
| B3 | Data: depth and defects | 16,310 cells parked for history (964 instruments); median shortfall 2.2 years; 7,501 data-defect rows in 9 days; intraday begins ~2020-10 | `bg_data_gap_state.json`; progress ledger | MEASURED |
| B4 | Data: vendor and feed gaps | EODHD intraday refusals (HK, TSE, LSE ETFs, spot metals); 508 cells waiting on non-price feeds with no producer (CL-214, now `aux_feeds.py` per CLAUDE.md addendum 800 pointer) | progress ledger; gap state | MEASURED |
| B5 | Cost: priceability | 5 of 15 strategies REFUSED at T2 for no schedule; only 13 instruments registered of 1,276 hunted | `t2_status.json`; registry | MEASURED |
| B6 | Cost: size-dependent flat fees and currency conversion | USD 2 fx minimum ~15 bps at GBP 1,000; conversion uncharged in registry; AutoFX status contested | addenda 838, 844 | SIMULATED (conversion), ASSERTED (AutoFX) |
| B7 | Cost: crypto at 80 bps/side | 160 bps round trip; BTC schedule is a floor; spread not measured | registry; `system.yaml` | ASSERTED / MEASURED (one fill) |
| B8 | Breadth / effective bets | effective rank 3.6 to 4.1 on the capped price book; cap lowers R5's statistic ~3.3; breadth capped as the lever for evidence (G6-2) | addenda 533, 640, 703; section 43 | MEASURED / SIMULATED |
| B9 | Multiple-testing price | 86k registered trials; 14 G1 passes died at KC4; passes carry effective_trials 2 to 5 | `kc4_pool.jsonl`; failures file | MEASURED |
| B10 | Door calibration | kc3_fragility fails 23 of 23 (last sweep); drawdown_envelope CANNOT_EVALUATE on 2,885; "regime_lag dead = CL-03; drawdown_envelope cannot fail = CL-02" | nightly line; register I50 | MEASURED / ASSERTED |
| B11 | Judge/forward mismatch | station pass cannot be traded forward (CL-348); forward stage trades one grid point | addendum 843; R-F102 | ASSERTED (read in code docstrings) |
| B12 | Release lag | loops on r20261017-556c49d, 148 commits behind HEAD; two newer releases failed their gates | `releases.json`; git | MEASURED |
| B13 | Governance rulings pending | CL-246, CL-247, CL-221, CL-286, CL-330 follow-ups, R-F12-1 to 3, R-F86-8, R-F98-1/2, R-CL244-2 to 8, FX single-series decision, CL-308, CL-351 on Hussain's queue (addendum 838 list) | addendum 838 RULINGS | ASSERTED |
| B14 | Health estate / measurement | nightly benchmark; 6 of 20 protocol-lens items FAILING (trial registry power, leak, structural change, dimensionality, costs); F17: 8 of 50 spec components with no implementing module; 545 of 667 parts named by no component | nightly report | MEASURED |
| B15 | Creation funnel | STARVING: 0 passes in 7 days; last pass 2026-10-02 | `funnel_history.jsonl` | MEASURED |
| B16 | Fill capture hole | ibkr book drawdown UNMEASURED; hole 1970-01-01 to 2026-10-13 | `t2_status.json` | MEASURED |

**The binding constraint the record names.** CLAUDE.md (line "the binding constraint is not cost at all - the paper book produced six trades in twenty-two days") quotes addendum 364 and the 2026-09-23 build-order pointer. The latest figures: 22 `trade` telemetry rows over 2026-09-01..2026-10-20 (50 days), pooled paper n of 4 against a floor of 30. The milestone plan side names CANDIDATE GENERATION as the binding constraint (ledger line 45281: "So M14's own plan names CANDIDATE GENERATION as the binding constraint"). Addendum 530 names breadth "the binding constraint on EVIDENCE as well as on return". These three named constraints are not the same thing and I did not reconcile their ordering.

---

## 11. Measuring instruments available, and their limits

Safe means read-only and non-mutating as far as I can tell from code and docstrings; many live files are appended by running loops and guarded by `*.lock` or `*.rwlock` sidecars. Read with plain `open(..., 'r')` and do not take the locks. Never run `git stash --all`, `git clean -x`, or any checkout/reset/restore that rewinds a tree (CL-167 standing rule; live stores are ignored by git and would be silently overwritten). Do not run `tools/done_index.py` (about 16 minutes, per memory note), the test suite, `scripts/score_milestone.py` (writes history) or any loop.

### 11.1 Data stores and schemas

| Store | Path | Fields (as read) | Notes |
|---|---|---|---|
| Visit ledger | `data/loop_state/bg_progress.jsonl` (70 MB) | cell, outcome, t, run_id, seq, refusal, tier, family, data_as_of, strategy_id, batch_id | append-only; legacy rows lack `t`; outcome is free text with numbers |
| Judged failures | `data/loop_state/bg_failures.jsonl` | batch_id, strategy_id, family, instrument, interval, run_on, g1_state, g1_doors, g1_door_values (value, threshold, comparison, branch, scale, replays), kc1_ratio, kc4_spa_p, kc4_pass, g2_creation_score, g3, judgement, final_pass, effective_trials, holdout_note, screening_note | 5,488 rows; some legacy rows lack interval |
| Judged passes | `bg_passes.jsonl` | same shape | 23 rows |
| Parked cells | `bg_parked.jsonl` (103 MB) | cell, check, family, gap, instrument, interval, kind, measured, route | latest row per cell is the state |
| Data-gap state | `bg_data_gap_state.json` | kinds {AUX_FEED, CLEAN_SERIES, MORE_HISTORY} each with cells_parked, instruments_parked, families, checks, shortfall_median, judged_short, tier_1, unblocks_ranked | read by `tools/data_gaps.py` |
| Allocator | `bg_hunt_allocation.jsonl` | kind (plan / sweep_end), run_on, budget_per_sweep, pool_yield_per_cell, focus, shadow, quota, arms{looks, finds, yield_per_cell, index, share, cells, role, queued_cells, tier_cells}, tier_split, class_mix | 311 rows |
| Predictions | `bg_predictions.jsonl` (46 MB) | fitted / registered / resolved / campaign | read via `adaptive_apex/research/cell_prediction.py` |
| Trial pool | `data/trials/kc4_pool.jsonl` (105 MB) | event, trial_id, date, trial_type, strategy_id, family, instrument_bar_size, regime_label, cluster_id, held_out_batch_id, result_summary, basis, retrospective | `trial_registry.read` is the reader |
| Tester | `data/tester/registry.jsonl`, `t1_state.jsonl`, `telemetry.jsonl` (shapes period / bucket_fields / verdict / trade), `t2_status.json`, `proxy_fidelity.jsonl`, `t0_parity.jsonl` | strategy_id, family, instrument, interval, spec_hash, scorecard_status, verified_on; held, equity, bars; trade rows carry decided_on, fills, shortfall, execution_delay_bars | filter telemetry by `shape` |
| Series cache | `data/cache/<SYM>_<interval>.csv` plus `.provenance.json` | date,value (daily/intraday close) or date,open,high,low,close,adjusted_close,volume (`_ohlcv`) | `*.rwlock` present; vintages, splits, presample subfolders |
| Funnel history | `data/health/funnel_history.jsonl` | creation{state, passes_in_window, judged_in_window, failing_doors, toll_gate_share}, t1_n_toward_30_floor, t2_states, ... | 51 rows |
| Milestone scores | `data/health/milestone_scores.jsonl` | readings[measure, state, reason, detail, sources] | 14 rows |
| Nightly report | `data/health/full_assurance_report.txt` and `.json` | many lines (CELL PREDICTIONS, SIZE BY EVIDENCE, COST DRIFT, DATA HAVE vs NEED, PROTOCOL LENS) | words-on-top; no overall number by ruling |
| Hunt arm rates | `data/loop_state/hunt_arm_rates_measured.json`, `bg_tier_rerule.json` | arm rates; tier spawned/survived | tier re-ruling refuses with UU 0 |
| Prospecting | `data/prospecting/` universe_u-*.json, screen_buckets.json, table_k.json (k=20, week 2026-W43), targeting_table.json (20 rows, mode shadow), frontier.json, bucket_cut_v1.json (2 buckets over 185 instruments, 707 uncomparable) | | fabric (third loop) |
| Breadth record | `artifacts/breadth/breadth_2026-10-13.json` | rows per instrument: effective_rank, sd, representative_rank, clusters, excluded, unmeasured | write-once by date |
| Cost measurements | `data/health/venue_fee_measurements.jsonl`, `ibkr_cost_previews.jsonl`, `ibkr_quote_spreads.jsonl`, `per_instrument_cost.jsonl`, `kraken_kappa_*` | | the registry is the senior source |
| Releases | `data/governance/releases.json` | current, history | |

### 11.2 Tools and scripts

- `tools/register.py` (read-only filters by owner, startable, workstream, milestone, tier); `tools/id_namespace.py --check <id>`; `tools/capability_inventory.py --check <term>` (run BEFORE building anything; CLAUDE.md mandatory); `tools/data_gaps.py` (prints the gap state; reads); `tools/breadth.py` (`coverage`, `check`, `admit` read; `record` writes a write-once artifact: avoid); `tools/judgement_record.py` (reads the judge journal: the safe way to quote "N failed in M judgements"); `scripts/restated_trials.py` (reads each judged row against the cache now; flags RESTATED / UNRECORDED); `scripts/measure_execution_delay.py` (needs `--as-of`); `tools/rulings_tickets.py`, `tools/record_ruling.py` (writes), `tools/safe_commit.py` (commit route).
- 280 `scripts/mc_*.py` gates (MEASURED count). They write records under `artifacts/` and are not safe to run casually. The ones most relevant to scope: `mc_f13_breadth.py`, `mc_family_collinearity.py`, `mc_fit_arms.py`, `mc_f12_station.py`, `mc_f12_ensemble_rule.py`, `mc_f18_statistical_policy.py`, `mc_f59_regime_proposals.py`, `mc_f10_cost_input.py`, `mc_f82_non_us_equity_cost.py`, `mc_f81_us_equity_spread_point.py`, `mc_f04_shape_map.py`, `mc_f04_provisional.py`, `mc_f03_data_gate.py`, `mc_f70_data_acts.py`, `mc_f29_restated_caches.py`, `mc_cell_prediction.py` (path `scripts/mc_cell_prediction.py` per CLAUDE.md), `mc_uu_finder.py`, `mc_size_by_evidence.py`, `mc_forward_exposure.py`, `mc_f57_proxy_fidelity.py`, `mc_pit_replay.py`. Their saved outputs under `artifacts/` are the read-only route (for example `artifacts/f13_breadth_2026-10-13/`, `artifacts/mc_fit_arms_2026-10-20_registered_before.json` and `..._station.json`, `artifacts/f04_rulings_2026-10-09/`, `artifacts/f04_shape_map_2026-10-13/`).
- `scripts/run_specifications.py` (library backtest runner, needs `--recorded-on`; `--dry-run` groups without executing); `scripts/regime_loop.py` and `scripts/cross_asset_loop.py` (loops; do not run).
- Research notes with design and measurements: `research/R-F13-breadth-and-theme.md`, `R-F04-shape-map-coverage.md`, `R-F10-LOOP-COST-INPUT.md`, `R-F10-COST-KNOWLEDGE-AND-BOUNDS.md`, `R-F18-statistical-policy.md`, `R-F24-evidence-in-the-tree.md`, `R-F59-regime-threshold-proposals.md`, `R-F81-us-equity-spread-point.md`, `R-F82-non-us-equity-cost.md`, `R-F93-fx-conversion-uncharged.md`, `R-F102-forward-averaged-trading.md`, `R-CL244-release-model.md`.
- Limits to state to a reader: (a) the progress ledger counts visits, not cells; (b) `bg_failures` is a failure ledger written by the loop with older rows in a different format; (c) the 1.2 MB register file cannot be read whole by a standard reader (use `tools/register.py`); (d) `bg_data_gate.json` (11 MB) was not read; (e) the nightly report is an overview, not a verdict (no overall assurance number by ruling).

---

## 12. Constraints that bound any narrowing

1. **Sharia screening.** The estate is screened, never "compliant" (asserting "compliant" outside engineering is what G1-CERT gates, `adaptive_apex/compliance/g1_cert.py`). Delegated admissions (addendum 229) mean instruments entered without per-instrument review; the screens decide, fail-closed. 284 crypto names rest on "UNREVIEWED ... admitted pending review". Adding an instrument or a class is an edit with a basis; narrowing by removing a ratified member of `traded_universe` is "a governance act and not engineering's" (CLAUDE.md, XRP-USD note). The only way to widen into new currencies or asset forms is a new admission act. The Sharia authority (X01) owns ETH.
2. **Pre-registration and holdout discipline.** KC4 trial counting, a-priori windows, `holdout_discipline.py`, "documented presence must cite", re-judgement only on data that did not select the cell (new-calendar block of 2.71 years at Sharpe 1.0, or a frozen pre-sample block with the boundary fixed by date; every look a counted trial; CL-41 (i), addendum 665). Section 43 G6-2: "The G6-2 window and the G6-4 minimum count are pre-registered ... not adjusted after results are observed"; "G6 shall not be passed on a shorter window instead". Section 18 discipline and "No strategy work that outruns its own evidence" (CLAUDE.md).
3. **R3 (build the gap, not the check).** Nothing about a check (scenario, threshold, criterion) may be changed to accommodate a build; where a check seems wrong the repair route is section 46.3 or the amendment route section 51, each with its own evidence and ruling, never in the same act as a build. Relevant here: the failing doors (kc3_fragility, drawdown_envelope, regime_lag) are checks; the nightly line says a judge-door criterion "is 46.3's repair route ... never an adaptive proposal".
4. **Breadth and G7.** Section 43: "BREADTH IS THE LEGITIMATE LEVER, AND IT IS CAPPED. ... portfolio Sharpe scales as the square root of EFFECTIVE streams, which converges to 1/rho-bar ... Breadth is a material model and policy change and is therefore governed by G7, NOT by G6." A change to breadth (adding or removing streams) is a G7 act (material architecture/model-authority/policy change). "Where breadth is exhausted ... that result is itself the finding: the edge is not strong enough to scale on evidence." Also: "CAPITAL SCALE DOES NOT SHORTEN THE WINDOW" and "FREQUENCY IS FORECLOSED BY COST".
5. **HALT classes and Hussain-owned rulings.** "Governance decisions aren't yours ... A blank ruling bracket means HALT" (CLAUDE.md); `config/delegation_interval.yaml` lists HALT classes (any number a decision path newly reads; a backward cost extension is one; the choice of series T1 scores on is R-F57-1, HALT class 7). Provisional self-resolutions stay IN FORCE, AWAITING PRESENTATION until Hussain accepts (addendum 718). Open: CL-246, CL-247, CL-221, CL-286, CL-308, CL-351, R-F12-1 to 3, R-F86-8, R-F98-1/2, R-CL244-2 to 8 (addendum 838 list), ETH (X01), X08 to X11, X14, X17.
6. **Append-only rules.** `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md`, `artifacts/`, and `CLAUDE.md` are append-only: strike and add a dated note; never rewrite. The vault is reference; do not write ledger or history into it. Never touch `legend/`. Never edit or import `meridian-reference/`.
7. **Determinism and provenance.** No wall clock in decision paths; no unseeded randomness; R1 (state the basis in the same breath as the figure); R2 (close with a dated disposition; check the record for an existing disposition before raising a ruling); R4 (route before declaring broken: own cached data, the failing thing's docstring, provenance and scope, consumer, the store of what happened, the ledger, then external research; a declared gap explains the ABSENCE of a measurement, never the VALUE of one). A defect claim is malformed without its file and its quote.
8. **Process.** One milestone at a time; run the suite before and after; report collected and passed; ledger commits through `tools/stage_ledger.py`; commits through `tools/safe_commit.py` with `--session` and explicit paths; claim files with `tools/fold_claim.py`; the loops run a frozen release (once a release is current, only the manager inside it starts or restarts loops).
9. **Narrowing a data-dependent scope can silently erase evidence.** The record's own caution (ledger around line 43337): a rule that "only ever moves one way loosens or narrows the estate without a decision. Here it would narrow: 287 symbols removed from intraday forever on the ..." (UNVERIFIED context; the line was read in a grep snippet only). Parks are never marked done (a parked cell is "asked again when the feed moves"); a park is permanent until re-judged (G23 CP-RELOOK, tier 3).

---

## 13. Glossary (first-use definitions)

- **AMOS / Apex:** the estate; Sharia-screened crypto and multi-asset trading system being brought to ARCH-06 v1.6.
- **ARCH-06:** the governing architecture (vault `01-architecture/`, sections S01 to S51). Section 41 milestones, section 43 gates (G1 to G8; G6-2 realised edge), section 46 probability and stress (46.9 holdout), section 18 edge validation.
- **Addendum:** a numbered, append-only entry in `MILESTONE_LEDGER.md`.
- **Register / Seq / Tier:** the one build register, vault `05-build/open-items.md`; Seq is identity, the generated Order column is the work order; Tier 1 multipliers, Tier 2 milestone-affecting, Tier 3 the rest.
- **CL-nn:** fault-log row id; **Fnn:** cluster/fold id; **Lnn, Inn, Gnn, Xnn, Znn, Dnn, Hn, Ynn:** register row ids; **R-xxx:** a ruling or self-resolved reading; **K0n:** leftover class tag.
- **Cell:** (instrument, family, interval, parameters) unit of search.
- **Family / Shape / Theme / Variant / Route:** family = a rule (e.g. ts_momentum); shape = the family's structural class (11); theme = academic return source (7); variant = a family within a theme at an instrument; route = how a strategy was born (creation_route).
- **KK / KU / UU:** known-known, known-unknown, unknown-unknown hunt tiers.
- **G1 doors:** sample_sufficiency (MinTRL), parameter_plateau, regime_lag, drawdown_envelope, cost_speed_limit, KC1 risk gate, KC2 return floor, KC3 fragility. **KC4:** Hansen SPA test over the trial pool. **G2/G3:** creation score and the forward horizon (63 periods).
- **MinTRL:** minimum track-record length (Bailey and Lopez de Prado), PSR at 0.95 on the holdout. **NEVER / SHORT / SUFFICIENT:** holdout Sharpe at or below zero / needs more calendar / enough.
- **SPA:** superior predictive ability (Hansen). **DSR/PSR:** deflated/probabilistic Sharpe ratio. **PR / ENB / effective rank:** breadth statistics (participation ratio, Meucci entropy bets, Roy-Vetterli exp-entropy rank).
- **Toll gate:** ex-ante filter requiring measured capture per trip at least `min_capture_toll_multiple` (1.0) times the registry round-trip cost.
- **Toll / history floor:** minimum bars for a cell; 504 trading days' span carried to every interval.
- **Parked:** a cell held with a named missing input (MORE_HISTORY, AUX_FEED, CLEAN_SERIES).
- **Pre-sample block:** older history fetched into its own store and used only for re-judgement.
- **Station:** the F12 judged object: an averaged ensemble position with fees only on its changes.
- **T0 / T1 / T2:** parity replay, paper trading, live-sized readiness (cost dial, budget). **HOLDING_AT_T1 / REFUSED:** T2 states. **Provisional 0.5 rate:** T-R8 exchange rate standing until the 30-observation floor.
- **Registry (cost):** `execution/cost_registry.py`, bitemporal cost schedules; **CostScheduleAbsent:** the refusal.
- **bps:** basis points (0.01%). **Round trip:** buy leg plus sell leg.
- **Release:** the frozen non-git copy of a commit the standing loops run from; **junction:** Windows link making `data/` and `artifacts/` shared.
- **Hussain's queue:** rulings awaiting him; sessions send provisionals to the assistant session `amos-assistant`.
- **Group A / Group B (crypto):** section 8 spot-route versus research-only lists.
- **Screened vs compliant:** screened = passed the estate's own screens; compliant is a claim the estate does not make.
- **Delegated admission (229):** the ruling that screens, not the operator, admit instruments.
- **Harness:** a planted or simulated spawn in a gate, never a creation.

---

## 14. What could not be verified

1. **Account balance.** The user's "about GBP 4,988" is not in the record; the config and T2 limits say GBP 10,000 per venue. UNVERIFIED which is live; also whether the IBKR cash account's AutoFX is on (record contradicts itself, addenda 838, 844) and the T+1 / one-business-day settlement rests on one staff reply.
2. **Definition of "tier 1 and tier 2 fixes"** is inferred (register tiers); other readings exist (section 1).
3. **What the 94,872 current-format progress rows cover.** They are visits in a 9-day window, not a coverage census; the per-class table is a visit table. I did not reconstruct unique-cell funnels, and I did not read `bg_data_gate.json` (11 MB) or `bg_events.jsonl` in detail.
4. **Per-class pass rate** uses `bg_failures` plus `bg_passes`; legacy rows with older formats were excluded from the interval counts, so totals for the full history (5,488 + 23) are larger than the 5,042 + 17 reported.
5. **The unit of a paper "trade"** (fill versus round trip) in telemetry; I counted `shape == "trade"` rows (22).
6. **Which post-2026-10-17 folds are inside release r20261017-556c49d.** I compared dates and commit counts only; I did not open the release stamp's file list.
7. **Whether CL-330 ruling 1 is built.** Registry `fx_conversion_bps` is 0.0; addenda to 845 do not record a build; I did not search for an unrecorded one.
8. **Whether any record varies scope as an independent variable** and reports pass rate (section 5.3). None found; absence claim limited to the search done (ledger keyword searches for "narrow", the F04/F13/F24/F18/F12 fold addenda, STRATEGY_HISTORY headings, allocator docstring).
9. **Current holdout partition numbers** for 2026-10 (the ~920-bar figure is from 2026-08 addendum 128).
10. **Vault ARCH-06 section 40 stage ladder text** was not read in full; the Stage-1 row came from section 41 lines 17 and 20 and the goal contract.
11. **The vault milestone plan (`05-build/milestone-plan.md`) and `m14-stage1-items.md`** were not read; milestone facts come from the goal contract, the score history, section 41 and the register.
12. **Test-suite state** was not run (instruction). The nightly line and the ledger give suite figures per session (for example 9,966 collected, 9,946 passed, 12 failed on 2026-10-20 in addendum 843); today's figure is UNVERIFIED.
13. **CLAUDE.md's "paper book produced six trades in twenty-two days"** refers to 2026-09-23 and is partly struck; the latest comparable figure is in section 8.
14. **No credential or token was read or recorded.** The IBKR account's identifying suffix appears in the ledger and is deliberately not reproduced.

---

## Reconciliation notes added by the assistant on review (2026-10-22)

- **Pass counts.** `data/loop_state/bg_passes.jsonl` holds 23 rows (checked on review); this document counts 17 current-format passes (the rest are legacy duplicates). The companion Systems Testing Engineer document may say "23 passes": that is the row count, not distinct passes.
- **"Tier 1 and tier 2 fixes"** is read here as the register's Tier column. Hussain has not yet confirmed the reading.
- **The two mitigation approaches** are recorded nowhere in the ledger up to addendum 845; this document and its companion are the first record.
- **Account balance and AutoFX.** The agent could not verify the GBP 4,988 balance, AutoFX status or T+1 settlement from the repo. The balance comes from a read-only call made on 2026-10-20; AutoFX status is CONTRADICTED (the account field reads false; Hussain reports IBKR says it is on; addendum 844). Treat the cost of a non-GBP trade as route-dependent until a real fill settles it.

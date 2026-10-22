# CL-39 data gate: break-test of the proposed design (2026-10-09)

RESEARCH ONLY. No existing file edited. New files only:
- `scripts/mc_cl39_data_gate_breaktest.py` (seed 20261009; no clock; cached data only; `--part ABCDE`)
- `artifacts/cl39_data_gate_2026-10-09/` — `A_passes_shadow.json`, `B_plants.json`, `C_trials.json`, `D_sensitivity.json`, `E_tradeable.json`

Grades: **A** peer-reviewed (via data_req_research.md, not re-read here); **D** my own measurement or simulation on the estate's data; **E** a priori, must be pre-registered. Every figure below is D unless marked.

## VERDICT: HOLDS WITH FIXES

The core holds: real checks, shadow first, a named gap with a route instead of a bare fail. As proposed it does not hold. Run as a hard gate it would refuse 11 of the 14 passing cells, and only 2 of those refusals are right. At one candidate MinTRL line it refuses all 14. Five fixes take it to 2 of 14, both correct. Two classes of bad data still get through, and that is stated rather than hidden.

## 0. What already exists (inventory run: data_gate, requirement, sentinel, cache_provenance, staleness, require_data)

Build on these. Do not duplicate them:
- `research/data_gate.py` `evaluate`: the station. The loop calls it with constant inputs (`creation_feedback.py:445` `fields_present=("close",)`; `loop_background.py:2526` `tradeable=(False if cls == "research_only" else True)`).
- Loop inline gates that really refuse today (`loop_background.py` ~2470-2510): the duration floor (`hunt_floor_bars`), sentinel stale at 30 days, identity at 3x, and no-labels.
- `data_vendors/freshness.py`: staleness in **missing bars against the venue calendar**, with one bar of tolerance. This already replaces the 30-day constant and no gate reads it.
- `health/data_need.py`: HAVE vs NEED per (instrument, interval). An undeclared requirement is NAMED, never zero. That is the right pattern for shapes that have no declaration.
- `research/screen_core.py`: `SHAPE_REQUIREMENTS` covers one shape (oscillator: volume) and `require_data`. Its only caller is `shape_hunt`, and only an mc script reaches that.
- `series/trusted_series.py` / `cache_provenance.py`: R-TB-4 is already applied before the gate (F43).
- `prospecting/sentinel.py`: the same 3.0 splice bound and identity 3x, both HARD there.
- `research/outlier_policy.py`: BNHLS neighbour rule. PROVISIONAL R-F18-2, and its own file says *"READ BY ... NO decision path ... Wiring ... HALT class 7"*.
- `compliance/instrument_screening.py` + `data/compliance/screening_register.jsonl` (177 instruments). The `screening` field on every universe row. `compliance/eligibility_registry.py` holds **4 records**.
- CL-40's record-driven repair proposal (`splice_seam_research.md` §4) and the per-shape spec (`data_req_research.md` §5).

## 1. Would it refuse any of the 14 passes? (Part A; series cut at each pass's own run_on; EMA cache cleared per cell)

| check (proposed line) | refuses | right? |
|---|---|---|
| splice seam HARD (\|log r\| > 3.0) | MXNZAR stretch_reversion, MXNZAR stoch_rsi | **RIGHT.** Before 2025-05-02 the series holds **11 distinct prices over 9,102 bars** (95.5% zero returns). It is ~1000x scaled AND quantised to one significant digit, not just rescaled. The development window is 94-98% zero returns. 1,849 of the 2,326 holdout bars are quantised. Holdout Sharpe on the quantised part is 1.21 / 0.96. On the real post-seam part it is **0.31 / 0.20** (477 bars). The stoch_rsi holdout **contains the seam bar itself (+6.96 log)**. Post-seam history is 478 bars, under 504. Both passes are statements about vendor corruption. Sensitivity: the same two at 2.0, 3.0 and 4.0. At 1.5, MCK stoch_rsi joins (1.89, a real move: a false kill). |
| zero-return share > 0.2, whole series | DPLM ma_crossover, MXNZAR x2 | DPLM **WRONG.** Its stale prints are 1990-2009 (41% / 32% zero returns, flat runs of 16 days). From 2017-09 the share is 2.4%, which covers the holdout. Holdout SR is 0.57. Fix: read the share on a window, and make the remedy trim-by-rule, never a kill. On the last 504 bars only MXNZAR would trip. |
| shape requirements, UNDECLARED shape refused | AIQUY divergence, ATEYY macd, DPLM ma_crossover, MCK stoch_rsi, MXNZAR stoch_rsi | **WRONG (5 of 14).** 10 of the loop's 16 families have no shape in `shape-family-map-1`. The missing declaration is engineering's gap, not the data's. It must read UNDECLARED and be named (the `data_need.py` rule). |
| oscillator needs volume (addendum 492) | none (CHRW has volume) | If stoch_rsi were mapped to oscillator: MCK (no ohlcv cached; a fetch fixes it) and MXNZAR (FX volume is **0 on every row**; no route exists) would be refused. Also, CHRW's volume ends 2026-09-21 and AMD's 2026-09-01 while closes run to 2026-10-08. A field that exists is not a field that covers the window. |
| ρ noise share > 10% (U2) | none (max CHFSGD 0.050, CHFZAR 0.046, MXNZAR 0.029 post-seam) | At 5% CHFSGD trips, sitting on the line. 5 equities are UNMEASURED: no OHLC and no quote. |
| U4 retention < 0.7, one full bar delay | AIQUY (0.70), CHFSGD (0.62), MXNZAR stretch (0.45), PSO (0.53) | **Mostly wrong at 1d.** The latency MC showed that a full-bar delay over-refuses large bars (a positive live edge passes 1-6%). At next-open: AIQUY 0.68 and MXNZAR 0.54 only. This belongs to the judge's delay-fill fix, not the data gate. |
| MinTRL calendar at a pre-registered target SR | S\*=0.5: **all 14** (needs 10.8 holdout years, i.e. 43 series years at a 25% holdout). S\* of 0.75, 1.0 or 1.5: **none** | A knife edge. This is CL-41's ruling and cannot be an engineering threshold. |
| staleness, tradeable-from-screening, history 504, OHLC | none | Every pass has a PASS screening string; age 0 at run_on. |
| liquidity U5 | not refusable | UNMEASURED for FX (no volume exists) and for 5 equities with no cached ohlcv. |

**Revised design refuses exactly MXNZAR x2, and both refusals are right.** Every other line is recorded.

## 2. False passes: planted faults in copies of cached series (Part B; 12 daily, 6 x 1h, 1 x 15m)

The 15m pool is n=1: only one 15m cache is phase-consistent enough to plant into (see §2b).

| plant | loop today refuses | proposed union | detector that catches |
|---|---|---|---|
| none (false alarm) | 0/19 | **0/19** | — (today's non-OHLC waiver fires 2/12 on clean daily data) |
| stale tail 10 days | **0/19** | 19/19 | missing newest bars > 2 (freshness.py's rule) |
| stale tail 45 days | 19/19 | 19/19 | stale30 / missing bars |
| frozen tail (vendor fill-forward, dates fresh) | **0/19** | 19/19 | flat run > 5 |
| seam x1000 (MXNZAR class) | **0/19** (waived) | 19/19 | seam 3.0 |
| unadjusted split x4 | **0/19** | **0/19** | **nothing**: ln 4 = 1.39 is under the bound; the neighbour rule sees a level shift as valid |
| bad print x1.5, one bar | 0/19 | 14/19 | the neighbour rule only (HALT class 7 to wire) |
| quantised to 1 sig. digit (MXNZAR class) | **0/19** | 19/19 | zero-return share > 0.2, flat run |
| collision, varied, joined without a seam | **0/18** | **0/18** | **nothing**: identity matches by construction. Only a second source or triangulation sees it |
| interior hole (20 days daily, 3 days intraday) | 0/19 | 17/19 | gap in BARS > 2x the series' own worst (the gate measures days, at most 7, and waives) |
| 4h by stride after one missing 1h bar | 0/6 | 6/6 | phase consistency < 0.95 |

**2b. Census (Part D), which turns two of these detectors into outage risks:**
- 4h made the way `market_data.py` makes it (`hourly[k-1::k]`), from 199 real 1h caches: **only 22 are phase-consistent ≥ 0.95, and 146 have under half their bars on one phase.**
- 15m caches: 64 of 200 phase-consistent; 136 under 0.8.
- So a phase HARD check would refuse about 70-90% of 4h/15m cells. **The honest fix is the resampler (clock-aligned, session-aware), not a gate.** Until that lands, the check records and does not refuse.
- (Correction to my own detector, found by running it: UTC alignment misfired on session-anchored US 1h bars (median 0.12). Phase-modal share replaced it: 1h phase-consistent 132/200, only 1 under 0.8.)

The closes-only intraday cache fails reversion shapes. U2 at 15m/1h is the spec's own line, and the gate cannot run it without quotes.

A structural false pass: `fields_present` is DECLARED BY THE CALLER. A future caller that passes `("open","high","low","close")` against a `date,value` cache clears the OHLC check with nothing read. **Fix: infer fields from the cache header and sidecar (the data_profile / data_need HAVE side), never from the caller.**

## 3. Trials and remedy routes (Part C)

- The loop's judged rows: 5,463. Recorded `effective_trials` is 2 on 4,013 of them, at most 8. It counts only the grid members within one cell.
- The 14 passes' families were judged on 167 to 309 (instrument, interval) cells each. 249 (instrument, family) pairs were judged at more than one interval. None of that breadth reaches the per-cell KC4/DSR count. BHY over the logged p-vector (CL-76 ruling (a)) exists in `screen_core`/`look_ledger`, and the creation path does not reach it.
- **Route 3 (change bar size) is already spent:** `hunt_config.yaml` hunts all five intervals for every class. As a remedy it is either a no-op re-read of a cell already tried, or a bar size outside the five, which is a new hypothesis and new trials. **And it cannot cure a MinTRL shortfall**: MinTRL is calendar-invariant (addendum 614, A via Bailey-López de Prado). A finer bar does buy more TRADES, so it clears the 30-trade proxy without adding evidence. **That is the back door that lowers the floor.** Fix: route 3 is never offered for a calendar or MinTRL gap. For a trade-count gap it is offered only if the finer bar passes its own data checks (phase, ρ, U3), and it is logged into the cross-interval p-vector.
- **Route 1 (pool) lowers the floor if trades are counted raw.** Correlated instruments give fewer effective bets than N. Fixes: count effective breadth (`family_collinearity`, ENB/PR, with the noise ceiling at the same (N, T)); register the pool before the look as every instrument of that class and shape in the universe, never chosen after the shortfall; count it as one logged trial.
- **Route 2 (source more history) reuses the holdout when it extends backwards.** The boundary is `int(0.75 * total)` by count, so prepending M bars pulls it 0.25M bars into what was development. Measured shares of the new holdout that were previously development: N=9,000: 2.7% (M=1y), 12% (5y), 22% (10y). N=2,000: 11%, 39%, 56%.
  - Fix: fix the boundary by DATE at first read; extensions go to development only; anything else counts as a holdout re-read under `holdout_discipline` (CL-140).
  - Second risk: older history from another source is a vendor splice. MXNZAR's own pre-2025 history is the example. Run the seam and quantisation checks on the extension itself.
- **Route 4 (park)** is honest. Its "knock again" trigger can reuse `reask_min_new_bars` (21) for history gaps. For a defect the trigger is a sidecar change (refetch or repair).
- **The routes do not fit DEFECTS.** CL-54's four routes answer a SHORTFALL. A seam, quantisation, a frozen tail, staleness or a phase break is a defect. Pooling or re-barring around a defect launders it. Defects need a fifth branch, **repair-by-record or refetch** (the CL-40 proposal), else park. That is a change to a ruled route list, so it is Hussain's.

## 4. Thresholds (all grade E; sensitivity over the 1,336-series daily cache, as of 2026-10-08)

| line | values → series refused |
|---|---|
| history floor | 252: 13 · **504: 45** · 756: 86 · 1008: 113 · 2520: 361 |
| splice bound | 1.0: 171 · 1.5: 121 · 2.0: 101 · **3.0: 62** · 4.0: 51 |
| stale (days) | 3: 117 · 7: 117 · **30: 114** · 60: 107. The ~114 are long dead. Moving to missing-bars costs about 3 more daily series. Intraday: 9/200 15m and 12/200 1h are over 30 days |
| flat run, whole series | 3: 596 · 5: 287 · 10: 121. On the last 504 bars: 3: 108 · **5: 75** · 10: 35 |
| zero-return share, whole series | 0.05: 213 · 0.1: 69 · **0.2: 39**. On the last 504 bars: 0.1: 71 · 0.2: 38 |
| ρ (U2) | 14 passes: 0.02 → 3, 0.05 → 1, **0.10 → 0** |
| U4 retention | full bar: 0.5 → 1, **0.7 → 4**, 0.9 → 7. Next-open: 0.7 → 2 |
| MinTRL target SR | **0.5 → 14/14**, 0.75 → 0 |
| neighbour rule | 3 of 150 sampled daily series flagged |

**Must be pre-registered before any of them gates:** the seam bound (reused from the sentinel, 3.0), the flat-run and zero-share lines with their WINDOW, the missing-bars tolerance (freshness's one bar plus one), the phase line, ρ 10%, U4 0.7, the U5 notional, and the MinTRL target SR. The last is a ruling (CL-41), not a pre-registration. The cliffs: MinTRL between 0.5 and 0.75; flat-run between whole series and windowed; the seam bound below 2.0, where real moves (MCK 1.89) start dying.

## 5. `tradeable` from screening (Part E)

- **Does a screening record exist for equities and FX? Yes.** Every merged-universe row carries `screening` (1,276 rows):
  - equities_singles: 655 PASS (catalogue discovery `PASS-business+index`, addendum 231; `equity_screen v1`)
  - forex: 28 `PASS-ratified-spot-conditions` (addendum 137: conditions *"verified before any order path"*)
  - crypto: 166 PASS / **284 UNREVIEWED_ADMITTED** (*"admitted pending review — NO FUNCTION SCREEN HAS RUN"*, operator 2026-09-08) / 74 NEEDS_LOOKTHROUGH / 26 FAIL
  - research_only: 11 with no record
- The register has 177 instruments.
- Reading from `eligibility_registry` (4 records: BTC, SPUS, ISUS, XRP) would refuse **771 of 775 judged instruments**. That is the cost break-test's outage again.
- Reading PASS-only from the universe strings would refuse **96 of 775** (23 NEEDS_LOOKTHROUGH, 43 UNREVIEWED, 19 FAIL, 11 research-only). Not an outage, but **it contradicts the universe contract's header**: *"TRADABILITY NEVER DELAYS DISCOVERY: tradability gates deployment, not edge detection"* (operator 2026-08-28/30, `config/instrument_universe.yaml`). It would also kill the research-proxy route (addendum 127/130), where FAIL funds are TESTED and traded via their screened equivalent.
- **Honest interim (declared, counted):** `tradeable` stops being a boolean at creation. The gate records `screening_status ∈ {PASS, PASS_CONDITIONAL(spot conditions), UNREVIEWED_ADMITTED, NEEDS_LOOKTHROUGH, FAIL(equivalent named), NO_RECORD(research_only)}`, read from the merged universe row with the register's latest verdict taking precedence. It refuses nothing at creation. Nomination and deployment refuse anything but PASS / PASS_CONDITIONAL-with-conditions-verified, and the eligibility registry stays the deployment authority. The count of judged cells per status is printed nightly.
- Wording: "screened", never "compliant" (G1-CERT).
- This needs no new ruling if Hussain confirms the contract still holds. If he wants unscreened instruments refused at creation, that is his ruling, and the cost is 96 of 775.

## 6. Settled rulings touched (grep of MILESTONE_LEDGER.md)

- **C10 / item 14 S2** (addendum 309): record-only, an engineering choice (*"its tradeable=None is a hard fail by design, and the loop has already ruled on these series"*). CL-39's own row: *"whether station 1 gates is a ruling"*. Gating at all is **Hussain's**.
- **CL-54 routes** are the spec's `not_ready_remedy` (v21 :75-83, *"never: lower the coverage floor"*). Not re-opened, but see §3: route 3 is already spent, and defects need a branch the list lacks.
- **R-TB-4** (ratified 2026-08-14): already applied before the gate (F43). The proposal must read the trusted prefix and never the raw cache.
- **Outlier policy** R-F18-2: PROVISIONAL. Wiring the neighbour rule into the gate is **HALT class 7**, its own act.
- **CL-40** waiver vs hard: OPEN, Hussain's. My data says hard plus record-driven repair.
- **CL-41** target SR and trial cap: OPEN, Hussain's (and §1 shows it decides everything).
- **Addendum 492** (oscillator needs volume): engineering's measurement (D), built into screen_core under CL-76's self-resolved rulings (476/477), awaiting his confirm.
- **Addendum 614**: MinTRL is calendar. Settled. It rules out route 3 for MinTRL gaps.
- **Universe contract** (addendum 132 plus the operator concern 2026-08-30), and **forex conditions binding at deployment** (137): the design follows both.

## 7. Interaction with open fixes

- **EMA cache bug** (`run_specifications._ema` keyed on `id(s)`): any gate check that replays the rule (U4, ρ-on-signal) inherits the bug. ATEYY macd is among the passes. Fix the bug first, or clear the cache per call (this script does).
- **Cost-door annualisation** (`BARS_PER_YEAR` 24/7 for every class: AAPL 15m 35,040 assumed vs 6,580 measured): the MinTRL calendar and σ_bar must use bars per year MEASURED FROM DATES (this script does). The constant would misstate the calendar requirement 5.3x on equity 15m.
- **Delay fills** (judge fills at the signal bar's close): U4 is a property of the fill rule. Once the judge fills at the first price ≥ L after the signal, a gate U4 double-counts. U4 leaves the gate; the gate keeps only "a finer grid covering the window exists" as a field requirement.
- **Stride resampler**: the phase check is a waiver-with-consequence until the resampler is clock- and session-aligned.

## 8. Revised design

1. **One station, the existing `evaluate`. Inputs read from records, never from caller constants.**
   - Fields from the cache header and sidecar, with COVERAGE dates per field.
   - `screening_status` from the merged universe and the register.
   - Provenance and trusted prefix from `cache_provenance` / `trusted_series`.
   - Requirements from a per-family declaration that reuses `screen_core.SHAPE_REQUIREMENTS` and `data_req_research` §5. An undeclared family reads **UNDECLARED, named, never refused**.
2. **Checks split into DEFECT and SHORTFALL.**
   - DEFECTS:
     - seam (3.0, reused)
     - quantisation / zero-share and flat run, on the window the cell will use (dev plus holdout)
     - staleness as missing bars (`freshness.py`)
     - interior gap in bars
     - phase consistency (records until the resampler is fixed)
     - identity (reused)
   - SHORTFALLS:
     - duration floor (reused)
     - field present and covering the window
     - MinTRL calendar at a ruled target SR (UNDECLARED until CL-41)
     - liquidity U5 (UNMEASURED named)
   - ρ and U4 move to the judge's cost and fill fixes.
3. **SHADOW FIRST, per check, through the existing detector gate** (`health/detector_changes.py`'s shadow/earned pattern). Every gate record carries `would_refuse: [check, measured, line, basis]`, and so does every judged row. A check gates only after:
   - (a) its plant detection is on record and its clean false-alarm count is 0 (this script's B table);
   - (b) every would-refuse among the passes is individually adjudicated (here: MXNZAR x2 right, nothing else);
   - (c) its line is pre-registered.
4. **On a refusal, name the gap and walk the routes that fit the gap type.**
   - DEFECT → repair-by-record or refetch (CL-40), else park.
   - History or field SHORTFALL → route 2 (boundary fixed by date, extension into development only, extension seam-checked), route 1 (pre-registered class-wide pool, effective breadth, one logged trial), then route 4.
   - MinTRL SHORTFALL → routes 1, 2, 4, **never 3**.
   - Trade-count SHORTFALL → route 3 only to a bar that passes its own checks, logged into the cross-interval p-vector.
   - Every route-generated look goes into the BHY vector. No parameter relaxes a line.
   - The "knock again" trigger is new bars (21) or a sidecar change.
5. **Known blind spots, stated:** an unadjusted split under e^3 and a varied cross-asset collision pass every price-only check (0/19, 0/18). Only a second record catches them: the corporate-actions feed (`fetch_corporate_actions`, built, not cached), FX triangulation, or a second vendor. That is data sourcing, not gate logic.

## 9. Limits of this break-test

- One 15m series in the plant pool.
- Plants are single-fault.
- The MinTRL readings assume normal returns.
- U4 is read from yesterday's full-sample artefact, not the holdout.
- The neighbour rule ran on a 150-series sample.
- `bg_data_gate.json` holds only the latest sweep (16 records now). HEAD's 2026-10-08 copy (1,594 records, read via `git show` into the scratchpad) has 29 splice waivers, 14 with judged rows, none passed.
- The 14 passes were never re-judged here. The script reproduces the loop's holdout arithmetic, not the full judge.

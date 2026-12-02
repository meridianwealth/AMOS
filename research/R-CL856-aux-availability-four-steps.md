# R-CL856-1: when an aux value is KNOWABLE, and how the rules read it — the four steps

F14-VENDOR-FETCH-AND-TIME / CL-856. Session A10, worktree wt-A10, 2026-11-30. **Status: research. Nothing is built.**

**Four-step: steps 1 to 4 complete (results: NO ASK by the registered rule; section 5)**

*(One commit per step. Built provisionally afterwards under Hussain's direction of ledger 0766b79b, since the fix
puts a new number, a publication lag, on a decision path.)*

## Route (R4, with file and quote)

**The claim.** `aux_trend` judges BTC-USD.CC on hash-rate values that were not yet published at the decision it
scores.

- **Step 1, our own data, answered it.** `scripts/run_specifications.py` `r_aux_trend` reads `now = _aux_at(name, d, aux)`.
  `_aux_at` is *"Most recent value AT OR BEFORE `d`"*, so on bar D it reads hash-rate dated D.
- The creation screen fills at that same close: `adaptive_apex/execution/fill_convention.py` `ENGINES`, `"creation_screen", SAME_CLOSE`.
  `MEANING` defines that as *"decided on close i, filled AT close i (zero latency)"*.
  For `.CC` the close of D is 00:00 UTC of D+1 (`series/series_clock.anchor_close_utc`).
- The store says when hash-rate dated D arrived, measured as M1 below. In 10 sightings taken within an hour after a UTC midnight, the day just closed was present in **0**.
- **Steps 2 to 6 agree and add nothing that explains it away.**
  - Step 2: `_aux_before`'s docstring, *"for a series published after the bar's own close (the VIX ...)"*, shows the authors knew the hazard for one series.
  - Step 3: the row's own provenance, measured 2026-11-18, states no availability field exists.
  - Step 4: the consumers are the creation judge and the library.
  - Step 5: `data/aux/vintages.jsonl` and `attempts.jsonl` record each fetch's FILE newest date, never a series' own.
  - Step 6: ledger addenda 1321 and 1418 left CL-856 open.
- **Clause (c) applies.** *"interim"* or *"is_revised"* explains why no availability measurement exists; it places no bound on the look-ahead.

## Classification

The fix puts a publication lag on the creation judge's path: **a new number in a decision path**. It is not money, a venue order, the universe, compliance, or an
append-only rewrite. It therefore runs the four steps and is built PROVISIONALLY for Hussain's review (ledger
0766b79b), then asked as R-CL856-1.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores say

Measured by `research/measure_cl856_aux_availability.py` on the live tree, 2026-11-30 ~16:50Z.

**M1, when hash-rate arrives.**

- Each creation sweep logs *"feeds last hash-rate <date>"* in `data/loop_state/bg_run.log`. There are 115 such lines.
- 58 come before 2026-10-19, when `aux_feeds.py` first wrote `data/aux/`, and read the frozen August artifact.
- **57 are live (2026-10-19 to 2026-11-30)**.
- k is the newest bar CLOSED before the sighting minus the newest hash-rate date:

  | k | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 55-64 (store not yet refreshed) |
  |---|---|---|---|---|---|---|---|---|---|---|
  | sightings | 6 | 22 | 7 | 3 | 1 | 2 | 2 | 1 | 1 | 12 |

- The 6 at k = 0 were all taken hours after midnight. The smallest age of a newest point after its UTC day ended is **1.35 h**.
- **None of the 10 sightings in the first hour after a UTC midnight carried the day just closed.**
- A sighting is our fetch. It bounds arrival from above by one fetch gap; an absent date is a hard lower bound.
- The research leg's own fetch on 2026-11-30 read the newest point **2026-11-26 00:00 UTC**, four days behind (section 2).

**M2, what the look-ahead is worth to `aux_trend`.**

`r_aux_trend` over BTC-USD.CC daily (5,985 bars, 2010-07-13 to 2026-11-30), with hash-rate dated D made readable only on D + k:

| N | k = 1: bars moved / held log-return | k = 2 | k = 3 |
|---|---|---|---|
| 63 (as built +14.018) | 1,219 / +12.519 | 1,256 / +11.982 | 1,207 / +13.350 |
| 126 (+11.245) | 670 / +10.940 | 705 / +10.692 | 675 / +10.298 |
| 252 (+10.830) | 349 / +9.653 | 356 / +10.212 | 357 / +10.571 |

- Every reading-at-k loses return against the as-built reading, on every N.
- At N = 63, k = 2 the loss is 2.04 log points over 16.4 years.
- Nearly every entry and exit moves (the base has 1,220 at N = 63).

**M3, every other aux reader, with the decision instant against when its value is knowable.**

| reader | series | lookup | traded | knowable at the decision? | held by |
|---|---|---|---|---|---|
| `r_vrp_timing` | `vix` | `_aux_before` (D-1) | SPUS.US, HLAL.US, ISUS.LSE | yes: VIX D-1 closes 16:15 ET of D-1 | the lookup |
| `r_lead_lag` | `px.BTC-USD.CC` | `.get(d)` same day | crypto followers only | yes: same 00:00 UTC clock | **scope** (`family_scope.decide`) |
| `r_volume_spike` | `vol.<own>` | `.get(d)` | its own bar | yes, as its own close is | the bar |
| `r_low_vol_rank` | `lvrank.<sym>.<N>` | `.get(d)` | PASS equities | yes today: all 58 peers are `.US` | **scope** (peer set) |
| `r_aux_extreme` | `trin` | `.get(d)` | US equities | as its own close is (same session's EOD bars) | **scope** |
| `r_aux_trend` | `hash-rate` | `_aux_at` (D) | BTC-USD.CC | **NO**, M1 | nothing |
| `xs_aux_momentum` (library) | `tvl.*` | `_aux_at` (D) | ETH, SOL | a point dated D is in the store 3 h into day D (`data/aux/vintages.jsonl`: fetched 2026-11-20T03:04Z, newest 2026-11-20), so it is a FORMING value; revised up to 15% (M4) | nothing |

**M4, revisions.**

- The August artifact (b0bfc7f) and today's `data/aux/onchain_series.csv` share 6,433 hash-rate dates, and **0 changed**.
- tvl.Ethereum changed on 1,989 of 3,255 shared dates (max 7.6%), and tvl.Solana on 1,513 of 1,988 (max 15.0%).
- The producer overwrites a date's value with the newest fetch (`produce_onchain`, `rows.setdefault(d, {})[name] = v`), so the store keeps no first value.

### 1.2 O0, as built: each reader picks its lookup by hand

- **Breaks on M1 and M2.** `aux_trend` reads a value that 0 of 10 midnight sightings had, and its verdict carries the premium M2 measures.
- The judge's replay and a live run read DIFFERENT values on the same day. Live reads the newest value present, two days old on the median sighting.
- Four of six readers are correct only because a scope or a peer set happens to match clocks (M3, "held by scope").
  Nothing would notice a non-US peer entering the low-vol panel, or a lead-lag follower on a US clock.

### 1.3 O1, read every aux series strictly before the bar (`_aux_before` everywhere)

- **Breaks on M1.** k ≥ 2 in 17 of 45 live sightings (38%), so one day's lag still reads unpublished values on those days.
- **Breaks M3's correct readers.** `vol.<own>` and the same-clock leader are knowable at the close, and a forced one-day lag would change correct verdicts.
- One number for every series is the defect in a new place.

### 1.4 O2, one declared availability per series, history included

A single owner states, for each aux series, the clock its date is on and a publication lag L. A value dated D is then known at end(D) + L. One lookup reads the newest value known at the decision instant.

- **Survives M3**, since own-bar and same-clock series declare L = 0.
- **Breaks in part on M1: L is not one number.**
  - k runs from 0 to 8.
  - An L at the observed maximum gives away days the value was there.
  - An L at a quantile still reads unpublished values on the remaining share of days.
- **Small N:** 45 live sightings, each bounded by a fetch gap of about a day.
- L would be derived from data and restated as sightings accrue. It is a number that decides.

### 1.5 O3, a first-seen stamp per (series, date), written by the producer (the ALFRED shape)

At each fetch, the producer records the first instant each (series, date) was seen, and the value seen then. A lookup reads only values first seen at or before the decision.

- **Survives M1 going forward.** The stamp is our fetch time, which is never earlier than publication, so its error is always in the safe direction.
- **Survives M4.** The first value is kept beside the revised one.
- **Breaks on history.** No stamp exists before the first stamped fetch, so the 2010-2026 backtest (99.9% of M2's bars) has none.
  - O3 alone either refuses history (no verdict at all) or falls back to `_aux_at` (O0's defect).
- **Breaks M3's own-bar series**, where a fetch stamp would be later than the close the value is knowable at.

### 1.6 What survives, and what the sources must answer

- No option survives alone. O0 and O1 break outright.
- O2 is the only one that covers history, but its L is a distribution, not a number.
- O3 is exact and safe going forward but empty for history.
- The sources must answer:
  - (a) what a hash-rate point's timestamp means, which fixes end(D);
  - (b) whether the vendors state a publication delay or a revision policy;
  - (c) what the vintage literature does with history that predates the stamps.

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-11-30 by a research leg. Grades follow addendum 411. Each source is placed at the break of section 1 that it bears on.

| # | Source | Read | Grade | Verbatim | Scope: what it does NOT cover |
|---|---|---|---|---|---|
| S1 | blockchain.com chart page, https://www.blockchain.com/explorer/charts/hash-rate | full text | C (the vendor on its own chart, not measured) | *"The estimated number of terahashes per second the bitcoin network is performing in the last 24 hours."* and *"Real-time data is obtained from multiple sources and may be delayed due to system performance issues."* | Which 24 hours a 00:00 timestamp names, any publication delay, any revision policy |
| S2 | blockchain.info API, https://api.blockchain.info/charts/hash-rate?timespan=10days&format=json&sampled=false | full response | E (one observation) | `"period":"day"`; the newest point x=1795651200, **2026-11-26 00:00 UTC**, fetched on 2026-11-30 | One fetch; no window definition |
| S3 | DefiLlama API, https://api.llama.fi/v2/historicalChainTvl/Ethereum | full response | E (one observation) | last entry `{"date":1795996800,"tvl":35833664340}`, **2026-11-30 00:00 UTC**, on the fetch day | Whether that point is live or final ; **NOT USED** (dated 2026-12-02, session A9: the endpoint's newest value is LIVE, so no quote of it can be re-read verbatim. The checker's re-fetch (run a3f28365) read the same date at tvl 35823139093 against this row's 35833664340, PARTIAL by construction. The claims that leaned on S3 are restated in section 8 on their remaining support) |
| S4 | DefiLlama adapter guide, mirrored at https://docs.astar.network/docs/build/integrations/dapp-listing/defillama | full text, a mirror | C | *"when we backfill chart data for your protocol, past timestamps will also be input."* | How often existing points are overwritten |
| S5 | ALFRED API documentation, https://fred.stlouisfed.org/docs/api/fred/alfred.html | full text | B (the St. Louis Fed documents its own archive; it sells nothing) | *"ALFRED® archives FRED® data by adding the real-time period when values were originally released and later revised."* Its example: January 1990 unemployment, first reported on February 2, 1990 at 5.3%, *"was revised to 5.4 percent"* on March 8, 1996 | Macro data; it stores release dates the PUBLISHER gives, which our vendors do not |
| S6 | Croushore & Stark (2001), *J. Econometrics* 105(1) | abstract only | A | *"This paper presents the concept and uses of a real-time data set"* | **NOT USED** for any claim (abstract only) |
| S7 | Stark & Croushore, Philadelphia Fed WP 01-10, **argues the other way** | abstract only | A (authors) | *"the use of real-time data matters for some forecasting issues but not for others."* | **NOT USED** for any claim (abstract only); recorded as the counter-position the step searched for |
| S8 | López de Prado, *Advances in Financial ML* (via a search snippet) | second-hand | not graded | *"indexed by the last date included in the report, which precedes the date of the release"* | **NOT USED** (not read) |

### 2.1 At O0's break (M1, M2)

- S1 calls the value an estimate over *"the last 24 hours"* that *"may be delayed"*. No vendor text sets a delay we could declare instead of measuring.
- S2 is one more sighting of the same shape as M1: four days behind on 2026-11-30.
- **The sources give no bound. M1 is the only measurement of the lag.**
- S1 does not say whether point D covers the 24 hours ending at 00:00 D or the day D that begins there.
  - Under the second reading, a value is knowable at the earliest 00:00 D+1, which is the SAME_CLOSE decision instant.
  - Under the first reading it could be knowable earlier, but M1 sees no point dated D in any of 10 sightings just after D+1 begins.
  - **Either way, the sighting (when the value was in our hands) is what governs. The label does not.**

### 2.2 At O2's break (a lag that is a distribution)

- S5's model is a real-time PERIOD per value, starting at its release. That is O3's shape, not O2's.
- ALFRED holds release dates because the publisher states them. Our vendors state none (S1, S3), so a declared lag would be a number we chose.
- S7 is the counter-position: vintage matters *"for some forecasting issues but not for others"*.
  - It is abstract-only and NOT USED: it cannot decide anything here.
  - M2 measures that for aux_trend it does matter: every N loses return when the look-ahead is removed.

### 2.3 At O3's break (no stamps before the first stamped fetch)

- S5 keeps every vintage from its archive's start and has no answer for history before it. Its series begin where its archive begins.
- So the literature offers no cure for unstamped history. A history read must declare its assumption, or not be read.

### 2.4 At M4 (revisions) and the forming TVL point

- S4 documents backfill of past timestamps. S3 shows today's TVL point existing at 00:00 today, so the newest point is forming.
- Together with M4 (up to 15% moved), a TVL value dated D is neither final when first seen nor fixed afterwards.
- **O3's first-seen value is the only one of the options that keeps what a reader could have had.**

### 2.5 What the sources say at each break

- **O0:** no source defends a same-day read of a vendor series with no stated release.
- **O1:** no source supports one lag for every series. S5 is per value.
- **O2:** sources give no lag to declare. A declared lag for history must therefore come from our own sightings (M1), stated as derived from data, with its small N.
- **O3:** the established shape (S5) for every value from the first stamp forward.
- No source covers history before stamping.

## 3. Step 3: refined options and the recommendation

### 3.1 What every refined option keeps

- **The readers M3 found correct do not move.**
  - `vol.<own>`, the same-clock leader, `lvrank`, `trin` and the VIX's `_aux_before` change no verdict.
- **The fill convention does not move.** SAME_CLOSE is CL-476's ruling; this is about which aux value is in hand at that fill.
- **The lag is read in DATES, at the decision.**
  - The question at bar D's decision is which hash-rate date the store held then. M1's k is exactly that, read from the sightings.
  - This keeps out the open question of what a point's 00:00 label means (2.1).

### 3.2 The refined options

- **R-a (O2 refined): one owner declares, per aux series, how it becomes known.**
  - The owner is a new `adaptive_apex/series/aux_availability.py`.
  - **SAME_CLOCK** series (own bar, same-clock leader, peer panel, TRIN) read at D, as today.
  - **PRIOR_CLOSE** (the VIX) reads before D, as today.
  - **PUBLISHED** (vendor series with no stated release: hash-rate) reads the newest value dated at or before D - K.
    - K is DERIVED FROM DATA: the 0.90-quantile 95% upper bound of the sightings' k.
    - That statistic is `runtime/execution_delay.quantile_upper_bound`, the one `runtime/publication_lag` already uses for a source's publication lag (F131, R-CL521-1 clause (ii)).
    - Re-using it means choosing no new statistic, only measuring.
  - `r_aux_trend` reads through the owner.
  - A name the owner does not declare is reported as UNDECLARED, never read as known.
- **R-b (O3 refined to what history allows): the producer records a sighting per series.**
  - Each onchain vintage row (`data/aux/vintages.jsonl`) gains the newest date of EACH series it wrote, so K is re-measured from the store and not from a log line.
  - A first-seen VALUE store (full ALFRED) is not built.
    - Its only reader would be TVL's `xs_aux_momentum`, a library rule retired by CL-575.
    - Its value for history is nil (2.3).
- **R-c (R-a + R-b):** the declaration decides, and the sightings keep its K measurable.

### 3.3 Break-test before adopting (the seven items of addendum 411)

- **Reused holdout.** K is measured on fetch sightings, never on a return series. It is chosen before any aux_trend verdict is re-read, and the gate (step 4) reads no return.
- **Hindsight labels.** None. A sighting is what the store held at the instant, logged then.
- **Small N per cell.**
  - 45 live sightings.
  - The estate's own floor for this statistic (`publication_lag.min_observations`) is read in step 4.
  - Below it, K is UNMEASURED and the series is read at the sightings' maximum, stated, never zero (R4 clause (c)).
- **Uncounted trials.** One declaration and one statistic. No K is tried against returns; M2's k = 1..3 table is a size measurement, not a search.
- **Cost differences.** No cost moves. A one-to-several-day later read changes the dates aux_trend acts on, not what a trade costs.
- **A settled ruling it re-opens.**
  - CL-476's fill convention is unchanged, and so is CL-851's (a), the step-view cut.
  - The F131 statistic is re-used, not re-ruled.
- **An existing module it duplicates.**
  - `runtime/publication_lag` measures a bar SOURCE's lag in seconds from poll sightings. Its unit and its sightings differ from these: a polled live bar versus a daily fetch of a vendor history.
  - So R-a calls its statistic and adds no second one.
  - `series/vintage_arrival` reads EODHD intraday arrival, not the aux store.
  - `series/series_clock` gives a SAME_CLOCK series its close and is reused, not copied.

**Further break found.** A sighting can be taken hours after midnight, so its k is a LOWER bound on the k at that day's 00:00 decision: data may arrive after midnight.

- The upper quantile bound softens this but does not remove it.
- Step 4 therefore also reads K on the subset of sightings within six hours after a midnight (chosen a priori: the producer's retry interval, `aux_feeds.RETRY_AFTER_S`).
- The larger of the two K's is the one declared.

### 3.4 The recommendation

**Recommend R-c**, built provisionally:

- the availability owner with three kinds;
- aux_trend reading hash-rate at D - K, with K = max(p90-upper on all live sightings, p90-upper on the near-midnight subset), each UNMEASURED below the statistic's floor;
- per-series newest dates on the onchain vintage row.

**Why:**

- It is the only option that covers history (R-a) and stays measurable (R-b).
- It moves no verdict that M3 found correct.
- It uses the estate's existing lag statistic, not a new one.

**The cost:** aux_trend reads a value several days old, and gives up the M2 premium. That premium was the look-ahead.

**Not recommended:**

- O0 (M1: 0 of 10).
- O1 (38% of sightings beyond one day, and it breaks correct readers).
- O3 alone (no history).

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl856_aux_availability.py` exists)

**Gate:** `scripts/mc_cl856_aux_availability.py`. It is committed ALONE after this section and run once, deterministically, on its fixed seeds plus one fresh seed. It reads the live stores and writes nothing but its record under `research/R-CL856-1-gate/`.

**Data.**

- Every line of `data/loop_state/bg_run.log` carrying *"feeds last hash-rate <date>"* is a sighting (T, N).
- LIVE sightings are those with T on or after 2026-10-19 and N not equal to the frozen artifact's newest hash-rate date (2026-08-24, read from b0bfc7f). Those excluded read the August file, not the producer.
- k = (date(T) - 1 day) - N, in days.
- The NEAR-MIDNIGHT subset is T's UTC hour below 6. That is `aux_feeds.RETRY_AFTER_S`, chosen a priori in 3.3.

**The statistic, as built elsewhere and only called.**

- K_s = `execution_delay.quantile_upper_bound(k over subset s, 0.90, 0.95)`.
- When subset s has fewer than `publication_lag.min_observations()` (29 at 0.90/0.95), it is UNMEASURED. Its K_s is then the subset's maximum k, named, never zero.
- **K = max(K_all, K_near).**

**The options replayed on every live sighting.** The read date at decision D* = date(T) - 1 is:

- O0: D* (as built);
- O1: D* - 1;
- R: D* - K.

A read is a VIOLATION when the read date is after N: the store did not hold it.

**Bars, fixed now.**

- **B1:** R's violation share is at most 0.10 on all live sightings AND on the near-midnight subset.
- **B2:** O0's violation share on the near-midnight subset is at least 0.90. The defect must reproduce on the real store, or the premise is wrong and nothing is adopted.

**Plants, on synthetic sightings only (R24).**

- **P1 red:** 40 sightings at k = 3. K must read at least 3, R's violations must be 0, and O0's violations must be 40 of 40.
- **P1 twin, green:** the same 40 at k = 0. K must read 0, and O0 must have no violations.
- **P2:** 10 sightings (below the floor). The subset must read UNMEASURED and K must equal their maximum.

Every plant must hold, or the run is VOID.

**Reported, not barred.**

- **Bootstrap stability.** 1,000 resamples of the live sightings per seed, on the fixed seeds 856 and 20261130 and the fresh run-day seed. The share of resamples whose K equals the point K is reported.
- **M2 at the adopted K.** aux_trend's positions moved and held log-return on BTC-USD.CC.

**Rule.**

- **ADOPT** R with the computed K iff the plants hold, B1 holds and B2 holds.
- If B2 fails, there is no ask: the defect did not reproduce.
- If B1 fails, the statistic does not protect, and nothing is adopted. A further K is NOT tried in the same act (R3).

**Simulation leg:** `scripts/mc_cl856_aux_availability.py` (R24 literal; plants P1 red, P1 twin green, P2; fixed seeds 856 and 20261130, a fresh seed).

## 5. Step 4 results, against the pre-registration at 6cef2510 (gate committed alone at ceadecff)

The record is kept whole: `research/R-CL856-1-gate/run_ceadecff.json`. It is one run, `--seed 20261130`.

**Plants: 3 of 3 hold.**

- P1 red: K = 3, R 0 violations, O0 40 of 40.
- P1 twin: K = 0, O0 0 violations.
- P2: UNMEASURED, K = 5, the maximum.

**Sightings.** 115 logged and 45 live (2026-10-29 to 2026-11-30, after excluding the 12 that read the August file). 30 are near-midnight (hour < 6).

**K.**

- K_all = 8, MEASURED.
- K_near = 7, MEASURED.
- **K = 8 days.**

**Violation shares (a read after the store's newest date).**

| option | all live | near-midnight |
|---|---|---|
| O0 (D, as built) | 0.867 | **0.833** |
| O1 (D - 1) | 0.378 | 0.333 |
| R (D - 8) | 0.000 | 0.000 |

**Bars.** B1 holds (R: 0.000 and 0.000). **B2 fails** (O0 near-midnight 0.833 against a bar of at least 0.90).

**Verdict by the registered rule: NO ASK. Nothing is adopted.** The rule reads *"If B2 fails, there is no ask: the defect did not reproduce."*

**What the failure is, stated without moving the bar (R3).**

- B2 was meant to catch a premise that does not hold on the real store. It was set at 0.90 from M1's first-hour reading (0 of 10 sightings carrying D), then applied to a six-hour subset.
- 5 of that subset's 30 sightings, all taken hours after midnight, carried D.
- So the bar measured my choice of subset as much as the defect. **That is a fault of the pre-registration, mine.** The step skipped: reading the subset's own k distribution before fixing a bar on it.
- The defect itself is not in doubt on this record: as built, aux_trend reads a date the store did not hold on 39 of 45 live sightings.
- It stays recorded as measured, not adopted. It is NOT re-scored in this act.

**Reported, not barred.**

- **Bootstrap, the share of 1,000 resamples giving K = 8:** 0.658 (seed 856) and 0.637 (seed 20261130).
  - **The fresh seed did not run as a third seed.** The run day, 20261130, is also a fixed seed, so it collapsed into one key.
  - That is a gate fault, recorded. With 45 sightings, K is not stable: about a third of resamples read another value.
- **M2 at K = 8**, aux_trend on BTC-USD.CC, 5,985 bars:

  | N | positions moved | held log-return, as built | held log-return, at K |
  |---|---|---|---|
  | 63 | 1,306 | +14.018 | +13.430 |
  | 126 | 722 | +11.245 | +11.062 |
  | 252 | 395 | +10.830 | +9.576 |

The sources the results lean on, by grade (from section 2; the abstract-only A sources are NOT USED):

| grade | source | what the result takes from it |
|---|---|---|
| B | S5, ALFRED (the St. Louis Fed documents its own archive; sells nothing) | the per-value release period: a value is read only from when it was in hand, the shape R-b records |
| E | S2, S3, the vendors' own APIs on 2026-11-30 | one more sighting each: hash-rate four days behind, TVL's point for today already present |
| C | S1, S4, the vendors' own pages | no release time, no delay, backfill of past timestamps: nothing to declare instead of measuring |

**Simulation leg:** `scripts/mc_cl856_aux_availability.py` (R24 literal; plants P1 red, P1 twin green, P2; fixed seeds 856 and 20261130; the fresh seed collapsed into a fixed one, see above).

**Agreement:**

- **The legs agree on the DEFECT.**
  - Our store: M1, and O0 violating on 0.867 of live sightings.
  - The sources: no vendor states a release time or a delay (S1, S3), so no declared same-day read is defensible.
  - The code: `_aux_at` reads D, at a SAME_CLOSE fill.
- **They DISAGREE on the cure's number.**
  - K = 8 rests on 45 sightings and holds in only about 0.64 of resamples.
  - The rule that would have adopted it failed on a bar I mis-set.

**Next, as a separate act.** A fresh pre-registration, fixed before any new data exists, with:

- B2 restated with its reason;
- a run on sightings logged AFTER this commit only (out of sample, no reused holdout);
- the gate's fresh seed kept distinct from its fixed ones.

Until a run adopts a K, aux_trend reads as built, and the defect stands, measured.

## 6. Step 4: pre-registration, run 2, out of sample (committed BEFORE its gate's run-2 form)

Routed by amos-assistant, 2026-11-30, after section 5's NO ASK: *"do the fresh out-of-sample pre-registration, with B2 restated and its reason given"*. This section changes nothing in sections 1 to 5 and does not re-score run 1.

**Data, out of sample.**

- Only sightings logged AFTER commit 41411a52 (2026-11-30, about 17:40Z) count. The gate reads its committer time from git and takes sightings with T strictly after it.
- Run 1's 45 sightings are excluded, so no holdout is reused.
- Every other definition is as in section 4, unchanged: LIVE, k, the near-midnight subset at hour < 6, K, the options, a violation, B1, and the plants.

**When it runs.**

- It runs once the near-midnight subset of NEW sightings reaches 29 (`publication_lag.min_observations()`).
- The measured rate is 30 near-midnight sightings over 32 days (2026-10-29 to 2026-11-30), about 0.94 a day. So 29 are due **about 2026-12-31**. Derived from data; the date is an estimate, not a bar.
- Run earlier, the gate prints NOT YET with the count, and it is not a run.

**B2, restated, with its reason.**

- B2 exists to refute the PREMISE, that as built aux_trend reads a hash-rate date the store did not hold. It does not grade the cure.
- The premise holds if O0 violates on MORE THAN HALF of the near-midnight subset: then a same-day read is wrong more often than right.
- **B2: O0's near-midnight violation share is above 0.50.** Chosen a priori from that reason.
- Run 1's 0.90 was fixed from a one-hour reading and applied to a six-hour subset (section 5). 0.50 is the premise's own line, not a value fitted to run 1's 0.833.
- It is applied to data not yet logged.

**B1 is unchanged:** R's violation share is at most 0.10, on all new sightings and on the near-midnight subset.

**Seeds.** The fixed seeds are 856 and 20261130. The fresh seed is passed as `--seed` and must differ from both; the gate refuses a fresh seed equal to a fixed one, which is the fault of run 1.

**Rule.** ADOPT R with run 2's K iff:

- the plants hold;
- B1 and the restated B2 hold;
- run 2's K is at most run 1's K + 2 days.

The last clause, chosen a priori, is one bootstrap step of run 1's instability. A K that moves further means the lag drifts, and nothing is adopted. A disagreement goes to the record, never to a third run in the same act.

**Simulation leg:** `scripts/mc_cl856_aux_availability.py` in its run-2 form (`--after-commit 41411a52`), committed ALONE after this section.

## 7. Provisional build of R-c (2026-12-02, session A9, worktree wt-A9)

Dispatched in batch B-2026-12-02b (Hussain, 2026-12-02: "all 14 with the four research ones built
provisionally"). Built under the 2026-12-01 re-ruling that no build waits on evidence or a ruling. The
read is HELD, so no verdict moves before run 2 (section 6, about 2026-12-31) and his word. Run 1's
registered rule said "NO ASK, nothing adopted" because B2 failed. B2 is the premise bar on O0. R's own
bar B1 held (0 violations), so the provisional build stands on B1, and the failure is carried, not
re-scored. **This note reads NOT READY on `tools/ask_readiness.py`** (R1: the re-fetch row S3 reads
PARTIAL). That is stated here and left for the ask, not cured in this act.

- **Built.** `adaptive_apex/series/aux_availability.py` is the one owner.
  - Kinds are SAME_CLOCK, PRIOR_CLOSE and PUBLISHED. A name not declared is UNDECLARED and is never
    read as known.
  - `declared_lag` takes the larger of the p90 95% upper bound over all sightings and over the
    near-midnight subset, using the `execution_delay.quantile_upper_bound` statistic and
    `publication_lag.min_observations` as its floor. Below the floor it gives the maximum, stated as
    UNMEASURED. With no sightings it gives no K.
  - `read_date` / `read_at` never read past the cut.
  - Sightings come from the vintage rows and the loop log, since 2026-10-19, less the frozen
    artifact's 2026-08-24 (`FROZEN_NEWEST`, the pre-registration's own exclusion).
- **Wiring.** `scripts/run_specifications.AUX_AVAILABILITY` is held False. When on, `r_aux_trend`
  reads through the owner, with K from `_aux_lag` (memoised on the two files' stat).
- **R-b.** `aux_feeds.newest_by_column` puts `newest_by_series` on every vintage row. This is LIVE,
  not held: it records and decides nothing. A lagging series can then no longer hide behind a fresh
  column's `newest`.
- **Measured on our stores** (live, read-only, 2026-12-02). There are 60 hash-rate sightings since
  2026-10-19. They give K = 63 with the frozen-artifact sightings and K = 7 without (48 sightings, 32
  near midnight, MEASURED), against run 1's K = 8 on 45. At D = 2026-12-02 the owner reads hash-rate
  dated at or before 2026-11-25.
- **What the mechanism does that the check does not require (R3).** The plant asks only that one rule
  stop reading an unheld date. The owner also declares every aux series' kind, so a new aux name is
  UNDECLARED and not silently at-or-before. K is re-measured from the store as sightings arrive (R-b),
  not fixed. Every K carries its own state, MEASURED or UNMEASURED.
- **Tests.** `tests/test_cl856_aux_availability.py`, 11 collected, 11 passed. On HEAD the owner did not
  exist, and the wiring and R-b plants failed (3 of 10) before they were wired. `tests/test_aux_feeds.py`
  is green.
- **Break-test (seven items).**
  - Reused holdout: K is read from fetch sightings, never from returns.
  - Hindsight labels: none, since a sighting is what the store held when it was logged.
  - Small N: the floor is the statistic's own (29), and 48 / 32 clear it.
  - Uncounted trials: one statistic and one exclusion. The exclusion is the pre-registration's, and K
    was computed with and without it, both shown.
  - Cost: none.
  - Settled rulings: CL-476's fill and CL-851's cut are unchanged, and F131's statistic is re-used.
  - Duplicate module: `publication_lag` (seconds, polled bars) is called, not copied.
  - The gate's own parser is left as committed (a gate is committed alone).
- **Not decided here.** Run 2 (section 6) still governs adoption. Flipping the flag is Hussain's.

**Agreement:** the code (rules chose their lookup by hand), the vault row (no availability stamp) and
the research (B: QuantConnect, custom data has no market hours; E: Fonseca, source stamps out of scope)
agree that the stamp must be declared, not inferred. They disagree on the size of K: run 1 measured 8,
and today's store gives 7. That is inside sampling, and run 2 is the out-of-sample reading.

## 8. Status of R-CL856-1: what is READY now, and what waits on run 2 (2026-12-02, session A9, on Hussain's word, addendum 1551)

**R1 cured by marking S3 NOT USED** (its row in section 2 says why). A live endpoint's newest value cannot
be quoted so that a checker re-reads it verbatim: every re-fetch reads a later value. The two claims that
leaned on S3 are restated here on what remains:

- "Our vendors state no release time (S1, S3)", in sections 2 and 5. This rests on S1 (C, the vendor's own
  chart page, which states a 24-hour estimate and no release time) and on the absence of any stated
  release in S4 (C, DefiLlama's adapter guide). It is unchanged in substance, and now carries one fewer
  source.
- "TVL's newest point is forming", in section 2. The evidence is now the re-fetch record itself: two reads
  of the same date (2026-11-30) gave two values, 35833664340 then 35823139093. Grade E, our own two
  observations. TVL's lag enters no K: R-c's K is the hash-rate sightings', and TVL's only reader,
  `xs_aux_momentum`, was retired by CL-575 (section 3.2).

**READY now (steps 1 to 3, and the provisional build):**

- **Option R-c, recommended in section 3.4.** Its break-test is in 3.3 and its run-1 plants in section 5:
  3 of 3 hold, and B1 holds, with R's violation share 0 of 45, and 0 of 30 near midnight.
- **Built PROVISIONAL at b9bfd4a0** (section 7, ledger addendum 1522). The owner is
  `series/aux_availability.py`. K is measured from the store: K = 7 days on 48 sightings, 2026-12-02.
- **R-b (`newest_by_series` on every vintage row) is LIVE**, because it decides nothing.

**What the ask is now:** may `r_aux_trend` read through the owner? That is, flip
`run_specifications.AUX_AVAILABILITY` to True.

**WAITS on run 2 (section 6, pre-registered at 35f2b871; due when the near-midnight subset of new
sightings reaches 29, about 2026-12-31 at the measured 0.94 a day):**

- **Adoption by the registered rule.** Run 1's rule read NO ASK, because B2 failed: O0's near-midnight
  violation share was 0.833, below the 0.90 bar. The note records that the bar was the
  pre-registration's own fault, and it was not re-scored. Run 2 restates B2 with its reason and runs out
  of sample.
- **What run 2 decides:** adopt R iff the plants, B1 and B2 hold and run 2's K is at most run 1's K + 2.
- **Until then the flag stays False and no aux_trend verdict moves.** A yes now would flip it ahead of
  run 2. The recommendation is to wait for run 2, because it cannot be hurried and costs only the time
  it takes.

**The defect stands measured either way.** aux_trend read a date the store did not hold on 39 of 45
run-1 sightings. The held flag means that defect still runs in the library backtest until the flip.

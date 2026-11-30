# R-CL856-1: when an aux value is KNOWABLE, and how the rules read it — the four steps

F14-VENDOR-FETCH-AND-TIME / CL-856. Session A10, worktree wt-A10, 2026-11-30. **Status: research. Nothing is built.**

**Four-step: step 1 of 4**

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

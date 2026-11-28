# R-CL845 — the non-major costs are never re-read (F10, session A8, 2026-11-18)

Research only, written under amos-assistant's HALT of 2026-11-18 ~16:20Z: no claim, no
commit and no close until it says go. G-B of `research/R-CL802-cost-relook.md` is the
parent, and this note builds on it.

## Route (R4)

**Claim.** `scripts/daemon_manager.py:192-193`: `"major_cost": (["scripts/measure_per_instrument_cost.py", ...
"--continuous", "--interval-seconds", "86400", "--majors-only"]`. The only standing reader of
Kraken books measures the three majors, so every other crypto cost on record is the
2026-10-01 or 2026-10-03 read.

- Step 1 (our own data) **answered**. Measured on the live store
  `data/health/per_instrument_cost.jsonl` (2026-11-18 ~16:30Z): 300 rows over 136 instruments;
  133 of them have exactly one run day; the minors' `run_on` values are 2026-10-01 (208 rows)
  and 2026-10-03 (56). Only BTC, ETH and SOL have rows after 10-03.
- Step 2 (docstring): `measure_per_instrument_cost.py` says *"The whole-target measurement
  stays on demand."* That is a statement of design, and it names no ruling.
- Step 6 (ledger): addendum 970 rules CL-439 option 3, the two-read rule, **for the majors
  only**. Addendum 978 item 5 *chose* `--majors-only` for the standing loop. No ruling makes the
  minors on-demand only, so widening re-opens no settled ruling.

## Differential

- **D1, cadence (the row):** the minors are never re-read, because the standing loop is pinned
  to the majors.
- **D2, width:** the reads exist but carry no usable band. 184 of 264 minor rows have
  `quoted_spread_width_bps` None, and the 80 positive ones have a median of 0.57 bps (3 samples
  1.0-1.2 s apart).
- **What separates them:** D2 makes a re-read band-less. D1 makes it absent. Fixing D1 alone
  refreshes the FIGURE: the fee tier per pair and the spread point. The relook of CL-802 still
  needs a band (D2) to fire. So D1 is real and independent, and D2 stays a named LEFTOVER of
  G-B (owner: the width measurement, addendum 485).

## Gap (R3)

**Missing:** a standing re-read of every targeted crypto pair's own Kraken book and per-pair
fee tier.

**Today, without it:** creation charges each minor from its newest read
(`cost_coverage.py:351`, `on >= prev.run_on`). That read is now 46-48 days old. A venue fee
change, or the account's tier change, reaches no minor until someone runs the measurer by
hand. Kraken's taker fee has doubled once before (STRATEGY_HISTORY §29/§30).

## Classification

- No money is moved, no order is placed, the universe and compliance are untouched, and no
  amendment is involved.
- No NEW number enters a decision path. The minors' charge already reads the newest measured
  row, by the 965 rule; only its date moves. This is not parked.
- **Surfaced, not resolved (S10):** a daily read now moves each minor's charge daily, from
  ONE read. The majors were ruled two-read (970); the minors were never asked.
  - PROVISIONAL default: as ruled, the newest read charges.
  - Recommendation: keep it. The fee is about 160 of the median 186 bps round trip, and the
    fee is exact per pair.
  - Break-test owed: the day-to-day spread churn per minor after a week of reads.

## Pre-mortem: "a month on, this failed. Why?"

1. **The rate limit.** A ~345-call cycle sharing the IP with the kappa collector, the
   regime loop and the live adapter's public reads is refused with 429.
   - Mitigations: a failed sample is a recorded failure and is never borrowed, and the
     majors are measured FIRST (see Design).
   - Measured evidence follows under Research.
2. **A kill mid-cycle.** Rows are appended only after the whole loop
   (`run_once`: `for r in rows: append_line`). A 7-minute cycle killed at minute 6 writes
   NOTHING, majors included; today's 9-call cycle hides this. **Fix in the build:** append
   each instrument's row as it is folded.
3. **Charge churn.** A thin book read once a day flips a minor's cost-door verdict between
   days. Mitigation: the S10 item above, measured after a week.
4. **Daily relooks.** CL-802's relook fires on a strictly later `measured_on`. Bounded:
   - at most one look per park per day;
   - the looks stop at the base's next re-ask (`relook_due`, `last_asked_date`);
   - dormant until D2, since a band needs a width.
5. **Universe drift.** `targeting_table.json` changes, and a pair stops being read silently.
   - The script re-reads TARGETS each cycle.
   - A pair Kraken does not list is ABSENT and printed, never priced.

## Research (graded, A/B/C/E, addendum 411)

| Source | Claim | Grade |
|---|---|---|
| Kraken support, "What are the API rate limits?" (support.kraken.com/articles/206548367) | *"calling the public endpoints at a frequency of 1 per second (or less) would remain within the rate limits"*; public endpoints other than Trades and OHLC are limited **by IP address** | B: the venue's own documentation; Kraken sells API trading access, and it has little interest in understating its own limit |
| docs.kraken.com spot-rest-ratelimits | The private counter: Starter max 15, decay 0.33/s; "all other calls" +1. Public endpoints are not named. TradeVolume's cost is not named | B, same seller |
| apis.io "Kraken · Rate Limits" | **Argues the other way:** public REST is a 20-point counter decaying at 0.50/s. If that is true, 1.2 s spacing (0.83/s) exhausts it after about 60 calls of a 345-call cycle | C: a third-party aggregator with no primary citation |
| **Our store (D, our own measurement)** | On 2026-10-01 the whole-target run read 103 instruments × 3 samples at `sample_interval_s` 1.0, and every row has `samples_taken` 3 (at least 309 Depth calls at about 1/s, with no lost sample) | **D: refutes the apis.io reading on our IP on that day** |

**Private side:** `venue_fee_measure.kraken_trade_volume` sends ONE TradeVolume call per cycle
with every pair comma-joined, so widening adds no private calls.

**Decision:** on B plus D, keep 1.2 s spacing.

## Reconciliation

- **Code** (what runs): the standing loop is majors-only, and the whole-target mode exists
  but is on demand only.
- **Vault and ledger** (what was ruled): 970 rules the majors. 978 *chose* majors-only and
  never said the minors should go stale. That is an unbuilt intent, not a ruling.
- **Research:** the rate is safe at 1/s.
- **Where they disagree, and why:** the docstring's "stays on demand" is a 2026-10-28 design
  choice, and it predates CL-802's need for re-measurement. It is a stale document, not a
  ruling.

## Design (for the build, after the go)

- **`daemon_manager.py` `major_cost`:**
  - drop `--majors-only`;
  - keep the loop name `major_cost`: renaming it moves the ghost pattern and the health
    rules, so that is a separate act, recorded as a LEFTOVER.
- **`run_once`, whole-target order MAJORS FIRST:** today they are appended last. A partial
  cycle then still feeds the ruled two-read.
- **`run_once`, append each instrument's folded row at once** (one `append_line` per row, as
  today, but inside the loop).
- **The docstring:** dated correction of "stays on demand".
- **Tests (plant and twin):**
  - the LOOPS args carry no `--majors-only` (plant: the current args);
  - the order puts the majors first;
  - a cycle killed after k instruments keeps k rows (plant: write-at-end loses all);
  - TradeVolume is called once per cycle.
- **No mc gate:** no figure, threshold or policy moves; the cadence of an existing ruled read
  changes.

## Agreement

**Agreement:** code, ledger and research agree that widening is safe and re-opens nothing.
They DISAGREE only on the rate limit (apis.io against Kraken). Our own 2026-10-01 store row
settles it for 1/s. The one open judgement, single-read charging of the minors, is surfaced
as an S10 provisional and not resolved here.

## Dated addition, 2026-11-18 (A8): the legs in the form tools/r24_conformance.py reads

The Research table above puts the source first. The same rows follow with the grade first, and nothing is added or changed:

| Grade | Source | What it carries here |
|---|---|---|
| B | Kraken support, "What are the API rate limits?" (support.kraken.com/articles/206548367) | public calls at 1/s or slower stay within the limit, and Depth is limited per IP. The seller's interest: Kraken sells API trading access |
| B | docs.kraken.com spot-rest-ratelimits | the private counter (Starter 15, decaying at 0.33/s); TradeVolume is one call a cycle |
| C | apis.io "Kraken · Rate Limits" | the other way: 0.5/s. Refuted on our IP by the D row |
| D | our store, `data/health/per_instrument_cost.jsonl`, measured 2026-11-18 (evidence@0ad8f004625f) | the 2026-10-01 run: 103 instruments × 3 samples at 1.0 s, `samples_taken` 3 on every row |

**Simulation leg: none run, by design.** Drill step 13 asks for a simulation where a figure, threshold or policy moves. Here none moves: the cadence of an existing ruled read changes. The plants and twins in `tests/test_cl845_cost_cadence.py` carry the proof.

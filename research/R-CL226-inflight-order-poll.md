# R-CL226 — the in-flight order poll, and the call counter it spends from

*CL-226, cluster F28-LIVE-PATH-RESIDUE. Session prod-c5, 2026-10-14, HEAD 4a86d82.
A clean restart: a session that crashed (prod-29) left an unverified build of this
row in the tree; Hussain ruled the crash residue not a base (relayed by prod-35,
confirmed in session) and it was preserved byte for byte with SHA-256 sums in the
session scratchpad before being overwritten. It was break-tested as a design (§4),
not built on.*

## 0. The gap (R3), named before the build

After a submit, nothing asked the venue about the order again.
`adaptive_apex/runtime/live_bot.py` `process_symbol` returns without a read on a
non-flat lifecycle, and `sync_order_into_lifecycle` was reached only from two
REPAIR paths — `_adopt_unknown`, and the reconcile's `LOOK_UP_ORDER`, which
`adaptive_apex/runtime/account_sync.py` proposes after `K_MISSES = 2` disagreeing
reconciles at `adaptive_apex/run_live_loop.py`'s `RECONCILE_EVERY_CYCLES = 12`
five-second cycles. So every fill reached the lifecycle as a reconcile
discrepancy and a QUARANTINE row, about two minutes late — the row's own quote of
`tests/test_f63_execution_delay.py`: *"`process_symbol` never syncs the entry in
flight; the fill reaches the lifecycle when a reconcile has disagreed twice and
repairs toward the venue (CL-71)"*.

**Scope, stated so it is not oversold:** `run_live_loop.py` constructs the bot with
`validate_only=True  # hard safety`, so in the runner as it stands nothing is sent
and nothing rests; the poll is inert there until that safety is lifted, which is
a governance act and not this build's. `run_live_bot.py` is one-shot (one
`process_symbol`, one reconcile, exit) and cannot follow an order at all.

## 1. Sources, graded

| Grade | Source | What it says, quoted where read | Use here |
|---|---|---|---|
| A | Kraken, docs.kraken.com "Spot REST Rate Limits" (read 2026-10-14) | Starter 15 / -0.33/s, Intermediate 20 / -0.5, Pro 20 / -1; *"Ledger/trade history calls increase the counter by 2. All other API calls increase this counter by 1"*; AddOrder/CancelOrder *"operate on a different limiter"*; *"Each API key's counter is separate"*; error *"EAPI:Rate limit exceeded"*, restricted for *"a few seconds"*, longer if calls continue | The venue's own description of the counter — grade A for claims about Kraken's behaviour (the estate's convention since F23) |
| A | Kraken support centre, article 206548367 (*"Last updated: October 1, 2026"*) | Standard 20 / -0.5, Higher Limits 20 / -1; *"Account history endpoints (Ledgers, TradesHistory, ClosedOrders)"* **+4**; *"Trading endpoints (AddOrder, CancelOrder, etc.)"* **0** | **Disagrees with the docs page (R4 a)** on tiers and on history cost. Neither shows the other stale; the model takes the tightest of each: ceiling 15, decay 0.33, ClosedOrders 4 |
| A | Kraken, docs.kraken.com API comparison | *"They share the same rate limit counter"* (REST, WebSocket, FIX); REST *"Not recommended for: latency-sensitive order entry or real-time market data"* | One counter per key across protocols: a model at the adapter's choke point is the whole counter for the one runner the CL-122 lock allows |
| A | Kraken, docs.kraken.com WebSocket v2 `executions` | *"The `executions` channel streams order status and execution events for this account"*; snapshot on subscribe | The push alternative exists. **The crash residue's docstring said this is "Kraken's own recommendation for order state" — the page says no such thing; that claim is not carried** |
| A | Bhide, Deolasee, Katkar, Panchbudhe, Ramamritham, Shenoy, "Adaptive Push-Pull: Disseminating Dynamic Web Data", IEEE Trans. Computers 51(6) 2002 (WWW10 2001), read from the WWW10 author copy | Pull: *"does not offer high fidelity when the data changes rapidly"*, and a spike that reverts between pulls *"will go undetected by a pull-based algorithm"*. Push: state *"is lost when the server fails"*. Hybrid: *"when pushes from the server stop, pulls come to its rescue"* | **The source that argues the other way**: pull alone is the lower-fidelity half. Reconciled in §2 |
| B | Freqtrade, `freqtrade/freqtradebot.py` `manage_open_orders` (develop branch, read 2026-10-14) | `order = self.exchange.fetch_order(open_order.order_id, trade.pair)` inside a loop over every open order of every open trade, each iteration; `internals.process_throttle_secs` *"Defaults to `5` seconds"*; its websocket use *"is limited to ohlcv data streams"* | A practitioner's own code doing exactly this design — per-order fetch, every 5 s loop. Open source, sells nothing directly; self-published and unmeasured, so it SHAPES (cadence, per-order read) and decides nothing |
| B | ccxt issues (2024, v4.1.86) on `watchOrders` | order status *"will get lost"* when the cache overflows; *"Kraken: Leaking order cancel updates when using watchOrders()"* | A stream can go silent without an error — a poll stays the backstop even after push is built |
| B | Coinbase Prime FIX docs; FIX Trading Community forum on recovery | after downtime, confirm all state by Order Status Request (H) or REST | Industry practice is push + per-order status request for recovery: the hybrid of the A source |
| C | ccxt blog "Stop polling" | marketing for streams | Not leaned on |

## 2. Reconciling the three sources

- **The code** ran no follow-up read: the reconcile was the only path, and it is a
  repair path (K_MISSES = 2), so a NORMAL fill was processed as a fault.
- **The vault** intended the reconcile as a backstop: CL-71's repair *"toward the
  venue"* is for a picture that disagrees, and CL-226's row names the two-minute
  lag as the harm (*"every normal fill is recorded as a discrepancy, which dilutes
  the reconcile ledger's signal"*).
- **The research** says pull alone is the low-fidelity half (Bhide et al.), and
  practice pairs push with pull. **Why the pull is nevertheless sufficient here, and
  not a compromise:** Bhide's undetected spike is a value that changes and REVERTS
  between pulls. An order's executed volume never reverts — Kraken's `vol_exec`
  only grows and a terminal status is final — so a later pull sees everything an
  earlier push would have shown, only later. The fidelity loss is bounded by the
  poll interval, which §4 measures. Push remains the latency upgrade (a LIMIT, §6).

## 3. Pre-registration (written before any design was simulated)

Recorded in the session scratchpad before the first run; reproduced:

- **D0 HEAD** — no poll. **D1 STATIC SHARE** — the residue's design, a fixed
  partition of the counter (decay 0.33 − 0.2 − 0.033, ceiling 15 − 7).
  **D2 LIVE COUNTER** — every private call charged to one model at the adapter's
  choke point; the poll spends only when level + cost ≤ limit − 8 (the rest of the
  cycle: dead-man 1, reconcile 2, one LOOK_UP repair 1 + 4). **D3** = D2 + the poll
  yields while a pending-unknown order exists. A-priori favourite: D3.
- Profiles: market (fill 0.90/tick), resting (0.15/tick), each with short ends,
  cancels and 10% lagged reads; **lost** = resting + 30% of submits lost after
  accept. The venue ENFORCES the counter with Kraken's own refusal.
- Invariants I1 lag p90 ≤ 20 s · I2 QUARANTINE ≤ 0.01 per fill · I3 0 refusals ·
  I4 0 stalled / undiscovered · I5 0 non-answers booked · I6 0 double exposure, every
  ERROR the ruled halt · I7 deterministic.
- **Decision rule: adopt the simplest design that holds I1–I7 on every profile; if
  none holds I3 under lost, record it and do not widen the bound.**

## 4. Measurement and simulation

**Own stores (measured, grade D, n = 2 — stated as tiny):** the live order journal
does not exist (`data/live/execution_delay.json`: `"rows": 0`, verdict
`WAITS_ON_EXECUTION` on both venues). The only real Kraken fills are the two GBP10
probes (`data/tester/probe_sell_leg.json`, `data/tester/probe2_sell_leg.json`):
both market orders carry `closetm == opentm` — filled in the instant they were
accepted — so the `market` profile's 0.90 per tick is conservative; and the
adapter's own record says both returned an EMPTY QueryOrders in the first seconds,
the window the non-answer guard exists for.

**The crash residue's design (D1), break-tested before the restart:** at its own
gate's settings it read GREEN. Under lost submits (resting, 30%) its venue counter
peaked at 22.65–24.9 against a ceiling of 15, with 137–760 over-limit calls and
621 ERROR ticks; the per-tick trace showed a poll on every tick. The cause is the
design, not a constant: a fixed partition cannot see a variable rate, and a lost
submit's lookups cost 6 (+4 inside the window) each. **Two HEAD defects found on
the way, each from HEAD's text:** `sync_order` built `"status":
self.get_order_status(order_id)` and `"fills": self.get_order_fills(order_id)` —
two QueryOrders (and two fallbacks) per sync — and `get_order_fills` read
`status["filled_quantity"]`, a KeyError on the PENDING_LOOKUP answer. The residue's
own comment that on HEAD a non-answer repair was *"written into the book and the
repair recorded APPLIED"* is **false on HEAD for Kraken** — it raised KeyError and
stayed quarantined; the booking appears only once the KeyError is fixed, so the
guard must land WITH the fix.

**The clean build's first run was RED** (`scripts/mc_cl226_inflight_poll.py
--quick`, 20 worlds × 120 ticks): on `lost`, D2 and D3 both had 4 rate-limit
refusals and booked non-answers. Traced, not argued: every booked non-answer came
from `_adopt_unknown`, because `find_order_by_client_id` found the order in the
OpenOrders/ClosedOrders listing and then read it AGAIN by QueryOrders, which inside
the window answered PENDING_LOOKUP for an order the listing had just shown; the
refusals fell on the dead-man and the reconcile after that lookup had spent up to
10. **Fixed at the cause:** the lookup normalizes the listing's own row (1, or
1 + 4, never a second read), and the adopt applies THAT answer instead of reading
the order again (a non-answer from any other adapter is read again and applied
only if it answers). HEAD's own arm on `lost` books non-answers too (I5) — the defect predates
the poll.

**After the fix, quick scale** (20 × 120; seed 20261014; run twice, identical):

| profile | design | lag p50/p90/max s | QUARANTINE/fill | wrong-picture share | stalled | refusals | counter peak |
|---|---|---|---|---|---|---|---|
| market | head | 110 / 165 / 210 | 3.375 | 0.613 | 11 | 0 | 8.0 |
| market | live | 0 / 5 / 15 | 0.0 | 0.014 | 0 | 0 | 9.75 |
| resting | head | 100 / 155 / 170 | 3.326 | 0.454 | 11 | 0 | 12.0 |
| resting | live | 0 / 5 / 25 | 0.0 | 0.019 | 0 | 0 | 10.0 |
| lost | head | 95 / 150 / 315 | 4.026 | 0.464 | 14 | 0 | 13.0 |
| lost | static | 0 / 5 / 15 | 0.0 | 0.017 | 0 | **1** | 14.1 |
| lost | live | 0 / 5 / 25 | 0.0 | 0.024 | 0 | 0 | 12.0 |

**D3's yield was MEASURED UNNECESSARY:** with the lookup fixed, D2 and D3 are
identical on every metric of every profile, so by the pre-registered rule the
simpler D2 is adopted and D3 stays in the gate as a design row so the finding
re-runs. **The reserve EARNS its place:** the `no_reserve` plant (D2 with reserve 0)
is refused for rate on all three profiles. Plants at this stage: `no_poll`, `book_only`,
`static_share`, `no_reserve`, `trust_one_read`, `double_query` — all six RED; §5
says what full scale changed.

## 5. Full scale

60 worlds × 240 ticks, seeds 20261014 and 20260930 fixed and 1014 fresh, each run
twice (I7). **Full scale found what quick scale did not, three times, and each is
recorded rather than tuned away:**

1. **Seed 20260930 was RED**: one refusal for rate on `lost`. Traced: no poll ran
   on those ticks; two client-id lookups (5 each) on top of the poll's decaying
   earlier spend, then `_adopt_unknown`'s follow-up `sync_order` — a THIRD read of
   an order the listing had just returned — was refused at 14.6 + 1. That read is
   CL-257's defect one step further, and the adopt now applies the lookup's own
   answer.
2. **A second guard was built on the same reading and MEASURED UNNECESSARY:** the
   lost-submit lookup deferring a tick when the counter could not afford it plus
   the reserve. Its plant (`no_defer`) stayed GREEN on all three seeds — the adopt
   fix alone removes the refusal — so by the pre-registered rule it was removed,
   leaving F23's lookup path untouched.
3. **`static_share` stopped discriminating** once the deferral existed (GREEN on two
   seeds). With the deferral gone it is reported as a design row (`static`), not a
   plant; its place is taken by `adopt_reread` — the guard that actually closed
   the refusal.

**Final** (same arena, production = `live`, all three seeds GREEN, 6 of 6 plants
RED, I7 holds):

| profile | design | lag p90 s (3 seeds) | QUARANTINE/fill | stalled | refusals | counter peak |
|---|---|---|---|---|---|---|
| market | head | 170 / 145 / 160 | 3.09 / 2.88 / 2.77 | 23 / 23 / 23 | 0 | 12.0 |
| market | live | 5 / 5 / 5 | 0 | 0 | 0 | 9.4–9.75 |
| resting | head | 160 / 155 / 155 | 4.61 / 5.72 / 4.34 | 49–52 | 0 | 12.0 |
| resting | live | 5 / 5 / 5 | 0 | 0 | 0 | 10.0 |
| lost | head | 155 / 155 / 155 | 4.17 / 4.44 / 4.27 | 50–54 | 0 | 13.0–14.35 |
| lost | live | 5 / 5 / 5 | 0 | 0 | 0 | 10.0 / **14.6** / 10.0 |

**The margin is thin and is stated, not hidden:** on seed 20260930 `lost` the
production counter peaked at 14.6 of 15 — inside the ceiling, with 0.4 to spare,
under a 30% lost-submit STRESS no live rate is claimed for. Plants: `no_poll`
(I1, I2, I4), `book_only` (I2, I4), `adopt_reread` (I3 on seed 20260930, and I4/I6
on all three — part of that breakage is the plant's own construction, a status
with its quantity removed), `no_reserve` (I3 on every profile), `trust_one_read`
(I5), `double_query` (I3). Ticks blocked on an unknown order per discovered fill:
HEAD 0.34–0.48, production 0.28–0.30 — the poll does not lengthen the pending
state. The ruled halt (three consecutive unfilled entries) fires 0–7 times per
profile in the production arm and every one is verified against the venue's own
records; HEAD never fires it because it never CONFIRMS an unfilled end — it
stalls instead (49–55 stalled entries).

## 6. Known gaps, carried

- **No push.** WebSocket v2 `executions` would cut the lag below one poll interval;
  the poll is the resilient half and stays the backstop when it is built.
- **The account's tier is not read.** The model takes the tightest documented tier;
  a higher tier only makes it conservative. A tier read would loosen it.
- **Kraken's two pages disagree** on tiers and on history cost; the tightest of each
  is modelled, and the disagreement is the finding, not resolved here.
- **The counter is modelled, not read.** Kraken returns no counter level; a call it
  counts and we do not is the model under-charging. Every endpoint the adapter
  calls is pinned to a documented cost by a test, and an unnamed endpoint is
  charged the highest documented cost.
- **Other brokers get no poll.** No other venue's counter is researched; the
  runner wires the poll only where a counter exists (R1: never a guessed budget).
- **The runner is validate-only**, so in production today the poll is inert (§0).
- **The simulation's rates are stresses, not frequencies**; n = 2 real fills.

**Agreement:** the three legs agree that a per-order pull, every cycle, within the
venue's documented call budget, closes the measured gap — the venue documents one
counter per key and a REST read per order (A); a practitioner's production code
does exactly this at the same 5 s cadence (B); our own two fills show market orders
fill instantly, so the lag is the bot's, not the venue's (D); and the simulation
shows HEAD at a p90 of 150–165 s with ~3–4 QUARANTINE rows per fill against the
adopted design's 5 s and none, with no refusal on any profile. They disagree on one
point, recorded and not resolved: the peer-reviewed comparison ranks pull as the
lower-fidelity half, and the estate has only the pull; §2 says why the loss is
bounded here (executed volume never reverts), and push is carried as a gap.

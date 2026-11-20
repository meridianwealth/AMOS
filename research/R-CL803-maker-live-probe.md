# R-CL803 — the post-only order's cancel and timeout: what a live order would settle, and what it cannot (F206, session A7, 2026-11-20)

*Cluster F206-MAKER-LIVE-PROBE, row CL-803, carrying register row Y07 `CP-POSTONLY`. Dispatched from batch B-7
("yes", 2026-11-19) as RESEARCH ONLY to station 3. Nothing is built here, no claim is held and no order was
sent. Read and measured at HEAD 0f9c5ee8. The earlier record stands: ledger addendum 476 (2026-10-01) and
`research/R-CL771-unowned-open-items.md` line 159.*

## Route (R4)

The claim, with its file and its quote. `adaptive_apex/execution/live_kraken_adapter.py`, `submit_order`:

    payload = {
        "pair": pair,
        "type": side,
        "ordertype": order_type,
        "volume": str(quantity),
    }

No `price` and no `oflags` is ever added to that payload. The adapter can name a limit order
(`"LIMIT": "limit"` in `_to_kraken_order_type`) and cannot send one, post-only or otherwise.

- **Step 1, our own cached data.** The one recorded window (`data/health/maker_fill_windows.jsonl` in the
  live tree, 231 book snapshots and 1,447 trades, 721 s, 2026-10-01) holds no order of ours. It answers
  fill, time-to-fill and markout to grade D, and section "Measured on our stores" below takes four more
  readings from it.
- **Step 2, the failing thing's own docstring.** `adaptive_apex/execution/maker_fill_replay.py`: *"A LOWER
  BOUND, and deliberately so"*, and *"Grade D by the estate's scale: our own simulation, not a measured
  fill."* The adapter's docstring lists what F23 added (client id, deadline, cancel by txid, the dead-man's
  switch) and names no limit price.
- **Step 3, the provenance and its scope.** Addendum 476: *"`cancel` and `timeout` behaviour cannot be
  replayed at all. They are properties of a live order, and `Y07`'s DoD names them. The row's QUESTION is
  answered; its METHOD is not performed."* The scope is one window, one day, one drift direction. By R4
  clause (c) that declared gap explains why no cancel or timeout figure exists and bounds nothing.
- **Step 4, who consumes the value.** Nobody, today. Every live sender sends a market order
  (`adaptive_apex/execution/live_order_router.py` lines 58 and 77, `"order_type": "MKT"`;
  `scripts/crypto_probe_run.py` lines 130, 140 and 157). The cost registry charges Kraken BTC-USD the taker
  rung, 80 bps a side. No decision path reads a maker rate, a fill rate or a timeout.
- **Step 5, the store that records what happened.** The probe store (`data/tester/probe_runs.jsonl`, 18
  rows, newest 2026-11-20) holds validate-only runs, outcome `UNARMED`. The two GBP 10 probes of 2026-09-03
  were market round trips. No resting order of ours has ever existed on any venue.
- **Step 6, the ledger.** Two entries bear on it, and they disagree (clause (a): the contradiction is the
  finding).
  - Addendum 476: maker pricing *"is worth roughly 40 bps a side and costs about 0.3"*.
  - The dated note under addendum 1065 (2026-11-11, "recommendation taken"): a live sub-day order is a
    marketable IOC and *"nothing ever rests on the book"*. Its break test (`research/R-CL521-tif.md`)
    states its own limit: *"Maker and taker fees are not modelled"* and *"Kraken's lower maker fee would
    favour limits; it is stated, not modelled."* Its measured penalty for resting on BTC is +1.6 to +16.6
    bps a decision. The fee it left out is 40 bps a side.
  - The GBP 7 an order authority has no entry of its own. It exists on the record only as addendum 476's
    *"Hussain's £7-per-order ratification stands and is UNSPENT"*. Its date, its count of orders and its
    wording are not recorded anywhere I could find (ledger grep for the figure: 476, and two later mentions
    that add no wording).

Step 7, external research, is the "Research" section.

## Differential

| Candidate gap | What it predicts | Evidence |
|---|---|---|
| (a) only a measurement is missing: place the order, log the result | the order can be sent today | REFUTED. The payload above carries no price and no post flag |
| (b) the order PATH is missing, and the measurement follows from it | no limit order can be sent, and nothing tests one | SUPPORTED. `grep oflags adaptive_apex` finds one comment; no test sends `LIMIT` to the Kraken adapter |
| (c) the CONSUMER is missing: no live decision may rest an order | a measured cancel and timeout would change no decision | SUPPORTED, and separate from (b). The 2026-11-11 ruling is IOC, and its reopening route names EURUSD and a paper account only |

(b) and (c) are both true. (b) is engineering. (c) is a ruling's scope, and it is why this row's worth
cannot be decided by engineering alone.

## Gap (R3)

**What is missing.** A way to send, watch, expire and cancel a resting post-only limit order on Kraken, and
a record of what the venue answers at each of those four moments.

**What the system does today in its absence.**
- It pays the taker rung, 80 bps a side, on every Kraken order, and has no route to the 40 bps maker rung.
- A caller that asked for `LIMIT` would send `ordertype=limit` with no price. The venue would refuse it.
- A caller that asked for any order type the map does not know would send a MARKET order:
  `_to_kraken_order_type` ends `.get(order_type.upper(), "market")`. No caller reaches this today. It is a
  silent default inside this row's own function, and the build owes its removal.
- `_wait_closed` in the probe script reads `CANCELED` and `FILLED`; nothing anywhere reads `EXPIRED` as an
  outcome of an order we expected to rest.

**What the mechanism does that the check does not require.** The row's check is "cancel and timeout are
measured". A path built only to turn that green would place one order and log two fields. The mechanism the
gap needs also refuses an unknown order type, sends a price on the venue's tick, reads the maker flag of a
fill, prices the rate-counter cost of a cancel by the order's age, and types the venue's
accepted-then-cancelled answer so that a caller does not read it as a submit failure.

## Classification

**HALT class, twice.** A live resting order is a venue order and it spends money. A maker rate, a fill rate
or a timeout entering any decision path is a new number in a decision path. Both park for the sitting. The
row says so itself: *"authority ratified; the order itself is HALT class venue order"*.

Inside the delegation: the adapter path with its tests, a validate-only call (no order is placed; the
weekly probe already makes one), and more recorded windows from public endpoints.

## Pre-mortem

Assume the probe ran and the row closed, and a month later it is judged a failure. The likely reasons:

1. **Five orders were read as a rate.** Zero cancel-race losses in five orders is consistent, at 95%, with
   a true rate up to 45% (section "Simulation and break-test").
2. **The probe measured a deterministic fact on the wrong venue surface.** The REST and WebSocket v2
   documents differ (a 2 s against a 500 ms minimum deadline), and Kraken's Futures pages answer questions
   its Spot pages leave silent.
3. **The probe tripped the rate counter.** A crossing post-only order costs 9 points and a cancel inside
   5 s costs 8, against a threshold of 60 at the Starter tier.
4. **Nothing consumed the answer.** The path was built, the facts recorded, and every live order stayed a
   market order under the IOC ruling.
5. **The authority was narrower than its one-line mention.** GBP 7 an order, for how many orders, on which
   pair, is not on the record.

## Research (graded)

Two research legs ran on 2026-11-20. Every quote below was relayed by a fetch tool that cuts a quote at
about 120 characters; a quote is to be re-read at its URL before it is pinned in a test.

| Grade | Source | What it says, and its scope |
|---|---|---|
| A | Lo, MacKinlay & Zhang 2002, "Econometric models of limit-order executions", JFE 65 (abstract only, the author's MIT page) | *"hypothetical limit-order executions, constructed either theoretically from first-passage times or empirically from transactions data, are very poor proxies for actual limit-order executions."* US equities, 1990s. The abstract does not say which way the error runs. **Argues against the replay** |
| A | Handa & Schwartz 1996, "Limit Order Trading", J. Finance (working-paper abstract) | *"limit order returns conditional on non-execution are lower."* Dow stocks, 1988. The orders that do not fill are the costly ones |
| A | Cho & Nelling 2000, FAJ (abstract) | *"the longer a limit order is outstanding, the less likely it is to be executed."* NYSE TORQ, real orders |
| A | Hasbrouck & Saar 2009, J. Financial Markets (abstract) | *"over one-third of nonmarketable limit orders are cancelled within two seconds."* Nasdaq INET. The queue ahead drains by cancels as well as trades, so a replay that advances only on trades under-counts fills. **Argues the replay is conservative** |
| A | Aquilina, Budish & O'Neill 2022, QJE (abstract) | *"in limit order book data you cannot see the losers, so you cannot directly see the races."* LSE, 2015. A failed cancel is invisible on a public tape |
| A | Albers et al. 2025, "The good, the bad, and latency", Quantitative Finance 25(6) (abstract) | the book at send time is not the book at arrival, and the difference is adversely selected. Taker orders, Bybit and Binance |
| B | Albers, Cucuringu, Howison & Shestopaloff, "The Market Maker's Dilemma", arXiv 2502.18625v2 (academic preprint; nothing sold) | 232,897 minimum-sized live maker orders, Binance BTC perpetual, 2024. *"a negative correlation between maker fill likelihood and post-fill returns"*; a synthetic order *"cannot guarantee that a fill is realizable in the real world"*; its footnote concedes such inference *"may be possible with a reasonable degree of accuracy"* |
| B | hftbacktest documentation, "Order Fill" (open-source project documenting its own simulator) | a back-of-queue model advanced only by trades is *"the most conservative model in terms of the chance of fill in the queue"*; and *"you must test it in a live market with real market participants"* |
| B | Kraken REST AddOrder, docs.kraken.com (Kraken documents its own API; it sells trading) | `oflags`: *"post post-only order (available when ordertype = limit)"*. `expiretm`: *"+<n> = expire <n> seconds from now, minimum 5 seconds"*, with `timeinforce` GTD. `deadline`: min now + 2 s, max now + 60 s. SILENT on GTD together with `post`, and on what `validate` checks |
| B | Kraken support article 360045239571, trading rate limits (same interest) | *"Rejected post only orders are initially accepted but subsequently automatically cancelled, the placing does incur a 1 point penalty and the cancellation does incur an 8 point penalty (for a total of 9 points)."* |
| B | Kraken spot rate-limit guide (same interest) | cancel penalty by the order's age: +8 under 5 s, +6 under 10 s, +5 under 15 s, +4 under 45 s, +2 under 90 s, +1 under 300 s. Threshold per pair: Starter 60, Intermediate 125, Pro 180 |
| B | Kraken REST CancelOrder and ClosedOrders (same interest) | `count`: *"Number of orders cancelled"*; `pending`: *"If true, orders are pending cancellation"*. Status values open, closed, canceled, expired. SILENT on a cancel that loses to a fill, and on the reason string for an expiry or a crossing post-only order |
| B | Kraken Exchange Trading Rules and Pro fee page (same interest; read 2026-11-20) | *"A client can ensure that a maker fee is applied by placing limit orders as post-only."* Bottom tier 0.40% maker, 0.80% taker. Live `AssetPairs`: XBTUSD `ordermin` 0.00006, `costmin` 0.5, tick 0.1 |
| C | hftbacktest discussion 75 (one user, Binance futures) | *"about 20% more trades being simulated in backtester when compared to live trading."* Not leaned on |
| C | ccxt issues 22450, 22521, 18387 (client-library bugs, fixed) | client-side post-only handling was wrong twice. Not venue behaviour. Not leaned on |
| E | the status and reason Kraken Spot returns for a post-only order that would match; whether GTD expiry combines with `post`; what `CancelOrder` answers for an order that has just filled | no source read answers any of the three. Each is a fact about the venue, settled by one order |
| E | "post at the touch for T seconds, then take" as a policy for a Kraken order, against IOC, WITH fees | not among the three options R-CL521-tif broke; pre-register before it is argued |

Not read, and cited nowhere above as read: Perold 1988 and Moallemi & Yuan (paywalled), Harris & Hasbrouck
1996 beyond its abstract's first clause. No source compares a replay with live resting orders on any crypto
spot venue.

## Reconciliation

- **Code against the vault.** The register row Y07 reads OPEN-NOT-BLOCKING with *"£7/order is ratified and
  unspent"*. The code has no path that could spend it. Cause: unbuilt intent.
- **The ledger against itself.** Addendum 476 prices maker at a 40 bps saving; the 2026-11-11 ruling keeps
  every live order off the book, on a break test that left fees out by its own statement. Cause: the two
  measurements asked different questions (reachability of the maker fee; time-in-force of a sub-day order
  at venue-neutral cost). Neither is wrong. Together they leave the Kraken case, where the fee gap is
  larger than the measured resting penalty, not decided by either.
- **Research against the replay.** Lo, MacKinlay and Zhang call a transactions-built hypothetical order a
  very poor proxy; the back-of-queue rule is the conservative one by the simulator's own documentation, and
  cancels ahead make it more so. Cause of the disagreement: the replay is conservative on QUEUE POSITION
  and silent on LATENCY, and the literature's optimism bias comes from latency. Our window's own
  "cross" reading below puts a size on that: 4 to 6% of posts at a 0.5 s send delay.
- **Research against the row.** The row asks for cancel and timeout "measured". The research splits that
  into venue FACTS (what is returned) and RATES (how often). One order settles a fact. No affordable number
  of orders settles a rate.

## Measured on our stores (2026-11-20, the live tree's `data/health/maker_fill_windows.jsonl`)

`research/measure_cl803_cancel_timeout.py` drives `maker_fill_replay.replay_resting_order` unchanged. The
figures are derived from data: the one window addendum 476 recorded, drift -16.919 bps, snapshots a median
3.11 s apart. Fees are the registry's bottom Kraken rung, taker 80.0 and maker 40.0 bps
(`adaptive_apex/execution/cost_registry.py`, `from_volume=0.0`, measured 2026-09-26; the venue's page read
the same on 2026-11-20). Grade D.

| Horizon T | Side | Attempts | Timeout rate | Runaway of the unfilled, mean (max), bps | Fills inside 2 s after T | Take now, bps | Post, then take at T, bps |
|---|---|---|---|---|---|---|---|
| 30 s | BUY | 221 | 21.3% | 3.37 (7.63) | 0 | 80.06 | 49.18 |
| 30 s | SELL | 221 | 26.7% | 2.98 (8.35) | 2 | 80.06 | 51.44 |
| 60 s | BUY | 212 | 14.6% | 2.99 (7.80) | 1 | 80.06 | 46.23 |
| 60 s | SELL | 212 | 17.9% | 3.95 (11.37) | 0 | 80.06 | 47.83 |
| 120 s | BUY | 192 | 6.3% | 5.51 (11.50) | 0 | 80.06 | 42.79 |
| 120 s | SELL | 192 | 16.7% | 5.53 (9.55) | 0 | 80.06 | 47.54 |
| 300 s | BUY | 135 | 0.0% | none | 0 | 80.06 | 39.94 |
| 300 s | SELL | 135 | 14.8% | 10.17 (17.02) | 0 | 80.06 | 47.38 |

Posts whose level the tape traded through before the order could arrive, by send delay: 0.25 s, 1.7 to
3.5%; 0.5 s, 4.3 to 6.1%; 1 s, 8.7 to 9.1%; 2 s, 16.0 to 16.5% (231 posts a side).

What the table shows, and its limits:
- The cost of the orders that did NOT fill is small beside the fee gap. The unfilled order had run away by
  3 to 10 bps at its timeout; taking then costs that plus the taker fee, and the blended cost is 40 to 51
  bps a side against 80.
- SELL in a falling window is the adverse case (14.8% never filled in 300 s). BUY is the flattered one.
- The cancel race is rare at a fixed timeout on this window: at most 2 of 59 unfilled attempts.
- One window. The runaway is read at the next snapshot, up to 3 s late. The "cross" reading is a proxy.

## Simulation and break-test

**Simulation leg.** The measurement above is the simulation: a counterfactual replay on recorded data, the
same construction as addendum 476, extended to the unfilled orders. No figure, threshold or policy moves in
this note, so no `scripts/mc_` gate is owed yet. The build owes one before any of these figures is used
(step 13), with a plant in which the unfilled orders run away far enough to cost more than the fee gap.

**How many orders a rate needs.** With zero events in n independent orders, the exact 95% upper bound on
the event rate is 1 - 0.05^(1/n) (derived, from (1 - p)^n = 0.05): n = 1, 95%; n = 3, 63%; n = 5, 45%;
n = 10, 26%; n = 30, 9.5%. Orders placed in one session share a market state and are not independent, so
these are the generous reading. Albers et al. used 232,897 live orders for their rates.

**Break-test of the proposal "a small live probe measures cancel and timeout".**

| Check | Reading |
|---|---|
| reused holdout | none: no strategy is judged |
| hindsight labels | the replay's horizon is chosen after the data exists (476 says so); the probe's four acts must be written down before the first order |
| small N per cell | BREAKS for rates, as above. Holds for venue facts |
| uncounted trials | 476 took three attempts at the taker-flag question and counted them; this note's script was run once |
| cost differences | the probe's own cost is the maker fee on at most one filled order and its unwind; three of the four acts below need no fill |
| a settled ruling it re-opens | the 2026-11-11 IOC ruling. The probe does not re-open it: a probe is an experiment and sends no strategy order. USING its result would re-open it, and that is a separate act with its own four steps |
| an existing module it duplicates | none found for a resting order. `scripts/crypto_probe_run.py` and `scripts/weekly_probe.py` are the seam: the preflight, the live-root anchor, the kill-switch read and the record already exist there |

**What survives the break-test.** A probe scoped to FACTS, in four acts, each written down before it runs:

1. A post-only limit far below the bid with a GTD expiry, left to expire. Answers: does GTD combine with
   `post`; the status and reason of an expiry. No fill is expected; 1 rate point.
2. The same order without an expiry, cancelled after 300 s. Answers: `count`, `pending`, the reason of a
   user cancel. No fill is expected; 1 point.
3. A post-only limit priced to match on arrival. Answers: the accepted-then-cancelled sequence and its
   reason string. No fill by the venue's own rule; 9 points.
4. A post-only limit at the touch, left to fill or to its timeout. Answers: the maker flag and the fee on a
   real fill. This is the only act that spends money.

The rates (timeout, runaway, race, cross) stay with the replay, on more windows, a rising one first. That
costs wall time only.

**Dropped.** "Place a few orders and report a cancel-race rate" cannot be made honest at any size the
authority covers, and is dropped.

**Agreement:** the code, the ledger and the research agree that fill, time-to-fill and markout are
answered only as a replay, that the replay is conservative on queue position, and that maker pricing is
worth far more than the measured cost of resting. They DISAGREE in two places. First, the literature says
a transactions-built replay is a poor proxy for a real order, and our own record treats it as a lower
bound; the gap between them is latency, which the replay does not carry and which our window puts at 4 to
6% of posts at half a second. Second, addendum 476 says maker pricing is reachable and worth 40 bps, and
the 2026-11-11 ruling keeps every live order off the book on a test that excluded fees. Neither
disagreement is settled by a handful of live orders. What a handful settles is the venue's own answers,
which Kraken's documents leave silent in three places.

## Options, for the row's owner

1. **Build the path, probe the facts, extend the replay** (recommended). The adapter gains a priced
   post-only limit with an optional GTD expiry and refuses an unknown order type; the probe script gains
   the four acts, validate-only until armed; two more public windows are recorded. The four live acts wait
   for Hussain's word, with the authority's wording put on the record first.
2. **Replay only.** Record more windows, send nothing. Free, and it leaves the three silent venue facts
   and the unsendable limit order as they are.
3. **Close the row as answered by 476.** Not honest: the row's own DoD names cancel and timeout, and the
   path cannot send the order the authority was given for.

Owed to Hussain through amos-assistant, each after its own four steps and none asked by this note: the
recorded wording of the GBP 7 authority; the go for acts 1 to 4; and whether the Kraken case of the IOC
ruling is to be re-tested with fees.

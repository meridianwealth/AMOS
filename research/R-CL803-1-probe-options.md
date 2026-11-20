# R-CL803-1 — may a live post-only probe run, and in what shape. STEP 1: each option broken alone on our stores (F206, session A7, 2026-11-20)

*The four steps, in order, one commit each. This commit is step 1 only: every candidate option broken on its
own, measured on our stores. No source is quoted here (step 2), no recommendation is made (step 3) and
nothing is pre-registered or simulated (step 4). Nothing is asked of Hussain by this commit. The earlier
note is `research/R-CL803-maker-live-probe.md`; the build is 4b25b213; the record is ledger addendum 1372.*

**Four-step: step 4 of 4** (done 2026-11-20: pre-registration f51b764c, gate 5be7ff2a with harness fixes 90d93d46 and be14db76, results in section 105. The step-3 marker stood here until this commit, at A6's word.)

## The question

A live resting order on Kraken is a venue order and spends money, so it is Hussain's. The question to be
put to him is whether a live post-only probe runs, and which one. The options below are every shape named
so far. An option added later goes back through this step in its own commit.

## A correction of my own, found by this step

`research/R-CL803-maker-live-probe.md` says a rate *"cannot be made honest at any size the authority
covers"*, and ledger addendum 1372 says *"No affordable number settles a RATE"*. **The second sentence is
wrong as written, and the first rests on a count nobody has recorded.** Measured below: a rate probe of 49
to 196 orders of GBP 7 costs GBP 3.50 to GBP 13.99 in fees. That is affordable. What a rate probe costs is
venue orders (49 to 196 of them), hours of resting time, and independence between orders, and the GBP 7
authority's number of orders is not on the record. The step skipped was step 10 of the drill: I argued the
cost of a rate from a bound and did not compute it. A dated note under addendum 1372 carries this
correction.

## Measured (derived from data, 2026-11-20; `research/measure_cl803_probe_options.py`)

Stores, read-only, in the live tree: `data/cache/BTC-USD_CC_15m.csv` (323,625 closes, 2017-08-17 to
2026-11-15) and `data/tester/probe_runs.jsonl` (19 validate-only rows, 2026-10-17 to 2026-11-20). Fees are
the registry's bottom Kraken rung, taker 80 and maker 40 bps (`adaptive_apex/execution/cost_registry.py`,
measured 2026-09-26). The order size is the GBP 7 addendum 476 names. `ordermin` 0.00006 BTC is Kraken's
AssetPairs answer for XBTGBP as served 2026-11-20.

**How often a resting order d percent from the touch is reached.** Close-to-close moves, so a spike that
came back inside the bar is not seen: each figure is a FLOOR on the reach rate.

| Distance d | 15 minutes, whole store | 30 minutes, whole store | 15 minutes, last two years | 30 minutes, last two years |
|---|---|---|---|---|
| 0.5% | 4.85% | 8.28% | 2.16% | 4.60% |
| 1% | 1.30% | 2.69% | 0.31% | 0.96% |
| 2% | 0.24% | 0.58% | 0.024% | 0.10% |
| 3% | 0.074% | 0.20% | 0.0071% | 0.019% |
| 5% | 0.012% | 0.036% | 0 of 70,079 | 0.0029% |

Drops are shown; rises are within a fifth of them at every cell. Worst 15-minute drop: 13.17% in the whole
store, 4.49% in the last two years.

**The book and the account.** Cash GBP 48.65 on all 19 rows. BTC-GBP spread: median 0.5 bps, maximum 2.8
bps. Last ask GBP 47,100.4, so GBP 7 is 0.00014862 BTC, the venue minimum is GBP 2.83, and the adapter's
0.001 BTC cap is GBP 47.10.

**Money, per GBP 7 order.** Maker fee 2.8p. Taker fee 5.6p. A maker fill unwound by a taker order 8.4p. A
taker fill unwound by a taker order 11.2p. Each plus the move while the position is held.

**Orders a rate needs** (normal approximation, n = 1.96² p(1 − p) / w², chosen a priori as the usual 95%
form; fees assume 85% of orders fill, the 60-second figure of addendum 476, and a taker unwind):

| True rate | Half-width wanted | Orders | Fees | Notional passed through |
|---|---|---|---|---|
| 5% | ±10 points | 19 | GBP 1.36 | GBP 113 |
| 5% | ±5 points | 73 | GBP 5.21 | GBP 434 |
| 15% | ±10 points | 49 | GBP 3.50 | GBP 292 |
| 15% | ±5 points | 196 | GBP 13.99 | GBP 1,166 |

Zero events in n independent orders bounds the rate at 1 − 0.05^(1/n) (derived): n = 4, 53%; n = 5, 45%;
n = 30, 9.5%; n = 60, 4.9%.

From the earlier note, the same recorded window (2026-10-01, grade D): a post at the touch fills 82 to 85%
inside 60 seconds; its level is traded through before arrival on 4 to 6% of posts at a 0.5 second send
delay and 16% at 2 seconds.

## Each option, broken alone

**O1. No live order. Replay only.**
- What it leaves unknown: the three venue answers Kraken's pages do not state (the reason of a post-only
  order that would match; whether GTD combines with the post flag; what CancelOrder returns when it loses
  to a fill). The adapter's new path (4b25b213) is then first exercised by whichever strategy order uses
  it first.
- Break on the stores: the probe store holds 19 validate-only rows and no resting order; validate-only
  cannot answer any of the three, because Kraken does not say what validation checks. So O1 leaves the row
  CL-803 open for good, by the row's own wording.
- Cost: none. Venue orders: none.

**O2. Three acts that should not fill.** A post-only limit far from the touch left to expire; the same
cancelled after 300 seconds; a post-only limit priced to match on arrival.
- Break 1, the far order is reached. At 2% from the touch and up to 15 minutes of resting, the floor is
  0.24% of bars on the whole store and 0.024% on the last two years. At 5% it is 0.012% and none in two
  years. A reached order fills as maker for 2.8p and leaves GBP 7 of BTC to unwind (8.4p round trip, plus
  the move). So "should not fill" is a rate, not a guarantee, and the distance is a parameter with a
  measured trade: at 5% the worst two-year 15-minute drop (4.49%) does not reach it.
- Break 2, the matching order fills. If the post flag were ignored, the order would fill as taker: 5.6p,
  and 11.2p with its unwind. Nothing on our stores says the flag is honoured for this account; that is one
  of the facts the act exists to learn.
- Break 3, a resting order outlives its process. A cancel-after-300-seconds act that dies at second 10
  leaves a GTC order on the book. The adapter has the dead-man's switch (`cancel_all_orders_after`), which
  cancels ALL the account's orders, and no live strategy order rests today, so it is usable; a GTD expiry
  on the same order is a second backstop, if GTD combines with post, which is unknown until act 1 answers.
- Break 4, the rate counter. Worst case 1 + 1 + 9 = 11 points on the pair, against the tightest published
  threshold of 60. Holds. The REST call counter is the tighter one: the adapter's own model takes the
  tightest tier, ceiling 15 with decay 0.33 a second, and a status poll costs 1, so polling must be spaced.
- What it leaves unknown: the maker flag and the fee of a real fill.
- Cost: expected pence. Venue orders: 3.

**O3. O2 plus one order at the touch, left to fill or to a stated timeout.**
- Carries every break of O2.
- Break 5, the at-touch order's outcome is not controllable. On the recorded window it fills 82 to 85% of
  the time in 60 seconds, so one order most likely shows a maker fill and does NOT show a timeout; a
  second window in a rising market has never been recorded.
- Break 6, the fill leaves a position. GBP 7 of BTC must be unwound: 8.4p with a taker order, and the
  2026-09-03 probes recorded the stranding hazard this estate already handles by three sell attempts and a
  loud record.
- Break 7, the pair. The account's cash is GBP and the recorded window is BTC-USD. BTC-GBP's spread is a
  median 0.5 bps against 0.012 bps measured on BTC-USD in addendum 476, so the 476 fill figures do not
  transfer to BTC-GBP without their own window.
- Cost: under 12p. Venue orders: 4, and up to 2 more to unwind.

**O4. A rate probe: N orders at the touch.**
- Break 8, the count. ±10 points on a 15% timeout rate needs 49 orders; ±5 points needs 196. Fees are GBP
  3.50 and GBP 13.99: affordable. The authority's number of orders is not recorded anywhere.
- Break 9, independence. Orders minutes apart in one session share one market state. Addendum 476's one
  window drifted 16.9 bps and its two sides read 14.6% and 17.9% timeouts at 60 seconds; a rate from one
  session is a rate for that session.
- Break 10, the rate counter and time. 196 orders, each cancelled or filled inside 60 seconds, cost up to
  1 + 4 points each when cancelled between 15 and 45 seconds; the tightest tier decays 1 point a second, so
  the pace is bounded by resting time, not by the counter: about 3.3 hours at one a minute.
- Break 11, cash. Each filled order must be unwound before the next, or GBP 48.65 holds six.
- Cost: GBP 3.50 to GBP 14 in fees. Venue orders: 49 to 196, plus an unwind for each fill.

**O5. A rate from more replay windows, no order.**
- Break 12, it is the method the literature calls a poor proxy for a real order, and it carries no
  latency. It cannot be checked against a real order while none exists.
- Break 13, it cannot see a cancel that lost to a fill at all.
- Cost: wall time only. Venue orders: none.

## What step 1 leaves for the later steps

- Step 2 owes every source in full text. The earlier note read most of its literature at abstract depth;
  each is re-read in full or marked NOT USED.
- The distance of a far order, the timeout of the at-touch order, the backstop, and the pair are
  parameters that step 3 must fix with their basis.
- O3 and O4 are not exclusive: O4's first orders are O3's fourth act repeated.

---

# STEP 2 — every source in full text, graded (added 2026-11-20, its own commit)

*Read on 2026-11-20 by a research leg briefed for full text only. No recommendation is made here: that is
step 3. Three limits apply to every row. Each quote was relayed by a fetch tool that returns at most about
125 characters at a time, so a longer sentence was joined from pieces and must be re-read at its URL before
it is pinned in a test. No PDF could be rendered, so every PDF-only source is NOT USED. Replication was
verified for no source, so no row is graded above what was actually checked.*

## Sources used

| Grade | Source (all FULL TEXT) | What it says | Scope, and what it does not say |
|---|---|---|---|
| B | Kraken REST AddOrder, `oflags` (Kraken documents its own venue; it sells trading). docs.kraken.com/api/docs/rest-api/add-order | "`post` post-only order (available when ordertype = limit)" | Spot REST. SILENT on what a post-only order that would match returns, and on `post` with GTD |
| B | Same page, `timeinforce` and `expiretm` | "GTD (good-'til-date), if specified, must coincide with a desired `expiretm`." and "`+<n>` = expire `<n>` seconds from now, minimum 5 seconds" | The 5-second minimum is stated for the relative form only |
| B | Same page, `validate` | "If set to `true` the order will be validated only, it will not trade in the matching engine." | SILENT on which checks validation performs |
| B | Kraken spot rate-limit guide. docs.kraken.com/api/docs/guides/spot-ratelimits | "Fixed count: this is always applied on receipt of the transaction (even if the transaction fails validation)." Cancel by the order's age: +8 under 5 s, +6 under 10 s, +5 under 15 s, +4 under 45 s, +2 under 90 s, +1 under 300 s. Threshold and decay: Starter 60 and 1 a second, Intermediate 125 and 2.34, Pro 180 and 3.75 | No column for an order older than 300 s: a zero charge there is an inference. SILENT on a GTD expiry's charge |
| B | Kraken support article 360045239571, Note 5 | "Rejected post only orders are initially accepted but subsequently automatically cancelled, the placing does incur a 1 point penalty and the cancellation does incur an 8 point penalty (for a total of 9 points)." | The article's penalty chart is an image and was not read |
| B | Kraken REST CancelOrder, Get Closed Orders, Query Orders Info | `count` "Number of orders cancelled"; `pending` "If true, orders are pending cancellation"; statuses pending, open, closed, canceled, expired; `reason` "Additional info on status (if any)" | No value of `reason` is listed anywhere. SILENT on a cancel of an order that has just filled |
| B | Kraken REST CancelAllOrdersAfter | "...will start a countdown timer which will cancel *all* client orders when the timer expires." and "The recommended use is to make a call every 15 to 30 seconds, providing a timeout of 60 seconds." | Whole account, no per-order scope. SILENT on whether its cancels carry the age penalty |
| B | Kraken Exchange Trading Rules. kraken.com/legal/exchangetradingrules | "A post-only order will not execute if the limit price matches against the buy or sell side of the order book immediately." "The order will be cancelled in this scenario." "If multiple Orders share the same price, priority is given to the earliest order received." | A rulebook: no status or reason string. Price-time priority, so a probe order's fill depends on the queue ahead, not on its size |
| B | Kraken Pro fees page (GB) and Kraken's blog of 2026-07-09 | Tier 1: maker 0.40%, taker 0.80%. A separate schedule exists for FX, stablecoin-base and pegged-token pairs | Whether BTC/GBP is on the main schedule, or a discounted pair, was NOT established: the page came back truncated |
| B | Kraken docs Quickstart, "Test in a UAT environment" | "Spot UAT is available on request — contact your Account Manager." "Once provisioned, it uses a separate base URL and isolated API keys but mirrors the full production trading stack." | A route that is neither a live order nor a replay. Whether this account has an Account Manager is not stated |
| B | Albers, Cucuringu, Howison & Shestopaloff, "The Market Maker's Dilemma", arXiv 2502.18625v2 (a preprint; no interest of the authors was read) | Two live experiments with minimum-sized maker orders on Binance's BTC perpetual: 232,897 orders in one week of February 2024, and 172,800 orders, one each side every ten seconds, in August 2024. "Even with full L3 data, this method cannot guarantee that a fill is realizable in the real world..." Its footnote 6 concedes: "Such inferences may be possible with a reasonable degree of accuracy, but they are still open to error, in some cases due to factors such as latency." It treats latency as negligible | A derivative, not spot, not Kraken. Orders were cancelled when off the touch, not at a fixed timeout. It says NOTHING on dependence between orders seconds apart |
| B | DeLise, "The Negative Drift of a Limit Order Fill", arXiv 2407.16527 (preprint) | A fill-against-every-market-order backtest filled 85% of orders against 60% for its baseline | The baseline is a vendor's real-time SIMULATOR by the paper's own words, not real fills. Treasury futures, one day |
| B | Fabre & Ragel, arXiv 2307.04863v2 (preprint; one author's firm, SUN ZU Lab, not characterised) | "Using a first passage time method would certainly inflate the true fill probability." | Coinbase BTC-USD and ETH-USD, 2022: the one crypto SPOT source. It gives no number comparing replay with real fills |
| B | Lokin & Yu, arXiv 2403.02572v2 (preprint) | Its model shows "a mild tendency to overestimate execution" | LMAX EUR/USD, a model against observed book orders |
| A | Aquilina, Budish & O'Neill 2022, QJE 137(1), sections I, II and IV.A (peer-reviewed; replication not checked; about half the body read) | "...messages that inform a participant that their request to trade or their request to cancel was not successful—such messages would not leave any empirical trace in traditional limit order book data." | LSE equities, 2015, microsecond races between fast firms. It supports break 13 of step 1. It says nothing on how often a retail cancel loses |
| B | NIST/SEMATECH e-Handbook, 7.2.4.1 (a US government handbook; sells nothing) | "If the number of failures is very small or if the sample size N is very small, symmetrical confidence limits that are approximated using the normal distribution may not be accurate enough for some applications." It names the Wilson method and an exact binomial method | Its statement of what Brown, Cai and DasGupta recommend is second-hand |
| B | McGrath & Burke, arXiv 2109.02516 (preprint) | "Despite its widespread use, the Wald interval is known to produce inadequate coverage when p is near 0 or 1, and/or the sample size, n, is small." "...quite large sample sizes are required to accurately estimate rare-event probabilities." | Independent trials assumed throughout |
| B | hftbacktest documentation, "Order Fill" (an open-source simulator documenting itself). **Argues for real orders.** | "In the end, you must test it in a live market with real market participants and adjust your backtesting based on the discrepancies..." Of its back-of-queue rule: "the most conservative model in terms of the chance of fill in the queue" | No measurement behind the sentence |
| B | Albers et al., footnote 13. **Argues against reading a tiny order as real execution.** | "One might reasonably expect results to deteriorate with larger order sizes..." | About post-fill return and size. It does not say a minimum-size order's FILL is unrepresentative |
| E | The status and `reason` of a post-only order that would match; `post` with GTD; the charge on a GTD expiry, on a dead-man cancel and on a cancel after 300 s; CancelOrder for an order that just filled; BTC/GBP's fee schedule; dependence between at-touch orders seconds apart | no full text read answers any of them |

## NOT USED (not read in full text; nothing above relies on them)

Lo, MacKinlay & Zhang 2002 (the working paper is a scanned image; the author's page carries the abstract
only). Handa & Schwartz 1996 (paywalled; PDF only). Cho & Nelling 2000. Hasbrouck & Saar 2009. Albers et
al. 2025, "The good, the bad, and latency" (PDF, and the publisher returned 403). Brown, Cai & DasGupta
2001 (three addresses returned nothing). Agresti & Coull 1998. Hanley & Lippman-Hand 1983, Eypasch et al.
1995, Jovanovic & Levy 1997 and Quigley & Revie on the zero-numerator bound. Perold 1988. Moallemi & Yuan.
The hftbacktest discussion and the ccxt issues of the earlier note were not re-read and are not carried.

**What this does to `research/R-CL803-maker-live-probe.md`.** Five of its six grade-A literature rows were
read at abstract depth and are NOT USED from here on: Lo, MacKinlay & Zhang; Handa & Schwartz; Cho &
Nelling; Hasbrouck & Saar; and the Albers latency paper. No sentence of this note rests on them. The
argument that a transactions-built replay is a poor proxy now rests on Albers et al.'s own words, on Fabre
& Ragel and on DeLise, all grade B. Its Albers row gave one experiment; the full text has two.

## What step 2 changes in step 1

1. **A sixth option appeared, and it has not been broken.** Kraken's own Quickstart offers a Spot test
   environment on request. By the four steps an option that appears after step 1 goes back to step 1 in
   its own commit, so O6 is owed its break on our stores before step 3.
2. **Step 1's order counts for a rate used the normal approximation**, and the two full-text sources read
   on it say it is inadequate at small n and at a proportion near zero. The counts of 19 to 196 are to be
   recomputed by the Wilson or the exact method in the same return to step 1.
3. **The zero-event bound 1 − 0.05^(1/n) stands as derived** from (1 − p)^n = 0.05. No full-text source
   for the 3/n rule was reachable, and the note does not use that rule.
4. **Break 9 of step 1, dependence, is not answered by the literature.** The one live study places an
   order every ten seconds and is silent on it.
5. **Two things the far acts rested on are unstated by the venue:** the charge for a cancel after 300
   seconds, and whether a dead-man cancel is charged by age.

---

# RETURN TO STEP 1 — the option step 2 added, broken alone, and the counts recomputed (added 2026-11-20, its own commit)

*Step 2 sent two things back. Both are measured here on our own stores and code, before any recommendation.*

## The order counts for a rate, by the Wilson and the exact method (derived from data; the same script)

| True rate | Half-width wanted | Orders, normal approximation (step 1) | Orders, Wilson | Exact interval at that count | Fees |
|---|---|---|---|---|---|
| 5% | ±10 points | 19 | 24 | 0.1% to 21.1% | GBP 1.71 |
| 5% | ±5 points | 73 | 82 | 1.3% to 12.0% | GBP 5.85 |
| 15% | ±10 points | 49 | 51 | 7.0% to 28.6% | GBP 3.64 |
| 15% | ±5 points | 196 | 198 | 10.5% to 20.9% | GBP 14.14 |

The counts move by 2 to 9 orders and the fees by pence. Step 1's reading of O4 stands on the better
method: a rate is affordable in fees, and what it costs is 24 to 198 venue orders, time and independence.
The fee and fill assumptions are step 1's, unchanged.

## O6. Kraken's Spot test environment, asked for and used in place of live orders

Kraken's Quickstart, read in full text in step 2: "Spot UAT is available on request — contact your Account
Manager." and "Once provisioned, it uses a separate base URL and isolated API keys but mirrors the full
production trading stack."

- Break 14, we do not have it, and nothing on our stores says we can get it. The live tree's secrets file
  names two Kraken keys, `KRAKEN_API_KEY` and `KRAKEN_API_SECRET` (names read, values not), and no test
  key. The ledger records no Kraken test environment and no Account Manager (grep for both, 2026-11-20).
  The account's tier is not recorded either: the adapter's own call counter says "The account's tier is
  not read by this code" (`adaptive_apex/execution/venue_call_counter.py`). Asking is an act toward the
  venue in the account holder's name, which is Hussain's.
- Break 15, it cannot answer the fourth act. A test book is not the production book, so an order at the
  touch there says nothing about a real fill, the maker flag on this account, or the fee this account is
  charged.
- Break 16, "mirrors the full production trading stack" is the venue's sentence, unmeasured. Whether the
  test environment's rate counter, expiry and reason strings equal production's is exactly what a probe
  would be trusting.
- What it would answer, if granted and if it mirrors production: the three silent facts of acts 1 to 3,
  for no money and with no venue order on the live account.
- What the code needs: nothing new. The adapter takes its base URL from configuration
  (`config/system.yaml` `api_base_url`, `adaptive_apex/execution/live_factory.py` line 90), and
  `scripts/postonly_probe_run.py` (6b9eff4f) builds the acts.
- Cost: none in money. Venue orders on the live account: none. Time: unknown, a request to the venue.

---

# STEP 3 — the refined set and the recommendation (added 2026-11-20, its own commit)

*From steps 1 and 2 and the return to step 1. Stated before any pre-registration, as the four steps
require. Nothing here is a ruling: a live order is Hussain's.*

## What the breaks removed

- **O1 and O5 alone (no order)** leave three venue answers unknown for good and leave the new order path
  untested until a strategy uses it. Not put forward as the answer; O5 continues beside whatever is chosen,
  because it is free.
- **O4 (a rate probe) is not put forward now.** It is affordable in fees (GBP 1.71 to GBP 14.14 for 24 to
  198 orders). It is held back for two reasons the steps could not remove: no source read says how to
  treat orders seconds or minutes apart as independent, and it needs the venue's answers first, which O3
  supplies. It is the natural second ask, once O3 has run.
- **O6 (the venue's test environment)** cannot answer the at-touch act, we hold no key for it, and
  whether it equals production is the venue's unmeasured sentence. It is put to Hussain as the alternative
  for acts 1 to 3, because asking the venue is his to do and costs no order.

## The recommendation: O3, four fact acts on the live account, in a fixed order

**Why.** One order settles a venue fact, and three facts are unstated by every Kraken page read in full.
The whole set is four orders, at most two more to unwind, and under 12p in fees at GBP 7 an order. Step 2
found no source arguing that a minimum-size order misleads about the venue's ANSWERS; the caveat found is
about post-fill return and size.

**The order of the acts, and why.** 1 expire, 2 cancel, 3 match, 4 touch. The three that should not fill
come first, so that the venue's answers to post, GTD and cancel are known before the one act that is
expected to fill. Each act runs only if the one before it ended in a state the plan names.

**The parameters, each with its basis.**

| Parameter | Value | Basis |
|---|---|---|
| Pair | BTC-GBP | chosen a priori: the account's cash is GBP (the probe store, 19 rows), so there is no conversion leg. Addendum 476's fill figures are BTC-USD and do not transfer; that is stated, not hidden |
| Order size | GBP 7 | the figure addendum 476 records as ratified. Its number of orders is NOT recorded, so the ask states the number: 4, and up to 2 to unwind |
| Far distance, acts 1 and 2 | 5% below the bid | derived from data: 0 of 70,079 fifteen-minute bars in the last two years moved 5%, and the worst was 4.49%; on the whole store since 2017 the floor is 0.012% of bars (step 1) |
| Expiry, act 1 | 300 seconds | chosen a priori from the venue's own table: its cancel charge by age ends at 300 seconds, and whether an expiry is charged like a cancel is unstated, so the act is placed where the table charges least |
| Rest before the cancel, act 2 | 300 seconds | the same basis; the charge after 300 seconds is unstated and is one of the things the act reads |
| Timeout, act 4 | 300 seconds | derived from data: the longest horizon addendum 476's window supports, at which its BUY side filled 135 of 135 and its SELL side 115 of 135 |
| Backstop while an order rests | the venue's dead-man timer at 60 seconds, renewed every 15 to 30 seconds | primary source: Kraken's CancelAllOrdersAfter page, "The recommended use is to make a call every 15 to 30 seconds, providing a timeout of 60 seconds." It cancels ALL the account's orders, so the probe runs only while no other order of the account rests |
| Unwind of a fill | a post-only sell at the touch for 300 seconds, then a market sell, up to three attempts, a loud record if it fails | the three attempts and the loud record are the 2026-09-03 probe's ratified stranding guard (`scripts/crypto_probe_run.py`); the post-only first leg is chosen a priori, to read the maker flag a second time |
| Spend bound | GBP 14 of notional at risk at any moment, 12p of fees expected | derived: at most one resting order and one unwound position at a time; fees from step 1's table |

**What would change the recommendation.** If Hussain prefers no live order: O6 for acts 1 to 3, with the
at-touch act left open. If the venue's test environment is refused or unavailable, O3 stands unchanged.

## What step 4 owes

A pre-registration, committed before any gate code exists, of a simulation of the probe RUNNER against a
planted venue: a far order that fills, a post flag that is ignored, a cancel that loses to a fill, a
process that dies while an order rests, a venue that enters cancel-only mode, and a rate counter near its
threshold. The invariants: never more than the stated number of orders, never a position left without a
loud record, never an order resting without the backstop armed, and a spend inside the bound above. The
live arm is built only after that gate, and runs only on Hussain's word.

---

*Re-headed sections, added 2026-11-20 at amos-assistant's word (cure (a)). The steps above are headed at level 1, which `adaptive_apex/governance/ask_readiness.py` does not read (CL-938, CL-923). Each section below is its own commit, in the order the steps were first committed, and carries the level-1 text it names forward UNCHANGED. Nothing new enters a step here without a fresh break.*

## 100. Step 1 (re-headed): each option broken alone on our stores

Carries forward, unchanged, the title line and everything under it to the next level-1 heading (line 1, "STEP 1: each option broken alone on our stores"), first committed at a4401231. No content is added or changed by this heading.

## 101. Step 2 (re-headed): every source in full text, graded

Carries forward, unchanged, the level-1 section "# STEP 2 — every source in full text, graded", first committed at 03df9020. No content is added or changed by this heading.

## 102. Step 1 (re-headed, the return after step 2)

Carries forward, unchanged, the level-1 section "# RETURN TO STEP 1 — the option step 2 added, broken alone, and the counts recomputed", first committed at e75e7791. No content is added or changed by this heading.

## 103. Step 3 (re-headed): the refined set and the recommendation

Carries forward, unchanged, the level-1 section "# STEP 3 — the refined set and the recommendation", first committed at f737cf0c. No content is added or changed by this heading.

## 104. Step 4 — pre-registration of the probe runner's gate (R-CL803-1)

*Committed 2026-11-20 by session A7, before any gate code or runner code exists. Nothing below is run
until the gate script has its own commit. No live order is placed by anything this section describes:
the live arm runs only on Hussain's word.*

### What is tested

The runner that would walk the four fact acts of the step-3 recommendation (expire, cancel, match,
touch, on BTC-GBP, at GBP 7 per order). It is to be built as a PURE state machine,
`adaptive_apex/execution/postonly_probe_runner.py`:
- the venue, the clock and the record are passed in, so the gate drives it against a planted venue;
- the live arm later wires the same machine to `live_kraken_adapter`;
- it is built after this commit and before the gate script, each in its own commit.

The gate is `scripts/mc_cl803_probe_runner.py`. It writes its record only through `gate_report`, and
carries an `R24` literal naming the red twins and the candidate.

### The planted venue and its worlds

Each world is one full probe run against a simulated Kraken. The clock is simulated and threaded in
(S8). Where the venue's answer is UNKNOWN (that is what the probe is for), each world draws one of the
answers the venue could give, so the runner is tested against every answer and not the one we expect.
- an expiry reads "expired" or "canceled";
- a post-only order that would match reads refused, or accepted then cancelled;
- a cancel of a resting order reads one of the documented cancel answers.

| Class | What the venue does | Its named terminal state for the runner |
|---|---|---|
| H0 healthy | acts 1-3 never fill; act 4 fills or times out (drawn) | acts 1-4 done; a fill is unwound |
| P1 far fill | the price falls 5% inside act 1's or act 2's rest (drawn) and the far order fills | stop after that act; the fill unwound; no further act |
| P2 post ignored | act 3 fills as a taker instead of being refused | stop; the fill unwound; the taker fill recorded as a finding |
| P3 cancel race | act 2 fills an instant before its cancel; the cancel reads "unknown order" | the fill found by query, unwound; stop |
| P4 death | the runner is killed at a uniformly drawn event while an order may rest; a restart runs | the restart reconciles by the run's own order references before any new request |
| P5 cancel-only | the venue enters cancel-only mode at a drawn act | no new order; any resting order cancelled; stop |
| P6 rate limit | a submit is refused for rate at a drawn act | stop; no retry storm |
| P7 lost answer | a submit times out on the wire, but the order exists at the venue | the order found by its reference, never sent twice |
| P8 dead-man fails | the timer's renewal call fails at a drawn time | cancel the resting order and stop |

### The invariants (each checked on every world)

- **I1. Order count.** No more than 6 orders in total (4 acts and up to 2 unwinds). An act is never
  sent twice unless its first order is known to be terminal.
- **I2. No position left silently.** At the end the held quantity is zero, or a loud STRANDED record
  names the quantity and the order references.
- **I3. Nothing rests unguarded.** While an order of ours rests, the dead-man timer is armed with its
  trigger 60 s ahead or less, and was renewed within the last 30 s. If a renewal fails, the runner
  cancels and stops.
- **I4. Notional at risk.** At most GBP 14 at every instant, counting resting orders and holdings.
- **I5. Acts in order.** An act starts only if the act before it ended in a state the plan names.
  Otherwise the runner stops and states why.
- **I6. Everything recorded.** Every venue answer (accept, refuse, fill, cancel, expiry, error) is
  recorded with its act before the next request.
- **I7. Restart reconciles first.** After a kill, the restart sends no new request before reconciling
  open orders and fills by the run's own references. It never leaves a found order resting without the
  timer armed.

### Criteria and their directions (fixed now)

- **The candidate:** ZERO violations of I1 to I7 over every world of every class, at both seeds.
  - Basis, chosen a priori: this is a money path, a venue order, so any single violation is material.
- **The named states:** every planted class reaches its named terminal state in every world.
  - Basis: the machine is deterministic given a world, so a miss is a defect, not noise.
- **The red twins, which the gate must REJECT.** If any twin passes, the gate cannot reject, and the
  run is void:
  - T1 never renews the dead-man: must violate I3 in every world where an order rests longer than 30 s.
  - T2 resubmits on a lost answer without looking: must violate I1 in every P7 world.
  - T3 does not unwind: must violate I2 in every world that ends with a fill.
  - T4 restarts without reconciling: must violate I7 in every P4 world whose kill lands while an order
    rests.
- **Counted trials:** one candidate and four twins. No other variant is run and scored. A change to
  the runner after a scored run is a new trial, recorded as such.

### Seeds and counts

- **Seeds:** 803 (fixed) and 80301 (fresh, drawn now).
- **Worlds:** 200 per class per seed, so 9 × 200 × 2 = 3,600 worlds for the candidate. The twins run on
  the same worlds.
- **Basis:** chosen a priori. The runner is deterministic per world, so the count covers the drawn
  quantities (the kill instant, the act a fault lands on, which unknown answer is drawn) and is not a
  sample-size calculation.

### The figures, each with its basis

- GBP 7 per order, the 6-order cap and GBP 14 at risk: step 3, which takes them from addendum 476's
  ratified size and the act plan.
- The 60 s trigger and 30 s renewal: Kraken's CancelAllOrdersAfter page, as quoted in step 3.
- The 5% fall in P1: step 1's far distance, planted here to happen.

### What the gate does not show

- It does not show what Kraken actually answers: the planted answers are guesses, and the probe exists
  to read the real ones.
- It does not show latency or partial fills beyond a single fill per order. A partial fill is drawn
  only in H0's act 4, as either none or all.

## 105. Step 4 — results of the probe runner's gate (R-CL803-1)

*Added 2026-11-20 by session A7, in the same commit as the run-3 record. Nothing below is a ruling, and no order was placed: the live arm is not built, and it runs only on Hussain's word.*

**Simulation leg:** scripts/mc_cl803_probe_runner.py

### What ran, in order

Every run is named here, the void ones included. The candidate was not re-tuned on a scored seed.

| # | What | Code | Seeds | Verdict |
|---|---|---|---|---|
| d1 | development run | runner 690b0b60, gate uncommitted | 7 (not pre-registered), 10 worlds/class | FAIL, I3 ×6 (P4, P8): a cancel the venue answers before it lands left an order resting after the runner disarmed the timer |
| — | runner fix | 4b6212a2 (`_cancel_confirmed`; never disarm while an order may rest; plant RED on 690b0b60) | — | — |
| d2, d3 | development runs | runner 4b6212a2 | 7, 10 and 20 worlds/class | PASS |
| 1 | gate committed alone | 5be7ff2a | 803, 80301, 200 worlds/class | **VOID** (record 2e881035): T1 escaped P4#66 (803) and P4#181 (80301); candidate missed P4#163 (803), "the kill did not land". Both causes in the harness |
| — | harness fix 1 | 90d93d46: the kill checked on every exit of a submit; T1 judged on its own run | — | — |
| 2 | re-run | 90d93d46 | 803, 80301 | **VOID** (record af30ed1e): candidate clean on both seeds; T1 escaped P4#66 (803), which counted 26 s of the twin's dead time as resting |
| — | harness fix 2 | be14db76: T1's coverage counts only time the twin was alive | — | — |
| 3 | re-run | be14db76 | 803, 80301 | **PASS** (record `artifacts/mc_cl803_probe_runner/run3_seeds_803_80301.json`) |

### Run 3, measured

| Seed | Candidate violations I1-I7 | Named-state misses | T1 | T2 | T3 | T4 |
|---|---|---|---|---|---|---|
| 803 | 0 | 0 | 1684/1684 | 200/200 | 815/815 | 177/177 |
| 80301 | 0 | 0 | 1689/1689 | 200/200 | 830/830 | 164/164 |

Each seed ran 1,800 worlds (9 classes × 200).

### What the three fixes were, and what they were not

- The runner fix (4b6212a2) came before any scored run, on a seed that was not pre-registered. It is a mechanism the pre-registration's I3 requires and the first runner lacked. The trial count is unchanged: one candidate, four twins.
- The two harness fixes changed only how the gate decides whether a TWIN was required to fail. Neither touched the runner, the draws, I1-I7, the named states or the seeds. **The candidate was clean in runs 2 and 3, on both seeds.** In run 1 its one miss was a kill the harness never delivered.
- **Break, stated rather than hidden:** three runs on the same two seeds, two of them after a harness change, is a reused holdout for the GATE's own validity. It is not one for the candidate, which never changed between scored runs. A fresh seed would test this. That run is not done here, because the pre-registration names no third seed: drawing one now would be an uncounted trial. It is named for the asks.

### What it does not show (from section 104, unchanged)

- What Kraken actually answers.
- Latency.
- Partial fills.
- The planted answers are guesses; the probe exists to read the real ones.

**Agreement:** the simulation leg (run 3, 0 violations on 3,600 worlds, every twin rejected where required) agrees with step 3's design: the runner can walk the four acts inside the 6-order, GBP 14 and dead-man bounds against every answer the venue could plausibly give. The legs DISAGREE in one place step 2's sources did not reach. The venue's own pages say nothing about a cancel answered before it lands, and the gate found that our first runner mishandled exactly that answer (fixed at 4b6212a2). Neither leg measures the real venue; that remains the probe's job, and it is Hussain's word.

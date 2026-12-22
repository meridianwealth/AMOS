# R-CL1510-1: should T2's live order edge refuse a quote that is too far from the decision price, too old, or of the wrong grade?

Session A3, worktree wt-A3, 2026-12-22. F268 / CL-1510 (`Needs a ruling: YES`, owner eng). The
row asks for a refusal threshold on the live order path. That is a NEW NUMBER (FIX_DRILL step 6),
so it goes to Hussain READY by the four steps. Nothing is built before he answers.

**The row.** `scripts/t2_live_run.py` `_live_order_held`, after `_bounded_sizing` and
`_quote_read` and before `adapter.submit_order`: *"the only refusal on the price is
`if quote_px <= 0`. The record carries `quote_price`, `sizing_price`, `reference_grade` and
`quote_age_s`, read by nothing that refuses."* `_bounded_sizing` and `_quote_read` are CL-1372's
and CL-1202's build, held uncommitted in wt-A3 until the IBKR page arrives
(research/R-F268-quote-grade-and-collar.md). This note reads them as they stand there.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measured on our stores** (live tree, 2026-12-22; script and output
`research/data/R-CL1510-1/measure_step1.py`, `step1_run.txt`):

* **(a) Divergence.** Derived from data: the cached dailies (`data/cache/*_daily.csv`) of all 35
  instruments on T2's roster (`data/tester/t2_status.json`: BH-ISUS-001 on ISUS.LSE and the 34
  HOLD-* names). Last 500 bars each, 17,500 real moves. The decision price is the previous close
  and the quote is the next close, a proxy for a send up to one session after the bar.
* **(b) Age.** `data/health/kraken_kappa_samples.jsonl` (257,345 Kraken book snapshots) and
  `data/health/ibkr_quote_spreads.jsonl` (361 IBKR snapshots with their raw `6509` and,
  for 348 of them, `_updated`). For IBKR the lag is the recorder's `stamp` minus the venue's `_updated`.

**What a bad quote can and cannot do, after CL-1372.** A market order fills at the venue's own
book, not at our quote, so a wrong quote cannot move the fill. Its two remaining harms are:
* the size, which `_bounded_sizing` already bounds;
* that the quote is read from the SAME venue symbol the order goes to. A quote far from the
  decision price therefore says the order's instrument or unit may not be the decision's
  instrument or unit (a wrong conid, a GBX/GBP slip), or that the market has moved so far that
  the decision is stale. **Neither is caught today.**

**The options, each broken alone:**

* **O0: no refusal (today, with CL-1372/1202 built).** The size is bounded and the grade is
  recorded. Broken: an order whose symbol maps to the wrong instrument, or whose unit is wrong,
  is SENT. The planted runs show the evidence is already on the path: 100% of the x100, /100 and
  82%-low quotes, and 75-98% of wrong-instrument quotes, lie outside any band measured below.
* **O1: refuse when the quote lies more than a FIXED fraction k from the decision price.**

  | k | real moves refused (of 17,500) | wrong-instrument quotes caught | x100, /100, 82% low caught |
  |---|---|---|---|
  | 5% | 582 (3.33%) | 97.6% | 100% |
  | 10% | 66 (0.38%) | 94.8% | 100% |
  | 20% | 2 (0.011%) | 90.1% | 100% |
  | 50% | 0 | 74.7% | 100% |

  The two moves above 20% are PME.AU, -27.3% (log) on 2026-02-12, and 005930.KO, +23.8% (log) on
  2026-07-31. The second series carries repeating-decimal closes (206716.33333333), so that move
  may be an adjustment in the vendor series rather than the market. It is not resolved here,
  because either way the band refuses it. Survives at 10-20%: it refuses almost no real move and
  catches every gross error. It does not catch a wrong instrument priced within k of the right
  one; that residue is bounded in size by CL-1372.
* **O2: refuse beyond N trailing standard deviations** (60-day window, causal).

  | N | real moves refused | wrong-instrument quotes caught |
  |---|---|---|
  | 4 | 129 (0.74%) | 96.3% |
  | 6 | 32 (0.18%) | 94.4% |
  | 8 | 10 (0.057%) | 92.6% |
  | 10 | 4 (0.023%) | 90.9% |

  Broken against O1: it needs TWO new numbers (N and the window), and at equal catch (10 sigma
  vs 20%, both about 90-91%) it refuses twice as many real moves (4 vs 2). It also misbehaves on
  a near-constant series, where sigma tends to 0.
* **O3: refuse a quote older than some age.** Broken on both venues, by what the age actually
  measures:
  * Kraken (`live_kraken_adapter.get_latest_market_event`): the REST ticker carries no time, so
    `ts` is UNCHANGED_SINCE the first poll at which the content was seen (CL-72). T2 builds its
    adapter per send (`build_live_adapter(venue, {})` in `_live_order_held`) and polls once, so the age at the send is about 0 by construction, and a
    frozen feed cannot be seen from one poll. (The 257,345 book snapshots read on another path,
    the kappa collector's: median 2.0 s, p99 5.2 s, max 268.9 s.)
  * IBKR: `ts` is `_updated`, the snapshot's REFRESH time, not the price's. The `6509`-D (delayed)
    samples read a median lag of 4.3 s (max 228.7 s, n=123), while the price is 15 minutes old by
    the registered delay. So the age alone understates a delayed quote by the delay, and age plus
    delay reduces to a grade test (O4). The 42 samples with no `6509` (runs of 2026-09-30 and
    2026-10-20) lagged a median of 304 s (max 587 s) where they carry `_updated` (29 of 42).
* **O4: refuse by grade.**
  * O4a, refuse anything not REALTIME, stops every IBKR US order until Hussain's realtime feed
    act (R-CL286-1). It also stops every market-on-open order sent after the close. Broken: that
    is a policy the settled ruling did not make.
  * O4b, refuse only NO_ANSWER (IBKR answered with no grade), needs no number: by the estate's one
    reader, *"An absent grade is NO_ANSWER, never realtime"* (`ibkr_entitlement.verdict_of`). It
    would have refused 42 of 361 recorded IBKR samples (11.6%), from two runs, with a median
    refresh lag of 304 s. Survives, but only once CL-1332/1333's held build requests `6509`.
    Without that request every IBKR event reads NO_ANSWER, and O4b would refuse every IBKR order.
* **O5: send a marketable LIMIT at the band instead of a market order** (collar the FILL, not the
  quote). This is the only option that bounds where the order fills, including a market-on-open
  order that gaps at the cross. Broken for this row: it changes the venue order type, and a
  limit on the open may not fill. That is a venue-order change of its own kind, outside a
  refusal threshold. It is carried to step 2 as the argument the other way.

**What step 1 leaves standing:** O1 at a band between 10% and 20%, and O4b once `6509` is
requested. O3 is not a usable control on either venue's present clocks.

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | US SEC, Rule 15c3-5 (Market Access Rule), 17 CFR 240.15c3-5, eCFR current text, https://www.ecfr.gov/current/title-17/section-240.15c3-5 (a rule, not research; no seller, graded B because it is practice, not a replicated finding) | (c)(1)(ii): *"Prevent the entry of erroneous orders, by rejecting orders that exceed appropriate price or size parameters, on an order-by-order basis or over a short period of time, or that indicate duplicative orders."* | a pre-send PRICE refusal is the regulated broker practice next to the size bound. It leaves the parameter to the firm ("appropriate"), so it supplies no number |
| B | Kraken, "Add Order" (`/private/AddOrder`), docs.kraken.com/api-reference/trading/add-order.md (Kraken sells the exchange service) | `nompp`: *"(DEPRECATED) — disabling Market Price Protection for market orders is no longer supported"*; `deadline`: *"after which the matching engine should reject the new order request, in presence of latency or order queueing: min now() + 2 seconds, max now() + 60 seconds"* | Kraken now always protects a market order on its side. A latency bound exists at the venue, as a parameter we do not send |
| B | Kraken Support, "Market Price Protection", support.kraken.com/hc/en-us/articles/201648183 (same seller; updated 2026-10-30) | *"It will cancel any market order as soon as the bid/ask spread gets unusually wide (when the spread is 2.5-20% of market price, depending on the currency pair). Additionally, market buy orders are subject to a 5% order spending limit."* The table lists XBT/USD 10.00%, BTC/USD at 10.00% and 15.00% (three rows), and BTC/GBP 15.00% | ARGUES THE OTHER WAY for Kraken: the fill is already collared at the venue, so O5 adds little there. But MPP bounds the SPREAD and the walk, not the distance from OUR decision price. It cannot see a wrong instrument or a stale decision |
| B | LULD Plan, 23rd Amendment (the plan's Participants, the US exchanges that run it, to the SEC, 2023-10-24), cdn.luldplan.com/plans/LULD-Plan-23rd-Amendment.pdf | *"5% for Tier 1 NMS Stocks with a Reference Price more than $3.00"*; *"10% for Tier 2 NMS Stocks with a Reference Price of more than $3.00"*; *"20% for ... a Reference Price equal to $0.75 and up to and including $3.00"*; the Reference Price is *"the arithmetic mean price of Eligible Reported Transactions ... over the immediately preceding five-minute period"*; *"the purpose of having different LULD tiers is to assign price bands that are commensurate with a security's underlying volatility"* | the regulated precedent sets FIXED percentage bands, tiered by volatility class, not a fitted sigma. Its reference is FIVE MINUTES old; ours is a decision price up to a session old. So its 5-10% cannot be carried over: our own measurement (§1) is what scales the band to our horizon |
| — | IBKR Client Portal "precautionary settings" / price-cap on market orders | not read: interactivebrokers.com refuses automated fetches (403), as for CL-1202's page | **NOT USED.** Whether IBKR itself collars our market orders is unknown, and nothing here rests on it. Asked through amos-assistant with the CL-1202 page |

**Read depth (addendum 1833).** 15c3-5: the whole section, 2026-12-22, from the eCFR renderer
(sha256 prefix `312df7e4d9b0`). AddOrder: whole, raw markdown, 21,406 bytes, `42a0c28be861`.
MPP article: the whole article text including its full pair table, `3f7427f3b2e5`. Kraken's SBE
page (`26ae7260eeb8`) was read whole for its "Price controls" section; it says *"Market-order
protection is separate and is not represented by `variation`"*, and nothing more rests on it.
LULD 23rd Amendment (`04d1eaeb33df`, 2,022 text lines): **read in PART**, lines 150-470 (the
statement of purpose, the current Appendix A parameters, and the study's data and method). The
quotes above all come from those lines. The rest of the filing (the study's results tables and
the amendment text) was not read, and nothing rests on it.

**What the sources change in step 1.**
* They confirm O1's shape: a fixed percentage price check before the send (15c3-5's "price
  parameters", LULD's tiers).
* They do not supply its number. LULD's bands are set around a five-minute reference, and ours
  spans a session; Kraken's MPP percentages bound the spread.
* They weaken O5 on Kraken (the venue already collars the fill) and leave it open on IBKR (NOT
  USED).
* They give no reason to revive O3. Kraken's `deadline` is a send-latency bound at the venue, not
  a quote-age bound.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: O1' with O4b.** In `_live_order_held`, after `_bounded_sizing` and
`_quote_read`, refuse the send (state REFUSED, why named, journalled as every other refusal) when:
* (i) **divergence:** `abs(quote_px / decision_px - 1) > 0.20`, where `quote_px` is the same
  venue-symbol quote `_sizing_price` read. **Provenance of 0.20:** chosen a priori, informed by
  data. On T2's 35-name roster over the last 500 bars, it refuses 2 of 17,500 real one-session
  moves (0.011%), and it refuses every x100, /100 and 82%-low quote and 90.1% of wrong-instrument
  quotes (§1). It equals LULD's widest band for a stock above $0.75 (B, §2), applied here to a
  horizon of up to a session where LULD's is five minutes;
* (ii) **no decision price:** `decision_px` is absent. The band cannot be checked, and the
  decision itself is not on the record, so the send fails closed. This follows the estate's rule
  that an unreadable input refuses (CL-1501's cash check);
* (iii) **IBKR, no grade:** `reference_grade == "NO_ANSWER"` on an IBKR event, once CL-1332/1333
  request `6509`. This needs no number (`verdict_of`'s own rule). It lands with that build and not
  before (§1, O4b);
* **no age bound** (O3 is blind on both venues' present clocks), and **no realtime-only rule**
  (O4a re-rules R-CL286-1's settled ground).

**Why not the others, after step 2:**
* 10% refuses 33 times as many real moves (66) to catch 4.7 points more wrong-instrument quotes,
  and the size of what it misses is already bounded by CL-1372.
* The sigma band (O2) needs two numbers and refuses more at equal catch.
* O5 is a venue order-type change. Kraken already collars the fill (MPP); IBKR's side is NOT
  USED. It is named as a follow-on, not taken in this ruling.

**What O1' does that the row's check does not require:**
* It catches the wrong-INSTRUMENT and wrong-unit ORDER, not just a wrong quote, because the quote
  is read from the very venue symbol the order goes to.
* It names the decision price's absence as a refusal, so a send with no decision on record no
  longer goes out sized by the quote alone.
* Each refusal states the two prices and the band, so a refused order says why and who decides.

**The ask for Hussain (one question):** *"T2's live order edge sends a market order however far
the venue's quote lies from the decision price. Refuse the send when the quote is more than 20%
from the decision price, or when there is no decision price (on the last 500 days of T2's 35
names that refuses 2 of 17,500 real moves and every wrong-unit quote), and on IBKR when the venue
gives no data grade; with no age limit, because neither venue's clock can measure one today?"*
**Default if unanswered:** no refusal (today's behaviour: the size is bounded and the grade
recorded). Nothing is built on this ruling before he answers.

## 4. Step 4: pre-registration of the R-CL1510-1 gate (before the gate is committed or run)

**Four-step: step 4 of 4, pre-registration.** Written and committed before
**scripts/mc_cl1510_1_band.py** exists. The gate is committed alone after this section and run
once per seed.

**The arms, each a pure function of (quote, decision price):**
* O1' (recommended): refuse iff the decision price is absent or `abs(q/d - 1) > 0.20`.
* O0: never refuse.
* O1-10: the same rule at 0.10.
* O1-50: the same rule at 0.50.

**The store:** T2's roster as `data/tester/t2_status.json` names it at run time (35 instruments
on 2026-12-22), and each instrument's `data/cache/<name>_daily.csv` in the live tree. The gate
records the newest cached date per series.
* **Window W (in-sample):** the last 500 one-session moves per series. This is the window step 1
  measured, so the 0.20 was chosen having SEEN it.
* **Window H (holdout):** the 500 moves before W, where the series has them. Step 1 did not read
  it.

**Hypotheses, on O1':**
* **H1 (false refusal):** O1' refuses at most 0.05% of the real moves, in W and separately in H.
  **Materiality, chosen a priori:** 0.05% is about one refused send in 2,000, below one refusal
  a year on a 35-name daily roster sending at most one entry per name per signal.
* **H2 (gross error):** O1' refuses 100% of the x100, /100 and 82%-low plants, in W.
* **H3 (wrong instrument):** O1' refuses at least 85% of the wrong-instrument plants (a quote
  drawn from another roster series on the same row), on EACH seed: 1510, 20261222, and one fresh
  seed recorded at the run.
* **H4 (fail closed):** O1' refuses a send with no decision price, and admits a quote equal to
  the decision price.

**Each competing arm must turn ITS hypothesis red:** O0 reds H2 (it refuses nothing); O1-10 reds
H1 (step 1 read 0.38% in W); O1-50 reds H3 (step 1 read 74.7%).

**Decision rule, fixed now:** GREEN iff O1' holds H1 (W and H), H2, H3 (every seed) and H4, AND
each competing arm reds its named hypothesis. Then O1' with O4b is presented as recommended.
* H1 failing in H alone means the band was fitted to W. The recommendation returns to step 3
  with the H figure.
* Any other failure: RED, and the recommendation returns to step 3.

**Counted trials:** step 1's measurement (8 arms: 4 fixed bands, 4 sigma bands; one run, in W)
was exploratory and is counted as those 8 trials. This gate's run is its counted run 1. H is the
only leg step 1 did not see.

**What the gate cannot test, stated now:** O4b (the NO_ANSWER grade refusal) needs no number
and is not gated; its evidence is §1's 42 of 361 recorded samples. The proxy horizon (one
session) is the step-1 proxy; no live send exists to measure the real decision-to-send gap
(0 live T2 orders).

**Record:** `artifacts/mc_cl1510_1_band.json`, through `gate_report.write_record`.

## 5. Step 4: results of the R-CL1510-1 gate against the pre-registration at 9c1eb70f (gate ce45172d)

**Four-step: step 4 of 4, results.** One run of `scripts/mc_cl1510_1_band.py` (the gate's
counted run 1), seeds 1510, 20261222 and the fresh 1762656369, on the live tree's store. Record
`artifacts/mc_cl1510_1_band.json`; output `research/data/R-CL1510-1/gate_run_1.txt`. All 35 of
35 roster series were used. **Verdict GREEN.**

| arm | H1 in W (of 17,500) | H1 in H, the holdout (of 17,500) | H2 (of 52,500) | H3 by seed (1510 / 20261222 / fresh) |
|---|---|---|---|---|
| O1' (20%, recommended) | 2 (0.011%) holds | 1 (0.006%) holds | 52,500 holds | 90.3% / 90.2% / 90.0%, holds |
| O0 | 0 | 0 | 0, **RED** as registered | 0% |
| O1-10 | 66 (0.38%), **RED** as registered | 30 (0.17%) | 52,500 | 95.0% / 95.1% / 95.0% |
| O1-50 | 0 | 0 | 52,500 | 74.9% / 74.9% / 74.7%, **RED** as registered |

H4 holds: O1' refuses an absent decision price and admits q == d.

**Decision, by the rule of §4:** O1' with O4b is presented as recommended. The holdout H, which
step 1 never read, refused FEWER real moves than W (1 against 2). So the 20% band was not fitted
to the window it was chosen on.

**Break-test, the method's seven items (addendum 411):**
* **Reused holdout:** W was seen before the band was chosen. That is why H was registered, and H
  holds alone.
* **Hindsight labels:** none. A move is two closes; nothing is labelled after the fact.
* **Small N per cell:** 17,500 moves per window. The refusals themselves are rare (2 and 1), so
  the RATE is uncertain in its digits, but the bar is 8 in 17,500 and both windows sit far below
  it. One cell is thin and is named: no crypto series but BTC-USD is on the roster.
* **Uncounted trials:** step 1's 8 exploratory arms are counted (§4). This is the gate's run 1.
* **Cost differences:** a refused send costs no fee. The cost is the missed entry on a real move
  above 20%. That is 3 in 35,000 here, and each was a session on which the decision was stale by
  more than a fifth of the price.
* **A settled ruling it re-opens:** none. R-CL286-1 (the realtime feed is Hussain's act) is left
  alone: O4a was rejected for that reason. Envelope v1 (addendum 183) is unchanged; the band
  refuses, it never sizes.
* **An existing module it duplicates:** `runtime/data_integrity`'s outlier_sigma is ruled for
  INGEST (CL-1510's own cell, R4 step 3, scope), not the order edge. Kraken's MPP bounds the
  spread at the venue, a different object (§2). Nothing in the estate refuses on quote against
  decision price today (the row, re-read at 9fe7f58b).

**Does it miss a scenario the research covered?**
* LULD's five-minute bands cover intraday crashes inside a session. O1' does not, because T2
  decides daily. A flash move between the read and the fill is the venue's to bound (LULD on US
  names; MPP on Kraken).
* MPP's spread test covers a thin book. O1' does not, and does not claim to.
* 15c3-5's "duplicative orders" is CL-680 / CL-1187's ground (one identity per decision, the
  pilot book), not this row's.
* Named, not built: O5 (a marketable limit) remains the only bound on a market-on-open fill
  that gaps at the cross on IBKR. It is a LEFTOVER for its own row.

**Simulation leg (planted run):** scripts/mc_cl1510_1_band.py. Plants x100, /100, 82%-low,
wrong-instrument and absent-decision-price RED the arms they must; the healthy real moves of
both windows GREEN on O1'.

**Own measurement:** derived from data on the live tree's `data/cache/*_daily.csv` for the 35
names `data/tester/t2_status.json` lists (§1, and this run), and the quote stores
`data/health/kraken_kappa_samples.jsonl` and `data/health/ibkr_quote_spreads.jsonl` (§1 (b)).

**Agreement:** the store (2 + 1 real moves refused in 35,000; every gross plant caught), the
regulated practice (15c3-5's pre-send price check; LULD's fixed bands) and the code (the quote is
read from the same venue symbol the order goes to, so a far quote is evidence about the ORDER)
agree on O1'. **They disagree on the number.** LULD's 5-10% is set on a five-minute reference,
and our horizon is a session; on our horizon 10% refuses 66 real moves. The store decides the
horizon-scaled figure. Kraken's MPP argues the other way, for an order-type change, on Kraken
only.

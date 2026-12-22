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


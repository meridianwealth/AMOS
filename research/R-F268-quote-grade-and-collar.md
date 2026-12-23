# R-F268 — a pilot never sized above its notional by a bad quote, and a quote's grade and age on the order record (F268 / CL-1372, CL-1202)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). Both rows read `Needs a ruling: no`, owner eng
(vault `05-build/open-items.md`). Base 9fe7f58b.

## 1. Route (R4)

**The claims, with file and quote.**
* CL-1372: `scripts/t2_live_run.py` `_live_order_held`: `qty = notional_gbp / price` from the
  event's last or close; `bar_day, bar_px, bar_close = _decision_bar(...)` is read later and only
  journalled; `adapter.submit_order(...)` follows with no comparison of `price` with `bar_px`. The
  only price check is `if price <= 0`.
* CL-1202: the same function reads neither `quote_mode` nor `ts`.
  `adaptive_apex/execution/live_ibkr_adapter.py` `get_latest_market_event` returns
  `"quote_mode": raw.get("6509")` with the comment *"so a record can say what its reference quote
  was"*; `grep -rn quote_mode` over `scripts/` and `adaptive_apex/` finds no other reader (re-run
  2026-12-22 at 9fe7f58b, same result as the row). `exchange_rate_wire.realised_fill_cost` then
  charges `sgn * (fill_px - reference_px) / reference_px * 1e4`.

**The step that answered: step 4 (who consumes).** Two consumers. The venue consumes the
quantity, and the cost reader (`exchange_rate_wire.live_costs`) consumes the reference.
CL-276's own definition of the reference, in `realised_fill_cost`'s docstring, is *"the venue's
quote MIDPOINT at order submission"*. A quote the venue grades DELAYED (CL-286: every US snapshot on
this account, field 6509 'D', ledger addendum 1045) is not that quote. Clause (a) applies: the
reader's definition and the record it reads disagree.

## 2. Differential

* G1 (CL-1372): a collar that REFUSES when the quote and the decision price diverge by more than
  some fraction. This needs a new number on a live order path (drill step 6: park for the sitting).
  It would also refuse legitimate sends after a real move.
* G2 (CL-1372): size by the HIGHER of the quote and the decision price. Neither price's error can
  then grant size. No new number: the bound is the two prices the path already reads. **Chosen.**
  The refusal leg of G1 is not built (see §4).
* G3 (CL-1202): refuse every order whose quote is not REALTIME. That would stop every IBKR US
  order until Hussain's act under R-CL286-1 (the free Cboe One / IEX feed) is live. It is a policy
  that settled ruling did not make. Rejected.
* G4 (CL-1202): record the grade, the raw value, the origin time, the age at the send and the
  venue's registered delay on the intent and the order row. The cost reader then refuses to read
  a non-REALTIME-graded reference as the quote at submission, giving a gap with its reason, never a
  cost. **Chosen.** The stale-size harm the row names is covered by G2: a stale quote below the
  decision price no longer sizes the order up.

## 3. Gap (R3)

**Missing:** (i) a bound between the quote's error and the order's size; (ii) the quote's grade
and age on the record; (iii) a cost reader that can tell a delayed reference from a quote at
submission. **Today:** a quote 82% low sends about 5.6 times the notional at the decision price
(A14's fixture, reproduced here as a plant). A DELAYED IBKR reference enters realised cost as if
it were spread, and nothing on the row lets anyone separate it afterwards.

**What the mechanism does that the check does not require:**
* The bound holds for ANY error below the decision price, not only the 82% fixture. It is pure
  (`_bounded_sizing`) and pinned over the four orderings.
* The order's SUBMIT_INTENT names which price sized it (`sizing_basis`: `quote`,
  `decision_price`, or `no decision price to bound it`) and carries both prices with the quote's
  grade, raw value, origin time, age and delay. The cost row carries the grade where the venue
  gave one.
* The grade travels through settlement. A continuous fill keeps the quote's grade. A
  market-on-open fill, benchmarked at the cross's own print (CL-493), carries none, so it still
  costs.
* Rows written before this build carry no grade and read exactly as before.

## 4. Classification

No new number. The bound is two prices the path already reads. The grade letters, NO_ANSWER for
an absent grade, and the 15-minute IBKR US delay are the estate's existing readers
(`connectors/ibkr_entitlement.verdict_of`, `execution/spread_estimate.QUOTE_GRADE_DELAY_MINUTES`,
F81). No venue, instrument, universe, compliance, §51/§46.3 or append-only change. The order
path changes ONLY in the direction of a smaller order. It never sends more and never sends where
it did not before, the same class as the pilot-book refusals of CL-1187 and CL-1168 (addendum 1827).

**Not built, and why (Residual):** a REFUSAL when the quote and the decision price diverge, or
when the quote is older than some age, needs a threshold. That is a NEW NUMBER on the live order
path, which drill step 6 parks for the sitting. It is logged as its own row through the door,
**CL-1510** (F268, owner A3, Needs a ruling YES), rather than chosen here. Both rows' Residual
is CL-1510.

## 5. Pre-mortem

* The bound undersizes after a genuine fall since the decision bar. Measured in §8: median
  0.3-2.2%, p95 1-8% on the proxy. A pilot is an IMPACT-FREE probe capped by envelope v1, so a
  slightly smaller pilot costs a little size, never risk.
* An undersized pilot falls below a venue's minimum order size. In that case the venue refuses by
  its own rule, journalled as SUBMIT_REFUSED. This is visible, not silent.
* The decision bar is in a different unit from the quote. ISUS: EODHD `ISUS.LSE` is GBX and the
  IBKR live quote is pence (~7650, STRATEGY_HISTORY.md, the ISUS resolution of 2026-07-31). The
  cached bar reads 7369 on 2026-12-07, the same unit. Even a unit mismatch can only undersize,
  and `sizing_basis` names it.
* An IBKR event that carries `quote_mode` = None reads NO_ANSWER and gives no cost. That is right
  by `verdict_of`'s own rule (*"An absent grade is NO_ANSWER, never realtime"*).

## 6. Research, graded

| Grade | Source | What it carries here |
|---|---|---|
| — | none external | The build stands on the estate's own record and code (Hussain's full-text rule, addendum 1833). No external source was read in full this session, and none is cited. |
| B | Interactive Brokers, Client Portal Web API v1 documentation, market-data snapshot fields 6509 and `_updated` (https://www.interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/); the broker documents its own product, which it sells | **NOT USED**: HTTP 403 to automated fetches; requested of Hussain under addendum 1833 (A-REQUESTED full texts 2026-12-22, Vendor). The build reads 6509 only through the estate's existing `verdict_of`, and nothing new rests on the letter codes' meaning. |

**Graded leg: none read in full**

*Dated addition, 2026-12-23 (session A3):* the row above and the declaration line land this
note under F236 / CL-1518's empty-leg form (addendum 1899, `tools/r24_conformance.py`
`EMPTY_LEG_LINE`), in place of route (a)'s wait. The leg is aged nightly by
`HC.research.declared_exceptions`; when the page arrives it is read whole and this row is
re-graded by a dated addition.

The two non-estate passages the row names (Reference Book B W07.01 *"quote freshness and
expiry"* and OMS01) are quoted in the row as the auditor recorded them. They were not re-read
here and nothing rests on them. **Argues the other way:** G1 (refuse on divergence) and G3
(refuse non-realtime) are the stronger controls. Both are kept open as the residual row, and
neither is dismissed.

## 7. Reconciliation

* Code: the adapter records the grade *"so a record can say what its reference quote was"*, an
  unbuilt intent (one of the method's three named causes), and the sender never read it.
* Vault: the two rows and R-CL286-1 (the realtime feed is Hussain's act; nothing waits on it here).
* The cost reader's own docstring defines the reference as the quote at submission.

All three agree once the intent is built. The disagreement was the unbuilt consumer.

## 8. Own measurement

Population: 0 live T2 orders (`data/tester/live_orders.jsonl` absent in the live tree,
2026-12-22), so no live drift can be measured. The row says the same.

The bound's cost was derived from data on the cached dailies in the live tree's `data/cache/`.
The decision price is taken as the previous close and the quote at send as the next close, a
proxy for a send up to a day after the bar. Last 500 bars each:

| series | days the decision price binds | median undersize | p95 | max |
|---|---|---|---|---|
| ISUS_LSE | 44.9% | 0.55% | 2.80% | 4.8% |
| BTC-USD_CC | 52.1% | 1.33% | 5.16% | 14.1% |
| AMD_US | 46.1% | 2.19% | 8.10% | 17.3% |
| CHFZAR_FOREX | 54.1% | 0.28% | 0.98% | 2.4% |

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_quote_grade_and_collar.py. On HEAD 9fe7f58b, 12
plants RED and 6 twins GREEN (`research/data/R-F268-quote-grade-and-collar/plants_on_head_9fe7f58b.txt`).
After the build, 18 passed. No threshold or fitted figure moves, so no `scripts/mc_` gate is owed.
The sizing change is a bound, not a figure: §8 measures what it costs.

## 10. Break-test

* Reused holdout, hindsight labels, small N, uncounted trials: none. Nothing is fitted.
* Cost differences: realised costs from DELAYED-graded IBKR references now read as a gap. There are
  none on record (population 0), so no published figure moves.
* A settled ruling re-opened: none. R-CL286-1 stands, and orders are not refused for being
  delayed. CL-493's auction benchmark stands, and the print carries no grade.
* A module duplicated: none. The grade reader and the delay table are imported, not restated.
  `runtime/data_integrity`'s plausibility check judges ingest bars against their own history, a
  different object, and its `outlier_sigma` is not carried to the order edge (that would extend
  a ruled figure beyond its scope, R4 step 3).

**One gate's WORLD amended, criterion unchanged (same form as addendum 1827's).**
`scripts/mc_f132_t2_reads_and_journal.py` J6 compares the cost row with the code from before
F132, in the same world. Its venue quoted 70,000 +/- 1%, while every decision bar in its frozen
BTC slice reads 75,700 to 80,400. Every order world therefore planted a quote about 10% below the
decision price, which is CL-1372's defect, and J6 compared the row with code that sized from that
quote. The closure set showed it: 2 failed (J6), 1000 passed, live lane 2 collected and 2 passed.
The fix draws the quote from the same +/- 1%, at or above the world's own decision bar, with no
extra random draw. J1-J7 and every plant are unchanged.

A second consequence was designed in, not patched around: the cost row carries only what its
reader reads, the grade and the raw value, and only where the venue graded its quote (`_graded`).
The age, the delay, the quote price and the sizing basis are the ORDER's, and they stay on its
SUBMIT_INTENT. An ungraded venue's cost row is therefore byte-for-byte the row it always was.

**Agreement:** the code's adapter intent, the cost reader's definition and the two rows agree. The
plants show the gap closed. The one leg that disagrees is the stronger refusal control, which is
held as a residual because it needs a number.

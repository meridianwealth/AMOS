# R-F268 — the IBKR connector reads each snapshot field by one rule: a prefixed last keeps the quote, a missing side stays missing, and the grade is asked for (F268 / CL-1333, CL-1332; with CL-1202's request)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). Both rows read `Needs a ruling: no`, owner eng. Base 88f23a90.

**HELD UNCOMMITTED with CL-1372/CL-1202 (route (a)).** The one external source for this build
is the same IBKR Client Portal API v1 page (market-data fields 31, 84, 86 and 6509), which
returned HTTP 403 and is on Hussain's request file. Under addendum 1833 nothing here rests on
it, ~~and under R-24 (c) (CL-1518) this note cannot land until it is read.~~ *(struck
2026-12-23, A3: CL-1518's build, addendum 1899, admits the declared empty leg; see the dated
addition under §6.)*

## 1. Route (R4)

**The claims, with file and quote.** `adaptive_apex/connectors/ibkr_adapter.py`
`get_market_event`:
* `_to_float` calls `float(s)` on field 31, so `'C38.27'` or `'N/A'` raises and the whole event
  is lost (CL-1333).
* `if bid is None: bid = last` / `if ask is None: ask = last` (CL-1332).
* `snapshot([conid], fields="31,84,86")` never asks for 6509, while
  `live_ibkr_adapter.get_latest_market_event` passes `raw.get("6509")` on as `quote_mode`.
  Found in this build; it is CL-1202's request.

**The step that answered: step 4 (who consumes), and clause (a).** Two owners disagree with the
connector. The recorder `scripts/ibkr_quote_spread.py` (*"A one-sided or empty quote is
recorded and never counted as zero"*, and `parse_price` keeps the prefix as a kind), and the
spread monitor, which expects None for a missing reading.

## 2. Differential

* G1: strip any letter prefix in `_to_float`. That would read a previous close as a live last
  trade, the defect CL-805 fixed in the preview. Rejected.
* G2: one rule for the three fields, `parse_price` (CL-805's). Only kind `last` is a price; a
  missing side stays None; 6509 is asked for. **Chosen.** `parse_price` is MOVED VERBATIM to
  `adaptive_apex/connectors/ibkr_price.py`, and `scripts/ibkr_cost_preview.py` re-exports it, so
  `adaptive_apex/` never imports from `scripts/` and no copy exists.

## 3. Gap (R3)

**Missing:** a parse that tells a prefixed or placeholder last from a price, and keeps a missing
side missing. **Today:** a valid two-sided quote is lost on a 'C' last, and a last-only snapshot
reaches T2 as a two-sided quote of zero width (`_reference_quote` returns it as `mid`).

**What the mechanism does that the check does not require:**
* The connector's event carries `last_kind`.
* The live adapter's spread is None, never a 0.0, when it cannot be computed.
* 6509 is requested, so the grade CL-1202 records is the venue's answer.
* The recorder and the connector now share one rule.

## 4. Classification

No number, venue, instrument, universe, compliance, §51/§46.3 or append-only change. A quote is
read more strictly (a missing side is missing) and more completely (a prefixed last no longer
discards the quote).

## 5. Pre-mortem

A consumer that called `float()` on a None `spread_bps` from the IBKR live adapter
(`runtime/paper_simulator`, which reads `market_event.get("spread_bps", default)`) would now meet
None where it met 0.0. The 43 test files that touch the IBKR connector, the live adapter, the
execution probe, the spread monitor and the two IBKR scripts all pass (§9). No live IBKR order or
pipeline run exists to show otherwise (T2 population 0).

## 6. Research, graded

| Grade | Source | Bears on |
|---|---|---|
| — | none read in full | the IBKR Client Portal API v1 field definitions (31's `C`/`H` prefixes, 84/86, 6509) are **NOT USED**: HTTP 403 this session, requested from Hussain (route (a)) |
| B | Interactive Brokers, Client Portal Web API v1 documentation, market-data snapshot fields 31, 84, 86, 6509 (https://www.interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/); the broker documents its own product, which it sells | **NOT USED**: HTTP 403 to automated fetches; requested of Hussain under addendum 1833 (A-REQUESTED full texts 2026-12-22, Vendor). The parse is checked instead against 361 recorded snapshots (§8), not against the page. |

**Graded leg: none read in full**

*Dated addition, 2026-12-23 (session A3):* the row above and the declaration line land this
note under F236 / CL-1518's empty-leg form (addendum 1899, `tools/r24_conformance.py`
`EMPTY_LEG_LINE`), in place of route (a)'s wait. The leg is aged nightly by
`HC.research.declared_exceptions`; when the page arrives it is read whole and this row is
re-graded by a dated addition.

The prefixes table is carried as CL-805 recorded it (second-hand, from that build's own source
row), and nothing new rests on it.

## 7. Reconciliation

* Code: the recorder and `parse_price` already read the fields right; the connector did not.
* Vault: the two rows.

The disagreement was the connector.

## 8. Own measurement

Derived from data, live tree, 2026-12-22. Every recorded sample in
`data/health/ibkr_quote_spreads.jsonl` (21 runs, 361 samples with their raw snapshot) was
replayed through the new connector, with `snapshot()` stubbed:

| Reading | Count |
|---|---|
| exceptions (the audit counted 44 on HEAD) | 0 |
| two-sided | 301 |
| last-only | 18 |
| no quote | 42 |
| last kinds: `last` / `absent` / `previous_close` / `unknown text 'N/A'` | 304 / 13 / 15 / 29 |
| agree with the recorder's own `two_sided` | 361 of 361 |

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_ibkr_quote_parse.py. On HEAD 88f23a90, 7 plants
RED and 3 twins GREEN (`research/data/R-F268-ibkr-quote-parse/plants_on_head_88f23a90.txt`). After
the build, 10 passed. The 43 neighbour test files: 762 passed, 1 skipped, 4 deselected. CL-805's
`tests/test_cl805_preview_pence.py`: 21 passed.

## 10. Break-test

* No fitted figure, holdout, label, trial or cost difference.
* No ruling re-opened.
* No module duplicated: `parse_price` is moved, not copied.

**Agreement:** the recorder, the parse rule and the two rows agree, and the replay agrees with the
recorder on every sample. The external leg is empty until the IBKR page is read.

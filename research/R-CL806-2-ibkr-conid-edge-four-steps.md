# R-CL806-2 — the IBKR order edge sends any contract id a caller hands it

F207-TRADED-UNIVERSE-ONE-SOURCE, row CL-806. Session A12, worktree wt-A12,
2026-12-10. Four steps, one commit each. Researched at 51b16f0a.

**Four-step: step 1 of 4**

**Why this note exists.** R-CL806-2 is the second PROVISIONAL self-resolved at
the F207 build (1b943972, addendum 1352). On 2026-11-20 Hussain sent back every
self-resolved reading that had not run the four steps (*"ones which are not
please send them back to finish the four step method"*, ledger note under
addendum 1393, amos-assistant). R-CL806-1 ran them that day
(`research/R-CL806-1-xrp-declared-unroutable-four-steps.md`, READY: prereg
cff43a94, results 501039df). **R-CL806-2 did not.** F207's close
F207-20261119T163413Z-297 came back NOT_CLOSED on 2026-12-10, check A: *"R-CL806-2:
its note research/R-CL806-traded-universe-one-source.md is NOT READY on the
ask-readiness check"*. The build's note keeps its headings: a late rename cannot
cure (CL-922). This note runs the four steps.

## The question

The reading is carried in `adaptive_apex/compliance/traded_universe_check.py`
`KNOWN`, key (EDGE_UNBOUNDED, "*", "ibkr"): *"PROVISIONAL R-CL806-2:
LiveIBKRAdapter.submit_order takes order_request['conid'] before the symbol map;
no caller passes one today (measured grep, research note section 8). Bounding it
is a venue-order change, not this build's"*.

The code, `adaptive_apex/execution/live_ibkr_adapter.py` `submit_order`:
*"conid = order_request.get("conid") or self.symbol_to_conid.get(
str(order_request.get("symbol", "")))"*. A caller's contract id is sent as given.
The map (`config/system.yaml` `ibkr.symbol_to_conid`) is consulted only when the
caller gives none.

**The question for Hussain:** should the IBKR order edge go on sending any
contract id a caller hands it (the default kept at the build), or be bounded?

What is not in question: the reconciliation check (CL-806, built and in force),
R-CL806-1 (XRP-USD, its own note), and CL-1117 (the senders' empty adapter
config, F268, RULED "yes" in addendum 1653), which this note reads and does not
build.

## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| K | As built (provisional R-CL806-2): the edge stays unbounded; the disagreement is carried in `KNOWN`. |
| B | Bound to the map's values: a caller's conid is sent only if it is one of `symbol_to_conid`'s values; otherwise refused. |
| C | Drop the passthrough: the conid is always `symbol_to_conid[symbol]`; an order whose symbol is not mapped is refused, and a caller's conid is ignored or refused. |
| P | Pin, not bound: a test fails if any production caller builds an order request carrying "conid"; the send path is unchanged. |
| V | Verify at the send: a caller's conid is sent only after the contract's own definition (`GET /iserver/contract/{conid}/info`) names the order's symbol, the check CL-352 built for the cost preview. |

### The measurement

`research/measure_r_cl806_2_options.py` (read-only), run on this tree at
51b16f0a against the live tree's data, 2026-12-10:

* **M1, callers.** 10 production calls of `.submit_order(` (adaptive_apex/ and
  scripts/, not `scripts/mc_*.py`). 5 pass a dict literal, none carrying
  "conid". 5 pass a name (`bar_orders.py:179`, `live_bot.py:584`,
  `order_race_harness.py:382`, `postonly_probe_live.py:99`,
  `t2_live_run.py:641`); a grep of those files for `conid` finds no builder
  writing one. **No production caller passes a conid today.**
* **M2, can anything send?** 4 production sites build their live adapter with an
  empty config: `scripts/loop_bars.py:367` and `scripts/t2_live_run.py:456, 563,
  818`. Executed on this tree: `build_live_adapter("ibkr", {})` raises
  *"ValueError IBKR live adapter requires gateway_url"*. This is CL-1117 (vault
  `05-build/open-items.md`, row CL-1117: *"no T2 order, unknown-order lookup,
  settlement or bar-loop `--live` send can run"*), RULED "yes" (addendum 1653),
  owned by F268. **Today no estate sender reaches `submit_order` on IBKR at
  all.**
* **M3, the map.** `ibkr.symbol_to_conid` holds 3 symbols: CHFZAR, ISUS, SGLN.
  Its own comment: *"account_id and symbol_to_conid are READ from the live
  session and written here at probe time, never hand-typed."*
* **M4, what T2 will ask the edge to send.** `data/tester/t2_status.json`: 49
  strategies; 34 hold a non-crypto instrument (read from the strategy id:
  `HOLD-<instrument>-1d` and `BH-ISUS-001`; the 15 `S-BG-*` ids name none and are
  not counted); **the map resolves 1 of the 34 (ISUS).** The 33 others (AAPL.US,
  MSFT.US, ASML.AS, 005930.KO, BHP.AU, …) have no map entry.
* **M5, tests that lean on the passthrough.** 6 calls in
  `tests/test_live_ibkr_adapter.py` (lines 140, 160, 172, 195, 221, 239) send
  conid 265598 with no symbol and no map.
* **M6, the record of sends.** The live order journal
  (`money_path.paths("live").journal`, `data/live/order_events.jsonl`) is
  ABSENT. No row in `fill_capture_runs.jsonl`, `impact_measurements.jsonl` or
  `per_instrument_cost.jsonl` carries a conid field (grep, live tree).
* **M7, a wrong conid on our own record.** CL-352
  (`scripts/ibkr_cost_preview.py` `resolve_conid`): *"Searched as a stock, spot
  gold resolved to an unrelated OTC stock (CL-352)"*. That fix added
  `_verify_registered_conid`: *"a registered conid that is not the contract
  asked for is refused, never priced"*. A conid is an opaque number; a wrong
  one names a different contract and nothing in the number says so.

### Each option broken

* **K is safe only while nothing sends.** Today it holds by accident: M1 (no
  caller), and M2 (no sender can be built). **CL-1117 is ruled and will be
  fixed.** Once it is, M4 says 33 of 34 T2 instruments raise *"IBKR
  order_request requires conid (or a symbol present in symbol_to_conid)"*. The
  smallest change that makes that error go away is to resolve a conid upstream
  and put it on the order request, which is exactly the unbounded path, with
  M7's failure (a resolved conid that is the wrong contract) unguarded at the
  send. `KNOWN` re-checks the map at suite time; it never sees a send.
  **Broken: it rests on two facts, one of which a ruled build will remove.**
* **B bounds the edge to the map, not to the symbol.** A request {symbol: ISUS,
  conid: SGLN's conid} passes B and sends SGLN: the cross-symbol case M7 is
  about. It also refuses the 6 test calls of M5 (amended by function identity,
  S2; a cost, not a defect). **Broken on the cross-symbol case.**
* **C makes the map the edge.** Every IBKR order resolves through the one list
  `traded_universe_check` already reconciles, so EDGE_UNBOUNDED stops being
  true, and every IBKR-routable instrument enters the check's view (a symbol
  mapped and undeclared reads ROUTABLE_UNDECLARED, the G1 question). It closes
  B's cross-symbol case. Cost: the 33 T2 instruments of M4 are refused until
  mapped, and a mapping is a probe-time read (M3), so CL-1117's fix carries a
  map-population step. M5's 6 test calls are amended. **Not broken on the
  stores; its cost is that the map must be filled by a read, as M3 already
  says it is.**
* **P is a suite-time pin, not a pre-trade control.** It sees 5 of 10 calls
  (the literals); the other 5 pass a name built elsewhere, and a scanner that
  follows names is a second, weaker copy of the send path. Nothing runs at the
  send. **Broken as a bound; at most a supplement.**
* **V proves the conid is the symbol's contract, not that the symbol is
  permitted.** It answers M7, not the edge: an unmapped, undeclared contract
  whose info names its own symbol passes. It adds a gateway round trip per
  order and a new refusal mode (info unreadable). **Broken as a bound; it is
  C's job done at higher cost, and only half of it.**

### Classification

B, C and V change a live order path (FIX_DRILL step 6: a venue order). **None
is built under this note.** K stands as built, PROVISIONAL, until Hussain
rules; the act a ruling would own is named in step 3.

### Left open for the sources

1. Do the A sources put the bound at the send (C, V) or accept an upstream
   control and a pin (K, P)?
2. Is "no caller does it today" an accepted basis for leaving a control unbuilt?
3. Is a list of permitted contracts the established bound, or a contract-level
   check (V)?

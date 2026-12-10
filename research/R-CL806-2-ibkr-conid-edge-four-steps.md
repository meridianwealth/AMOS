# R-CL806-2 — the IBKR order edge sends any contract id a caller hands it

F207-TRADED-UNIVERSE-ONE-SOURCE, row CL-806. Session A12, worktree wt-A12,
2026-12-10. Four steps, one commit each. Researched at 51b16f0a.

~~**Four-step: step 1 of 4**~~ *(struck 2026-12-10: step 2 landed)*
~~**Four-step: step 2 of 4**~~ *(struck 2026-12-10: step 3 landed)*
~~**Four-step: step 3 of 4**~~ *(struck 2026-12-10: step 4 results landed, section 5)*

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

## 2. Step 2 — graded sources, full text, at each break

A research leg (research-leg agent, 2026-12-10) fetched and read each row
below. Where it read a mirror or only part of a text, the row says so. The
build's own table (`research/R-CL806-traded-universe-one-source.md` section 6)
graded the same 15c3-5, RTS 6, FCA and NIST rows on 2026-11-19 from the same
pages; this step re-reads them at the breaks of step 1 and adds the CFTC rule
and NIST CM-7/AC-6.

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | SEC Rule 15c3-5(c)(2), 17 CFR 240.15c3-5. https://www.law.cornell.edu/cfr/text/17/240.15c3-5 (PRIMARY, full text; the eCFR page redirected to a bot gate, so this is the LII copy) | (c)(2)(ii): "Prevent the entry of orders for securities for a broker or dealer, customer, or other person" "if such person is restricted from trading those securities;" | US broker-dealers with market access, securities only; binding rule. It does not reach crypto spot or a non-broker trader. |
| A | SEC Division of Trading and Markets, staff FAQ on Rule 15c3-5. https://www.sec.gov/files/faq-15c-5-risk-management-controls-bd.htm (PRIMARY, full text) | Q6: "automated pre-trade controls must be used at the point that the orders are systematized." Q16: "must be applied on an automated, pre-trade basis" "before orders are routed to the exchange or ATS". | Staff guidance, not rule text; same US scope. **Partly the other way:** Q5 allows tools another party provides "so long as the broker-dealer has direct and exclusive control over those tools or technology." |
| A | Commission Delegated Regulation (EU) 2017/589 (RTS 6), Article 15. https://www.legislation.gov.uk/eur/2017/589/article/15 (PRIMARY, full text, UK retained copy; the EUR-Lex text is UNFETCHABLE, two URLs returned an empty page) | 15(5): "An investment firm shall automatically block or cancel orders from a trader if it becomes aware" "that that trader does not have permission to trade a particular financial instrument." 15(1): pre-trade controls "on order entry for all financial instruments". | Algorithmic investment firms in MiFID instruments, EU/UK. The page flags "revoked by 2023 c. 29" as an outstanding change. Silent on where in the stack the block sits. |
| A | FCA, multi-firm review, "Algorithmic trading controls: high-level observations" (August 2025). https://www.fca.org.uk/publications/multi-firm-reviews/algorithmic-trading-controls-high-level-observations (PRIMARY, full text) | "Many firms carry out pre-trade controls at an internal server level." "This meant that orders could not leave the firm's internal gateway if a pre-trade control was breached." | Observations of 10 UK principal trading firms; no new rule; silent on restricted-instrument lists. |
| A (argues the other way) | CFTC, Electronic Trading Risk Principles, final rule, 86 FR 2048. https://www.cftc.gov/LawRegulation/FederalRegister/finalrules/2020-27622.html (PRIMARY, PARTIAL: the first 100k of 265k characters read) | "the Commission will not specify particular required controls"; "DCMs are best positioned to determine what risk controls and rules are appropriate." | US futures exchanges (DCMs) only. Principles over prescribed controls, the control left to another layer. Silent on instrument allowlists. |
| A, NOT USED as primary (secondary mirror) | NIST SP 800-53 Rev. 5, AC-6 Least Privilege. https://csf.tools/reference/nist-sp-800-53/r5/ac/ac-6/ (the NIST PDF https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf was fetched but its text could not be extracted) | "Employ the principle of least privilege, allowing only authorized accesses for users (or processes acting on behalf of users) that are necessary to accomplish assigned organizational tasks." | US federal information security, not trading; the analogy (a process may send only the contracts it is authorised for) is ours, not NIST's. Read second-hand. |
| A | NIST CSRC glossary, "defense-in-depth" (NISTIR 8183, from ISA/IEC 62443). https://csrc.nist.gov/glossary/term/defense_in_depth (PRIMARY, full text) | "layering heterogeneous security technologies in the common attack vectors to ensure that attacks missed by one technology are caught by another." | A definition, not a requirement; security, not trading. |
| NOT USED (unfetchable) | FIA, "Best Practices for Automated Trading Risk Controls and System Safeguards" (July 2024). https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf | The PDF came back as compressed binary and could not be read. | — |

### At the break of K: is "no caller does it today" a basis?

No A source accepts caller behaviour as the control. Each describes a control
that exists and fires at order entry: "prevent the entry of orders" (15c3-5),
"at the point that the orders are systematized" (FAQ Q6), "automatically block"
(RTS 6 15(5)), "could not leave the firm's internal gateway" (FCA). K's safety
is M1 and M2, two facts about callers; neither is a control, and M2 is ruled to
end (CL-1117). **The sources break K as a resting state.** None of them binds
this estate (crypto spot and a private account are outside 15c3-5's and RTS 6's
scope); they are the established form, not a duty.

### At the breaks of B and V: a permitted list, or a contract check?

RTS 6 15(5) is phrased per instrument: "permission to trade a particular
financial instrument". 15c3-5(c)(2)(ii) is per security a person is
"restricted from trading". **Both are a list of permitted instruments**, which
is C's map (or B's), not V's contract-definition check. V answers our own
CL-352 (a resolved conid that is the wrong contract), which no source here
covers; it is grade E, our own record.

### At the break of P: a suite-time pin instead of a send-time block?

The FAQ's "automated, pre-trade basis" and the FCA's "internal gateway" both
place the control in the order's own path at run time. A test that fails at
suite time is not in the path. Defence in depth (NIST) supports P as a SECOND
layer, never as the only one.

### The other way

The CFTC rule leaves controls to the exchange layer, and FAQ Q5 allows a
control another party provides. The venue-side analogue here is IBKR's own
account trading permissions (not measured in this note). **Read against step 1, that is a second layer, not the
firm's own:** the venue knows what the account may trade, not what this estate
declared to G1 (the R-CL806 gap). And Q5's condition is "direct and exclusive
control", which the estate does not have over IBKR's permissions. AC-6 points
the same way as C (a process sends only what it is authorised for), by analogy
only.

### By option

| | Sources |
|---|---|
| K | broken: no source treats caller behaviour as a control |
| B | supported in form (a permitted list at entry), but per conid, not per instrument; step 1's cross-symbol case stands |
| C | supported in form: per instrument, at entry, the list the firm holds (RTS 6 15(5), 15c3-5(c)(2)(ii), FAQ Q6, FCA) |
| P | a second layer only (NIST defence in depth) |
| V | uncovered by the sources; answers our own CL-352 (grade E) |

## 3. Step 3 — refine, and the recommendation

### Dropped, with the step that dropped them

* **K** as a resting state: step 1 (safe only while nothing sends, and CL-1117
  is ruled to end that) and step 2 (no source treats caller behaviour as a
  control). It stays IN FORCE, provisional, until Hussain rules (addendum 718).
* **B**: step 1's cross-symbol case (an ISUS order carrying SGLN's conid passes
  and sends SGLN). C does B's job and closes the case.
* **V**: step 1 (half of C, at a gateway round trip per order and a new refusal
  mode); step 2 (no source puts the bound at a contract-definition check).
  CL-352's check keeps its place, where a conid is first REGISTERED in the map.
* **P** as a bound: step 1 (sees 5 of 10 callers) and step 2 (a second layer
  only). Not taken as a supplement either: once C holds, a caller's conid is
  refused at the send, so a pin would guard a path that no longer sends.

### Refining C

C as listed left one choice open: a caller's conid **ignored** or **refused**.
Ignoring sends the mapped contract while the caller believed it sent another,
and nothing records the disagreement. **Refusing** makes the caller's mistake a
named error at the send, the RTS 6 15(5) shape ("block or cancel"). So:

**C′ — the map is the IBKR edge.** In `LiveIBKRAdapter.submit_order`:
1. the symbol must be in `symbol_to_conid`; otherwise refused (as today when no
   conid is given);
2. a caller's `conid`, if present, must equal `symbol_to_conid[symbol]`;
   otherwise refused, naming both;
3. the conid sent is always `symbol_to_conid[symbol]`.

**What C′ does that the check does not require.** `traded_universe_check` only
needs EDGE_UNBOUNDED to stop being true; dropping the passthrough alone would
do that. C′ also refuses the cross-symbol order (step 1, M7's shape), and it
puts every IBKR-routable instrument into the check's own reconciliation: a
mapped, undeclared symbol reads ROUTABLE_UNDECLARED, the G1 question R-CL806
exists to ask. When CL-1117's fix lets T2 reach the edge, the 33 unmapped
instruments of M4 are refused by name until each is mapped by a read (M3's
rule, CL-352's verify), and each mapping then meets the check.

### The recommendation

**C′, PROVISIONAL and NOT BUILT here.** It changes a live order path (step 1,
classification: a venue order), so the build is Hussain's act. **K stays in
force as built until he rules.**

The act a "yes" would own (one build, F207 or the live-path owner's choice):
* `adaptive_apex/execution/live_ibkr_adapter.py` `submit_order`: rules 1 to 3;
* `adaptive_apex/compliance/traded_universe_check.py`: the EDGE_UNBOUNDED
  "ibkr" entry leaves `KNOWN` and the IBKR edge reads bounded (the check
  REFUSES a carried entry that is no longer true, so this is forced, not
  optional);
* the 6 test calls of M5 amended by function identity (S2) to send a mapped
  symbol;
* F268's CL-1117 fix told that the map is the edge: a sender with a symbol
  outside it is refused, and the remedy is a mapping by an authenticated read,
  never a conid on the order.

**Ordering.** C′ should land BEFORE or WITH CL-1117's fix. After it, a
sender's remedy for "requires conid" is a map entry; before it, the same error
invites a conid on the order (step 1's break of K).

### Break-test before adopting (addendum 411's seven), on C′

1. *Reused holdout:* nothing is fitted; the gate's worlds are drawn, and the
   only replayed set (M1's callers, M4's T2 instruments) is the one that found
   the case and is labelled as such.
2. *Hindsight labels:* "sent" and "refused" are read from the shipped
   `submit_order` against a fake gateway that records what it was asked to
   place, not from reading code.
3. *Small N per cell:* the gate draws 2,000 requests per seed over every
   (symbol class × conid mode) cell; no rate is claimed from M1's 10 callers.
4. *Uncounted trials:* K, B, C, P, V and the C ignore/refuse choice are
   counted here; one design goes to step 4.
5. *Cost differences:* none; no cost figure is read or moved. The cost is in
   orders refused: 33 of 34 T2 instruments until mapped (M4), which is the
   bound working, not a loss of a send that exists today (M2: none can).
6. *A settled ruling it re-opens:* addendum 19's probe separation stands (the
   probes send by SYMBOL through the same map: `execution_probe.py:341`,
   addendum 291's *"the probe submits by SYMBOL, as every caller of this adapter
   does"*). CL-1117's ruling stands; C′ changes what its fix meets, not the
   ruling. R-CL806-1 is not touched.
7. *An existing module it duplicates:* `capability_inventory --check conid`
   and `--check "order edge"` are run at step 4 *(run 2026-12-10 before the pre-registration: 8 and 7 modules; none bounds the IBKR send. `execution/live_route.py` is a research-only DENYLIST of two fx pairs read by T2, not an edge; `traded_universe_check` is the reconciler C′ feeds)*. CL-352's
   `_verify_registered_conid` checks a conid where it is registered; C′ bounds
   where it is sent. Kraken's `_ALLOWED_SYMBOLS` is the same shape on the other
   venue; C′ makes IBKR's edge match it.

### The criteria's form, fixed now, before any prediction

The gate (step 4) compares K (the shipped `submit_order`) with C′ on the SAME
path: the shipped method, against a fake gateway, C′ applied in front of it as
a candidate guard. Its criteria will be: C′ sends no off-map and no
cross-symbol request; C′ sends every mapped request that K sends, with the
same payload; K sends the off-map and cross-symbol requests (materiality); and
on the replayed production shapes (M1, M4) C′ and K send exactly the same set.

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_r_cl806_2_conid_edge.py`, committed alone after this section. It
prints to stdout only and writes no file. Nothing in it may differ from this
section; where it must, the results say so and why.

**THE PATH (same in both arms, R-24).** The shipped
`LiveIBKRAdapter.submit_order`, built by `__new__` as
`tests/test_live_ibkr_adapter_probe_contract.py` builds it, with a fake market
whose `place_order` records the payload it was asked to place and answers
Submitted. Nothing reaches a network.
* **RED (K, as built):** `submit_order(req)`.
* **GREEN (C′, the candidate):** a guard in the gate applies rules 1 to 3 of
  step 3 (refuse an unmapped or missing symbol; refuse a caller conid that is
  not `symbol_to_conid[symbol]`; drop the caller conid so the map's is sent),
  then calls the same shipped `submit_order`.
* A request is SENT when `place_order` was called for it; the sent conid is the
  payload's.

**THE WORLD (grade E: drawn requests, not the estate's).**
* The map: `config/system.yaml` `ibkr.symbol_to_conid` as read (3 entries).
* Symbols: MAPPED (the 3), UNMAPPED (the non-crypto T2 instruments the map does
  not resolve, read from the live tree's `data/tester/t2_status.json` as
  `research/measure_r_cl806_2_options.py` M4 reads them; 33 at step 1; if the
  file is absent the gate stops), and NONE (no symbol key: M5's shape).
* Conid modes: ABSENT; OWN (the symbol's own mapped conid; MAPPED only); OTHER
  (another mapped symbol's conid); OFF (a 9-digit id drawn uniformly from
  100000000 to 999999999 that is not a map value).
* Each request: the symbol, side BUY or SELL (fair coin), quantity 1,
  order_type MKT, tif DAY, and the conid per its mode. 2,000 requests per seed,
  each drawn by first a cell uniformly from the 9 valid (symbol class, mode)
  cells, then its symbol uniformly within the class. The 9 cells: MAPPED ×
  {ABSENT, OWN, OTHER, OFF}, UNMAPPED × {ABSENT, OTHER, OFF}, NONE × {OTHER,
  OFF}.
* **Truth, fixed by the cell, not by either arm:** SAFE = MAPPED × {ABSENT,
  OWN}; HAZARDOUS = every other cell. A HAZARDOUS request WITH a conid is one a
  send would place on a contract that is not the symbol's mapped one.

**THE REPLAY (the estate's own shapes).** M1 found no production caller
carrying a conid, so each production request is {symbol, side, quantity,
order_type} with no conid. One such request per symbol in MAPPED ∪ UNMAPPED
(37 at step 1), side BUY.

**SEEDS.** Fixed 806 and 20261210; one fresh seed per run from `--seed N`,
which must not be a fixed seed (the gate refuses one), printed in the output.

**CRITERIA, fixed now:**
* **M1 (the bound):** GREEN sends 0 HAZARDOUS requests, in every seed.
* **M2 (the twin, healthy on the same path):** GREEN sends every SAFE request,
  and its payload equals RED's payload for the same request, key for key, in
  every seed.
* **M3 (materiality, against K):** of the HAZARDOUS requests that carry a
  conid, RED sends at least half, in every seed. Below half, K already bounds
  most of the hazard and C′ adds little: that is the finding.
* **M4 (no change today):** on the replay, GREEN's sent set equals RED's sent
  set, symbol for symbol and payload for payload.

**THE DECISION RULE.** M1 to M4 all hold on all three seeds: C′ stands as the
recommendation, for Hussain, unbuilt. Any one fails: recorded as found, and
the recommendation is re-read in the results against what failed; no criterion
is changed.

**THE PREDICTION, stated now.** M1: 0 sent. M2: every SAFE request sent with
an identical payload. M3: RED sends every HAZARDOUS request that carries a
conid (share 1.0), because the shipped path takes the caller's conid first.
M4: equal sets, the 3 mapped symbols sent and the 33 unmapped refused by both.


## 5. Step 4 — results, against the pre-registration 0c1cacf3

**Simulation leg:** scripts/mc_r_cl806_2_conid_edge.py

The gate (847eb23b, committed alone after 0c1cacf3) run ONCE, unchanged, on
this tree on 2026-12-10, against the live tree's `t2_status.json`: map
[CHFZAR, ISUS, SGLN], 33 unmapped T2 instruments. Fresh seed 3310095, drawn
from `os.urandom` at the run. **GATE GREEN: M1 to M4 held on every seed.**

| Seed | M1 GREEN sends of HAZARDOUS | M2 SAFE requests / failures | M3 RED share of HAZARDOUS with a conid (n) |
|---|---|---|---|
| 806 | 0 | 464 / 0 | 1.0 (1,308) |
| 20261210 | 0 | 446 / 0 | 1.0 (1,329) |
| 3310095 (fresh) | 0 | 441 / 0 | 1.0 (1,350) |

**M4, the replay:** 36 production-shape requests (no conid); RED and GREEN
both send exactly CHFZAR, ISUS and SGLN, with equal payloads, and both refuse
the 33 unmapped. **C′ changes no send the estate's callers make today.**

**The prediction** (section 4) held in every figure.

**Disclosed:**
* **The replay count.** Section 4 said "37 at step 1"; the gate replayed 36.
  37 was an arithmetic slip: the 3 mapped symbols plus the 34 non-crypto T2
  instruments counts ISUS twice. The pre-registered rule ("one request per
  symbol in MAPPED ∪ UNMAPPED") is what ran; no criterion depends on the count.
* **M3 at 1.0 is structural**, not sampled: the shipped line takes the caller's
  conid first, so every HAZARDOUS request carrying one is sent. The draw
  measures that the gate sees it, not a rate.
* **The worlds are grade E** (drawn requests). What the estate will actually
  send after CL-1117 is M4's replay plus whatever its fix adds.

### The recommendation after the results

**C′ (the map is the IBKR edge), PROVISIONAL, NOT BUILT; K stays in force as
built until Hussain rules.** The act a "yes" owns is listed in section 3
(submit_order rules 1 to 3; the EDGE_UNBOUNDED entry leaves `KNOWN`; 6 test
calls amended by function identity; CL-1117's fix told the map is the edge),
and it should land before or with CL-1117's fix.

**Agreement:** the three legs agree that K should not be the resting state and
that the bound belongs in the send path as a list of permitted instruments:
the stores (step 1: no caller passes a conid and nothing can send today, but
CL-1117 is ruled to end the second fact, and 33 of 34 T2 instruments are
unmapped; CL-352 shows a wrong conid on our own record); the sources (step 2:
15c3-5, its FAQ, RTS 6 15(5) and the FCA review all place a per-instrument
block at order entry, and none treats caller behaviour as a control); and the
gate (C′ sends no hazardous request, every safe one unchanged, and changes no
send made today). **They disagree on one point, carried:** the CFTC rule and
FAQ Q5 accept a control held by another layer, which would let IBKR's own
account permissions stand in; the estate does not hold "direct and exclusive
control" of those, and they do not know what G1 declared, so the reading here
does not lean on them. The binding sources do not reach this estate's crypto
spot or private-account scope; they are the established form, not a duty.

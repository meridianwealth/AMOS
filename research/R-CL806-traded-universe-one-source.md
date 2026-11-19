# R-CL806 — the traded universe is typed by hand and nothing compares it with what can be sent

F207-TRADED-UNIVERSE-ONE-SOURCE, row CL-806 (carries register row G40
`CP-UNIVERSE-TWO-SOURCES`), session A12, worktree wt-A12, 2026-11-19.
Researched and built at ec84e989.

## 1. Route (R4)

**The claim, with its file and quote.** `config/system.yaml` (compliance block):
*"KNOWN ACCEPTED RISK (open item #43, drafted 2026-08-05): this is a SECOND
place instruments are named, alongside the eligibility registry itself. Two
sources for one fact is R-002's shape. Accepted knowingly; nothing structurally
prevents the two drifting apart today."* The vault row G40 adds that its own
revisit trigger (*"revisit before the traded universe grows past one
instrument"*) fired on 2026-08-20, when the universe became `[BTC-USD, XRP-USD]`.

- Step 1, our own data: `data/forward/fills_unattributed.jsonl` (live tree) holds
  11 Kraken fills on four pairs: XXBTZUSD 4, XXBTZGBP 4, XXLMZGBP 2, USDTZUSD 1.
  BTC-GBP has filled, and it is not in the traded universe.
- Step 2, the docstrings: `config.get_traded_universe`'s docstring says what the
  key is for. It scopes G1 (ARCH-06 §43). `EligibilityRegistry.__init__`'s
  docstring says the same. Neither claims the key is the set the order paths
  send.
- Step 3, provenance and its scope: the yaml cites Approval Pack v1.0 line 64
  (*"the traded universe is BTC-USD only"*) and the 2026-08-20 ratified
  expansion. **The scope of that provenance is G1's question and Milestone 8's
  breadth.** The order edges were never inside it.
- Step 4, who consumes the value: three code readers. They are
  `eligibility_registry.build_default_registry` (G1 scope),
  `screening_store.load` (passed through) and `alerts/rules.stale_traded_series`
  (the stale-series alarm).
- Step 5, the store of what happened: step 1's fills. Real orders went to a pair
  that G1 does not scope.
- Step 6, the ledger: addendum 604 folded legacy #43 into G40. Addendum 399
  counted 40 references, and no sweep was ever recorded.
- **Answered at step 5.** The defect claim SURVIVES, but in a different shape
  from the one the row records (section 2).

## 2. Differential

- **(A) As recorded: the traded universe and the eligibility registry are two
  lists with only a one-way check.** Measured: the records are BTC-USD/kraken,
  XRP-USD/kraken, SPUS/ibkr and ISUS/ibkr, and the declared set is
  {BTC-USD, XRP-USD}. The registry is MEANT to hold more than the universe:
  the yaml's own text says *"SPUS and ISUS both have records and neither is
  traded, which is precisely the distinction this key exists to make"*. So the
  one-way check (declared, therefore record) is the correct direction for G1.
  **(A) is mostly not a defect.**
- **(B) The universe is never compared with the order EDGES, meaning what a
  venue adapter will actually send.** Measured on this tree:
  `LiveKrakenAdapter._ALLOWED_SYMBOLS` = {BTC-USD, BTC-GBP}, and
  `ibkr.symbol_to_conid` = {SGLN, ISUS, CHFZAR}. XRP-USD is declared and
  the Kraken edge refuses it. BTC-GBP is routable and has filled, yet G1 never
  asks about it, and it has no eligibility record. **The evidence that
  separates (A) from (B) is the fills store: real orders reached a pair that is
  outside the declared set.** That is (B), not (A).
- (C) A dead fourth list: `config/allowlist.yaml`, which names BTC, ETH, AAPL,
  MSFT, EURUSD and others, is read by no code. A grep of adaptive_apex, scripts
  and tools for `allowlist.yaml` found nothing. It is real, but it is a stale
  document, not the gap.

## 3. Gap

**What is missing:** a check that compares the declared traded universe with
each venue's order edge and with the eligibility records, and that fails on a
disagreement nobody has carried. **What the system does today without it:**
the three lists drift silently. A symbol added to an adapter is never asked
about by G1. A symbol declared traded can be one that no path can send, and
`universe_applicability` and breadth count it anyway. The only check,
`g1_ready`'s missing-record blocker, sees one direction of one pair.

## 4. Classification

The check REPORTS and refuses at suite time. It does not change the universe,
any adapter's edge, any eligibility record or G1's verdict, and `g1_ready` is
untouched. **Resolving a disagreement IS the universe class, so none is
resolved here.** Each measured one is carried in `KNOWN` with its basis. The
two that have no ruled basis are provisionals for Hussain:

- **R-CL806-1:** XRP-USD is declared but unroutable. The default kept is
  "declared ahead of routing", because G1 asking about more instruments is the
  conservative direction.
- **R-CL806-2:** the IBKR edge is unbounded. `submit_order` takes
  `order_request["conid"]` before it consults the map, and no caller passes one
  today.

There is no new number in a decision path, no external send and no rewrite of
an append-only file.

## 5. Pre-mortem

*Assume it failed in a month. Why?*

- A third venue adapter is added and `order_edges` never learns of it. The
  mitigation is that the docstring names both edges, and adding an adapter is
  a reviewed act. **This stays a residual risk.**
- `KNOWN` grows by habit, with every new disagreement pasted in. The mitigation
  is that each entry needs a basis of more than 20 characters and a stale entry
  is refused. Review is still the only guard on the basis's truth.
- The closure set does not select the test when only `config/system.yaml`
  changes. The nightly full suite does select it, so drift is caught within a
  day rather than at the commit.

## 6. Sources (graded)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | RTS 6 (Reg. (EU) 2017/589) Art 15(5), legislation.gov.uk UK copy | the firm must block orders where the trader *"does not have permission to trade a particular financial instrument"* | MiFID algorithmic firms, and the permission is per trader. It is silent on how many lists exist. The EU text was not read; the UK copy is marked revoked. |
| A | SEC Rule 15c3-5(c)(2)(ii), 17 CFR 240.15c3-5 | controls must *"prevent the entry of orders for securities"* a person *"is restricted from trading"* | US broker-dealers, securities only |
| A | SEC staff FAQ on 15c3-5 | the controls are *"automated, pre-trade ... before orders are routed"* | Same scope as above. It is staff guidance, not rule text. |
| A | SEC press release 2013-222 (Knight Capital) | the firm had no control *"immediately prior to its submission of orders"*, and an account was not linked to firm-wide controls | One case, about exposure rather than eligibility |
| A | FCA multi-firm review, algorithmic trading controls (2025) | in good practice, orders *"could not leave the firm's internal gateway"* when a pre-trade control was breached | UK wholesale algorithmic firms |
| B | Gresham Technologies blog (sells reconciliation and data-integrity software) | a golden source still needs its downstream copies reconciled | Reference-data operations, not trading controls; no measurement |
| C | WatersTechnology, "Questioning the golden standard" | multi-source methods may not reach the quality they promise | Paywalled anecdote |
| A | NIST CSRC glossary, defence in depth (from ISA/IEC 62443) — **argues the other way** | independent heterogeneous layers catch *"attacks missed by one"* | Security, not trading. It favours independent checks, not one list. |

Decide on A: the binding requirement is a pre-trade block at the ORDER EDGE on
instruments that are not permitted. **That is the edge-to-approval direction,
which the old check never looked at.** No A source rules on one list versus
reconciled lists. B shapes the choice toward one master with its copies
reconciled. NIST argues for keeping independent layers, which is why the
adapter allowlists are not collapsed into the universe here. Which direction
of disagreement matters is unsourced; grade E.

## 7. Reconciliation

- **The code** holds three lists: the declared universe, two order edges, and
  the eligibility records.
- **The vault** (G40) wants one source, or a CHECK that fails on disagreement,
  plus a swept rather than sampled reference count.
- **The research** puts the binding control at the order edge.
- **Why they disagree:** the 2026-08-05 risk was written about the registry
  pair, before any adapter had a second symbol. That is a stale document, not
  an overturned assumption. The adapters gained symbols for probes, outside
  the ladder (addendum 19), and nobody re-read the risk.
- **Reconciled picture:** keep the independent lists (NIST, and the probes'
  ruled separation) and reconcile all three by a two-way check, with every
  known disagreement carried with its basis.

## 8. Own measurement

Measured on this tree at ec84e989, with `py -3.14 -m
adaptive_apex.compliance.traded_universe_check`. The result is 9 findings, all
carried:

- ROUTABLE_UNDECLARED: BTC-GBP on kraken; CHFZAR, ISUS and SGLN on ibkr.
- DECLARED_UNROUTABLE: XRP-USD.
- ROUTABLE_UNRECORDED: BTC-GBP on kraken; CHFZAR and SGLN on ibkr.
- EDGE_UNBOUNDED: ibkr.

The fills store (live tree) is in section 1. The conid passthrough is
`live_ibkr_adapter.py` `submit_order`. A grep for `"conid":` or `conid=` across
adaptive_apex and scripts finds no caller of `LiveIBKRAdapter` passing one.
Those scripts post to the gateway directly: `ibkr_cost_preview.py` is a probe.

**The sweep, rather than a sample.** `traded_universe` appears in 17 files
under adaptive_apex, scripts and tools:

- Three are code readers, named in section 1, step 4.
- `config.py` holds the getter.
- `config_resolution.py` holds the KeySpec.
- `eligibility_registry.py` holds the scope.
- The other 11 mention it only in comments and docstrings: crypto_screening,
  cost_registry, venue_fee_measure, parameter_store, pipeline,
  universe_applicability (which also holds the key-name constant),
  universe_state, apex_harness_m11, decline_staleness, emit_register_rows,
  measure_pilot_trade_unit and prove_door_record_live.

`tests/test_universe_applicability.py` keeps the stale name
`test_the_traded_universe_still_has_exactly_one_member`. It is left as is,
because renaming a test is S2's territory and is not this gap.

## 9. Simulation

`scripts/mc_cl806_universe_reconcile.py` exercises the shipped `reconcile` and
`find`. It draws 2,000 worlds per seed from a 12-instrument pool, sets `KNOWN`
to each world's own findings, and then applies one drift: add-to-edge,
add-to-declared, drop-from-edge or drop-from-declared.

**The first run scored every drift**, and drop-from-edge read 0.994 and 0.996
on the fixed seeds. Inspection showed that each miss was a drift that leaves
every typed relationship unchanged. The example is an instrument dropped from
one venue while it stays declared, routable and recorded at the other. That is
correct silence, not an escape. The gate was then scored against the truth,
which is whether the disagreement set changed:

- I1, truth-changing drifts refused: 1.0 in every kind, on fixed seeds 806 and
  11 and fresh seed 20261119.
- I2, healthy worlds passing: 1.0.
- I4, truth-preserving drifts passing: 1.0, with n = 1 and n = 3.
- I3, the RED plant `--plant-one-way` (the check that existed before): it
  refuses **0.0 of add-to-edge drifts** and 0.07 to 0.08 of add-to-declared.
  That is the gap, measured.

**Coverage of the research.** The research's direction, an unapproved
instrument at the edge, is add-to-edge, and it is caught. The approved but
unroutable direction is caught as well, which the research did not cover
(grade E).

## 10. Break-test (step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not
  applicable. No strategy is judged.
- **Cost differences:** none. No cost figure is read or moved.
- **A settled ruling it re-opens:** none. The 2026-08-20 expansion stands, and
  so does addendum 19's probe separation. R-CL806-1 and R-CL806-2 are raised,
  not settled.
- **An existing module it duplicates:** `capability_inventory --check
  traded_universe` names `universe_applicability`, `universe_state` and
  `config`. The first two measure breadth, not membership agreement. The
  `eligibility_registry` blocker is reused as one of the five kinds, not
  re-implemented. The `.CC` alias is the one `alerts/rules` already owns.

**Agreement:** the code, the vault and the research agree that the binding
place is the order edge, and that a disagreement must fail loudly rather than
be deferred silently. They disagree on one source versus independent lists:
G40 offers either, and NIST argues for independence. The build reconciles by a
two-way check and keeps the lists independent. Which list is right in each of
the two unruled cases (XRP-USD, and the IBKR conid edge) is carried to Hussain,
not resolved here.

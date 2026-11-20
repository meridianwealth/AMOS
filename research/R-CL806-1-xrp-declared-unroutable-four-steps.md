# R-CL806-1 — XRP-USD is declared in the traded universe and no order edge can send it

F207-TRADED-UNIVERSE-ONE-SOURCE, row CL-806. Session A12, worktree wt-A12,
2026-11-20. Four steps, one commit each. amos-assistant, 2026-11-20 ~14:45Z,
on Hussain's word (ledger 6d451fde): R-CL806-1 stays in force as built but was
sent back for not running the four steps; run them in a new note.

## The question

R-CL806-1 is the PROVISIONAL self-resolved at the F207 build (ec84e989,
addendum 1352). It is carried in `adaptive_apex/compliance/traded_universe_check.py`
`KNOWN`, key (DECLARED_UNROUTABLE, "XRP-USD", "*"): *"declared 2026-08-20 under
ratification to scope G1 and unblock Milestone 8's register-gated scenarios;
the Kraken edge was never extended to it. Default kept: declared ahead of
routing (G1 asks MORE, the conservative direction); routing it is a
venue-order act and dropping it is a universe act, both Hussain's"*. The
build's research is `research/R-CL806-traded-universe-one-source.md`.

**The question for Hussain:** XRP-USD is in `config/system.yaml`
`compliance.traded_universe`, and `LiveKrakenAdapter._ALLOWED_SYMBOLS` cannot
send it. What should the estate do about that disagreement?

What is not in question: the reconciliation check itself (CL-806, built and
in force), R-CL806-2 (the IBKR edge, a separate ask), and XRP's Sharia
standing, which this note reads and does not judge (S13).

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| K | As built (provisional R-CL806-1): keep XRP-USD declared; the disagreement is carried in `KNOWN` with its basis. |
| X | Drop XRP-USD from `traded_universe` (a universe act). |
| R | Route it: add XRP-USD to the Kraken order edge (a venue-order act). |
| S | Split the key: one list G1 is asked about, another the order paths may send, each reader taking the one it needs. |
| T | K, with a bound: the carried disagreement is re-raised at a named event (an XRP strategy first passing creation, or XRP's eligibility record expiring). |

### The measurement

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at
ed57429d, by `research/measure_r_cl806_1_options.py` (derived from data).

* **Who reads the key in code** (grep of `adaptive_apex`, `scripts`, `tools`):
  three readers, as the F207 note found. `eligibility_registry.build_default_registry`
  (G1's scope), `screening_store.load` (passed through) and
  `alerts/rules.stale_traded_series` (the stale-series alarm). No order path,
  no creation stage and no Milestone 8 scorer reads it.
* **G1's verdict with and without XRP:** `g1_ready()` = (True, []) for
  {BTC-USD, XRP-USD} and for {BTC-USD}. Today XRP in the scope moves nothing.
* **XRP's eligibility record:** XRP-USD/kraken CONDITIONAL, evidence S4,
  SCREENED, ruling authority None, assessed 2026-08-20, **expires
  2027-02-20**; *"no Sharia authority appointed - nothing on this record is
  certified"*.
* **The stale-series alarm on XRP** (`data/alerts/outbox.jsonl`, keys
  `stale:XRP*`): 18 events over five days (2026-11-11, 13, 17, 18, 20), three
  of them SENT as P1 to Hussain (15m, 1h, 1d), the rest queued, deferred,
  repeated or resolved. Today the 15m series is stale (last bar 2026-11-15,
  480 bars missing); 1h and 1d are fresh.
* **XRP is in active research use, without reading the key:**
  `kc4_pool.jsonl` 341 trials registered and resolved, 2026-08-29 to today
  (78 strategy episodes, 73 pilot adjustments, 2 CSMOM, 123 sweep variants,
  43 edge screens, 21 held-out batches, 1 hold); `bg_progress.jsonl` 1,040
  rows; `bg_parked.jsonl` 40; `regime_loop_calls.jsonl` 17,384 of 173,835
  (10%); one holdout reservation (XRP-USD.CC 8h, reserved today).
* **Demand to trade it:** `bg_passes.jsonl` 0 of 57 passes on XRP;
  `data/paper_test` no file mentions XRP; `fills_unattributed.jsonl` 0 of 11
  fills.
* **The edge:** `_ALLOWED_SYMBOLS` = {BTC-GBP, BTC-USD}, set at d580002e
  (2026-09-03, *"GBP10 live-proven twice"*); its refusal reads *"This adapter
  has not been validated for other symbols."*
* **The cost:** XRP-USD/kraken resolves (schedule KRAKEN_XRP_USD_SPOT_TAKER v1:
  commission 80 bps, fx 20 bps, impact 5.2 spread-bps at USD 1,000).
* **Between a pass and an order:** no reader checks routability (grep for the
  edge, `routable` and `DECLARED_UNROUTABLE` outside the check finds only the
  CL-806 gate). A strategy on XRP that passed would reach the Kraken edge and
  be refused there.
* **Milestone 8:** `runtime/universe_applicability.py` says of itself
  *"WHAT THIS REGISTER RESTS ON NOW: nothing universal"*: its releases of
  2026-08-20 rest on `runtime/universe_state.py`, which does not read the key
  (derived from the code, read today). The yaml's sentence that a second
  member is *"the stated unblocker"* is a history of why XRP was declared,
  not a dependency in code.

### Each option broken

| Option | What breaks it, measured |
|---|---|
| K | Its stated reason (*"G1 asks MORE, the conservative direction"*) moves nothing today: g1_ready is (True, []) with or without XRP. It will move on 2027-02-20, when XRP's record expires and G1 is asked about an instrument nothing can send. The P1 stale alarm has reached Hussain three times in five days about that instrument. A strategy on XRP can pass creation and then be refused at the edge, with nothing in between to say so (0 passes so far, 153 trials carrying a strategy id). |
| X | A universe act, and it re-opens the expansion ratified 2026-08-20. G1's verdict does not change (measured). The stale alarm on XRP stops, yet XRP still feeds 10% of the regime loop's calls and 341 KC4 trials, so its staleness would go unalarmed while research uses it. Milestone 8 does not re-block in code (the register rests on `universe_state`, not the key). |
| R | A venue-order act on an instrument whose record is CONDITIONAL / S4 / SCREENED with no ruling authority (S13: screened, not compliant). The edge says it *"has not been validated for other symbols"*; BTC was validated by two live GBP10 probes and XRP by none. No strategy on XRP has passed (0 of 57 passes), so routing serves no present demand. |
| S | Adds a list to a key whose defect is having two lists (R-002's shape, the F207 note's route). Three readers would each have to choose a list. It partly duplicates `traded_universe_check`, which already names the disagreement. |
| T | Needs a reader of `bg_passes.jsonl` and of the record's expiry inside the check, which the check does not have (it reads the yaml, the edges and the records). Its two triggers are measured: 0 XRP passes today; expiry 2027-02-20. Until a trigger fires it is K. |

### What step 1 leaves for step 2

* Is it sound to declare an instrument in scope for the compliance question
  before any route to trade it exists (K, T), or must the two lists agree (X,
  R, S)?
* What do pre-trade control rules say about an instrument a firm declares but
  cannot send, or can send but has not declared (R)?
* Is a time- or event-bounded acceptance of a known gap an established
  practice (T)?
* Is "one source, readers derive" the known remedy for two lists (S)?

# R-F268 legs (b), (d), (e) — the cash ledger, the outage classifier's caller, IBKR's echo (F268 / CL-809; CL-176, CL-175, CL-179)

Session A11, worktree wt-A11, 2026-12-04. Handed by amos-assistant after the F268 hand-off
(addendum 1622): *"build F268 / CL-809 legs (b) ... (d) ... (e) ... No ruling needed"*. The
three rows' ruling cells read `eng | no` (vault `05-build/open-items.md`, CL-175, CL-176,
CL-179). The three asks of CL-809 (R-CL809-1, R-F23-1, R-CL809-3) are not touched here; their
four steps are `research/R-F268-live-order-path-four-steps.md`.

## 1. Route (R4)

**The claims, each with its file and quote** (the vault cells, re-read at HEAD 890d20ab):

* (b) CL-176: `adaptive_apex/runtime/reconciler.py:139` `def reconcile_cash(self, venue_cash: Optional[float], ledger_cash: Optional[float])`;
  *"no caller supplies `ledger_cash`"*. Re-read: `LiveBot.reconcile` (`runtime/live_bot.py`, the
  per-identity branch) calls `self.reconciler.reconcile(venue_positions=..., local_positions=...,
  venue_orders=..., local_orders=...)` and passes neither `venue_cash` nor `ledger_cash`. Worse
  than the cell says: the venue side is not passed either, although
  `live_kraken_adapter.get_cash` exists (*"the cash leg the reconciler read as CASH_UNOBSERVED by
  construction (addendum 451)"*). **Survives.**
* (d) CL-175: `adaptive_apex/runtime/venue_guard.py:132` `if neutral_ok is None: return UNDETERMINED`;
  `classify_outage` is referenced by no module in `adaptive_apex/` or `scripts/` (grep at
  890d20ab: only its definition, its docstring and `health/benchmark.py:418`'s comment
  *"venue_guard.classify_outage has no caller; no neutral probe (L19.d)"*). **Survives.**
* (e) CL-179: `live_bot.py:819` *"A venue that does not echo client ids leaves it foreign:
  fail-closed"*; *"no client-id handling in the IBKR adapter"*. **Answered at step 5 (the
  store of what happened — git):** commit 7b9af242 (F135 / CL-536, session A8) *"IBKR orders now
  carry cOID, and find_order_by_client_id reads the executions' order_ref and then the session
  list; an unreferenced session order of the instrument is undecidable. The live bot keeps its
  whole-picture fallback for an undecidable IBKR answer."* Re-read: `live_ibkr_adapter.py`
  `payload["orders"][0]["cOID"] = cid` (`:438`), `list_open_orders` maps `order_ref`/`cOID` to
  `client_order_id` (`:296`), `find_order_by_client_id` (`:739`), and `LiveBot._resolve_pending_unknown`
  passes the instrument and handles `LookupUndecidable`. **The claim does not survive: CL-179's
  cell is stale since 2026-11-11.** Recorded, not rebuilt.

Steps that answered: (b) and (d) step 2 (the docstrings name the seam) and step 4 (consumers:
`account_sync.assess` reads `cash_observed`, always False; nothing reads an outage class);
(e) step 5.

## 2. Differential

(b)
1. *No local cash figure exists* (the cell's reading): nothing books a fill's cash. Evidence:
   no `cash_ledger`/`ledger_cash` writer anywhere (grep), and `_journal_fill` books quantity and
   price only.
2. *The venue side is unread*: `get_cash` exists and is never called by `LiveBot`. Evidence:
   the reconcile call quoted above.
3. *A local figure would be wrong by construction* (so the leg should stay unobserved):
   Kraken takes the fee in base or in quote by `oflags` (ledger addendum 451: *"fee in quote on
   buys and in BASE on sells (Kraken's `fcib` default"*), IBKR's fee can be withheld
   (`live_ibkr_adapter` `fee_why`), a repair adopts a position without a priced fill, and the
   bot's account can be shared with the T2 station. Evidence: our own two real Kraken sells
   (`data/tester/probe_sell_leg.json`, `probe2_sell_leg.json`) carry `oflags` `fciq`, `cost` and
   `fee` to 5 places, so a fill CAN be priced exactly when the venue says where the fee went.

Separating evidence: 1 and 2 are both true (both sides missing); 3 is true of SOME events, not
all, so it shapes the mechanism (an event the ledger cannot price makes the ledger say so)
rather than ruling it out.

(d)
1. *No caller*: the breaker's half-open probe (`LiveBot._probe_adapter`) is the one place a
   failure is examined, and it journals `probe_failed` with no class.
2. *No neutral endpoint*: `classify_outage`'s one discriminating input is always None.
3. *The classes would change nothing* (so wiring is cosmetic): addendum 452's design says
   *"Different answers, different actions"*, and Kraken's own page (quoted in `venue_guard`):
   *"all orders will be cancelled when the trading engine comes back from downtime"*. So a
   venue-side outage (THEIRS) invalidates our order picture on return; our-side (OURS) does not
   by itself (the dead-man cancels only resting entries, which `reconcile` already handles).

Separating evidence: 1 and 2 together are the gap; 3 is answered by the Kraken quote: THEIRS
has an action of its own.

## 3. Gap (R3)

**(b) Missing:** a local cash figure, and the venue's cash read, at reconcile. **Today, in its
absence:** every reconcile reports `CASH_UNOBSERVED` and `cash_observed` False; a fee charged
differently from what we booked, an unbooked fill, or a transfer is invisible.

**What the mechanism does that the check does not require:** the reconciler's cash verdict
only needs two numbers. The ledger also (i) knows when it CANNOT know (a fee with no stated
currency, an IBKR fee withheld, a picture repair, a re-read fill) and says UNPRICED with the
reason instead of a number; (ii) seeds only at a quiet, agreed moment (no open, pending or
in-flight order), so a fill in flight is never counted twice; (iii) re-seeds only from
UNPRICED or unseeded, never over a mismatch, so a real drift persists and the drift meter
(`runtime/reconcile_ledger.py` `persisted_since`) ages it.

**(d) Missing:** a caller of `classify_outage`, and a neutral probe. **Today:** the breaker
probes the venue alone; an outage is "probe_failed" whoever's it is, and a venue that comes
back from downtime is traded against a picture the venue's own engine has cancelled.

**What the mechanism does that the check does not require:** journals the class when it
changes (so an outage's side is on record), and after a THEIRS outage holds the bot on
`reconciliation_required` until a reconcile agrees: fail-closed, never an order sent.

**(e)** No gap (step 1).

## 4. Classification

Engineering, `eng | no` on all three rows. No order is sent by anything here; nothing gates on
cash (`account_sync`'s rule *"gating on it would block forever"* stands; the cash verdict is
reported and recorded, never gating). The one new number, `ROUNDING_PER_EVENT` (section 6), is
in a REPORT path, not a decision path. The THEIRS hold makes the bot stricter (a reconcile it
would run anyway on its cadence), never looser. The neutral probe is a TCP connect that sends
no data of ours; the hosts are passed in by the entry points, and with none it answers
UNDETERMINED exactly as today.

## 5. Pre-mortem

Assume this failed in a month. (a) CASH_MISMATCH every reconcile because the live bot shares
its Kraken account with the T2 station: the ledger cannot see T2's fills. It reports, never
gates, so the cost is a noisy drift meter; named as a limit and pinned by a test that a
foreign fill reads as mismatch, not as healthy. (b) Kraken's balance precision is coarser than
the bound: the bound is a priori (section 6), the simulation stresses it, and a wrong bound
shows as a persistent small mismatch, visible, not silent. (c) The neutral hosts are blocked by
a firewall: the probe reads False, OURS is returned while the venue is reachable only if
`public_ok` is also False, so the effect is an extra OURS label; THEIRS's hold is the only
action and it needs the neutral host to ANSWER. (d) A restart loses the ledger: it is not
persisted, by design, and re-seeds at the next quiet agreed reconcile.

## 6. Research, graded

| Grade | Source | What it says, and its scope |
|---|---|---|
| A | Kraken REST API, `SystemStatus` (venue's own page, quoted in `runtime/venue_guard.py`) | *"all orders will be cancelled when the trading engine comes back from downtime"*. Scope: Kraken. The reason THEIRS gets its own action. |
| A | Kraken order `oflags` (ledger addendum 451, *"Kraken `oflags` (A — fee in base on sells)"*) | the fee may be taken in base or quote; `fciq`/`fcib` say which. Scope: Kraken spot. Taken: the ledger prices a Kraken fee only when `oflags` names it. |
| A | Kraken WS v2 `balances` (addendum 451: *"snapshot, sequenced ledger deltas with `ledger_id`/`ref_id`"*) | the venue keeps a sequenced cash ledger; ours is a coarser mirror. Argues the other way: the precise design reads the venue's ledger deltas, not order fills. Not taken now (no WS in the estate, `mc_connectivity` docstring "no WebSocket anywhere"); the fill-based ledger is the REST-cadence approximation and says UNPRICED where it cannot price. |
| B | NautilusTrader live reconciliation (B — sells Nautilus Cloud; quoted in `runtime/account_sync.py`) | skips orders inside an open-check window *"to prevent false positives from race conditions"*. Shapes: seed only when no order is in flight. |
| B | Site Reliability practice, two-endpoint probe (addendum 452: *"remove the shared failure domain, B"*) | a probe that shares our link cannot tell our outage from theirs. Taken: the neutral probe uses hosts outside the venue's domain. |
| E | `ROUNDING_PER_EVENT = 0.0001` quote units per booked event, plus one for the balance | chosen a priori: our own two Kraken sells carry `cost` and `fee` to 5 places (`data/tester/probe_sell_leg.json`: `"cost": "10.00869"`, `"fee": "0.08007"`); a 4-place balance (UNVERIFIED for every asset) rounds each event by at most 0.00005 on each of two legs. Report path only. |

## 7. Reconciliation

Code (the cash leg is built and unfed; the classifier is built and uncalled), vault (CL-175 and
CL-176 name exactly this, `eng | no`; L19's Blocked-on lists both) and research (the venue's
ledger is the truth; a neutral endpoint separates the failure domains) agree on what is
missing. They disagree on one thing: the research's precise cash design reads the venue's
sequenced ledger; the code has no stream to read it with. Why: an unbuilt intent (the WS delta
stream is also named NOT done in L19). The fill-based ledger is the honest REST approximation
because it names every event it cannot price. On (e) the vault disagrees with the code; why: a
stale document (CL-536 built it on 2026-11-11 and CL-179's cell was never revisited).

## 8. Own measurement

Measured on the live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-04:
`data/live/` holds no `order_events.jsonl` and no `reconciliation.jsonl`; `data/live_state.json`
is dated 2026-05-01. So the live bot has not reconciled live since May: nothing on the stores is
moved by this build today, and no live figure can be re-scored. The two real Kraken sells
(`data/tester/probe_sell_leg.json`, `probe2_sell_leg.json`, derived from data) are the only
fills with the venue's own `cost`/`fee`/`oflags`; both read `fciq`.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_cash_and_outage.py

No figure in a decision path moves. `ROUNDING_PER_EVENT` is a new figure on a REPORT path, so it was also simulated, read-only, by `research/sim_f268_cash_ledger.py`: 2,000 worlds x 40
fills per seed, venue truth posting each fill's cost and fee rounded to 4 places, fee in quote
on 70% of fills and in base on 30%. Run 2026-12-04, seeds 268, 809, 20261204 (fixed) and
741852 (fresh), **VERDICT: GREEN** on every seed:

* healthy: MATCHED 2000/2000 on every seed;
* zero tolerance: MISMATCH 1990-1997 of 2000 (false alarms on rounding alone, so the bound is
  needed);
* plants: unbooked fill, fee side wrong, a 0.01 transfer: MISMATCH 2000/2000 each; fee with no
  stated currency: UNPRICED 2000/2000.

Scenarios the research covered and the sim does not: a venue-side adjustment (Kraken's
2026-09-17 *"deposits ... not being credited"*, quoted in `account_sync`) reads as a transfer,
covered; a fill split across two journal keys (a re-read) is covered by the UNPRICED rule in
the bot, tested, not simulated; a shared-account writer is the unbooked-fill plant.

## 10. Plants and break-test

Plants and twins: `tests/test_f268_cash_and_outage.py`, 17 tests, all green on the build; on
HEAD 41fa3419 the file is a collection error (`cash_ledger` absent), and with only the two new
modules copied onto HEAD's bot and reconciler, 13 of 17 fail (the plants, and the twins only
for want of the new keywords). Plants: an unbooked fill and a venue transfer read
CASH_MISMATCH; an unstated fee currency makes the ledger UNPRICED; a seed never overwrites a
priced figure; maintenance at the probe is THEIRS and holds for a reconcile; a dead link is
OURS, THEIRS or UNDETERMINED by the neutral probe's answer; both running entry points wire the
probe. Twins: healthy fills in quote and in base read MATCHED; a healthy venue still closes the
breaker; the constructor tolerance is unchanged without an override.

Break-test (the seven): reused holdout, hindsight labels, small N per cell: no fitted figure,
none apply; the bound's sim is CIRCULAR on one point (its venue rounds to 4 places, the
assumption the bound comes from), stated, and the figure gates nothing. Uncounted trials: one
bound tried. Cost differences: none (no order). A settled ruling it re-opens: **see 11**; none
re-opened by the build itself. An existing module it duplicates: `reconcile_ledger` records,
`account_sync` decides, `venue_availability` routes; none holds a cash figure or calls
`classify_outage` (inventory `--check cash`, `--check outage`, 2026-12-04).

## 11. Finding at build: two owners of the cash gate disagree (R4 (a)); existing behaviour kept

`adaptive_apex/runtime/account_sync.py:85` `DISAGREE = frozenset({MISSING_AT_VENUE,
MISSING_LOCALLY, QTY_MISMATCH, UNIDENTIFIABLE, CASH_MISMATCH})`, against the same module's
docstring: *"Cash that is unobserved on one side is NAMED in the result but cannot be agreement
or disagreement ... The gate is this subset."* The CASH_MISMATCH member was unreachable while
nothing observed cash. Once the ledger observes it, the code would hold the bot on every cash
mismatch (`BLOCKED_BY_RECONCILIATION` returns before exits too), the "cash" identity would be
quarantined at K_MISSES with no repair that releases it, and on an account shared with the T2
station that is permanent. Found by the plant
`test_plant_a_transfer_at_the_venue_reads_mismatch_and_gates_nothing`, RED on the first build.

**Built: existing behaviour stands (G1: "Where the architecture is silent, existing behaviour stands").** Cash has never gated: before this build no reconcile could produce CASH_MISMATCH. So the build keeps that, by the docstring's rule: `LiveBot` hands `account_sync` the
report without its cash verdict (`LiveBot._picture_only`), so cash is reported, recorded and
aged by the drift meter, and gates nothing. `account_sync.py` is not edited (not this build's
surface). No ruling is self-resolved here; whether cash should EVER gate is a question for the record, not decided by this build. **Engineering view, for the record:** keep cash report-only while any second writer can trade the
bot's account; gate on it only with a release (an operator re-seed) and a single-writer
account. **Break-test of the recommendation:** a real fee or transfer drift now never stops
trading, only shows; it is bounded by the bot's own risk limits and by the drift meter's
`persisted_since`, which a person reads. The opposite default freezes a held book with no exit.
Goes to amos-assistant as a FINDING (the contradiction) with this break-test, and the dead member is logged through the door.

**Agreement:** code, vault and research agree on what was missing (no ledger cash, no venue cash read, no classifier caller, no neutral endpoint) and that (e) is built; they disagree twice: the venue's sequenced ledger is the precise cash design and the estate has no stream to read it (an unbuilt intent), and the cash gate's two owners disagree (section 11, a contradiction kept as the finding; the build keeps the existing behaviour that cash never gates).

## 12. CL-1075 built (2026-12-04, later; amos-assistant: "CL-1075 needs no ruling ... Build it next")

The gate's two owners now agree, at the owner: `account_sync.DISAGREE` no longer holds
CASH_MISMATCH (struck in place, dated), matching its docstring's *"The gate is this subset"*.
`LiveBot._picture_only`, the caller-side filter of section 11, is retired, so the rule has
one copy. No behaviour moves: cash has never gated, before 20bcb62f because it was never
observed, after it because of the filter, and now because of the set itself. Plant
`test_plant_cl1075_a_cash_mismatch_is_not_a_picture_disagreement` is RED on HEAD 20bcb62f's
`account_sync.py` and green after; twin `test_twin_cl1075_a_quantity_mismatch_still_disagrees`
is green on both; the bot-level `test_plant_a_transfer_at_the_venue_reads_mismatch_and_gates_nothing`
stays green with the filter gone. Not provisional: the docstring states the rule, and the build
makes the code say it.

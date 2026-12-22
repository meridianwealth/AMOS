# R-F268 — the weekly probe never re-sends an accepted SELL, and its guards hold under -O (F268 / CL-1208, CL-1209)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). Both rows read `Needs a ruling: no`, owner eng. CL-1208
carries Hussain's ruling of 2026-12-09 (ledger addendum 1653): *"yes. these faults should be
logged atleast. they can stay disarmed no problem"*. The probe stays disarmed, and this build
changes nothing about arming. Base bbc2a72f (the tree also holds the CL-1372/CL-1202 build,
uncommitted, which touches neither file).

## 1. Route (R4)

**The claims, with file and quote.**
* CL-1208: `scripts/crypto_probe_run.py` `_probe`, `for attempt in range(3): # the §32 stranding
  guard`. A single `try` wraps `adapter.submit_order(SELL)`, `_wait_closed` and
  `get_order_fills`, and `except Exception` prints `SELL attempt n failed` and submits again.
* CL-1209: the same function, `assert ks["enabled"] is True and not ks["fail_closed"]` and
  three more bare `assert`s.

**The step that answered: step 4 (who consumes).** The venue consumes the SELL. Kraken's own
errors guide (§6) says a timed-out request *"may have been placed despite the timeout"*. The
estate's own classifier, `execution/venue_errors.refusal_of`, already says which answers prove
the order was not placed, and the probe did not ask it. Clause (a) applies: the probe disagrees
with the venue's documented behaviour and with every other sender (T2, CL-536; the bar loop,
`submit_resolution`).

## 2. Differential

* G1 (CL-1208): look the earlier SELL up by client id before re-sending. The probe sends no
  client id, and adding one changes the order shape on a disarmed path. Rejected for now.
* G2 (CL-1208): separate the SEND from the READS. Re-send only a SELL the venue's answer proves
  it did not place (TRANSIENT). Record and stop on AMBIGUOUS (it may exist) or PERMANENT. Once a
  SELL is accepted, retry the reads only. **Chosen.** It is the rule T2 and the bar loop follow.
* G3 (CL-1209): `if not ...: raise` at each guard, through one helper `_halt_unless` raising
  `ProbeHalt`. **Chosen.** No other sender depends on asserts (the row's census: 0 elsewhere).

## 3. Gap (R3)

**Missing:** (i) a distinction between a SELL the venue never took and one whose outcome was
not read; (ii) guards that survive the interpreter's optimisation flag. **Today:** a failed
status read sends a second market SELL (the audit's fixture: BUY, SELL, SELL). Under `-O` a
HALTED switch sends.

**What the mechanism does that the check does not require:**
* Each stop writes a record naming what is unknown: `SELL-UNKNOWN-NOT-RESENT` with its rejection
  class, `SELL-SENT-UNREAD` with the order, or `FAILED-OPEN-POSITION`. Each carries the action
  the operator must take.
* The fourth guard (notional within the authorised bound) now says the figures in its halt
  message.

## 4. Classification

No number moves: the three attempts and the 3 s pause are the existing ones, and the guards'
conditions are unchanged. It only stops where the probe used to re-send, and halts where `-O`
let it through. No venue, instrument, universe, compliance, §51/§46.3 or append-only change.
Arming stays as ruled (addendum 1653).

## 5. Pre-mortem

* A TRANSIENT class that in fact placed the order: `venue_errors` classes a SUBMIT failure as
  TRANSIENT only where the answer proves the engine refused it (its own docstring: *"an ORDER
  SUBMIT that failed for any reason that does not prove the engine refused it is AMBIGUOUS"*).
* An open position after an UNKNOWN stop: it is recorded with *"check Kraken for the SELL
  before any close"*. The probe is a GBP 10 round trip and disarmed.

## 6. Research, graded

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, "Error messages", docs.kraken.com/exchange/guides/general/errors.md (Kraken sells the exchange service) | `EService:Deadline elapsed`: *"The request timed out before the trading engine processed it"*; *"Before retrying, check `OpenOrders` — the order may have been placed despite the timeout."*; the handling table: *"Check `OpenOrders` before retrying — the order may have placed"*; *"Any `EOrder:Insufficient*` ... do not retry immediately"* | G2: a timed-out submit is not proof of absence and is never re-sent blind; an insufficient-funds refusal is not retried at once (PERMANENT stops) |

**Read depth (addendum 1833):** read WHOLE by this session, 2026-12-22, from the raw markdown
the docs serve (curl, 12,429 bytes, sha256 prefix `ac8a12125222`; A9's read of the same URL
earlier today recorded `0f480730e1a5`, so the page changed or was served differently between
the two reads). Every quote above was found verbatim in it.

**Argues the other way:** the same page recommends *"Retry with exponential backoff"* for
`EService:Unavailable` and `EGeneral:Internal error`. Those retries are what TRANSIENT keeps.
The probe still re-sends a SELL the engine refused for a transient reason.

**NOT USED:** the Python language reference on `assert` under `-O`. It was not read in full this
session. CL-1209 rests instead on the executed fixture (§9): the same HALTED switch sends under
`-O` on HEAD.

## 7. Reconciliation

* Code: every other sender already separates a decided refusal from an unknown one; the probe
  kept the older pattern.
* Vault: the two rows, and addendum 1653 (log them, keep the probe disarmed).
* Research: the venue's own guidance.

All three agree. The disagreement was the probe's code.

## 8. Own measurement

Derived from data, live tree, 2026-12-22:
* `data/governance/probe_authorisation.json` is absent, so the probe is unarmed (the row's
  2026-12-09 reading, re-checked).
* A Grep for a statement-start `assert` over the order-path files finds the probe's four and no
  others; `tests/test_f268_probe_sender.py::test_plant_cl1209_no_guard_is_a_bare_assert` now
  pins zero in the probe.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_probe_sender.py. On HEAD bbc2a72f: 4 plants
RED and 3 GREEN (`research/data/R-F268-probe-sender/plants_on_head_bbc2a72f.txt`).
* The `-O` child-interpreter plant reproduces the audit: with the flag the HALTED switch let the
  probe send; without it, it halted.
* The failed-status-read plant reproduces BUY, SELL, SELL.

After the build: 7 passed. With the probe's neighbours (`test_cl796_kill_scope_consumers`,
`test_cl810_live_path_residue_def`, `test_f105_money_path_root`): 62 passed. No figure moves,
so no `scripts/mc_` gate is owed.

## 10. Break-test

Holdout, labels, N, trials, cost: none apply. No settled ruling re-opened: arming is untouched,
and addendum 1653 stands. No module duplicated: `venue_errors.refusal_of` is called, not
restated.

**Agreement:** the venue's guidance, the estate's other senders and the two rows agree. The
plants show both defects closed.

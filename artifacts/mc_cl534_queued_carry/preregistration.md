# Pre-registration — MC gate for CL-534 (F134): the carried-decision reader grades a QUEUED carry

Written 2026-11-11 by session A7, BEFORE `scripts/mc_cl534_queued_carry.py`
and before any change to `adaptive_apex/testing/pending_carry.py`. The gate
hashes this file's LF bytes and refuses to run on any other text.

## What is under test

`adaptive_apex/testing/pending_carry.py`: `carry_events` and `judge`, run on
state ledgers and telemetry rows written by the REAL delayed twin
(`t1_paper.step_paper` and `t1_paper.step_paper_averaged`, each handed a
`FillDelay`) over seeded sub-day worlds. A tester cycle is a call with a
rolling window, as in the CL-412 gate.

## The token rule (the reader's oracle, stated before the reader exists)

Every order in a state row's `pending_orders`, followed by a row of the same
strategy that advanced `last_date`, is ONE carried token. It must end in
exactly one place:

* dropped with the whole queue by the stale rule (`pending_expired`) — correct
  exactly when the first bar the resuming call processed is not the series'
  next bar after the decision row's `last_date` (or the window lacked it, which
  the record witnesses);
* still in the resuming row's queue — correct exactly when its `due_at` is
  after the close instant of the resuming row's `last_date`;
* filled — correct exactly when the fill bar is the FIRST bar processed in the
  resuming call whose close instant is at or after `due_at`; an order the
  position would not move books no fill and is owed none.

The reader places the due bar from the close instants and the series dates it
is handed. It never calls the engine's `_carried_is_stale`, `_from_iso` or
`_stale_queue` (the Knight and Leveson 1986 failure mode: an oracle written
from the same code fails with it).

A one-bar `pending` carried into a row written by the delayed path (the step
that first reads a delay) is one token too, due at its decision bar's close
plus the resuming row's `fill_rule.delay_s`.

## Arms

healthy: the engine as committed. Engine plants (each must read RED by I1 and
be detected by I2): `no_guard` (the stale rule never fires), `expire_always`
(it always fires), `late` (every due instant read one bar late), `early` (every
due instant read as the decision close). Store plant: `vanish` (the fill rows
of carried orders are removed from telemetry and `trades_this_step` lowered to
match). Reader plant: `blind_reader` (the reader as it was at 8dc7cfa0: one-bar
`pending` only), which must read RED on the healthy engine by I3.

## Invariants

* I1 healthy: zero violations and zero UNVERIFIABLE over every world.
* I2 for each engine plant: every world in which the plant changed a token's
  graded outcome reads at least one violation of the plant's kinds; at least
  20 such worlds a seed. A changed expiry counts only where the SERIES can
  grade it (CL-412's Amendment 1: a window-only expiry is invisible to a
  store-only reader). Kinds: no_guard MISSED_STALE; expire_always
  WRONG_EXPIRY; late MISTIMED or STUCK; early MISTIMED.
* I3 coverage: the number of queued-carry events equals the number of carried
  tokens counted from the state rows independently of the reader.
* I4 exactly one verdict per event; the verdict counts sum to the events.
* I5 arms are exercised: at least 20 each of CARRIED_ON, a queued token
  FRESH_CONSUMED, and a queued token EXPIRED_STALE, a seed.
* I6 the first 25 worlds re-run identically.
* I7 vanish: every world with a filled actionable carried token reads VANISHED
  with telemetry; without telemetry (the count fallback) a world reads VANISHED
  wherever the lowered trade count falls below the carried fills owed.
* I8 conversion: every world that switches from the next-close rule to the
  delayed rule mid-life reads no violation at the switch, and at least 20 such
  switches carry a pending decision, a seed.

Seeds: fixed 20261111, 534, 134; a fresh seed by `--seed N`. 300 worlds a seed.
A failed invariant is reported as found. Any change to an invariant after the
first run is recorded below as a dated, post-hoc amendment and never edited
into the text above.

## Amendments

(none)

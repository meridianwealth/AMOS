# Pre-registration — CL-412 carried-decision reader (F106), written 2026-10-27 before the gate's code

Session adaptive-apex-oneclick-prod-18. The reader under test is
`adaptive_apex/testing/pending_carry.py` (`carry_events`, `judge`). The engine
is the REAL `adaptive_apex/testing/t1_paper.step_paper`, unmodified on the
healthy arm.

## Worlds
Per seed, 300 worlds. Each world: a daily series of 120-260 bars, calendar
drawn as 7-day (crypto-like) or weekday-only (equity/fx-like, Friday to
Monday is one bar); a seeded date->signal map (P(long)=0.5, persistence
drawn in [0.5, 0.95]) patched in for `_rule_signals`, so signals do not
depend on the window and only the carry mechanism varies; a call schedule
that advances one bar with probability 1-p and pauses 2-10 bars with
probability p, p drawn in [0.05, 0.35]; and a rolling window per call drawn
from {5, 15, the whole series}. The reader judges against the WHOLE series
(the cache-as-now analogue).

## Arms
- healthy: the engine as committed.
- plant no_guard: `_carried_is_stale` always False.
- plant expire_always: always True.
- plant wall_clock: the committed rule OR more than one calendar day between
  the decision bar and the series' next bar after it.
- plant vanish (store-level): the resuming row of every fresh actionable
  carry has `trades_this_step` set to 0 after the run.
- the OLD tripwire predicate (pending on a row, next advancing row more than
  one calendar day later) read on the healthy arm.

## Invariants (all must hold for GREEN on every fixed seed)
- I1 healthy: zero violations (MISSED_STALE, WRONG_EXPIRY, VANISHED) and zero
  UNVERIFIABLE across all worlds.
- I2 each engine plant: every world in which the plant changed the engine's
  expiry decisions relative to the healthy arm reports at least one violation
  of the plant's kind; at least 20 worlds per seed are affected (the plant ran).
- I3 vanish: every world with a fresh actionable carry reports VANISHED.
- I4 partition: every event receives exactly one verdict; counts sum to events.
- I5 both arms exercised on the healthy arm: at least 20 EXPIRED_STALE and at
  least 20 FRESH_CONSUMED events whose cycle gap exceeds one day, per seed.
- I6 determinism: the first 25 worlds re-run give identical verdict lists.
- I7 (the finding, reported, must be > 0): the old tripwire predicate fires
  on healthy worlds that hold zero violations; its false-alarm share is stated.

## Seeds
fixed 20261027, 412, 106; fresh: --seed N.

## Adoption rule, fixed now
The reader replaces the tripwire only if I1-I7 hold on all three fixed seeds
and every plant arm reads RED. If any invariant fails, the reader is fixed
and the gate re-run on FRESH seeds, the failure recorded; if it cannot be
made honest the tripwire is retired without replacement and that is
recorded instead.

## Amendment 1 — 2026-10-27, POST-HOC, written after the first run on the fixed seeds

**What failed, as registered.** I2 failed for `--plant-no-guard` on all three fixed seeds. The reader flagged 117 of
133, 90 of 108 and 106 of 122 affected worlds. Every unflagged world had the same shape, MEASURED on all three seeds
(17, 18 and 17 expiries): the healthy guard expired the order because the engine's WINDOW lacked the decision bar
(`last_in_series: False`), while the bar the order would have filled on was the decision bar's true successor in the
series. Without the guard, that order fills at the correct bar. The reader, which sees the store and the series but
never the window, reads it as FRESH_CONSUMED, and that is right in substance.

**Why I2 was mis-specified.** It took the guard's decision as ground truth. The guard's first condition ("adjacency
cannot be established") is deliberately conservative, sound but not complete, and the window it reads is not
recorded. The reader cannot be fixed to see it, because the information is absent from the store. That is a LIMIT of
any store-only reader, stated in the module.

**The amended invariants** (the original I2 stays in the record as failed):
- **I2'** The ground truth is the SERIES. A world is affected when the plant changed the expiry of at least one carry
  that the series can grade:
  - for `no_guard`, a healthy expiry whose decision bar's successor in the series is not the bar it would have filled
    on, or whose decision bar is absent from the whole series;
  - for `expire_always` and `wall_clock`, a planted expiry whose decision bar is in the series with its successor equal
    to the bar it would have filled on.
  Every affected world must be flagged, with at least 20 affected worlds a seed.
- **I8** (the blind spot, MEASURED and reported, never a gate): the count of healthy expiries of the window-only shape.
  The other invariants are unchanged.

**Confirmation:** the amended gate is run on FRESH seeds 7, 1027 and 31, which this session had not run, and then on
the fixed seeds for the ratchet. The adoption rule is unchanged.

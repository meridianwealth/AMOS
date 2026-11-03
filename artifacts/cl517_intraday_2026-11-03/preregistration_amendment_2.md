# CL-517: amendment 2 to the pre-registration

Written 2026-11-03 by session adaptive-apex-oneclick-prod-e0, AFTER the decision
runs on seeds 20261103 and 43 (both GREEN, D-517 ADMIT) and BEFORE any run of
the two changes below. `preregistration.md` and amendment 1 are unchanged.

## Why

Hussain ruled both of CL-517's questions after the decision runs:
- **Ledger addendum 1056, R-CL517-1 (the venue scope).**
  - The first sub-day family is scoped to the IBKR FX pairs and US equities.
  - A US name is hunted only once the registry carries a measured quote spread
    for it.
  - London spot gold is the declared second scope.
  - Crypto is not in scope.
  - The scope is dated data, and the first look is ordered by measured net edge.
- **Ledger addendum 1057, R-CL517-2 (the delay bound).**
  - A sub-day decision may be priced at its close plus a DECLARED per-venue delay
    bound while the venue's delay is unmeasured, never smaller than the live
    loop's poll interval.
  - NO_FINE stays a named next-close fallback.
  - A verdict priced on the bound waits on a measured delay before T2.
  - One word reverts it.

The ruling changed what the scope IS. So I4's expected set changes with it. This
is a change of specification by ruling, not a change of the check to suit the
build. The bound is new mechanism and gets its own invariant.

## A4: I4's expected scope, from the ruling

- **IN (symbol and interval injected):** 15m on EURUSD.FOREX and CHFZAR.FOREX.
- **REFUSED, each with its reason named:**

  | Cell | Reason |
  |---|---|
  | 15m SPY.US | WAITING ON A MEASURED SPREAD: no US name is listed as measured today |
  | 15m BTC-USD.CC | out of every venue class |
  | 15m XAUUSD.FOREX | declared second, not admitted |
  | 15m ISUS.LSE | out of every venue class |
  | 1h on an FX pair | |
  | 4h | |
  | 1d | |

- Plant `wide` unchanged.

## A5: I9 BOUND, new, gated

- Every `fill_convention.DELAY_BOUNDS` entry is at least the live loop's measured
  poll interval: 3,600 s, 24 tester cycles a day on each of 2026-10-24 to
  2026-11-02.
- Under the declared bound with no measured delay record, on the planted 4h
  continuous world, the loop's plan targets CLOSE_PLUS_BOUND and prices at least
  one bar executable.
- On the planted 15m world, every bar falls back with NO_FINE or SESSION_BOUNDARY,
  never priced.
- With DELAY_BOUND_POLICY "next_close", the same 4h plan falls back with
  NO_LATENCY.
- A row priced under the bound:
  - with no measured record, reads a `delay_wait_reason` beginning "WAITS ON A
    MEASURED DELAY", and `t2_promotion_gate` given that reason does not pass;
  - with a record that bounds both legs, reads None and is listed by
    `bound_rejudges_due`.
- **Plants, each must read RED:**
  - `nowait`: `delay_wait_reason` returns None;
  - `small`: a bound of 900 s, under the poll interval.

## A6: I10 LOOK ORDER, new, gated

- On planted judged rows where the fx class's mean holdout net Sharpe is BELOW
  the us_equity class's, the us_equity class ranks first and fx second.
- With no rows, the measured-free classes are ordered by registry cost, and both
  read UNMEASURED.
- A class opens only once every class ahead of it holds a look.
- **Plant `fixedorder`:** the order is the file's order, whatever the edge. It
  must read RED.

Seeds, worlds and every other criterion are unchanged.

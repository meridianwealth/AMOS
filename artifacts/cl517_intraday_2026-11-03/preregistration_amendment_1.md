# CL-517: amendment 1 to the pre-registration

Written 2026-11-03 by session adaptive-apex-oneclick-prod-e0. It is written
AFTER the first runs of I1, I2 and I3 and BEFORE any run of I6, which decides
the admission. `preregistration.md` is unchanged, and its sha1 still gates I6.

## What the first runs showed

1. **I3 found a design fault in the HOLD, not in the gate.**
   - Under `decision_roles` as first built, the exit was decided on the bar
     before the session's last bar. Every convention that fills a decision
     inside the next bar therefore held 15 of the published 30 minutes.
   - The 60 s delay held from the entry close plus 60 s to the exit close plus
     60 s: the first quarter-hour. The next-close fallback held the last
     quarter-hour.
   - On a planted continuation world the per-bar means compared two halves, and
     the "fallback share" read 1.54. That number measured nothing.
   - The published exit is the closing auction ("the position ... is closed at
     the market close", their section 3.1). The estate can price that exit only
     as a market-on-close order on a pre-close signal, which is CL-479's open
     side question (R-CL476-1 names it). This session does not adopt it.

2. **The `leak` plant was too weak to test causality.**
   - It compared the session's last price with the previous close. That agrees
     in sign with the honest signal on most days, so it moved one decision in
     2,560 bars.
   - A causality plant must read the future in a way that changes decisions.

## The amendments, fixed before the re-run

- **A1, the hold, by venue class** (in `intraday_session.decision_roles`):
  - **CONTINUOUS venue:** HOLD runs to the bar closing at the day's end.
    Every bar i after the entry with t_i + step <= c is held, so the exit is
    decided on the day's final bar. Under a bounded delay the position spans
    [c - 30 + L, c + L], the published half-hour shifted by the delay.
  - **SESSION venue:** HOLD is unchanged (t_i + 2 step <= c). It must be flat
    before the close, and the auction exit is CL-479's.
  - The quarter-hour this costs is a LIMIT recorded in the addendum.
- **A2, I3 reads per TRADE, not per bar.** The P&L is summed over each entry's
  trading day. The criterion becomes:
  - on a planted CONTINUOUS (UTC-day) world with the continuation planted, the
    mean per trade under a 60 s delay is more than 3 se above zero;
  - on its null world, it is within 3 se of zero.

  The next-close fallback's share of the delay's mean is REPORTED (the cost
  CL-517 names). The planted session world's two shares are REPORTED too: the
  delay's and the fallback's quarter-hours.
- **A3, the `leak` plant:** the entry reads the sign of the hold's own future
  return (the day's last bar against the entry bar). This is the plant I1 must
  catch.

I1, I2, I4, I5 and I6's criteria, worlds and seeds are unchanged.

# CL-517: pre-registration of the gate and the admission decision

Written 2026-11-03 by session adaptive-apex-oneclick-prod-e0, BEFORE any run of
`scripts/mc_cl517_intraday_family.py`. Its sha1 is in `prereg_sha1.txt` beside
it. The gate refuses to run I6 when the file no longer hashes to that sha1, with
line endings normalised.

## The question

Should `intraday_momentum` be admitted beyond the momentum first pass on 15m
cells? It is Gao, Han, Li and Zhou's (2018) first-half-hour signal, long only,
held over the last half-hour. Admitting it takes the theme from 8 to 9 looked
variants on such a cell.

The family was chosen from the literature WITHOUT reading any return on our
stores (`research/R-CL517-intraday-horizon.md` section 2). Only mechanics were
measured, positions only (`mechanics.json` beside this file):
- phi against each momentum first-pass variant: median -0.003, max 0.042 over 9
  series and 8 variants;
- turnover 0.039 per bar (median);
- a one-bar hold at the decision level.

## The world (C1's W2 world, as CL-473's I6, with this family's measured overlap)

- **Old theme variants:** 8 (the momentum first pass), equicorrelated at rho
  0.45 (C1's value).
- **New variants:** k_new in {0, 1}.
  - Correlation with each old variant: 0.0, derived from data. The measured
    median phi is -0.003. An independent new statistic adds the most to the
    family's maximum, so 0.0 is the stricter test of the counting.
- **Other admitted rules on the cell:** 6, at correlation 0.2 with the theme (C1).
- **Re-asks and edge:** R = 6 re-asks, a judged share of U = 0.30, and an edge
  shift of 2.5 (C1's values).
- **REPS:** 4,000 per arm.
- **The door's bar:** the 95% quantile of the null maximum over EVERY admitted
  (looked) statistic.

## Decision rule D-517, fixed now

- **Admit (k_new = 1)** if and only if the FWER at k_new = 1 has a one-sided 95%
  upper bound (p + 1.645 se) at or below 0.05.
  - This is the bar Hussain ruled for widening a theme (CL-254, ledger addendum
    723).
- **The power loss on an old-variant edge is REPORTED, never gated.**
- **A tie, or a run that cannot compute, goes to the default arm:** no admission.

## The counting twin (the plant)

The same world, with the door's bar computed over the 8 old variants plus the 6
others, while all 9 theme variants are looked. The pre-registered expectation is
that its FWER exceeds the counted door's by more than 2 se. If it does not (as
in CL-473, where the twin stayed under 0.05), the plant is the NO-DOOR bar (a
single-test z of 1.645), and it must read RED.

## The other invariants, each fixed before its first run

| Invariant | What it checks |
|---|---|
| I1 CAUSAL | At EVERY bar of a 60-trading-day window on SPY, AMD, BTC-USD, EURUSD (real stamps) and on the planted positional series, the rule's position from the prefix through that bar equals its position from the whole series. Plant `leak`: the rule reads the session's last bar. It must read RED. |
| I2 PUBLISHED | On a planted clock-aligned US session across both 2026 DST changes and a half day, every entry decision lies at 15:30 New York (12:30 on a half day), its signal reads the 10:00 bar and the previous session's 16:00 bar, and the positions equal an independent reference written from the paper's definitions in local time. On a planted POSITIONAL series (EODHD's every-third-5m cut, with a phase change at a gap), every decision lies within one bar of those instants. Plant `utc`: a fixed UTC-5 New York. Plant `positional`: the window by bar count. Each must read RED. |
| I3 FILL | On a planted world whose last half-hour continues the first half-hour, the rule's gross mean return is positive, more than 3 se, under a 60 s delay priced from planted minutes. The next-close fallback captures a smaller share of it, which is reported: this measures what CL-517 says the fallback costs. On the null world the mean is within 3 se of zero. Plant `sign`: the rule enters on a FALL. It must read RED. |
| I4 SCOPE | 15m on .US, .CC and .FOREX is admitted with the symbol and interval injected. 1h, 4h, 8h and 1d are refused. A suffix with no owned trading day (.KO) is refused. |
| I5 PLAN | With a bounded delay and planted minutes, every 15m decision inside a session is executable. A decision whose next bar opens the next session falls back with SESSION_BOUNDARY. Without a delay, a session venue reads INTRADAY_SESSION and a continuous venue NO_LATENCY. A 4h bar's close instant is its stamp plus one hour. Plant `fourh`: stamp plus 4 hours. It must read RED. |
| I7 DETERMINISM | Two runs give the same record, byte for byte. |
| I8 CADENCE | Reported only, never gated. On real calendars, the share of entry decisions an hourly cycle at a uniform phase acts on before the hold ends, and the share of exits it fills after a session venue's close. |

## Seeds

- 20261103 decides.
- 43 repeats.
- The fresh seed is the run day's ordinal, reported only.

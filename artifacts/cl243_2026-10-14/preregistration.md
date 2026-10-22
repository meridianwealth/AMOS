# PRE-REGISTRATION — CL-243, the split-confirmation window

*Written 2026-10-14 by session `fix-cost-block-round-trip` BEFORE any
candidate design was measured. Nothing below was changed after a figure was
seen; the measured results are in `research/R-CL243-split-witness-window.md`
and the raw rows beside this file.*

## 0. THE GAP, NAMED (R3)

**What is missing.** A reading that can confirm a vendor split record in the
first trading days after it, on a `.US` intraday series. `witness_shift`
(`adaptive_apex/series/split_adjust.py`) splits its before/after windows at
the record's effective DATE and skips `WITNESS_GAP = 2` days each side, then
requires 3 days in each window — so it needs 5 witness-available trading days
at or after the split before it can read at all, and returns `None` until
then.

**What the system does in its absence.** The record falls to the noise rule,
which refuses it for one of two stated reasons, and the series is served RAW
with the whole split jump in it:

* condition 4, the residual line (`resid > RESID_K * sig`): because `z` is
  large for a clean split on a quiet series, `RESID_K * sig = RESID_K *
  |log factor| / z` shrinks as the split gets cleaner, so the stock's own
  co-movement across the split bar exceeds it;
* condition 3, the noise floor (`abs(e) < NOISE_MIN_LOG`): a split under a
  1.5 ratio can only ever be applied by the witness.

**Measured exposure, 2026-10-14** (`artifacts/cl243_2026-10-14/census.json`,
replaying every cached 1h and 15m US intraday series as of each of the first
12 trading days at or after each record, both the series and the daily
witness truncated to that as-of day):

| | |
|---|---|
| records inside a cached span | 214 readings / 107 distinct split events |
| final verdicts | APPLIED 192, UNDISCRIMINATED 16, ALREADY_ADJUSTED 4, DISAGREES 2 |
| **of the 192 APPLIED, read non-APPLIED on day 1** | **45 (23%), on 28 distinct split events** |
| window length | **exactly 4 trading days in all 45** (= `WITNESS_GAP + 3 - 1`) |
| day-1 reason | NOT_THE_RATIO 31 (condition 4), UNDISCRIMINATED 14 (condition 3, ratio < 1.5) |
| raw log jump left in the series | min 0.118, **median 1.386**, max 2.303 |

## 1. THE CANDIDATE — W2-FALLBACK, a second witness reading at the seam

Strictly ADDITIVE. `witness_shift` is not changed. A second function
`witness_shift_at_seam` is consulted **only where `witness_shift` returns
None**, so no record that is decided today can change.

* The windows are split at the DAY OF THE CHOSEN BAR `bj` — the bar the ruled
  match and `_likeliest_bar` already located — not at the recorded effective
  date, and with NO gap: before = the last `WITNESS_DAYS` witness-available
  days strictly before `dates[bj][:10]`; after = the first `WITNESS_DAYS`
  from `dates[bj][:10]` onward.
* The after window is non-empty by construction (bj's own day), so the
  reading is available on day 1.
* Admitted only when both windows hold at least one day, and — where either
  window holds fewer than `WITNESS_FULL = 3` days, so no median protects it
  against one bad print — additionally when `abs(e) >= NOISE_MIN_LOG`.
* Everything downstream is unchanged: the same `WITNESS_TOL` comparison, the
  same nearer-than-zero test, the same ALREADY_ADJUSTED branch, the same
  `_dominant` and `WITNESS_PLACE_K * sigma` placement guards.
* `by` reports `witness_seam`, so a record says which reading decided it.

**Why the seam and not the effective date.** Splitting at the measured seam
removes the date-drift the gap was guarding against, instead of guarding
against it with a fixed skip: a bar that carries the post-split price a day
EARLY (SMERY, 2026-06-22 20:00) is itself the matched bar, so the day it
falls on is excluded from the before window by construction.

**Why a shift and not a level.** The difference of the two medians cancels
any adjustment common to both windows — dividends accrued since, and any
LATER split the intraday series is still raw for. A level reading of
`q_before` alone would read `ratio_earlier x ratio_later` on a series with
two unapplied records and refuse a true split.

## 2. ACCEPTANCE CRITERIA — fixed here, before measuring

1. **Zero regression on real data.** For all 214 real readings on the FULL
   cached series, every verdict, bar, residual and `by` is identical to HEAD.
2. **Zero corruption on real data inside the window.** Replaying all 214
   records at each as-of day 1..12: no record whose full-series verdict is
   ALREADY_ADJUSTED or DISAGREES may read APPLIED at any as-of day, and no
   record may read APPLIED at a bar other than its full-series bar.
3. **Zero corruption on planted worlds.** `scripts/mc_f70_data_acts.py`
   reads 0 adjusted worlds touched, on its two fixed seeds AND on ten seeds
   this design has not seen.
4. **The window shrinks**, and by how much is reported whichever way it goes.

**Adoption rule.** (1), (2) and (3) must hold exactly. If any of the three
fails, the design is DROPPED and recorded as dropped — not tuned until it
passes. (4) is the measurement, not a bar: a design that passes 1-3 and
shrinks nothing is recorded as a misidentified gap (R3).

**Fallback, declared in advance.** If W2-FALLBACK fails (2) on the
short-window cases, the fallback is to require `WITNESS_FULL = 3` days in
BOTH windows with no `abs(e)` exception — which shrinks the window from 4
days to 2 rather than to 0 — and that variant is measured once, not swept.

## 3. WHAT WAS CONSIDERED AND NOT TAKEN

**W3, an absolute floor under condition 4** (`resid <= max(RESID_K*sig,
FLOOR)`). It would reach only the 31 NOT_THE_RATIO cases, not the 14 under
the noise floor; it LOOSENS a refusal on the path that non-US daily series
take, where there is no witness at all and the noise rule is the only
reading; and the residual line is one of the conditions that took the ruled
match's 26-of-104 corruption rate to 0. Measured for necessity only: if
W2-FALLBACK leaves any of the 45 unfixed, W3 is reconsidered on its own
evidence and in its own act.

**Widening `WITNESS_GAP` or lowering the 3-day minimum in `witness_shift`
itself.** Rejected because it changes the reading for the 93 real records the
witness already decides, which is a behaviour change on a working path for
the sake of a window — and criterion (1) exists to forbid exactly that.

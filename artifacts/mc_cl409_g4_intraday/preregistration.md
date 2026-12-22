# Pre-registration — F02 / CL-409: g4 for an INTRADAY candidate

Written 2026-10-27 by session adaptive-apex-oneclick-prod-49, BEFORE the gate
`scripts/mc_cl409_g4_intraday.py` and before any judge.py change. Its SHA-1
(LF-normalised bytes) goes in `prereg_sha1.txt`; the gate refuses on a
mismatch.

**Version 2, same day, still before any gate code.** Version 1 (sha
93ffabbffe8b172b500fcde9114edb615ad882b0) compounded the candidate to UTC
days and inner-joined. Writing the world generator showed that join DROPS a
24/7 candidate's weekend returns while a weekday member's Monday return
carries the weekend's moves, so every Monday pairs three days of the member
with one of the candidate. Hayashi and Yoshida's overlap rule assigns every
candidate bar to the member interval it falls in, weekends included. The arms
were re-cut to test exactly that; nothing had been run.

**Version 3, same day, still before any gate code.** Version 2 (sha
447c56c4d0abba7ed4e98c5cd5378979f5ebcf3c) assigned a bar to the member's
earliest date after it. A member's returns reach g4 AFTER CL-308's defect
drops and the clock reader's holds, and a dropped date's neighbour still
carries a ONE-day return, so that rule would sum days of the candidate
against one day of the member. The rule is now bounded by the member's own
calendar, and the unbounded form is kept as an arm (A2g) so the measurement,
not the argument, decides.

## Question

An intraday candidate's bar returns share no key with the daily held book, so
g4 reads every member `calendar` (CL-409). Which way of putting the candidate
on the book's days measures its lower-tail correlation to each member without
moving it in the PERMISSIVE direction (a measured correlation below the true
one reads as diversification)?

## Truth (the oracle)

Per member: the estate's own `tail_correlations` on the candidate compounded
over the member's OWN daily interval (its close hour, its true trading-day
label) against the member's true daily return, on the same sample. This is
Hayashi and Yoshida's overlap rule with one leg observed daily: only bar
returns whose interval overlaps the member's daily interval are paired with
it. An arm's ERROR is its measured value minus the oracle's, same world, same
member, so sampling error cancels and only the alignment error is left.

## Worlds

Hourly common factor with crash episodes; one candidate traded 24/7 (hourly
keys, bar START, UTC); five daily members:

  * M-crypto  — 24/7, closes 00:00 UTC, file aligned
  * M-us      — weekdays, session 13:30-20:00 UTC, closes 20:00, file aligned
  * M-fx      — weekdays, closes 21:00 UTC, file aligned
  * M-fxoff   — as M-fx, but its file stamps each return one weekday LATE
  * M-unrel   — a file of returns unrelated to its own intraday series

Every weekday member has its venue's holidays (about 9 a year, drawn) and
loses 1% of its dates at random (CL-308's drops and the reader's holds).

N_DAYS 2,600 calendar days (about 1,850 weekdays, enough joint tail
observations for the 60 floor at q = 0.10 on most worlds), 200 worlds per
seed. Seeds: 20261027 and 409 fixed; 4090 fresh, fixed here.

## Arms (all on the shipped path, `judge.g4_correlation_to_book`, one member
per call)

  * A0 — HEAD: no compounding (every member `calendar`).
  * A1 — the INTERVAL rule at 00:00 UTC (below), members AS STAMPED, no clock.
  * A2d — compound to UTC days and inner-join (version 1's arm), with the
    clock reader.
  * A2 — the INTERVAL rule at 00:00 UTC with the clock reader: a member
    reader returns aligned as is, an OFFSET file relabelled to its trading
    day, an UNRELATED one held (cause `clock`). THE PROPOSAL.
  * A2h — as A2, but an OFFSET member is HELD instead of relabelled.
  * A3 — the INTERVAL rule at each member's TRUE close hour, with A2's
    reader: Hayashi-Yoshida exact, and the oracle's own pairing.

THE INTERVAL RULE: per member, member date D's window is
(close(P), close(D)], where close(X) is the end of X's UTC day at the rule's
close hour (00:00: the end of X's UTC day) and P is D's previous day ON THE
MEMBER'S CALENDAR — the previous weekday for a member with no Saturday or
Sunday date, else the previous calendar day. A candidate bar starting at
UTC time t is summed into the D whose window holds it; a bar in no window
(a holiday, a dropped or held date, before the first date or after the
last) is dropped, never moved to a neighbour. A member date with no bar in
its window is not paired. A weekday member's Monday therefore takes the
candidate's weekend, and nothing else is absorbed.

  * A2g — as A2, but P is the member's previous PRESENT date (version 2's
    unbounded rule).

The reader in every arm is an ORACLE of the member's file state: its own
correctness is CL-410's gate (F14), not this one's.

## Metrics

  * PERMISSIVE: share of (world, member) cells an arm MEASURES with error
    < -0.10. (0.10 chosen a priori: a tenth of a correlation's [-1, 1]
    half-range, large enough that a pure alignment error must cause it and
    small enough that a misread member moves past it; it is not a gate
    threshold, which g4 does not have.)
  * BIAS: mean error with a 99% bootstrap interval (2,000 resamples, seeded).
  * COVERAGE: share of member cells measured (not unmeasured).

## Decision rule (fixed now)

  D1. A2 is adopted over A1 iff, on every seed, A1's PERMISSIVE rate exceeds
      A2's by at least 0.05 AND a two-proportion z-test rejects equality at
      p < 0.01. Otherwise A1 (simpler) — and the finding is recorded.
  D2. A3 is adopted over A2 iff, on every seed, A3's mean |error| is below
      A2's by at least 0.02 AND a paired t-test on |error| rejects at
      p < 0.01. A tie goes to A2, the default arm: it needs no estimate of
      a member's close hour, which EODHD does not publish for a daily bar
      (`runtime/session_calendar.py` KNOWN_GAPS_FX). A3 is the oracle's
      pairing, so its error is zero by construction; D2 therefore asks only
      whether A2's alignment error is material.
  D5. A2 is adopted over A2g iff, on every seed, A2g's mean |error| exceeds
      A2's by at least 0.02 with a paired t-test at p < 0.01. A tie goes to
      A2, the default: it never assigns a bar to a window the member's own
      calendar cannot vouch for.
  D4. A2 is adopted over A2d iff, on every seed, A2d's mean |error| on the
      weekday members exceeds A2's by at least 0.02 with a paired t-test at
      p < 0.01. A tie goes to A2d, the simpler join.
  D3. A2h is adopted over A2 iff A2's PERMISSIVE rate on M-fxoff cells
      exceeds A2h's (zero by construction) by at least 0.05 with p < 0.01.
      Otherwise A2: relabelling keeps coverage the hold would throw away.

## Invariants the build must hold (GREEN = all)

  I1 every member accounted once (CL-396's identity) under every arm;
  I2 an UNRELATED member is never MEASURED under the adopted arm;
  I3 a reader that is absent or raises gives every member `clock`, named;
  I4 a DAILY candidate's record carries, on every field HEAD's record has,
     the value HEAD's code gives (the twin; HEAD read from git);
  I5 an all-aligned book: A1 and A2 give identical records (the twin);
  I6 the compounded candidate equals the sum of its bar log returns per day,
     exactly;
  I7 the adopted arm's PERMISSIVE rate on M-fxoff and M-unrel cells is at
     most 0.05 on every seed.

## Plants (each must go RED)

  P-stamped   the adopted arm with the reader switched off for M-fxoff
              (pairs as stamped): I7 must break.
  P-unrel     the reader returns M-unrel as aligned: I2 must break.
  P-silent    an absent reader treated as "aligned": I3 must break.
  P-keyday    compounding by the bar's END hour, off by one bar at the day
              edge: I6 must break.

## Pitfall audit, recorded before the run

  * reused holdout: none — g4 is a record, computed on the candidate's held
    window only, as before; nothing is selected on it (judge.py: "g3/g4
    record; their unruled thresholds cannot fail anything").
  * hindsight labels: the reader's verdicts are a property of the files,
    not of outcomes.
  * small N per cell: an intraday held window is short (329 to 1,923 bars
    measured on 2026-10-15 rows); compounded it gives tens to hundreds of
    days, so most cells will read `thin_overlap` or `thin_tail`. That is
    the honest reading and the floors are R-CL-25's, unchanged.
  * uncounted trials: g4 runs no trial.
  * cost differences: the candidate's returns are net as before.
  * settled ruling re-opened: none; R-CL-17 and R-CL-25 hold as written.
  * duplicate module: the clock reader is CL-410's; this build consumes it.

## Amendment 1 — 2026-10-27, after ONE exploratory run

Written after a single exploratory run (seed 7, 6 worlds, no record kept;
its printout is quoted in `research/R-CL409-g4-intraday.md`). The decision
rules D1-D5 are unchanged. What the run showed, and what changes:

  1. Two plants could not fire. A member paired a day off (P-stamped) or an
     unrelated member read aligned (P-unrel) shares so few JOINT lower-tail
     days with the candidate that R-CL-25's floor reads it `thin_tail`, so
     no wrong number was ever produced and I2 / I7 could not break. The
     plants now run on worlds of PLANT_DAYS = 9,000 days, rigged to the
     extreme so a misaligned pair crosses the floor, and I2 now also requires
     every M-unrel cell to read cause `clock` — a `thin_tail` there is the
     wrong reason, and the reason is what the record is for.
  2. The real cache was measured the same day (read-only, 884 symbols with a
     1h and a daily file): a daily file's window closes at 00:00 UTC for
     crypto, at 21:00-22:00 for FX (New York), anywhere in the closed hours
     for a session venue, and at 07:00 for ASX, whose session crosses UTC
     midnight in Australian summer (median r 0.646 at 00:00 against 0.985 at
     07:00). A member M-au is added: weekdays, session bars 23:00-05:00 UTC,
     close 06:00. Every member now carries its OWN intraday bars (session
     hours only, the overnight move in the first bar) and its daily return is
     their sum over its window, as in the real files.
  3. New arm A3m: the interval rule at the ESTIMATED close hour —
     `g4_clock.estimate_close_hour` on the member's intraday bars against its
     daily file (as the reader returns it): the lag-0 correlation at each H,
     the hours within 1e-12 of the maximum form a plateau, and the estimate is
     the plateau's cyclic START (the first closed hour). A3 stays the oracle.
  4. D6. If D2 adopts A3, the build ships A3m iff, on every seed, A3m's mean
     |error| exceeds A3's by less than 0.02 (the estimate delivers the
     oracle's pairing); otherwise the build ships A2. A member with no close
     hour known falls back to A2's 00:00 and the record says so.

## Amendment 2 — 2026-10-27, same day, before any full run

CL-410's builder (session prod-8a) will carry each series' RULED daily close
in its reader (`series_clock.anchor_close_utc(symbol, day)`: 17:00 New York
for FX, the session close for an equity venue, 00:00 UTC otherwise, DST
included) and asked that F02 build no estimator. So:

  1. A3m is now the BUILD's own path: `g4_clock.fold_onto_member` over the
     windows (close(P), close(D)] taken from the reader's close, P being D's
     previous day on the member's calendar. In the gate the reader is an
     oracle, so its close is the member's true close; the reader's own
     correctness is CL-410's gate. `estimate_close_hour` (amendment 1, item
     3) is withdrawn and the members' own intraday bars (item 2) are not
     needed; M-au stays.
  2. A3m differs from A3 (the oracle) only where the member's calendar
     bound differs from its true trading days: after a holiday the true
     return spans two days and A3m's window one; a dropped date's window is
     not paired. D6 measures exactly that.

## Amendment 3 — 2026-10-27, after a second exploratory run

Written after a second exploratory run (seed 7, 4 worlds, no record kept;
quoted in the research note). Rules D1-D6 are unchanged; two refinements to
the SHIPPED arm, each because the run showed the version as written pairing
a window it could not vouch for:

  1. A3m's error over A3 (0.052 mean |error| on M-us, 0.047 on M-au; D6's
     excess 0.0198 against its 0.02 bound) came entirely from HOLIDAYS: the
     member's return after a holiday spans two trading days, and the bounded
     window one. From a member's returns a holiday cannot be told apart from
     a date CL-308 dropped or the reader held (whose neighbour's return is
     one day), so neither window can be vouched for. A3m now HOLDS a member
     date whose previous day on its calendar is not itself a member date
     (it is not paired, and is counted with the held dates). The first date
     of a member's span is held for the same reason.
  2. A member clock with no ruled close (the reader supplied none) is HELD
     with cause `clock`; there is no 00:00 fallback in the build. D4 is
     therefore reported and does not bear on the build, and the build
     matches the decision iff the shipped arm is A3m.

## Amendment 4 — 2026-10-27, after the first full run

The first full run (3 seeds x 200 worlds, record kept in the session
scratchpad and quoted in the research note) held every invariant and every
decision; it read RED only because P-stamped did not fire on seed 409: none of
its six 9,000-day worlds produced a MEASURED misaligned pair ([0 of 0]). A
pair a day off is near independent, so its joint lower-tail rate is about
q^2 = 1% of weekdays, and 60 joint days need about 6,000 weekdays: 9,000
calendar days (about 6,430 weekdays) sits on the floor. PLANT_DAYS becomes
16,000 (about 11,430 weekdays, about 114 expected joint days), chosen from
that arithmetic, not from a rerun. Nothing else changes, and the full run is
repeated whole.

## Amendment 5 — 2026-10-27: experiment B, bars longer than an hour

Written after the GREEN full run under amendment 4 and ONE exploratory
measurement (seed 7, 25 worlds, quoted in the research note), before any
code for it. The creation loop's 4h and 8h series are not native bars:
`market_data` takes every k-th hourly close (`hourly[k - 1::k]`), so a 4h/8h
key is the START of the block's LAST hour and its return runs from the
previous block's close to this one's. They are 1,559 of the 2,665 intraday
judged cells. Folded by END (the shipped rule), a block whose span crosses a
member's close is put wholly in the later window; the exploratory run read
mean |error| up to 0.098 and up to 11 of 25 cells permissive for 8h blocks.

Experiment B, same worlds as A (seeds and N_DAYS unchanged), the candidate
re-made per world as blocks of k = 4 and 8 hourly closes at a phase drawn per
world from 0..k-1:

  * B-END  — the shipped fold, every block to the window holding its end.
  * B-HOLD — as B-END, but a member date is HELD when a boundary of its
    window lies strictly inside some block's SPAN; span = (end - bar length,
    end] for a native bar (1h, 15m), (previous block's end, end] for a
    resampled one (4h, 8h). A held date is counted, never guessed.
  * B-SPLIT — THE CONTRARY ARM: a straddling block's return divided between
    the windows in proportion to the hours of its span in each (an
    imputation: uniform return within the block).

Oracle and error as in A (Hayashi-Yoshida on the hourly candidate, on the
dates the arm paired).

  B1. B-HOLD is adopted over B-END iff, on every seed and at each k, B-END's
      PERMISSIVE rate exceeds B-HOLD's by at least 0.05 with a two-proportion
      z-test at p < 0.01. A tie goes to B-END, the shipped rule.
  B2. B-SPLIT is adopted over the B1 winner iff, on every seed and at each
      k, its mean |error| is at most 0.02 AND its PERMISSIVE rate at most
      0.05 — an imputation is taken only if it is as good as exactness.
  BI. Under the adopted arm: every member accounted once (I1), and on a
      phase-aligned crypto pair (blocks ending on the member's own closes)
      B-HOLD holds nothing and equals B-END exactly (the twin).
  BP. Plant: B-HOLD with the span of a resampled block taken as one hour
      (the native rule) must break the B1 margin's sign — it reproduces
      B-END.

## Amendment 6 — 2026-10-27: an EXACT split for 4h/8h candidates

Written after the GREEN full run with experiment B, which adopted B-HOLD and
measured its price: at 8h only 113-131 of about 1,000 member cells stay
measured, and on the real cache a crypto 8h block ends at 04/12/20 UTC
(BTC, ETH) or 02/10/18 (SOL), so nearly every crypto 8h cell would be held
against a member closing at 00:00 or 21:00. No arm of B could recover them
honestly.

One can. `run_specifications.single_returns` makes block i's net return
`held * log(c_i / c_(i-1))`, less half the cost on a turn, and a resampled
block's close IS the k-th hourly close, so the block's log return is the sum
of its hours'. So `held * r_h` per hour, the turn cost on the block's last
hour, is the candidate's hourly P&L EXACTLY, and folds by the A3m rule with
no cut. `g4_clock.disaggregate_blocks` does this and checks every held block
against its own net to 1e-9; one mismatch refuses the split whole and the
blocks go to B-HOLD. No decision rule is needed for an identity; the gate
adds part C:

  C1. On a price path whose hourly log returns are a world's candidate, a
      `run_specifications.SINGLE` rule at k = 4 and 8: the split sums to every
      held block's net (`single_returns`, the shipped function) and is
      accepted.
  CP1. Positions shifted one block: refused.
  CP2. Hourly closes from another series under the same keys: refused.

Measured the same day on the real cache before this amendment (read-only):
BTC-USD and ETH-USD at 4h and 8h, `ma_cross` N=50, the last 40% as the held
window: accepted on every block (7,946 at 4h, 3,922 at 8h).

## Amendment 7 — 2026-10-27: the DAILY join through the reader

CL-410's builder (prod-8a) and this session agreed that g4's daily join is
F02's to wire, and prod-8a's caution is adopted: a date the reader holds as
UNMEASURED is NOT paired as stamped (for a cross before its 1h file the
triangulation reads a day off, though the legs' own clocks are unmeasured
there), it is held and counted. Written before any run of it. Experiment D,
on the same worlds:

  * D-HEAD  — a daily candidate on the FX member's own instrument (its
    returns over the FX windows, true trading days) paired with each member
    on the files' own dates, as today.
  * D-ALIGN — the build: the candidate and each member through the oracle
    reader (M-fxoff relabelled, M-unrel held), paired on trading days.

  D7. D-ALIGN is adopted iff, on every seed: (a) its PERMISSIVE rate on
      M-fxoff is at most 0.05; (b) D-HEAD is WRONG on M-fxoff in at least
      half its cells — permissive, or unmeasured for a cause other than
      `clock` (the record blames thin tails for a clock fault); (c) on
      M-crypto, M-us, M-fx and M-au, the two give identical correlations
      wherever the reader holds nothing (the twin); and (d) at 16,000 days,
      D-HEAD's permissive rate on M-fxoff exceeds D-ALIGN's by at least 0.05.
  DP. Plant: D-ALIGN with M-unrel read aligned must measure it (I2 breaks).

## Amendment 8 — 2026-12-22: B1 re-registered in the POOLED form (§46.3; RULED)

Ruled by Hussain on 2026-12-22, ledger addendum 1845 item (10), R-CL1470-1,
his answer verbatim "3" (option O5 of `research/R-CL1470-cl409-flip-localised.md`).
Written before any code for it and before any run on the seeds it declares.

Why. CL-966 (F14, a ruled build at 1e488098) folded weekend returns, and
moved seed 4090's k = 4 B-END count from 53 to 49 of 999: one count short of
B1's margin in one cell. Round 1, the gate as registered above, therefore
reads decision B RED. Over the thirteen post-CL-966 seeds read in that note,
B1's every-cell form fails on 2 while every per-seed margin is positive, and
pooled over the fresh seeds 14701-14705 B-HOLD is over B-END at both k
(k = 4 margin 0.0663, p 2.0e-20; k = 8 margin 0.1770, p 3.8e-30), the plant
not over (note section 5).

B1 is replaced, from this amendment on, by:

  B1. B-HOLD is adopted over B-END iff, at each k, pooled over the FRESH
      seeds 14706, 14707, 14708, 14709 and 14710 (200 worlds each, the same
      worlds rule as experiment A), B-END's PERMISSIVE count over its scored
      count exceeds B-HOLD's by at least 0.05 with the two-proportion z-test
      (`two_prop_p`) at p < 0.01. A tie goes to B-END, the shipped rule.
      Same margin, same bar; only the every-cell requirement is dropped.
      The seeds are chosen a priori: the next five after the R-CL1470-1
      test's, none of them run before this amendment.
  B1-P. Plant (added, the severity check): pooled over the same fresh seeds,
      B-PLANT (BP's arm, which reproduces B-END) must NOT read over B-END at
      either k: a margin below 0.05, or p at least 0.01.
  Reported, deciding nothing: each seed's per-k margin, fresh and gate
      seeds; and ROUND 1, the every-cell B1 as registered above, read on the
      gate's own seeds 20261027, 409 and 4090.

Unchanged: experiment B still runs on the gate's own seeds as well, and B2,
BI, BP, the twin and the account are read as registered on EVERY seed B runs
(the gate's three and the five fresh), which can only make them harder to
meet. Experiments A, C and D, their seeds and every other decision are
unchanged.

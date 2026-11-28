# CL-430 — which dates g4's DAILY join reads: pre-registration

Version 1, written 2026-10-28 by adaptive-apex-oneclick-prod-49, before any
run of `scripts/mc_cl430_daily_join.py` on a registered seed. Hussain said
"yes" in session to the build. The question is CL-430's: whether to re-open
R-CL409-1 (RATIFIED, ledger addendum 935). amos-assistant presents the
answer together with prod-8a's CL-416, which asks the same question of the
ERC sizer and the seam repair. Its SHA-1 over LF-normalised bytes is in
`prereg_sha1.txt`, and the gate refuses on a mismatch. Amendments are
appended, dated, and say what forced them; nothing above them is edited.

## Why: the measurement that opened it

On the live held book at cf60a200 (ledger addendum 926, dated note of
2026-10-28), the ratified reader join measures 0-1 of 5 members
leave-one-out, and the stamped join measures 2-5. The reader keeps only the
quarters it measured from a series' own 1h bars, which start 2020Q4. CL-409's
experiment D planted a reader covering the whole series, so it could not see
this. The CL-409 note's Limits section DECLARED the cost; it did not measure
it.

## The arms

Every arm runs through the SHIPPED path, `judge.g4_correlation_to_book`, with
the same member and candidate.

* **A, READER**: the ratified state. Each member and the candidate are put
  on their trading days by an oracle of what CL-410's reader returns. In a
  COVERED quarter: aligned dates as stamped, an offset member relabelled
  onto its true trading day, an unrelated member unmeasured. Outside the
  covered quarters: every date HELD.
* **B, STAMPED**: the files' own dates, no clock (`DAILY_JOIN_POLICY =
  "stamped"`).
* **C, PER-MEMBER**: the reader's dates in covered quarters. Outside them,
  the file's own dates ONLY for a series whose ruled close is a SESSION
  venue's (`series_clock.close_rule` names `session_calendar`); every other
  series is held there. An unrelated series is held everywhere.
* **D, CANDLE**: one synchronous 17:00 New York day (21:00 UTC; DST
  ignored, stated) for BOTH legs, each summed from its own hourly P&L over
  identical windows. COVERED quarters only: no hourly P&L exists before
  coverage. Built only for a series the reader reads aligned or offset in
  that quarter; an unrelated one is held, because its daily and intraday
  describe different objects.

## The worlds

These extend `scripts/mc_cl409_g4_intraday.py`'s model: the same hourly
factor with crashes, and the same 0.7 loading. Members' hourly P&L is drawn
explicitly, so that the daily return over a window is the sum of its hours.

| Constant | Value | Basis |
|---|---|---|
| `N_DAYS` | 9,000 calendar days | derived from data: the live members' raw daily lengths run 6,346 to 9,272 |
| `COVER_DAYS` | 2,190, rounded down to a quarter start | derived from data: the reader keeps 2020-10-01 to 2026-09-30 on the live book |
| `CRASH_P`, loading, noise | 0.04; 0.7; 0.7 | CL-409's world, reused unchanged |
| `WORLDS` | 100 a seed | chosen a priori: the runtime of 9,000-day worlds (one timing run on seed 1, results not read) |
| `SEEDS` | 20261028, 430, 4300 | chosen a priori: fresh seeds for a new design, never CL-409's |
| `PERMISSIVE` | a reading more than 0.10 BELOW truth | CL-409's pre-registered value, reused unchanged |

The members:

* **M-us**: weekday session, close 20:00 UTC, about nine holidays a year,
  file correct throughout.
* **M-fx**: weekday, 21:00 UTC, file correct throughout.
* **M-au**: weekday session, close 06:00 UTC (the ASX shape), about nine
  holidays a year, file correct throughout. Its close is 14 to 15 hours from
  both candidates', so it is where Burns, Engle and Mezrich's asynchronous-close
  attenuation lives for every daily-file arm, and where a synchronous candle
  should matter.
* **M-fxlate**: FX, file one trading day late THROUGHOUT (the crosses
  since 2010Q4).
* **M-fxold**: FX, late ONLY before coverage and correct inside (EURUSD's
  2020Q4-2022Q3 shape, inverted to sit outside the covered period).
* **M-unrel**: the daily file describes something other than the hourly
  bars.
* **M-usold (STRESS)**: a session venue whose file is late before
  coverage. It is the one world in which C's assumption fails. It is
  reported, and NOT in the admissibility set; see M1.

There are two daily candidates a world: one on M-us's calendar, one on
M-fx's. Each is correct, its own hourly P&L is known, and its reader
coverage matches the members'.

**TRUTH** for (candidate, member) is Hayashi-Yoshida's pairing on TRUE
returns over the FULL span. The candidate is summed over the member's true
windows, and the member's true returns are taken over every one of its
trading days. That is the figure g4 would read with every date on its
trading day and none held. Each cell is the arm's reading minus truth.

## What is scored, per seed, per arm, per member

* **measured**: the arm forms a correlation for the pair.
* **permissive**: measured, and reading minus truth below -0.10.
* **abs error** on measured cells.
* **covered-period error** for A against D: each is restricted to the
  covered quarters and compared with truth on those quarters. This is
  CL-416's J2 question, whether relabelling whole days attenuates where a
  synchronous candle would not.

## The decision, fixed now

1. **Admissible**: on every seed, for each of M-us, M-fx, M-fxlate,
   M-au, M-fxold and M-unrel, permissive count / measured count is at
   most 0.05.
   A member with no measured cell is admissible and reported as
   unmeasured.
2. **Default**: A, the ratified state. A challenger X replaces A only if
   ALL of these hold:
   * (a) X is admissible;
   * (b) on every seed, X's per-world measured count over the six
     admissibility members, minus A's, has a one-sided paired p < 0.01
     (normal approximation, as CL-409's gate) AND a mean of at least 0.6
     member (a tenth of the six), the materiality floor, chosen a priori;
   * (c) X can be constructed on the live book, and its leave-one-out
     measured total there is at least A's;
   * (d) for C only, **M1** holds.

   Ties go to A. Among several qualifying arms, the largest mean gain wins.
3. **D's sim result is reported whatever (c) says.** g4's members carry no
   hourly P&L, so D cannot be built for g4 on the live book and reads
   UNMEASURED there. Its covered-period error is the number CL-416 needs.

## M1: the own-store leg C stands on

Run the committed reader (`series_clock.reading_for`) over every symbol
cached at both 1h and daily. For each symbol-quarter whose ruled close is a
SESSION venue's, tally the verdict.

M1 holds if OFFSET plus MIXED make up at most 1% of the session-venue
quarters the reader MEASURED (ALIGNED, OFFSET or MIXED), with the count and
the symbols named. It is chosen a priori: C extrapolates "a session venue's
vendor date is its trading date" backwards past coverage, and that is
defensible only where the covered evidence almost never contradicts it.
The same tally is printed for FX and for the UTC-day class. It is not a
gate for them.

## The live leg

Leave-one-out over the live held book (`held_book.load_held_book`), for A, B
and C, through the committed reader. Each arm's measured count per member is
printed. D reads UNMEASURED by name. This is read-only.

## Invariants (all must hold) and plants (each must read RED)

* **I1**: every record accounts every member (`measured + unmeasured ==
  book_size`).
* **I2**: A never pairs a member date outside the covered quarters.
* **I3, the twin**: with `COVER_DAYS = N_DAYS`, A and C give identical
  readings on every member and candidate.
* **I4**: the run is deterministic. A re-run of seed 1 for 5 worlds is
  byte-identical.
* **P1, a reader leaking outside coverage**: A is fed M-fxlate's stamped
  dates outside coverage as aligned. The gate must find A inadmissible on
  M-fxlate.
* **P2, the session rule mis-applied to FX**: C treats every series as a
  session venue. The gate must find C inadmissible on M-fxold or M-fxlate.
* **P3, the candle shifted one day on the member leg**: the gate must find
  D inadmissible on some member.
* **P4, an arm that IS truth**: zero permissive cells, and an abs error of
  0 to 1e-12 on every member.

Each plant runs at 16,000 days on 4 worlds of the first seed. That is
CL-409's lesson: below that length the tail floor can hide the harm.

## What this cannot see, stated before the run

* The oracle reader's relabel is EXACT by construction. The residual
  attenuation prod-8a's J2 measured on real files (0.922) comes from real
  vendor conventions, which this world does not plant. So D's
  covered-period advantage here measures asynchronous-close attenuation
  (M-au) and nothing of J2's residual.
* C's assumption is tested by M1 on the cache's COVERED quarters only. No
  record shows whether a session venue's vendor dates were right before
  2020Q4. M-usold shows what C costs if they were not.
* D for g4 needs each member strategy's hourly P&L, which the held book
  does not carry. Its live leg is UNMEASURED by construction. For the
  sizer and the seam repair, which read prices, the candle exists
  (`series/fx_candle.py`, FX only).

## Verdict

GREEN when I1 to I4 hold and P1 to P3 read RED with P4 GREEN on every seed,
whatever the decision says. A decision for A is as valid an outcome as one
for C or D. RED otherwise.

## Amendment 1 (2026-10-28, same session, before any registered seed ran)

**What forced it.** A timing run on seed 1, which is NOT a registered seed
(2 worlds, `--no-live`), printed its summary, and I read it. It showed two
defects of the gate's own, neither a fact about the arms.

* **Truth over the full span conflates sampling with alignment.** Version 1
  scored each arm against truth over the member's WHOLE 9,000-day span. An
  arm that pairs only the covered 2,190 days then differs from that truth by
  sampling noise alone. A read "permissive" on M-fx, whose file is correct,
  in 2 of 4 cells, at a mean abs error of 0.11. CL-409's pre-registration had
  already ruled this out ("restricted to the dates an arm paired, so the
  error is alignment and not sampling"), and version 1 omitted it.
* **P3 was unfireable.** A whole-day shift of the candle's member leg leaves
  the two legs uncorrelated. R-CL-25's tail floor then reads them
  `thin_tail`, with 12 to 16 joint observations on 16,000 days, and an
  unmeasured reading is never permissive.

**The changes.** The arms, worlds, members, seeds, thresholds and decision
rule are untouched.

1. **permissive** and **abs error** are scored against `truth_on`:
   Hayashi-Yoshida on TRUE returns, restricted to the member trading days
   among the keys the arm paired. For D, the keys are candle days, and
   truth is taken on the member's own window for those days. The error is
   then alignment, and not how many dates were kept.
2. **The cost of fewer dates** stays a REPORTED figure and gates nothing:
   each arm's mean abs error against full-span truth, as `mean_abs_full`.
   Its measured count is already the decision's leg 2(b).
3. **P3** shifts the member leg's candle windows by 12 HOURS: half the
   overlap, so the correlation stays measurable and biased.

Seed 1's printed numbers are not evidence, and no registered seed has run.

## Amendment 2 (2026-10-28, same session, before any registered seed ran)

**What forced it.** A machinery check on seed 1 (unregistered, one
16,000-day world) found two more defects of the gate's own.

* **D was scored against the wrong truth.** Its candle pairs both legs over
  identical 21:00 UTC windows. The member's own-window truth also pairs
  identical windows, but OTHER ones. The two are equally valid synchronous
  pairings, and their difference is sampling of different windows: on
  M-au, D read 0.643 against an own-window truth of 0.412 on the same 1,519
  days, and on M-fx (whose close IS 21:00) both read 0.450. Scoring D
  against own-window truth would call that sampling difference permissive.
* **P3 stayed unfireable.** The candle exists only in the covered period,
  so a 16,000-day plant world never lengthened D's sample. The 12-hour
  shift read `thin_tail` at 46 to 47 joint observations.

**The changes.**

1. D is scored against **candle truth**: both legs' TRUE hourly P&L over
   D's own candle windows. In this world the candle is built from exact
   hourly P&L, so an unplanted D reads its truth exactly. **This is stated,
   not discovered:** D's admissibility here says only that the candle is
   correctly BUILT. Its real risks are its inputs (hourly P&L, which g4's
   members do not carry, and real vendor conventions) and are outside this
   world, as the section before the verdict says.
2. P3 runs with `COVER_DAYS = PLANT_DAYS`, so the tail floor can measure the
   mis-built candle.
3. The covered-period comparison reports each daily-file arm's SIGNED mean
   error against own-window truth in the covered quarters, per member: the
   asynchronous-close attenuation a synchronous candle would remove. D's
   own figure there is 0 by construction and is not reported as a win.

The decision rule is untouched.

## Amendment 3 (2026-10-28, same session, before any registered seed ran)

**What forced it.** A plant-attribution check on seed 1 (unregistered)
compared each plant with its UNPLANTED twin. P1 read RED, but unplanted A
read the same on M-fxlate, 1 permissive cell of 5, so the RED was not the
plant's. The leak was inert. It passed the member's uncovered dates through,
but the candidate's own reader clock still held every uncovered date, so no
leaked date was ever paired.

The noise behind it exposed a confound. Scoring A, B and C against
own-window truth (the candidate summed over the MEMBER's windows) mixes two
questions:

* **DATES**: is each return paired with its true trading day? This is
  CL-430's question, and the one A, B and C differ on.
* **WINDOWS**: every daily file closes at its own hour, 1 hour from the
  candidates' for most members and 14 to 15 hours for M-au. That
  asynchronous-close attenuation (Burns, Engle and Mezrich) is IDENTICAL for
  A, B and C, because all three pair daily files. It is what D removes.

The tail estimator's noise between two near-identical pairings (23 of 24
hours shared) crosses -0.10 in about one cell in five. So own-window
scoring makes every daily-file arm look inadmissible for a reason none of
them can change.

**The changes.**

1. A, B and C are scored for permissive and abs error against **date
   truth**: g4 on the candidate's TRUE daily return against the member's
   TRUE daily return, on the keys the arm paired that are true trading days
   of both. An arm that pairs the right dates reads its date truth up to
   the 1% drops.
2. The WINDOWS question stays the reported `covered_signed` figure:
   own-window signed error in the covered quarters (amendment 2, item 3).
   It now carries the asynchronous attenuation alone. D's scoring is
   unchanged (candle truth, amendment 2).
3. P1 leaks on BOTH legs: the reader passes every uncovered date of every
   series through as aligned. **Each plant now reads RED only if, on its
   target member, its permissive rate exceeds its unplanted twin's by at
   least 0.25.** That margin is chosen a priori, rigged to the extreme so a
   RED can only be the plant's. The targets are P1 M-fxlate; P2 M-fxlate or
   M-fxold; and P3 any admissibility member.

The decision rule is untouched. Seed 1's numbers remain not evidence, and
no registered seed has run.

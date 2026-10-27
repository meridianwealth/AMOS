# R-CL409 — g4 for an INTRADAY candidate

F02-GATES-THAT-CANNOT-FAIL, fault CL-409. Session adaptive-apex-oneclick-prod-49,
2026-10-27. Built in `adaptive_apex/research/g4_clock.py` (new) and
`adaptive_apex/research/judge.py`, wired in `scripts/loop_background.py`; gate
`scripts/mc_cl409_g4_intraday.py`, pre-registered in
`artifacts/mc_cl409_g4_intraday/preregistration.md`; tests
`tests/test_cl409_g4_intraday.py`.

## Gap (R3, named before the build)

**Missing:** a way for g4 (R-CL-17's lower-tail correlation to the held book)
to measure a candidate whose returns are keyed by BAR (`YYYY-MM-DD HH:MM`)
against a book keyed by DAY.

**What the system does without it:** `g4_correlation_to_book` pairs the two
series' own keys. They share none, so since CL-396 every member reads
UNMEASURED with cause `calendar`, weight share 1.0, interval [-1, 1]. Measured
2026-10-26: 2,665 of 5,521 rows in `bg_failures.jsonl` are 4h, 1h, 8h or 15m
cells, so g4 can only ever say UNMEASURED for about half of everything the
creation loop judges.

**What the mechanism does that a check would not require:** it folds the
candidate onto each member's OWN daily windows, at that member's RULED close,
so weekends, holidays, sessions that cross UTC midnight (ASX) and New York's
17:00 FX day are each paired with the member return they actually overlap. It
also refuses to pair a member whose daily file is on an unknown or wrong clock
(CL-410), rather than reading it as diversifying. A check would be satisfied
by any non-`calendar` reading.

## Sources, graded

| Grade | Source | What it says (verbatim) | Used for |
|---|---|---|---|
| A | Hayashi & Yoshida (2008), "Asymptotic normality of a covariance estimator for nonsynchronously observed diffusion processes", *AISM* 60: 367-406 (read in full from ism.ac.jp), the sequel to their *Bernoulli* 11(2): 359-379 (2005) | "the product of any pair of increments ... will make a contribution to the sum only when the respective observation intervals I_i and J_j are overlapping" | The pairing rule. With one leg observed only daily, the overlap rule reduces EXACTLY to summing the candidate's bar returns over the member's daily interval: the build's fold. |
| A | Hayashi & Yoshida (2008), the same text — **THE OPPOSING SOURCE** | "most of the existing approaches rely on the 'synchronization' of the original data, hence, suffer 'synchronization' bias" | Argues against putting both series on a common grid. A UTC-midnight grid IS such a synchronization; arm A2 tests it and the gate measures its bias. |
| A | Epps (1979), "Comovements in stock prices in the very short run", *JASA* 74(366): 291-298; quoted from its library catalog summary (JSTOR not reachable) | correlations among price changes "are found to decrease with the length of the interval for which the price changes are measured" | The direction of the error: pairing short or misaligned intervals reads correlation LOW, which is the permissive direction for a diversification gate. |
| B | Burns, Engle & Mezrich (1998), "Correlations and volatilities of asynchronous data", *J. Derivatives*; quoted through Patrick Burns' Portfolio Probe blog (2011), which sells portfolio software (Portfolio Probe) | "The major effect is that correlations appear to be too small." | Shapes, does not decide: asynchronous closes bias correlation down. |
| E | the hold-after-gap rule (amendment 3), pre-registered and tested | — | A holiday and a dropped date cannot be told apart from returns; the gate measures the cost of holding both. |

## Measurement on our own stores

Measured on this tree, read-only, 2026-10-27, over every symbol with both a 1h
and a daily file (884 symbols): the daily log returns correlated with the 1h
log returns summed over windows closing at each UTC hour H, at lags -1, 0, +1.

| class | n | best (lag, H) | median r at H=0 | median r at best H |
|---|---|---|---|---|
| US | 428 | any H in the closed hours (flat) | 0.996 | 0.996 |
| crypto (CC) | 211 | (0, 0) for 188 | 0.996 | 0.996 |
| FX | 149 | (0, 22) 53, (0, 21) 45, (-1, 0) 36 | 0.940 | 0.961 |
| ASX (AU) | 10 | (0, 7) for 10 of 10 | **0.646** | 0.985 |
| HK, KO, TO, LSE, SW | 77 | flat in the closed hours | 0.99 | 0.99 |

So a UTC-day fold is exact for session venues and crypto, 0.026 off in r for
FX (the New York 17:00 day, moving with DST), and wrong for ASX, whose session
starts at 23:00 UTC in Australian summer. The 36 FX crosses at (-1, 0) are
CL-410's offset files. Sent to CL-410's builder the same day: their first
reader pass had read 15 .AU quarters OFFSET on a UTC-day anchor, and they now
carry the RULED close (`series_clock.anchor_close_utc`).

The held windows are short: 329 to 1,923 bars on the 2026-10-15 rows read, so
a folded candidate has tens to a few hundred days and most cells will read
`thin_overlap` or `thin_tail`. That is R-CL-25's floor, unchanged, and the
honest reading.

## Simulation (pre-registered)

`scripts/mc_cl409_g4_intraday.py`, pre-registered in
`artifacts/mc_cl409_g4_intraday/preregistration.md` (version 3 and amendments
1-6, every one written before the run it governs and hashed LF-normalised),
over 200 worlds on each of three seeds (20261027 and 409 fixed, 4090 fresh),
2,600 days each: a 24/7 hourly candidate with crash episodes; six daily
members (crypto at 00:00 UTC, US at 20:00, FX at 21:00, an ASX-like session
crossing UTC midnight at 06:00, an FX file stamped a day LATE, and a file
unrelated to its instrument), weekday members with drawn holidays and 1% of
dates dropped. The reader is an ORACLE of each file's state and close: its own
correctness is CL-410's gate (F14, prod-8a). Every arm runs the shipped
`judge.g4_correlation_to_book`; an arm's error is its value minus
Hayashi-Yoshida's pairing on the member's TRUE days, restricted to the dates
the arm paired, so only alignment error is left.

Every member cell, mean |error| / permissive cells (error below -0.10), seed
20261027 (the other two seeds agree to the second decimal):

| arm | M-crypto | M-us | M-fx | M-au | M-fxoff |
|---|---|---|---|---|---|
| A1 as stamped, 00:00 | 0.000 / 0 | 0.085 / 56 | 0.058 / 27 | 0.123 / 1 (2 measured) | not measured |
| A2d UTC-day inner join | 0.000 / 0 | 0.226 / 59 | 0.191 / 104 | not measured | 0.185 / 109 |
| A2 00:00 windows + reader | 0.000 / 0 | 0.085 / 56 | 0.058 / 27 | 0.123 / 1 | 0.061 / 34 |
| A2g unbounded gap rule | 0.010 / 0 | 0.075 / 54 | 0.061 / 30 | 0.106 / 2 | 0.065 / 37 |
| A2h hold OFFSET | as A2 | as A2 | as A2 | as A2 | not measured |
| **A3m the build: ruled close, held gaps** | **0.000 / 0** | **0.000 / 0** | **0.000 / 0** | **0.000 / 0** | **0.000 / 0** |

Decision rules, as pre-registered: D2 adopts the ruled close (A3) over 00:00
(mean |error| gain 0.050-0.051, every seed); D6 ships the build's own arm
(excess over the oracle 0.000); D4 finds the inner join worse than the member
windows by 0.124-0.132; D5 confirms the bounded gap rule; D1 does NOT find a
day-late file more permissive as stamped than relabelled — because, as
stamped, it is mostly UNMEASURED: a pair a day off shares too few joint tail
days for R-CL-25's floor. The floor hides the defect at these lengths and
would not at 16,000 days, where the plant (P-stamped) reads 6 of 6 cells
permissive. Invariants I1-I7 hold on every seed and all four plants go RED.

**Experiment B (amendment 5): 4h and 8h candidates.** The creation loop's 4h
and 8h series are every k-th hourly close (`market_data._RESAMPLE_FROM_1H`),
1,559 of the 2,665 intraday cells. A block whose span crosses a member's
close was folded whole into the later window: B-END read 0.034-0.036 mean
|error| and 5-7% permissive at 4h, 0.060-0.063 and 18-20% at 8h. Holding a
cut window (B-HOLD) read 0 permissive and exact, at a coverage of 113-261 of
about 1,000 cells; the contrary arm, splitting a block by hours (B-SPLIT),
read 0.025-0.039 and up to 5.5% permissive — not exact, so not adopted (B2).

**Part C (amendment 6): the exact split.** A block's P&L is
`held * log(c_i / c_(i-1))` less half the cost on a turn, and the block close
IS the k-th hourly close, so `held * r_h` per hour is the candidate's hourly
P&L exactly. `g4_clock.disaggregate_blocks` splits it and checks every block
against its own net; on the real cache (BTC-USD and ETH-USD, 4h and 8h,
`ma_cross` N=50, the last 40%) every block was accepted (7,946 at 4h, 3,922 at
8h). The shipped order is therefore: split exactly; where the split is
refused, keep the blocks and hold every cut window; never divide a block by
assumption.

**Experiment D (amendment 7): the daily join.** CL-410's builder handed g4's
daily join to F02 and cautioned that a date the reader holds as UNMEASURED
must not be paired as stamped (a cross before its 1h file reads a day off by
triangulation). A daily candidate on its own FX file against the six members:
the stamped join (D-HEAD) is WRONG on the day-late member in every cell of
the quick read — it reads `thin_tail` where the fault is the clock — and at
16,000 days it is permissive on every measured cell; through the reader
(D-ALIGN) the same member is measured with no permissive cell, and every
other member's correlation is identical to HEAD's (the twin). Rule D7 and the
plant are in the gate's records.

## Differential

What the build does that HEAD did not: it measures an intraday candidate at
all (HEAD: every member `calendar`); it pairs each member over that member's
OWN daily window at its RULED close, weekends folded into Monday, holidays and
gaps held; it relabels a day-late member file and holds an unrelated one; it
splits a 4h/8h candidate into exact hourly P&L and, where it cannot, holds
every window a block cuts; once CL-410's reader exists it puts a DAILY
candidate and every member on their trading days, holding (and counting)
every date the reader cannot vouch for; it records the basis (`g4_candidate_basis`,
`g4_candidate_compound`, `g4_member_close_rules`, `g4_relabelled_members`,
`g4_straddle_held_dates`, `g4_clock_held_dates`, and the row's
`g4_candidate_split`). Until the reader exists a daily candidate's record is
unchanged on every field HEAD has (I4); after it, the daily join is D-ALIGN.

## Pre-mortem — "it goes wrong because…"

  * the reader's close is wrong for a venue — CL-410's gate owns it; g4
    records the close rule it used per member so a wrong one is visible;
  * the reader is absent, raises, or lacks a name — every member reads
    `clock` with the reason (I3, P-silent);
  * a bar whose start sits exactly on a close — the window is half-open at
    its close (P-edge);
  * a session candidate's overnight gap crosses a member's close — the gap
    is realised at the open and paired with the window holding its end,
    which is the daily convention (Burns, Engle and Mezrich's asynchronous
    close problem is the same for daily g4 and is not CL-409's);
  * an 8h block on a session venue spans nights — its span is taken whole,
    so B-HOLD over-holds there rather than under-holds;
  * the judged object is a STATION, not the candidate — its P&L is not the
    candidate rule's, the split's identity check refuses it, and the blocks
    go to B-HOLD, named on the row;
  * the 1h rows were refetched between the resample and the split — the
    identity refuses (CP2).

## Route (R4)

1 own data: the 884-symbol close-hour reading and the real-cache split, both
above. 2 docstrings: `judge.py`'s `_no_pair_cause` (the `calendar` case),
`market_data`'s resample (`hourly[k - 1::k]`). 3 provenance and scope: R-CL-17
(lower-tail correlation to the held book), R-CL-25 (unmeasured never
blended); `session_calendar.KNOWN_GAPS_FX` (the vendor does not publish its
daily close). 4 consumers: g4 is RECORDED, it gates nothing (`judge`: "g3/g4
record; their unruled thresholds cannot fail anything"), and
`scorecard_writer` reads columns 30-32. 5 the store: `bg_failures.jsonl`.
6 the ledger: addenda 918 (CL-396) and this fold's. 7 external research:
above.

## Reconciliation

The CODE paired keys and could not see days. The VAULT's CL-409 row
(2026-10-26) said the natural fix — compounding to the book's day — was not
honest until a per-series clock existed (CL-410). The RESEARCH (Hayashi and
Yoshida) says the honest pairing is by overlapping intervals and warns
against synchronizing to a common grid. Reconciled: the member's interval is
the unit, so the fix is not "compound to the book's day" but "fold onto each
member's own window", which needs exactly two things the clock reader
supplies — which trading day a member's date is, and when its day closes.
The vault was right that a clock was needed and stale about what it was
needed for; the research's warning is measured, not assumed (A2, A2d).
`session_calendar.py`'s KNOWN_GAPS_FX says the vendor's daily close is "the
vendor's convention, which EODHD does not" publish, which is why the close is
RULED by the reader and not read off the vendor. The CL-409 row's "48% of
cells" is now known to be 1,559 4h/8h and 1,106 1h/15m cells, and without
the split most of the first would stay unmeasured.

## Limits

  * Until CL-410's reader lands, every member of an intraday candidate reads
    `clock`: the record is honest, the measurement waits on F14.
  * g4 measures what the held window carries: tens to a few hundred days, so
    most cells will read `thin_overlap` or `thin_tail` under R-CL-25's floors.
  * The daily join through the reader holds every UNMEASURED date, so a
    member's history before its 1h file (2020-11 on most of the cache) stops
    counting toward a daily candidate's g4, and a candidate with no reading
    of its own holds the whole book. That is the price of never pairing a
    day off; it is recorded per row (`g4_clock_held_dates`, the `clock`
    cause with the reader's reason), never silent. ~~`hold_route` and
    `calibration_run` pass no clock, so their daily join stays the files'
    own dates and their basis says `daily`.~~ *(struck 2026-10-27, same
    session: the hold route is threaded through `premium_stage`'s
    `g4_clocks_fn`, as `test_the_hold_route_threads_the_clocks_into_g4`
    pins; a basket passes none. Only `calibration_run` passes no clock: its
    book members carry no series symbol, so its join stays the files' own
    dates and its basis says `daily`.)*
  * Which dates the DAILY join reads is R-CL409-1, PROVISIONAL (dated
    2026-10-27): `g4_clock.DAILY_JOIN_POLICY` is "reader" as the gate's D7
    decided, and "stamped" reverts it in one word. It is CL-416's question
    asked of g4, and the estate's own 17:00 New York candle (addendum 818)
    is an answer neither arm measured. g4 records and gates nothing, so the
    policy moves a recorded figure, never a pass.
  * The world is synthetic and the reader an oracle; the reader's own
    correctness and the venues' ruled closes are CL-410's measurement.

**Agreement:** the three legs agree. The graded source says pair overlapping
intervals and do not synchronize; the measurement on our own cache shows
where a UTC-day grid is exact (crypto, session venues), where it is off (FX,
0.026 in r) and where it is wrong (ASX, 0.646 against 0.985); the simulation
shows the grid's error is material and permissive (A2, A2d), the ruled-close
fold is exact (A3m), and the only honest treatment of a block that crosses a
close is to split it exactly or hold it (B, C). They disagree in one place,
recorded rather than smoothed: D1 did not find a day-late file more
permissive as stamped, because the tail floor leaves it unmeasured at
realistic lengths; the plant at 16,000 days shows the harm is real when the
floor no longer hides it.

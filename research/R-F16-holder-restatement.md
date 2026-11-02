# R-F16 — the forward stage can SEE a restatement under a strategy it holds (CL-480)

*Session prod-e0, 2026-11-02. Cluster F16-PAPER-AND-FORWARD-EVIDENCE, fault CL-480. Module `adaptive_apex/testing/holder_restatement.py`; gate `scripts/mc_f16_holder_restatement.py`; tests `tests/test_f16_holder_restatement.py`. Faults found and logged through the door: CL-482 (F43), CL-483 (F96), CL-484 (F29).*

## §0 — Pre-registration (written 2026-11-02 by prod-e0, BEFORE `scripts/mc_f16_holder_restatement.py` first ran)

**The gap (R3).** The forward stage cannot see a restatement under a strategy it holds: nothing records a
forward bar's value as first consumed, T0 re-checks only the last 30 recorded signals, and no holder has an
anchor for the history it was judged on. Station 1 (§Measurement) measured it on the live stores.

**The proposal.** `adaptive_apex/testing/holder_restatement.py`: (1) a first-consumed record per forward bar
(value, previous bar of the same vintage, trusted flag); (2) a comparison of consumed RETURNS against today's
returns within the ROUNDING bound of the four prints at the series' own decimals; (3) every recorded T0 signal
recomputed on today's bytes (the whole forward record, not 30); (4) a history anchor from the records with its
basis named, located against today's file by `fingerprint.locate`. One verdict per holder leg: INTACT,
RESTATED_REPRODUCED, DIVERGED (with causes), UNMEASURED. It RECORDS and decides nothing.

**Worlds** (seeded; each a GBM total-return path, WARMUP+250 history bars, admission at the last history bar,
60 daily fetches; prices log-uniform over 0.5..500; printed at 2, 4 or 6 decimals; families ma_cross,
breakout, rsi_reversion, stretch_reversion, buy_and_hold — macd excluded because `run_specifications._ema`'s
id-keyed cache, fault CL-297, serves another list's EMA when many lists are built):

| kind | what the vendor does | forward truth | history truth |
|---|---|---|---|
| W0 none | nothing | immaterial | unchanged |
| W1 hist_rescale | a constant factor on a pre-admission prefix, from one fetch on | immaterial | changed |
| W2 div_prompt | a dividend inside the forward window, the prefix re-scaled the same fetch | immaterial | changed |
| W3 div_late | the same dividend, the re-scale 1-5 fetches late | MATERIAL | changed |
| W4 fwd_correction | a forward bar first printed off by 0.3-3%, corrected 1-10 fetches later | MATERIAL | unchanged |
| W5 hist_correction | one pre-admission bar changed by 0.3-3% | immaterial (unless a recorded signal flips: then MATERIAL) | changed |
| W6 partial | 24/7: every fetch's newest bar is provisional (N(0, 0.4%)); the tester consumes it (status quo) | MATERIAL | unchanged |
| W7 partial_trusted | the same vendor; the tester consumes the trusted prefix only | immaterial | unchanged |

**Truth is computed WITHOUT rounding** (the same consumption on unrounded views): a world is forward-MATERIAL
when a recorded signal differs on the final unrounded view, or a consumed return differs from the final return
by more than **2x the world's rounding bound**; a world whose largest true difference is positive but at or
under that is BELOW-BOUND and is counted and excluded from the rates, as the declared domain (a difference
under the precision of the prints is not measurable from printed data).

**Arms.** A0 the status quo (T0's 30-recorded-signal window, run at every fetch); A1 a byte digest of the
history since the anchor (F29's kind of reading, asked the forward question); A2 every recorded signal at the
last fetch; A3 the proposal.

**Adoption rule (fixed now):** A3 is adopted only if ALL hold on every fixed seed and the fresh seed —
I1 forward: TPR >= 0.95 on in-domain MATERIAL worlds and FPR <= 0.01 on IMMATERIAL worlds;
I2 history: every world whose pre-admission printed values changed reads restated, and none whose did not;
I3 the gap is real: A0's TPR on MATERIAL worlds is below A3's by at least 0.10;
I4 cause: of W6's DIVERGED readings >= 0.95 carry INCOMPLETE_AT_CONSUMPTION and none attributes a
provisional-bar difference to RESTATED; of W4's >= 0.95 carry RESTATED;
I5 determinism: two runs of a seed give identical summaries;
I6 hermetic: nothing is written outside the gate's temp folder and its record.
Plants that MUST read RED: P1 zero tolerance (I1), P2 compare levels not returns (I1), P3 anchor on the newest
vintage (I2), P4 the trusted flag not recorded (I4), P5 only the last 30 recorded signals and no consumed
compare (I1).

**Predictions (written before the run):** A0's TPR well under 0.5 (most material changes flip no signal);
A1's FPR on IMMATERIAL worlds above 0.5 (a re-scaled history is a different digest and the same evidence);
A3 meets I1.

## Gap (R3)

**What is missing.** The forward stage has no record of the bytes it consumed and no reader that asks whether
today's bytes still reproduce what it recorded. F29 (addendum 761) built that for the creation side's judged
rows; nothing on the tester side reads it, and the tester writes nothing comparable.

**What the system does today in its absence.** `scripts/t1_paper_run.py` hands whatever `get_daily` serves to
`t1_paper.step_paper`, which skips every bar at or before its last date, so a bar is marked once, at whatever
value it had then, and never again. `adaptive_apex/testing/t0_parity.py` re-checks *"the last K bars' signals"*
(`REVISION_WINDOW = 30`, R1 basis *"vendor restatements land within days"*). Nothing anchors a holder's judged
history. The evidence, the KC4 pass and the paper state can stand on three vintages and no record says so.

## Route (R4, in order)

The defect claim, with its file and quote: **`adaptive_apex/testing/t0_parity.py` — *"Each run recomputes the
last K bars' signals and diffs them against the signals RECORDED on previous runs"*, `REVISION_WINDOW = 30` —
cannot see a restatement under a holder that flips no recent signal.**

1. **Our own cached data** — ANSWERED, and the claim survives larger. `data/cache/vintages/ATEYY_US_daily.jsonl`:
   BACK_ADJUSTED on 2026-10-27 (26 years, 6,316 to 6,270 bars) AND again on 2026-10-31 (26 years) — the row
   names only the first. BTC-USD.CC's ledger shows a fetch at 04:27 UTC on 2026-11-01 whose last bar is
   2026-11-01, then CORRECTED 2026 on every next fetch; CHFSGD.FOREX the same.
2. **The failing thing's own docstring** — `t0_parity` says what it does and its window; it does not claim to
   see a whole-history re-scale, and its R1 basis is refuted by the vendor's documentation (B, below).
3. **Provenance and its scope** — `REVISION_WINDOW`'s R1 is "chosen a priori"; the vendor's *"Every new dividend
   re-scales the whole history behind it"* places restatements anywhere in the history. Clause (c): a declared
   basis bounds nothing about the value — and the value is wrong for this vendor.
4. **Who consumes the value** — T2's promotion gate reads the parity streak
   (`testing/promotion_judge.py` `t2_promotion_gate(parity_streak_unbroken=...)`), so a flip T0 cannot see is a
   streak that is wrongly unbroken.
5. **The store that records what happened** — `data/tester/t0_parity.jsonl` and `data/tester/t1_state.jsonl`
   (measured below: the forward record is not reproduced on today's bytes for six holders).
6. **The ledger** — addendum 761 raised the re-judge question (a/b/c) unanswered; **addendum 643 (1)** already
   rules the PASSED case (*"a cell whose verdict of record is PASSED is not re-judged on held-out data; its
   later life is the forward stage's monitoring"*) and **642** the failed one (*"a later read of the same
   held-out data can never grant a pass"*). R2: a disposition exists; it is applied, not re-asked.
7. **External research** — below.

The step that answered: **1**, with **6** answering the ruling half.

## Differential — what else could explain a forward record today's bytes do not reproduce

| candidate | evidence that separates it | verdict |
|---|---|---|
| a vendor RESTATEMENT of complete bars (back-adjustment, correction) | ATEYY's two BACK_ADJUSTED rows; a pure re-scale leaves returns unchanged, so it explains the HISTORY change and not the per-interval return misses | part of it |
| the tester consuming the INCOMPLETE newest bar (R-TB-4 ignored) | BTC's 04:27 fetch of a same-day bar then CORRECTED next day; the divergences sit on the newest bar of each interval; the vendor: *"Treat the last row of a 24/7 series as a partial bar"* | the larger part for 24/7 and fx; logged CL-482 (F43) |
| a path effect in T1 (a carried decision expired) | `pending_expired` is recorded on the state row; replay positions agree except where a recorded signal flipped | small; named |
| the measurement itself (first-sighting equity vs replay) | the replay runs the shipped `step_paper` on the same cost and params; BH-ISUS reproduces to 3.9e-5 | ruled out as the main cause |

## Classification (FIX_DRILL step 6)

The reading RECORDS and decides nothing: no money, venue order, universe or compliance act; no amendment; no
append-only rewrite; no external send; no new number in a decision path. **Not in a HALT class.** Two acts the
evidence points at ARE in one and are NOT taken here: extending T0's verdict window (a scope change in a path
T2 reads) — raised for Hussain as a RULING with its measured consequence; and enforcing R-TB-4 on the tester
path (a money-path timing change; ratified, but owed a before-and-after) — logged CL-482 into F43.

## Pre-mortem — this failed in a month: why?

- **The reading cried wolf** on every dividend: it compared levels, or its tolerance was tighter than the
  prints. Countered: returns, not levels; the bound derived from the series' own decimals; plants P1 and P2.
- **It anchored on a planted row** (CL-483 put 450+ in the live fx ledgers) **or a pre-sample block** (DPLM's
  first row is one). Countered: vendor, observation day and span filters; plant P3 and a unit test.
- **It said REPRODUCED for a holder whose returns were never compared.** Countered: the forward basis is on
  every row and the reason says UNMEASURED.
- **The consumed record grew without bound or slowed T1.** One row per (series, forward bar): about 50 a day;
  the index is read once per T1 run; `measure` costs 2.5 s a cycle (measured).
- **Nobody read it.** It rides on the tester's progress row every cycle and is written on change; the reader
  script prints it. Making it decide is a ruling, not this build.

## Research, graded

| Grade | Source | What it says, quoted | What it does here |
|---|---|---|---|
| A | Stark & Croushore, "Forecasting with a real-time data set for macroeconomists", Federal Reserve Bank of Philadelphia WP 01-10, published *J. Macroeconomics* 24(4) 2002; built on Croushore & Stark 2001, *J. Econometrics* 105(1) 111-130 (abstracts read 2026-11-02 at econpapers.repec.org; full texts CITED AND NOT QUOTED beyond the abstract) | measures of forecast error *"can be deceptively lower when using latest-available data rather than real-time data"*; *"for purposes such as modeling expectations or evaluating forecast errors ... the use of latest-available data is questionable"*; comparisons should be *"based on real-time data"* | the forward record must keep the vintage the decision was TAKEN on — the first-consumed value — and evaluating it on the latest vintage alone flatters it; this is why the consumed record keeps the first sighting and never rewrites it |
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth, *Science* 349(6248):636 (2015), "The reusable holdout"; arXiv 1506.02629 (abstract read 2026-11-02) | *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself."* | why a restated holder is NOT re-judged on its held-out window: a re-read on restated bytes is another adaptive look at the same holdout — the reasoning of rulings 642 and 643, which this build applies (§Rulings) |
| A | Ljungqvist, Malloy & Marston 2009, *J. Finance* 64(4) "Rewriting History" — quoted from `research/R-F29-restated-caches.md`, where it was read in full; this session did not re-read it | *"These changes are nonrandom ... and affect trading signal classifications and back-tests"*; and, the other way, *"back-tests done using the 2004 data instead of the historically more accurate 2007 data would significantly understate the profitability"* | restatements are systematic, so a holder's record must locate them; and the newer vintage may be the TRUER one, so the reading records both and chooses neither |
| B | EODHD, "API for historical data and volumes" (the vendor, selling the feed; read 2026-11-02) | *"Treat the last row of a 24/7 series as a partial bar that is still being written, not a settled close."*; *"Crypto and forex last bars carry the current UTC date while equities still show the previous session."*; *"Adjusted closes are recomputed, not stored."*; *"Every new dividend re-scales the whole history behind it"*; most exchanges update *"2-3 hours after the market closes"* | the two mechanisms behind every divergence measured below: the provisional newest bar (24/7 and fx) and the whole-history re-scale; and the refutation of `REVISION_WINDOW`'s R1 basis (*"vendor restatements land within days"*) |
| B | this estate's R-TB-4 (ratified 2026-08-14), as quoted in `adaptive_apex/series/trusted_series.py`: *"Bars beyond it are declared incomplete and must not be consumed ... A consumer that ignores the marker is the defect."* | — | the trusted flag recorded at consumption is R-TB-4's own marker; enforcing it on the tester path is CL-482 (F43) |
| E | whether T0's verdict window should cover every recorded forward signal — a scope change in a path T2 reads, so Hussain's (HALT class); the measured consequence is below | pre-registered as a ruling question, not built |

**The source that argues the other way, and what it changed.** Ljungqvist et al. (and Croushore's own
"latest data may be the truth") argue that the NEWER vintage is usually more accurate, which on its face says:
re-base the forward record on today's bytes and forget the first sighting. Stark & Croushore answer it for
EVALUATION: judged on the latest vintage, errors look *"deceptively lower"*. The reconciled design keeps both —
the first-consumed record is never rewritten, the comparison with today's vintage is recorded beside it, and the
reading decides neither which is true nor what to do.

## Reconciliation — code, vault, research

- **Code** (what runs): T1 marks each bar once, at first sight; T0 re-checks 30 recorded signals; the creation
  judge records its bytes (F29), the premium judge does not (CL-484); nothing on the tester side reads either.
- **Vault** (what was ruled and intended): 643 (1) — a pass's later life is the forward stage's monitoring; 642
  — a same-data re-read cannot grant a pass; R-TB-4 — the incomplete tail is not consumed; CL-480's own row —
  "the parity window extension and the intake fingerprint are engineering's once ruled".
- **Research** (what is known): restatements are systematic and continuous (A, B); a real-time vintage is the
  honest basis for evaluating a decision (A); a re-read of a holdout is an adaptive look (A).
- **Where they disagree, and why.** The vault assigns the restated pass to "forward monitoring" and the code
  has no monitor that can see it: **unbuilt intent**, which is this build. T0's R1 basis says restatements land
  within days and the vendor says every dividend re-scales the whole history: **an assumption the vendor's own
  documentation overturns** — the ruling half. The creation side says every judged row names its bytes and the
  premium route's do not: **unbuilt intent on a second writer**, CL-484.

**Agreement:** the three legs agree that a holder's forward record needs the first-consumed vintage on the record
and a re-check against today's bytes that a re-scale cannot trip — the code's measured divergences, the
vendor's documented mechanisms and the real-time-data literature point the same way; they DISAGREE on which
vintage is true (Ljungqvist et al. and Croushore against Stark & Croushore), and the build reconciles that by
recording both and deciding neither; the simulation (below) is the leg that found two of this build's own
designs false.

## Measurement (our own stores, 2026-11-02, HEAD 760a4ae2)

- **Station 1 — the row's claims, re-measured.** ATEYY's vintage ledger: BACK_ADJUSTED 2026-10-27 (26 years,
  6,316 to 6,270 bars — 46 bars gone from inside the span) and AGAIN 2026-10-31 (26 years); the row names one.
  The tester registry holds **49** strategies, 2 voided, so **47 legs**: the 13 original passes the row counts
  plus **34 HOLD passes admitted 2026-10-29**, which the row does not mention. T2 status: 9 HOLDING_AT_T1,
  38 REFUSED, 2 VOID (the row: "seven T1 strategies").
- **No pass carries its bytes.** 0 of 57 rows of `data/loop_state/bg_passes.jsonl` have a `data` block,
  including the 34 HOLD rows judged 2026-10-29, after F29 — logged CL-484 (F29).
- **T0's 30-bar window, measured against every recorded signal.** Recomputing all 47 legs' recorded T0
  signals on today's cache: S-BG-7685 (CHFZAR) 2 flips, 1 of them OUTSIDE the last 30 recorded; S-BG-7669
  (CHFSGD) 2 flips inside. Every other leg 0.
- **T1's recorded forward equity, replayed on today's cache** (read-only `t1_paper.step_paper` on temp files
  against the first-sighting equity per date in `data/tester/t1_state.jsonl`): of the 13 pre-HOLD legs, 8
  reproduce exactly and BH-ISUS-001 within rounding (3.9e-5); 4 do NOT — S-BG-7685 (worst interval 2.02% of
  log return), S-BG-10924 ATEYY (0.73%, with **no signal flip**), S-BG-7669 (0.73%, 22 of 39 intervals),
  S-BG-11265 (0.49%) — and among the HOLD legs, HOLD-BTC-USD.CC-1d (0.79%, its 2026-11-01 bar first served at
  04:27 UTC that day).
- **The vintage ledgers are contaminated** — CL-483 (F96): 13 files for symbols with no cache file, 150 planted
  rows in CHFZAR's ledger and 301 in EURUSD's, and a PRE-SAMPLE block as DPLM's first row.
- **The reading on the live stores, read-only** (`measure(write=False)`, design 2):
  INTACT 37, RESTATED_REPRODUCED 8, DIVERGED 2, UNMEASURED 0, no errors, 2.5 s. Anchors: 13
  EARLIEST_RECORDED (2026-10-16/17, the ledger's start), 34 VINTAGE_AT_JUDGEMENT (the HOLD passes, 2026-10-29),
  0 JUDGED (CL-484). DIVERGED: S-BG-7669 and S-BG-7685, by recorded-signal flips. ATEYY reads
  RESTATED_REPRODUCED **on signals only** — its returns are UNMEASURED until the consumed record has a bar,
  and the row says so.
- **Precision of the prints** (the bound's input): 2 to 12 decimals across the 45 cached series; the rounding
  bound per interval runs from 0.000 bp (fx, BTC) to 2.83 bp (ABBN.SW at 2 decimals).

## Simulation — `scripts/mc_f16_holder_restatement.py`

Pre-registered in §0; 320 worlds a seed (40 of each of eight kinds), 60 daily fetches each, the shipped module's
own functions, `t0_parity._rule_signals` on the families' cited grid points, `series.fingerprint` for every
vintage. Record `artifacts/mc_f16_holder_restatement_2026-11-02.json`.

**Design 1 FAILED the pre-registered rule, and the gate itself was wrong once — both found by running it.**

| run | seeds | I1 TPR / FPR | I2 | I3 (A0 TPR) | I4 W6 incomplete share | plants | verdict |
|---|---|---|---|---|---|---|---|
| design 1 | 16, 480, fresh 20261102 | 0.991-1.0 / 0.005 | 1.0 / 0.0 | 0.105-0.139 | 0.974, 1.0, **0.946** | P1 **NOT RED**, P2-P5 RED | **RED** |
| design 2 | 16, 480, fresh **2026110202** | 0.991-1.0 / 0.0-0.005 | 1.0 / 0.0 | 0.105-0.184 | 1.0, 1.0, 1.0 | 5 of 5 RED | **GREEN**, deterministic |

- **I4 on the fresh seed (a module defect).** Two W6 readings diverged by a recorded-signal flip ALONE, and a
  flip carried no cause, so the incomplete-bar share fell to 0.946. Design 2 attributes each flip from the
  consumed record's trusted flag (`flip_causes`): a signal recorded while its bar was still being written is the
  incomplete bar's. The criterion was not touched; a NEW fresh seed was drawn for design 2.
- **P1 read green (a gate defect).** `truth` computed its bound through `hr.return_tolerance` — the attribute P1
  zeroes — so under the plant the truth moved with the arm: float-noise worlds became MATERIAL and the plant's
  false alarms were counted as true positives. Design 2 runs `truth` on the shipped functions captured at
  import (`_SHIPPED`, `_as_shipped`). Lesson for the next gate: the oracle must never share an attribute with
  the arm under test.
- **Predictions, against the run.** A0's TPR "well under 0.5": 0.105-0.184 — HELD. A1's FPR "above 0.5":
  0.77-0.79 — HELD (a re-scaled history is a different digest and the same evidence). A3 meets I1 — HELD.
- **The residual false positive (0.005, one world on each fixed seed), explained, not tuned away.** Both are W2
  prompt-dividend worlds priced 0.93 and 2.1 and printed at 2 decimals, where one tick is 0.5-1% of the
  price; re-rounding after the re-scale moved a breakout / stretch threshold, so the RECORDED signal genuinely
  differs on today's printed bytes while the unrounded truth calls the world immaterial. On the live estate
  the coarsest tick relative to price is ABBN.SW's 0.01 at 70.68 (1.4 bp), two orders below that regime.
- Below-bound worlds (a true difference under 2x the rounding bound, excluded from the rates by §0): 5, 15
  and 6 of 320.

## Break-test before adopting

| check | result |
|---|---|
| reused holdout | none: the reading never reads held-out performance; a restated history is LOCATED by year, never re-scored (643 (1), 642) |
| hindsight labels | the tolerance is the rounding of the prints, derived from the series' own decimals; `ANCHOR_SPAN_SLACK_DAYS` and `DECIMALS_WINDOW` are a priori and stated (R1); nothing was fitted to the live readings |
| small N per cell | one reading per holder leg, no statistic pooled or tested; 47 legs |
| uncounted trials | none: nothing is selected, so nothing is a trial |
| cost differences | none: no cost enters a reading |
| a settled ruling it re-opens | none: 643 (1) and 642 are applied (R-CL480-1); 761's "UNRECORDED for ever" for judged rows stands — anchors live in the tester's own record (R-CL480-2); R-TB-4 is recorded, not enforced (CL-482) |
| an existing module it duplicates | `series/fingerprint.py` (reused: `locate`, `Fingerprint`), `scripts/restated_trials.py` (the creation side's reader; this is the forward stage's), `testing/proxy_fidelity.py` (a different question: research proxy vs trade route), `testing/t0_parity.py` (its 30-signal verdict is untouched; the reading re-checks every recorded signal in shadow with its own `recorded_flips`, which T0 does not call — a ruling decides whether T0's verdict should) |
| the gate's own invariants | two found false by running (above) and repaired before adoption |

## Rulings

- **R-CL480-1 (RULED by Hussain, "yes", ledger addendum 1021).** Addendum 761's
  re-judge question, as it bears on holders, is answered by rulings Hussain already gave: 643 (1) and 642. A
  restated holder is not re-judged on held-out data; it is monitored forward, by this reading.
- **R-CL480-2 (RULED by Hussain, "yes", ledger addendum 1023).** Holders judged before F29 are
  anchored in the TESTER's record to the oldest admissible vintage, basis named; the judged identity stays
  UNRECORDED and nothing is written onto a judged row.
- **RULING raised, HALT class, not taken:** T0's verdict window over every recorded signal (§Measurement; a
  scope change in a path T2 reads). Recommended after CL-482 lands, not before.

## Limits, stated

- the forward returns of bars consumed BEFORE the record began are unmeasured — LIMIT — by design: nothing
  recorded them; the station-1 T1 replay is their only evidence, and every reading's `forward.basis` says so
- a divergence is RECORDED and acted on by nothing — LIMIT — by ruling: what a DIVERGED holder does is the forward judge's (F50) and Hussain's
- year-level location cannot tell a deletion inside the span from a re-scale (ATEYY lost 46 bars inside an
  unchanged span and reads BACK_ADJUSTED) — LIMIT — fingerprint's year granularity (addendum 761), the bar counts are on the row
- the vintage ledger carries planted rows and pre-sample blocks; the anchor filters them — CL-483
- the premium route's passes carry no judged bytes, so no holder reads JUDGED today — CL-484
- the tester consumes incomplete bars — CL-482; until it lands, 24/7 and fx holders will read DIVERGED with the
  cause INCOMPLETE_AT_CONSUMPTION on most days
- a coarse print can flip a threshold rule under re-rounding (the gate's 0.005) — LIMIT — measured, outside the live estate's tick range

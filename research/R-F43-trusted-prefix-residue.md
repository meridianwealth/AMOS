# R-F43 — the trusted prefix's residue: what still reaches the fit untrusted

*Cluster `F43-TRUSTED-PREFIX-UNENFORCED` (CL-62, CL-83, CL-142, and CL-864 logged
by this build), handed to A1 2026-11-18 by the dispatcher. Session A1, worktree
wt-A1, base d1a92fb1. Written 2026-11-19. Every figure below was measured by
this session on the live cache (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`)
or the loop's own record, unless it says otherwise.*

The earlier research is `research/R-CL62-83-barclose.md` (the declaration,
addendum 588) and `research/R-CL142-trusted-prefix-at-the-sweep.md` (the
consumer, addendum 648). Their literature legs are cited here, not repeated.

---

## Part 1 — CL-142 / CL-864: the 4h and 8h translation

### Route (R4)

**The claim, with its file and its quote.** R-TB-4's exclusion stands down on
almost every 4h and 8h cell. `adaptive_apex/series/trusted_series.py`
`_declared_and_trusted`: *"`get_bars` returns `hourly[k-1::k]` for 4h and 8h,
so the j-th resampled bar closes at source index ``(j+1) * k - 1`` ... which
gives ``trusted // k`` resampled bars against ``n // k`` present."*
`adaptive_apex/data_vendors/market_data.py` `_clock_cut_hours`: *"A 4h or 8h
series from the 1h one, by the symbol's own clock (CL-518)."*

1. **Our own cached data — ANSWERED.** `data/loop_state/bg_trusted_prefix.json`
   (run_on 2026-11-19, written 06:35): by_state **LENGTH_DISAGREES 1,120**,
   OK 1,398, of 2,518 cells. All 1,120 are 4h or 8h: eodhd 4h 457, 8h 556;
   binance 4h 48, 8h 59. 40 resampled cells read OK.
2. Docstring: `trusted_reading` names LENGTH_DISAGREES as "the slice is refused
   and nothing is excluded". It is a NAMED state, not a silence, but the fold
   it feeds is read by nothing that alarms.
3. Provenance and scope: the `// k` translation was derived and broken against
   the positional resample on 2026-10-08 (R-CL142 §5). **Its scope was that
   resample.** CL-518 (8f1a9e87, 2026-11-04) changed the resample and no test
   tied the two. Clause (a): two owners of one fact (how a 4h bar is built)
   disagree, and the disagreement IS the finding.

The defect claim survives step 1 with the store's own figure. Logged through
the door as **CL-864** (K05, vault row, `FAULT_CLASS`, cluster F43).

### Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. The translation restates the resampler and drifted | 1,120 cells LENGTH_DISAGREES, all resampled; `_declared_and_trusted` still divides by `factor`; `_clock_cut_hours` since 8f1a9e87 | — | **Held** |
| G2. The 1h records are stale (another vintage), so lengths disagree honestly | would show as the record's `bars` ≠ the 1h file's rows | the measurement reads the record against its own file: `file_moved_since_record` 0 of 945 | Refuted |
| G3. The clock cut is wrong and the positional count was right | CL-518 measured 42% of SPY's 4h bars four hours apart under the old resample | — | Refuted: CL-518 is the ruled shipped cut; the reader follows it |

### Gap (R3)

**What is missing:** a translation of the 1h record's trusted prefix into the
4h/8h series that does not depend on how the resampler groups bars.
**What the system does today in its absence:** on 1,726 of 1,890 (file,
factor) cases it consumes every bar (LENGTH_DISAGREES); on 36 it slices by a
coincident count and keeps or drops the wrong bars; it is right on 128.

### Classification

Engineering. No money path, venue order, universe or compliance act; no
amendment; no append-only rewrite; no external send. **No new number:** the
boundary is the record's own `origin_close`, written by the fetcher under
R-TB-4 (ratified 2026-08-14). It moves which bars are fitted on 84 resampled
series (one bar each) — the ruling's own effect, already applied at every
native interval since addendum 648.

### Pre-mortem

*Assume this failed in a month.* (i) A resampler change that stops carrying
the closing finer bar's stamp — e.g. a bar stamped by its slot's OPEN. The
stamp rule would then keep the bar whose last hour is untrusted.
**Guard:** `tests/test_f43_resample_trust.py` resamples every world through
the SHIPPED `_clock_cut_hours` and compares with the truth read by index, so
such a change turns it red. (ii) A sidecar whose `origin_close` disagrees with
its `trusted_bars`. Measured: 0 of 945. (iii) A refetch between the series
read and the record read. CL-359's served record covers the sweep;
RECORD_PREDATES_SERIES names the case where the series ends after the record.

### Research, graded

Code and stores are the deciding legs here: the question is which owner of a
fact the reader must follow, not what the literature says. The literature on
consuming an unfinished observation (real-time data vintages, repainting) is
graded in `research/R-CL142-trusted-prefix-at-the-sweep.md` §3, both ways, and
is unchanged by this part.

| Source | Grade | What it says here |
|---|---|---|
| `series/clock_bars.py` docstring: *"A slot's bar is its LAST finer bar, carrying that bar's own stamp and close"* | code (what runs) | the contract the stamp rule reads |
| R-TB-4, `governance/ruling_register.py` (Hussain, 2026-08-14) | ruling | *"Bars beyond it are declared incomplete and must not be consumed"* |
| OpenTelemetry log data model: `Timestamp` "the time at the source" beside `ObservedTimestamp` (cited in `bar_completeness.py`) | A (a published specification) | `origin_close` is the source's time; using it rather than a count is reading the source's time |
| Against: R-CL142 §6 records two REFUTED designs (slicing inside `get_bars`; re-establishing completeness at read time) | D | the stamp rule is neither: it reads the declaration, not the clock, and does not touch `get_bars` |

### Reconciliation

- **Code** (what runs): `get_bars` cuts by clock; the reader assumes position.
  They disagree. Cause: **an unbuilt intent** — L31 pinned its translation to
  the resample of its day, and CL-518 changed the resample without a test
  that tied the two.
- **Vault** (what was ruled): R-TB-4 and L31's done-when, *"at every hunted
  interval and through the 4h/8h resample"*. The vault says done; the store
  says 44% unreached. **A stale document:** the cell was true on 2026-10-08.
- **Research**: no conflict.

### Measured on our stores

`research/measure_f43_residue.py`, run 2026-11-19 on the live cache, over all
945 1h files at both factors (1,890 cases):

| | 4h | 8h |
|---|---|---|
| shipped `// k`: stands down (LENGTH_DISAGREES) | 859 | 867 |
| shipped `// k`: applied, WRONG bars | 22 | 14 |
| shipped `// k`: applied, right | 64 | 64 |
| truth: one bar to exclude | 67 | 17 |
| stamp rule equals truth | 945 | 945 |

Artifacts: `artifacts/f43_residue/run1.json` (before) and
`artifacts/f43_residue/run2_after.json` (after; the SHIPPED reader with the
fix reads OK on 945 + 944 and equals the truth on 1,890 of 1,890, the one
other being RECORD_ABSENT on a file the fetcher was rewriting).

### Simulation

`tests/test_f43_resample_trust.py`
`test_cl864_the_stamp_rule_equals_the_truth_through_the_shipped_cut`: 3 seeds
(7, 11, 864) × 2 factors × 40 random worlds (random length, random gaps, every
trusted shape the fetcher writes, including UNDETERMINED's null
`origin_close`). Truth by index through the shipped cut. All equal.
Plant RED on HEAD (`// k`), twin GREEN after.

### Break-test before adopting

- **Reused holdout / hindsight labels / small N per cell / uncounted
  trials:** not a statistic; no selection is made.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It applies R-TB-4 where it
  already applies at every native interval.
- **An existing module it duplicates:** it REMOVES a duplicate. The `// k` was
  a second statement of the resampler. The `_declared_and_trusted` factor
  branch is kept, with a dated note, as the record of what ran.
- **A test it re-aims:** `tests/test_f43_trusted_prefix.py`'s two resample
  tests used a sidecar without `last`, which the fetcher always writes. The
  shared fixture `_write_series` now writes `first`/`last`. Assertions are
  unchanged; 19 collected before and after (17 selected, 2 deselected); 17
  passed after.

**Agreement:** code, store and simulation agree that the count translation
fails and the stamp rule equals the truth. The vault's done-when disagrees,
and that is the stale-document finding above.

### What the mechanism does that no check requires (R3)

It reads the resampler's CONTRACT rather than its arithmetic, so it survives
the next resample change. And the test that guards it resamples through the
shipped function, so a change that breaks the contract is caught at the
commit, not in a store six weeks later.

---

## Part 2 — CL-83: the Binance companion declares nothing

### Route

**Claim:** `adaptive_apex/data_vendors/market_data.py` `_write_companion`
publishes a sidecar with no completeness fields. CL-83's Status cell: *"the
OHLCV companion's sidecar carries no completeness fields"*. Step 1:
`research/measure_f43_residue.py`, **538 of 538** companions RECORD_MALFORMED
(all fetched 2026-11). Step 4, the consumer: `series/range_input.py`
`_trusted_count` borrows the close file's count when the two sidecars agree
on `bars` and `last`, *"Otherwise the newest row is not read"*. So the
consumer is conservative today. **The gap is the declaration, not the
exposure.**

### Differential

| Candidate | Verdict |
|---|---|
| The companion's rows differ from the close file's, so it needs its own computation | Refuted: the Binance branch builds both from one batch loop (`series` and `ohlcv` appended in the same iteration) |
| The companion needs the same declaration, computed once | **Held** |

### Gap

**What is missing:** the companion's own record of which rows had closed.
**What the system does today:** a reader borrows from a sibling file when two
sidecars happen to agree, and otherwise drops a row it may not need to.

### Classification and pre-mortem

Engineering, a write-site field. No verdict moves: `range_input` already
withheld the same row. *Failure in a month:* the companion and close file
diverge (one written, one failed). `_write_companion` swallows its failure, so
a stale companion keeps the OLD declaration of its OWN rows, which is still
true of them. That is better than today's borrow.

### Build and proof

`_completeness_sidecar` is computed once and passed to both writes; the
companion's `series_id` is `<symbol>@<interval>:ohlcv`.
`tests/test_f43_resample_trust.py::test_cl83_the_companion_carries_the_close_files_declaration`:
the plant (the newest kline closes after the fetch) is RED on HEAD and GREEN
after. The twin (all closed, nothing withheld) is GREEN after.

**Agreement:** code, store and consumer agree. The store fills at each
series' next refresh, which every fetch already does (addendum 132's
disposable cache).

---

## Part 3 — CL-62: venues with no calendar (.KO .SW .AS .PA .CO .XETRA)

**Measured** (`artifacts/f43_residue/run1.json`): 32 daily and 17 `_ohlcv`
files read UNDETERMINED: `.SW` 17, `.KO` 17, `.AS` 4, `.PA` 3, `.CO` 4,
`.XETRA` 4. Each withholds its final bar on every run, including bars that had
closed. Example: 000270.KO was fetched at 10:20 UTC on 2026-11-18, after KRX's
06:30 UTC close, and its bar was still withheld. **Direction:** this is
conservative. No open bar is consumed; one closed bar is lost on 49 files.

**Sources** (a research leg, fetched 2026-11-19, quotes in the session record):

| Venue | Close of the closing auction, latest | Source | Grade |
|---|---|---|---|
| KRX | 15:30 plus a random end of up to 30 s ("closed at the random time that KRX decides within 30 seconds from the closing point") | global.krx.co.kr | A |
| SIX | "17:30 (Random Time 2min)"; the window's direction is unstated | six-group.com trading-hours.pdf | A, but ambiguous |
| Euronext Paris and Amsterdam | ~17:35:30. The random window and the collar extension have no published upper bound in what was fetched | euronext.com AVD sheet, Trading Manual §4.2.3 | A, incomplete |
| Nasdaq Copenhagen | 16:59:30–17:00 | nordnet.dk (a broker selling brokerage); nasdaq.com unreachable | **B only** |
| Xetra | 17:35 *"earliest"*, random end with no stated maximum | Deutsche Börse parameters sheet and auction schedule page | A, no upper bound |
| Against | Xetra's own calendar page says trading runs "until 17:30", against 17:35+ on the parameters sheet; the closing price is set after 17:30 | deutsche-boerse.com | A vs A, reconciled: 17:30 is when the closing call opens |

**Classification: STOP for a ruling.** Only KRX publishes a hard upper bound.
For SIX, Euronext and Xetra, registering a close needs a safety margin past
the published "earliest" end, and that margin is a NEW NUMBER in a decision
path. Copenhagen has no A source. Addendum 768 ruled four named venues and
*"keep UNDETERMINED-withhold as the fallback for anything unregistered"*. That
fallback is what runs today, and it never trusts an open bar. **Not built.**
The ask goes to amos-assistant with this recommendation: register KRX at
15:30:30 Asia/Seoul (A source, hard bound), and keep the other five on the
ruled fallback until each has an A-grade upper bound.

---

## Part 4 — CL-62 / CL-142: records that cannot answer

**Measured:**
- `_ohlcv`: **0** unreadable records. CL-183's 134 have been refetched since.
- Unreadable daily records: **12**. Unreadable 1h records: **3** (HSBA, ISUS and SGLN on LSE). All 15 were fetched in Aug–Sep 2026.
- The loop's own record shows **0** RECORD_MALFORMED cells on 2026-11-19, so no sweep reads these files.
- Companions: 538 unreadable records, closed by Part 2 at each series' next refresh.

**Finding:** the exposure is latent. The reader's named state (consume
everything and say so) never fires on a cell the sweep fits today. **Not built:**
changing that state to withhold a bar would move no verdict today, and it
would reverse a design addendum 648 chose deliberately. Recorded as a
LEFTOVER rather than built on a reading with no exposure.

---

## Part 5 — proof before landing (2026-11-19)

- **Focused set** (`tools/suite_time.py focused --paths` with the four changed
  paths, `-n 8`): **617 collected, 617 passed**, 35 files. wt-A1 was synced
  to the live head while it ran; no surface file of this build moved.
- **`tests/test_f43_resample_trust.py`** (new): 13 collected, 13 passed. The
  plants are RED on HEAD's `trusted_series.py` (10 of 11 CL-864 nodes) and
  HEAD's `market_data.py` (2 of 2 CL-83 nodes).
- **`tests/test_f43_trusted_prefix.py`**: 19 collected (17 selected, 2
  deselected) before and after; 17 passed after.
- **`scripts/mc_f43_trusted_prefix.py`** (the L31 gate) read RED on the new
  reader: 6 of 18 twins alarmed. Its `_world` sidecar lacked `first` and
  `last`, which the fetcher always writes, so the stamp path read
  BOUNDARY_UNSTATED and kept every bar.
  - **Re-aimed the world, not the criterion.** `_world` now writes `first` and
    `last`. Every arm, plant, threshold and seed is unchanged.
  - Result: **GREEN, 18 of 18 plants alarmed, 0 of 18 twins**.
  - **Its limit, stated:** the gate's resample worlds are positional, so the
    gate alone would not have caught CL-864. The CLOCK-cut coverage is
    `tests/test_f43_resample_trust.py`, which resamples through the shipped
    `_clock_cut_hours` on three fixed seeds.

---

## Part 6 — CL-62, the venue calendars: the four steps (2026-11-19, asked by amos-assistant)

### Step 1 — the options, measured on our stores

`research/measure_f43_cl62_venues.py`, `artifacts/f43_cl62/step1_run1.json`. For each of the 49 daily and
`_ohlcv` sidecars reading UNDETERMINED, the fetch moment (`observed_at`) is compared with the venue's
published closing-auction end on the withheld bar's date.

| suffix | files | fetched after the published end | fewest minutes after |
|---|---|---|---|
| `.KO` | 17 | 17 | 124 |
| `.SW` | 17 | 17 | 725 |
| `.PA` | 3 | 3 | 743 |
| `.AS` | 4 | 4 | 576 |
| `.CO` | 4 | 4 | 936 |
| `.XETRA` | 4 | 4 | 723 |

**Measured: every one of the 49 withheld bars had closed when it was fetched.** The withhold costs a
closed bar on all of them and protects against nothing on today's stores.

| option | what it does | on today's stores |
|---|---|---|
| O1 | register KRX at its published latest end, 15:30:30 Asia/Seoul; the rest keep the withhold | regains 17 closed bars, trusts 0 open bars |
| O2 | register all six at the published "earliest" end plus an a-priori margin M | regains 49 for any M below 124 min; needs M, a NEW NUMBER |
| O3 | keep all six on addendum 768's withhold (today) | regains 0, trusts 0 open bars |
| O4 | register KRX at 15:30 with no random-end allowance | as O1 on today's stores; trusts an open bar if a fetch lands in the 30 s window |

### Step 2 — sources, quoted

A research leg fetched these on 2026-11-19. The full table is in Part 3.

| Grade | Source | Quote |
|---|---|---|
| A | KRX, global.krx.co.kr GLB0606010101T2 | "09:00~15:20 : Trading hours", "15:20~15:30 : Closing auction" |
| A | KRX, GLB0602020202T6 | "Every periodic call auction is closed at the random time that KRX decides within 30 seconds from the closing point." |
| A | SIX, trading-hours.pdf (valid 1 Oct 2026) | "Run Auction and Close (Random Time 2min)", Blue Chip row "17:20 17:30" |
| A | Euronext, Trading Manual (28 Nov 2022) | "All uncrossings take place on a random basis over a time period specified in the Appendix." |
| A | Deutsche Boerse, Xetra auction schedule | "Auctions have a random end. Times stated are the earliest times of the end of an auction." |
| B | nordnet.dk (a broker; sells brokerage) | Copenhagen closing call "Afslutning kl. 16:59:30-17:00" |
| A | AGAINST, Deutsche Boerse calendar page | "Trading on Xetra takes place from Mondays to Fridays from 9 until 17:30 CET": the closing call OPENS at 17:30; the price is set at 17:35 or later (parameters sheet) |

Only KRX states a maximum. The other four A sources state an earliest time or a window with no
stated bound.

### Step 3 — refine and recommend

**Recommendation: O1.** KRX's bound is a published hard limit, so O1 introduces no number. It is the
venue's own close, applied exactly as addendum 768 applied HKEX, ASX and TSX.

- **O2 is refused:** its margin M would be chosen, not sourced, which is a new number in a decision
  path.
- **O4 is refused:** it drops the published 30 s.
- **The other five stay on O3** until each has an A-grade upper bound.

**Break-test.**
- *A settled ruling it re-opens:* none. 768's fallback stands for the five.
- *An existing module it duplicates:* none. It adds a `VenueCalendar` beside `hkex`, `asx` and `tsx`.
- *Hindsight:* the 124-minute minimum is one snapshot per file. The simulation below is what tests the
  fetch-time risk.
- *Known gaps carried, as `KNOWN_GAPS_HKEX` did:*
  - KRX public holidays: no bar is dated on a closed day, so they matter only for session counting.
  - The CSAT-day one-hour shift (16:30 close; news sources, C): a fetch between 15:30:30 and 16:30 KST
    on that one day would trust an open bar. Named, and bounded by the simulation.

### Step 4 — PRE-REGISTRATION (written and committed BEFORE `scripts/mc_f43_cl62_venues.py` is run)

**World.** One withheld daily bar per (venue, day). The true auction end is the published end plus a
random draw:
- KRX: uniform 0–30 s; on a CSAT day, +60 min.
- The others: uniform over 0–2 min plus an extension tail drawn exponential with mean 2, 10 or 30 min
  (stress, because no bound is published).

The fetch moment is drawn from (a) the empirical step-1 offsets, resampled, or (b) uniform over the
60 minutes after the earliest end (stress where it matters, a fetch near the close; a 24-hour window would leave the O4 plant about 3.5 expected hits in 20,000 and let it read 0 by chance).

**Arms.** O1, O3, O4, and O2 at M = 15 and 60 min, measured but not proposed.

**Metrics.**
- OPEN-TRUSTED: the share of fetches where the option trusts a bar whose true end is after the fetch.
- REGAINED: the share of closed bars the option no longer withholds.

**Decision rule, fixed now.**
- An option is ADMISSIBLE only if OPEN-TRUSTED = 0 on every world except the named CSAT day.
  Materiality: one open bar trusted in any non-CSAT world refuses the option.
- Predictions:
  - O1: OPEN-TRUSTED 0 on every non-CSAT world, REGAINED ≈ 1 on (a).
  - O3: 0 and 0.
  - O4: OPEN-TRUSTED > 0 on world (b).
  - O2: OPEN-TRUSTED > 0 on (b) at the 10 and 30 min tails for M = 15.
- O1's CSAT-day rate is reported, not gated, and goes in the ask.

**Seeds.** Fixed 7 and 11; fresh: the run day. 20,000 fetches per arm, world and seed.

**Plants (R24).**
- RED: an O4 calendar on world (b) must alarm OPEN-TRUSTED.
- GREEN twin: the O1 calendar on the same path must stay at 0.

**Agreement:** step 1 (stores) and step 2 (sources) agree that O1 regains closed bars at no stated risk.
The simulation is the leg that can disagree, and it is pre-registered above.

### Step 4 — RESULTS (gate run 2026-11-19 from commit 5b77fd29; the pre-registration and the gate landed in that commit, before this run)

`scripts/mc_f43_cl62_venues.py --run-on 2026-11-19`, `artifacts/f43_cl62/gate_run1.json`. The script was
byte-identical to 5b77fd29 when run. Seeds 7, 11 and 20261119; 20,000 fetches per arm, world and seed.
**GREEN on all three seeds; every pre-registered check passed.**

| arm | world (a): our fetch times | world (b): fetches in the 60 min after the earliest end |
|---|---|---|
| O1, KRX at 15:30:30 | OPEN-TRUSTED 0, REGAINED 1.000 | OPEN-TRUSTED 0, REGAINED 0.995 |
| O3, the withhold | 0, 0 | 0, 0 |
| O4, KRX at 15:30 (the PLANT) | 0, 1.000 | **0.00345** (alarms, as predicted) |
| O2, M = 15 min, EU tail mean 2 / 10 / 30 min | 0 | 0.0001 / **0.044** / **0.241** (open bars trusted, as predicted) |
| O2, M = 60 min | 0 | 0, but regains 0 in a 60-min world (vacuous there) |

Figures for seed 7; seeds 11 and 20261119 agree in every verdict.

**O1 on the CSAT day, reported and not gated, as pre-registered.**
- World (a): OPEN-TRUSTED **0.0000** on all seeds, because our fetches land 124 min or more after the close.
- World (b): **0.991–0.992**. A fetch between 15:30:30 and 16:30 KST on that one day trusts an open bar.
- **This is a stated limit of O1.** It goes in the ask, with its remedy: register the CSAT shift as a dated
  exception when KRX announces it, or accept it as a known gap like HKEX's typhoon closures.

**Agreement:**
- Stores (step 1), sources (step 2) and simulation agree. O1 trusts no open bar on any ordinary day and
  regains every closed `.KO` bar.
- They DISAGREE on one named day, the CSAT. The simulation finds the risk there that the stores could
  not show, because no store fetch fell in that hour.

### Step 3b — option (c) broken on our stores in its own commit (sent back by Hussain, 2026-11-19)

(c) is "O1 plus a dated CSAT exception each year". It first appeared as a limit at step 3, so it is measured here.
Script: `research/measure_f43_cl62_csat.py`. Artifact: `artifacts/f43_cl62/option_c_run1.json`.

1. **What (c) changes on our 17 `.KO` files: nothing.**
   - Today, 2026-11-19, is a CSAT day. 11 of the 17 files were fetched today, at 17:34–17:49 KST.
   - **0 of 17** fell in the only window where O1 and (c) differ: after 15:30:30 KST and before 16:30:30 KST, on a CSAT date, with the fetch day's bar last.
   - On our fetch times, (c) and O1 give identical answers.
2. **The vendor's own bars do not show the shift the news reports.** Over every `.KO` 1h file and every CSAT date in the history (2020–2026, 74 file-days), the last bar of a CSAT day is the 15:00 KST bar, the same as an ordinary day's median. Three file-days on 2024-11-14 and all of 2020-12-03 end at 14:00. **None has a 16:00 bar.** That holds even today, fetched an hour after the reported 16:30 close.
   - The C sources say the session ran to 16:30; our vendor's data never shows trading after 16:00 on those days.
   - **R4 clause (a): two owners disagree, and the disagreement is the finding.** Either EODHD's `.KO` intraday does not carry the shifted hour, or the shift does not reach the bars we read. Either way, (c)'s yearly input (a news date, C) is contradicted by the one store we hold. It cannot be validated before use.
3. **Maintenance:**
   - One dated entry a year, sourced from news (C).
   - No KRX rulebook clause was found.
   - A missed year fails silently, and only for a fetch in that one hour.

**Step 3 revisited: the recommendation does NOT move.** O1 stands. (c) adds a yearly C-graded input that our own vendor data contradicts, and on our stores it changes 0 of 17 answers. The CSAT limit carried with O1 is restated: the simulated risk (0.99 for a fetch in that hour) assumes the shift is real. Our vendor's bars do not show it, and our fetches land after 16:30 KST anyway.

**Agreement:** stores and simulation agree (c) changes nothing on our fetches. The news (C) and the vendor's bars (D, ours) DISAGREE about the CSAT session. Recorded, not resolved: resolving it needs KRX's own notice, which was not found.

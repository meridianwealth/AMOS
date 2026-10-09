# R-CL142 — honouring R-TB-4 at the loader the sweep actually uses

*Cluster `F43-TRUSTED-PREFIX-UNENFORCED`, fault `CL-142`. Written 2026-10-08
by the F43 session. Every figure in this note was measured by this session on
this machine; where a figure moves, the note says so and says why.*

---

## 1. THE GAP, NAMED BEFORE THE BUILD (R3)

**What is missing.** `R-TB-4` is ratified (Hussain, 2026-08-14) and quoted
here verbatim from `adaptive_apex/governance/ruling_register.py`:

> Completeness is declared, not inferred. The provenance schema carries a
> machine-readable trusted-bar count — the number of bars from the start of
> the series that are complete. Bars beyond it are declared incomplete and
> must not be consumed: excluded from replay windows and from fitting, with
> the exclusion visible rather than silent. The series still loads; only the
> incomplete tail is refused. **A consumer that ignores the marker is the
> defect.**

The declaration is WRITTEN — `adaptive_apex/data_vendors/market_data.py`
emits the full schema at every fetch site, and that module's own docstring
states the division of labour deliberately: *"The returned series is
UNCHANGED — nothing is dropped here; the declaration travels beside the data
and the consumer's own rule decides."* The READER exists too:
`adaptive_apex/series/provenance.py` `trusted_prefix`, and
`adaptive_apex/research/bar_io.py` `load_trusted_bars` above it.

**What is missing is the consumer's rule.** `load_trusted_bars` has no
non-test caller anywhere in `adaptive_apex/`, `scripts/` or `tools/`, and
`trusted_prefix`'s only non-test callers are that one dead function and the
plant harness `scripts/mc_barclose.py`.

**What the system does in its absence.** The sweep's per-instrument prologue
(`scripts/loop_background.py` `_instrument_cell`, the `get_bars` call at
:2175) takes the whole file and keys five things on `series[-1]`: the
interval-aware bar floor (:2204), the staleness gate (:2217), the
identity/reference-price check (:2224), `data_date` and through it
`cell_run_on` (:2270-2271), and the per-cell fit, where
`run_specifications.single_returns` computes positions through the end of the
series. So the most recent signal on every affected instrument is computed on
a bar the file's own record says had not closed.

## 2. STATION 1 — FOUR OF THE ROW'S OWN CLAIMS MOVED

The fault row has been restated against the code and the stores. This is the
tenth consecutive cluster in which station 1 moved a row's own figure, and
here it moved the FIX SITE, which is the part that mattered.

| Grade | The row says | Measured 2026-10-08 |
|---|---|---|
| D | *"315 of 1,340 cached series"* | **316** on the census, and `adaptive_apex/series/cache_provenance.py`'s own docstring already said 316. A contradiction between two owners is the finding (R4 clause (a)); the module is right and the row is one low |
| D | *"the creation loop's own loader `held_book.load_adjusted_series`"* | **It is not the sweep's loader.** `grep` for `load_adjusted_series` in `scripts/loop_background.py` returns two sites: the import at :71 and the forward-regime `series_fn` at :176. The SWEEP loads through `adaptive_apex/data_vendors/market_data.py` `get_bars` at :2175. `load_adjusted_series` feeds the held book (g4) and the forward-regime weights only |
| D | *"315 of 1,340"* as the exposure | The census reads only the two files the HELD BOOK prefers (`_ohlcv.csv`, `_daily.csv`), so it cannot see the intraday cache at all. Over every cache CSV: **786 files past their trusted prefix — daily 323, 1h 232, 15m 231** — and 949 stems carry an intraday file, 32 of them absent from the census's stem set entirely |
| D | *"143 carry a record too incomplete to answer"* | **146 across the whole cache** (134 `_ohlcv.csv`, 12 `_daily.csv`): the census's 143 is 134 plus the 9 daily-only stems, because an `_ohlcv` file shadows its own `_daily` sibling in the loader's preference order. **Every one of the 134 `_ohlcv` files is unreadable**, so the file the held book reaches for FIRST is the one whose record cannot answer |

**The 316 and the 786 are the same defect counted over different file sets,
and neither is a constant.** Re-running the identical whole-cache code twenty
minutes apart gave **790 then 786** (1h: 236 then 232). The fetch daemons
rewrite `data/cache/` continuously — the newest `_1h.csv` mtimes are seconds
apart — and a refetch taken after the bar closed moves a file from past=1 to
past=0. Two of this session's own measurements disagreed by 4 and the
disagreement was chased rather than rounded (R4 clause (a)). **The honest
form of this figure is a rate with its moment, not a number**, which is
exactly what the row's "315" was not.

## 3. LEG ONE — THE LITERATURE, GRADED, AND IT CUTS BOTH WAYS

The question the literature can answer is not *"is an unclosed bar bad"* —
that is arithmetic. It is the harder one the ruling implies: **R-TB-4
excludes the tail from FITTING as well as from decisions, and is that right,
given that the tail is the best-measured bar by the time the fit runs?**

The apt A-grade literature is the real-time / data-vintage programme in
macroeconomic forecasting, which is the same question with revisions in place
of bar closes: a value available at `t` differs from the value the same
series later reports for `t`, and the researcher must choose which one a rule
is evaluated on. Quoted from source — the PDF was fetched and the text
extracted with `pypdf` rather than recorded as cited-and-not-quoted.

| Grade | Source | What it says, quoted | Direction |
|---|---|---|---|
| A | Croushore, *Forecasting with Real-Time Macroeconomic Data*, Handbook of Economic Forecasting, June 2005, §I, reporting Diebold & Rudebusch (1991a, 1991b; the second is *JASA* 86, 603-610) | *"They put together a real-time data set on the leading indicators and concluded that the index of leading indicators does not lead and it does not indicate!"* | **FOR.** A rule that performs on revised data can fail entirely on the vintage actually available. The strongest statement of why the available value is the one that governs |
| A | Croushore 2005 §III, reporting Stark-Croushore (2002) | *"forecasts can be quite sensitive to data vintage and that the vintage chosen and the choice of actuals matters significantly for forecasting results"* | **FOR** |
| A | Croushore 2005 §IV, reporting Cole | coefficient estimates *"polluted by data errors by 7 to 25 percent, depending on the estimation method"*, and *"the use of preliminary rather than revised data resulted in a doubling of the forecast error"* | **FOR**, and it is about ESTIMATION, which is the half R-TB-4 is hardest to justify on |
| A | Croushore 2005 §III | *"If we want the best measure of a variable, we probably should consider the latest-available data as the 'truth'"* | **AGAINST.** For measuring a relationship rather than simulating a decision, the complete value is the better value. This is the serious objection to excluding the tail from a FIT |
| A | Croushore 2005 §III, Stark-Croushore (2002) | *"forecasts for output growth were not significantly better when based on latest-available data, even when latest-available data were used as actuals"*, and *"we can not draw any broad conclusions about forecasting output growth using real-time versus latest-available data"* | **AGAINST.** The effect is not universal and was absent on the full sample for one of the two variables tested |
| A | Croushore 2005 §IV, reporting Trivellato-Rettore (1986) | *"data errors led to biased coefficient estimates by less than 1% and contributed at most 4% to the standard error of forecasts. Thus, data errors were not much of a problem in the model."* | **AGAINST.** A measured case where the magnitude is negligible |
| A | Croushore 2005 §II | *"For some series, revisions may be close to white noise, in which case we would not expect forecasts to change very much."* | **AGAINST** |
| A | Lo & MacKinlay, *An Econometric Analysis of Nonsynchronous Trading*, Journal of Econometrics 45 (1990) 181-211 | nonsynchronous observation induces spurious autocorrelation and cross-autocorrelation, substantial in PORTFOLIO returns and small in individual short-horizon returns | **AGAINST the FIX's SHAPE**, not against the ruling: excluding the tail on some instruments and not others observes the book at different moments, which is the nonsynchronicity this paper models. Cited for the mechanism; the magnitudes are not quoted from source and bound nothing here |

**C-grade was found and is leaning on nothing.** A search for the partial-bar
question directly returns only vendor blogs and algo-trading marketing
(`stratbase.ai`, `arrowalgo.com`, `easyalgotrading.com`, `pineconnector.com`
and similar). Several state the right rule — *"a 20-period moving average of
closing prices should use the 20 most recently COMPLETED candles"* — and none
measures anything. They are recorded as agreeing and are given no weight,
per the method: decide on A, let B shape, never lean on C. **No B-grade
source was found at all** for this question, which is itself worth saying:
the practitioner literature on partial bars is advice, not measurement.

### The reconciliation, and it is the reason the AGAINST leg loses HERE

The against-leg is real and would bite a different estate. It loses on this
one for a reason that is a property of this code rather than of the argument:
**in `_instrument_cell` the fit's last bar and the live signal's bar are the
same object.** `single_returns` computes positions through the end of the
series and the end of the series is what a live decision keys on, so there is
no fit whose tail could be excluded independently of the decision. The
clean separation the literature relies on — estimate the relationship on
revised data, evaluate the rule on vintage data — is not available at this
call site, and R-TB-4 rules the conservative side of a tie it cannot split.

Two further things follow, and both are on the record rather than quietly
assumed:

* **The negligible-magnitude objection is CONCEDED for the fit and is
  irrelevant.** One bar in 7,500 moves no Sharpe. Nobody is claiming it
  does. What moves is the newest signal, on 870 cells.
* **The nonsynchronicity objection is REAL and bounded by measurement, not
  by argument.** See §5: the exclusion is per-instrument and therefore
  uneven, so the book is observed at mixed moments. Today it is uneven by at
  most one bar and the direction is toward the DECLARED moment on every
  affected instrument, so the spread of observation moments narrows rather
  than widens. That is an argument that must be re-made if a series ever
  declares more than one untrusted bar; it is not a general proof, and it is
  flagged as the thing to re-check.

## 4. LEG TWO — OUR OWN STORES, MEASURED

Measured 2026-10-08 on this machine over `data/cache/` (3,364 price CSVs,
3,364 sidecars). Every figure here is reproducible from the tree; the
scratch scripts are named in the addendum.

**The exposure, by file.** 786 of 3,364 cache CSVs are loaded past the prefix
their own record trusts, **every one of them by exactly +1** — daily 323,
1h 232, 15m 231, `_ohlcv` not answerable at all. The distribution has no mass
anywhere but 0 and 1.

**The basis of every exclusion, which is the finding the row does not carry.**
Reading `completeness_basis` off each sidecar:

| Basis | Files | What it means | Has the bar closed by 2026-10-08T12:00Z |
|---|---|---|---|
| `VENDOR_CLOSE_TIME` | 450 | Binance stated the close; the bar really was open at the fetch | 463 CLOSED SINCE, 8 STILL OPEN |
| `UTC_GRID` | 96 | a convention of the grid for an always-open venue — all 79 daily ones are `.CC` | mixed |
| `UNDETERMINED` | 244 | **no vendor close time and no session calendar**: nothing was established, and `bar_completeness` withholds the bar as its conservative default | **unanswerable — these sidecars carry no `origin_close` at all** |

**The 244 are the load-bearing half and they are all one thing:** venue
`unregistered`, every one of them, and the symbol suffixes are `.FOREX` 157,
`.TO` 24, `.HK` 21, `.SW` 12, `.KO` 11, `.AU` 10, plus a handful of EU
listings. `adaptive_apex/runtime/session_calendar.py` registers exactly
`ibkr`, `kraken` and `lse`, so for a Toronto or a Seoul listing nothing can
say when the bar closed and `bar_completeness` records
`UNDETERMINED`.

**This is R4 clause (c) in a new dress, and it is why this leg was measured
rather than reasoned.** For the 450 `VENDOR_CLOSE_TIME` files the exclusion
is a MEASUREMENT: the vendor said the bar was open. For the 244 it is the
ABSENCE of a measurement turned into a value — and R-TB-4's own
implementation note already ruled that the absence is to be read as
not-consumable, quoted from `adaptive_apex/data_vendors/bar_completeness.py`:
*"`trusted_bars` is a statement about what may be CONSUMED, not a
metaphysical claim about the bar, and declining to consume a bar whose
completeness cannot be established is R-TB-1's posture expressed as the only
value this field can carry."* So the ruling covers them, this build honours
it, **and the durable repair for those 244 is to register their venues'
calendars on the INGEST path — which is a different act with a different
owner and is logged rather than taken here.**

## 5. LEG THREE — THE SIMULATION AND THE MONEY-PATH BEFORE-AND-AFTER

The row requires *"a money-path before-and-after on what the sweep spawns"*.
Measured over every `(instrument, interval)` cell the sweep can load from the
cache — 5,105 of them across all five hunted intervals — re-running the
sweep's own four gates on the whole series and on the trusted prefix, with
every constant read from the module that owns it (`data_gate.MIN_HISTORY_BARS`,
`loop_background.HUNT_BARS_PER_DAY`, `sentinel.STALE_MAX_AGE_DAYS`,
`sentinel.IDENTITY_MAX_RATIO`).

| | cells | lose a bar |
|---|---|---|
| 1d | 1,336 | 323 |
| 1h | 948 | 232 |
| 15m | 946 | 231 |
| 4h (resampled from 1h) | 945 | **59** |
| 8h (resampled from 1h) | 945 | **25** |
| **total** | **5,105** | **870** |

**The gates:**

* **newly fails the interval-aware bar floor: 3 cells** of 2,840 that pass it
  today — one direct, two resampled.
* **newly reads STALE: 0** of 3,013 fresh cells. `STALE_MAX_AGE_DAYS` is 30,
  so one bar moves an age from N to N+1 and only a cell sitting exactly at 30
  could flip. None does.
* **identity / reference-price check: 0 flips.** The threshold is a 3.0x log
  ratio against 665 venue reference prices; one bar does not move a price
  threefold.
* **`data_date` MOVES on all 870.** In `--continuous` mode `data_date` IS
  `cell_run_on`, so every affected cell is dated one bar earlier. **This is
  the whole consequence, and it is the intended one** — the cell is dated by
  the newest bar that had closed instead of by one that had not.

### The resample result, which the arithmetic predicted and the measurement confirmed

4h and 8h have **no cache file of their own**: `get_bars` resamples them in
memory from the 1h series as `hourly[k-1::k]`. So `trusted_prefix` applied to
a resampled series would be wrong by a factor of `k`, and the count must be
translated. Derived, then broken against the cache:

> a resampled series has `n // k` bars and its trusted prefix is `t // k`,
> because the j-th resampled bar closes at 1h index `(j+1)*k - 1`

Verified on 10 resample cases across five crypto symbols and both factors,
with two assertions beside the count — the last trusted resampled bar's
closing hour must sit INSIDE the 1h trusted prefix, and the first excluded
one's must sit outside. 0 failures. And on 9 direct cases,
`len(get_bars(...))` equalled the file's row count exactly.

**The non-obvious consequence, found by running it and not by reading it:**
the resample excludes a bar only when the untrusted 1h bar happens to be a
group-CLOSING hour, which is about one time in `k`. Measured: 59 of 948 at
4h (6.2%, against 232/948/4 = 6.1% predicted) and 25 of 948 at 8h (2.6%
against 3.1%). **A naive implementation that sliced the resampled series by
the 1h trusted count would have dropped roughly `k` times too many bars**, and
nothing downstream would have said so.

## 6. BREAK TESTS — WHAT WAS TRIED AND WHAT CAME BACK FALSE

* **The length cross-check is currently vacuous and is PLANTED rather than
  trusted.** Comparing each sidecar's own `bars` field to its file's row
  count returned **0 disagreements on 3,215 cells**, so a check that refuses
  to slice on a length mismatch has never fired on real data. A check that
  cannot be observed to work is not evidence it works (the L09 precedent:
  *after you build a guard, measure what it refuses on real data* — here the
  answer is "nothing", stated). The gate therefore plants one.
* **Slicing by count is wrong if anything reorders or trims the series
  first, and the loop does exactly that.** `TRUNCATE` cuts TON/APT/ARB at the
  FRONT (`scripts/loop_background.py` :2196), and `trusted_bars` counts from
  the START, so a front-trim invalidates the count entirely. **The exclusion
  must therefore be applied BEFORE the truncation, not after** — the order is
  part of the fix, not an implementation detail, and it is pinned by a test.
* **A first design put the slice inside `market_data.get_bars` and it was
  REFUTED by that module's own docstring**, which states the no-drop
  contract as a deliberate L04 decision: *"The returned series is UNCHANGED —
  nothing is dropped here."* Moving the slice there would silently change
  every one of `get_bars`' callers, including the fx and pilot measurement
  scripts, and would reverse a documented ruling's division of labour in an
  act that is not about it. Rejected; the consumer is the right site and
  R-TB-4 says so in terms.
* **A second design re-established completeness at read time** — the sidecar
  carries `origin_close` and the interval, so a reader could ask whether the
  untrusted bar has closed BY NOW and consume it if so (463 of 471 have).
  **REFUTED on two grounds, either sufficient.** It reads the wall clock
  inside a decision path, which the determinism rule bars; and it re-DERIVES
  completeness at the consumer, which is precisely what R-TB-4 forbids —
  *"Completeness is declared, not inferred"*. The right place for that
  improvement is a refetch, which rewrites the declaration. Recorded because
  it is the design a later session will reach for.

## 7. THE DISQUALIFIER CHECKLIST, RUN BEFORE ADOPTING

| Disqualifier | Verdict |
|---|---|
| reused holdout | Not applicable: no selection happens here |
| hindsight labels | **This is the opposite of hindsight** — the change REMOVES information that was not available |
| small N per cell | N is 5,105 cells and 3,364 files; no cell-level estimate is made |
| uncounted trials | No trial is run; one rule is applied |
| cost differences | No cost figure changes; the registry is untouched |
| a settled ruling it re-opens | **None. It CLOSES one.** R-TB-4 is ratified and unenforced; `CL-142`'s own row reads `Needs a ruling: no`. `tools/rulings_tickets.py` reports no open tickets |
| an existing module it duplicates | **Checked with `tools/capability_inventory.py --check trusted` and `--check completeness` before building** (31 and 12 modules named). The rule itself is NOT re-implemented: the slice is `provenance.trusted_prefix` and the record is `provenance.TailExclusion`. What is new is the RESOLUTION — which file `get_bars` read, and the resample translation — which no existing module performs |

## 8. WHAT THE MECHANISM DOES THAT NO CHECK REQUIRES (R3)

Stated, because a build scoped to a green check is a build that has not
closed its gap:

1. It covers the **intraday** intervals the nightly census cannot see — 463
   of the 786 affected files, and 32 stems the census does not even list.
2. It **translates the trusted count through the 4h/8h resample**. Nothing
   else in the estate does, and the naive slice is wrong by a factor of `k`.
3. It reports the **BASIS** of each exclusion, so a reader can tell a
   vendor-stated open bar (450 files) from one nobody could establish (244).
4. It **refuses to slice on a length disagreement** rather than dropping the
   wrong bars — vacuous today, planted in the gate.
5. It is a **stated NO-OP where the record cannot answer** (146 files),
   recorded as a named state rather than as a silent pass or a refusal that
   would stop the loop on every `_ohlcv` series.

## 9. WHAT THIS DOES NOT FIX, AND WHO OWNS IT

* **The 244 `UNDETERMINED` files.** Honouring the declaration is correct and
  permanent for them, because `UNDETERMINED` is a property of the venue
  mapping rather than of the moment: those instruments will lose their newest
  daily bar on every run until a calendar is registered for their venues. The
  repair is on the INGEST path — `session_calendar.py` registers `ibkr`,
  `kraken`, `lse` and nothing else — and it is a data/governance act, not
  this consumer's.
* **The 134 unreadable `_ohlcv` sidecars**, which are the files the held book
  reaches for first. They predate the schema; the fix is a refetch or a
  backfill at the write site.
* **`held_book.load_adjusted_series`** — the row's named site — is NOT
  changed by this build, because it is not the sweep's loader. Its own
  separate defect was found during this cluster and logged through the door
  as `CL-147`.

**Agreement:** the three legs agree on the direction and disagree on the
magnitude, and the disagreement is the useful part. The A-grade literature
says the available vintage is what governs a decision and says, with equal
authority, that the complete value is the better measure of a relationship
and that the magnitude is often negligible — so it settles the live signal
and does NOT settle the fit. Our own stores settle it: 786 files, 870 cells,
every one by exactly one bar, and at this call site the fit's last bar IS the
live signal's bar, so the literature's separation is unavailable and the
ruling's conservative side is the only consistent one. The simulation agrees
on direction and supplies the magnitudes neither other leg could: 3 cells
newly fail a gate, 0 newly read stale, 0 identity flips, and 870 cells are
dated one bar earlier — which is the intended effect and the whole of the
effect. Where the literature argues against (Trivellato-Rettore's under-1%,
Stark-Croushore's null result on output growth) it is arguing about estimator
accuracy, which this change concedes it does not improve.

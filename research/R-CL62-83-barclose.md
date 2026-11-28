# R-CL62-83 — the in-progress bar: who declares a bar complete, and when

*Station 5 of the L04 fold, 2026-10-05. Cluster: CL-62 (the daily cache holds
the fetch day's open candle) and CL-83 (the intraday cache holds the open
kline). Owner module `adaptive_apex/data_vendors/market_data.py`; the gap each
row names is the same one.*

---

## 0. THE GAP, NAMED BEFORE ANY BUILD (R3)

**What is missing:** nothing on the ingest path establishes whether the newest
bar of a fetched series had closed when it was written, and nothing records an
answer. The estate has the RULE (R-TB-3, R-TB-4, both ratified 2026-08-14), it
has the READER (`series/provenance.py` `trusted_prefix`, `research/bar_io.py`
`load_trusted_bars`, `replay/csv_replay_adapter.py`), and it has no WRITER: the
sidecar `market_data.py` emits carries none of the fields those readers
require, so the rule is not merely unenforced on cached series — it is
**inapplicable** to them.

**What the system does today in its absence:** the vendor's last element is
appended like any other, cached as a close, and consumed as a close by the
judge, the paper engine and the screens. `loop_background.py:1040`'s refresh
rule then reads `cached[-1] < today` and stops refreshing, so the partial bar
is frozen for the remainder of the day.

**What the mechanism must do that no check requires** (R3's test): make every
cached series able to STATE its own trusted prefix from the strongest evidence
available for that series — the vendor's own close-time field where it exists,
the venue's session calendar where it does not, the UTC grid for a 24/7 venue,
and an explicit UNDETERMINED where none of the three can speak. No check asks
for the basis; the basis is what lets a later reader tell a measured answer
from a conservative one.

---

## 1. LEG 1 — THE ESTATE'S OWN RECORDS AND DATA (R4 step 1 first, literature last)

### 1a. Measured on this tree, today — `scripts/measure_barclose.py` over `data/cache/`

| what | CL's figure (2026-09-30 / 10-02) | measured 2026-10-05 |
|---|---|---|
| daily series ending on the fetch day | 154 of 1,059 | **234 of 1,193** |
| …by suffix | 82 `.FOREX`, 67 `.CC`, 4 `.AU`, 1 `.KO` | **127 `.FOREX`, 83 `.CC`, 21 `.HK`, 3 `.AU`** |
| …PROVEN open when written | "149 of the 154" | **83** proven; **151 UNDETERMINED** |
| intraday files with an open tail | 226 of 269 Binance 1h | **452 of 538** Binance (1h+15m), **4 of 1,356** EODHD |
| sidecars meeting `provenance._REQUIRED` | not measured | **0 of 3,087** |

Three restatements, each of a figure the row quotes of itself:

1. **CL-62's strongest number cannot be reproduced.** "149 of the 154 are open
   candles" reads as 97% established. Tested against each venue's own session
   close, only **83 are provable** — every one of them `.CC`, where Kraken is
   always open and the UTC grid settles it. The other **151 are UNDETERMINED
   because the estate registers no session calendar for `.FOREX`, `.HK` or
   `.AU`** (`runtime/session_calendar.py` registers exactly three venues — `kraken`, `lse`, `ibkr` — and refuses a venue it does not know rather than guessing
   OPEN). The row was not wrong about the risk; it was unprovable with what the
   estate owns, and said otherwise.
2. **CL-62's Where cell is one site short.** `get_daily_ohlcv` (134 cached
   series) writes the same tail through the same path and is not named.
3. **CL-83's Where cell is one branch short.** It names the Binance branch.
   The EODHD intraday branch has the defect too — 4 files today, small only
   because EODHD's own publication lag usually hides it, which is luck and not
   a mechanism.

**A fourth site neither row names:** `market_data.to_weekly` appends the final
ISO week unconditionally, so **139 of 1,059** daily series would yield a
part-week weekly bar. It has **no caller today** outside its own module, so it
is recorded as latent, not live — counted here so the cluster is not folded one
site short, and deliberately not inflated into a present harm.

### 1b. The rulings that already govern this, found at R4 step 6

CL-62's Needs-a-ruling cell says **YES — which clock closes a bar (venue
session vs UTC midnight vs wall clock)**. Searching the record first, as R2
requires, finds the question already answered twice, on the same day:

* **R-TB-3** (ratified Hussain 2026-08-14, `series/alignment.py`): *"A decision
  taken at moment `t` may use, from any resolution, only bars whose CLOSE time
  is at or before `t`. A bar still open at `t` does not exist for that
  decision."* Clause 1 settles the clock question by refusing to answer it
  estate-wide: *"Which moment the stamp denotes is a property of the source, so
  `SeriesProvenance` carries `timestamp_convention` and this module refuses to
  guess."*
* **R-TB-4** (ratified Hussain 2026-08-14, `governance/ruling_register.py`):
  *"Completeness is declared, not inferred. The provenance schema carries a
  machine-readable trusted-bar count … Bars beyond it are declared incomplete
  and must not be consumed … A consumer that ignores the marker is the
  defect."*
* **The undetermined case is ruled too**, in the ledger entry of the session
  that implemented R-TB-4: *"The conservative reading is taken and stated:
  `trusted_bars` is a statement about what may be CONSUMED, not a metaphysical
  claim about the bar, and declining to consume a bar whose completeness cannot
  be established is R-TB-1's posture expressed as the only value this field can
  carry."*

**So the clock is not an estate-wide policy choice and never was.** It is a
per-series declaration, and where the series cannot declare it the bar is not
consumed. CL-62's ruling flag is RESTATED to *already ruled*, not resolved by
this session.

### 1c. Where the code, the vault and the record disagree, and WHY

`series/alignment.py`'s own docstring says *"Apex has no session calendar — the
known gap `data_integrity._baseline_spacing` already documents"*, and the
R-TB-4 session recorded the ISUS bar as unsettleable for the same reason.
**Both are now stale**: `runtime/session_calendar.py` exists, registers three
venues with published hours, and `data_vendors/freshness.py` already consults
it. The disagreement is not staleness of intent — it is **a dependency that
landed after the rule was written**, the same shape R4's commentary records
twice before ("the intent was built for a different caller"). The reconciled
picture: the conservative reading stands as the DEFAULT, and is now
over-conservative for exactly the venues that have a calendar — which is why
the design below carries a basis field rather than a boolean.

---

## 2. LEG 2 — THE LITERATURE, GRADED, WITH ONE SOURCE ARGUING THE OTHER WAY

| Grade | Source | What it says, read from the source |
|---|---|---|
| A | OpenTelemetry Logs Data Model (normative specification, [opentelemetry.io](https://opentelemetry.io/docs/specs/otel/logs/data-model/)) | Two timestamp fields, never one. `Timestamp` is *"Time when the event occurred measured by the origin clock, i.e. the time at the source."* `ObservedTimestamp` is *"Time when the event was observed by the collection system."* The conversion rule is *"Use `Timestamp` if it is present, otherwise use `ObservedTimestamp`"* — the observer's clock is a FALLBACK that announces itself, never a substitute that passes as the origin. |
| A | Bańbura, Giannone & Reichlin, *Nowcasting*, ECB Working Paper 1275, December 2010 ([ecb.europa.eu](https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1275.pdf)); the method is Giannone, Reichlin & Small, *J. Monetary Economics* 55(4) 665–676, 2008 — **THE SOURCE THAT ARGUES THE OTHER WAY** | *"We define nowcasting as the prediction of the present, the very near future and the very recent past."* The incomplete end of the sample is the normal condition, not a fault: *"the information sets are characterised by the so called 'jagged' or 'ragged' edge"*. And discarding it costs: *"the timeliness of data matters, that is the exploitation of early releases leads to improvement in the nowcast accuracy."* On this reading, refusing the open bar throws away the single most informative observation about the present. |
| B | Daniel, Sornette & Wöhrmann, *Look-Ahead Benchmark Bias in Portfolio Performance Evaluation*, arXiv:0810.1922 [q-fin.PM], 2008 (ETH Zürich / Swiss Finance Institute working paper; **this session did not locate it in a peer-reviewed journal of record, so it is graded B and not A**) | A filtration breach is not a rounding error: the bias *"can exhibit a surprisingly large amplitude for portfolios of common stocks (up to 8% annum for the S&P500 taken as the benchmark)"* and produces *"a gross overestimation of performance metrics such as the Sharpe ratio as well as an underestimation of risk, as measured for instance by peak-to-valley drawdowns."* Their breach is benchmark-constituent look-ahead, **not** bar completeness — the transfer is the magnitude and the direction (Sharpe up, drawdown down), not the mechanism. |
| B | Fowler, *Bitemporal History* (martinfowler.com; practitioner, and he sells consulting — stated as the grading rule requires) | The two dimensions in plain terms: the actual history of a value, against *"what did we think Sally's salary history was on February 25?"*. The failure of conflating them is operational, not philosophical: *"often we cannot ignore that on Feb 25 we thought the salary was $6000, after all that's when we ran payroll."* |
| A | Binance (vendor primary) Spot REST, Klines/Candlestick Data ([developers.binance.com](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints)) | The response array's index 0 is **"Open time"** and index 6 is **"Close time"**. The estate reads index 0 and index 4 and discards index 6 — **the vendor states the bar's close and we throw it away.** |
| — | Snodgrass, *Developing Time-Oriented Database Applications in SQL* (Morgan-Kaufmann 2000), the valid-time / transaction-time distinction that SQL:2011 adopted | **CITED, NOT QUOTED.** The published PDF at cs.arizona.edu uses a custom font encoding from which this session could not extract body text; no verbatim sentence is claimed. The distinction is carried above by the OpenTelemetry row, which is quotable and normative. |

**Grading discipline applied:** the decision below rests on the two A rows and
the vendor primary; the Daniel-Sornette row sizes the consequence and shapes nothing; the B
row is illustrative only. No C source is used.

### The contrary source is RIGHT, and it changes the design

Nowcasting is not a nuisance objection. It is the strongest argument available
that "drop the open bar" is the wrong default, and it is correct **for the live
path**: at 14:00 the partial day's price is the best information in existence
about today, and a live decision that refuses it is refusing the present. The
estate's own ruled posture is correct **for the fitting and judging path**: a
backtest that scores a signal against a "close" that had not happened is
Daniel–Sornette's breach, which inflates the very statistic §43 G6-2 defines
edge by.

**Both are true because they are different questions**, and the design that
serves both is the one both literatures already converge on: nowcasting does
not truncate the ragged edge, it MODELS it with the partiality explicit;
OpenTelemetry does not drop an unknown origin time, it records the observer's
clock in a field that announces which clock it is. Neither drops data and
neither hides the difference. **Declare, expose, and let the consumer's own
rule decide** — which is also, exactly, what R-TB-4's `TailExclusion` already
does by returning the exclusion alongside the data rather than quietly
returning less of it.

---

## 3. THE DESIGN — one owner, four bases, no inference presented as measurement

`adaptive_apex/data_vendors/bar_completeness.py`. Given a vendor's bars and the
moment they were observed, it answers **how many bars from the start are
complete, and on what basis** — and never mutates the series.

| basis | when it applies | the test |
|---|---|---|
| `VENDOR_CLOSE_TIME` | the vendor states the bar's close (Binance index 6) | trusted iff `close_time <= observed_at`. No inference at all. |
| `SESSION_CALENDAR` | a calendar is registered for the venue | trusted iff the venue's session close on that bar's date `<= observed_at`, built in the venue's own zone so DST moves it |
| `UTC_GRID` | an always-open venue (crypto) | the daily bar closes at the next UTC midnight; an intraday bar one interval after its open stamp |
| `UNDETERMINED` | none of the three can speak | **the final bar is not trusted** — the conservative reading, quoted in 1b, applied rather than re-decided |

Two fields travel with every series, which is the OpenTelemetry pattern and
Snodgrass's distinction applied to a bar: **`origin_close`** (when the bar
became complete, by the source's own clock) and **`observed_at`** (when we
looked). Everything that exists today is the second one wearing the first one's
name.

The four write sites in `market_data.py` emit a sidecar carrying the ten fields
`series/provenance.py` `_REQUIRED` demands, so `load_provenance`,
`trusted_prefix` and `load_trusted_bars` work on a cache file for the first
time. A LEGACY sidecar — all 3,087 of them — reads **UNDECLARED**, never
trusted-all: `trusted_bars=None` is the same posture `freshness.py` takes with
`missing_bars=None`, *"Never zero: a series whose freshness could not be
computed has not been shown fresh."*

**WHAT THIS BUILD DOES NOT DO, AND WHY.** It does not switch any consumer to
the trusted prefix. Dropping the open bar from the judge's input moves every
verdict computed on 234 daily and 456 intraday series, and a build authorised
to close a declaration gap may not re-judge history (R3's last clause; L03's
precedent, addendum 584). The size of that change is measured and surfaced on
the register row as Hussain's.

### Checked before adopting

* **Reused holdout** — none: nothing here partitions or re-partitions. The
  boundary owner L03 built is untouched.
* **Hindsight labels** — the opposite; the build's whole content is refusing a
  label the present cannot yet carry.
* **Small N per cell** — not applicable to a declaration; the simulation below
  states its own world count and seeds.
* **Uncounted trials** — none. No gate, threshold or verdict is added or moved.
* **Cost differences** — none. No path through the cost registry changes.
* **A settled ruling re-opened** — NO, and this was the first thing checked:
  R-TB-3 and R-TB-4 are implemented, not amended. The only thing that changes
  is that they become applicable to the cache, which is what they already say
  they govern.
* **An existing module duplicated** — the risk here was real and was checked
  module by module. `series/provenance.py` owns the schema and the reader;
  `series/alignment.py` owns the visibility rule at decision time;
  `data_vendors/freshness.py` owns "is the newest bar OLDER than it should
  be?", which is the opposite question and stays. The new module owns only
  **"had the newest bar closed when we fetched it?"**, which no module answers
  today, and it CALLS the session calendar and the provenance schema rather
  than restating either.

---

## 4. LEG 3 — THE SIMULATION, AND WHAT IT BROKE

`scripts/mc_barclose.py`, seeded, worlds stated in the artifact
`artifacts/mc_barclose.json`. Seven invariants, each written down and then
attacked on a KNOWN-GOOD world before being trusted — the discipline this
estate paid for twice, when L02's I2 and L03's first span check were themselves
false and would have hidden defects rather than found them.

The policy arm compares, on randomly generated minute-level worlds aggregated
to bars: **(a) today** — the open bar used as a close; **(b) drop** — the open
bar refused everywhere; **(c) declare** — the open bar refused for fitting and
available, marked, to a live decision. The measured quantity is the inflation
of realised Sharpe on a strategy with NO planted edge, which is Daniel–
Sornette's direction of error on the statistic §43 G6-2 defines edge by.

**The scenario the research covers and this design does not**, named rather
than discovered later: nowcasting does not merely expose the ragged edge, it
MODELS it — the partial observation is filtered into an estimate of the
complete one. This build exposes and declares; it does not estimate. Where a
live consumer wants the present, it receives a marked partial bar and must form
its own view. That is a smaller claim than the literature supports and is left
open deliberately rather than built on one session's reading.

---

**Agreement:** all three legs agree on the mechanism — the partiality must be
DECLARED and VISIBLE, never silently used and never silently dropped — and they
disagree only on the default, which is the disagreement the design resolves by
making the default a property of the consumer's question rather than of the
data layer. Leg 1 (R-TB-3, R-TB-4 and the conservative reading, plus 0 of 3,087
sidecars able to carry them) and leg 2's OpenTelemetry row agree exactly; leg
2's nowcasting row disagrees with a blanket drop and is accommodated, not
overruled; leg 3 tests whether the resolved design is in fact free of the
inflation that arm (a) carries. Where leg 1's code and leg 1's own docstrings
disagree — `alignment.py` saying Apex has no session calendar when
`runtime/session_calendar.py` registers three venues — the cause is a
dependency that landed after the rule was written, and the reconciled reading
is that the conservative default stands while a registered calendar is allowed
to improve on it.

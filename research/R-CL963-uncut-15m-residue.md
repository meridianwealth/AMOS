# R-CL963 — the EODHD 15m caches cut before the clock cut, and why CL-518's residue never cleared

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-963, logged
by the assistant from live-review's batch 5. No ruling is needed (the row says so).

## 1. Route (R4)

**The claim** (CL-963): *"15m files fetched AFTER the fix are still positional, so 83.9% of
eodhd equity and 89.7% of FX 15m stamps sit off the 15-minute grid."* FILE
`adaptive_apex/data_vendors/market_data.py`, `_eodhd_intraday`, QUOTE: `if interval in
_EODHD_RESAMPLE: ... series = _CB.cut_for(symbol, series, span_minutes=15, step_minutes=5)`,
and the sidecar it then writes: `**({"cut": "clock-v1"} if interval in _EODHD_RESAMPLE else {})`.

1. **Our own data** answered it (section 4): the cut runs on every fetch since it shipped, and
   the files that are still positional were all written on ONE day by a loop running an older
   release.
2. **The docstring** of `series/clock_bars.py`: *"`series` is (stamp, close) in time order,
   each stamp the finer bar's start"*, and `trusted_series` records that a cut slot keeps *"a
   slot's LAST finer bar carrying that bar's own stamp"*. So a correctly cut 15m bar is stamped
   ten minutes into its slot, BY DESIGN, and is "off the 15-minute grid" in the row's count.

**Clause (a), the contradiction is the finding.** The row reads two things as one: files that
are positional and files that are cut correctly but stamped with their last 5-minute bar's
start. Its 83.9% counts both. The defect it names is real, but it is the residue, not the cut.

## 2. Differential

- **(G1) The cut does not run on refetch.** Refuted by measurement: all 390 files fetched from
  2026-11-16 carry the cut mark.
- **(G2) The cut runs but is wrong.** Refuted: 96.5% of cut stamps sit on the one phase the cut
  produces; the other 3.4% are slots a gap or an early close cut short, which keep their own
  last bar's stamp as designed.
- **(G3) Files written by a release WITHOUT the cut are never re-cut unless something happens
  to refetch them.** Confirmed: 287 uncut files, every one fetched 2026-11-10, six days after the
  cut was committed (8f1a9e87, 2026-11-04) and before the release carrying it reached the loop.
  Only 12 of the 287 instruments have been visited at 15m since, all on 2026-11-11.

## 3. Gap

**Missing:** any reader-side check that a 15m cache was cut by the clock. CL-518's residue
clause (*"a 15m file cut before this stays positional until it is next fetched"*) assumed every
file would be fetched again; 275 of the 287 have not been, and a reader that does not refresh
(the library, a research script, the tester) is served the positional bars as if cut.

**Built:** `market_data._precut_15m`. An EODHD intraday cache of a clock-cut interval whose
sidecar carries no cut mark is read as a cache MISS, the same as a missing file, so it is
re-fetched and cut by the clock. A file with no sidecar is left to the pair reader's own rule.

**What it does that the row's check does not require:** it closes the residue for EVERY reader
on its next read, not only for the loop on its next visit; and it reads the mark the writer
already writes, so it needs no new field and no list of bad files.

## 4. Measured on our stores

Measured 2026-11-20, read only, on the live tree, by `research/measure_cl963_15m_cut.py`
(record: the CL-963 run file under the artifacts folder).

| | Files | Fetched on | Stamp phase (minute mod 15) |
|---|---|---|---|
| carrying the cut mark | 390 | 2026-11-16 (155), 2026-11-18 (87), 2026-11-20 (148) | 10: 96.5%, 5: 1.9%, 0: 1.5% |
| no cut mark | 287 | 2026-11-10 (all) | 0: 33.8%, 5: 32.7%, 10: 33.4% |

Uncut instruments visited at 15m by the creation loop since 2026-11-10: 12 of 287.

## 5. Classification

Not money, a venue order, the universe or compliance; not an amendment; not an append-only
rewrite; not an external send beyond the vendor fetch the cache already makes; no new number.
Engineering, under CL-518's own ruling of the cut (R-CL518-1 and R-CL518-2), which this build
does not change.

## 6. Pre-mortem

Assume it failed in a month. (1) *A test fixture's 15m file lost its cut mark and now asks the
network:* the guard reads only an eodhd-intraday sidecar with no mark; fixtures were searched
and none writes one. (2) *The 287 refetches spent the vendor's quota:* 287 files, about four
requests each, once, against 100,000 a day. (3) *A refetch failed and the reader got nothing:*
the miss path is the existing fetch path, which raises `IntradayUnavailable` as before, never a
partial series. (4) *A file cut by a future second version reads as uncut:* the guard reads
presence of the mark, not its value; a version change of the cut is its own row.

## 7. Research, graded

| Grade | # | Source (and, for a B, what its publisher sells) | What it says | Bears on |
|---|---|---|---|---|
| B | 1 | EODHD, Intraday Historical Data API page, eodhd.com/financial-apis/intraday-historical-data-api. EODHD sells the data | *"Bar start time as a Unix timestamp (UTC)"* | the stamp is the bar's START, so a cut slot's last 5m bar is stamped ten minutes into its 15m slot, which is the measured :10 phase |
| B | 2 | pandas user guide, Resampling, pandas.pydata.org/docs/user_guide/timeseries.html (documentation of a free library; it sells nothing, graded as a primary documentation statement) | *"The bins of the grouping are adjusted based on the beginning of the day of the time series starting point... To change this behavior you can specify a fixed Timestamp with the argument `origin`."* | clock bins need an explicit anchor; the cut anchors at the session open, as CL-518 built |
| C | 3 | **Contrary.** Fayyaz et al., arXiv 2608.26158, unrefereed (HTML, first 100k of 191k characters) | *"the clock advances at a constant rate while market activity does not"* | clock bars as such have a statistical cost; not a case for positional bars, and not this row's question |

The pandas row's grade letter is the scale's nearest; its seller field says it sells nothing.
Not used: López de Prado's book (not opened).

## 8. Reconciliation, simulation and break test

**Code** cuts by the clock on every fetch since 2026-11-04. **Vault** says CL-518 is FIXED with a
residue that clears on refetch. **Research** says the stamp is the bar's start. They disagree in
one place: the vault assumed the residue clears by itself, and the stores show it does not for a
file nothing refetches. That is an unbuilt intent. No figure, threshold or policy moves, so no
Monte Carlo is owed; the plant and twin are `tests/test_cl963_precut_15m.py` (the plant fails on
HEAD). Break test: no holdout, label, count or cost is touched; no settled ruling is re-opened
(CL-518's cut is unchanged); `tools/capability_inventory.py --check` on the cut finds
`series/clock_bars.py` alone, which this calls through the existing fetch path.

**Simulation leg (planted run):** tests/test_cl963_precut_15m.py

**Agreement:** code, vault and research agree that a 15m bar must be cut by the clock and that a
correctly cut bar carries its last 5-minute bar's start. They DISAGREE on whether the residue
clears itself; the stores say it does not, and the build makes a reader clear it.

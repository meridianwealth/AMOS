# R-CL1393 — the intraday cache publishes and serves rows that repeat one bar stamp

Session A9, worktree wt-A9, cluster F319-REPEATED-BAR-STAMPS, row CL-1393 (batch
B-2026-12-11c; handed by amos-assistant 2026-12-11). Found by A8 building CL-1267 (F43).
Written 2026-12-11. Engineering; no ruling is self-resolved here (the rule for a
conflicting repeat is the one Hussain's terms already set for the vendor's minutes,
ledger addendum 797, section 9).

## 1. Route (R4)

**The claim, with its file and quote:** `adaptive_apex/data_vendors/market_data.py`
`_eodhd_intraday`, at base 3ef37e56: every vendor row is appended as served
(`series.append((stamp, float(close)))`) and published with
`_publish(path, "date,value\n" + "\n".join(f"{d},{v}" for d, v in series), ...)`;
nothing between the fetch and the publish looks at repeated stamps.

- Step 1 (our own data): `research/R-CL1393-gate/measure_repeat_sites.py` over the live
  `data/cache`, 2026-12-11 (`measure_repeat_sites_run.log`): **66 files, 483 repeats, all
  `eodhd-intraday`** (1h: 324 identical + 9 differing; 15m: 146 + 4). **None sits on a
  request-window boundary** of the writer's loop (1h asks one 7,200-day window; 15m asks
  600-day windows of 5m), and the files were refetched 2026-12-07..11 and still carry them:
  the vendor serves them **inside one response**. No Binance file carries one.
- Step 2 (the failing thing's own docstring): `_eodhd_intraday` *"Raises
  IntradayUnavailable (never returns a partial series silently)"*; it promises nothing
  about repeated rows.
- Step 3 (provenance and its scope): R-TB-4's declaration is computed over the rows as
  served, so `trusted_bars` counts the repeats.
- Step 4 (who consumes the value): the sweep (`scripts/loop_background.py`, the
  `tsx.trusted_reading(series, ...)` call) fits the series `get_bars` returns; the 4h/8h
  clock cut reads the cached 1h rows. The reader-side owner of the shape,
  `series/provenance.py` `verify_spacing`, refuses it: *"Spacing cannot be measured on a
  series that is unordered or has duplicates."* It is wired only into
  `series/cache_provenance.py`, over DAILY candidates.
- **Answered at step 4**, clause (a): two owners disagree about one shape (the writer
  publishes it, the reader's spacing owner refuses it). That is the finding.

## 2. Differential

- **(a) The writer publishes vendor repeats unexamined (the claim).** Plant: a canned
  response with one identical repeat; HEAD publishes 4 rows for 3 bars
  (`tests/test_cl1393_repeated_stamps.py`, RED on the unwired writer).
- **(b) Our own paging makes the repeats (the vendor's `to` is inclusive, as
  `eodhd_minutes` notes).** Ruled out by step 1: 0 of 483 at a window boundary, and the
  1h fetch is a single window.
- **(c) The repeats are misstamped NEIGHBOURS (one row is really the bar before or after).**
  Ruled out for the 13 that matter: `measure_repeat_neighbours.py`
  (`measure_repeat_neighbours_run.log`) finds every differing pair with BOTH neighbouring
  slots present at the file's modal step. They are true double prints of one slot.
- **(d) The reader should refuse or collapse instead.** Against it, measured in the code:
  `trusted_reading` keeps `series[:trusted_bars]` where `trusted_bars` counts the FILE's
  rows from the start. A reader that collapses rows hands it a shorter series than the
  count was declared over, so the open tail bar the count withholds would be kept. A
  reader that refuses (`verify_spacing` on the sweep's path) stops 66 series for an effect
  measured at 0.0098% of their returns (section 8).

(a) holds; (b) and (c) are separated by the store, (d) by the reader's own count.

## 3. Gap (R3)

**What is missing:** no owner on the intraday write path recognises two rows at one
stamp. **What the system does today without it:** the file carries both; every reader
takes both; a fit counts one interval twice (a zero return at each identical repeat) or
reads a jump that never traded (at each differing one); a 5m repeat at a 15m slot's end
closes the slot twice; and the 13 vendor disagreements are recorded nowhere. CL-1267
names the count in `completeness_reason` and nothing else reads it.

**The build:** `adaptive_apex/series/repeated_stamps.py` (`collapse`, `Collapsed`,
`sidecar_fields`), called in `_eodhd_intraday` on the NATIVE rows before the clock cut and
before the completeness declaration. An identical run is kept once; a run whose values
differ keeps no row; both are counted, each conflict listed with its values
(`LISTED_CONFLICTS = 20`, chosen a priori, section 4), on a new sidecar field
`repeated_stamps` with the rule's name.

**What the mechanism does that the check does not require:** it records the vendor's
disagreements with their values beside the file (a check would only need the rows gone);
it sits before the 15m cut and the 4h/8h cut, so no derived bar inherits a repeat; it
writes its rule name on every file it ran on, so a file published before it is
distinguishable; and the declaration is computed over the collapsed rows, so the trusted
count and the file cannot disagree.

**Scope, stated:** the Binance writer is not touched. It pages by `startTime =
last open + 1` and so cannot repeat a stamp across pages, and the store holds 0 repeats in
any Binance file. Existing files are cured at their next refetch (all 66 were refetched in
the five days to 2026-12-11); no live store is rewritten by this build.

## 4. Classification

Data path, engineering. Not money, a venue order, the universe or compliance; not a §51
or §46.3 amendment; no append-only file is rewritten; no external send. **New numbers:**
`LISTED_CONFLICTS = 20` bounds how many conflicts a sidecar LISTS (all are counted); it is
in no decision path. Chosen a priori: the live maximum is 1 per file
(`measure_repeat_sites_run.log`), and 20 keeps a sidecar bounded against a pathological
response. No threshold moves.

## 5. Pre-mortem

Assume this failed in a month. Why?
- **A file published before the rule is still read with repeats.** Mitigated by the
  refetch cadence (all 66 refetched within five days) and visible: the sidecar lacks
  `repeated_stamps.rule`. Not mitigated for a file nobody refetches; the CL-1267 reason
  still names its repeats.
- **Dropping a conflicting slot removes a real bar a rule keyed on.** One bar in
  ~38,000 (1h) or ~146,000 (15m); a hole is a whole-multiple step every reader already
  handles. Picking one value would be a silent guess, which is what addendum 797 refused.
- **A vendor change serves repeats NON-adjacently.** Then `collapse` leaves them and
  `bar_completeness` declares the file untrusted (CL-1267's backward-step rule). Pinned
  by the unit test's non-adjacent case.
- **A 15m repeat survives because it was made by the cut, not the vendor.** The plant
  feeds a 5m repeat at a slot end and asserts one 15m bar.

## 6. Research (graded, A/B/C/E per addendum 411)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Bleiholder & Naumann, "Data Fusion", *ACM Computing Surveys* 41(1), 2008 (peer-reviewed survey) | Exact duplicates are removed without loss; CONFLICTING duplicates are a data conflict, and the strategies are ignorance, avoidance or resolution. Resolution needs a stated basis (source trust, recency, a function). | An identical repeat is collapsed. A conflicting one has no basis to resolve on (one vendor, one response, no recency between the rows), so avoidance: keep neither and record it. |
| A | Dasu & Johnson, *Exploratory Data Mining and Data Cleaning*, Wiley 2003 (text) | Clean at entry and report the violation; a silent repair picks one of several truths. | Clean at the write, record on the sidecar. |
| B | pandas documentation, `DataFrame.drop_duplicates` (`keep='first'` default) and kdb+ keyed-table upsert (last write wins) (the pandas project sells nothing; KX sells kdb+) | **Argues the other way:** practitioner tooling resolves a duplicate key by keeping one row (first or last) by default. | Rejected for the CONFLICTING case: a default is a convention, not evidence about which price traded; this estate's own fx_candle plants "keep the last" as the defect. Adopted for the identical case, where every choice is the same row. |
| D | This estate: `series/fx_candle.py` `_minute_rows` (conflicting minute → `R_SPLICE`, the day is a HOLE; `SPLICE_PLANT` keeps the last as the planted defect), built on Hussain's terms, ledger addendum 797 | The estate's ruled rule for the same vendor's repeated minutes. | Governs the conflicting case; the build applies the same rule one level up. |
| D | Section 8's store measurements | 483 repeats, all vendor-side, all adjacent, 13 true conflicts, effect 0.0098% of returns. | Scales the build: cheap, at the writer, no refusal. |

No C source is used. The A and B rows are cited from the sources as known to this
session, not re-fetched this session; no figure rests on them. The decision rests on the
D rows.

## 7. Reconciliation

- **Code** (what runs): the writer publishes repeats; the reader-side spacing owner refuses
  them but is not on the intraday path; fx_candle collapses identical and refuses
  conflicting minutes.
- **Vault and ledger** (what was ruled): R-TB-4, *"Completeness is declared, not
  inferred"*; addendum 797's terms for the fx candle.
- **Research:** collapse exact duplicates, never silently resolve a conflict.

The code's owners disagree. **Why:** an unbuilt intent. fx_candle's rule was built for the
1-minute fetch only; the intraday cache writer predates it and was never given it. The
build aligns the writer with fx_candle, the reader's spacing owner and the research.

## 8. Measured on this tree (derived from data)

**Store, before (live `data/cache`, read-only, 2026-12-11):**
`research/R-CL1393-gate/measure_repeat_sites.py` → `measure_repeat_sites_run.log`
(66 files, 483 repeats, all EODHD, none on a window boundary);
`measure_repeat_neighbours.py` → `measure_repeat_neighbours_run.log` (all 13 conflicts
have both neighbours); `measure_return_effect.py` → `measure_return_effect_run.log`
(**496 of 5,088,422 returns removed by the rule, 0.0098%**; largest change in a series'
return std 0.0385%, NVZMY_US_1h; median 0.0013%; three identity series EUREUR, GBPGBP,
USDUSD are flat and excluded from the ratio).

**Plants:** `tests/test_cl1393_repeated_stamps.py` on the unwired writer at base 3ef37e56:
**4 failed, 2 passed** (the four plants RED: identical repeat, conflicting repeat, 5m repeat
at a slot end, trusted count over collapsed rows; the twin and the unit test GREEN). On the
build: 6 passed; with `test_cl963_precut_15m.py`, `test_market_data_eodhd_intraday.py`,
`test_cl518_clock_bars.py`, `test_cl1267_prefix_chronology.py`,
`test_vendor_refusal_record.py`, `test_fetch_memory.py`: **68 passed**.

**Store, after (the rule replayed over the cached rows):**
`replay_rule_on_store.py` → `replay_rule_on_store_run.log`: **1,895 files read, 66
changed, 470 identical rows dropped, 13 conflicting stamps dropped, 0 files whose stamps
fail to advance strictly after the rule** (the cached 15m rows are post-cut, so the 15m
part is a replay over the cut; the writer applies the rule to the native 5m rows, which
the plant covers).

**Simulation leg (planted run):** tests/test_cl1393_repeated_stamps.py

The leg is a planted run plus the store replay, not a Monte Carlo: no figure or threshold
moves, and the policy for a conflict is the one addendum 797 already set.

## 9. Break-test before adopting (addendum 411's seven)

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable;
  nothing is fitted or selected. The rule changes 0.0098% of the returns every later fit
  reads, so it moves no held-out boundary materially; a count-based boundary moves by at
  most the rows dropped before it (≤ 27 in a 40,000-row file).
- Cost differences: none.
- A settled ruling it re-opens: none. It applies addendum 797's conflicting-minute rule
  and R-TB-4's declaration, unchanged on a clean series (the twin).
- An existing module it duplicates: `fx_candle._minute_rows` holds the same rule over a
  dict of OHLC minutes inside the candle build; `bar_completeness._chronology` COUNTS
  repeats. Neither transforms a (stamp, close) series, so the rule is a 40-line module
  citing both. `verify_spacing` refuses; it does not repair.

**Agreement:** the code reading (writer publishes, reader's spacing owner refuses), the
store (483 vendor-side adjacent repeats, 13 true conflicts) and the research (collapse
exact duplicates, never silently resolve a conflict) agree, and agree with the estate's
own fx_candle rule. **Where they disagree:** the practitioner default (keep one row) and
this build part on the 13 conflicts; the estate's ruled precedent decides it.

### Break test F319-REPEATED-BAR-STAMPS#1
- attack the check's own claim :: `research/R-CL1393-gate/replay_rule_on_store_run.log` (the claim "no repeat survives the writer" attacked on every live 1h and 15m file: 0 left not strictly advancing) and `tests/test_cl1393_repeated_stamps.py::test_plant_the_declared_trusted_count_is_over_the_collapsed_rows`
- include files I did not write :: `research/R-CL1393-gate/replay_rule_on_store.py` over 1,895 vendor-written cache files (`replay_rule_on_store_run.log`)
- vary the world size :: `tests/test_cl1393_repeated_stamps.py::test_collapse_rule_units` (runs of 2 and 3, 30 conflicts past LISTED_CONFLICTS) and the store replay over files of about 38,000 (1h) and 146,000 (15m) rows
- try the obvious fix and show it is wrong :: `research/R-CL1393-gate/break_test.py` item (1), output `research/R-CL1393-gate/break_test_out.txt`: collapsing at the READ then slicing by the file's declared count keeps the open 13:00 bar; collapsing at the WRITE then declaring keeps 3 of 4, the open bar withheld
- run it where I did not write the tests :: `tests/test_cl963_precut_15m.py`, `tests/test_market_data_eodhd_intraday.py`, `tests/test_cl518_clock_bars.py`, `tests/test_cl1267_prefix_chronology.py` (68 passed with the plants), and the focused set over the changed paths (1,543 of 1,544 passed, 1 ENV git error; ledger addendum 1731)
- reproduce on the unchanged code first :: commit 16c10f1d (plants landed before the fix: 4 RED, twin GREEN)
- walk it on the AST, not on a string :: `research/R-CL1393-gate/break_test.py` item (2): of the five `_publish` callers in market_data.py only `_eodhd_intraday` calls `collapse`; `get_bars` and `_write_companion` (Binance) and `get_daily`/`get_daily_ohlcv` (daily) do not, the declared scope, with 0 repeats in their files on the store (`research/R-CL1267-gate/measure_run.log`)

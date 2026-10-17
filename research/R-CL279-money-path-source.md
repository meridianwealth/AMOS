# R-CL279 — the two money-path readers stand on the newest ADJUSTED source, as ruled, with the before/after on the record first

*Cluster F47-HELD-BOOK-SERIES-KEY, fault CL-279 (logged by prod-8a's F13 fold, addendum 748).
RULED by Hussain 2026-10-16, ledger addendum 751: *"switch to option a"*. Handed to session
prod-e0 (claim label `prod-b37c06fc`) by amos-assistant, 2026-10-17, under addendum 773.
Readers `adaptive_apex/research/held_book.py` `load_adjusted_series` and
`scripts/measure_strategy_metrics.py` `_series`; candidate set `adaptive_apex/series/cache_provenance.py`;
rule `adaptive_apex/series/adjusted_source.py` `resolve` (CL-259, unchanged); before/after
`scripts/measure_cl279_before_after.py`; gate `scripts/mc_cl279_money_path_source.py`; tests
`tests/test_cl279_money_path_source.py`.*

## §0 Pre-registration (written 2026-10-17, before the gate's first run)

**What is decided here, and what is not.** The RULE is not decided here: Hussain ruled option
(a), CL-259's `resolve`, in both readers. This build decides only HOW the readers carry it and
proves they do. The before/after is the ruling's own condition and is recorded before the switch
lands; it decides nothing and gates nothing (R-002's shape forbids a measurement that moves the
rule it measures).

**The gate's invariants**, on drawn worlds written by `scripts/mc_cl259_adjusted_source.py`'s own
generator (reused, not copied) plus three world kinds it lacks, each fixed now:

| id | invariant | why it is the ruling's words |
|---|---|---|
| J1 | each money-path reader's rows end where the newest ADJUSTED candidate ends | "the newest ADJUSTED cached file by its own sidecar" |
| J2 | a raw candidate is never read while an adjusted one exists | "never a raw file while an adjusted one exists" |
| J3 | on a tie, each reader returns exactly the OLD reader's rows — dates, values, order — including on tie worlds where the vendor re-adjusted earlier bars in the daily file | "tie → the `_ohlcv` file so a tie reads byte-identically" |
| J4 | the two readers return the SAME rows for the same stem, and both equal `resolve(...).rows` | one rule in both readers: "in BOTH money-path readers" |
| J5 | `cache_provenance.data_file_for` names the file the readers actually read | `PREFERRED_SUFFIXES` "retired to a candidate set": the provenance verdict must read the record of the file loaded, or it reads a sidecar of a file nobody used |
| J6 | a raw-only stem returns the old fallback's rows, unchanged | the resolver's RAW_ONLY branch: the old fallback, named |
| J7 | a stem with no candidate file: the held-book reader returns `[]` and the metrics reader raises `OSError` | both readers' old contracts on absence, which their callers rely on (`main`'s "no cache — skipped"; `held_book_members`' exclusion) |
| J8 | REAL leg, the live cache: for every registry instrument both readers equal `resolve`; the nine stems the resolver keeps on `_ohlcv` read byte-identically to the old reader | addendum 751: *"keeps the nine stems the resolver leaves on the `_ohlcv` file ... named in that record"* |

**Plants** — each is a reader a session might plausibly have built, run on the SAME worlds; each
must go RED, and on the invariant named:

| plant | the alternative reader | must fail |
|---|---|---|
| `--plant-raw-preferred` | the newest file of ANY kind (a raw `.US` daily wins over an adjusted `_ohlcv`) — the twin the assignment names | J2 |
| `--plant-tie-daily` | the resolver with the tie-break reversed (tie → `_daily`) | J3 |
| `--plant-legacy` | the old order kept in the readers (`_ohlcv` whenever it has rows) | J1 |
| `--plant-provenance-old-order` | the readers switched, `data_file_for` left on the old order | J5 |

**Pass rule, fixed now.** GREEN = 0 failures of J1–J8 on each of seeds 11, 7 and 20261017 (a
seed no earlier gate used), 400 worlds a seed, and every plant RED on its named invariant on seed
11. Two runs of the same seed byte-identical. A plant that goes RED only on an invariant OTHER
than its own is a finding about the gate, recorded, not a pass.

**What would refute the build.** Any J-fail on a real-cache stem (J8) — the drawn worlds can be
wrong about the cache; the cache cannot.

**The before/after, fixed now** (the ruling's condition). For every registry row: T2's ten metrics
through `measure_strategy_metrics.measure` under the old `_series` and under `resolve`, beside the
PUBLISHED store as it stands (cited by its evidence@ token, so the store's own drift since
2026-10-03 is separated from the switch). For g4's held book: membership, weights, exclusions,
each member's series and replayed returns, and the g4 statistic each member would get against the
rest (`judge.g4_correlation_to_book`, leave-one-out). And — because they read the same function —
T-R14's forward edge check and the creation loop's forward-regime weights (C4). The "before" is
HEAD's code, proven: the script refuses unless the live readers return exactly what its verbatim
copies return on every symbol it reads.

## §1 Gap (R3) — named before the build

CL-279 (verbatim): *"The two MONEY-PATH adjusted-series readers prefer each series' one-off
`_ohlcv` file whenever it exists, a file no loop refreshes, so g4's held book and T2's published
metrics replay AMD through 2026-09-01 and BTC through 2026-09-02 while their daily files are
current."*

**What the estate does in the gap's absence** (measured on HEAD f45fa1b, 2026-10-17): every
consumer of `held_book.load_adjusted_series` reads the frozen file on every stem that has one:
g4's held book in the creation loop, T-R14's forward edge check in the tester loop, the creation
loop's forward-regime weights (C4), `scripts/mc_live_edge_monitor.py`,
`scripts/measure_pit_replay.py` and `scripts/measure_pilot_trade_unit.py`. T2's metrics store does
the same. **Nine of the fifteen registry rows stand on a series that ends between 2026-09-01
and 2026-09-21**, while T0 and T1 trade the same instruments on files current to 2026-10-16.
`cache_provenance.data_file_for` copies the same order, so the provenance verdict reads the
sidecar of the file the reader chose. That is correct today, and wrong the moment only the
readers switch.

**What the build does that the check does not require.** The check is "the readers stand on the
newest adjusted file". The build also does three things:
1. It makes `data_file_for` delegate to the same rule, so the provenance verdict reads the record
   of the file actually loaded (J5) instead of a second copy of the order.
2. It puts the rule's own record into the held book's report per member, and into the metrics
   store as a top-level `series_sources` block: the chosen file, the superseded files, and each
   file's last bar and vintage. A published figure therefore names the file it stood on.
3. It keeps both readers' absence contracts exactly (J7), which their callers rely on.

## §2 Route (R4)

1. **Own data.** `data/cache/AMD_US_ohlcv.csv` ends 2026-09-01 (9,234 bars) and
   `AMD_US_daily.csv` ends 2026-10-16 (9,266). `CHFZAR_FOREX_ohlcv.csv` ends 2026-09-11, against
   the daily's 2026-10-16.
2. **The failing thing's docstring.**
   - `held_book.load_adjusted_series`: *"adjusted_close from `<sym>_ohlcv.csv` where it exists
     (R-A1: split-corrected), else the raw `<sym>_daily.csv` value."*
   - `measure_strategy_metrics._series`: *"the daily `value` column is RAW"*.
3. **Provenance and scope.** R-A1 (addendum 286) is an engineering item, and CL-259's measurement
   refuted its premise (0 of 80 `.US` dailies are raw). Its PURPOSE, a split-corrected series, is
   kept by the resolver's eligibility rule.
4. **Consumers.** Listed in §1. Every one moves with the reader, so every one is either in the
   before/after (§4) or named there as an on-demand script with no stored output.
5. **The store.** `data/tester/strategy_metrics.json`, measured 2026-10-03, cited as
   evidence@8a02460c6991 (snapshot at this addendum). Its bytes equal the 2026-10-12 snapshot's
   (sha1 f282404c).
6. **The ledger.** Addendum 748 (logged), 751 (RULED, option (a)), 773 (handed builds finish).
7. **External research.** §3, at one remove from CL-259's note, which read the sources.

## §3 Research, graded

The rule was researched and break-tested under CL-259, and this build carries it. The sources
below are therefore CL-259's, **quoted from `research/R-CL259-adjusted-source-freshness.md`
§Research and not re-read this session** (provenance stated, not hidden).

| Grade | Source | What it settles here |
|---|---|---|
| A | Croushore & Stark, *J. Econometrics* 105 (2001): results *"depend on the data vintage"* | A published figure must name the vintage it stood on: the `series_sources` block and the held book's per-member `source`. |
| A | Rossi, MPRA 38303 (2011). **Argues the other way** on remedy: an error-free sample *"is likely to be impossible unless one can avail of a second data source to cross-check"*. | The switch changes vintage, not source. The MXNZAR unit seam (§4) is exactly what one vendor's file can carry; it is logged (CL-308), not absorbed. |
| B | EODHD knowledge base: *"prices get adjusted back in time from the date when an affecting event occurred"* | The daily file is a MOVING vintage. So on a tie the old order is kept, which keeps a tie byte-identical (J3). |
| B | `data_vendors/pit_reconstructor.py` docstring. **Argues the other way** on method: vendor `adjusted_close` *"is computed retroactively"*. | Recorded as a limit. The money path keeps the vendor's adjustment; a point-in-time rebuild is not this ruling. |

## §4 Measurement — the before/after, recorded BEFORE the switch

**How it was taken.** `scripts/measure_cl279_before_after.py --on 2026-10-17 --evidence
evidence@8a02460c6991`, record `artifacts/cl279_money_path_source_2026-10-17/before_after.json`
(sha1 965d6182e3c7). A trial run to the scratchpad gave the identical digest. The script refused
to run unless the live readers returned exactly what its verbatim HEAD copies return on every
symbol read. They did.

**T2's metrics, every registry row.** Columns:
- net in %, as published;
- Δ cagr in percentage points;
- "published" is the store as it stands, measured 2026-10-03.

| strategy | series | before → after (last bar, bars) | published | before | after | Δ cagr | reliable |
|---|---|---|---|---|---|---|---|
| BH-ISUS-001 | SPY.US | 2026-10-16 (8487) → same | 3097.5 | 3070.9 | 3070.9 | 0.00 | yes |
| S-BG-0238 | AMD.US | 2026-09-01 (9234) → 2026-10-16 (9266) | 145132.8 | 145132.8 | 165334.77 | +0.36 | yes |
| S-BG-0239 | AMD.US | 2026-09-01 (9234) → 2026-10-16 (9266) | 48080.68 | 48080.68 | 55328.59 | +0.39 | yes |
| S-BG-10385 | 009150.KO | 2026-10-16 (7600) → same | 25052.42 | 21572.27 | 21572.27 | 0.00 | yes |
| S-BG-10696 | AIQUY.US | 2026-09-21 (6334) → 2026-10-16 (6353) | 1015.07 | 1015.07 | 1015.07 | −0.03 | yes |
| S-BG-10924 | ATEYY.US | 2026-09-21 (6292) → 2026-10-16 (6311) | 8708.99 | 8708.99 | 9420.26 | +0.31 | yes |
| S-BG-11265 | CHRW.US | 2026-09-21 (7277) → 2026-10-16 (7296) | 8339.12 | 8339.12 | 8611.77 | +0.08 | yes |
| S-BG-12567 | DPLM.LSE | 2026-10-16 (9429) → same | 15960.76 | 16198.31 | 16198.31 | 0.00 | no |
| S-BG-14325 | MCK.US | 2026-10-16 (9266) → same | 4606.25 | 4690.68 | 4690.68 | 0.00 | yes |
| S-BG-15164 | PSO.US | 2026-10-16 (7525) → same | 952.87 | 952.87 | 952.87 | 0.00 | yes |
| S-BG-7669 | CHFSGD.FOREX | 2026-09-11 (7324) → 2026-10-16 (7355) | 59.96 | 59.96 | 58.63 | −0.04 | yes |
| S-BG-7685 | CHFZAR.FOREX | 2026-09-11 (6306) → 2026-10-16 (6337) | 287.3 | 287.3 | 298.05 | +0.09 | yes |
| S-BG-7900 | MXNZAR.FOREX | 2026-09-11 (9561) → 2026-10-16 (9594) | 61913.43 | 61913.43 | −40.94 | −19.84 | no |
| S-BG-7903 | MXNZAR.FOREX | 2026-09-11 (9561) → 2026-10-16 (9594) | 67447814.91 | 67447814.91 | 64978952.98 | −0.31 | no |
| S-BG-8878 | ABBN.SW | 2026-10-16 (7841) → same | 3428.86 | 3160.86 | 3160.86 | 0.00 | yes |

- **Nine rows move, six do not.** The six have no `_ohlcv` file and already read the current
  daily. Their published-vs-before differences are the STORE's own drift since 2026-10-03, not
  the switch: BH-ISUS −26.6, 009150.KO −3,480, DPLM +238, MCK +84, ABBN −268. The "published"
  column exists to separate the two.
- **No reliability flag moves.** `net_reliable` is the same before and after on all fifteen, so
  the publishing gate (`reporting/metric_gate.py`) em-dashes exactly the same rows.
- **On the eight sound series that move, CAGR changes by −0.04 to +0.39 points**, from 31–35 bars
  of real history added.
- **S-BG-7900's −19.84 is not the switch's doing.** MXNZAR's daily file carries a 1000x vendor
  unit step on 2025-05-02 and its reverse on 2026-10-12 (0.8976 → 0.00090556). The frozen file
  held only the first step.
  - Both readings are vendor artefacts, and both are marked unreliable.
  - T2's dial already refuses the series.
  - The held book has no such guard. **Logged as CL-308** (F03), Hussain's to rule.

**g4's held book.**
- **Membership, weights and exclusions are identical:** 6 members, and 9 exclusions with the
  same reasons. The weights are running scores, which no series reader moves.
- **Replayed returns on the overlap, per member:**
  - four members agree exactly (difference 0);
  - S-BG-0239 differs on two bars, by up to 1.1e-5;
  - S-BG-7685 differs on one bar, by 0.00635: the frozen file's last bar, still forming when it
    was fetched (CL-62's shape).
- **The g4 statistic each member gets against the rest of the book moves by at most 0.0044**
  (leave-one-out; the largest is S-BG-7900, on the seam).

| member | returns added | g4 before | g4 after | Δ |
|---|---|---|---|---|
| BH-ISUS-001 | 0 | 0.232114 | 0.232636 | +0.000522 |
| S-BG-0238 | 32 | 0.325652 | 0.324612 | −0.001040 |
| S-BG-0239 | 32 | 0.290285 | 0.292054 | +0.001769 |
| S-BG-7685 | 31 | −0.032570 | −0.031306 | +0.001264 |
| S-BG-7900 | 33 | −0.030320 | −0.025969 | +0.004351 |
| S-BG-8878 | 0 | 0.040830 | 0.041803 | +0.000973 |

BH-ISUS-001 and S-BG-8878 add no bars and still move, because the leave-one-out statistic reads
the OTHER members, which did.

**T-R14** (tester loop, forward edge check).
- Nine rows read more fresh bars.
- **No state changes:** all nine read UNDECIDED before and after.
- Fresh blocks rise from 0 to 1 on S-BG-10696, S-BG-7685 and S-BG-7900, against a 10-block floor.

**C4** (creation loop, forward-regime weights).
- On the same nine rows, the note printed at `creation_feedback.py:197` **stops firing**: *"no
  paper date joins a label ... the adjusted-close cache the labels are fitted on lags the paper
  twin (a data-route gap, filed)"*.
- The paper dates now join labels, and every cell stays CANNOT-ESTIMATE, below the
  30-observation floor.

**On-demand scripts.** `mc_live_edge_monitor`, `measure_pit_replay` and `measure_pilot_trade_unit`
have no stored output this switch rewrites; they read the new file on their next run.

**The nine stems the resolver leaves on `_ohlcv`, named.** Cache census, 1,340 stems:
- 1,327 resolve to a newer adjusted `_daily`, 9 stay on `_ohlcv`, and 4 are raw-only;
- of the 136 stems with an `_ohlcv` file, 127 move.

| stem | through | why |
|---|---|---|
| BUD_US, DEO_US, HSBC_US, LVMUY_US | 2026-09-01 | no `_daily` file: the `_ohlcv` file is the only candidate |
| ISUS_LSE | 2026-10-16 | the `_daily` file is ineligible: sidecar field `close` on an equity |
| APT-USD_CC | 2025-06-24 | TIE: both files end the same day; byte-identical to the old order |
| POL-USD_CC | 2023-10-31 | TIE, as above |
| STX-USD_CC | 2025-04-23 | TIE, as above |
| TON-USD_CC | 2021-12-29 | TIE, as above |

## §5 Simulation — the gate on HEAD (station 1)

**The run.** `scripts/mc_cl279_money_path_source.py --seed 11` on HEAD's readers, record
`artifacts/cl279_money_path_source_2026-10-17/gate_on_head_seed11.json`.

**The result: RED.**
- J1, J4 and J5 each fail on 207 of 400 worlds.
- J8 fails 18 times on the live cache: both AMD rows, the fx crosses, and the `.US` names of §4.
- J2, J3, J6 and J7 hold on HEAD, as they should: the old order never read a raw file over an
  adjusted one, and a tie was the old order.

**The defect, reproduced.**

**One of the gate's own checks was false, and running it found the fault.** J2 first read "the
reader's rows equal the raw daily file's". It fired on 4 correct reads on HEAD (seed 11, worlds
102, 142, 195 and 218): tie worlds with no split, where raw and adjusted values coincide. It was
rewritten before any GREEN run: J2 now compares the rows to the rows of the file the RULE
requires. The invariant's words are unchanged.

**Agreement:**
- **Where the legs agree.** The measurement (§4), the simulation (§5) and the graded sources (§3)
  agree that the frozen file must stop winning on the money path and that a published figure
  must name the file it stood on.
- **Where they disagree.** They disagree on one point, and it is recorded rather than resolved:
  - the measurement found a series (MXNZAR) where the newest adjusted file is NOT the better one,
    because the vendor rescaled it;
  - that is Rossi's warning, for which this build has no second source;
  - it is logged as CL-308, and the ruling stands as given.


## §6 The build, and what it measured after the switch (2026-10-17)

**Built.**
- **`adaptive_apex/research/held_book.py`.**
  - `load_adjusted_source` returns `resolve`'s record, and `load_adjusted_series` is its rows.
  - `ResearchSeries` carries `source`, and the held book's report names each member's file.
- **`scripts/measure_strategy_metrics.py`.**
  - `_source` / `_series` read through `research_symbol` and `resolve`.
  - The absence contract is kept: `FileNotFoundError` is raised when no candidate exists.
  - The store gains a top-level `series_sources` block, outside `metrics`, so no metric reader sees a new key.
- **`adaptive_apex/series/cache_provenance.py`.**
  - `CANDIDATE_SUFFIXES` is the candidate set; `PREFERRED_SUFFIXES` is the retired name, defined and equal.
  - `data_file_for` asks `resolve`, and names the first existing candidate where every candidate is unreadable, so a MALFORMED record is still read.
- **`adaptive_apex/series/adjusted_source.py`.** It imports the candidate set and carries a dated note. No rule changed.
- **CL-186, L33's reopened (b).**
  - `t0_parity.series_spec` (a copy of the declaration) is the accessor for the two daily runners' field override.
  - `research_symbol` is the accessor in `watcher.py` and `mc_live_edge_monitor.py`.
  - `measure_strategy_metrics`' membership test is gone; both of its branches read "equity".
  - The hand-reader ratchet's set is now empty.

**Gate after the switch: GREEN.**
- J1–J8 fail 0 times on each of seeds 11, 7 and 20261017 (400 worlds each); J8 PASSES on the live cache.
- Record `artifacts/cl279_money_path_source_2026-10-17/gate_after_switch.json`, sha1 663cf58f. A second process run was byte-identical.
- **All four plants go RED on their own invariant** (seed 11):

| plant | own invariant | fails |
|---|---|---|
| raw-preferred | J2 | 52 |
| tie-daily | J3 | 38 |
| legacy | J1 | 207 |
| provenance-old-order | J5 | 207 |

  Records: `gate_plant_*_seed11.json`.
- **A finding about the gate, recorded:** the raw-preferred and tie-daily plants also fail J7 on the 10 absent worlds, because their readers return `[]` where `_series` raises. That is the plant, not the shipped reader.

**Tests.**
- `tests/test_cl279_money_path_source.py` has 11 tests.
  - On a worktree of the pre-switch commit with the live cache, 4 go RED: the shipped invariants, the live cache, the report's per-member source, and the store writer.
  - The 7 contract and plant pins pass on both trees, as designed.
- **One of this file's own tests passed VACUOUSLY on a tree with no cache.** The report test looped over an empty book. It now asserts the book is non-empty. That was found by running it, not by reading it.
- `tests/test_cache_provenance.py`: the two pins of the retired order are replaced by their retirement tests, by function identity; the file still collects 20.

**The published store, re-measured after the switch.**
- Run: `scripts/measure_strategy_metrics.py --measured-on 2026-10-17`; snapshot evidence@7f6b45f3984b.
- Every row's net, cagr, maxdd, trades and win equals the record's "after" column to two decimals: **0 mismatches against the prediction committed in 6fd7154**.
- `series_sources` names 15 files, all `_daily`.

**LEFTOVERS:**
- CL-308 — MXNZAR.FOREX's daily file carries a 1000x vendor unit step on 2025-05-02 and its reverse on 2026-10-12, and g4's held book weights S-BG-7900 on it with no data guard (logged through the door into F03, needs a ruling)
- LIMIT — MXNZAR's reliability flag stays False in the published store, as before: the flag is the publishing gate's and is unchanged; the seam is CL-308's
- LIMIT — vendor adjustment stays retroactive (the point-in-time objection, §3): not this ruling, and recorded as CL-259's limit
- LIMIT — the CL-279 ruling cell has two forms (vault HEAD's "RULED 2026-10-16 ... was: **YES**", and an uncommitted working-copy rewrite led by `**YES**`): R4 clause (a), two owners of one cell and neither mine; the dated note was appended to HEAD's form and the working copy left as it was

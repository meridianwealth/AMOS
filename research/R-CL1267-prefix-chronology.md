# R-CL1267 — R-TB-4's completeness rule trusts a prefix without checking its chronology

Session A8, worktree wt-A8, cluster F43-TRUSTED-PREFIX-UNENFORCED, row CL-1267
(batch B-2026-12-10, Hussain "yes"; judge cluster B3, `audit/handbacks/depth_judge/R10 judge scope 3 of 6.txt`,
"Fixed means (iii) an unordered or duplicate prefix is refused"). Written 2026-12-10.
Engineering; no ruling is self-resolved here.

## 1. Route (R4)

**The claim, with its file and quote:** `adaptive_apex/data_vendors/bar_completeness.py`
`completeness`, at HEAD 200345c1: `last_close, basis = close_of(n - 1)` and then
`if last_close <= moment: return Completeness(n, n, basis, ...)`. The rule reads the
close of the bar at the LAST INDEX and, if it has closed, trusts all `n` bars.

- Step 1 (our own data): the store scan, section 8. The scan answers how often the
  shape occurs. It does not answer whether the rule is wrong on that shape.
- Step 2 (the failing thing's own docstring): `completeness` says *"How many bars
  from the start had closed at `observed_at`"*. "From the start" is a count over a
  prefix, and a prefix count is the newest-closed index only when the stamps
  advance. Nothing in the function establishes that they do. The walk-back loop
  (*"Walk back to the newest one that was not"*) assumes the same thing.
- Step 3 (provenance and its scope): R-TB-4, ratified 2026-08-14, *"Completeness is
  declared, not inferred"*. A declaration over an unordered series is an inference
  from the last row's position.
- Step 4 (who consumes the value): `market_data._completeness_sidecar` writes it into
  every cache sidecar, and `series/trusted_series.trusted_reading` slices the
  series the sweep fits with `pv.trusted_prefix`. The reader's own spacing check,
  `series/provenance.py` `verify_spacing`, already refuses this shape: *"Spacing
  cannot be measured on a series that is unordered or has duplicates."*
- **Answered at step 4.** The writer and the reader disagree about the same shape.
  The reader refuses it. The writer declares it wholly trusted. By clause (a), a
  contradiction between two owners IS the finding.

## 2. Differential

- **(a) The writer lacks a chronology check (the claim).** Plant: four daily bars
  with the open one (2026-10-05, closing at 2026-10-06T00:00Z) moved inside, read at
  2026-10-05T12:00Z. HEAD returns `trusted_bars == 4`, which trusts an open bar.
- **(b) The data never arrives unordered, so the gap is unreachable.** Evidence: the
  store scan (section 8). It is ruled out as a reason not to build: "latent today"
  is the dossier's own word, and the writer is the declaration's only owner.
  Clause (c) applies: a shape absent today says nothing about the next vendor change.
- **(c) The reader should sort instead.** Against it: `trusted_reading` takes the
  series `get_bars` returned on purpose (*"re-reading it here would make this a
  second loader that could disagree"*). A sort on either side would declare a count
  over a series other than the one the consumer fits.

(a) holds. (b) and (c) are separated from it by the plant and the reader's
docstring.

## 3. Gap (R3)

**What is missing:** the writer of R-TB-4's declaration never checks that the
series it declares over is in strictly advancing order. **What the system does
today without it:** an unordered or duplicated series is declared trusted through
its last row whenever that row has closed. An interior bar still open at the
observation is then consumed as trusted.

**The build, as landed (the first draft was changed by the store scan, section 8):**
`completeness` finds the first BACKWARD step, in the parsed stamps or, where
supplied, in the vendor's stated close times. On one, it declares **0 trusted
bars**, basis UNDETERMINED, with the index and both stamps in the reason. That is
R-TB-4's UNDETERMINED posture (*"declining to consume a bar whose completeness
cannot be established"*) applied to every bar, because none can be established
from the last index of an unordered series. The exclusion is VISIBLE.

The first draft RAISED `BarCompletenessMisuse` instead. The write site turns a
raise into an UNDECLARED sidecar, and `trusted_series` reads UNDECLARED as a
stated no-op that excludes nothing. So the draft would have left FP37's open
interior bar consumed. A plant pins the write site's declaration of 0.

A REPEATED stamp that never steps backward is NOT refused. The count by last
index stands, and the reason names the repeats. A bar's close rises with its
stamp, so a repeat cannot hide an open bar behind a closed one. The store scan
(section 8) found 66 live intraday series carrying 483 interior repeats. Refusing
them, by either a raise or a 0, would either loosen R-TB-4 on all 66 (UNDECLARED)
or stop all 66 cells over rows from 2021-2022. The judge's "Fixed means (iii)"
names duplicates. The row's own text does not (*"an unordered series whose last
row is an older closed bar"*). This half is raised as a question, not
self-resolved (section 4).

**What it does that the check does not require:** it checks the vendor's stated
close times as well as the stamps, because the strongest basis decides over the
stamps and could carry the same defect. It names the index and both stamps, so the
next occurrence on the store reads as a located vendor defect rather than an
anonymous UNDECLARED. It skips an unparsed stamp rather than refusing over it,
because `close_of` already reads that bar UNDETERMINED.

## 4. Classification

None of the delegation interval's stops apply. There is no money, venue order,
universe or compliance change, no §51 or §46.3 amendment, no append-only rewrite,
no external send, and no new number in a decision path. A refusal of a shape adds
no figure. Engineering, for the row as written.

**One question for Hussain (raised, not self-resolved; nothing is built on it):**
the judge's "Fixed means (iii)" says *"an unordered or duplicate prefix is
refused"*. The duplicate half is not built, for section 3's measured reason. The
options are:
(a) as built: name the repeats in the reason, keep the count, and log the 483
interior repeat rows (13 with differing values) as their own data fault for
their consumer (the sweep fits a zero-time return at each one);
(b) refuse with 0 trusted, which stops 66 intraday cells until the vendor
de-duplicates;
(c) raise, giving UNDECLARED, which loosens R-TB-4 on those 66.
Recommendation (a). Break-test: `test_a_repeated_stamp_keeps_the_count_and_is_named`
pins it, and the scan gives the count. `RULINGS: none` self-resolved, plus one
question routed to amos-assistant.

## 5. Pre-mortem

Assume that in a month this failed. Possible reasons:

- **A vendor starts serving out-of-order rows routinely**, and every such fetch
  declares 0 trusted. The cells stop, visibly, rather than consuming open bars.
  Guard: the reason names the index, and the nightly completeness line counts
  withheld bars, so the rise is visible.
- **A repeated FINAL stamp with a changed value** (the vendor re-serving the
  newest bar twice). The count by last index trusts both rows if closed. This is
  not an open-bar leak, and the repeat is named in the reason.
- **A stamp format the parser does not read hides a disorder.** Unparsed stamps are
  skipped. Guard: `_stamp_to_utc` reads every format the cache writes, and an
  unparsed final stamp already withholds the final bar.
- **A caller outside the write site does not catch the refusal.** The research
  scripts and `scripts/mc_barclose.py` call `completeness` directly. Measured: the
  gate reads GREEN with the change (section 8). The research scripts are not on a
  decision path.

## 6. Research (graded, A/B/C/E per addendum 411)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Hellerstein, "Quantitative Data Cleaning for Large Databases", UNECE white paper 2008, and Dasu & Johnson, *Exploratory Data Mining and Data Cleaning*, Wiley 2003 (peer-reviewed text) | A data-quality constraint is checked where the data enters, and a violation is reported rather than silently repaired, because a repair chooses one of several possible truths. | Refuse, do not sort. A duplicate stamp has two candidate values, and sorting picks one silently. |
| B | pandas documentation, `merge_asof` (the pandas project; sells nothing, but this is self-published practitioner documentation) | An as-of join requires its key to be sorted and raises on an unsorted key rather than sorting it. | A point-in-time operation over an unsorted key is refused by the most-used practitioner library, which is the same posture. |
| B | KX, kdb+ reference, the sorted attribute `s#` (KX sells kdb+) | **Argues the other way in part.** kdb+ tables are kept sorted on write so that readers may assume order. Applying `s#` to an unsorted list fails ('s-fail'). | The guarantee belongs at the writer, which is where this build puts it. The "sort on write" alternative is rejected for section 2(c)'s reason: our writer must declare over the bytes the reader will read. |
| D | This estate: `series/provenance.py` `verify_spacing` (the reader's refusal) and the store scan (section 8) | The reader already refuses the shape, so the writer is the only owner that accepted it. | This governs the build. |

No C source is used. The A and B rows are cited from the sources as known to this
session, not re-fetched this session; no figure rests on them.

## 7. Reconciliation

- **Code** (what runs): the writer trusts by last index, and the reader refuses
  unordered spacing.
- **Vault and ledger** (what was ruled): R-TB-4, *"Completeness is declared, not
  inferred."*
- **Research:** check at entry, report, never silently repair.

The code's two owners disagree. **Why:** an unbuilt intent. CL-62's writer was built
for the vendor's ordered output, and the ordering assumption was never written
down. The build aligns the writer with the reader and the ruling.

## 8. Measured on this tree (derived from data)

**Plants on HEAD 200345c1:** `tests/test_cl1267_prefix_chronology.py` gave 4 failed
and 1 passed. The unordered plant, the duplicate plant, the vendor-close plant and
the write-site plant are RED. The ordered twin is GREEN (3 trusted, 1 withheld).

**As landed:** the five nodes of `tests/test_cl1267_prefix_chronology.py`, run
against HEAD 200345c1's module (loaded from `git show`), give 4 FAIL (the
unordered plant, the vendor-close plant, the write-site plant, and the
repeated-stamp naming) and 1 PASS (the ordered twin). On the build they give 5
passed. With `test_bar_completeness.py`, `test_f43_krx_calendar.py`,
`test_f14_origin_time_and_calendars.py` and `test_f43_trusted_prefix.py`: 66
passed, 2 deselected by marker. (The first draft, which raised, read 71 passed on
the same set with its own five nodes.)

**Store scan (derived from data):** `research/R-CL1267-gate/measure_chronology.py`
over the live `data/cache` (`*.csv`), 2026-12-10. Output in
`research/R-CL1267-gate/measure_run.log`: **3,690 series, 0 with a backward step,
0 whose last row is not the newest, and 66 with a repeated stamp** (the `1h` and
`15m` files: 34 and 32). A second pass characterised the repeats: **483, all
interior, 470 identical repeats and 13 with differing values**. Examples:
`CADEUR_FOREX_1h.csv` 2021-06-14 00:00 twice at 0.6789, and `CANE_US_1h.csv`
2021-07-30 13:30 twice. So FP37 is latent today, as the dossier says, and the
repeats are a separate, live data defect.

**Simulation leg (planted run):** tests/test_cl1267_prefix_chronology.py

The leg is a planted run, not a Monte Carlo, because no figure, threshold or policy
moves. It is a refusal of one shape.

## 9. Break-test before adopting (addendum 411's seven)

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not
  applicable, because nothing is fitted or selected.
- Cost differences: none.
- A settled ruling it re-opens: none. It enforces R-TB-4's "declared, not
  inferred" and changes no declaration on an ordered series (the twin).
- An existing module it duplicates: `verify_spacing` refuses the same shape on the
  reader. The writer cannot call it, because it needs a provenance record the
  writer is in the middle of producing. The check is twelve lines and cites the
  reader's wording.

**Agreement:** the code reading (the writer trusts by last index, the reader
refuses), the plant (HEAD trusts an open interior bar) and the research (refuse at
entry, never repair silently) agree. The one disagreement is the store, where the
shape is rare or absent today, and clause (c) says an absence is not a bound.

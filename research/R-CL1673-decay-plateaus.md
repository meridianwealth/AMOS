# R-CL1673 — McLean-Pontiff's decay plateaus have no dated sample to stand on

F01-JUDGE-VALIDATION-SET / CL-1673, session A12, worktree wt-A12, 2026-12-24. Residual of CL-1294 (addendum
2006). Sources read for it: `research/cl1673/sample_periods_2026-12-24.md` (committed 09615b451).

## 1. Route (R4)

**The claim:** the plateaus cannot run on a judged row because no store records a paper's sample end. File and
quote: `adaptive_apex/research/validation_shadow.py` `plateau_reading`, *"no store carries a paper's SAMPLE END,
which the out-of-sample plateau needs"*.

1. Our own cached data: `uu_finder.PUBLISHED_EFFECTS` carries four citations with `published_on` and no sample
   period. The judged rows' `validation.plateaus` read `formed: False` (bg_failures.jsonl).
2. The failing thing's own docstring: `edge_decay.three_plateau` says *"without a publication boundary the two
   causes cannot be told apart"*, so the absence is honest. It names the missing input and does not explain it
   away (clause (c)).
3. Provenance and scope: the published dates were verified 2026-10-14 (`R-F08-cross-rule-and-published.md` s2).
   The sample periods were never read.
4. Consumers: `validation_shadow.block` -> `judge_survivor` -> the judged row, read by `judged_validation`.
   Nothing gates on it.

**The step that answered:** step 1. The claim survives. The input is missing; the call is not.

## 2. Check what exists (drill step 3)

* `tools/capability_inventory.py --check "sample end"` finds only `research/edge_decay.py`.
* `--check "decay root"` finds `edge_decay.py` and `validation_shadow.py`, and neither stores one.
* `git grep -i "dimension 4\|behavioural-crowdable"` outside `edge_decay.py` finds only the absence text in
  `validation_shadow.py:122`. No scorecard store of a decay root exists anywhere in adaptive_apex/, scripts/,
  tools/ or config/.
* The seam is `uu_finder.Citation`. The build adds the sample to it and adds no new store.

## 3. Differential (drill step 4)

* **(a) A missing input:** the paper's sample period was never recorded.
* **(b) A missing call:** the dates exist and nothing passes them on.
* **Evidence that separates them:** `Citation` has no sample field, and no file under data/ or research/
  carried a sample end before 09615b451. So it is (a).
* (b) is ALSO present in a smaller form. `block` received the development returns WITHOUT their dates, so even
  with a sample on record the plateaus could not have been split. Both are closed here.
* **The durability half of the row is a third, separate input:** the panel's decay root. It is not a date.
  It stays absent (s4).

## 4. Gap (R3)

* **What is missing:** the paper's own sample period, as read in full, and the strategy's dated development
  returns at the reading.
* **What the system does today without it:** every judged row records the plateaus as absent. The one decay
  figure it does record (`trend`) cannot tell fitting from competition, which is the error McLean & Pontiff's
  design exists to prevent.
* **What this build does that the check does not require:**
  * it bounds a paper's dates to the MARKET it sampled, so a crypto paper never dates an equity's plateau;
  * it counts the bars that fall before a paper's sample apart, rather than calling them in-sample;
  * it names, on every absent row, WHICH citation lacks a read sample. The reading list's arrival then
    changes the record without a code change.
* **Not closed here:** the durability check (`contradicts_durability_claim`). It needs the panel's decay root
  (scorecard dimension 4), and no store of it exists (s2). Assigning a root to a family is a panel judgement,
  not engineering. The row's text names both halves as "dates", which is half right. The durability absence is
  restated precisely on the row (s12).

## 5. Classification (drill step 6)

* No money, venue order, universe, compliance, §51/§46.3 amendment or external send. No append-only rewrite.
* **No new number in a decision path:** `gates` is False. The block is built after every door from values the
  verdict already holds. The sample dates are primary-source facts, not thresholds.
* **Not parked.**

## 6. Pre-mortem (drill step 7)

1. **A paper's dates are applied to a market it never sampled**, and an equity reads "competed away" on a
   crypto boundary. -> `_market` matches the sample's market. Twin: `NVDA.US` stays absent.
2. **Pre-sample bars are read as in-sample.** Crypto caches start in 2015 and Bianchi's sample in 2017-03.
   -> They are counted apart (`pre_sample_excluded`); plant count 273.
3. **The out-of-sample plateau is short.** Bianchi's runs 2022-03-02..2022-09-30, 213 daily bars. -> The
   counts are recorded beside the means. No N floor is invented: one would be a new number, and the reading
   gates nothing.
4. **The post-publication plateau excludes the holdout,** so it understates the recent period. -> This is
   stated on the row (`window`). The holdout is the judge's (CL-140).
5. **Someone fills a sample from an abstract** to make more rows form. -> The field's comment forbids it
   (addendum 1833). The twin pins the three unread papers at empty.
6. **The journal version's sample differs from the working paper read.** -> Recorded as NOT checked in the
   sources note. The working paper's s2.1 is quoted.

## 7. Research, graded (drill step 8)

A research leg read both papers in full on 2026-12-24.

| Grade | Source | Read from | What it settles here | Scope |
|---|---|---|---|---|
| A | McLean & Pontiff, *Does Academic Research Destroy Stock Return Predictability?*, J. Finance 71(1):5-32, 2016, doi:10.1111/jofi.12365 (sells nothing) | **full text**, published-version mirror https://www.gwern.net/doc/economics/2016-mclean.pdf | **The three periods**, p.6: *"(i) the original study's sample period, (ii) the period after the original sample but before publication, and (iii) the post-publication period."* p.12: *"The post-sample dummy is equal to one if month t is after the end of the original sample but still pre-publication."* **The publication date**, p.11: *"determined by the year and month on the cover of the journal"*. The SSRN-first variant gives *"the same results"* | 97 US cross-sectional predictors, monthly, to 2013. The paper does not say whether pre-sample months are dropped; its Table I mean in-sample length equals the average original span (323 months), which suggests they are |
| A | **the source that argues the other way:** Jacobs & Müller, *Anomalies across the globe: Once public, no longer existent?*, J. Financial Economics 135(1):213-230, 2020, doi:10.1016/j.jfineco.2019.06.004 | **full text** of the accepted manuscript (Oct 2018, "forthcoming"), https://www.wiwi.hu-berlin.de/en/Professorships/bwl/finance/seminars/papers-fin-acc-res-seminars/17s/jacobs.pdf; manuscript pages | p.1: *"the U.S. stock market is the only market with a statistically significant, economically meaningful, and robust post-publication decline"*. p.2: *"none of the 38 international markets in our sample yields a reliable post-publication decline"*. Their rule (pp.7-8) puts the publication MONTH in post-publication, and McLean & Pontiff are silent on it | 241 anomalies, 39 equity markets, monthly, 1980-2015; no crypto |
| A (primary, the input) | Bianchi, Babiak & Dickerson, J. Banking & Finance 142, 106547, 2022 | full text of Riksbank WP 413 (sources note) | the sample, s2.1: 2017-03-01 to 2022-03-01, crypto | crypto, daily; the journal version's sample was not checked |

**What it changed:**
* **The boundaries follow McLean & Pontiff exactly.** In-sample is the paper's own sample, and pre-sample bars
  are counted apart. Out-of-sample runs from the sample end to publication. Publication is the cover month.
* The estate's `published_on` is the cover month's LAST day (CL-249 ruling (5), unchanged), so the publication
  month falls in out-of-sample. Jacobs & Müller put it in post-publication. That is one month either way,
  stated, and it re-opens no ruling.
* **Jacobs & Müller shape two things:**
  * the market match. A boundary measured in one market predicts nothing in another, so a paper's dates are
    applied only to the market it sampled;
  * the reading's status. A `competed_away` figure on crypto is a measurement, NOT an expectation that it
    should be positive. That is one more reason it gates nothing.

## 8. Reconciliation (drill step 9)

* **Code:** records the plateaus as absent, with the seam named.
* **Vault/ledger:** CL-1294's row and addendum 2006 intended the plateaus on the judged row.
* **Research:** McLean & Pontiff's design needs the original sample's end and the publication date.
* **Where they disagree, and why:** an **unbuilt intent**. The input the design needs was never read, so the
  code was right to refuse.

## 9. Own measurement (drill step 10)

Derived from data, read-only, on `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl`, judged since
2026-11-01 (`research/cl1673/reach_2026-12-24.txt`):

* volume_spike: **1 crypto row** (DOGE-USD.CC) and **53 non-crypto rows**.
* lead_lag: 13 crypto rows.
* bg_passes: none of either.
* **Reach:** this build forms plateaus on 1 of 67 rows of the two families. The 53 equity volume_spike rows
  wait on Llorente et al.'s sample (US equities, NOT USED until the full text arrives). The 13 lead_lag rows
  wait on Lo & MacKinlay's and Hou's.
* That reach is the finding. The missing input is mostly still missing, and is now named per row.

## 10. Simulation (drill step 13)

**Simulation leg (planted run):** tests/test_cl1673_plateaus.py

* **Not run.** No figure, threshold or policy moves. The boundaries are primary-source dates, and the split is
  `three_plateau`'s own.
* The plants carry a planted world with known plateau means (0.004 / 0.002 / 0.001) and check that it is
  recovered exactly, with counts.

## 11. Break-test (drill step 14)

* **Reused holdout:** none. Development returns only.
* **Hindsight labels:** the boundaries are dates published before any judged row.
* **Small N per cell:** the OOS plateau is 213 bars at most. It is recorded, not graded.
* **Uncounted trials:** none.
* **Cost differences:** none. Net returns as the judge holds them.
* **A settled ruling it re-opens:** none. CL-249's published-effect rulings are unchanged:
  `published_on` is untouched, including Llorente's 2002-11-30 against Crossref's 2002-07 (sources note).
* **An existing module it duplicates:** none. It calls `edge_decay.three_plateau`.

**Agreement:** the code, the vault's intent and the research agree. The plateaus need the original sample and
the publication date, and they are formed only where both were read. They DISAGREE on two points:
* **The publication month:** McLean & Pontiff are silent, Jacobs & Müller put it after publication, and the
  estate puts it before (CL-249 (5)). This is stated, not changed.
* **Whether a decline after publication is expected at all outside US equities:** Jacobs & Müller say no. The
  reading records and never gates.

## 12. Build (drill step 17), 2026-12-24, session A12

* `uu_finder.Citation`: new fields `sample_start`, `sample_end` and `sample_market`. They are empty unless the
  sample was read in full. Bianchi's values are 2017-03-01, 2022-03-01 and crypto.
* `validation_shadow.plateau_reading(family, inst_key, dev_dated)`: forms `three_plateau` from the earliest
  published paper of the cell's market that has a sample on record. Otherwise it returns a stated absence
  naming the missing input: no effect, no read sample, a market mismatch, or a window short of a plateau.
* `block(..., dev_dated=)`: `judge_survivor` passes `dated[:dev_n]`.
* **Durability:** unchanged and absent. Its reason is unchanged: no decay-root store exists.
* **Tests:**
  * `tests/test_cl1673_plateaus.py`: 10/10 RED on bfd3e7f39 (`research/cl1673/plants_on_head.txt`), and
    10/10 after the build.
  * `tests/test_cl1294_validation_shadow.py`: 10/10 unchanged.
* **Focused set** on bfd3e7f39 plus this build (`research/cl1673/focused_after.txt`): 2,538 collected, 2,529
  passed, 7 failed, 1 skipped, 1 xfailed. The live lane ran 41 collected, 41 passed.
* **The 7 reds:**
  * **6 are MINE, from an earlier build, not from this one.** In `tests/test_cl1065_readback_census.py`
    (the tree-clean test, its four twins and the undeclared-reader plant), the census names
    `adaptive_apex/research/replay_record.py` `manifest_rows` and `module::STORES` as an UNDECLARED reader
    of `bg_failures`/`bg_passes`. CL-1294 build 2 (b0d9befa0) added that reader and did not declare it.
    * Its role is RECORD: it selects judged rows to replay and records reproduction, with GATES False.
    * Declared in `readback_census.DECLARED` by its full path. The `_R +` spelling trips CL-1294's own
      twin `test_twin_no_door_reads_the_replay_record`, which reads `replay_record.` as an import.
    * After the declaration: census + CL-1673 + CL-1294 shadow and replay, 53 collected, 53 passed
      (`research/cl1673/census_fix.txt`).
    * **LEARN (drill step 23): step 18 was too narrow on b0d9befa0.** Its focused set was chosen by the
      touched paths. The census reads a whole SCOPE, so it was not selected, and a new reader of a judged
      store was never declared.
  * **1 is a PEER's, live state:** `tests/test_done_index.py::test_no_row_in_the_register_is_a_false_done`.
    It reads *"CL-1638 (open-items.md:2233) … claims BUILT on 2026-12-24 and no commit touches any of the 1
    file(s) it names"*. CL-1638 is F280's row (A2), a vault cell against the live register. This build
    touches neither.

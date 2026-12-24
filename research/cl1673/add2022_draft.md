## Addendum 2022 — F01 / CL-1673 FIXED: McLean-Pontiff's three decay plateaus form on a judged row where a paper's sample was read in full (crypto volume_spike today), and a stated absence naming the missing input everywhere else; the nightly replay's reader of the judged stores is declared to the read-back census (session A12, worktree wt-A12, 2026-12-24)

**The hand.** F01-JUDGE-VALIDATION-SET, continuing addenda 2006 and 2018 (residual CL-1672, CL-1673).

**CL-1673, 4a52a20ff (note `research/R-CL1673-decay-plateaus.md`).**
- **The gap:** no store carried a paper's own SAMPLE period, and the judged row's `validation` block was handed the development returns WITHOUT their dates. So `edge_decay.three_plateau` could never run, and every row read the plateaus as absent.
- **`uu_finder.Citation`** gains `sample_start`, `sample_end` and `sample_market`.
  - These are filled only from a full-text read. Bianchi, Babiak & Dickerson (2022) give crypto, 2017-03-01 to 2022-03-01: Riksbank WP 413 s2.1, in `research/cl1673/sample_periods_2026-12-24.md`, committed 09615b451.
  - Lo & MacKinlay, Hou, and Llorente et al. stay empty. They are NOT USED until their full texts arrive (addendum 1833).
  - Every `published_on` is untouched (CL-249).
- **`validation_shadow.plateau_reading(family, inst_key, dev_dated)`** splits the DEVELOPMENT returns on the paper's own dates.
  - The three periods are McLean & Pontiff's (2016, J. Finance 71(1), full text pp.6, 11-12). In-sample is the original sample. Out-of-sample runs from the sample's end to the publication date, taken as the cover month. Post-publication follows.
  - Bars before the sample are counted apart.
  - A paper's dates are applied only to the market it sampled. R1, chosen a priori: `.CC` is crypto, per `crypto_screening.SECTION8_VENDOR_SUFFIXES`.
  - Where two papers apply, the earliest published is used.
  - The source that argues the other way is Jacobs & Müller (2020, JFE 135(1), full text of the accepted manuscript). They found a post-publication decline in US equities only, *"none of the 38 international markets in our sample yields a reliable post-publication decline"*. That supports the market match and is why a `competed_away` figure is recorded and never read as expected.
  - Anywhere else the reading is a stated absence naming the missing input: no effect names the family, no sample has been read, the paper sampled another market, or the window misses a plateau.
- `judge_survivor` passes `dated[:dev_n]`. Recorded only; `gates` is False.
- **Reach, measured** (`research/cl1673/reach_2026-12-24.txt`): the plateaus form on 1 of the 67 judged rows of the two families since 2026-11-01.
  - That row is volume_spike on crypto.
  - The 53 non-crypto volume_spike rows wait on Llorente et al.'s sample.
  - The 13 lead_lag rows wait on Lo & MacKinlay's and Hou's.
- **Residual, logged through the door (cbfbd2d36, vault 1349e20):** CL-1685 and CL-1686, both K16, in F01 and owned by A12. CL-1673's cell reads FIXED with `Residual: CL-1685, CL-1686`.
- **Durability stays a stated absence.** `contradicts_durability_claim` needs the panel's decay root (scorecard dimension 4). That is an input no store holds and a panel judgement, not a date, so this build does not close it. The row's text named it as a date; the note's s3 records the difference.
- **Tests:**
  - `tests/test_cl1673_plateaus.py`: 10 collected. RED 10/10 on bfd3e7f39 (`research/cl1673/plants_on_head.txt`), GREEN 10/10 after.
  - Focused set (`tools/suite_time.py focused`): 2,538 collected, 2,529 passed, 7 failed, 1 skipped, 1 xfailed. The live lane ran 41 collected, 41 passed (`research/cl1673/focused_after.txt`).
  - **Six of the reds are mine, from b0d9befa0.** They come from `tests/test_cl1065_readback_census.py`, which names `research/replay_record.py` `manifest_rows` and `STORES` as an UNDECLARED reader of `bg_failures`/`bg_passes`.
    - Declared in `readback_census.DECLARED` as RECORD: the nightly replay selects rows and records reproduction, chooses no rule, and has GATES False.
    - It is written as a full path, because CL-1294's own twin reads `replay_record.` as an import.
    - After that: 53 collected, 53 passed (`research/cl1673/census_fix.txt`).
  - **One red is a peer's live state:** `tests/test_done_index.py::test_no_row_in_the_register_is_a_false_done` on CL-1638 (F280), which this build does not touch.
- **LEARN (step 23).** b0d9befa0 skipped the CL-1065 census for the second time in this hand; the first was the CL-544 census, addendum 2018. The census reads a whole scope, and build 2's hand-listed focused paths never selected it. Step 18 was the step skipped: the focused set must come from `suite_time.py focused` and not from a hand list.
- **Break-test:**
  - no holdout read; the window is the development window;
  - the boundaries are dates published before any judged row;
  - the small N of the out-of-sample plateau (at most 213 daily bars) is recorded and not graded;
  - no trials and no cost change;
  - no settled ruling re-opened. The publication month falls on the out-of-sample side under CL-249 (5), and Jacobs & Müller would put it after; this is stated and not changed;
  - no module duplicated: it calls `edge_decay.three_plateau`.

RULINGS: none yet. R-CL1672-1 is still ASKED (four steps READY 38d11198), and CL-1672's stated absence stands until it is ruled. CL-1673 needed no ruling: it is a recorded reading, its dates are primary-source facts, and it adds no threshold.

LEFTOVERS:
- KC5 is handed no electorate at judgement — `CL-1672` (waits on R-CL1672-1)
- three papers' samples are unread (Lo and MacKinlay 1990, Hou 2007, Llorente et al. 2002), so the plateaus stay absent on 66 of 67 rows — `CL-1686` (reading list, via amos-assistant)
- the durability check needs the panel's decay root and no store holds one — `CL-1685` (a panel judgement; for amos-assistant to route)
- a claim on the vault register spelled `05-build/open-items.md` — `CL-1680`

FILES.
- CL-1673 (4a52a20ff): `adaptive_apex/research/uu_finder.py`, `adaptive_apex/research/validation_shadow.py`, `scripts/loop_background.py`, `adaptive_apex/research/readback_census.py`, `tests/test_cl1673_plateaus.py`, `research/R-CL1673-decay-plateaus.md`, `research/cl1673/`.
- Door (cbfbd2d36): `adaptive_apex/health/benchmark.py`, `tools/fold_clusters.py`, `research/cl1673/fault_draft_*.json`, `research/cl1673/door_*.out.txt`.
- Vault: 1349e20 (CL-1673 FIXED with its residual, and the CL-1685 and CL-1686 rows).
- This addendum: `MILESTONE_LEDGER.md`.

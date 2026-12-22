# R-CL1477 — cache pairs left below the provenance schema, which no fetch will ever cure (F353 / CL-1477)

Session A11, worktree wt-A11, 2026-12-22. Drill: FIX_DRILL.md. Hand F353-LEGACY-SIDECARS-NEVER-REFETCHED#2
(batch B-2026-12-21, Hussain "okay approved"), row CL-1477 (OPEN, logged by A3 under F262 / CL-1400, ledger
addendum 1804). Claim taken at 79915398 (`market_data.py`, `series/provenance.py`, `scripts/measure_barclose.py`).
`scripts/fix_loop.py take CL-1477` REFUSED ("not a live row in the queue (state absent); only the checker opens
rows"). A door-logged row is taken by its hand, as CL-1348 was.

## Route (R4)

**The claim, with its file and quote.** The row says the 14 sidecars *"read UNDECLARED indefinitely"*. It says
L04's premise that the disposable-cache ruling makes this *"a matter of time rather than a migration"* holds only
for series something refetches. The code that makes that true is
`adaptive_apex/data_vendors/market_data.py` `get_daily` at 79915398:
`if path.exists() and not refresh and not foreign and not stale_field:` / `return _split_adjusted(symbol,
_read_cached(...))`. A cached pair is a HIT whatever its sidecar says. `_eodhd_intraday` has the same shape
(`if path.exists() and not refresh and not _precut_15m(path, interval):`).

1. **Our own cached data.** Measured below: 3,695 sidecars, the loader accepts 3,681, and refuses 14. This is the
   same count A3 recorded on 2026-12-21.
2. **The failing thing's own docstring.** `data_vendors/bar_completeness.py` `read_sidecar`: *"A legacy one is
   UNDECLARED ... never trusted-all"*. `series/provenance.py` `provenance_from_text`: *"a defaulted provenance field
   is a claim nobody made"*. Both are correct. Neither upgrades a pair.
3. **The provenance and its scope.** Addendum 132, as carried in each legacy sidecar's own `note`: *"delete freely,
   it refetches on demand"*. The scope is ON DEMAND. A pair nobody demands is never refetched, so the ruling's
   "matter of time" holds only for series something asks for. That is the row's own reading, and it is confirmed.
4. **Who consumes.** The refreshers refresh only what they visit:
   - the creation loop's sweep (`scripts/loop_background.py`, where `refresh = cached and cached[-1][0][:10] < today`);
   - the tester's `testing/bar_refresh.py` (per leg).

   A reader without `refresh` is served the pair as a HIT. Examples are the gate scripts that read cached bars
   only: `scripts/mc_cl570_range_input.py` names `("TCEHY.US", ("1d",))`, and `scripts/mc_cl577_rule_programme.py`
   names `("nr7_close", "TCEHY.US", "1d")`. Such a reader receives a series that ends 2026-09-04.
   `series/trusted_series.py` `trusted_reading` can only answer it with `_unreached(...)`, which means *"Nothing
   excluded, the whole series consumed, the state NAMED"* (RECORD_MALFORMED).
5. **The store that records what happened.** Every one of the 14 sidecars has an mtime of 2026-08-30..2026-09-25.
   `data/cache/publish_events.jsonl` holds 3 rows and names none of them. No live store under `data/` outside
   the cache names any of the 14 files. The only hits are `governance/coord_events.jsonl`, a census message
   (*"14 files have no ledger (pre-F29), including SGLN_LSE_daily and ISUS_LSE_1h"*), and an archived scratch.
   So no refresher has visited them in three months.
6. **The ledger.** Addendum 588 (L04 built) declared the legacy residue *"a matter of time"*. Addendum 1804
   (CL-1400) found that it is not. No ruling disposes of the residue. The row marks it `eng`, with no ruling
   owed.

The defect claim SURVIVES steps 1-6 (clause (b): nothing explains it away). **Step 4 answered it**: no
refreshing consumer reads these pairs, and a non-refreshing one is served them silently.

**Two details of the row corrected (clause (a), the row against the store).**
- **Delisted names.** The row says four delisted US names. The store shows five: `JO_US_daily` ends 2023-07-21
  (`last` in its own sidecar), beside ATVI 2023-10-13, FRC 2023-05-02, SIVB 2023-03-09 and TWTR 2022-10-27.
- **File naming.** The row says *"three LSE names sit under the old underscore file naming"*. The underscore is
  the CURRENT spelling (`market_data.cache_path`: `safe = symbol.replace("/", "-").replace(".", "_")`). Fresh pairs
  carry it too: `ISUS_LSE_daily` was written 2026-12-08 with the whole schema. The LSE files differ from the
  others in nothing but age.

## Measured (own stores, read-only, re-runnable)

Measured on this tree's code against the live cache, `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache`,
on 2026-12-22. Script: `research/data/R-CL1477/census_live.py` (prints; redirected). Output:
`research/data/R-CL1477/census_live_2026-12-22.json`. The data is "derived from data", the store named.

- 3,695 sidecars. The loader (`provenance_from_text`) accepts 3,681 and refuses 14. Every one of the 14 is refused
  for *"omits required field(s)"*, with no other reason.
- The 14 are listed in the table below.

| stem | fetched_on | last bar |
|---|---|---|
| ATVI_US_daily | 2026-09-25 | 2023-10-13 |
| BABA_US_daily | 2026-09-08 | 2026-09-04 |
| DBA_US_daily | 2026-08-30 | 2026-08-28 |
| FRC_US_daily | 2026-09-25 | 2023-05-02 |
| HSBA_LSE_1h | 2026-09-19 | 2026-09-18 15:30 |
| HSBA_LSE_daily | 2026-09-19 | 2026-09-18 |
| ISUS_LSE_1h | 2026-09-19 | 2026-09-18 15:30 |
| JO_US_daily | 2026-08-30 | 2023-07-21 |
| SGLN_LSE_1h | 2026-09-19 | 2026-09-18 15:30 |
| SGLN_LSE_daily | 2026-09-19 | 2026-09-18 |
| SIVB_US_daily | 2026-09-25 | 2023-03-09 |
| TCEHY_US_daily | 2026-09-08 | 2026-09-04 |
| TWTR_US_daily | 2026-09-25 | 2022-10-27 |
| VALE_US_daily | 2026-09-08 | 2026-09-04 |

  Each of the 14 has its CSV beside it. Each mtime is the same day as its `fetched_on`.
- Siblings of the same instruments ARE current. `BABA_US_ohlcv`, `TCEHY_US_ohlcv` and `ISUS_LSE_ohlcv` were
  written 2026-12-22, `SGLN_LSE_ohlcv` 2026-12-21, and `ISUS_LSE_daily` 2026-12-08. The loops moved to other
  files of the same names (the OHLCV door, F14 / CL-1290's one field per daily file). The old closes-only and 1h
  files fell out of every refresher's reach, so they are orphans of a change of door, not of a delisting.

## Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1: a one-off residue. Delete 14 files and the count reaches 0. | It would make the count reach 0 at once. | It cures nothing structural. The next `SCHEMA_VERSION` bump leaves its own residue among the pairs no loop visits, as this one did, and nothing names it. Deleting also loses bytes a gate may have read (mc_cl570 and mc_cl577 name TCEHY 1d), with no way back if the vendor no longer serves a delisted name. | Rejected as the gap. It is the check, not the mechanism (R3). |
| G2: readers are served stale pairs because the cache door does not treat a pre-schema sidecar as a MISS. | Step 4: `get_daily` / `_eodhd_intraday` serve any existing pair. | Making the door refetch on every pre-schema read changes every reader at once, including the replays' "cached bars only, no vendor fetch" contract (`scripts/mc_cost_wiring_proposal.py` docstring). That moves verdicts and spends vendor calls inside gate runs. Today only 14 pairs, none visited by a loop, are affected. | Real, but it is the larger change, and it is not owed to cure this residue. Named as a leftover. |
| **G3: the estate has no mechanism that names the pairs left below the schema and retires them losslessly, so a lazy, on-demand upgrade leaves permanent residue wherever demand stopped.** | Steps 3-5. `capability_inventory --check`: legacy sidecar, backfill_provenance and cache residue have no module. `store_archive` exists as the one lossless archiver. | — | **Taken.** |

`fix_loop.py diagnose` is not available for a door-logged row (take REFUSED, above). The klass, locus and gap are
stated here instead. Klass: lifecycle / residue. Locus: `adaptive_apex/data_vendors/market_data.py` (upgrade only
on fetch). Alt: G2.

## Gap (R3)

**What is missing:** a census that names every cache pair the provenance loader refuses, and a retirement that
moves those pairs out of the cache only after their bytes are archived and proven restorable.

**What the system does today in its absence:**
- 14 pairs read UNDECLARED for ever.
- L04's clause cannot be met by waiting.
- A reader without `refresh` is served series up to three months stale, or years stale for the delisted names,
  with nothing excluded.
- The next schema bump would repeat all of this, unnamed.

**What the mechanism does that the check does not require:**
- It keeps the retired bytes restorable from git.
- It refuses to remove a pair whose bytes moved after the archive, or that a fetch re-published meanwhile.
- It never touches a pair the loader accepts.
- It names any FUTURE residue in `measure_barclose`'s own output (`pairs_the_loader_refuses`).
- It serves any cache folder, not only `data/cache/`.

## Classification

Against the delegation interval:
- Money: no.
- A venue order: no.
- The universe: no. Retiring a cache file changes no instrument's eligibility, and its next read refetches it.
- Compliance: no.
- A §51 or §46.3 amendment: no.
- An append-only rewrite: no. `data/cache/` is disposable by addendum 132. `governance/live_stores.py` classes a
  cache pair U-UNCLASSIFIED and never snapshots it. The vintage ledgers (E-EVIDENCE-LEDGER) are not touched.
- An external send: the archive goes to the estate's own git remote, as `artifacts/` and `research/data/` do. It
  goes to no third party.
- A NEW NUMBER in a decision path: none.

**Not a sitting item.** The removal acts on the LIVE tree's cache from a worktree session. That is the same kind of
act a loop's refetch performs on those files, and the sidecars' own note licenses it ("delete freely").

## Pre-mortem: "this failed in a month: why?"

1. **A gate re-run reads a retired series and gets different bytes.** For example, mc_cl570 or mc_cl577 on TCEHY 1d.
   The refetch serves today's vendor bytes, not September's. Guard: the archive restores the exact bytes
   (zstd, sha256 per file in the manifest, committed). A reproduction restores them by hand.
2. **The vendor no longer serves a delisted name** (ATVI, FRC, SIVB, TWTR, JO). A reader that once got history now
   gets `MarketDataMisuse("the vendor returned nothing")`. Guard: the same archive. Residual: stated here. No loop
   reads these names (step 5).
3. **A refetch lands between the census and the removal.** Guard: the removal re-reads each pair under its own pair
   lock. A pair the loader now accepts is SKIPPED. A pair whose bytes differ is REFUSED. Plants:
   `test_a_pair_re_published_since_the_archive_is_skipped_not_removed` and
   `test_retire_refuses_a_pair_whose_bytes_moved_after_the_archive`.
4. **The archive is torn or lost before the removal.** Guards:
   - The removal re-verifies every frame and removes nothing on any failure (plant
     `test_a_torn_archive_removes_nothing`).
   - The order is archive, then commit, then remove.
5. **A future schema bump, and nobody runs the census.** Guard: `measure_barclose` now NAMES the refused pairs. The
   check is not scheduled, which is a residual.

## Research (graded)

| Grade | Source | What it says here |
|---|---|---|
| A | IETF RFC 9111, *HTTP Caching* (standards track), rfc-editor.org/rfc/rfc9111.html §4, §4.2.4, §4.3, §5.3. Full text read by the research leg. `research/R-CL984-daily-field-alternation.md` graded it B for §4.1. It is graded A here, for what a standards-track RFC SPECIFIES: the cache rules quoted below. It is not a measurement | §4: *"a cache MUST NOT reuse a stored response unless"* it is fresh, allowed stale, or *"successfully validated"*. §4.2.4: *"A cache MUST NOT generate a stale response unless it is disconnected or doing so is explicitly permitted"*. §5.3: *"many caches will evict a response far sooner"*, so eviction is always permitted. Decided on: an entry whose freshness cannot be established is not served as-is, and evicting it, so the next read validates by refetch, is the conforming act. Scope: HTTP. It says nothing on metadata schema change or on keeping evicted bytes |
| A- | Hillenbrand and Störl, *Towards Self-Adapting Data Migration in the Context of Schema Evolution in NoSQL Databases*, MODELSWARD 2022, doi:10.5220/0010891300003119, full text §1-6. **Argues the other way** | *"if saving costs is defined being most important in the SLAs, then a lazy strategy minimizes migration costs"*. Lazy migration with legacy residue tolerated is a legitimate choice. Against eager migration: *"eager migration causes considerable costs"*. For it: *"a structurally homogeneous database instance does not produce migration-induced runtime overhead"*. Shaped: retirement is EAGER only for the residue lazy migration left, never a sweep of live pairs. The cost the paper fears (migrating everything) is 14 files here. Scope: NoSQL application data, not a disposable cache. Cost figures are simulated (MigCast) |
| E | Zeng et al., *SLSM*, arXiv 2404.03929 (preprint, not peer-reviewed; full text HTML) | Lazy migration *"paired with a background thread"*: *"The end of the background migration thread indicates the completion of the migration"*. Lazy-on-access alone never finishes. That is this row's finding, in another domain. Worth pre-registering as a scheduled census, not built here |
| NOT USED | Sculley et al. 2015 (NeurIPS); BullFrog (SIGMOD 2021); Scherzinger, Klettke and Störl (arXiv 1308.0514); Hillenbrand et al. DAPD 2022 | No full text was readable this run (binary PDF or a login). Not leaned on (addendum 1833) |

## Reconciliation

- **Code** (what runs): pairs upgrade only on a fetch. A cached pair is a HIT whatever its sidecar says.
- **Vault** (what was ruled): addendum 132 makes the cache disposable ("delete freely, it refetches on demand").
  L04's Verified-by cell expects 0 UNDECLARED. Addendum 588 assumed the residue would drain.
- **Research** (what is known): RFC 9111 forbids serving an entry whose freshness cannot be established, and allows
  eviction. The migration literature says lazy migration alone leaves residue, and that a completing pass or
  tolerance is a cost choice.

**Where they disagree, and why.** The vault's "a matter of time" is an assumption the store has since refuted.
That is the *overturned assumption* cause: demand stopped when the loops moved to the OHLCV door. It is not a
stale document; it was true of the 3,087 pairs that WERE refetched. The reconciled picture is that lazy upgrade
stands for every pair something reads. The residue it leaves is retired eagerly, with its bytes kept. That is
eviction in RFC 9111's sense, and the "completing pass" of the migration literature, scoped to 14 files.

## Contract

`fix_loop.py contract` is not available for a door-logged row. The contract is written here instead, before the
fix.
- **WILL go quiet:** `measure_barclose.sidecar_conformance` on the live cache reads `sidecars ==
  sidecars_meeting_the_whole_schema`, with `pairs_the_loader_refuses == []`. Deadline: 2026-12-23.
- **Must NOT move:**
  - the 3,681 accepted pairs: byte-identical, by their sha256 before and after the removal;
  - every vintage ledger;
  - every other cache file.

## Plants

`tests/test_cl1477_legacy_pairs.py`, 13 nodes.

- **RED on HEAD 79915398:** 10 failed and 1 passed, with the module absent. The test count then was 11; the two
  removal-race plants were added with the two-step split and are RED on HEAD by the same import.
- **GREEN twin:** `test_the_full_schema_twin_is_accepted_by_the_loader`.

**Simulation leg (planted run):** tests/test_cl1477_legacy_pairs.py

No gate script is owed. No figure, threshold or policy in a decision path moves. The act is the retirement
of 14 files from a disposable cache, proven on the real files by the archive's own restore check (see the
retirement below), and the drill runs a simulation only where a number moves.

## Break-test (seven items)

1. **Reused holdout:** none. Nothing is fitted or judged.
2. **Hindsight labels:** none. The census reads the loader's verdict today, the same verdict any reader gets.
3. **Small N per cell:** N = 14 files. No statistic is drawn from them.
4. **Uncounted trials:** none.
5. **Cost differences:** at most 14 vendor calls if each series is ever asked for again. That is inside the
   EODHD plan already paid. No cost figure moves.
6. **A settled ruling it re-opens:** none.
   - Addendum 132 is applied, not re-opened.
   - CL-702's ruling (addendum 1539, restore proven from the committed bytes) is followed.
   - `provenance_from_text`'s no-default rule is kept: nothing is back-filled.
7. **An existing module it duplicates:** none. It REUSES `store_archive` (frames, manifest, publish, verify),
   `pair_lock`, `pending_path` and the loader's own refusal. `capability_inventory` found no census or
   retirement module.

**Agreement:** see the section of that name, appended after the retirement.

## Results after the build (2026-12-22, appended; nothing above is changed)

- **Build** 4f0dec2f (`legacy_pairs.py`, `retire_legacy_pairs.py`, `measure_barclose.py` naming the refused pairs,
  the decline re-read). The archive `artifacts/cl1477_legacy_pairs_2026-12-22/` (28 files, manifest naming the 14
  pairs, `store_archive.verify` = []) is in the same commit.
- **Removal on the live cache**, run after the commit by `scripts/retire_legacy_pairs.py remove`: 14 retired,
  0 skipped, 0 refused. Every pair was byte-equal to the archive when removed.
- **Re-measure** (`research/data/R-CL1477/census_live_after_2026-12-22.json` and
  `research/data/R-CL1477/measure_barclose_conformance_after_2026-12-22.json`): 3,681 sidecars, 3,681 meeting
  the whole schema, `pairs_the_loader_refuses` = []. That is the contract's "WILL go quiet", met on the day.
  L04's clause *"`scripts/measure_barclose.py` reads 0 cache sidecars UNDECLARED"* holds. It read 3,087 of 3,087
  on 2026-10-05 and 14 of 3,695 on 2026-12-21.
- **Contract "must NOT move"**:
  - The sidecar count fell by exactly 14 (3,695 to 3,681). Every accepted pair is still present: the census
    reads 3,681 accepted both before and after.
  - The tool removes only the files the archive names, and it removes no `.rwlock` and no vintage ledger.
- **One correction to the claim above.** "The bytes then live off this disk" (the script's docstring, and the
  route through the CL-702 precedent) holds only once the commit reaches the remote. At the removal the remote's
  `m14/kc4-spa-and-library-backtesting` stood at ef0e478c (`git ls-remote origin`), behind 4f0dec2f. So the
  archive lived in this repository's object store, which a wholesale cache delete (addendum 132) cannot touch, and
  it reaches the remote at the next promotion push. Residual, named: until that push, a loss of this disk loses
  the archive with the repository.
- **Suite.**
  - Focused set (`tools/suite_time.py focused --scanners`): 1,093 collected; 1,082 passed, 2 failed and
    9 xfailed before the two fixes.
    - Fix 1: `retire_legacy_pairs.py` set to ASCII, plus `utf8_stdio`, which cleared the CL-981 census.
    - Fix 2: the decline re-read added `legacy_pairs.py` to the surface.
  - After the fixes, the three files ran 18 of 18 and the decline control read only `execution/key_turn.py`
    ARRIVED. That module came from A9's F28 commit b1cd1006 and is absent from the surface on HEAD. It is PEER,
    with no change of mine.
  - Live lane: 4 collected, 4 passed.

**Agreement:** the three legs agree, and the disagreement among them is what the build answers.
- The code shows the upgrade happens only on a fetch, and a stale pre-schema pair is served as a HIT.
- The record shows no refresher touched these 14 pairs in three months, the loops having moved to the OHLCV door.
- The research (RFC 9111 §4, A) says an entry whose freshness cannot be established is evicted or validated,
  never served as-is.
- The migration literature (A-, against) holds that tolerating lazy residue is a legitimate cost choice. That fits
  the live pairs, which keep their lazy upgrade, and it fails for residue nobody will ever read again, where
  tolerance has no cost saving to buy.
- Where the vault (addendum 588's "a matter of time") disagreed with the store, the store was right. The cause was
  an overturned assumption (demand moved to another door), and it is recorded above.

### Break test F353-LEGACY-SIDECARS-NEVER-REFETCHED#1
- attack the check's own claim :: `research/data/R-CL1477/measure_barclose_conformance_after_2026-12-22.json` beside `research/data/R-CL1477/census_live_after_2026-12-22.json`. `measure_barclose` counts the `_REQUIRED` keys as present. The loader also demands `schema_version == SCHEMA_VERSION`, so a sidecar could pass the check and still be refused. Both read 3,681 of 3,681, so on the live cache the check and the loader agree. The census reads the LOADER's verdict (`legacy_pairs.py` `_loader_refusal` calls `provenance_from_text`), never the key count.
- include files I did not write :: `research/data/R-CL1477/bt_peer_tests.txt`: `tests/test_bar_completeness.py`, `test_cache_pair_write.py`, `test_cache_provenance.py`, `test_cl351_cache_pair_journal.py`, `test_cl359_cache_pair_joint_read.py`, `test_cl702_store_archive.py`, `test_cl807_cache_pair_and_staleness.py`, `test_cl957_barclose_world.py` and `test_series_provenance_and_alignment.py`. These are the peers' pins on the cache door, the archiver and the loader: 173 passed.
- vary the world size :: `research/data/R-CL1477/bt_world_size.txt`. The census was run on every folder under the live `data/`, not only the cache root. **Caught in test.** The cache's SUBFOLDER stores (`binance_ohlcv` 253 of 539, `splits` 826 of 826, `presample` 252 of 252, `fx_candles` 8 of 8 and `minutes` 3 of 3) keep their own sidecar schemas, so the loader "refuses" 1,342 sidecars it never governs. A census pointed there would have named whole stores as residue, the split records among them. Nothing was removed: the live removal ran on the root only. It is fixed in `legacy_pairs._require_store`, which refuses any folder but a cache root (named `cache`, as `market_data.CACHE`). It is pinned by `tests/test_cl1477_legacy_pairs.py::test_a_subfolder_store_with_its_own_sidecar_schema_is_refused`.
- try the obvious fix and show it is wrong :: The obvious fix is G2 in the Differential: make the cache door treat a pre-schema sidecar as a MISS. The test is `grep -rn "refresh=False" scripts`, which lists the replays and gates that read "cached bars only, no vendor fetch". Among them are `scripts/mc_cost_wiring_proposal.py:18`, `scripts/mc_joint_signal_replay.py:93` and `scripts/counterfactual_cost_rejudge.py:22`. The door change would make every one of them reach the vendor and read new bytes mid-gate, which breaks their stated determinism. The other obvious fix, back-filling the sidecars, is refused by the loader's own rule (`series/provenance.py` `provenance_from_text`: "a defaulted provenance field is a claim nobody made").
- run it where I did not write the tests :: `research/data/R-CL1477/bt_export_run.txt` records `git archive` of the base 79915398c (adaptive_apex, scripts, tests, config, conftest.py), extracted outside this tree, with the module and the test file copied in. Result: 13 passed and 1 failed. The failure is the measure_barclose plant, which reads the key this build adds to `scripts/measure_barclose.py`; the export carries the base's copy. This is by absence, not a defect.
- reproduce on the unchanged code first :: The same export WITHOUT the module, which is the base exactly as it was: 13 failed and 1 passed, the twin (`research/data/R-CL1477/bt_export_run.txt`). The live residue was reproduced on the unchanged census code first: A3's 14 of 3,695 (`research/R-CL1400-stage-rescore.md`, wt-A3), then mine at `research/data/R-CL1477/census_live_2026-12-22.json`.
- walk it on the AST, not on a string :: NOT PERFORMED. No part of this build reads source code. The census reads JSON sidecars through the loader, and the decline re-read walked the DeclineEvidence objects of the imported modules, not their text (`adaptive_apex/scenarios/decline_staleness.py`, the 2026-12-22 third note).

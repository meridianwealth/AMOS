# R-CL1429: the nightly backup skips the vendor cache's vintage record

Session A5, worktree wt-A5, 2026-12-21. F104-NO-BACKUP, row CL-1429 (logged by A4, 2026-12-11,
from F58 / CL-1423 step 2). Hand dispatched from batch B-2026-12-18 (Hussain, "approved").
`scripts/fix_loop.py take CL-1429` refused: *"not a live row in the queue (state absent); only the
checker opens rows"*. This is a register row worked under the hand, so the note carries the drill's
sections and the plants carry the proof.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/backup.py` lines 138-139 at
26d5ab34: `#: data/ subtrees not copied: the vendor series cache (refetchable, 6.3 GB).`
`SKIP_DATA_DIRS = ("data/cache",)`. `excluded` returns *"the vendor cache"* for every path under it,
and `_store_files` prunes the folder whole. So nothing under `data/cache/` is copied, including the
vintage ledgers and `vintages/kept/`, which are not refetchable.

1. Our own data: A4's measurement on the row (`D:/AMOS-backup/2026-12-11/stores/data` has no
   `cache`), and my census below (2026-12-21).
2. The docstring: the module says the copy holds *"the live stores under `data/` but the vendor
   cache"*. The comment's reason is *"refetchable"*. It promises nothing about the vintage record.
3. Provenance and scope: the skip dates from the CL-368 build (addendum 859). That build's census
   scoped to the series cache. `data/cache/vintages/` came later, with the vintage and restatement
   route (CL-120, CL-480, CL-972). So the reason was true when written and has since gone stale
   for part of the folder.
4. Consumers: `scripts/run_backup.py` (nightly copy), `store_restore_drill` (CL-974, quarterly),
   `estimate_bytes` (free-space check), and `recovery_objectives` (CL-1198), which reads the
   backup record. The vintage ledgers' readers are `series/aux_availability.py`
   (`sightings_from_vintages`) and the fingerprint and restatement route.
5. The store: `data/governance/backup/runs.jsonl` 2026-12-21: `copy_files` 5,923, `copy_bytes`
   3,490,046,101. The copy holds no `data/cache` path.
6. The ledger: addendum 863 rules that the stores never go off-site (option A). That ruling bounds
   CL-1198's off-machine half. It says nothing on what the on-machine D: copy holds. CL-1423
   (A4, addendum 1704, PROVISIONAL) settled that the vintage ledgers are evidence and added them
   to the whole snapshot take. It names the backup's skip as CL-1429's, not built there.

The claim survives at step 5. Clause (a) applies: the class table (E) and the backup's comment
(refetchable) are two owners that disagree, and that disagreement is the finding.

## Check what exists (S3)

`tools/capability_inventory.py --check vintage`: 41 modules. The relevant ones are
`data_vendors/market_data.py`, which writes the vintages, and `series/aux_availability.py`, which
reads them. Neither copies anything. `--check "cache backup"`: no module. The one copy is
`backup.copy_estate`. The one class table is `live_stores.classify`, and CL-1423 already uses it
for the cache in `live_stores.snapshot_paths`. I reuse that table here and build no second one.

## Differential

- **G1. The skip is too wide.** The rule names a folder where it should name a property
  (refetchable). Evidence: inside the one folder sit series CSVs, which can be re-fetched, and
  vintage ledgers plus kept bytes, which cannot.
- **G2. The vintage record lives in the wrong place.** Ledgers of evidence should not sit under
  `cache/` at all. Moving them would fix the backup, the snapshot walk and the ignore block in one
  act. Evidence against G2 as the gap to build now: every writer and reader addresses
  `data/cache/vintages/` by path (`market_data.py`, `aux_availability.py`, the fingerprint route).
  A move would touch the live vendor path during market hours, and CL-1423 has already chosen to
  read the folder in place. G2 is a real design debt, named under Limits, and is not this row.
- **G3. The backup is fine and the snapshot is the copy.** CL-1423 now snapshots the E-class
  vintage ledgers on the evidence branch, but that branch lives on the same C: disk, and the D:
  copy carries its bundle. The kept bytes (`kept/*.csv`, class U) are in no snapshot. So G3 fails
  on both counts: the snapshot is not a second copy, and it misses the kept bytes.

Decided G1.

## Gap (R3)

**What is missing:** a copy rule that tells, inside the vendor cache, the bytes that can be fetched
again from the bytes that cannot.

**What the system does today without it:** it copies none of `data/cache/`. On 2026-12-21 that
leaves 8,690 irreplaceable files (584.1 MB) on the C: disk only: 3,697 vintage ledgers, 4,610
kept superseded vendor files, 376 Binance vintage ledgers, 5 classed logs and 1 hand file. No drill
notices, because no copy exists for a drill to restore.

## Classification

The change is not money, a venue order, the universe or compliance. It is not a §51 or §46.3
amendment, an append-only rewrite, or an external send. Nothing leaves the machine: the copy goes
to D:, which is the same host, so addendum 863 is untouched. The only number is a byte size, and it
is measured, not decided. The rule's two members are **chosen a priori** (reasoning below) and gate
nothing in a decision path. The row reads *"no"* in its ruling cell. Engineering's call.

## Pre-mortem

*Assume this fix failed in a month. Why?*
1. **The nightly outgrows its task limit**, because the copy re-hashes 8,690 more files. Measured
   against that: the walk takes 0.38 s, and 584 MB is 17% on top of 3.49 GB. Covered by
   measurement; the next nightly row's size shows it.
2. **The quarterly store drill alarms on a vintage ledger the vendor route rewrote** (the
   2026-11-04 NUL-tail repair left `*.nul-tail-*` files, so a rewrite has happened once). Then the
   drill is right: a rewrite of an append-only ledger is what it exists to name. A plant pins that
   it is named, and a twin pins that a grown ledger holds.
3. **A new irreplaceable file lands under the cache outside a `vintages/` folder and unclassed.**
   Rule (2) does not see it. Covered in part only: the class table's own U census (CL-1377 and the
   nightly) is where an unclassed store is named. Stated under Limits.
4. **The `.tmp` files of a vintage write get copied and then vanish.** These are now refused under
   the cache, matching `live_stores.snapshot_paths`.

## Research (graded)

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| B | 1 | Bryan Ford, Cache Directory Tagging Specification v0.6. https://bford.info/cachedir/ (self-published; sells nothing; the definition `restic` and `borg` cite for `--exclude-caches`) | a cache's contents *"can easily be regenerated from other "primary" data sources if it is lost"*; *"The contents of a cache directory generally has no long-term archival value"* | **Argues the other way:** the convention for leaving caches out of backups. Its premise is regenerability. |
| B | 2 | restic docs, Excluding files. https://restic.readthedocs.io/en/stable/040_backup.html (open-source tool) | `--exclude-caches`: *"exclude a folder's content if it contains"* the tag | Mechanism only; no rationale of its own |
| B | 3 | borg docs, borg create. https://borgbackup.readthedocs.io/en/stable/usage/create.html | *"exclude directories that contain a CACHEDIR.TAG file"* | Mechanism only; defers to #1 |
| D | 4 | Our own census, 2026-12-21 (below), and A4's measurement in R-CL1423 section 1.2 | *"A torn or deleted vintage ledger cannot be re-fetched: the vendor serves only today's bytes."* | This tree |

No A source decides a backup's scope, so the decision rests on reconciling #1's premise with
measurement #4. The opposing source (#1) does not argue against copying these files. It states the
condition under which skipping a cache is safe, and the vintage record fails that condition. The
tools (#2, #3) skip by tag, per folder. A per-folder skip is exactly the shape that failed here,
so I do not copy it. Read through a summarising fetch tool, 2026-12-21 (quotes as returned).

## Reconciliation

- **Code** (what runs): skips `data/cache/` whole, on the ground that it is refetchable.
- **Vault** (what was ruled): CL-167's ruling keeps the history of D and E stores. The class table
  calls the vintage ledgers E. CL-1423 (PROVISIONAL) snapshots them.
- **Research** (what is known): skipping a cache is safe when, and only when, its contents can be
  regenerated (#1).

They disagree because the code's reason went **stale**: the folder gained the vintage record after
the skip was written. This is a stale document, not an overturned assumption. The reconciled rule
is to copy by property, not by folder. The class table carries the property where it has been
recorded; the `vintages/` folder name carries it for the kept bytes, which the table leaves U.

## Own measurement (measured on this tree, 2026-12-21)

Derived from data: the live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`,
walked read-only with this worktree's `backup._store_files`. The scripts are in the scratchpad,
and their output is quoted here.

| Area | Files | MB | Changed in the last 7 days | Rule |
|---|---|---|---|---|
| cache root (series CSVs) | 11,098 | 2,909.0 | 5,185 | skipped (U, refetchable) |
| `binance_ohlcv/` 539 OHLCV CSV + 539 provenance + 539 locks | 1,617 | 3,859.0 | 448 | skipped (U, refetchable) |
| `vintages/*.jsonl` | 3,697 | 487.6 | | **kept** (E, rule 1 and 2) |
| `vintages/kept/*.csv` | 4,610 | 89.1 | 1,959 | **kept** (U, rule 1) |
| `binance_ohlcv/vintages/*.jsonl` | 376 | 7.4 | 234 | **kept** (E) |
| 5 classed logs + 1 hand file + 2 nul-tail | 8 | ~0 | | **kept** (E / W) |

The new `_store_files` over the live tree: 11,926 stores, of which 8,690 are cache files kept
(584.1 MB) and 3,236 are not cache (2.841 GB). Walk time 0.38 s. Vintage files left out, locks
aside: **0**. The last nightly (2026-12-21) copied 5,923 files and 3.49 GB, so the copy grows by
about 17% in bytes. At the ruled retention of 7 (addendum 863), that is about 4.1 GB more on an
8 TB D: disk.

## Simulation

**Simulation leg (planted run):** tests/test_cl1429_backup_cache_evidence.py. No figure,
threshold or policy that decides anything moves (drill step 13), so no `mc_` gate is owed. The copy
set is a deterministic function of the class table and a path. It is measured in full on the live
tree above, not sampled, and the plants run it on the real `copy_estate` and `store_restore_drill`.
Scenario coverage against the research: #1's condition (regenerable means skip) is the twin set.
Non-regenerable means copy is the plant set.

Plants on HEAD 26d5ab34: 9 RED, 4 green. The 4 green are the three refetchable twins and the
class guard. The grown-ledger twin is also red on HEAD, because there is no copy to compare.
With the fix: 13 of 13 pass, and `tests/test_backup.py` plus `tests/test_backup_store_restore.py`
are unchanged and green (56 collected, 56 passed together).

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable. There is
  no fitted figure; the census is the whole population, not a sample.
- Cost differences: +584 MB a night (17%), and +8,690 files to re-hash and to drill quarterly.
  Measured above. The D: free-space reserve (`RESERVE_BYTES` 5 GB) reads the new estimate,
  because `estimate_bytes` walks the same `_store_files`.
- A settled ruling it re-opens: none. Addendum 863 (off-site) is untouched, and so is its retention
  of 7. CL-1423's PROVISIONAL reading is used as it stands, not changed.
- An existing module it duplicates: none. The class table is `live_stores.classify` (reused). The
  rule mirrors `snapshot_paths`' `.tmp` and lock skips.

## Triangulation

**Agreement:** the code (its own reason for the skip is "refetchable"), the vault (the class table
and CL-1423 call the vintage ledgers evidence) and the research (#1: skip a cache only when it can
be regenerated) agree that the vintage record must be copied and the series cache need not be.
**They DISAGREE** in one place: the class table leaves `vintages/kept/*.csv` U, while in substance
they are the most irreplaceable bytes in the folder. I decided this on the path rule, so the build
does not have to re-class them. Re-classing is CL-1423's open O4 and is named there.

## Limits

- An irreplaceable file under the cache that is neither in a `vintages/` folder nor classed is
  still skipped. The U census is where it would be named.
- The OHLCV provenance sidecars (`binance_ohlcv/*.provenance.json`, U) stay out. They describe
  bytes that can be re-fetched.
- A delisted Binance pair's OHLCV may not be re-fetchable from the live API. I have not measured
  this, and it is out of this row.
- G2 (the vintage record living under `cache/`) is design debt, not built here.
- The copy is still on the same machine (CL-1198's off-machine half, addendum 863, queued with
  amos-assistant).

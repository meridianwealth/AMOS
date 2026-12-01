# R-CL974: no restore of the live stores has ever been shown to work

Session A15, worktree wt-A15, 2026-12-01. Cluster F104-NO-BACKUP, row CL-974,
dispatched from batch B-2026-11-30 (Hussain, 2026-11-30: "approved"). The row
is RULED, NOT BUILT: run-5 decision 6, ledger note 905f4bc5 (Hussain, "yes for
items 12"): *"A scratch-restore drill for every live store. Recommend a
quarterly drill."*, with the note's own scope line *"Decision 6 is a QUARTERLY
scratch-restore drill (not 30-day)"*. The specification ruled is the run-5
record B6-restore
(`governance/question_register/answers/r20261118-9af1181-run5.jsonl`):
*"restore the newest copy of every live store to a scratch tree, then diff each
store's row count and last-row hash against the live tree."*

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row
CL-974: *"The drill that exists runs every 30 days, re-hashes, and never
restores the stores into a scratch tree and compares them against the live
tree; data/cache is excluded from the copy altogether"*, citing
`adaptive_apex/governance/backup.py` `restore_drill` and `DRILL_EVERY_DAYS = 30`.

- Step 1, our own cached data: the copies on D: (`D:/AMOS-backup`, 2026-11-25
  to 2026-12-01) and the backup record (`data/governance/backup/runs.jsonl`,
  live tree, 35 rows). Read, not written.
- Step 2, the failing thing's OWN docstring answers the claim and CONFIRMS it.
  `restore_drill`: *"Restore the copy into `scratch` and compare it with its
  own manifest ... The manifest itself is the claim being tested."* Its code
  clones the bundles into scratch but re-hashes the stores IN PLACE in the copy
  (`for k, v in man.get("files", {})...: p = os.path.join(copy_dir, k)`): no
  store is written anywhere, and nothing reads the live tree.
- Step 5, the store: the 2026-11-27 row (the 30-day drill, due as ruled) reads
  `drill_ok: true, drill_checked: 2359`; every other row since 10-28 reads
  `drill_ok: null`. The drill RAN and passed, and it still never compared a
  store with live. The defect claim SURVIVES (clause (b): the steps return no
  mechanism that answers it).
- Clause (a): no contradiction between owners. The register row, the code and
  the ruling agree on what is missing.
- The row's second clause, *"data/cache is excluded"*, is a stated, ruled scope
  (`SKIP_DATA_DIRS`, docstring *"the vendor series cache (refetchable,
  6.3 GB)"*), and decision 6 does not rule its inclusion. Not built here;
  named under Gap.

## Differential

1. **G-LIVE-DIFF: the copy is never compared with the thing it copies.** The
   manifest is written from the bytes read at copy time and the drill tests the
   copy against that manifest, so a copy that is self-consistent but WRONG
   about live (a row lost before sealing, a store never selected, a stale
   whole-file store) passes. Evidence for: `restore_drill` takes no `live`
   argument; `tests/test_backup_store_restore.py`
   `test_plant_a_copy_that_lost_a_row_fails_although_its_own_manifest_agrees`
   asserts the existing drill PASSES such a copy.
2. **G-NO-RESTORE: the stores are never written back out.** A restore is a
   write to a new place and a read from there; the store leg is a read in
   place. Evidence: no `copyfile`, `_put` or write in `restore_drill`'s store
   loop.
3. **G-CADENCE: the drill is monthly where quarterly is ruled.** Evidence
   against it being the gap: 863 ruled the monthly drill and 905f4bc5 does not
   revoke it; decision 6 adds a NEW drill. Making the existing drill quarterly
   would re-open 863.
4. **G-LOADERS: a restored store is never read by the code that uses it.**
   Proposed in the run-5 FIRST record (r20261111 LF14.01, *"read through the
   real loaders with REPO=<scratch>"*), but the RULED specification
   (r20261118 B6-restore) is row count and last-row hash. Outside the ruled
   words.

Separating evidence: G-LIVE-DIFF and G-NO-RESTORE are both true and are the
ruled act's two halves (restore, then diff against live). G-CADENCE is a
ruling misread. G-LOADERS is outside the ruling. Diagnosis: G-LIVE-DIFF with
G-NO-RESTORE. Locus `adaptive_apex/governance/backup.py`.

## Gap (R3)

**Missing:** a drill that restores every copied live store to a scratch tree
and diffs it against the live tree. **What the system does today in its
absence:** it re-hashes each copied store in place against the copy's own
manifest once every 30 days. A copy that is internally consistent and wrong
about live passes every night, and no record shows a restore of the stores has
ever worked.

**What the mechanism does that the check does not require.** (1) A whole
PREFIX comparison for `.jsonl` stores, not only the row count and the last-row
hash the ruling names. RFC 9162 §2.1.4 defines append-only consistency as the
first m inputs being equal; a count plus last-row hash passes a corrupted
middle row (measured: the gate's ruled-only proof passes every
`middle_row_changed` world). (2) The reverse direction: a live store the copy
never held is a problem unless born after the copy began. (3) Whole-file
stores: equal sha256, or a live write after the copy began; a stale copy of a
store live last wrote BEFORE the copy is a problem. (4) The restored bytes are
re-hashed from the scratch tree against the manifest, so the restore leg itself
is tested.

**Not built, stated:** reading stores through their loaders (G-LOADERS);
restoring `data/cache` (ruled scope, `SKIP_DATA_DIRS`); `.env`/`secrets/`
(never copied by design).

## Classification

Not money, a venue order, the universe or compliance; no §51 or §46.3
amendment; no append-only rewrite (the record gains keys on new rows only); no
external send (the drill reads D: and C:, writes a temp directory). One number
enters: `STORE_DRILL_EVERY_DAYS = 91`, the RULED word "quarterly" turned into
days (365.25 / 4, rounded down, chosen a priori); it is a maintenance cadence,
not a decision path. The overdue grace (+2 days) reuses the monthly drill's
rule. The AMBER severity of the two new states is chosen a priori, matching
`DRILL_FAILED`. Within the delegation interval.

## Pre-mortem

Assume this failed in a month. Why?
- **False alarms from ordinary churn** (a whole-file store rewritten during the
  copy, a session pid file). Guarded by the mtime test against the copy's
  start; measured on two real copies with 0 unexplained differences.
- **mtime that lies** (a writer preserving mtime, a clock step). A store
  rewritten with an OLD mtime would read as a stale copy: a false alarm, never
  a false pass. Accepted: AMBER, the problem names the store.
- **The drill never runs.** It runs on the nightly's own copy when due (none on
  record: due on the next nightly). `STORE_DRILL_OVERDUE` fires 93 days after
  the first run with no pass.
- **The scratch fills C:.** 2.0 GB transient on 1.7 TB free, deleted by the
  `TemporaryDirectory` context.
- **The backup task runs released code, not HEAD.** The 2026-11-18 correction
  in run-5 found the backup runs HEAD (working-tree) code; if that changes, the
  drill arrives with the next release. Named, not built.

## Research (graded)

Research leg run 2026-12-01 (subagent, its report quoted here).

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | RFC 9162 (CT v2) §2.1.4, https://www.rfc-editor.org/rfc/rfc9162.html (A: IETF standard, sells nothing, widely deployed) | *"Merkle consistency proofs prove the append-only property of the tree"*; verifies *"that the first m inputs D[0:m] are equal in both trees"* | append-only consistency is a whole-prefix property: the prefix check |
| A | NIST SP 800-53 r5 CP-9(1), CP-9(2) (via csf.tools mirror) (A-, standards body, sells nothing; read through a mirror) | *"Test backup information ... to verify media reliability and information integrity"*; *"Use a sample of backup information in the restoration of selected system functions"* | integrity check and restore are two controls; frequency left to the organisation |
| C | GitLab, postmortem of 2017-01-31 (C: one incident; GitLab sells a DevOps platform) | *"nobody was responsible for testing this procedure"* | backups never restored fail silently |
| B | Google SRE book, "Data Integrity" (B: Google sells cloud) | *"Continuously test the recovery process as part of your normal operations"* | restore testing; argues for MORE often than quarterly |
| B | Cockroach Labs, "Backup Validation" (B: sells CockroachDB) | *"Only a complete RESTORE can provide full confidence in validating a backup."* | restore over self-check |
| B | restic docs, `check` (B: open source, sells nothing) | *"By default, the check command does not verify that the actual pack files ... are unmodified"* | a self-check's scope is the repository, not the source |
| B | borg docs, `check --verify-data` (B: open source, sells nothing) | *"will detect any accidental and malicious corruption"* | strong self-verification, of the repository only |
| C | PingCAP, backup verification in TiDB (ARGUES THE OTHER WAY) (C: no measurement; sells TiDB) | *"Real-world experience shows that such rigorous checks are often unnecessary."* | checksums suffice; but its own table concedes missing ranges go "not covered" |
| A | Crosby & Wallach 2009, USENIX Security (A: citation confirmed, text not readable here) | none | tamper-evident logs; not used |

Not fetched: NIST SP 800-34 r1 (binary PDF), ISO/IEC 27002/27031 (paywalled).
No source read states a quarterly or a monthly interval: the cadence rests on
the ruling, not on research.

## Reconciliation

- **Code** (what runs): a monthly self-check against the copy's own manifest,
  bundle clones, no store written, no live read.
- **Vault** (what was ruled): 863 a monthly drill; 905f4bc5 a quarterly
  store-restore drill diffing row count and last-row hash against live.
- **Research** (what is known): A sources make integrity and restore separate
  controls and define append-only consistency over the whole prefix; the
  counter-source (PingCAP, C) holds checksums suffice and concedes they miss
  absent ranges.
- **Disagreements, and why.** Code against vault: an UNBUILT INTENT (ruled
  11-20, never built). Vault against research: the ruled last-row hash is
  weaker than the A definition of consistency, an assumption the literature
  overturns. Reconciled by building the ruled check AND the prefix, which is
  strictly stronger and changes no ruled number. Research against cadence: no
  source sets an interval (Google argues continuous); the cadence stays as
  ruled. The research leg read 863's monthly drill and decision 6's quarterly
  drill as a contradiction. They are not: 905f4bc5 adds a drill beside 863 and
  does not replace it, and both run.

## Own measurement (measured on this tree, 2026-12-01)

Derived from data: the D: copies 2026-12-01 and 2026-11-25 against the live
tree, read only, by `research/measure_cl974_store_prefix.py`. Records
`research/cl974/measure_2026-12-01.json` and `measure_2026-11-25.json`.

- 12-01 copy (taken 05:30Z, read ~11:40Z): 1,491 store paths; all 314
  `.jsonl` stores are byte prefixes of live; 1,095 whole-file stores
  unchanged, 35 rewritten; 28 live-only, 19 copy-only. **0 differences with
  the live file last written before the copy began.**
- 11-25 copy (six days old): 1,603 paths; 313 of 313 shared `.jsonl` HELD;
  97 rewritten, 175 live-only, 131 copy-only; **0 unexplained.**
- The shipped `store_restore_drill` on the 12-01 copy into a scratchpad
  directory: ok, 13.57 s, 1,463 stores restored, 314 held (6,090 rows grown
  since), 1,091 unchanged, 36 changed since, 35 born since, 22 gone since,
  0 problems. Record `research/cl974/shipped_drill_2026-12-01.json`.

So the drill starts GREEN on our stores, and it starts without a false alarm.

## Simulation

**Simulation leg:** `scripts/mc_cl974_store_restore_drill.py`, on the shipped
`backup.store_restore_drill`, R24 literal in the script. Twelve worlds per
seed: five where live only moved on (healthy, appended, rewritten_after,
born_after, gone_after) and seven faults (copy_row_lost, middle_row_changed,
flipped_restore, missing_from_copy, live_not_copied, stale_whole_file,
live_shrunk). Fixed seeds 1-3: GREEN (`research/cl974/gate_fixed.txt`); the
manifest-only proof passed 15 fault worlds, the ruled-only proof 3
middle_row_changed. Fresh seeds 974 and 20261201: GREEN
(`gate_fresh.txt`). Plant `--plant-manifest-only` (the pre-CL-974 proof): RED
on I2 (`gate_plant_manifest_only.txt`). Plant `--plant-ruled-only` (count +
last-row hash, no prefix): RED on I2, every middle_row_changed
(`gate_plant_ruled_only.txt`).

Scenario check against the research. Silent loss in the copy is covered by
copy_row_lost and missing_from_copy. Corruption on the way back is
flipped_restore. Incomplete selection, PingCAP's "missing ranges", is
live_not_copied. A broken append-only property is middle_row_changed and
live_shrunk. A stale state file is stale_whole_file. Not simulated: a restore
onto a different machine or account, which NIST's "restoration of selected
system functions" reaches. That is G-LOADERS, outside the ruling.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell: nothing is fitted. The
  real-store measurement is two copies, the newest and the oldest kept, which
  is all the copies D: keeps by type. The gate's worlds are synthetic, one
  fault per world, on 3 fixed and 2 fresh seeds.
- Uncounted trials: one design, and the gate scores two alternatives beside
  it: manifest-only and ruled-only.
- Cost differences: 13.6 s and 2.0 GB of transient C: scratch, once a quarter.
- A settled ruling it re-opens: none. 863's monthly drill and its cadence are
  untouched. R-CL368-2 (a nightly drill) stays open. 859's rule that the
  stores never leave the machine is kept: the scratch tree is local and
  temporary.
- An existing module it duplicates: `restore_drill` tests the copy against
  itself. `evidence_snapshot` holds weekly row counts in git, not a restore of
  the nightly copy. `live_stores.lost_stores` owns live loss, which this drill
  counts (gone_since) and does not judge. Checked with
  `tools/capability_inventory.py --check restore_drill`, `"store restore"`,
  `"row count"` and `last_row`.

**Agreement:** all three legs agree the copy must be diffed against live, not
only against itself. The A sources separate integrity from restore. The
simulation shows the old proof passing 15 fault worlds that the drill fails.
Our stores show the drill green with 0 unexplained differences. Where they
DISAGREE: the ruling's last-row hash is weaker than RFC 9162's prefix
consistency, and the gate measures that gap (the ruled-only proof passes
every middle_row_changed). The prefix is built beside the ruled check, not
instead of it. On cadence, no leg supplies evidence; quarterly stands as
ruled.

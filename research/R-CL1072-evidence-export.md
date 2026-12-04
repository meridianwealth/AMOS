# R-CL1072 — an export of the evidence branch Hussain can upload, kept current by the nightly (F58 / CL-1072)

Session A4, worktree wt-A4, 2026-12-04.

- **The row:** vault `05-build/open-items.md` CL-1072, logged by amos-assistant.
- **The ask:** relayed from Hussain's "okay do it" (2026-12-04). The build is an export of
  `evidence/live-stores` beside `evidence_snapshot.py`, plus a tool, run by the nightly.
- **When the tip moves, it writes a dated folder under `C:/dev/AdaptiveApex/exports/` containing:**
  - one zip per data area;
  - `MANIFEST.json`;
  - `SOURCE.txt`;
  - a `CHANGED.txt` naming the areas whose stores moved.
- **It keeps the last few exports, and never writes into the repo or the vault.**
- **Two choices are left to this note:** the trigger and the retention. They are built PROVISIONAL as
  R-CL1072-1.

**Four-step: step 2 of 4**

## 1. Step 1 — each option, broken alone on our stores

### Measured (derived from data, 2026-12-04; `research/measure_cl1072_export_options.py`, output committed as `research/R-CL1072-measure-2026-12-04.txt`)

Measured on the live tree's `evidence/live-stores`, read-only:

- **History:** 117 snapshots, from 2026-10-12 to 2026-12-04. They fall on 32 distinct days of the 54, with
  1 to 9 snapshots on a snapshot day.
- **How often each data area changed (snapshots in which its store sha256 moved, of 117):**

  | Area | Snapshots | Area | Snapshots |
  |---|---|---|---|
  | governance | 82 | alerts | 48 |
  | loop_state | 76 | receipts | 13 |
  | health | 75 | aux | 10 |
  | tester | 64 | compliance | 9 |
  | prospecting | 57 | gate | 2 |
  | forward | 51 | runs | 1 |
  | trials | 49 | cache | 1 |

- **Since 2026-11-17, most snapshot days move only 1 to 6 areas.** Before then, nearly every snapshot moved
  8 to 12.
- **Size:** the tip holds 1,411 MB raw. Zipped per area with `git archive`, a full export is 77.7 MB (timed:
  21 s for all areas). The two largest zips are loop_state at 27.2 MB and health at 21.7 MB.
- **The full export grows.** The hand archive made at about 16:34Z was 74 MB; the same export about three
  hours later was 77.7 MB.
- **Determinism:** two `git archive --format=zip` runs of the same tip and area gave the same sha256
  (31e37fc0...), so an unchanged area's zip is byte-identical between exports.
- **Disk:** C: has 1.7 TB free.
- **Found while measuring (CL-1074, logged and built in this hand):** the `data/aux/` area is in no snapshot
  tree at all. The hand archive silently has 13 zips for 14 areas. An export must read the tree paths the
  manifest records, and must say when an area in the manifest yields no zip.

### Trigger options

- **T-A — the nightly; export when the tip differs from the newest export's recorded tip.** This is the
  assistant's relay of the ask.
  - *Broken:* exports roughly once on every snapshot day, which is 32 of 54 days so far.
  - *Broken:* a day with nine snapshots gives one export, of the evening tip. An upload made mid-day after an
    addendum's snapshot waits for the nightly. That is acceptable for "his copy goes stale at the next
    snapshot", whose cost is staleness in days, not hours.
  - *Broken:* if the nightly fails, no export is written. That is already visible as the nightly's own
    failure, and this option adds a receipt of its own.
- **T-B — at every take (inside the snapshot writer, so at each addendum too).**
  - *Broken:* up to 9 exports a day, about 700 MB a day at the current size.
  - *Broken:* it adds about 21 s and a zip write to every addendum's landing path (`safe_commit` users run
    `take --addendum`), and couples the commit route to an unrelated failure: a full disk would stop a ledger
    commit. That fails the "modular" rule of addendum 411.
- **T-C — weekly only, with the ruled weekly snapshot.**
  - *Broken:* the export would be up to 7 days stale while the branch moves almost daily (82 of 117 snapshots
    move governance). That fails the ask ("kept current").
- **T-D — on demand only (a tool, nobody runs it on a schedule).**
  - *Broken:* this is today's state, the gap the row names: *"nothing refreshes the hand-made archive"*.

### Retention options

- **R-A — keep every export.**
  - *Broken:* 32 exports in 54 days at about 78 MB is about 2.5 GB so far, and growing with the stores.
    1.7 TB free makes that years away, but nothing ever needs an old export: the branch itself is the
    history, and an export is a carrier.
- **R-B — keep the newest 3.**
  - *Broken:* if Hussain uploads less often than every third snapshot day, the export he last uploaded is
    gone. That matters only if CHANGED.txt is read relative to the previous export; see the CHANGED break
    below.
- **R-C — keep the newest 7 (about 550 MB).** Covers one ruled weekly cycle of exports at the current
    cadence.
  - *Broken:* the same as R-B at a longer horizon.
- **R-D — keep by age (14 days).**
  - *Broken:* the count is unbounded on a busy fortnight and zero after a quiet one. A quiet fortnight would
    delete the only export, unless the newest is always kept.

### Breaks that hold for every option

- **Pruning by folder name would delete the hand archive** (`exports/evidence-live-stores_2026-12-04/`), which
  the tool did not write. Pruning must touch only folders carrying the tool's own marker file, and never the
  newest.
- **CHANGED.txt relative to the previous export is wrong whenever Hussain skips one.** An area that changed
  in Tuesday's export and not in Wednesday's is absent from Wednesday's CHANGED.txt, so uploading
  Wednesday's changed zips misses it. Measured shape: since 2026-11-17 most days move different subsets
  (e.g. 2026-11-29: trials only; 2026-11-30: governance, health, tester). What survives a skipped upload is
  a per-area *"last changed in the export of DATE"* line: he uploads every area changed since the date of
  his last upload, whatever he skipped.
- **A manifest area with no tree path yields an empty or failed zip** (the aux case). The export must name
  that area as NOT EXPORTED, never drop it silently.
- **The export directory is outside the repo** (the ask: never the repo or the vault). Its root must come
  from the caller, so tests and copies write to a temp root. A run outside the live tree must refuse, as
  `take` does.

## 2. Step 2 — every source in full text, graded

### Sources used (each read in full text on 2026-12-04)

| Grade | Source | Quoted | What it bears on |
|---|---|---|---|
| A | git-archive documentation, git-scm.com/docs/git-archive (the tool's owner) | *"when a commit ID or tag ID is provided, the commit time as recorded in the referenced commit object is used"* as each file's modification time; *"If one or more paths are specified, only these are included."* It says nothing on reproducibility and nothing on a pathspec matching no file | the zip of a commit carries no wall-clock time. That two runs of the same tip are byte-identical is OUR measurement (step 1), not the page's. That a missing pathspec is an error is also ours (the aux case) |
| A | git-bundle documentation, git-scm.com/docs/git-bundle (the tool's owner). **Argues the other way on the carrier** | *"They can be used to create both incremental and full backups of a repository"*; *"A revision range such as old..new will produce a bundle file that will require the revision old ... to exist for the bundle to be unbundle-able"*; *"it is recommended to use Git tooling for making repository backups"* | a bundle keeps all 117 snapshots' history in one file, which a zip of the tip does not. But the ask is per-area files Hussain UPLOADS TO CHATS, and a chat cannot read a pack. The bundle is the right carrier for an off-machine BACKUP of the branch, which is F104's mechanism (the nightly backup), not this export's |
| B | Ruggiero & Heckathorn, *Data Backup Options*, US-CERT (now CISA), 2012. A government guidance paper: practitioner guidance, not peer-reviewed; sells nothing | *"Keep 3 copies of any important file: 1 primary and 2 backups ... Store 1 copy offsite"* (the 3-2-1 rule, which it cites from Krogh's *The DAM Book*, a practitioner's book sold by its author); *"Rolling backups can silently propagate any corruption or malware in the primary files to the backup files"* | retention. A rolling export that keeps only the newest copies propagates a corrupted store into every kept export within N nights. A longer retention gives a window to notice. The exports are a carrier for upload, not the backup: they sit on the same disk as the branch, so they are not the 3-2-1 offsite copy |

### NOT USED

- The "grandfather-father-son" rotation. It appears only in vendor material (C), and no primary text was read.

### What step 2 changes in step 1

1. **The carrier stays zips.** The bundle is the better BACKUP carrier, which is F104's (CL-1072's row names the off-machine copy as missing, but the ask built is the upload export). It goes in the hand-off as a note for F104, not built here.
2. **Retention gains a reason beyond disk.** The rolling-backup hazard (B) argues for a window longer than the time to notice a corrupted store. Our own record of noticing: the aux hole went unnoticed from 2026-10-29 to 2026-12-04, 36 days. Store-level corruption is watched nightly by the append-only monitor and `store_floor`, which read the live store, not the export. So the export's retention is not the detection window; the branch is the history. That weakens the reason for a long retention: every snapshot stays on the branch, and an export is regenerable from any snapshot commit. **This is the step 1 finding R-A broke on, now with a source.**
3. **Determinism and the missing pathspec are our own measurements (D), not documented.** The tool must check them, not assume them: the export verifies each zip against the manifest's stores, and names an area that yields nothing.

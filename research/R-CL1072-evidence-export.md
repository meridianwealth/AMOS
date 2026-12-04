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

**Four-step: step 1 of 4**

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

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

**Four-step: all four steps done; step 4 results in section 5**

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

## 3. Step 3 — the options refined, and the recommendation

### Where each option stands after steps 1 and 2

- **Trigger:**
  - **T-B is out.** It couples the ledger's commit route to a 21 s zip and a disk, against addendum 411's
    "modular".
  - **T-C is out.** It runs up to 7 days stale against a branch that moves almost daily.
  - **T-D alone is today's gap.**
  - **T-A stands:** the nightly, when the tip differs from the newest export's.
- **Retention:**
  - **R-A is out.** Step 2: the branch is the history, and an export is regenerable from any snapshot commit,
    so keeping every export buys nothing.
  - **R-D is out.** It is unbounded on a busy fortnight and empty after a quiet one.
  - **R-B and R-C stand,** and differ only in N.

### Refinements (no new option: each repairs a break step 1 found in every option)

- **T-A + the tool.** The same function runs from `tools/evidence_export.py` on demand, so an upload after a
  mid-day addendum need not wait for the nightly. That is T-D's tool joined to T-A's schedule, both already
  broken alone above; together they leave neither break.
- **Prune only the tool's own exports.** Every export carries `EXPORT.json` (the tool's marker). Pruning
  removes only marked folders, oldest first, never the newest. The hand archive
  (`evidence-live-stores_2026-12-04/`, unmarked) is never touched.
- **CHANGED.txt reads by date, not against the previous export.** Each export records, per area, a digest of
  its stores' sha256 values (from the manifest, not the zip bytes) and the date of the export in which that
  digest last changed, carried from the previous export's `EXPORT.json`. CHANGED.txt lists every area with
  its last-changed date, the areas that changed since the previous export first. Hussain uploads every area
  whose date is after his last upload, whatever exports he skipped. This repairs the skipped-upload break.
- **An area with no tree path in the snapshot is named NOT EXPORTED** in CHANGED.txt and SOURCE.txt, never
  dropped.
- **The export root is a parameter.** The tool and the nightly pass
  `<parent of the live tree>/exports`, refusing outside the live tree, as `take` does.

### The recommendation: T-A + the tool, and R-C with N = 7 (R-CL1072-1, PROVISIONAL)

1. **The trigger, T-A.** It is the only one that keeps the copy current in days without touching the commit
   route. The tool covers the hour-scale case. From step 1: 32 snapshot days in 54, and one export each.
2. **N = 7, chosen a priori.** One export a snapshot day keeps about a week. That matches the ruled weekly
   snapshot cadence (addendum 665), so a week's exports are always on disk beside the branch. At 78 MB each
   that is about 550 MB against 1.7 TB free.
   - **Not N = 3:** after step 2 nothing NEEDS an old export, but a person comparing two exports by hand (the
     way the hand archive was made and read) has a week, not three days.
   - **Not more than 7:** the branch, not the exports, is the history (step 2). Step 4 tests the choice.
3. **CHANGED.txt by last-changed date.** This is what makes the export usable when uploads are skipped, which
   is the case the ask did not state but the measurement shows matters (step 1).

### Settled rulings it touches (checklist item 6)

- **CL-167 (addendum 665):** the snapshot route, the evidence branch and *"ledger citations point at the
  snapshot"* are unchanged. The export reads the branch and never writes it.
- **"Never write into the repo or the vault"** (the ask) is held by the export root, which sits outside both.

### The pre-registration's form, fixed here before step 4 runs anything

**The gate** is `scripts/mc_cl1072_export_policy.py`. It replays the REAL branch history, read-only and
pinned to a tip named in the pre-registration: per-area digests and dates of all snapshots, the nightly export
at each snapshot day's last snapshot (T-A), and the alternatives T-C (weekly) for staleness.

**Hussain's uploads are drawn per day with probability 1/k, for k in {1, 2, 3, 5, 7}.** That is a priori: the
row gives no cadence. The draws use fixed seeds and a fresh one.

**The invariants:**
- **I1, completeness:** at every upload, the areas the policy's CHANGED reading tells him to upload include
  every area whose digest differs between the export he uploaded last and the one he uploads now.
- **I2, staleness:** the days the export he uploads lags the branch tip. Reported, for T-A against T-C.
- **I3, retention:** under N, the share of uploads at which the export he uploaded last is already pruned.
  Reported, and decisive only if the by-date CHANGED were not adopted.

**The plants:**
- **RED, `--plant previous`:** CHANGED read against the previous export only. I1 must fail at some k >= 2.
- **RED, `--plant weekly`:** the T-C trigger. I2's median lag must exceed T-A's.
- **GREEN, no plant:** I1 holds on every seed at every k.

## 4. Step 4 — pre-registration of the R-CL1072-1 gate (committed before the gate script and before any build)

### What is read

- The live tree's `evidence/live-stores`, read-only, **pinned at 429fb57e355b7b3842fd479a702e10d89173bd5f**
  (117 snapshots; 2026-12-04). The script refuses any other tip unless one is given by name.
- Per snapshot: its `taken_on` date, and per data area (the folder under `data/`) a digest. The digest is the
  sha256 of the sorted `path:sha256` lines of that area's manifest stores.

### Exports under each trigger

- **T-A:** one export at the last snapshot of each snapshot day.
- **T-C:** one export at the last snapshot on or before each 7th day from the first snapshot's date.

### Uploads

- Each calendar day from the first export's date to the pinned tip's date, Hussain uploads with probability
  1/k, for k in {1, 2, 3, 5, 7}. The first export is always uploaded whole, which is his starting copy.
- On an upload day he uploads from the newest export on or before that day.

### Seeds

- Fixed: **1072** and **20261204**.
- Fresh: drawn at run time by the script from `os.urandom`, and recorded in its output.

### Invariants (each per seed and per k)

- **I1, completeness (decides).** At every upload after the first, let U be the areas the CHANGED reading
  names. Let D be the areas whose digest differs between the export of his previous upload and the export
  he uploads now. I1 holds when D ⊆ U at every upload.
  - **By-date reading (GREEN):** U = the areas whose last-changed export date is after his previous upload's
    export date.
  - **Previous-export reading (plant `previous`):** U = the areas whose digest differs between this export
    and the export immediately before it.
- **I2, staleness (decides between T-A and T-C).** The median, over upload days, of the days between the
  export he uploads and the newest snapshot on or before that day. With `--plant weekly`, T-C's median must
  exceed T-A's.
- **I3, retention (reported).** With N = 7 marked exports kept, the share of uploads after the first at which
  his previous upload's export has already been pruned.

### Verdicts, fixed now

- **PASS:**
  - the unplanted run holds I1 on every seed at every k;
  - `--plant previous` fails I1 on at least one seed at some k >= 2;
  - `--plant weekly` shows T-C's median lag above T-A's on every seed.
- **FAIL:** the unplanted run breaks I1 anywhere. Then the by-date reading is withdrawn and step 3 is redone,
  not repaired in place.
- **VOID:** a plant does not fail, which means the gate cannot see the fault. The gate is then rebuilt and
  re-registered.

### Materiality

- I1 is all-or-nothing: one missed area means a chat works from a stale store.
- I2 matters at one day or more, the export cadence.
- I3 is reported only. N = 7 is not re-decided by this gate unless I1 fails, because under the by-date reading
  no upload needs an old export (step 3).

## 5. Step 4 — results, against the pre-registration at d54a2b9b, gate 41d79e70

**Simulation leg:** scripts/mc_cl1072_export_policy.py

Each run's whole output was committed under `research/cl1072/`. All three were run once, at the pinned tip
429fb57e (117 snapshots, 2026-10-12 .. 2026-12-04).

| Run | Seeds (fresh) | Result |
|---|---|---|
| unplanted (`run_none.txt`) | 1072, 20261204, 1550180635 | **I1 held in all 15 seed×k cells.** I2 median lag 0 days in every cell. I3 pruned share 0 to 0.667 (k = 7 on seed 20261204, 3 uploads) |
| `--plant previous` (`run_previous.txt`) | 1072, 20261204, 2033980510 | **I1 failed in 11 of 15 cells, with 1 to 5 missed uploads a cell.** It failed at every k >= 2 on at least one seed, and never at k = 1 |
| `--plant weekly` (`run_weekly.txt`) | 1072, 20261204, 1763180847 | **T-C's median lag exceeded T-A's in every cell** (T-C at least 2 days, T-A 0) |

**Verdict, by the pre-registered rule: PASS.** The GREEN twin held everywhere, and both RED plants failed as
registered. R-CL1072-1 stands as recommended in step 3 (T-A plus the tool, N = 7, CHANGED by last-changed
date), PROVISIONAL.

**What the results add.**

- **I3 is material for the plant and not for the recommendation.** Under the previous-export reading, an
  upload a week or more apart would need an export N = 7 has already pruned (up to two thirds of uploads at
  k = 7). Under the by-date reading no upload reads an old export, so N = 7 is a convenience, not a
  dependency.
- **The `previous` plant never failed at k = 1.** Daily uploads skip nothing, which is why the ask's own
  wording ("changed since the last export") would have looked right in a test with daily uploads.

## 6. The drill's sections for the build (FIX_DRILL steps 2-15)

**Route.**
- The claim, with its file and quote. Vault `05-build/open-items.md` CL-1072: *"nothing refreshes the
  hand-made archive Hussain uploads, so his copy goes stale at the next snapshot"*.
- Step 5 (the store that records what happened) answered: the branch's tip moved from d901d632 (the hand
  archive's SOURCE.txt) to 429fb57e within the same afternoon.
- Clause (b) holds: nothing in the code repeats the hand archive. `tools/capability_inventory.py --check
  export` and `--check "evidence snapshot"` find no exporter.

**Differential.**
- **(a) No exporter exists (an unbuilt intent).**
- **(b) An exporter exists but is not scheduled.** Refuted by the inventory and by a Glob for
  `*export*` under `adaptive_apex/governance` and `tools/` (2026-12-04).
- **(c) The need is the off-machine backup only (F104's mechanism).** Separated in step 2: the ask is an
  UPLOAD carrier per area. The bundle backup is routed to F104.

**Gap.**
- **Missing:** a scheduled, idempotent export of the branch tip, per data area, readable by a chat, with what
  changed since any earlier upload.
- **Today:** a one-off hand archive that is stale at the next snapshot, and silently short an area (aux,
  CL-1074).

**Classification.**
- A governance tool that reads the evidence branch and writes outside the repo and the vault.
- No money, order, universe, compliance, amendment or ruled number.
- Its two design choices are self-resolved as R-CL1072-1 PROVISIONAL, under the provisional-build rule (only
  a live act would wait; there is none).

**Pre-mortem.**
- **A disk filling.** Bounded by N = 7 at about 78 MB, and growing slowly.
- **An export written half.** Written into a temp folder beside the final one and renamed whole.
- **The nightly running from a release outside the live tree.** The export refuses unless the repo is the live
  tree, and the nightly already gates its snapshot on `is_live_tree`.
- **Pruning a person's folder.** Only marked folders are pruned.

**Reconciliation.**
- **The code:** no exporter.
- **The vault and the ask:** an export kept current.
- **The research:** carriers by need. Zips for reading, bundles for backup.
- **Why they disagree:** an unbuilt intent.
- **The reconciled picture:** zips here, the bundle for F104.

**Agreement:** The three legs agree on the trigger and on the CHANGED reading:
- the measured history moves almost daily and in shifting subsets;
- the sources say a carrier for reading is not the backup;
- the replay shows the by-date reading complete at every upload cadence and the ask's literal reading
  incomplete whenever an upload is skipped.

They disagree on retention. Step 2's rolling-backup source argues for a longer window, and the replay shows
the window is not load-bearing under the by-date reading. N = 7 is kept a priori, and the branch, not the
exports, is the history.

## 7. Step 4 — pre-registration again, naming its gate (written after section 5's run, before any re-run)

**Why again:** `tools/ask_readiness.py` read G1: *"the pre-registration (d54a2b9b) names no gate script"*.
That is true. Section 4 fixed every invariant, plant and verdict, but named the gate only in step 3's form.
Section 4 and section 5 stand as written, and are not repaired in place. This section re-registers the same
test with its gate pinned. The run under it is the run of record.

- **Gate:** scripts/mc_cl1072_export_policy.py, at blob b7b43be5c43156b2c3c047cfdc9b9f1850568dbf (committed alone at 41d79e70, after d54a2b9b). It
  is unchanged since.
- **Read:** the live tree's evidence/live-stores, pinned at 429fb57e355b7b3842fd479a702e10d89173bd5f, the
  gate's PINNED_TIP.
- **Seeds:** 1072 and 20261204 fixed, plus a fresh one drawn by the gate and recorded.
- **Invariants:** I1, I2 and I3 exactly as section 4 states them.
- **Plants:** `--plant previous` and `--plant weekly`, exactly as section 4 states them.
- **Verdicts:** PASS, FAIL and VOID exactly as section 4 states them.
- **What the run of section 5 tells this one:** that run is known, so this re-run cannot be blind to its
  result. What it can still show is that the verdict holds on a FRESH seed. A fresh-seed failure of I1 in the
  unplanted run is a FAIL, whatever section 5 read.

## 8. Step 4 — results of record, against the pre-registration of section 7 (bef34b77), gate 41d79e70

Every run's whole output was committed under `research/cl1072/rerun_*.txt`. All were run once, at the pinned
tip 429fb57e.

| Run | Fresh seed | Result |
|---|---|---|
| unplanted | 2799991089 | **I1 held in all 15 seed×k cells.** Max I3 pruned share 0.667 |
| `--plant previous` | 16577739 | **I1 failed in 11 of 15 cells,** at k in {2, 3, 5, 7} |
| `--plant weekly` | 3413877612 | **T-C's median lag exceeded T-A's in every cell** |

**Verdict: PASS, on the fresh seeds as on section 5's.** R-CL1072-1 stands PROVISIONAL as step 3 recommends.

## 9. Step 4 — pre-registration of record, with a gate committed alone after it

**Why a third time:** `tools/ask_readiness.py` read G1 on section 7: *"the test has no gate of its own
committed alone after it"*. Section 7 pinned the gate committed at 41d79e70, which came BEFORE it. Sections 4,
5, 7 and 8 stand as written.

- **The gate of record:** scripts/mc_cl1072_export_policy.py, committed ALONE in the commit that follows this
  one. Its only change from blob b7b43be5 is its `PREREG` line, which will name this section. Its logic,
  `R24`, `PINNED_TIP`, `KS` and `RETAIN` are unchanged.
- **Read:** evidence/live-stores pinned at 429fb57e355b7b3842fd479a702e10d89173bd5f.
- **Seeds:** 1072 and 20261204 fixed, plus one fresh, drawn and recorded.
- **Invariants:** I1, I2 and I3 as section 4 states them.
- **Plants:** `--plant previous` and `--plant weekly`.
- **Verdicts:** PASS, FAIL and VOID as section 4 states them.
- **The run of record** is the next run after the gate's commit, written whole to
  `research/cl1072/record_*.txt`. A fresh-seed I1 failure in the unplanted run is a FAIL, whatever sections 5
  and 8 read.

## 10. Step 4 — results of record, against the pre-registration of section 9 (aad3cea4), gate 9b85ac48

Every run's whole output was committed under `research/cl1072/record_*.txt`. All were run once, at the pinned
tip 429fb57e.

| Run | Fresh seed | Result |
|---|---|---|
| unplanted | 1912472179 | **I1 held in all 15 seed×k cells** |
| `--plant previous` | 1336878574 | **I1 failed in 11 of 15 cells,** at k in {2, 3, 5, 7} |
| `--plant weekly` | 2592706538 | **T-C's median lag exceeded T-A's in every cell** |

**Verdict: PASS.** R-CL1072-1 stands PROVISIONAL as step 3 recommends:
- the trigger is the nightly when the tip moved, plus the tool;
- the newest 7 marked exports are kept;
- CHANGED.txt is read by last-changed date.

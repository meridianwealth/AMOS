# F58 third fold — CL-636 (live stores born after the untrack act sit unignored) and CL-637 (the generator adds a line on a CRLF copy) (2026-11-12, session A4, worktree wt-A4)

Sections 1 to 5 were written BEFORE the gate `scripts/mc_cl636_ignore_at_birth.py`
first ran. Section 6 onward is what running it found.

## 1. Route (R4, the claim with its file and quote)

**CL-636.** The claim: *"Twenty-five live stores the class table says leave git
are untracked and NOT ignored in the live tree, so a plain git clean -fd deletes
them"* (vault `05-build/open-items.md`, row CL-636).
- Step 1, our own cached data: `live_stores.drift` on the live tree, run
  2026-11-12 at HEAD b7a988a3, reads **exposed 154** (not 25: the row was
  measured 2026-11-11), unclassified 103, stays_uncommitted 15.
- Step 2, the failing thing's own docstring: `adaptive_apex/governance/live_stores.py`
  `drift` says *"exposed: a class that LEAVES git, untracked and not ignored:
  `tools/evidence_snapshot.py gitignore --write` takes it into the block"*. The
  mechanism is a person running a tool.
- Step 3, the provenance and its scope: `research/R-CL237-CL240-live-store-drift-and-floor-lock.md`
  §6 declares the gap: *"B has a lag. A store born tonight is exposed to `clean
  -fd` and `stash -u` until a session runs `tools/evidence_snapshot.py gitignore
  --write`; the receipt names it the next night. The nightly does NOT write
  `.gitignore` itself: a tracked file written by a daemon is the CL-167 hazard
  in a new place."* Under R4 clause (c), a declared gap explains the absence of
  a mechanism, NEVER the value: the lag was argued as "one night", and the
  measured value is four weeks and growing.
- Step 5, the store that records what happened: `data/health/work_orders.jsonl`
  carries **WO-2026-10-15-0002**, finding `F-MECH-ARCHITECTURE-ARCH.live_store_drift`,
  OPEN since 2026-10-15, persistence escalated. The receipt has named the
  exposure on every night since. **The defect claim survives: the detector
  works, and the act it waits on has no actor.**

**CL-637.** The claim: *"splice_gitignore strips one LF after the end marker
and keeps the CR LF"*. Step 2 answered it: the code read
`tail = tail[1:] if tail.startswith("\n") else tail`. Reproduced on the live
`.gitignore` (287 lines, all CRLF): after the end marker the bytes read
`'\r\n\r\n# F09'`; after one splice, `'\n\r\n\r\n# F09'` (one blank line
added) and the 181-path block re-written in LF (185 bytes shorter, every block
line's ending changed). A second splice adds nothing, so the growth is one line
per regeneration FROM A FRESH CRLF CHECKOUT, which is every regeneration in a
worktree. The row's "every regeneration" holds in practice.

## 2. Differential (at least two candidate gaps)

For CL-636:
1. **The generator lists paths, so any store born later is outside it until a
   person regenerates** — the tooling gap. Separating evidence: of the 154,
   134 sit under three directories one writer owns (`promotion_runs/`,
   `shared_watch/`, `release_inventory/`), all born under NEW NAMES each run,
   which no path list can ever hold.
2. **The exposure is a classification gap** (the stores are unclassified, so
   nothing may ignore them). Refuted by measurement: all 154 are classified, by
   rule or by the after-census layer, into classes that leave git. The 103
   unclassified are a separate condition, named and not ignored by design.
3. **The detector is broken** (the receipt does not reach anyone). Refuted:
   the receipt reached a work order on 2026-10-15; what is missing is the act.

For CL-637:
1. The strip tests a bare LF (the row's reading), confirmed by step 2.
2. The block's line ending is wrong (LF in a CRLF file). Also true, found by
   reproducing: the same splice rewrote every block line's ending. Both are
   fixed. Neither is visible to git under `core.autocrlf=true`, which is why
   the refusal check (line membership) could not see either.

## 3. Gap (R3)

**What is missing:** a mechanism that ignores a live store at or near its birth
without a person running a tool. **What the system does today:** it names the
store every night in `ARCH.live_store_drift`, files a work order that nobody
acts on, and leaves the store deletable by `git clean -fd` and `git stash -u`
for as long as nobody acts. The evidence ledgers among them include the
promotion chain (`data/governance/promotion_acts.jsonl`), the shell-law refusal
record the sanction ladder acts on, the close queue and the gate verdicts.

**What the mechanism does that the check does not require:** (a) a directory
one writer owns is ignored at the store's BIRTH by one pattern line, which no
nightly can match; (b) the nightly's net covers every leaving store on disk,
not only the ones the row lists; (c) a store later classified to stay in git
is DROPPED from the local exclude at the next night, so the net never hides a
fixture; (d) the generator's refusal now compares the bytes outside the block
and not just line membership, so the next CL-637 is refused rather than
committed.

## 4. Classification (the delegation interval)

No HALT class. Not money, not a venue order, not the universe or compliance,
not a §51 or §46.3 amendment, not an append-only rewrite, not an external send,
and no new number enters a decision path. The one judgement this build takes
for itself is **R-CL636-1** below, a reading of CL-237's own limit, which is
reported to amos-assistant as a provisional with its break test (section 5).

**R-CL636-1 (self-resolved, PROVISIONAL):** CL-237's limit forbade the nightly
writing `.gitignore` because *"a tracked file written by a daemon is the CL-167
hazard in a new place"*. git's local exclude file, `info/exclude` under the
common git directory, is not tracked and is never committed. The reading is
that the limit's own reason does not reach it, so the nightly may write it.
The committed block stays the reviewed record; the local exclude is the
night's net beneath it. If it is ruled the other way, `nightly_drift` stops
calling `write_local_exclude` by one line, and the prefix lines (which need no
ruling: they are the FAMILIES mechanism of CL-253, applied to directories the
after-census table already assigns to one writer) still protect 134 of the 154.

## 5. Pre-mortem and pre-registration

**Pre-mortem — assume this failed in a month. Why?**
- The exclude hid a FIXTURE: a path classified as leaving, then reclassified W,
  stays ignored, and the W file is never committed. Guarded: the writer keeps
  only paths that classify as leaving, every night (K4).
- The release's nightly could not reach the live tree's git dir: the nightly
  runs from a release with no `.git`. Guarded: both entry points resolve the
  release to its live tree (`live_tree._live_tree_of`), and a worktree is
  refused outright, because the file is shared.
- A prefix line ignored a fixture under it. Guarded by the table (a test refuses
  an exact entry under a leaving prefix that stays) and by K1 on real paths.
- A person runs `git clean -x` or `git stash --all`. Not addressed, and cannot
  be by any ignore file: both delete ignored files. They stay forbidden by the
  standing rule (CL-167), detected by the floors and the snapshots.
- git on another version stops reading the common dir's exclude from a
  worktree. Measured on this machine's git (section 6); re-measured by the gate
  on every run.

**Graded sources.**

| Grade | Source | What it says, and how it is used |
|---|---|---|
| A | git documentation, *gitignore(5)* | *"Patterns which are specific to a particular repository but which do not need to be shared with other related repositories ... should go into the $GIT_DIR/info/exclude file."* The file is one of git's standard ignore sources. Decides that the exclude is a supported place, not a trick. |
| A | git documentation, *git-clean(1)* | *"-x Don't use the standard ignore rules (see gitignore(5))"*: without `-x`, `clean -fd` honours every standard source, the exclude included. Decides that the net protects against the act the row names. |
| A | git documentation, *gitrepository-layout(5)* | `info/exclude` lives in the common directory, so linked worktrees read the one file. Decides that only the live tree may write it. |
| A | git documentation, *gitattributes(5)* / `core.autocrlf` | A CRLF working copy is normalised to LF in the index, so a line-ending change is invisible to `git diff` and to a line-membership check. Explains why CL-637 went unseen. |
| B | git mailing list, the "precious files" proposals (carried from `research/R-F58-live-stores-build.md` §2; open-source maintainers, nothing sold) | **The opposing view:** ignored files are EXPENDABLE in git's model, and `clean -x` and `stash --all` delete them. Shapes the limit: the net is protection against `clean -fd` and `stash -u` only. |
| B | the CL-237 note §6 (our own prior design argument) | **Argues the other way on writing:** a daemon must not write `.gitignore`. Shapes the design: the net is written into an untracked file only. |

**Pre-registered criteria (K1 to K5), fixed before the gate's first run.** The
replay is DETERMINISTIC over our own birth history, so K1 and K2 have no
sampling noise to test against; the planted worlds of K3 and K4 are seeded and
scored as all-or-nothing.
- **K1 zero collateral:** the prefix lines, judged by real `git check-ignore`
  in a throwaway repository, ignore **0** of every F or W path the tree has
  ever held (tracked at HEAD, born in history, untracked on disk).
- **K2 protection:** over every leaving-class birth since the untrack act
  (2026-10-12), the adopted design (prefix lines + nightly exclude) leaves
  **0** stores exposed longer than one night, and its exposed file-days are
  strictly fewer than HEAD's (the committed block, regenerated only when a
  person did). If K2 fails, the design is not adopted.
- **K3 the splice:** over 200 seeded random `.gitignore` texts per seed (hand
  lines, CRLF, LF and mixed, block present or absent, blank lines before and
  after), **200 of 200**: the bytes outside the block are identical, a second
  splice changes nothing, and the block carries the copy's own line ending.
- **K4 the writer:** on seeded planted repositories, a leaving store born after
  the block survives a real `git clean -fd`, a W file born beside it is never
  written into the exclude, the exclude's hand lines are byte-identical, and a
  second write changes nothing.
- **K5 the plants:** `--plant-lf-strip` (the old strip) breaks K3;
  `--plant-no-prefix` breaks K2's at-birth share; `--plant-takes-staying` (the
  class filter removed) breaks K4. Each must read RED, and the healthy run GREEN.

Fixed seeds 636 and 637 (a priori: the row ids), plus one fresh seed.

## 6. What running the gate found (2026-11-12; the record is under the CL-636 folder in `artifacts/`)

**Measured on this tree** (derived from data: the live tree's own births since
the untrack act, every `.gitignore` commit, and `git check-ignore` on each), at
HEAD b7a988a3 with this build's code, `--on 2026-11-12`, seeds 636, 637 and the
fresh seed 90417:

| | HEAD's design (the committed block, regenerated by hand) | adopted (prefix lines + nightly local exclude) |
|---|---|---|
| leaving-class births since 2026-10-12 | 3,782 | 3,782 |
| exposed now | **154** | 0 after the first night |
| exposed file-days | **340** | 32 |
| longest exposure | **15 days** | 1 night |
| births under a leaving prefix, protected at birth | not by design | **188 of 188** |
| F or W paths ignored by the new lines (K1) | — | **0 of 607** |

K3: 200 of 200 random texts per seed keep every byte outside the block, on
CRLF, LF and mixed copies, with the block present and absent. K4: 4 of 4
planted repositories per seed keep the store through a real `git clean -fd`,
drop a staying path that sat in the exclude, keep the hand bytes and write the
same bytes twice. **GREEN, 6 of 6**, on the fixed seeds and the fresh seed.

The plants, each RED as pre-registered: `--plant-no-prefix` fails K2b only;
`--plant-takes-staying` fails K4 only ("a staying path kept in the exclude", on
every world); `--plant-lf-strip` fails K3 (94 and 110 of 200 texts) **and K4**,
because the writer's own byte refusal fires on a CRLF exclude. That is the
refusal working, not a second fault. The gate first CRASHED on it, and now
records a refusal as a RED world.

**Corrected before the record, found by running:** the first form of the HEAD
replay counted a store as protected if ANY `.gitignore` version had ever
ignored it. A May version ignored all of `data/`, so HEAD read 0 exposed
file-days and K2c read RED for the wrong reason. A version protects a store
only on the days it is in force. That first record was the session's own and
was never written.

**Corrected in the row:** CL-636 says "twenty-five" (measured 2026-11-11), and
section 1 above says the lag runs "four weeks". Twenty-five was the state the
day before; it is 154 now. Four weeks is the age of the work order. The longest
any one store has sat exposed is 15 days, because most of these stores are
younger than the work order.

## 7. Reconciliation

- **Code** (what runs): the nightly read `drift` and named the exposure; the
  generator ran only by hand; `splice_gitignore` stripped a bare LF.
- **Vault** (what was ruled): CL-167 (addendum 665) takes these classes out of
  git and keeps them on disk; CL-237 (addendum 715, ratified) adopted design B,
  regenerate plus a nightly receipt, with the declared one-night lag.
- **Research** (what is known): git reads `info/exclude` as a standard ignore
  source in every worktree; `clean -fd` and `stash -u` honour it; `clean -x` and
  `stash --all` do not, whatever ignores the file.
- **Where they disagree, and why:** the vault's B assumed a person acts on the
  receipt the next day, and the code never acted. That is an UNBUILT INTENT, the
  second of addendum 411's three causes. The lag was argued as one night and
  measured as fifteen days. CL-237 dropped design D (directories holding only
  live stores) because `data/` directories are mixed. The prefix lines are not
  D: they take only the directories the after-census table ALREADY assigns
  whole to one writer, so the table, not a survey of the disk, carries the zero
  collateral, and K1 confirms it on 607 real paths.

**Agreement:** the three legs agree that a store is exposed until something
ignores it, and that `info/exclude` is a standard ignore source honoured by the
acts the row names (the A sources and the scratch reproduction). They agree
that prefix lines carry zero collateral (the table, a test and K1 on 607 paths).
They DISAGREE with the vault's premise that a named exposure gets acted on
within a night: the work order and the 15-day measurement refute it, and that
disagreement is the gap this build closes.

## 8. Break test (before adopting)

- **Reused holdout / hindsight labels / small N per cell / uncounted trials:**
  none apply; no statistic is fitted, and the replay is the whole population of
  births.
- **Cost differences:** none; no cost enters.
- **A settled ruling it re-opens:** CL-237's limit, *"the nightly does NOT write
  `.gitignore`"*. It is not re-opened: `.gitignore` is still written only by a
  person through the tool. The reading that the limit's reason does not reach an
  untracked file is R-CL636-1, carried as a provisional.
- **An existing module it duplicates:** `tools/capability_inventory.py --check`
  for exclude and gitignore returns `live_stores`' own generator only. The
  writer reuses the same block, splice, drift and class table; nothing is a
  second implementation.
- **What breaks:** `git clean -x` and `git stash --all` still delete every
  ignored store. Unchanged, and forbidden by the standing rule. A fresh clone
  has no local exclude until its first night; nothing but the live tree runs
  the nightly.

## 9. Honest limits

- The net is one night wide for a store born outside a leaving prefix. A store
  born at 09:00 is exposed until that night's run.
- The 103 UNCLASSIFIED files stay exposed and named. Ignoring one would be
  classifying it, which is a person's act by this module's own rule.
- The committed `.gitignore` still lags. It is regenerated when a session runs
  the tool, and the local exclude carries the difference meanwhile. The
  receipt's detail says how many the exclude added each night.

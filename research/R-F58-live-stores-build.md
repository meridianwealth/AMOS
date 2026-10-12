# F58 / CL-167 — building the ruled live-store route: what the ruling's evidence did not cover, and what the build does about it (2026-10-12)

Status: BUILD RESEARCH. The ruling is GIVEN (Hussain, 2026-10-12, *"yes"*;
dated note under ledger addendum 665) on `research/R-CL167-live-stores.md`.
This note re-asks nothing it settled. It records what the build found by
re-reading the code, the primary git documentation and a second break test,
and how each finding changed the design before anything was implemented.

## 1. Reconciling the three sources

| Source | Says | Where it was missing something |
|---|---|---|
| Code (HEAD 8fee97b) | `AppendOnlyMonitor.check_and_update` returns `"SKIPPED"` when the store is missing; its baseline `data/health/append_only_snapshots.json` is tracked; `ledger_stage.evidence_not_in_commit` deliberately does not "refuse a git-ignored file"; `citation_check.path_states` judges `.py` spans only | A deleted store reads as nothing wrong; an untracked store's citation would pass SILENTLY — the ruling's "citations point at the snapshot" has no mechanism at all |
| Vault / ledger (the 665 note) | Owed as one row: snapshot committer, stager route, untrack act, monitor baseline out of git and extended to D/E, the rule extended to forbid `stash --all`, `clean -x` and branch switches | It names branch switches as DELETING a store. Measured below: switching to an OLDER tree REWINDS it silently — a different and more common harm |
| Research note (2026-10-09) | Untracked stores survive stash/checkout/reset; `-a` and `-x` delete them; detection alone does not stop re-run work | It tested a switch to a branch WITHOUT `data/` only. It did not test checkout / reset / restore / revert onto a pre-untrack tree, nor a snapshot tree at the stores' own paths |

**Why they disagree:** the research note's break test ran before any store had
been untracked, so it could not see what git does to an IGNORED file that an
older commit still TRACKS. Nothing is stale and nothing was overturned; the
gap is a scenario the original test did not reach.

## 2. Graded sources

| Grade | Source | Finding used |
|---|---|---|
| A | git-checkout documentation, `--overwrite-ignore` (fetched 2026-10-12) | *"Silently overwrite ignored files when switching branches. This is the default behavior. Use --no-overwrite-ignore to abort the operation when the new branch contains ignored files."* `git help -c` lists no configuration key for it, so it cannot be turned off for the tree. |
| A | git-update-ref documentation (fetched 2026-10-12) | *"updates the master branch head to <new-oid> only if its current value is <old-oid>"*; *"each individual <ref> is updated or deleted atomically"* — the snapshot committer's compare-and-swap |
| A | git-clean documentation (fetched 2026-10-12) | *"Normally, only files unknown to Git are removed, but if the -x option is specified, ignored files are also removed."* |
| A | gitignore documentation (fetched 2026-10-12) | *"Files already tracked by Git are not affected"*; *"To stop tracking a file that is currently tracked, use git rm --cached"* |
| B | git mailing list, the "precious files" proposals (search summary 2026-10-12; the lore thread itself returned 403, so CITED AND NOT QUOTED) | Argues the OTHER WAY: git's model treats ignored files as EXPENDABLE, and a class of "precious" ignored files has been proposed and not adopted. Protecting live data by ignoring it works against git's design. It shapes the build — the residual guard exists because of it — and decides nothing on its own. |
| A | Klein et al. 2014; Zittrain, Albert & Lessig 2014, reference rot (graded A in `research/R-F45-citation-artifacts-path.md`) | A citation survives only where every reader can reach the material: a bare path to an untracked store is in no clone, so the citation must name the snapshot |

Not fetched this session: Kleppmann (DDIA ch. 11) and 12-factor are the
original note's sources, graded there; nothing here leans on them.

## 3. Measured on our own stores (derived from data, 2026-10-12)

- **Census re-measured**, not inherited: 604 tracked files under `data/`, the
  same class for every file as `artifacts/cl167_2026-10-09/dispositions.json`,
  none unclassified, none added or gone; 151 leave git (R 16, M 31, L 16,
  S 26, K 3, D 22, E 37).
- **Prefix shape of every D/E `.jsonl` across its committed history**
  (`git log` per store, up to 40 versions each): 57 of 57 stores strict
  prefix-extensions in every step, and all 58 extend HEAD on disk today. The
  one apparent shrink, `data/loop_state/bg_regime_proposals.jsonl` at
  `8482b47`, is a commit that DELETED the tracked store by accident while
  reverting a peer (restored by `1cbeee9`) — an instance of the hazard, not a
  writer compacting. So extending the monitor's prefix rule to every D/E
  store carries **0 false alarms on the record**.
- **Widest row per guarded store** (for the floor's tail window): 95 to 1,239
  bytes for five stores, but `bg_failures.jsonl` 9,293, `bg_passes.jsonl`
  3,890, `tester/loop_progress.jsonl` 3,929. The first draft's 4 KiB window
  was justified by a claim that every row was "well under 4 KiB"; measured
  false before use, widened to 64 KiB (at least seven widest rows).
- **Unlocked concurrent appends lose rows on Windows**: six threads, separate
  `"a"` handles, 2 of 40 runs lost a row. The gate's racers append under a
  lock for that reason, as the estate's writers do (CL-100).

## 4. Break test and simulation (`scripts/mc_f58_live_stores.py`)

First, a plain break test in throwaway repos (store ignored after the
untrack act, 30 rows live, the pre-untrack commit holding 10):

| operation | rows after | |
|---|---|---|
| `stash`, `stash -u`, `checkout -- .`, `reset --hard HEAD`, `clean -fd` | 30 | survives — the ruling's premise, reproduced |
| `stash --all`, `clean -fdx` | deleted | as the original note found |
| `checkout <pre-untrack sha>`, `switch old-branch`, `reset --hard <pre>`, `restore --source <pre>`, `checkout <pre> -- data/` | **10** | **silent rewind — not in the original note** |
| `revert` of the untrack commit | **10** | silent rewind |
| `switch old-branch`, then back | **deleted** | |
| `switch --no-overwrite-ignore old-branch` | 30 | git aborts |
| switch to an evidence branch holding the snapshot AT THE STORE'S PATH | 1, then deleted on return | **the naive evidence-branch layout destroys the store** |
| the same, snapshot under a `live-stores/` prefix | 30, 30 | harmless |
| 8 racers `update-ref` from one old value | 1 landed, 7 refused | the CAS holds |
| `rm --cached` under a live appender | 119 written, 119 on disk | no loss |

Then the gate, which runs the REAL modules end to end: seven invariants
(I1–I7) over seeded worlds, each run twice on fixed seeds 167 and 58 plus a
fresh seed; five consecutive unplanted runs GREEN, and **all six plants RED,
each on the one invariant it re-breaks**: the tracked baseline (the estate's
monitor before F58), the missing store read as SKIPPED, the same-path
layout, a guard that always allows, a floor that is lowered on a shrink, and
a snapshot that keeps a torn row.

The gate found two defects in itself before it was trusted: its first I7
asserted nothing about lost captures (five of six racers were no-ops, which
proved no corruption and no completeness), and when strengthened it read RED
on seed 167 from a row that never reached the FILE (the unlocked-append
measurement above). Both were fixed in the gate, and the claim was narrowed
to what the file holds.

## 5. What was built, and what each part does that the ruling's words do not require

1. **`adaptive_apex/governance/live_stores.py`** — the ruled classes, ported
   from the census script, held equal to it by a test. Beyond the ruling: a
   path no rule claims is refused at commit rather than defaulted, and the D/E
   set is read from what is ON DISK, so a store born later is snapshotted and
   watched without a list being edited.
2. **`adaptive_apex/governance/evidence_snapshot.py`** — plumbing onto
   `evidence/live-stores`, an orphan history, a private index, CAS. Beyond the
   ruling: the `live-stores/` prefix (measured above), a consistent cut at the
   last complete row, per-store capture dates, and reachability, so a foreign
   commit cannot pass as evidence.
3. **`adaptive_apex/governance/ledger_stage.py` `snapshot_citations`**, wired
   into `tools/safe_commit.py` — the caller's own addendum citing a D/E store
   without an `evidence@<commit>` token whose snapshot holds it is refused;
   a peer's is named; existing addenda are never re-judged.
4. **`safe_commit --untrack`** — the act, through the one route, with the
   converse refusal: no commit can carry a live store back in.
5. **`AppendOnlyMonitor`** — the estate default's baseline under git's common
   directory, seeded once from the old copy; a missing store with a baseline
   is RED; the nightly reads every D/E `.jsonl` on disk.
6. **`adaptive_apex/governance/store_floor.py` + the guard in
   `scripts/daemon_manager.py`** — NOT in the ruling's list. It is built
   because the ruling's own evidence says *"Detection does not prevent re-run
   work"*, and because the residual operations also delete the pid files, so
   the 5-minute `ensure` would kill the running loop as a ghost and start it
   fresh into the redo. The guard refuses a loop whose DEDUP store went
   backwards (against an out-of-tree floor or the newest snapshot) and stops
   one that is running; a stopped loop is exactly what the existing P0
   `DAEMON NOT RUNNING` alert raises. It fails open when it cannot read its
   own record.

## 6. Rulings this build needed, resolved here (self-resolved, PROVISIONAL)

- **R-F58-1 — the evidence branch's layout** is the `live-stores/` prefix, not
  the stores' own paths. Basis: the break test (the own-path layout rewound
  then deleted a store on a switch) and the A source quoted in §2. The ruling
  says "a separate evidence branch" and is silent on layout.
- **R-F58-2 — the restart guard** stops and refuses only the three research
  loops (`creation`, `tester`, `fabric`) on the dedup stores whose writer the
  CL-167 research read in code. NOT the notifier (refusing it would silence
  the P0 that reports the others), NOT the executor (F52's nonce journal
  already makes it at-most-once). An availability decision on research loops
  only; the money path is untouched.
- **R-F58-3 — the citation form** is `evidence@<commit>` or
  `evidence@<commit>:data/<path>`, refused only for the caller's own carried
  text.

## 7. Honest limits

- **None of the residual operations can be PREVENTED.** git has no
  pre-checkout hook and no configuration for `--overwrite-ignore`. They are
  forbidden by the standing rule, DETECTED (floor, monitor, guard) and
  RECOVERABLE to the newest snapshot; rows written after that snapshot and
  before the operation are lost.
- The floor file is written by several processes (the scheduled `ensure`,
  the nightly, a session's `status`). The last writer wins; a stale writer can
  LOWER a floor to an older reading, which weakens detection and never raises
  a false alarm.
- Whole-file `.json` members of D/E (three files) are snapshotted but not
  prefix-checked: they are rewritten whole by design.
- The guard is O(1) per store per call except the snapshot row count, which
  reads each guarded store once (kc4_pool, 168,553 rows: 0.05 s measured).
- A worktree or a fresh clone no longer carries the live stores. Tests that
  read real stores read this tree's disk, as before; in a worktree they find
  the stores absent, which is arguably correct (they used to read stale HEAD
  copies silently).
- The evidence branch is not pushed. Publishing it is an outward act and a
  person's.

**Agreement:** the three legs agree on the design and disagree on one premise.
The A sources and the break test agree that an untracked store survives the
common whole-tree operations, and that some operations remain which git will
not refuse. The break test and the A checkout documentation together refute
the ruling text's narrower picture: branch switches do not only DELETE, they
REWIND silently, and any older tree does the same. The measurement on our own
stores agrees with extending the prefix rule (0 false alarms in 57 histories).
The B source argues against relying on ignore rules at all. That
disagreement is answered by the out-of-tree floor, the snapshot and the
guard, which do not rely on git keeping an ignored file.

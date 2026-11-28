# F58 second fold — CL-237 (the class table drifts from the tree) and CL-240 (the floor file's lost update) (2026-10-14)

Status: BUILD RESEARCH for `F58-TRACKED-LIVE-STORES`, rows CL-237 and CL-240.
The CL-167 ruling (Hussain, 2026-10-12, dated note under ledger addendum 665)
is GIVEN and re-asked nowhere here. Session prod-07. This build was restarted
cleanly from HEAD 4a86d82: an earlier session's uncommitted attempt survived a
machine crash, and on Hussain's instruction (relayed by prod-35, confirmed in
this session) it was preserved outside the tree and treated as unverified
residue — read only as something to compare against, never as a base.

## 1. Reconciling the three sources

| Source | Says | Where it was missing something |
|---|---|---|
| Code (HEAD 4a86d82) | `live_stores.classify` puts `data/alerts/ask_plants.jsonl` in W (its census write-once list); `tools/evidence_snapshot.py gitignore` builds its block from the block itself plus TRACKED leaving stores; `store_floor.Floors` reads the floor file once at construction and replaces it whole on save | The block has no way to learn of a store BORN after the untrack act, and nothing re-reads the class table against the tree |
| Vault (rows CL-237, CL-240; addendum 687's honest limits 2 and 5) | Three unclassified stores and one misclassified ledger; a stale floor writer can lower a floor ("weaker detection, never a false alarm") | CL-237 names four paths and misses the larger shape (§3). CL-240's "never a false alarm" is FALSE: a stale writer can also put back a floor a person ACCEPTED away, which re-refuses a loop that person released (§4, I2) |
| Research (git and Win32 documentation; the concurrency literature) | `clean -fd` and `stash -u` remove untracked, unignored files; a lost update is P4; an OS file lock is released when its holder dies | The documentation says WHAT git deletes; only a measurement on this tree says WHICH of our stores sit in that set today |

**Why they disagree:** nothing is stale and nothing was overturned. The ignore
block and the class table were correct the day the act landed; every store
born since was classified by rule but never added to either, and the census's
"write-once" list was a reading of a file's NAME, not of its writer. The vault's
"never a false alarm" was argued for `observe` alone; `accept` lowers a floor,
so its loss runs the other way.

## 2. Graded sources

| Grade | Source | Finding used |
|---|---|---|
| A | Berenson, Bernstein, Gray, Melton, O'Neil & O'Neil 1995, *A Critique of ANSI SQL Isolation Levels*, SIGMOD (arXiv cs/0701157) | Phenomenon P4, lost update: "r1[x]...w2[x]...w1[x]...c1" — T2's update is overwritten although T2 commits. HEAD's floor file is this history exactly. Replicated as the textbook definition. |
| A | Shapiro, Preguica, Baquero & Zawirski 2011, *Conflict-free Replicated Data Types* | A state-based merge converges only when state is monotonically non-decreasing. `accept` LOWERS a floor by design, so a max-merge (the lock-free alternative) cannot express it. Measured as the gate's `maxmerge` arm. |
| A (read through a course summary; the scanned paper did not extract) | Kung & Robinson 1981, *On Optimistic Methods for Concurrency Control*, ACM TODS 6(2) | The argument the OTHER way: avoid locks, validate at the end. But serial validation does "validate, and do write phase all in critical section", and pays only when conflicts are rare. One whole-file replace that every guard rewrites leaves the critical section equal to a lock. |
| A (vendor primary documentation) | Microsoft, `LockFileEx` | "If a process terminates with a portion of a file locked ... the locks are unlocked by the operating system. However, the time it takes ... depends upon available system resources." The dead-holder latency is therefore MEASURED (I5), not assumed. |
| A (primary documentation) | git-clean; git-stash | "Normally, only files unknown to Git are removed"; `--include-untracked`: "all untracked files are also stashed and then cleaned up". Neither operation is forbidden by the CL-167 standing rule, which names `stash --all` and `clean -x`. |
| B (self-published practitioner blog, Kleppmann 2016, *How to do distributed locking*; he sells no product, but the post argues against a vendor's algorithm) | Argues locks are UNSAFE without fencing tokens. Read in full: the failure needs a LEASE that expires under a paused holder. An OS file lock has no lease: a paused holder delays others and never overlaps them. Shapes the design (no lease, no timeout that lets a second writer in); decides nothing. |
| B (git mailing list, the "precious files" proposals, carried from `research/R-F58-live-stores-build.md` §2) | Ignored files are EXPENDABLE in git's model. Why ignoring a store is protection against `clean -fd` and `stash -u` only, never against `-x` or `--all`: those stay forbidden by rule, and are detected by the floor and the snapshots. |

## 3. Measured on our own stores (derived from data, 2026-10-14, HEAD's own code)

- **What is on disk and where it stands** (`live_stores.on_disk` over every
  class, `git ls-files`, `git check-ignore`): 12 files under `data/` are
  untracked AND unignored. 3 unclassified (`ask_rung.json`,
  `live/execution_delay.json`, `bg_trusted_prefix.json`, the row's three);
  3 CLASSIFIED live stores the block never took — `daemon/ghost_kills.jsonl`
  (R), `bg_data_gap_state.json` (M) and `bg_parked.jsonl` (**E, an evidence
  ledger**); and 6 `prospecting/universe_u-2026-10-09..14.json` (W, ruled to
  stay in git, never committed). 58 more unclassified files are ignored: 57
  register snapshots (`register_shape.py`'s repair store) and one lock sidecar.
- **The ledger the census called write-once** (`ask_plants.jsonl`): tracked,
  modified in the tree; its writer `alerts/ask.py record_plant` APPENDS one
  row per plant result, weekly, and `compute_rung` reads it to decide whether
  the ask tier stands down.
- **The universe files ARE write-once:** one write per day between 00:10 and
  00:45, 440,155 bytes each, 14 distinct blobs (each carries its own date).
- **Births, by class** (first-add date in git history, or mtime for every
  never-tracked file, fixture directories included): after 2026-10-01, 150
  live-store births and 248 F/W births; after 2026-09-01, 206 and 297. About
  250 write-once or fixture files are born under `data/` a month. This
  decided §4's design comparison.

## 4. Break test and simulation

**CL-237 — five ignore designs, scored on OUR birth history**
(`scripts/mc_cl237_ignore_designs.py`, recorded at
`artifacts/cl237_ignore_designs_2026-10-14/gate.json`, GREEN 3 of 3). Rule
fixed before measuring: a design must protect live stores at birth AND
ignore zero F/W files; every directory or glob set is judged by real `git
check-ignore`; a directory set is chosen only from files on or before the cut
and scored on births after it. Classes are this build's (§5). Cut 2026-10-01
(2026-09-01 in brackets):

| Design | Live-store births protected at birth | F/W births wrongly ignored | Verdict |
|---|---|---|---|
| A explicit block, never regenerated (HEAD) | 0 of 150 (0 of 206) | 0 | the defect |
| C ignore every new `data/` file | 150 of 150 | 248 of 248 (297 of 297) | DROPPED: every new fixture needs a force-add, and `ledger_stage.evidence_not_in_commit` deliberately does not refuse an IGNORED cited file, so an addendum could cite a never-committed fixture and pass |
| D ignore directories holding only live stores | 0 of 150 (11 of 206) | 0 (4) | DROPPED: `data/` directories are mixed; almost none qualifies |
| G class PATTERN rules as globs (`*.log`, `data/daemon/`, `*heartbeat*`) | 22 of 150 (28 of 206) | 3: `data/plants/run_*.log`, F by rule PRECEDENCE, which gitignore cannot express | DROPPED: fails the zero-collateral condition, and E/M/S stores are named exactly, never by pattern |
| **B regenerate the block from disk + a nightly receipt naming drift** | every exposed store from the next regeneration; named the next night | 0 | **ADOPTED** |

The gate's first draft read **RED**, and the cause was the gate: it dropped
fixture directories from the history to mirror `on_disk`, which hid exactly
G's collateral (new plant logs) and read G as zero-collateral. Fixed to read
every untracked file; that first record was the session's own, uncommitted,
and was discarded.

The improvement over the row's own scope: B is the only design that keeps
F/W collateral at zero, and the drift reader is what turns its lag from
"until someone stumbles on it" (two days for `bg_parked.jsonl`, an evidence
ledger) into one night.

**CL-240 — `scripts/mc_cl240_floor_lock.py`**, real OS processes driving the
REAL `Floors` class loaded from a file: HEAD's blob, the candidate, and HEAD
with a lock-free max-merge (the opposing design). Seeds 240 and 237 (a
priori: the row ids) plus one fresh draw; 20 trials per seed per arm; three
writers on disjoint keys (the GUARDED layout), and in every second trial a
fourth process rewinds a store and `accept`s it. The recorded run is
`artifacts/cl240_floor_lock_2026-10-14/gate.json`; its figures are §4a.

**What running it found that reading did not:** the lock-free arms RAISE
hundreds of times per seed (`PermissionError` on `floors.json`): a plain
`open()` reader holding the file across another process's replace. Each is a
guard that "fails open, not judged". The candidate's reader takes the same
lock, so the conflict cannot arise. An earlier gate on this row (the crash
residue) counted such raises as "false refusals" and could not say why its
candidate showed them; this gate prints every bad reading and every raise by
message, separately.

### 4a. Recorded figures

Two records in `artifacts/cl240_floor_lock_2026-10-14/`, each GREEN 6 of 6,
60 trials per arm (seeds 240, 237 and one fresh draw; 20 trials each):

| Arm | Lost-raise trials | Accepts undone | Bad readings | Raises (not judged) |
|---|---|---|---|---|
| head (`gate.json`) | 13, 15, 17 of 20 | 7, 5, 9 of 10 | 0 | ~1,000 a seed |
| candidate, lock only (`gate.json`) | 0 | 0 | 0 | **25, all in one trial** |
| maxmerge (`gate.json`) | 13, 15, 14 of 20 | 10, 9, 10 of 10 | 0 | ~970 a seed |
| head (`gate_read_retry.json`) | 15, 15, 17 of 20 | 8, 7, 2 of 10 | 0 | ~1,050 a seed |
| **candidate, lock + read retry** (`gate_read_retry.json`) | **0** | **0** | **0** | **0** |
| maxmerge (`gate_read_retry.json`) | 11, 15, 16 of 20 | 10, 10, 9 of 10 | 0 | ~1,020 a seed |

Dead holder (I5): the OS released a killed holder's lock in 0.003 s and
0.002 s; the next observe read FIRST.

**The second finding running made.** The first record's candidate still
raised 25 `PermissionError`s, naming ONE path, so the READ of `floors.json`
— inside the lock, with every estate reader and writer serialised. The
likely cause is a replaced file still pending delete, or an outside reader
such as a scanner; not proven. Each was a guard failing open, not judged.
The read now retries exactly the refusals `durable_replace` retries
(WinError 5 and 32) on its budget; the second record reads 0 in 60 trials.
The first record is kept: it is the evidence the retry answers.

The vault's "never a false alarm" (addendum 687's honest limit 2) is refuted
by the accept column: HEAD put back an accepted-away floor in up to 9 of 10
trials, which re-refuses a loop a person released.

## 5. Rulings this build needed, resolved here (~~self-resolved, PROVISIONAL~~ — all four RATIFIED by Hussain 2026-10-15, ledger addendum 715, two with the wording the break test forced; see §7)

- **R-CL237-1 — `ask_plants.jsonl` is class E**, not the census's W. Basis:
  the ruling's own words keep "write-once files" in git, and its writer
  appends (read in code, §3); a ledger whose GREEN rows stand the ask tier
  down is an evidence ledger. It leaves git through `safe_commit --untrack`
  and is snapshotted from then on. Re-opens nothing: it applies the ruled
  disposition to a path the census mis-measured.
- **R-CL237-2 — the four stores born after the census** are classified by
  reading their writers (module docstring: "classified by a person reading
  its writer, once"): `ask_rung.json` K (a control the ask path reads before
  it may start a run), `live/execution_delay.json` S (re-derived from the
  order-event journal), `bg_trusted_prefix.json` M (the census put its
  same-block neighbour `bg_data_gate.json` in M), and the register snapshots
  M (a memory the repair restores from).
- **R-CL237-3 — the drift receipt is AMBER, never RED.** Each finding is a
  person's act (classify, ignore, untrack, commit); an AMBER that persists
  becomes a work order through `receipt_findings`. An availability choice: no
  drift may freeze a loop.
- **R-CL240-1 — `LOCK_TIMEOUT` is 30 s**, chosen a priori as
  `locked_append.pair_lock`'s own default; a timeout raises before anything
  is read or written and the guard fails open, as it always has. The read's
  retry budget is `durable_replace.RETRY_DELAYS_S` (about 0.3 s), reused,
  not chosen.

## 6. Honest limits

- **B has a lag.** A store born tonight is exposed to `clean -fd` and
  `stash -u` until a session runs `tools/evidence_snapshot.py gitignore
  --write`; the receipt names it the next night. The nightly does NOT write
  `.gitignore` itself: a tracked file written by a daemon is the CL-167
  hazard in a new place.
- **Classification is still a person's act.** The drift reader names an
  unclassified store; it never classifies one.
- **The six universe files are committed by hand in this fold.** The next
  dated file will read `stays_uncommitted` until a session commits it; no
  writer commits for itself, by design.
- **The lock serialises guards.** A guard waits behind another guard's few
  tail hashes; measured in §4a. A wedged holder blocks the others for
  `LOCK_TIMEOUT`, after which each fails open, said aloud.
- `ARCH.live_store_drift` is a new receipt and starts with no history.

**Agreement:** the three legs agree on both mechanisms and disagree on one
premise. The A sources and the gate agree that the lost update is real on
HEAD and that only a lock with a re-read inside it closes it; the opposing A
design (max-merge) and the B design (fencing) were each measured or read in
full and answered. The measurement on our own stores refutes the row's
narrower picture of CL-237 (four paths; the real set is twelve exposed or
unclaimed, including an evidence ledger) and decides between the ignore
designs, which no source could. The vault's "never a false alarm" for CL-240
is refuted by the gate's accept arm.

## 7. Dated addition, 2026-10-15 — the two builds addendum 715 made owed, and one fault beside them (session prod-07, addendum 719)

**The rulings as ratified** (Hussain, *"for item 1 the recommendation is
accepted"*, addendum 715). R-CL237-1 and R-CL237-3 RATIFIED as worded (R-CL237-1
with the limit that the store is really a mixed class D, same disposition).
R-CL237-2 RATIFIED with the forced wording: three classes stand, and
`bg_trusted_prefix.json` is **S, not M**. R-CL240-1 RATIFIED with the forced
wording: the 30 s timeout is kept; **on a timeout the daemon manager prints and
records a not-judged note instead of starting the loop silently, and never stops
a running loop on it.** §5's text above is the reading as first proposed; it is
kept, not rewritten.

**R-CL237-2, the class move (built).** Read again in code: `scripts/loop_background.py`
writes `bg_trusted_prefix.json` whole at sweep end from THAT sweep's readings and
never reads it back; its one reader is the gate `scripts/mc_cl41_required_depth.py`.
That is S (derived, re-derived every sweep), not M (state read back to resume).
S and M share a disposition (both leave git, neither is snapshotted), so the
ignore block, the snapshot set and the guard are unchanged; only the label, its
basis and the class test move.

**R-CL240-1, the not-judged note (built).** The break test's part C wedged a
live holder on the floor lock: every guard waited 30 s and the manager started
all three loops with nothing printed, over a store planted to have gone
backwards. Now `restart_guard` marks a verdict it could not judge
(`judged=False`, the reason in `note`: the lock timed out, the floor file or the
snapshot was unreadable); `daemon_manager._store_guard` prints it and appends a
row to `guard_not_judged.jsonl` beside the refusals (its own row lock, so a
wedged floor holder never blocks the record of having been wedged), and returns
None either way, so `start` proceeds and `ensure` stops nothing.
`tools/evidence_snapshot.py status` prints the newest rows.

**CL-264, found by the same break test, FIXED in this build** (the leftovers
rule, addendum 700: inside this build's own diff, the drift receipt being this
fold's own mechanism; no HALT class; no check changed; its own plant and twin).
`git clean -fd` deleted an EXPOSED evidence store and `ARCH.live_store_drift`
read GREEN, because every key was built from the disk. Two keys now read what
is gone: `lost` (a D/E store seen on an earlier night, or held by the newest
evidence snapshot, and absent now) and `behind_snapshot` (a D/E store shorter
than the snapshot's copy). What was seen is recorded out of the tree
(`seen_stores.json` under `live_stores.home`) by `note_seen`, which the nightly
calls AFTER reading `drift`; a store gone on purpose is retired by the person's
existing act, `tools/evidence_snapshot.py accept` on the absent path. Measured
on the live tree before it ran: none of the snapshot's 71 stores is missing or
shorter; four register-snapshot indexes the snapshot holds as E are class M
since R-CL237-2 and are not judged.

**Gate** (`scripts/mc_f58_ratified_followups.py`, record
`artifacts/f58_ratified_followups_2026-10-15/gate.json`): GREEN 6 of 6 on seed
715 and a fresh seed, 20 trials an arm, real processes (a holder process killed
after each wedge; the guards in a worker importing each arm's own
`daemon_manager`; a fresh repository per trial). HEAD (4a321a9, code identical to
cd89ca9) printed nothing on 40 of 40 wedges and read GREEN after 40 of 40
deletions; the candidate printed and recorded every wedged call, never refused,
still refused every planted rewind with the lock free, judged again after every
kill, and read `lost` after every deletion with its twin reading nothing lost.
The timeout is scaled to 0.3 s in the gate: under test is what the manager does
on a timeout, not the 30 s value, which the break test measured.

**Graded sources for the additions.** A — git-clean documentation ("only files
unknown to Git are removed"), already §2's, for why a deleted store cannot be
listed from the disk. E — the gate above and the break test it reproduces. No
external source argues for a receipt that reads GREEN after a loss; the opposing
design weighed was a manifest-only check (the snapshot alone), REJECTED because
the break test's store was born after the newest snapshot and no manifest holds
it — the seen record covers exactly that gap.

**Limits.**
- A wedged holder still costs each guard 30 s, so an `ensure` over three loops
  waits about 90 s, and a lasting wedge writes one not-judged row per loop per
  five-minute `ensure` — a record by design, not an alarm. Nothing pages on it;
  the P0 `DAEMON NOT RUNNING` path is untouched because no loop is stopped.
- `lost` is judged against nights the nightly ran on the live tree: a store born
  and deleted between two nightlies, and never snapshotted, is still invisible.
- CL-265 (the ask tier's control file fails OPEN when missing) was found by the
  same break test and is OUTSIDE this diff (`adaptive_apex/alerts/ask.py`); logged
  through the door, OPEN, and it needs Hussain: failing closed is absorbing today.


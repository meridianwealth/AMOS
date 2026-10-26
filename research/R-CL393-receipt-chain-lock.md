# R-CL393 — the receipt chain's append under one lock

Session adaptive-apex-oneclick-prod-2f, 2026-10-26. Cluster F113-RECEIPT-CHAIN-LOCK, row CL-393 (found by F109,
addendum 888). No ruling is needed or raised: the row says "eng" and "Needs a ruling: no", and nothing here moves a
number in a decision path. Pre-registration: `artifacts/mc_cl393_receipt_chain_lock/preregistration.md`, written
before the gate first ran and before the module changed.

## 1. The gap, named before the build (R3)

`adaptive_apex/reporting/receipts.py` `append` at HEAD 4ea05819: *"state = verify(path) ... rows, _ = _read_rows(path)
/ seq = len(rows) / prev = rows[-1]["hash"] if rows else GENESIS"*, and only then *"with open(path, "a", ...)"*. No
lock spans the read and the write. Station 1 re-verified the row: the live chain held 17 rows of four kinds (fill 11,
lesson 3, run 2, drill 1), as the row says. Its writers are the tester loop (`scripts/receipt_events.py`, each cycle),
the executor daemon (`adaptive_apex/runtime/command_executor.py` `_receipt`, each run) and the kill drill
(`scripts/run_kill_drill.py`). The first two run inside the current release, through its `data/` junction; the third
runs from the working tree. So two spellings of one file are written by different processes.

**A second race the row does not name.** The backfill does *"if fid and receipts.find(...) is None:
receipts.append(...)"*: a check, then an act, unlocked. Two backfills that both find an event absent both receipt it.

What the mechanism does that the check does not require: it gives every writer of the chain, present and future, one
total order without each caller remembering a lock; it makes "receipt this event once" one locked act
(`append_once`); it keeps the lock correct across the release junction and across a killed holder. Each of those is
pinned by a plant in the gate, not argued.

## 2. Sources, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Bishop & Dilger, "Checking for Race Conditions in File Accesses", Computing Systems 9(2), 1996 (UC Davis preprint read) | *"A TOCTTOU flaw occurs when a program checks for a particular characteristic of an object, and then takes some action that assumes the characteristic still holds when in fact it does not."* Both of the chain's races are this: the tail read is the check, the append the act; `find` is the check, `append` the act |
| A | Pillai et al., "All File Systems Are Not Created Equal", OSDI 2014 | appends are not atomic across a crash: *"A lack of atomicity could also be realized with only part of a write reaching disk ... content-atomicity"*; *"10 of the 11 applications expect atomicity of file-system updates ... (e.g., with file appends), it is less so"*. So a lock cannot make one write crash-atomic, and the chain must keep reading a partial last line as TORN |
| A | Crosby & Wallach, "Efficient Data Structures for Tamper-Evident Logging", USENIX Security 2009 — ARGUES THE OTHER WAY | the model is ONE logger serving many clients; concurrency is used for signatures and commitments, while insertion stays serial: *"As soon as event Xj is inserted into the tree ... a new event may be immediately logged."* The literature's design is a single sequencer, not writers sharing a lock |
| B | Microsoft, `LockFileEx` reference (vendor documentation; Microsoft sells Windows) | *"If a process terminates with a portion of a file locked or closes a file that has outstanding locks, the locks are unlocked by the operating system. However, the time it takes ... depends upon available system resources."* An OS lock cannot be orphaned by a killed holder; a lock that is a file's existence can |
| B | SQLite, "File Locking And Concurrency In SQLite Version 3" (public domain; the developers sell support) — ARGUES THE OTHER WAY on reach | *"SQLite assumes that these system calls all work as advertised. If that is not the case, then database corruption can result ... there are reports of locking problems for network filesystems under Windows."* A file lock is only as good as the file system's; this chain is on a local NTFS volume |
| C | the practitioner claim that small `O_APPEND` writes are atomic, so appenders need no lock | refuted on this machine by CL-100's attack A1 (`adaptive_apex/governance/locked_append.py` docstring: 32–59 torn lines, up to ~400 of 1,600 rows lost); shapes nothing |

## 3. Reconciling the three legs

- **The code** (what runs): `append` unlocked; the backfill's find-then-append unlocked; F109's `adopt_authority.append_act`
  already wraps the SAME `append` in `pair_lock` for its own chain, so the estate's primitive and its precedent exist
  (`locked_append.pair_lock`, re-entrant per thread, an OS lock on a `.rwlock` beside the file).
- **The vault** (what was intended): the row names the fix's shape ("pair_lock around verify-read-append, as
  adopt_authority.append_act does"); G-03's design is one hash chain that every reader verifies end to end.
- **The research** (what is known to work): a check-then-act needs the check and the act in one critical section
  (Bishop & Dilger: A); the reference design is a single sequencer (Crosby & Wallach: A); an OS lock survives a dead
  holder (Microsoft: B); no lock buys crash atomicity (Pillai: A).

**Where they disagree, and why.** The literature's single sequencer and the code's shared lock give the same total
order; they differ in who holds it. A sequencer here would be a new standing loop that the kill drill and every tool
must reach, for a 17-row store, so it was dropped before measuring (pre-registration, "Arms"). Per-writer chains,
CL-100's measured cure for unordered logs, were dropped for a different reason: the chain's meaning is ONE order a
reader verifies, so splitting it re-opens G-03's design. The row's prescribed fix wraps only `append`; the reconciled
picture adds `append_once`, because Bishop & Dilger's definition covers the backfill's find exactly as it covers the
tail read, and the row's own text does not see it.

## 4. The simulation — `scripts/mc_cl393_receipt_chain_lock.py`, real processes

Measured 2026-10-26 on this machine, fixed seeds 20261026 and 393, fresh seed 20261027. Each arena is real OS
processes on one chain; a seed fixes the events and orders, not the race, so BUILT must hold in every world and a
plant must fire in at least one.

| Invariant | Built | Plant | Plant result |
|---|---|---|---|
| I1 six writers x 30 appends: VALID, 180 rows, none refused | 3 of 3 worlds | HEAD's append | RED 3 of 3: TAMPERED within the first 5 rows, **174 of 180 appends refused** |
| I2 six backfills, 20 shared events: 20 rows, no duplicate | 2 of 2 | find, then the locked append | RED 2 of 2: **12 and 14 duplicate receipts** |
| I3 a reader beside 4 writers sees no TORN or TAMPERED | 2 of 2 | HEAD's verify, unsettled | **NOT FIRED**: 0 of ~1,475 reads |
| I4 the real path and a junction onto it | 2 of 2 | lock keyed by the path string | RED 2 of 2: TAMPERED |
| I5 a killed lock holder | next append after 5–6 ms | a lock that is a file's existence | RED 2 of 2: blocked past 10 s |
| I6 a real partial last line still reads TORN and refuses | 2 of 2 | a settle that drops the partial line | RED 2 of 2: read VALID |
| I7 one writer: built bytes equal HEAD's | 2 of 2 | — | — |

Lock hold per append, measured on a growing 200-row chain: p50 4.81 ms, p99 17.22 ms, max 35.34 ms, against
`pair_lock`'s inherited 30 s timeout.

**Rule D1, applied as fixed beforehand.** The settle (a reader re-reading a TORN posture under the lock) was to be
built only if an unlocked reader observed a transient break. It observed none in ~1,475 reads beside four locked
writers, so **the settle is not built**, `verify` is unchanged, and I3's plant is recorded as unable to fire on this
machine. That is the finding, not a pass: a single small `WriteFile` was not observed torn by a concurrent reader
here, which is a measurement on one volume and promises nothing on another.

## 5. Break test: what each design choice would have let through

- **Lock only inside `append` (the row's literal fix).** I2's plant is exactly that design: 12–14 duplicates in 20.
  Fixed by `append_once`.
- **A lock in a separate folder keyed by the path** (a common shape: one lock directory for all stores). I4's plant:
  the release's junction spelling and the live path take two locks and the chain forks. The built lock sits beside the
  file it guards, so both spellings open one physical lock file.
- **A lock file whose existence is the lock** (`O_EXCL`). I5's plant: a holder killed by the daemon manager leaves
  it, and every later receipt waits forever. The built lock is the OS's and is freed with its holder.
- **Auto-repairing a torn tail.** I6's plant reads VALID by discarding the partial row, laundering evidence the
  module's own rule says is an operator's to repair. Not built.
- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable — no strategy,
  label or cost enters. **A settled ruling re-opened:** none; "repair is an operator act" is kept. **An existing
  module duplicated:** none; `locked_append.pair_lock` is reused and F109's `append_act` nests in the new lock
  re-entrantly (same thread, same key), which `tests/test_adopt_authority.py` passed after the change.

## 6. What it does NOT do (LIMITS, carried to the addendum)

- It protects only writers running this code. The standing loops run the CURRENT release, built before this fold,
  until a release from a commit holding it is adopted (the release route, whose adopt is Hussain's act).
- A kill inside the single write can still leave a partial last row; it reads TORN and refuses later receipts by
  design, and nothing alerts on it — logged as CL-405 (F116), with the wider "no alert on a non-VALID chain".
- The chain itself is classed a fixture and stays tracked in git, so a checkout can rewind it — logged as CL-404
  (F58).
- Each append still verifies the whole chain under the lock: O(n) per append, 4.81 ms at the median today.
- A lock on a network share is not trusted (SQLite: B); the chain is local.

**Agreement:** the three legs agree that the read and the write must share one critical section and that a partial
row after a crash must stay visible; they disagree on WHO orders the writers (a sequencer in the literature, a shared
OS lock here), and that disagreement is settled by the estate's shape — no daemon reaches every writer — and by
measurement, which shows the shared lock closing both races in every world.

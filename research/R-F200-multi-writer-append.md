# R-F200 — every append to a store goes through the append lock, and a census keeps a new bare one out (CL-100)

Session A15, worktree wt-A15, 2026-11-19. Cluster F200-MULTI-WRITER-APPEND-CENSUS, row CL-100
(handed by the dispatcher from batch B-7, Hussain "yes"). Built on 37025b4a.

## 1. Route (R4)

**The claim, with its file and quote.** `05-build/open-items.md`, CL-100: *"Concurrent appends from two
PROCESSES to one file tear and silently lose rows on this machine, and several stores are appended by more
than one process"*, and its 2026-11-17 status: *"Open: no census names the stores with more than one
appending process; about 60 bare append writers remain"*.

1. **Own cached data.** `scripts/mc_two_log_register.py` A1 (2026-10-05): 4 writers x 400 rows lost up to ~400
   of 1,600 on 4 of 5 seeds. The fault is real on this machine.
2. **The failing thing's own docstring.** `adaptive_apex/governance/locked_append.py`: *"Every writer that goes
   through it is serialised; a writer that does not is the exposure, and `CL-100`'s row names the stores that
   still have one."* The module hands the naming to the row, and the row says no census exists.
3. **Provenance and its scope.** I53 (addendum 582) moved four health stores, and only four: *"the stores still
   appending bare are listed on CL-100"*. Scope: those four stores, not the estate.
4. **Who consumes.** Every append-only store's reader trusts that nothing vanishes. A lost row cannot be seen
   from the store that lost it.
5. **The store that records what happened.** Measured below (§4): 0 torn lines in the live stores. The fault is
   latent at today's rates, and not shown to be absent.
6. **Ledger.** No disposition beyond the I53 half. The row is OPEN, re-clustered to F200 (ledger note f33d2db7).

**Answered at step 2 with step 5's measurement.** The defect claim SURVIVES: the census does not exist. R4 (b)
applies: silence is not an explanation.

## 2. Differential

- **G1: no census exists.** Nothing lists the bare appenders, so nothing keeps a new one out. Evidence: the
  capability inventory (`--check locked_append`, `census`, `writer`, `multi_writer`) shows no append census.
  `store_write_census.py` (F98) finds APPEND sites only to class them kill-safe, and never asks about a second
  writer. `cache_reader_census.py` (CL-351) is the reader-side sibling.
- **G2: the remedy cannot reach the sites.** `append_line` takes one LF row. ~150 sites write through a
  text-mode handle (CRLF on Windows), some in several writes per record. Moving them to `append_line` would
  change every store's bytes and split records, which is why nobody moved them. Evidence: the sites' own shape
  (`with p.open("a", encoding="utf-8") as fh: fh.write(...)`), read across all 139.
- **G3: the exposure is only theoretical.** Separated by measurement. The live stores show no tears (§4), but
  the attack reproduces on the same machine (§5). A wholly overwritten row leaves no tear, so 0 torn does not
  mean 0 lost.

**Both G1 and G2 hold.** A census alone would list sites that had nowhere cheap to go. A drop-in alone would
leave nothing to keep new bare appends out.

## 3. Gap

**Missing:** (a) a lock-held append HANDLE that writes the same bytes as the bare text append; (b) a census
that classes every append site in the estate and refuses an unlocked one.
**What the system does today in their absence:** each new store is appended bare. It is safe only while
nothing else happens to write the same file at the same instant, a property no code states and no test reads.
Before this build, 139 bare data-append sites and 66 locked.

**What the mechanism does that the check does not require (R3):** `open_append` serialises at run time, across
processes, a record written in SEVERAL writes. It interoperates with `append_line` on one store (the same
`<path>.lock` sidecar) and is re-entrant per thread. The census could be satisfied by declarations alone; the
107 moved sites are the build.

## 4. Own measurement (measured on this tree, 2026-11-19)

- **Live stores, derived from data** (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data`, every `*.jsonl`
  outside `cache/` and `backtests/` except `post_test`, read-only): 304 files, 1,934,293 rows, **0 torn
  lines** that are not the file's tail.
- **Sites** (F98's own walker over `adaptive_apex/`, `scripts/`, `tools/`; `scripts/mc_*` excluded): 194 append
  sites in 135 files, 46 of them in mc_ harnesses. Of the 148 in scope: 139 bare FINDINGS, 10 lock handles,
  and 66 calls already through `append_line`.
- **F98 reach**, informational: 106 of the append sites sit in some standing loop's reach. Library appenders
  sit under up to all 15 loops, because the executor and alerts launch scripts. Per-store writer counts are
  therefore not decidable from the reach (§7).

## 5. Simulation leg — `scripts/mc_f200_append_lock.py` (R24 literal; RED reproduced, GREEN held)

4 processes x 300 rows to one file; row lengths drawn 50–1,500 from the seed; the same writers and draws for
every arm.

| seed | bare_single torn/lost | bare_split torn/lost | locked_split | locked_mixed (open_append + append_line) |
|---|---|---|---|---|
| 20261119 (fixed) | 114 / 220 | 333 / 411 | 0 / 0 | 0 / 0 |
| 20261120 (fresh) | 91 / 170 | 345 / 468 | 0 / 0 | 0 / 0 |

**Cost** (one process, 2,000 appends, measured while an 8-worker test run loaded the machine): bare 1,944 µs,
`open_append` 4,651 µs per append. **Scenario coverage:** the research's two failure shapes, seek-then-write
loss (A1) and split-record tear (bare_split), are both arms. Crash-atomicity (Pillai et al.) is out of scope
and stated as a limit.

## 6. Research, graded

| Grade | Source (for B: what the publisher sells) | Finding | Use |
|---|---|---|---|
| A | POSIX `write()`, The Open Group Base Specifications | O_APPEND sets the offset to EOF before each write; no atomicity promise for regular files across processes | decides: atomicity is not given |
| B | Microsoft C runtime `_open` / `_O_APPEND` documentation (Microsoft sells Windows and Visual Studio) | append is emulated by seeking to the end before each write | shapes: the seek-then-write race is the mechanism measured |
| B | Microsoft `LockFileEx` / `UnlockFileEx` documentation (same seller) | byte-range locks belong to a handle, and the system releases them when the process ends | shapes: a killed holder leaves no stale lock, so no lock-breaking logic is built |
| B | Python `io` documentation, buffered text I/O (the PSF sells nothing; documentation, not measurement) | a text handle buffers and flushes at close | decides the design: the lock is held until the handle CLOSES, not after the write call |
| A | Pillai et al., OSDI 2014, "All File Systems Are Not Created Equal" | appends are not crash-atomic; a crash can leave a partial tail | a stated limit: the lock does not fsync |
| C | **Argues the other way:** the widely repeated practitioner claim that small O_APPEND writes are atomic in practice (Linux local filesystems; blog measurements; anecdote, other OS) | small appends interleave whole | **refuted on this machine** by A1 (2026-10-05) and by §5's bare_single arm |

No source was re-fetched this session. The grades above repeat `locked_append.py`'s docstring and
`research/R-CL393-receipt-chain-lock.md`. The LockFileEx and Python io lines are standard documentation,
stated from the record.

## 7. Reconciliation

- **Code vs vault.** The vault row asks for a census that NAMES the multi-writer stores. The code says that
  name cannot be computed: a store's path is often handed in by a caller; one script runs as a daemon and under
  a session's hand; the executor launches scripts on request; two sessions run one tool at once. **Why they
  disagree: an unbuilt intent resting on an assumption the code does not support.** Resolved by reversing the
  default. Every store append is locked, so no single-writer claim is ever needed, and the census names the
  sites that are not. This answers the row's question more strongly than the row asked it.
- **Code vs research.** I53's `append_line` matches the research but changes bytes (LF), which kept it off the
  text-mode sites. `open_append` keeps the caller's mode and encoding, so a store's bytes are unchanged
  (pinned: `test_open_append_writes_the_bytes_a_bare_text_append_wrote`).
- **Vault vs research.** No disagreement.

## 8. Classification

Not in the delegation interval. No money, venue order, universe or compliance decision, no amendment, no
append-only rewrite, no external send, and no new number in a decision path. The 30 s lock timeout is
`append_line`'s existing default, reused. Sites in the venue path (`fill_capture`, `ibkr_session`,
`venue_telemetry`, `t1_paper_run`) change only how a row is written, not what is written or when.
`t2_live_run.py`'s live-order store is OWED to A2's claim and is not edited here.

## 9. Pre-mortem — assume this failed in a month: why?

1. **A hot appender slowed a loop.** About 2.7 ms extra per append under load (§5). Every converted site opens
   per record or per block; none appends thousands of rows a second through one call site. Watch: a loop's
   cycle time.
2. **A lock timeout raised inside a loop.** A bare append never raised; `open_append` raises
   `AppendLockTimeout` after 30 s. It fires only if another holder keeps the store's lock for 30 s, and a
   holder keeps it only while writing one record. A raise is the honest outcome; the old one was a silent loss.
3. **A `.lock` sidecar broke a directory reader.** Readers that `iterdir()` a store directory now see
   `<store>.lock`. That was already true for the 66 `append_line` sites since I53. The focused set covers it.
4. **A nested append on one store self-deadlocked.** Prevented by the per-thread depth, and pinned.
5. **A bare append crept back.** The estate pin fails on it. The OWED sites leave when their holders land.
6. **A peer's OWED site never moved.** It stays visible in `DECLARED_SITES` with its holder, and is sent to the
   holder in the hand-off.

## 10. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell:** none apply (no statistical claim). The sim is 4 x 300
  per arm on two seeds, and its RED is large (170–468 lost), so N is not the risk.
- **Uncounted trials:** one simulation design, one run per seed, reported in full.
- **Cost differences:** measured, §5.
- **A settled ruling it re-opens:** none. I53 / addendum 582 ruled the lock; this extends its reach. F98's
  kill-safety classes are untouched: `open_append` holds the same single-write append.
- **An existing module it duplicates:** none. `open_append` sits beside `append_line` and shares its lock;
  `pair_lock` is a different sidecar (`.rwlock`) for whole-file read or write, and the two stores that use it
  (receipts, order_event_log) are declared OWN_LOCK, not moved. The census reuses F98's walker
  (`store_write_census.write_sites`) and does not re-implement it.
- **Broken and fixed during the build:** the first conversion put the import above `sys.path` setup in 22
  scripts. A direct run would have failed to import. Moved to a local import before each use.

## 11. Built

- `adaptive_apex/governance/locked_append.py`: `_append_lock` (per-thread re-entrant, shared by both
  writers), and `open_append(path, mode, encoding=, newline=, timeout=)`.
- `adaptive_apex/governance/append_census.py`: census over `adaptive_apex/`, `scripts/`, `tools/`. Classes:
  LOCKED, LOCK, DECLARED (OWN_LOCK, NO_WRITE, SINK, OWED), FINDING. Stale declarations fail; an OWED one is paid
  by its site leaving.
- 107 sites in 88 files moved to `open_append`. Declared: 5 OWN_LOCK, 5 NO_WRITE, 4 SINK, 16 OWED (A3:
  `scripts/loop_background.py` main and run_cell_pipeline; A14: `false_alarms.py`, `freeze_board.py`; A2:
  `scripts/t2_live_run.py`).
- `tests/test_f200_append_census.py`: plant (bare: FINDING) and twin (open_append: LOCKED) on one path, the
  estate pin, stale/OWED, cross-process serialisation, byte identity, nesting, mode refusal, and timeout.
- Before: census 139 findings. After: 0 findings, 173 locked, 32 declared, 10 lock handles, 0 stale.

**Agreement:** the three legs agree that the fault is real on this machine: code (the A1 attack and §5),
research (POSIX A and CRT B), and the vault row. **They DISAGREE on the remedy's shape.** The vault asks for
the multi-writer stores to be named; the code shows that cannot be computed. The build resolves it by
locking every store append and naming only the exceptions. The live stores' 0 torn lines disagree with the
attack's rates. Both are true: the exposure is latent at today's write rates, and that is not bounded at
zero.

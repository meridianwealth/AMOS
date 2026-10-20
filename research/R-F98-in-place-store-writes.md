# R-F98 — in-place store writes under the standing loops (CL-336)

Session adaptive-apex-oneclick-prod-8a, 2026-10-20. Handed by Hussain in session
("Take cluster F98-IN-PLACE-STORE-WRITES"), recorded to this session by
amos-assistant. Gate: `scripts/mc_f98_store_writes.py`; record under the F98 folder
in `artifacts/`. Census: `adaptive_apex/governance/store_write_census.py`; pin:
`tests/test_f98_store_writes.py`.

## 1. The gap, named before the build (R3)

A restart tree-kills a standing loop (`scripts/daemon_manager.py` `_kill`,
`taskkill /PID <pid> /T /F`); a crash or power loss can stop it anywhere. A store
rewritten IN PLACE is truncated first and filled after, so a kill between leaves it
EMPTY or TORN. That tore the tester's workbook on 2026-10-14 (F97 / CL-334, addendum
817). R-F97-3 fixed the tester's three JSON rewrites; nothing asked the question of
the other eleven loops, and nothing could: no census of write sites existed.

What the mechanism does that the check does not require: it reads the REACH of every
loop (import closure plus the scripts it launches) rather than a hand list; it
classifies appends (a multi-write append is a tear of its own kind); it flushes data
before a rename (power loss, not only a kill); and it keeps a kill switch writable
when a reader blocks the rename.

## 2. Sources, graded

| Grade | Source | What it says, as used here |
|---|---|---|
| A | Pillai et al., OSDI 2014, "All File Systems Are Not Created Equal" | rename is atomic on journaling file systems, but data written before it is not ordered before it; flush before rename or a crash can expose an empty or garbage file |
| A | Microsoft, NTFS / FlushFileBuffers / CreateFile documentation | NTFS journals metadata, not data; `CREATE_ALWAYS` truncates at open; no data-before-rename ordering is documented |
| A | Zheng et al., FAST 2013 (SSD power faults) | 13 of 15 consumer SSDs misbehaved under power cuts: durability is bounded by the hardware |
| A | Rebello et al., USENIX ATC 2020 | after a failed fsync the temp must be discarded, never renamed |
| B | python-atomicwrites; rust-atomicwrites (MOVEFILE_WRITE_THROUGH) — maintainers, no product sold | the durable libraries flush the temp before the rename |
| B | Git (`core.fsync` defaults), Mercurial, Rust `tempfile` | visibility-only libraries do NOT flush; Mercurial's Windows rename unlinks first (a no-file window) |
| B | Torvalds / Chinner, LWN 2009 (O_PONIES) — the OTHER WAY | fsync is costly and applications should not be expected to call it; ext4 answered with auto_da_alloc, which NTFS is not documented to have |
| B | Percona fsync measurements (a consultancy selling database services) | 3.8–9.6 ms per fsync on consumer NVMe, 0.14 ms enterprise |

Full review with quotes: the session's research agent's file (scratchpad), summarised here.

## 3. Measured on this tree (2026-10-20, HEAD 2e89c1a at research)

- The walker's own subprocess leg puts all 837 tracked modules under three loops
  (`gate_report.py` lists every gate as data). The census's argv rule reaches 59 to
  383 files per loop and recovers exactly the launches the recorded release inventory
  (2026-10-17) saw: the tester's three stations; plus the fabric's tick and the
  executor's command map, which a short inventory pass never exercised.
- Census at the pre-fold commit: **71 undeclared in-place or multi-write sites** under
  the loops (gate arm CENSUS). After the fold: 0, with 27 declared sites, each reason
  checked against its callers or target.
- The 2026-10-17 recorded inventory saw two in-place store writes in one short pass
  (the creation loop's data gate and regime-lag files); the static census found the rest.

## 4. Simulation — `scripts/mc_f98_store_writes.py` (real processes, the manager's kill)

Arms and results (the record: fixed seeds 20261020 and 7, fresh seed 4242):

| Arm | Result |
|---|---|
| PAUSE in-place `json.dump` | EMPTY after open, EMPTY mid-write (buffered), TORN before close |
| PAUSE in-place `Path.write_text` of a pre-built string | EMPTY after open |
| PAUSE durable write | OLD before the rename at every point, NEW after |
| PAUSE durable pair | OLD before the first rename; MISMATCH between the two renames; NEW after |
| TIMING (90 kills, 600k-row store) | in-place torn 37 of 90; durable torn 0 of 90 |
| E1: one 256 MB `os.write`, 90 kills inside it | WHOLE 90 of 90, never partial |
| CONTEND: cache pair, 3 plain readers outside the lock at full duty | 42 publishes, 0 refused, **42 fell back to in place**; door readers 0 torn |
| COST | flushed write 3.3–3.5 ms median vs 1.2–1.3 ms; p99 4.8 ms at 200 KB, one 152 ms outlier at 2 KB |

**Two of the gate's own checks were false and were found by running it.** The first
draft paused the durable writer "mid-write", a point it does not have (it fills its
temp in one call); and the first run crashed because a killed writer's handle outlives
the loop process, so the store was classified before every handle had closed —
`_settle` now waits for the release. prod-f7's six-kill trial for R-F97-3 survives only
as ledger prose (prod-f7, 2026-10-20: no script or output was kept); its claim that a
pre-built `write_text` "completed every time" is refuted deterministically above — the
window is small, about 9 ms against a kill that takes ~330 ms to land, not absent.

**Agreement:** the three legs agree on the mechanism — truncation at open makes every
in-place write tearable by a kill (A: CreateFile semantics; measured: EMPTY after
open; simulated: 37 of 90 torn), and temp-then-rename removes it (0 of 90). They
DISAGREE on durability: the literature says a rename without a flush is not
power-safe on journaling file systems, and nothing on this machine can measure power
loss, so the flush is adopted on the A sources at a measured ~2 ms and E2 stays open.
The CONTEND arm qualifies the code leg: a reader that does not share delete defeats
the rename while it reads, and the fallback then writes in place exactly as before.

## 5. The design, and its two self-resolved provisionals

- Every whole-file store write under a loop goes through
  `adaptive_apex/runtime/durable_replace.py`: `write_text`, `write_bytes`,
  `write_json`, `write_texts` (a set staged first, renamed back to back).
- **R-F98-1 (PROVISIONAL):** the temp's data is flushed before the rename and the
  directory after it (`FSYNC_BEFORE_RENAME`, one switch). Alternative: atomicity only,
  ~2 ms cheaper. Recommendation: flush, on Pillai (A) and Microsoft (A); cost measured.
- **R-F98-2 (PROVISIONAL):** where a failed write is worse than a torn one — the two
  kill-switch writers, and the cache pair, whose refused publish would drop a vendor
  fetch — a rename refused past the ~311 ms retry budget writes in place, exactly as
  before F98, and returns `FELL_BACK_IN_PLACE`. Every other writer raises and leaves
  the old store. Alternative: raise everywhere. Recommendation: the fallback, because
  it is never worse than HEAD; the CONTEND arm shows it is not rare under a busy reader.
- Appends: a record written in several calls is flushed per record, so each lands as
  one write call (E1: never partial).

## 6. Break test before adopting

- Reused holdout, hindsight labels, small N per cell: no fitted parameter. The
  thresholds (I5's 40, I6's 25 ms) were fixed before the first run. N is 90 kills per
  writer; the claim "durable torn 0" bounds the rate below ~3.3% at 95%, and the
  PAUSE arm proves it at every point deterministically.
- Uncounted trials: two gate runs before the record, both stated in §4.
- Cost differences: ~2 ms a write; the busiest writer is the executor's 5 s heartbeat.
- A settled ruling re-opened: L06 / CL-61 (addendum 591) chose in-place writes under
  the lock, an ENGINEERING choice with "RULINGS: none raised", on a premise
  (`os.replace` fails 99% under readers) that F52's POSIX rename later removed.
  Addendum 132's disposable-cache ruling is untouched.
- An existing module duplicated: none. `gate_report.py`'s census asks whether a gate
  overwrites a committed RECORD; this asks whether a loop can TEAR a store. The
  writer is F52's module, extended. The closure is the one walker's.
- Scenarios the research covers that the build misses: power loss (E2, needs a rig);
  a drive that lies about flushes (E5); a torn append tail after power loss (E3);
  orphan temps after a kill (named `<store>.<pid>.tmp`, never read by a glob that
  ends in a store's own suffix).

## 7. Known gaps, carried

- The census is static and over-approximates: the alerts and executor loops reach
  every loop's script through the manager's table, which they import and never start.
- A cache pair killed BETWEEN its two renames is left mixed (a new CSV, the old
  sidecar); nothing reads the sidecar's `content_digest` against the CSV to see it.
- CL-351 (logged OPEN through the door into F98): the 17 cache readers outside the door open with plain `open`, which blocks the
  POSIX rename while they read; under a busy reader the cache publish falls back to
  in place (42 of 42 at full duty; 40 of 41 on the first run). `durable_replace.open_shared` is the remedy.
- F97's tester-only check cannot see `Path.open("w")` (it reads the mode second);
  this census sees it and covers the tester.

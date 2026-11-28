# CL-393 — the receipt chain's lock: pre-registration

Written 2026-10-26 by session adaptive-apex-oneclick-prod-2f (cluster F113-RECEIPT-CHAIN-LOCK),
BEFORE `scripts/mc_cl393_receipt_chain_lock.py` was first run and before
`adaptive_apex/reporting/receipts.py` was changed. HEAD at writing: 4ea05819.
Nothing below may be edited after the first run; a change is a dated amendment appended at the end.

## The gap (R3)

`receipts.append` verifies the chain, reads every row, takes `seq = len(rows)` and `prev = rows[-1].hash`,
and only then opens the file for append. No lock spans the read and the write. Two processes that read
the same tail both write seq N on the same prev_hash; `verify` then reads TAMPERED at the second and
`append` refuses every later row. A second race of the same shape sits in the backfill
(`scripts/receipt_events.py`): `find` then `append`, unlocked, so two backfills can receipt one event twice.

## Arms

- **HEAD** — the append and verify at 4ea05819, frozen verbatim inside the gate (the plant).
- **BUILT** — the module as built: `append` holds `locked_append.pair_lock(path)` across
  verify-read-compute-write; `append_once` does find-then-append under the same lock; `verify` re-reads
  a TORN reading once under the lock before reporting it (the settle, built ONLY under rule D1 below).
- Dropped before measuring, with reasons: a single sequencer daemon (Crosby & Wallach's single logger,
  RFC 6962's log server) — the estate has no daemon every writer can reach (the kill drill and tools
  run outside any loop), so a sequencer is a new standing loop for a 17-row store; per-writer chains
  (CL-100's measured fix for unordered logs) — the chain's meaning is ONE total order that readers
  verify end to end, so splitting it re-opens G-03's design, which is not this fault's to re-open.

## Invariants (each must hold on BUILT; each plant must turn its invariant RED)

- **I1 NO FORK.** P=6 processes x K=30 appends each, started on a barrier: the chain verifies VALID,
  holds exactly P*K rows, and no append was refused. Plant `--plant-head`: HEAD's append.
- **I2 ONE RECEIPT PER EVENT.** P=6 processes each receipt the same M=20 event keys in a seeded order:
  the chain holds exactly M rows, each key once, VALID. Plant `--plant-find-then-append`: HEAD's
  `find` followed by the locked `append` (the backfill's pattern with only the append fixed).
- **I3 READERS SEE NO TRANSIENT BREAK.** 4 writer processes append while 1 reader process calls verify in a
  loop: the built reader reports no TORN and no TAMPERED. Plant `--plant-unsettled-reader`: HEAD's verify.
  **Decision rule D1, fixed now:** the settle is built only if the HEAD reader observes at least one
  transient TORN or TAMPERED reading over the fixed seeds. If it observes none, the settle is not built,
  I3 is recorded as UNMEASURED-BY-PLANT (the plant cannot fire on this machine), and that is the finding.
- **I4 TWO SPELLINGS, ONE LOCK.** Two processes append, one through the real path and one through a
  directory junction onto it (the release model's `data/` junction): VALID, every row present. Plant
  `--plant-lock-by-spelling`: the lock kept in a separate folder keyed by the path STRING, so the two
  spellings take two locks.
- **I5 A DEAD HOLDER FREES THE LOCK.** A process takes the lock and is hard-killed while holding it; a
  second process then appends within 10 s. Plant `--plant-lockfile-exists`: a lock that is a file's
  existence (O_EXCL create, delete on release), which a killed holder leaves behind.
- **I6 A REAL TORN TAIL IS STILL TORN.** A valid chain followed by a partial line with no newline: the
  built verify reads TORN and the built append refuses. Plant `--plant-drop-torn-tail`: a settle that
  discards the partial line and reads VALID.
- **I7 SAME BYTES.** One writer, 40 seeded receipts: the built chain is byte-identical to HEAD's.
  (No plant: a format change would fail the golden pin in `tests/test_receipts_chain.py` as well.)

## Seeds and N

Fixed seeds 20261026 and 393; one fresh seed per run by `--seed` (the run day by habit). A process race
is not reproducible by a seed: the seed fixes the events and the orders; the verdict on BUILT is "holds
in every world", and on each plant "fires in at least one world", with the count of worlds it fired in
printed. A plant that fires in no world is reported as NOT FIRED, never as RED.

## Measured beside the invariants (no verdict rides on them)

- lock hold time per built append (p50, p99), the basis offered for the settle's timeout;
- per HEAD world: rows lost, appends refused, the posture reached.

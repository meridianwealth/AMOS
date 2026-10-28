# Pre-registration — F116 / CL-405: who is told when the receipt chain would refuse its next append

Written 2026-10-28 by session adaptive-apex-oneclick-prod-7a, BEFORE any code of
`append_readiness`, the alert rule or the gate exists. Amendments are appended
below, dated, each naming whose defect it fixes; nothing above them is edited.

## The question

CL-405: *"Nothing alerts when the receipt chain stops verifying."* The row
suggests the shape "an alert rule raising on a non-VALID, non-EMPTY chain".
Station 1 (reading `adaptive_apex/reporting/receipts.py` at HEAD cf60a200)
found that shape is not the condition that stops receipts:

* since CL-404 (`HEAL_POLICY = "heal"`, ruled in addendum 927) `append` first
  runs `_sync_anchor`, which REFUSES a chain that verifies VALID when it has
  DIVERGED from its mirror, or when the mirror is missing and the newest
  evidence snapshot holds more rows than the chain;
* and it HEALS a chain that does NOT verify when the chain is a strict byte
  prefix of the mirror — a torn tail whose full row the mirror holds is such a
  prefix, so the next append completes it and proceeds.

So the condition to alert on is **"the next append would be refused"**, not a
posture word. This gate measures whether a reader can say that exactly.

## Oracle

On a byte copy of each world (chain bytes, mirror bytes or none, a stated
evidence-snapshot row count or none), call the REAL `receipts.append(path, t,
kind="probe", event={...})` with `anchor_dir` pointed at the world's anchor
folder and `_snapshot_rows` returning the world's count (the CL-404 gate's own
arming). REFUSED iff it raises (ValueError, its subclass UnicodeDecodeError
included, or AppendLockTimeout). The oracle runs on the copy, so it never
touches what the detectors read.

## Arms (detectors), each run on the ORIGINAL world before the oracle

* **D0** the row's remedy: alert iff `verify(chain).posture` not in {EMPTY, VALID}.
* **D2** the existing readers composed, no new code: alert iff D0, or
  `anchor_posture(chain).posture` in {BEHIND, DIVERGED}.
* **D1** the proposal: alert iff `append_readiness(chain)["ready"]` is False.

## Worlds

Each world draws a healthy chain of 0-30 rows (the real `append` builds it,
policy "heal", so the mirror is the module's own) and then ONE hazard, drawn
uniformly from:

    none · tamper-middle · tamper-last · torn-tail (mirror holds the row) ·
    torn-tail-no-mirror · torn-tail-mirror-behind · rewind (mirror holds it) ·
    rewind-no-mirror-snapshot-short · rewind-no-mirror-no-snapshot ·
    diverge (a foreign row past a rewind) · mirror-corrupt-chain-behind ·
    mirror-ahead (a crash after the mirror's write) · mirror-partial-tail ·
    chain-deleted (mirror present) · invalid-utf8-byte · crlf-chain

N = 1,000 worlds per seed; fixed seeds 20261028, 405, 7; one fresh seed, the
run day, at the gate's recorded run.

## Invariants (all must hold for GREEN)

* **I1 exact agreement**: D1's verdict equals the oracle on every world —
  zero missed refusals, zero alerts on an append that would succeed.
* **I2 read-only**: chain bytes, mirror bytes (or absence) and the anchor
  event file are byte-identical before and after `append_readiness`, on every
  world; and a world whose chain folder does not exist gains no file.
* **I3 the rule fires on readiness alone**: `rules.receipt_chain` returns a
  candidate iff D1 reads not ready, at tier P1, on every world.
* **I4 one condition, one key**: the candidate's key is identical across two
  polls of an unchanged world, and differs between two worlds whose refusal
  differs in cause or in the chain's bytes.
* **I5 silence is never an explanation**: a chain the reader cannot read
  (simulated by a reader that raises OSError) yields a DIAGNOSTIC, never an
  empty result.
* **I6 the comparison is reported**: D0's and D2's disagreements with the
  oracle are counted per hazard (descriptive; decides nothing).

## Decision rule (fixed now)

Adopt D1 iff I1-I5 hold on every fixed seed. D0 and D2 are reported; if
either also reaches zero disagreements on every seed, D1 is NOT adopted and
the simpler arm is built instead (it duplicates nothing).

## Plants (each must turn the gate RED; the twin is the gate as built)

* `--plant-verify-only`: readiness ignores the anchor (D0's predicate) — I1.
* `--plant-no-heal-credit`: readiness refuses any chain that does not verify,
  heal or not — I1.
* `--plant-writes`: readiness runs the real `_sync_anchor` — I2.
* `--plant-unstable-key`: the rule's key carries the poll's clock — I4.
* `--plant-swallow`: the rule returns ([], []) when the reader raises — I5.

## What this gate does NOT test

A lock held past the writers' 30 s timeout is a unit test
(`tests/test_cl405_receipt_chain_watch.py`), not a world: a world would wait
30 s per draw. Delivery (quiet hours, repeat, ack) is the queue's, tested there.

## Amendment 1 — 2026-10-28, after the 60-world smoke run, before the gate's first full run

Two defects were found by running, one in the BUILD and one in the GATE. Neither
changes an invariant's words.

* BUILD: I2 failed on seed 7, world 29 (`diverge`): `append_readiness` took
  `pair_lock`, which CREATES `chain.jsonl.rwlock` where none existed. Fixed in the
  code, not the check: readiness takes the lock only where the lock file already
  exists, and reads unlocked otherwise (the residual race, a first writer
  mid-write, is stated in its docstring).
* GATE: the I2 byte window and the "no folder created" check were read AFTER the
  D0/D2 arms ran; `anchor_posture` (an EXISTING reader, not the build) takes
  `pair_lock`, which makes the folder and the lock file, so I2 then read the
  arm's writes as the build's. Both are now read immediately after the
  proposal's readers (readiness and the rule), before D0 and D2. Recorded
  because the first form would have hidden nothing and blamed the build for an
  existing reader's write; the existing reader's write is itself noted in the
  research note, not fixed here.

Smoke after both: GREEN, I1-I5 ok, 3 seeds x 60 worlds; D1 0 disagreements;
D0 and D2 disagree in both directions.

## Amendment 2 — 2026-10-28, after the fixed seeds' full run, BEFORE any fresh-seed run

A defect of this pre-registration's own: its fresh seed is "the run day", and
the run day, 20261028, is also its first FIXED seed, so the "fresh" run would
re-run a seen world set. The fresh seed is fixed now as **1028405**, drawn by
no rule from the results and run once. The gate's three fixed-seed runs and
the 200-world plant runs were all made on the file as it stood after amendment
1 plus two census-only edits that change no byte any world writes (the world's
and the oracle's files are written through `receipts._write_whole` instead of
`open`/`copytree`); the recorded run is re-made on the final file.

Fixed-seed result (3 x 1,000 worlds): GREEN, I1-I5 ok; D1 0 disagreements; D0
953 and D2 1,186, each in both directions; adopt D1.

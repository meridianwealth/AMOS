# CL-404 — pre-registration (written 2026-10-27, before the gate's first run)

Session adaptive-apex-oneclick-prod-2f. Cluster F58-TRACKED-LIVE-STORES, row CL-404.

## The question

The receipt chain (`data/receipts/chain.jsonl`) is classed F-FIXTURE and tracked in git. Standing loops append to
it. A rewound chain still reads VALID, because `receipts.verify` walks from GENESIS and every prefix of a valid
chain is valid. Measured before this file was written (scratchpad `cl404/rewind_measure.py`, live chain of 18 rows):
a rewind to 10 rows or more heals by deterministic backfill replay; a rewind to 9 rows or fewer loses both `run`
receipts permanently, changes 11 receipt ids, and leaves 3 cited ids dangling (2 in `data/runs/runs.jsonl`, 1 in
`data/health/adversarial_runs.jsonl`).

## Arms (each drives the REAL `adaptive_apex/reporting/receipts.py` and the REAL backfill `scripts/receipt_events.py`)

- **T** TRACKED: today's classification. Hazards that reach a tracked file (reset/restore of HEAD, a session commit
  carrying the chain) apply, and the chain has no anchor.
- **U** UNTRACKED only: the ruled route (reclassify, ignore, snapshot), no anchor (`HEAL_POLICY = "off"`).
- **R** UNTRACKED plus an out-of-tree anchor that REFUSES any append once the chain is behind it (`"refuse"`).
- **H** UNTRACKED plus an out-of-tree anchor that HEALS a chain that is a strict byte prefix of the anchor's mirror,
  and refuses only a chain that is not a prefix (`"heal"`, the proposal).

## Worlds

One world is 120 steps. Each step: with p=0.5 a backfillable event lands in an event store (fill 0.6, lesson 0.3,
drill 0.1); with p=0.08 the executor files a `run` receipt directly (not backfillable) and records its rcp in a
citing store; with p=0.03 the kill drill files a `drill` receipt directly and records its rcp; then the tester's
backfill runs. Hazards, each with p=0.04 a step: old-tree checkout (chain := a uniformly drawn earlier committed
prefix, or deleted when none), `clean -x` / `stash --all` (chain deleted), and in T only: `reset --hard` to the
last committed copy, and a session commit carrying the chain (p=0.05 a step). One divergence plant a world in a
random step: a foreign row written past a rewind by a writer that bypasses the module (a release on older code).
Seeds fixed: 20261027, 404, 7. N = 200 worlds a seed.

## Measures, per world

- **DANGLING**: cited rcp ids (run and drill citations) not on the final chain.
- **INVENTED**: rows on the final chain whose bytes were never written by a writer (a heal may restore only bytes
  once written).
- **REFUSED_STEPS**: steps on which an append was refused.
- **FALSE_REFUSALS**: refusals while the chain was not behind, nor diverged from, its anchor.
- **CARRIED**: session commits that carried loop-written rows (T only).
- Final posture of the chain.

## Invariants of the proposal (H must hold in EVERY world of every seed)

- H1 DANGLING = 0 in every world where no divergence plant fired before the hazard it followed.
- H2 INVENTED = 0 in every world.
- H3 FALSE_REFUSALS = 0 in every world.
- H4 the final chain verifies VALID or EMPTY in every world without a divergence plant; with one, the divergence is
  REFUSED (never healed over) until an `accept`.
- H5 CARRIED = 0 (untracked: nothing to carry).
- H6 junction: a writer through a junction onto `data/` and a writer through the live path heal from ONE mirror.
- H7 the anchor never lives in the working tree (`live_stores.home`), and an estate copy (private clone) writes no
  anchor.

## Decision rule D1 (fixed now)

Adopt H over R if and only if H1 to H5 hold in every world AND H's REFUSED_STEPS is below R's in a paired one-sided
sign test over worlds at p < 0.01 (ties to R, the conservative arm). Adopt any anchor over U if and only if U's
DANGLING exceeds 0 in at least 1% of worlds (materiality: one cited receipt in a hundred worlds). If H fails an
invariant and cannot be made honest, the fold ships U plus R, or U alone, and says so.

## Plants (each must FIRE in at least one world; a plant that fires in none is NOT FIRED, never RED)

- `no-anchor`: H with the mirror never written — H1 must fail.
- `heal-overwrites`: a heal that copies the mirror over a NON-prefix chain — H4 must fail.
- `auto-accept`: a heal that lowers the mirror to the disk on a rewind — H1 must fail.
- `refuse-everything`: refusing any difference from the mirror, the growing case included — H3 must fail.
- `skip-fixture-walk`: `live_stores.on_disk` pruning `data/receipts/` as before — the chain is absent from the
  snapshot worklist (checked separately, not by world).

## Known limit, stated before the run

An actor who can write both the chain and the out-of-tree mirror (the same account) can rewind both together.
No local anchor detects that (Memoir, Parno et al. 2011; ROTE, Matetic et al. 2017). The weekly evidence snapshot
is the only witness then, and only to its own date.

## Amendment 1 (2026-10-27, before the first run; no result had been seen)

The literature research returned after the text above was written and named two scenarios it did not cover:
- **E2 (Memoir's crash):** a writer killed between the chain's fsync and the mirror's. Added as a hazard, p=0.02 a
  step: the mirror append of one row is skipped. H3 now also requires that this never reads as a refusal.
- **E3 (a missing anchor must fail closed):** the mirror deleted while the newest evidence snapshot holds more rows
  than the chain. Checked in the unit tests, not by world (it needs the evidence branch).

And two clarifications of the world design, fixed now:
- The divergence plant fires in the ODD-numbered worlds only, at the first rewind after step 60. H1 is read on the
  even worlds and H4 on the odd ones, so neither invariant is read on a world the other's plant shaped.
- The first 30 steps are the TRACKED era for every arm (session commits there build the list of committed copies an
  old-tree checkout can bring back); the untrack act lands at step 30 for U, R and H. T stays tracked throughout.

## Amendment 2 (2026-10-27, before the first run; only one world's ELAPSED TIME had been read)

N stays at the pre-registered 200 worlds a seed, run across worker processes (one world measured at about 8 s).
Each world is drawn from its own (seed, world) key, so a parallel run is the same run. Plants were not given an N
above: each plant runs on the first fixed seed, 40 worlds, and must fire in at least one.

## Amendment 3 (2026-10-27, AFTER the first run, which read RED; written before any redesign was coded or run)

**The first run.** `gate_seeds_20261027_404_7.json`, as built with the chain written first and the mirror second:
H1 FAILED on 24 of 300 even worlds (283 cited receipts dangling), H2 to H5 held, and D1 therefore read "do not
adopt H" although H's downtime was below R's in 599 of 600 paired worlds. That record stands as written.

**The mechanism, read from the failing worlds' design, not tuned to them:** a writer killed between the chain's
fsync and the mirror's leaves a row X the mirror lacks; a rewind before the next append is then healed to the
mirror, which loses X; X is a cited `run` receipt. A later checkout of a commit copy holding X then diverges from
the mirror, which is the even-world refusals. This is the residual the literature names for any floor raised after
the write (Memoir, Parno et al. 2011: the state written after the last counter step is unprotected).

**The redesign, fixed now.** The MIRROR is written first and the chain second. A writer killed between them leaves
the mirror one row ahead; the heal then completes a row the module fully formed and the caller never received, so
no caller can have cited it, and an `append_once` caller finds it on retry instead of receipting the event twice.
A torn mirror tail (a power cut inside the mirror's write) is trimmed to its last whole row at the next sync: no
caller ever received a row that never reached the chain. The crash hazard is redefined to the shipped order: the
mirror's write lands and the chain's write does not, and the appender sees the failure.

**Measures unchanged**, with one clarification of INVENTED: a row the module wrote to the mirror is a row a writer
wrote. **Invariants, plants and D1 unchanged.** The redesign is judged on FRESH seeds 20261028, 4041 and 77 (200
worlds each), never on the seeds whose failure it was designed from; the fixed seeds are re-run and reported beside
them, and a fail on either set is a fail.

## Amendment 4 (2026-10-27, AFTER the second run, which read RED; D1 and every invariant UNCHANGED)

**The second run** (`gate_seeds_20261028_4041_77.json`, the redesign on fresh seeds): H1 FAILED on 28 of 300 even
worlds; H2 to H5 held; H's refused steps were below R's in 600 of 600 paired worlds. The fixed seeds re-run read the
same way (its record went to the scratch folder, because the first run's record already holds that name).

**Why, by trace** (`run_world(..., trace=[])`, seed 20261028, world 6, not by reasoning): every cited receipt
missing at a step's end was back at the next step's end. The failures are rewinds on a world's LAST step, read
from the raw disk before any writer ran a sync. H1 reads "not on the final chain", so a heal that runs at the next
append cannot satisfy it, and no local design can without a hook git does not provide (githooks: post-checkout
runs after the worktree is updated; nothing runs for reset, clean or stash). R3 forbids changing a check to fit a
build, so **H1 stays as written and stays RED**, and the question whether H1 is mis-specified is raised separately.

**D1 applied as written.** H is NOT adopted. The fallback D1 names is "U plus R, or U alone". R also fails H1
(184 of 300 even worlds) and, under the mirror-first order, fails H3 (a crash leaves the mirror ahead and R refuses
a chain that lost nothing: Memoir's wedge). So the fold ships **U alone**: reclassified, untracked, ignored,
snapshotted, with the anchor built and `HEAL_POLICY = "off"`. Turning the heal on is raised for Hussain.

**Two measures added for that ruling, DESCRIPTIVE ONLY, post-hoc, deciding nothing:**
- LOST_FOR_GOOD: cited receipts on neither the final chain nor the mirror.
- DANGLING_AFTER_SYNC: cited receipts missing after one more backfill at the world's end.
They are reported for the fresh seeds and the fixed seeds, and the run is recorded under its own name.

## Amendment 5 (2026-11-16, a section 46.3 repair of H1's READING; RULED by Hussain, "1", CL-565, ledger 266a429c)

**What changes.** H1 is read as **DANGLING_AFTER_SYNC = 0**: no cited receipt is missing after one more backfill at
the world's end. Before this amendment it was read as DANGLING = 0 on the raw disk at the world's end, before any
writer ran a sync. The old reading is still reported beside the verdict as `worlds_dangling_at_end`, descriptive
only. H2 to H5, D1, the plants, the arms and the worlds are unchanged.

**Why, from the record and not from a new run.** Amendment 4 found by trace that every cited receipt missing at a
step's end was back at the next step's end. The failures are rewinds on a world's last step, and no local design
can heal them before the world ends, because git runs no hook for reset, clean or stash. Under the old reading H1
was RED on every run while the chain behaved as ruled (R-CL404-2, addendum 927, which kept H1's wording "until a
section 46.3 repair rules otherwise"). On the committed records the H arm reads 24/300 and 28/300 at the end and
0 after the sync, with 0 lost for good. R reads 174, T 299 and U 300 after the sync too, so the arms still separate.

**What H1 can still catch.** Both H1 plants (`no-anchor`, `auto-accept`) lose receipts for good. Driven through
`run_world` with no change, on seed 20261027, 40 worlds each, they fail the new reading on 20 of 20 even worlds
(research/R-F118-station3-2026-11-16.md section 2, measured before the ruling).

**What it stops scoring.** A reader between a rewind and the next append sees a cited receipt missing. In
production the sync runs inside every `append` and `append_once`, so that window is at most one tester cycle.

**Order of acts.** The reading was proposed in amendment 4 (2026-10-27), before the plants were run against it.
The ruling came on 2026-11-16, and this amendment and the gate's change land as one section 46.3 act, never in
the same act as a build (R3). The gate is re-run after this amendment and recorded under its own name (`_a5`).

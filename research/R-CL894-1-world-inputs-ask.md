# R-CL894-1 — may the loop no-op gate's world hold planted inputs? The four steps

Session A3, worktree wt-A3, F239-LOOP-NOOP-GATE-LEAK / CL-894, 2026-11-20. **Sent back** by Hussain's word of
2026-11-20, *"ones which are not please send them back to finish the four step method"* (ledger 6d451fde):
R-CL894-1 was a self-resolved provisional that never ran the four steps. It stays in force as built (addendum 718)
while this runs. Nothing is built or changed by this note; it ends in one ask.

**The question.** CL-894's build (3d7fcd36, addendum 1391) gave the gate `scripts/mc_loop_stage_noop.py` a world
with inputs: ten planted daily cache pairs and `market_data.CACHE` re-pointed into the world for each drive, so the
regime-proposal stage runs on planted series. Is that harness isolation (eng, as CL-551 and CL-218 were), or is the
gate's world part of the check, so that a planted input is a change to the check under R3, which needs its own
route and ruling? The build's own reasoning is in `research/R-CL894-noop-gate-data-layer.md` (read in full first).

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone, on our own records (2026-11-20)

### 1.1 The options

- **(P)** as built: planted synthetic series (drawn from the gate's own seed by `series_for`), the cache re-pointed,
  the network tripwire armed.
- **(S)** the rejected alternative: pin `regime_proposals.sweep_once` as a recorded call; no plant, no re-point;
  the tripwire kept.
- **(E)** a defined EMPTY input: re-point the cache into the world and plant nothing; the tripwire kept.
- **(L)** a live snapshot: copy the live tree's own ten daily pairs into the world at build time; re-point and
  tripwire kept.
- **(D)** as before the build (base a319bb65): no world cache.

### 1.2 How each was measured

Each of (S), (E) and (L) is the committed gate with one edit, kept as a unified diff against
`scripts/mc_loop_stage_noop.py` at HEAD in `research/cl894_1/variant_*.diff` (applied to a temporary copy beside
the gate, run, and removed). (P) is the gate at HEAD. All four were run on 2026-11-20 in wt-A3
with `--seed 20261007 --twice`, the seed of the build's own record; (D) is the build note's measurement on
a319bb65 (its "Route" and "Measured" sections), not re-run, because re-running it fetches from the vendor.

| Option | Verdict | Calls, ledgers compared | I5 | B3 digest, twice | The regime stage, in its own log line |
|---|---|---|---|---|---|
| (P) planted | GREEN | 228, 62 | HOLDS | ece8a4f88e81ecec, STABLE | "series missing []", considered 1 |
| (S) pinned | GREEN | 228, 40 | HOLDS | 2b225a00b5483ff4, STABLE | "regime proposals sweep-end record failed: KeyError: 'skipped'" |
| (E) empty | **RED** | 228, 42 | **BROKEN**: "[one] before reached for the network (refused): eodhd.com", and the same in all four drives | ce6c737d2bc93561, STABLE | "series missing" all ten |
| (L) live snapshot | GREEN | 228, 62 | HOLDS | 9fdad23f47dfff78, STABLE | "series missing []", considered 1 |
| (D) before the build | RED | (252, 40 in the row) | ten vendor fetches a drive in a worktree; READ_FAILED in the live tree | — | fetched or failed |

With `--all-plants` (one run each, seed 20261007): (P) 6 of 6 plants caught (the build's own record, 3d7fcd36);
(L) 6 of 6; (S) 6 of 6. (E) and (D) are RED before any plant runs. The one-line summaries of every run are kept in
`research/cl894_1/run_*.txt`.

**What none of the six plants touches:** the regime stage itself. All six edit the loop's own stages (run_on
threading, an exit, the cell order, a shared list) or reach the live folder. So "6 of 6" says nothing about whether
an option would see a change in or around the regime stage, which is the stage CL-894 brought into the world.

### 1.3 Each option, broken

**(P) planted synthetic series, as built.**
- *Holds:* GREEN, STABLE, 6 of 6, the stage's real code runs ("series missing []"), and the network is refused.
- *Break P1, the double can drift.* The planted pair is written by hand in the shape `_publish` writes; if that
  shape changes, the stage reads a degraded series identically in both arms and the proof covers less with no RED.
  The only guard is `test_plant_the_regime_stage_stays_inside_the_world`'s `missing == []` (build note,
  pre-mortem 4).
- *Break P2, the input is synthetic.* The series are drawn by the gate's own `series_for` from the seed, not
  vendor data. With "considered: 1" and "raised 0", the stage ran but proposed nothing, in every drive. A change
  that alters only what the stage proposes on real data could pass.
- *Break P3, it changed the compared counts* (40 to 62 ledgers). That is what R-CL894-1 asks about: is that a
  change to the check?

**(S) pin `sweep_once`.**
- *Holds:* GREEN, STABLE, 6 of 6, no network, no new input.
- *Break S1, measured: the pin's shape is wrong the moment it is written.* The loop reads the sweep's return:
  every drive logged "regime proposals sweep-end record failed: KeyError: 'skipped'". The stub had to know the
  return's keys, and did not; the loop's own fail-safe swallowed it, so the gate read GREEN over a stage that failed
  in both arms. That is Spadini et al.'s coupling, measured on this gate.
- *Break S2:* the stage's real code is out of the proof (40 ledgers, as before the build), and it is the fourth
  hand-kept pin where three were missed (CL-215, CL-551, CL-894).

**(E) defined empty input.**
- *Break E1, measured: RED on no change.* An empty cache is a miss, a miss is a fetch, and the tripwire refuses
  it: "reached for the network (refused): eodhd.com" in all four drives. So an empty world is not a defined input
  for this layer; it is the vendor. To make (E) green the layer would need an offline mode the gate does not have.

**(L) a snapshot of the live cache.**
- *Holds:* GREEN, STABLE within a run, 6 of 6, the stage's real code runs on real series.
- *Break L1, the input is not in the tree.* The live files are rewritten daily: the three read today were written
  at 07:43Z to 07:50Z on 2026-11-20. Two runs on two days compare two different inputs, the gate's record cannot be
  reproduced from a commit, and the build note's B3 digest (stable across runs of one seed) holds only within a day.
- *Break L2, it reads the live tree from a harness.* The variant copies by an absolute path to the live tree before
  the drive; in a release, an estate copy or a clean clone, the files may be absent and (L) falls back to (E):
  RED. And copying from the live tree is the class of reach CL-551 and the live-read plant exist to refuse.

**(D) as before the build.** RED on no change: ten vendor fetches a drive in a worktree, READ_FAILED in the live
tree (build note, "Route"). F19's refactor has no proof behind it.

### 1.4 What step 1 hands to step 2

1. Only (P) and (L) give the stage a defined input and run its code; (S) runs a stub whose shape was wrong at once;
   (E) and (D) read RED on no change.
2. (L)'s input moves every day and lives outside the tree; (P)'s is in the tree and fixed by the seed.
3. None of the six plants exercises the regime stage, so no option has yet been shown to catch a change there.
   Step 4 needs a plant that does.
4. Step 2 must read what the literature and our own rulings say about whether a test's FIXTURE (its world and
   inputs) is part of the test's oracle, and whether changing it is a change to the check (R3, ARCH-06 46.3).
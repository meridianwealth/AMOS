# R-CL1297-CL1336: a running loop's code identity, read where it runs and never silently narrowed

F22-HARNESS-HYGIENE, rows CL-1297 and CL-1336. Session A5, worktree wt-A5, base 19088b8e, 2026-12-21.
Dispatched from batch B-2026-12-18 (Hussain, 2026-12-18: "approved"). Neither row is ruling-held (register
column: no).

## Route

**CL-1297, the claim with its file and quote.** `adaptive_apex/health/daemon_code.py` (base 19088b8e) computes
`fp_disk = dm._source_fingerprint(name)`, and `scripts/daemon_manager.py` hashes under
`ROOT = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))`, the tree the checker
imports, while each loop's start record carries `"root"` (its release folder) and a `source_fp` taken there.

1. Our own data answered: `data/health/harness_ledger.jsonl`, newest `HC.daemon_code` row, run_on 2026-12-21,
   AMBER, "15 of 15 running loop(s) are not on the code now on disk". Every pid record under `data/daemon/` names
   root `C:\dev\AdaptiveApex\releases\r20261207-0ba5bb7`, which is the current release
   (`data/governance/releases.json` "current": "r20261207-0ba5bb7").
2. The checker's own docstring: "one implementation, the manager's", with no word about which root. The manager's
   comment on ROOT says it is the root the manager was launched from; the checker imports a different one.

**CL-1336, the claim with its file and quote.** `scripts/daemon_manager.py` `_watched` (base 19088b8e):
`except Exception:            # never let the watch break a restart` / `derived = []`, then
`_source_fingerprint` returns `h.hexdigest()[:16]` with no mark; `release_action` returns REFUSE_TAMPERED on any
`fp_running != fp_disk`.

1. Our own data answered: `data/daemon/deploy_decisions.jsonl` holds one REFUSE_TAMPERED, 2026-11-11T04:35:39Z,
   cost_sensitivity, fp_disk 4c6f66337b99e6ea, which the row's author (A3, 2026-12-10) reproduced as the
   five-file fallback's hash over a byte copy of r20261028-c10a975. Step 2 (the docstring) states the fallback
   on purpose ("never let the watch break a restart"); step 3, its scope: it protects the restart and says
   nothing about the identity the same hash carries for the release tamper rule (CL-244, addendum 717), a later
   consumer the fallback was not written for. Clause (a): two consumers, two needs, one silent hash. The finding
   survives.

## Differential

CL-1297, three candidates:
- (a) the checker reads the wrong root. Evidence: recomputed in this session under each record's own root with
  the manager's own function, 15 of 15 equal their start fingerprints (scratchpad `m1297.py`, output below).
- (b) the loops really are stale against their release. Refuted by the same reading: all 15 run the current
  release and its files hash to their start fingerprints.
- (c) the tree's watch walker differs from the release's, so even the right root could disagree. Not the cause
  today (the tree's walker over the release root gives 15 of 15 equal), but a live risk: a walker edit in the
  tree would bring the AMBER back. It decided the design: the release's OWN manager is asked.

CL-1336, two candidates:
- (a) a resolver failure silently narrows the set: deterministic plant (below), and the 2026-11-11 refusal's
  fp_disk equal to the five-file hash (row evidence, A3).
- (b) the 2026-11-11 refusal was a real edit of the release. Refuted by the same recomputation: the full
  closure over that release reads db86c4756584b6f5, the fallback reads 4c6f66337b99e6ea = the recorded fp_disk.
  Why the resolver failed that night is not recorded and stays UNKNOWN; this build makes the next one recorded.

## Gap

**CL-1297.** Missing: a reading of a release-run loop against the code its own root holds, and a reading of
whether that root is the current release. Today, absent it, the nightly compares every release-run loop with the
working tree, reads AMBER on all of them every night, and a loop that genuinely failed to restart onto a new
release reads exactly like the healthy fourteen.

**CL-1336.** Missing: a typed "identity incomplete" state. Today, absent it, a resolver failure yields a smaller
unmarked hash, which (1) differs from the full hash although no file changed, so release mode records
REFUSE_TAMPERED and tree mode restarts, and (2) while it lasts, an edit outside the five floor files changes
nothing, so it escapes both the restart and the tamper refusal, and the deploy gate's uncommitted check reads the
same five files.

## Classification

Not a STOP class: no money, venue order, universe or compliance; no §51 or §46.3 amendment; no append-only
rewrite; no external send; no new number in a decision path (the mark is a string prefix, the action a name).
One decision path does change: a partial fingerprint now KEEPS the running process with a recorded
IDENTITY_INCOMPLETE row, where tree mode restarted and release mode recorded REFUSE_TAMPERED (which also kept the
process). CL-244 ruling 1 (addendum 717) is unchanged for every full fingerprint; its premise, two fingerprints
of the same watch set, does not hold when one is partial, so it is not re-opened.

## Pre-mortem

Assume it failed in a month. Why?
1. The nightly timed out: the foreign read walks 15 closures (1,174 files for the largest). Measured below; the
   subprocess carries a 900 s timeout and a timeout is reported as "could not be checked", not as stale.
2. A future release's manager renames `_source_fingerprint` or `LOOPS`. Then the read fails and every loop is
   AMBER as "could not be checked", worded so; not silent.
3. The read wrote `__pycache__` into a frozen release and `tools/release.py verify` failed. Guarded by `-I -B` and
   PYTHONDONTWRITEBYTECODE, pinned by a test, and checked on the live release after the measurement.
4. The health benchmark's K13 class (a loop on old code) is planted as an edit to the COPY's tree; under the
   release model the copy's start records name the real release, so the fixed checker reads the real release and
   does not see the copy edit. Before this build it was AMBER on every loop, twin included (indiscriminate).
   K13 was last scored 2026-10-02, before the release model (artifacts/health_benchmark/history.jsonl). The
   planter no longer represents the fault; logged through the door as its own row, not fixed here.
5. A loop started on a partial fingerprint stays AMBER until restarted. Intended: the identity was never taken.

## Research

The question: should a code-identity measurement be taken where the code is loaded, and what should a measurement
that could not be completed say?

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | Sailer, Zhang, Jaeger, van Doorn, "Design and Implementation of a TCG-based Integrity Measurement Architecture", USENIX Security 2004 | measure the file the process actually loads, at load, on the system that runs it; a measurement list a verifier replays | CL-1297: the witness reads the loop's own root, not a sibling copy |
| A | Saltzer and Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975 | fail-safe defaults: base decisions on permission rather than exclusion, so a mistake in the mechanism fails by refusing, which is quickly noticed, rather than by silently allowing | CL-1336: a failed derivation is a state, not a smaller answer |
| B | Linux kernel IMA documentation (kernel.org; the kernel project sells nothing, maintainers employed by vendors who sell attestation) | a measurement that cannot be trusted (a file open for write while measured) is recorded as a violation entry that invalidates the aggregate, not dropped | CL-1336: the typed incomplete state, shaped by this |
| B | **DISSENT** Adkins et al., "Building Secure and Reliable Systems" (Google, O'Reilly 2020; Google sells cloud operations), its fail-open versus fail-closed discussion | some controls should fail open so a broken control does not take the service down | argues for the original fallback; agreed for the RESTART (the floor is still returned, nothing breaks), not for the IDENTITY, which must not read as complete |
| E | how often the resolver fails in production | worth pre-registering once the reason is recorded: n = 1 known (2026-11-11), cause unknown | not run: the build makes it countable |

Sources cited from their published text as previously read; not refetched in this session. Decide on A: measure
where the code runs, and record an incomplete measurement as incomplete. B shapes the state's form (a marked entry
that cannot be mistaken for a full one). The dissent is honoured where it applies: the watch still never breaks a
restart.

## Reconciliation

- **Code** (what runs): the manager fingerprints under its own ROOT, correct inside the release; the checker
  imports the tree's manager, so its ROOT is the tree. The resolver failure is swallowed with no reason kept.
- **Vault** (what was ruled): ARCH-06 §28 / CL-244 (addendum 717): a loop runs a frozen release; same release
  with a different fingerprint is refused as tamper. CL-288 (F22 third fold) shaped the checker's holds, before the
  release model was adopted (2026-10-19).
- **Research**: identity is measured where code loads; an incomplete measurement is recorded as such.

Where they disagree, why: an unbuilt intent. The checker was written in tree mode (2026-10-02) and the release
model moved the loops' root without moving the checker's. The fallback predates the tamper rule, which inherited a
hash whose completeness it could not see.

## Measured on this tree

Derived from data, read-only (no process, store or loop touched): the 15 pid records under the live tree's
`data/daemon/`, each loop's fingerprint recomputed under the record's own root
(`C:\dev\AdaptiveApex\releases\r20261207-0ba5bb7`) by the manager's own function: 15 of 15 equal (alerts
3d450bc9e4286ea5 over 1,174 files ... venue_fees 183933282d8a1bc4 over 175). The same records under the working
tree: the 2026-12-21 harness row, AMBER 15 of 15. The fixed checker on the live records: see "Live reading" below.

## Simulation

No figure, threshold or policy number moves. The simulation leg is the planted run on the shipped path
(`daemon_code_receipt` with the real subprocess into a release-shaped folder; the real manager module's
`_watched`, `_source_fingerprint`, `release_action` and `ensure` with the resolver forced to raise).

**Simulation leg (planted run):** tests/test_cl1297_cl1336_loop_identity.py, 13 collected. On base 19088b8e's two
files: 12 failed, 1 passed (the release-action twin for full fingerprints). Of the 12, 8 are plants failing on the
fault and 4 are twins that call the new surface (`foreign_fingerprints`, `fingerprints_at`, `watch_failure`). After
the fix: 13 passed. Neighbours (test_health_daemon_code, test_daemon_code_held, test_daemon_manager,
test_release_model, test_cl1263_manager_acts_recorded, test_f97_station_alert): 55 passed.

## Break-test before adopting

1. Reused holdout: none. 2. Hindsight labels: the 2026-11-11 plant is the recorded fp_disk, recomputed by A3, not
labelled after the fact. 3. Small N per cell: n = 1 production resolver failure; the mechanism is pinned by
deterministic plants, not a rate. 4. Uncounted trials: one design; base run saved (scratchpad `cl1297_head.txt`).
5. Cost differences: one subprocess per distinct root per nightly; measured below. 6. A settled ruling it
re-opens: none (Classification). 7. An existing module it duplicates: `tools/release.py verify` re-hashes a whole
release folder against its manifest; this reads one loop's start fingerprint against its root's files and points
at `verify` in its wording. Different question, no second implementation: the fingerprint stays the manager's.

**Agreement:** all three legs agree that a loop's identity must be read in the root it runs from and that a
failed derivation is a state to record. They disagreed in the code alone: the checker kept the tree's root after
the release model moved the loops (unbuilt intent), and the fallback kept a restart alive by quietly changing what
the hash meant.

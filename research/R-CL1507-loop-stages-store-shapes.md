# R-CL1507: two store-path shapes the stage census cannot place

Session A2, F117-STAGE-CENSUS-RECEIPTS, 2026-12-22. Row: vault `05-build/open-items.md`, CL-1507 (logged by A11,
measured the same day). Claim: `tools/fold_claim.py claim F117-STAGE-CENSUS-RECEIPTS --session A2` at 5106ccc24.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/loop_stages.py` `stores_named_by` reports a bare basename
that several stores share as ambiguous unless a chain in the same file picks out ONE of them: *"a duplicate basename
named bare: resolve by a chain in the same file that names the store's directory — again only where that directory
picks out exactly one store"*. Three standing-loop modules name stores in shapes this cannot place:

* `adaptive_apex/health/decision_quality.py:289` `TELEMETRY = ("data", "tester", "telemetry.jsonl")`, joined as
  `os.path.join(repo_root, *TELEMETRY)`. `path_literals` reads chains only from `/` and `os.path.join` expressions,
  so the tuple's parts are three lone constants and `telemetry.jsonl` is bare.
* `adaptive_apex/governance/register_shape.py:585,629` `d / "index.jsonl"` with `d` built from
  `DEFAULT_STORE = os.path.join("data", "governance", "register_snapshots")` plus the register's name, and
  `adaptive_apex/governance/shared_watch.py:123,133,215,237,250` the same shape under `STORE_REL`. The directory is
  a chain, but every `index.jsonl` lies ONE runtime level below it, so the directory rule (dirname of the store ends
  with the chain) never matches.

**Steps, in order.**
1. *Own cached data.* Re-measured on the live root (section "Measured on this tree's stores"): creation and tester
   each read 3 ambiguous names at HEAD, exactly A11's three.
2. *The failing thing's own docstring.* `path_literals`: *"`chains` are '/'-joined string constants from
   `a / "b" / "c"` and os.path.join(...) expressions"*. A tuple is neither, so the miss is inside its stated scope's
   edge, not a contradiction of it.
3. *Provenance and its scope.* The rule that a duplicate basename is never matched to every store of that name is
   CL-472's (`research/R-CL472-store-basename-resolution.md`), and it is the line this build must keep.
4. *Who consumes the value.* `loop_stages.derive` feeds H32 (`run_night`): an ambiguous name is written
   UNATTRIBUTED on every receipt of that loop, and `tests/test_health_loop_stages.py::test_live_the_three_loops_derive_and_read_each_other`
   asserts `v["ambiguous"] == []`, so it is red on the live root.
5. *The store of what happened.* The stores exist and are written: 4 `register_snapshots/*/index.jsonl` and 5
   `shared_watch/*/index.jsonl` on the live root today, and both `telemetry.jsonl`.
6. *The ledger.* **CL-855 (F74, A6, 2026-11-19) met the tuple shape once already**, in `forward_expectation`'s verdict
   store, and fixed it AT THE SEAM: the module was rewritten as a joined path and
   `tests/test_cl855_gate_seams.py::test_plant_the_splatted_tuple_reads_an_ambiguous_basename` pins that the parser
   reads a splatted tuple as ambiguous. That plant is the step that answers shape 1 (below).

Step 6 answered. The defect survives for both shapes: the census cannot place the stores, and nothing explains it away.

## Differential

* **(a) Parser gap, tuple (shape 1).** `path_literals` should read a tuple of parts as a chain. Evidence against
  building it: CL-855's plant pins the opposite reading, and R3 forbids changing a check in the act of a build. Tried
  first in this build and it turned that plant RED (2 failed, 47 passed on the neighbour set), so it was reverted.
* **(b) Module seam, tuple (shape 1).** Rewrite `decision_quality.TELEMETRY` as one joined path, as CL-855 did. The
  parser already resolves it. **Chosen for shape 1.**
* **(c) Resolver gap, runtime directory (shape 2).** A bare name joined onto a runtime part, under a directory chain
  whose stores lie one level below, names that family. **Chosen for shape 2.**
* **(d) Module seam, runtime directory (shape 2).** Rewrite the two governance modules to name a full chain. Rejected:
  the middle component is the register's or the watched file's name, known only at run time; no constant can name it.
* **(e) Let the receipt carry the ambiguity (do nothing).** Rejected: the live test is red, and the 9 stores stay
  unattributed, so the census cannot say which loop reads them.

The first version of (c) read ANY bare name under a directory chain as the family. `tests/test_health_loop_stages.py::test_cl472_an_ambiguous_name_is_named_on_every_receipt_and_the_line`
went RED: a lone constant `Z = "twin.jsonl"` in a file that names `data/alpha` was resolved to `data/alpha/dup/twin.jsonl`.
That is CL-472's silent misattribution. (c) was narrowed to names the file joins onto a RUNTIME part
(`runtime_joined`), and the test is green again.

## Gap

**What is missing.** The stage census has no reading for a store family: one directory, one runtime component, one
file name. **What the system does today in its absence:** it writes those stores UNATTRIBUTED for creation and tester
every night (H32), and the live test that guards the derivation is red. A NEW unplaceable store would be lost in that
red. Shape 1 is not a resolver gap: the parser's tuple blindness is pinned (CL-855), and the module is the seam.

## Classification

Health-checker attribution and a module constant's spelling only. No money, venue order, universe, compliance, §51 or
§46.3 amendment, append-only rewrite, external send, or new number in a decision path. `decision_quality.TELEMETRY`
names the same file (`os.path.join` of the same three parts); its one reader is `os.path.join(repo_root, TELEMETRY)`.
Not a stop class. Needs-a-ruling: no (the row's own cell).

## Pre-mortem

*Assume this failed in a month. Why?*
* **A file joins a bare name onto a runtime part AND names an unrelated directory whose children hold that name.** The
  family rule then misattributes. Bounded: the name must be runtime-joined, the chain a directory, and the stores
  exactly one level under it. Twin `test_twin_cl1507_a_directory_that_holds_no_store_of_the_name_stays_ambiguous` and
  the CL-472 gate's V1 (WRONG = 0) watch it.
* **A third tuple-shaped store is written.** It reads ambiguous again, and the live test goes red: the census says so
  loudly, which is the CL-855 reading. Recorded as a follow-up, not built: retiring CL-855's plant is a check change.
* **`TELEMETRY`'s separator changes on Windows** (`data\tester\telemetry.jsonl`). Its only use is a join with the repo
  root, so the path is the same file; no caller compares it as a string (grep: one use, line 341 in the original).

## Research

The method question (how far a static reader may go in naming what a module writes) was graded for CL-472, in
`research/R-CL472-store-basename-resolution.md` section 3, and is re-scoped here. Those sources were recorded there; they
are **not re-read in full for this note** (addendum 1833), and no claim here rests on more than the scope already
quoted in that note.

| Grade | Source | Quote (from R-CL472 §3) | Scope here |
|---|---|---|---|
| A | Kildall, POPL 1973 | a value with more than one reaching definition is "not a constant" (bottom) | `runtime_joined` treats a rebound name as unknown, so it is a runtime part, never a guessed directory. |
| A, **argues the other way** | Salis et al., PyCG, ICSE 2021 | static name resolution for Python by assignment relations reaches about 99.2% precision but about 69.9% recall | Static attribution is incomplete by design. The family rule raises recall for one stated shape only and keeps precision first: every other runtime shape stays ambiguous. |
| A | Livshits et al., "In defense of soundiness", CACM 2015 | analyses are knowingly unsound; state which constructs are not handled | The handled shape is stated in `runtime_joined`'s and `stores_named_by`'s comments; tuples are stated as NOT handled (CL-855). |

**Simulation leg:** scripts/mc_cl472_store_name_resolution.py

**Simulation leg (planted run):** tests/test_cl1507_loop_stages_store_shapes.py

## Reconciliation

* **Code:** the resolver places a store by a chain that picks out ONE store (CL-472) and reads a tuple as bare
  (CL-855's plant). It has no family reading.
* **Vault:** CL-1507 asks that the three stores be placed; CL-472's rule (never every store of a name) and CL-855's
  seam fix are both on the record.
* **Research:** precision before recall (PyCG's measured trade); state the unhandled constructs (Livshits).

They disagree on one point. The row reads both shapes as a parser gap, but the ledger fixed the tuple shape at the
seam. **Why:** the row was logged from the live test's output, which cannot tell a pinned limit from a missing
mechanism. The reconciled picture is the seam for shape 1 and the resolver for shape 2.

## Measured on this tree's stores

Measured 2026-12-22 on the LIVE root's stores (`research/cl1507/measure_cl1507_live_derive.py`, read-only:
`loop_stages.derive('C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod')`). It was run with HEAD 2d88059c's code (a
`git archive` export) and with this tree's code:

| loop | ambiguous HEAD -> fix | shared stores HEAD -> fix | attributions lost |
|---|---|---|---|
| creation | 3 -> 1 | 135 -> 144 | none |
| tester | 3 -> 1 | 135 -> 144 | none |
| fabric | 0 -> 0 | 19 -> 19 | none |

The 9 new attributions are exactly the 4 `register_snapshots/*/index.jsonl` and the 5 `shared_watch/*/index.jsonl`.
The one name left ambiguous is `decision_quality.py: telemetry.jsonl`, because `derive` parses the LIVE tree's code,
where the tuple still stands. This tree's `decision_quality.py` resolves to `data/tester/telemetry.jsonl` alone against
the same live stores (`stores_named_by`, measured the same run). After landing, the count is 0 for every loop.

## Build

* `adaptive_apex/health/loop_stages.py`: the new `runtime_joined(path)` returns the store names a file joins onto a
  runtime part. In `stores_named_by`, a runtime-joined bare name that no single chain resolves names the stores lying
  exactly one level under a directory chain in the same file.
* `adaptive_apex/health/decision_quality.py`: `TELEMETRY` is one `os.path.join` chain (the CL-855 seam), with a module
  `import os`.

**What the mechanism does that the check does not require:** the live test needs `ambiguous == []` on today's stores.
The mechanism also (1) attributes every FUTURE register or watched file's index to the same family with no edit, (2)
refuses the family reading to a lone constant, a constant-joined name and a directory two levels up (three twins), and
(3) keeps CL-855's tuple plant green, so the next tuple writer is still seen.

**Simulation:** no figure, threshold or policy moves. The CL-472 gate is re-run against the shipped resolver (result
below), because it carries WRONG = 0 over its planted idioms and the live V5.

**Plants:** `tests/test_cl1507_loop_stages_store_shapes.py`, 9 tests. Run on a `git archive` export of HEAD 2d88059c:
the 4 plants are RED, 3 twins are green, and 1 twin (`a_lone_store_name_is_not_runtime_joined`) fails only because
`runtime_joined` does not exist there. With the fix, the file and its neighbours (`tests/test_health_loop_stages.py`,
`tests/test_cl855_gate_seams.py`) are 29 collected, 29 passed. Before the edit the neighbours were 18 + 2 passed.

**Agreement:** all three legs agree on shape 2 (a family is placed only by a runtime-joined name under its directory).
On shape 1 the row (a parser gap) and the ledger (a seam fix, pinned) disagree. The ledger is followed, because
changing the pinned reading would be a check change inside a build (R3). Whether the parser should read tuples is a
separate question for whoever owns CL-855's plant.

## Gate result

`PYTHONPATH=. py -3.14 scripts/mc_cl472_store_name_resolution.py` on this tree (seed 472, 2000 worlds, 1114 knowable): **GREEN**.
Shipped resolver WRONG 0, knowable-not-CORRECT 0, unknowable-not-AMBIGUOUS 0 (I6, the one-part join onto an unknown
part, which is the shape `runtime_joined` reads, stays AMBIGUOUS on all 285 worlds). V5 live: ambiguous none, attributions lost vs pre-fold none. V6 misses 0. V7 live
component links 165 -> 167, lost none. Plants P1 to P5 each fire RED.

# R-CL1149 — the loop no-op gate reads RED on two causes that are not a stage difference

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1149, 2026-12-24. Built on
31d034ffb. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/mc_loop_stage_noop.py` (31d034ffb), `_stable`:
`if callable(o) and hasattr(o, "__qualname__"): return f"<callable {o.__qualname__}>"` and otherwise
`return str(o)`; and I5's read half: *"a read of an UNTRACKED file (a live store) is RED"*. The
register row (vault `05-build/open-items.md`, CL-1149) says the gate *"has read RED on all 58
recorded runs since 2026-11-06"* on these two causes.

- Step 1, our own data: `data/governance/gate_verdicts.jsonl`, the four newest head rows for the
  gate (2026-12-23 and 2026-12-24, commits 7f9cd1f4, ce734ba0, 6efc3063, ef595fec): all RED, gate
  digest 055b4bc1. A run in this worktree (`research/cl1149/gate_head.txt`, no live stores here):
  *"I5 HERMETIC: HOLDS"*, and *"BASELINE HEAD vs working tree: DIFFERS ... I2 CALLS: call 29
  differs at character 1500040"*, before `...run_cell_pipeline.<locals>._fold_select at
  0x00000292FF90BED0>` and after `... at 0x00000292FFCD1DD0>`. Only the address differs.
- Step 2, the docstring: `_stable` says *"a callable is named by its qualified name ... and
  nothing else changes"* (CL-551). Its intent covers this case. Its test, `hasattr(o,
  "__qualname__")`, does not.
- Step 3, provenance and scope: CL-551 (A7, 2026-11-16) wrote `_stable` for bare functions. The
  partial came later, when the sweep wrapped `_fold_select`. I5's untracked-read rule dates from
  2026-10-13, the day after the stores left git. It measured four live stores, all of them in the
  loop module's own paths, which the drive re-points.
- Step 4, the consumer: the release build, the nightly promotion and every close that selects
  the gate. Each reads its RED as a stage fault that nobody owns.

**Answered at steps 1 and 2.** Cause 2 (the address) reproduces in a tree with no live store.
Cause 1 (the estate reads) needs the live stores, so it is reproduced with untracked copies
planted in this worktree (section 8).

## 2. Differential

- (a) **The loop really differs between HEAD and the tree.** Ruled out: the baseline compares
  HEAD with an identical tree, and the one difference is a memory address.
- (b) **The renderer has no rule for a callable without `__qualname__`.** Confirmed by plant P2,
  which is RED on HEAD.
- (c) **I5 is too strict.** It names untracked reads that are harmless. Ruled out: a dated
  universe snapshot or a live aux copy is exactly the Mystery Guest the rule exists for. The
  drive's verdict would move with the estate that day.
- (d) **The drive re-points the loop module and not the library readers that root themselves in
  their own tree.** Confirmed by plant P1: `hold_selection._root(None)` answered
  `c:\dev\adaptiveapex\wt-a4`, not the world.

## 3. Gap (R3)

**Missing:**
- a rendering rule for a callable known only by its address (a `functools.partial`), and for any
  other object whose string carries an address;
- the re-pointing into the world of the two library readers that resolve live stores from their
  own tree: `research/hold_selection._HOME` and `data_vendors/aux_feeds.resolve`.

**What the system does today:** the gate reads RED every night, and its RED hides any real stage
difference. A no-op proof that is always RED proves nothing. In the live tree its verdict also
depends on how many universe snapshots exist that day.

**What the mechanism does that the check does not require:**
- A partial is rendered by its function AND its bound arguments, each by the same rule. A changed
  binding still differs (twin P2b).
- Any address in any rendering is masked, not only the one in `_fold_select` (plant P3).
- The aux re-point keeps the tracked fallback, so a feed the world lacks is still read as the
  versioned input I5 allows, never silently dropped.

## 4. Classification

Engineering. The change is to a gate's harness, not to the loop, money, a venue order, the
universe or compliance. No number moves. No criterion of the check moves: I5's rule and the
baseline's IDENTICAL test are unchanged. This is the same kind of repair CL-551 and CL-894 made
to this harness.

## 5. Pre-mortem: "it failed in a month — why?"

- A third library reader rooted in its own tree reads a live store. **Caught by I5 itself,**
  which names the first such read. The note says so in the code rather than claiming coverage.
- Address masking hides a real difference that only an identity would show, such as the same
  object passed twice against two equal objects. **Accepted:** an address differs between the
  two processes for every object, so it was never comparable evidence. Equal-valued objects
  already rendered equal for every type with a value repr.
- A partial over a lambda renders `<callable <lambda>>` for two different lambdas. **The same
  limit CL-551 accepted for bare functions,** and the bound arguments still differ.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | Python documentation, functools, "partial Objects". https://docs.python.org/3/library/functools.html | "partial objects are like function objects in that they are callable, weak referenceable, and can have attributes. There are some important differences. For instance, the __name__ and __doc__ attributes are not created automatically." Also: "They have three read-only attributes" (func, args, keywords) | Why `hasattr(o, "__qualname__")` misses a partial, and what names one fully. |
| A | 2 | Python documentation, built-in functions, `id()` and `repr()`. https://docs.python.org/3/library/functions.html | id(): "CPython implementation detail: This is the address of the object in memory." repr(): "otherwise, the representation is a string enclosed in angle brackets that contains the name of the type of the object together with additional information often including the name and address of the object." | Why an address is a process's fact, not a behaviour. |
| A | 2 | the same `id()` entry, **arguing the other way** | "Return the “identity” of an object. This is an integer which is guaranteed to be unique and constant for this object during its lifetime." | Identity is real information inside one process: masking it loses "the same object" against "an equal one". Answered in section 5: across two processes it is never comparable. |

Research on record, not repeated: the Mystery Guest and hermetic-test sources cited in the gate's
own I5 comment (van Deursen et al.; Winters et al.), and `research/R-CL998-noop-gate-credential.md`
(the CL-894 and CL-998 re-pointing pattern this follows).

## 7. Reconciliation

- **The code:** the drive re-points loop-module paths, the market-data cache and the credential,
  but no library reader that roots itself.
- **The record:** CL-894 ruled the pattern, *"THE DATA LAYER IS RE-POINTED, NOT ONE MORE CALLER
  PINNED"*.
- **The research:** an address is not a value.

They disagree on one point: the register row lists *"five `data/aux` series"*, and `aux_feeds.FILES`
holds four feeds. The fifth live file in `data/aux` is `constituent_volume.csv`, which goes
through `CONSTITUENT_VOLUME`, not `resolve`. Whether the drive reads it is measured in section 8,
not assumed.

## 8. Measured

Measured on this tree (wt-A4 at 31d034ffb). The live estate's condition is reproduced by planting
UNTRACKED copies of the live stores in this worktree, and removing them after:
- the three newest `data/prospecting/universe_u-*.json` (2026-12-22, -23, -24);
- the five live files of `data/aux`.

| Run | Gate | I5 | Baseline | Verdict | Record |
|---|---|---|---|---|---|
| M1, no stores | HEAD (31d034ff's gate) | HOLDS | DIFFERS, call 29, an address only | RED, rc 1 | `research/cl1149/gate_head.txt` |
| M2, stores planted | HEAD's gate, run from an untracked copy | **BROKEN**: 7 untracked estate reads, the 4 aux feeds' live copies and the 3 snapshots | DIFFERS, call 29 | RED, rc 1 | `research/cl1149/gate_head_with_stores.txt` |
| M3, stores planted | the fix | **HOLDS**: the 4 aux feeds read as their tracked originals, which I5 names | **IDENTICAL** (196 calls, 66 ledgers) | **GREEN**, rc 0 | `research/cl1149/gate_fixed_with_stores.txt` |
| M4, stores planted, fresh seed 1157113656, `--all-plants` | the fix | HOLDS | IDENTICAL (194 calls, 62 ledgers) | **GREEN**, rc 0; **6 of 6 plants RAN and were caught** (run-on, drop-an-exit, reorder-cells, mutate-context, live-write, live-read) | `research/cl1149/gate_fixed_fresh_allplants.txt` |

M4 is the check that the repair hides nothing. The gate's own six plants, including its
live-read plant (I5's read half), are each still RED on the fixed harness.

The row's *"five `data/aux` series"*: the fifth live file, `constituent_volume.csv`, is read in
none of M1-M3. The live tree's 100 snapshots are the same reader as these 3.

Plants on HEAD (`research/cl1149/plants_on_head.txt`): 3 failed, 2 passed. Each plant failed on
its own cause. P1 read `c:\dev\adaptiveapex\wt-a4`, not the world. P2 and P3 differed only at
`0x...`. After the fix: 5 of 5 pass, with `tests/test_cl894_noop_gate_data_layer.py` 19 of 19
together.

**Simulation leg (planted run):** tests/test_cl1149_noop_gate_homes.py

## 9. Break-test

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none
  apply. This is a harness repair with no figure and no trial.
- A settled ruling it re-opens: none. I5's rule and the IDENTICAL criterion stand as ruled.
- An existing module it duplicates: none.
  - `tools/capability_inventory.py --check re-point` names 32 modules, and none of them
    re-points a library reader's home into a gate world except this gate itself. The drive's own
    CL-894 block is the pattern this extends.
  - `--check "partial render"` and `--check "stable render"` match nothing.

**Agreement:** the code, the record and the measurement agree.
- The baseline differed only by an address, and the masked rendering makes it IDENTICAL on two
  seeds.
- The seven untracked reads came from the two named library homes, and re-pointing them makes I5
  HOLD while the gate's own live-read plant stays RED.

**Disagreement:** the row counts five `data/aux` series. The drive reads four.
`constituent_volume.csv` is not read (section 7).

## 10. Proof

- Plants and twins: `tests/test_cl1149_noop_gate_homes.py`, 5 collected.
  - On 31d034ffb: 3 failed (the plants) and 2 passed (the twins), in
    `research/cl1149/plants_on_head.txt`.
  - After the fix: 5 of 5, and 19 of 19 with `tests/test_cl894_noop_gate_data_layer.py`.
- The shipped path: M2 RED, then M3 and M4 GREEN (section 8). The planted store copies were
  removed from wt-A4 after M4.
- `scripts/fix_loop.py diagnose` and `prove` refuse CL-1149 as not a live queue row, the same
  as CL-1093 and CL-1148. The plants and twins above are the proof.
- Focused set: `research/cl1100/focused.txt`, one run shared with CL-1100's build.

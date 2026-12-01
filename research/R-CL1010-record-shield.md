# R-CL1010 — a gate run rewrites committed records in place (F22 / CL-1010)

Session A5, worktree wt-A5, 2026-12-01. The row was logged by A6 (vault 835940c8, door lines 4af5c883)
and handed to A5 by amos-assistant, to build before F233. It needs no ruling (the row's own cell:
`eng`, no).

## 1. Route (R4)

**The claim, with its file and quote.** The vault row says `scripts/mc_meta_plants_fire.py` *"runs every
`scripts/mc_*.py` clean and per plant inside the tree it runs from, and at least 9 of those gates rewrite
TRACKED files under `artifacts/` in place"*, and that *"In the promotion's release, `artifacts/` is a
junction onto the LIVE tree (`governance/release.JUNCTIONS = ("data", "artifacts")`), so the same run
rewrites the live tree's committed artifacts."* The runner: `run()` calls `subprocess.run(cmd, cwd=REPO,
...)` with nothing between the gate and its tree.

- Step 1, our own data: A6's patch (C:/t/a6q2/artifact_rewrites/stat.txt) lists 9 files, +643 -1,866.
  It was measured in a worktree, wt-A6, not in a release.
- Step 2, the docstring: `release.JUNCTIONS`' own comment gives the junction's premise: *"`artifacts/` is
  append-only by standing rule, so a committed record read live is the same bytes the commit holds"*. That
  premise holds only for gates that never rewrite a record.
- Step 4, the consumers. The promotion and the release build do NOT run gates in the junctioned release.
  - `tools/release.py`, at the gate step, says: *"Run the gates in a HERMETIC export of the same commit
    over a copy of the estate, never in the candidate: inside the candidate `artifacts/` is a junction
    onto the live tree, and 143 gates still rewrite their record in place"*.
  - `tools/promote.py` calls `TR._hermetic_release(full, on, with_artifacts=True)`.
  - The close runs gates in an estate copy too (`gate_copy.py`, `handoff_check.run_fold_gates`).
  - The one `release_root` fallback in `tools/release.py` is taken only when `base_commit` is empty, and
    `gate_release` then returns NONE without running a gate.
- Step 5, the store that records what happened. The live tree shows 8 tracked artifacts modified, with
  mtimes 2026-11-03 13:07Z to 2026-11-11 16:45Z, none since. No current writer is placed in the live tree
  by this evidence.
- **Answered at step 4 by clause (a):** the row and the code contradict on where gates run, and the
  contradiction is the finding.
  - The code is what runs, and it runs every production gate path in a copy. The row's live-tree path is
    an inference that the code refutes.
  - The measured harm stands: a gate run in a TREE (a session's worktree, or any root a caller hands to
    `release_gates._default_runner`) replaces that tree's committed records.
  - The live tree is safe today only because every caller chose a copy. Nothing in the runner keeps a
    record.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check "artifact sandbox"` returned no module. `--check gate_report`
  listed 68 modules. Read:
  - `gate_report.write_record` keeps a record for a gate that CALLS it.
  - `gate_report.in_place_writers` lists the gates that do not: 124 on this tree.
  - `adaptive_apex/research/write_fence.py` and `adaptive_apex/governance/suite_store_guard.py` REFUSE writes, for harnesses and for the suite.
  - `loop_sandbox.redirect_loop_paths` (`adaptive_apex/research/loop_sandbox.py`) redirects the loop module's names only.
- Nothing redirects a gate's write over an existing record. Nothing is armed by either gate runner.
- A refusal (write_fence, suite_store_guard) would raise at the gate's write site. The gate would then
  read RED for its harness, not its subject (measured shape: a crash reads ERROR or RED in both runners).
  So reusing a refusing guard is ruled out here; its path handling (identity, spellings) is the model.

## 3. Differential (step 4)

- **G1: the release topology (`JUNCTIONS` links `artifacts/` whole).** Rejected.
  - It is R-CL244-2, a self-resolved provisional in force awaiting presentation (ledger addenda 786 and
    789). Changing it reopens it.
  - The production paths already avoid the junction for gates (§1).
- **G2: 124 gates still write in place (the `LEGACY_IN_PLACE` backlog).** Real, but not this row's gap.
  - The census ratchets the backlog down and stops new writers.
  - Migrating 124 gates is a backlog. It would also leave every runner trusting each gate's own write
    sites, which is the trust that failed.
- **G3 (taken): the runners give a gate no record boundary.** `_default_runner` and the meta sweep run a
  gate with no mechanism that keeps an existing record, so a record survives only if the gate migrated
  or the caller ran it in a copy.
  - Evidence that separates G3 from G2: the same 8 gates, run through the same runner, leave the tree
    clean once the runner arms a boundary (§5). No gate is touched.

## 4. Gap (R3)

**Missing:** a record boundary at the gate RUNNER. Every gate a runner starts, and every process that
gate starts, needs to keep `write_record`'s rule: an existing record is never replaced, and the run's
bytes go elsewhere.

**Today, in its absence:**
- one meta sweep in a worktree rewrote 9 tracked records and left 4 untracked (A6, measured);
- my own tree carried `data/runs/mc_f52_executor_writes.json` modified by a gate run from F182, the same
  class under `data/runs/`;
- the live tree is protected only by each caller's choice of an estate copy.

**What the mechanism does that the check does not require:**
- it reaches every DESCENDANT process, through a generated `sitecustomize`, and chains any earlier one;
- it shares one run's creations and redirections across its processes, so a child reads its parent's
  copy and may rewrite its parent's new record;
- it guards `data/runs/` as well as `artifacts/`;
- it names on stderr each kept record and where the run's bytes went;
- an audit hook names each write or deletion it did NOT redirect (an escape);
- it is armed in the runner, so the promotion's copy runs gain it too, as defence in depth.

The plants only require that the record's bytes survive one run.

## 5. Measured on our stores

Measured on this tree, wt-A5 at 2b448ebc, with the scratch script m1010.py in this session's scratchpad.
The gates are the 8 behind A6's 9 rewritten records. Each ran once through `release_gates._default_runner`
(shielded), then once plainly (unshielded). The plain leg's rewrites were restored from HEAD after each
gate.

| Gate | rc shielded | rc plain | tracked files modified, shielded | tracked files modified, plain | records kept (stderr) | s shielded / plain |
|---|---|---|---|---|---|---|
| mc_barclose | 0 | 0 | 0 | 1 (`artifacts/mc_barclose.json`) | 1 | 2.9 / 7.0 |
| mc_cited_values | 0 | 0 | 0 | 1 | 1 | 1.4 / 8.7 |
| mc_append_only_monitor | 0 | 0 | 0 | 1 | 1 | 80.5 / 78.9 |
| mc_ai_governance_compare | 0 | 0 | 0 | 1 | 1 | 2.9 / 8.4 |
| mc_cache_pair_write | 0 | 0 | 0 | 1 | 1 | 91.8 / 109.4 |
| mc_cl140_holdout_discipline | 0 | 0 | 0 | 1 | 1 | 6.9 / 15.4 |
| mc_cl163_promotion_judge_check | 0 | 0 | 0 | 0 (rewrote identical bytes) | 1 | 102.7 / 65.3 |
| mc_splice_seam_repair | 0 | 0 | 0 | 2 (`artifacts/splice_seam_2026-10-08/` x2) | 2 | 2.0 / 18.1 |

- **Same verdict:** 8 of 8 gates read the same rc in both legs.
- **Nothing rewritten:** shielded, 0 tracked files modified; plain, 9 across 7 gates.
- **Named:** every kept record is named on stderr, 9 in all.
- **Run time:** no cost beyond run-to-run noise. The shielded leg ran first, so its cache was colder.
  The one gate slower shielded (mc_cl163, +37 s) varies run to run by its own subprocess count.
- **Coverage:** A6's other two files (`splice_seam_2026-10-09/`) come from a writer not in this set.
  They follow the same shapes, and the backlog census covers them.
- **Scope:** the measurement covers this tree only. The live tree was not touched, and it is not
  where gates run (§1).

## 6. Classification (step 6)

None of the delegation interval applies:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no external send;
- no new number in a decision path.

It is not an append-only rewrite. It is the opposite: it stops one. R-CL244-2 is untouched, because a NEW
record still lands through the junction where the gate wrote it. Engineering; no ruling.

## 7. Pre-mortem (step 7)

*Assume this failed in a month. Why?*

- **(a) A gate's verdict moved, because it reads its own record in a way the redirect misses.** Example:
  a non-Python child, or C code, reads the path.
  - Python children are covered: the redirect list is shared (`test_twin_a_child_reads_its_parents_redirected_record`).
  - C-level readers are a stated limit.
  - The 8 real gates read the same rc in both legs (§5).
- **(b) A gate writes through C code, so the record is rewritten anyway.** The audit hook names it on
  stderr as an escape. It does not prevent it. That is a stated limit, and the census of in-place
  writers still stands.
- **(c) A gate DELETES a record.** Named as an escape, not prevented
  (`test_a_deletion_is_named_as_an_escape_not_hidden`). Refusing a deletion would turn the gate RED for
  its harness. The backlog's `rmtree` and `remove` sites were read: 14 and 7 gates, on temporary folders.
- **(d) A session reads the record after a sweep and expects the sweep's bytes.** The stderr line names
  the scratch path. `gate_report keep` is the existing route to promote a run to a NEW record.
- **(e) The sitecustomize shadows the sealed lane's own.** It is chained, never shadowed
  (`test_an_earlier_sitecustomize_is_chained_not_shadowed`).
- **(f) Interpreter start-up cost.** One generated file and one file-path import per Python process.
  The per-gate seconds are in §5.

## 8. Research (step 8)

Not re-fetched for this row. Each quote was fetched and graded in an earlier note in `research/`
(write_fence's CL-85 notes, R-CL378, R-CL411), and is carried with its grade.

| Grade | Source | Verbatim or carried reading | Scope |
|---|---|---|---|
| A | Bazel, "Test encyclopedia" (normative spec for `bazel test`) | tests "ought to access only those resources on which they have a declared dependency"; `TEST_TMPDIR` is an "absolute path to a private writable directory" | A run writes to a private place, not to the inputs it reads. The scratch is that place. |
| A | Dower, PEP 578, 2018 | *"hooks added from Python are only for the current interpreter"* | An audit hook does not reach a child, so arming must happen in each child (the `sitecustomize` route). The hook is a tripwire, not a boundary. |
| A | Gruber, Lukasczyk, Kroiß, Fraser, ICST 2021 | a "polluter" "changes a shared state" another reads | A gate that rewrites a cited record is a polluter of every later reader of that record. |
| A | (argues the other way) Gyori, Shi, Hariri, Marinov, ISSTA 2015 (PolDet) | detects polluters by comparing heap and file-system STATE before and after a test; 194 of 324 flagged were relevant | Detect-after, rather than prevent. Reconciled: the live tree has concurrent readers, so a record rewritten and then restored is read wrong in between. Prevention is kept, and the stderr line is the detection half. |
| A | (argues the other way) Saltzer & Schroeder, *complete mediation* | every access checked, no bypass; an exemption is a bypass of the check | New files pass unredirected, which is a bypass. Reconciled: a new file replaces nothing, and R-CL244-2 wants new records in the one record. The bypass is exactly the set `write_record` itself admits (exclusive create). |

**Decided on A, shaped by the contrary pair.** Bazel's private writable directory is the design. PEP
578's scope is why arming happens per process. PolDet is why the escape line exists.

## 9. Reconciliation (step 9)

- **Code** (what runs): production gate paths run in estate copies. The two runners themselves keep no
  record, and 124 gates write in place.
- **Vault** (what was ruled):
  - S6 makes `artifacts/` append-only.
  - CL-204 and CL-205 built `write_report` and `write_record` so a gate cannot replace a record.
  - R-CL244-2 links `artifacts/` whole, on the premise that records are never rewritten.
- **Research:** a run writes to a private place.

Why they disagree, cause by cause:
- **An unbuilt intent.** CL-204/205 made the rule a gate opts into, and the backlog never opted in.
- **A stale document.** The row's live-tree path was inferred from `JUNCTIONS` without reading the
  callers, which had already moved gates into copies on 2026-10-20 for this very reason.

## 10. Simulation leg (step 13)

Not applicable as a Monte Carlo: no figure, threshold or policy moves. The input space is the write
shapes the backlog uses, measured over the 124 gates: 88 `write_text`, 42 `open` in w or a, 1
`os.replace`, 3 `shutil.copy`, plus `os.open` with `O_TRUNC`. Each shape is a planted case. So are a
Python child, a run record under `data/runs/`, a deletion and a chained `sitecustomize`. The real-gate
leg is §5.

**Simulation leg (planted run):** tests/test_cl1010_record_shield.py

## 11. Contract (step 11)

- **Goes quiet:** a gate run through `release_gates._default_runner` or `scripts/mc_meta_plants_fire.py`
  leaves no tracked file under `artifacts/` or `data/runs/` modified, in any tree. Due by the next sweep
  after this lands.
- **Must not move:**
  - every gate's exit code (§5; `test_twin_a_red_gate_stays_red`);
  - a NEW record lands in place (R-CL244-2);
  - `gate_report.write_record`'s own behaviour;
  - the census ratchets.
- CL-1010 is not a row in `scripts/fix_loop.py` (*"only the checker opens rows"*), so the contract is
  recorded here.

## 12. Build (step 17)

- `adaptive_apex/governance/record_shield.py` (new, stdlib only, loadable by file path):
  - `arm`, `arm_from_env`, `child_env` and the generated `SITECUSTOMIZE`;
  - wrappers over `open`/`io.open`, `os.open`, `os.replace` and `os.rename`;
  - the audit-hook tripwire and the stderr report.
- `adaptive_apex/governance/release_gates.py` `_default_runner`: the gate's env is armed, with scratch
  under the run's own scoped root, guarding the tree the gate runs in.
- `scripts/mc_meta_plants_fire.py` `run`: the same, with a scratch per gate run (so a planted run never
  counts the clean run's creations as its own), and guarding the gate's own tree.
- `adaptive_apex/governance/gate_report.py` `NON_RECORD_SITES`: the shield's one copy site is declared.
  It copies FROM a record into scratch.

## 13. Proof (step 18)

- **Plants first.** `tests/test_cl1010_record_shield.py` has 19 tests. With the module present and the
  two runners unwired (HEAD's runners): 14 failed and 5 passed. Every failure was the record's bytes
  replaced, or the kept-record line absent. The 5 that passed were the two new-record twins, the chain
  test, the stdlib-only test, and the child-rewrites-its-parent's-new-record twin.
- **After the wiring:** 19 passed.
- **Focused set:** the 40 test files naming `release_gates`, `mc_meta_plants_fire`, `gate_report` or
  `record_shield` (`py -3.14 -m pytest -n 6`), 567 collected, 567 passed.
- **Censuses:**
  - `gate_report.record_writers` over the new sources names no new writer: the shield's one copy site is
    declared;
  - `stale_site_declarations` is empty;
  - `in_place_writers` is unchanged.
- **Real gates:** §5.

## 14. Break-test (step 14)

- **Reused holdout, hindsight labels, small N, uncounted trials:** no estimate is fitted; not
  applicable.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none.
  - R-CL244-2 (junctions whole) keeps its stated reason: new records land in the one record.
  - CL-204/205's rule is applied, not changed.
- **An existing module it duplicates:**
  - `write_fence` and `suite_store_guard` REFUSE, and refusing turns a gate RED for its harness. This
    REDIRECTS, which neither does.
  - `write_record` is the same rule for a gate that calls it. This is the runner-side twin for the 124
    that do not, and it retires as the backlog empties.

**Agreement:** code, vault and research agree that a run must not replace a record and must write to a
private place. They disagreed on WHERE the harm lands. The row placed it in the live tree, and the
code's callers already keep it out of there. They agree it lands in any tree a runner is handed, which is
what this closes. No leg disagrees with the build.

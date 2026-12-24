# R-F108: what the loops execute and the release does not name: cached bytecode, and the charter's checker (F108-ENVIRONMENT-PINS: CL-1355, CL-1243)

Session A9, worktree wt-A9, 2026-12-24. Built at base f2516d499 under the fold claim taken at build start
(066b8a285, synced to f2516d499 before the first edit). Dispatched from batch B-2026-12-24a. Tier 3,
`eng`. These are register rows, not fix-loop queue rows: `fix_loop.py take CL-1243` answers *"not a live
row in the queue"*. So the drill's `diagnose`, `contract` and `prove` verbs have no row to act on, and
this note carries their content.

## 1. Route (R4)

* **CL-1355.** The claim is in `05-build/open-items.md`, row CL-1355: *"`release.verify` cannot see the
  bytecode Python actually runs: `_walk_files` skips every `__pycache__` folder"*.
  * Step 2, the code's own comment, `adaptive_apex/governance/release.py` `_walk_files`: *"`__pycache__`
    is the interpreter's, not the commit's: the manager launches release loops with
    PYTHONDONTWRITEBYTECODE=1"*. That flag stops the interpreter WRITING bytecode. It does not stop it
    READING bytecode.
  * Step 5, what the interpreter does: CPython 3.14's `importlib/_bootstrap_external.py`,
    `SourceLoader.get_code` (read on this machine). It returns `_compile_bytecode(...)` of the cached file
    whenever `_validate_timestamp_pyc` passes (source mtime and size), or a hash pyc validates. When that
    happens it never reads the source.
  * **The claim SURVIVES.** It is reproduced on the unchanged code in section 4.
* **CL-1243.** The claim is in the row: *"`l_emitter._identity_gate` loads and executes the charter's
  `scripts/check_invariants.py` from the sibling tree ... an ABSENT checker skips the gate"*.
  * Step 2, the gate's docstring: *"Guarded: an absent checker skips (the charter may not carry Phase 1
    yet)"*.
  * Step 3, the scope of that provenance: the guard was written for a charter that did not yet carry the
    checker. That is no longer the case: the checker has been in the charter since commit 1a6a2d1.
  * Step 4, who consumes the result: `render_l` blocks the emit on any violation.
  * **The claim SURVIVES.** It also extends: the gate loads the checker through
    `spec_from_file_location`, which is the same SourceLoader. So the charter's tracked
    `scripts/__pycache__/check_invariants.cpython-314.pyc` is what runs whenever its header matches. That
    is CL-1355's mechanism, one tree over (section 4).

## 2. Check what exists (S3)

`tools/capability_inventory.py --check` was run for four terms:

* `bytecode` and `pycache` return `path_inventory.py`, `suite_store_guard.py` and `write_fence.py`. All
  three concern pyc WRITES. None of them decodes a pyc.
* `charter` returns 46 modules. None of them pins the charter.
* `check_invariants` returns nothing.
* Grep for `MAGIC_NUMBER`, `marshal.loads` and `source_hash` across `adaptive_apex/`, `scripts/` and
  `tools/`: nothing.

The build reuses rather than duplicates:

* `release.blob_id` and `_is_junction`;
* the stamp-outside-the-manifest pattern of `ENVIRONMENT_KEY`;
* the adopt refusal shape of `_env_refuses` (R-CL365-1: a plain adopt refuses, and `--interim` names
  the act);
* the nightly question `HC.release.environment` (`health/environment_pins.py`), which already reads the
  current release between adoptions.

## 3. Differential

1. **(chosen) The identity covers sources, while the executor runs caches and an unpinned sibling
   file.** Evidence: the plants in section 4 run on the unchanged code.
2. **A cache already lies today, which would make this a present defect rather than a latent one.**
   Separated by measurement: 383 pyc in the current release and 3,660 in its environment, and **0
   DIFFERS** in either (section 4). The rows' latency stands.
3. **Prevention at launch would be the right locus, not detection in verify.** For example, launch the
   loops with `PYTHONPYCACHEPREFIX` pointed at an empty folder, so that every import compiles from
   source.
   * Rejected as this build's reading. The prefix also redirects the stdlib and site-packages, so every
     loop start would recompile all of them. It would also leave `verify`, the row's named witness,
     blind.
   * It is recorded as an alternative, not built.

## 4. Gap (R3), and the measurement on our stores

**Missing:**

* (CL-1355) No reader compares a cached pyc that the interpreter would load with its source.
* (CL-1243) Nothing records which checker or bridge files a release ran beside.
* (CL-1243) Nothing refuses a moved or absent checker.
* (CL-1243) The release gate has no charter to run the bridge tests against.

**What the system does today without them:**

* `verify` reads OK over a forged pyc that runs.
* The identity gate runs whatever checker bytes, or whatever checker pyc, is on disk.
* With no checker on disk, the identity gate is off without a word.
* The bridge tests are SKIPPED in every gate.

**Measured on this tree.** The figures below are derived from data, and each names its file.

* `research/data/R-F108/plants_on_head.txt` is the unchanged code at f2516d499, run from a `git
  archive`, with the script `plants_on_head_semantics.py`.
  * `CL-1355 plant: verify ok = True []`.
  * The twin: the gate on the real checker reads `['I9']`.
  * A forged checker pyc: the gate reads `[]`.
  * An edited checker: the gate reads `[]`.
  * An absent checker: the gate reads `[]`.
  * The new test file on HEAD: 21 failed, 1 passed. The failures are the missing API and the planted
    behaviours.
* `research/data/R-F108/bytecode_census_current_release.txt` covers release r20261207-0ba5bb7.
  * It holds **383** cached files: HONEST 382 and ORPHAN 1. The orphan is the torn temporary
    `split_records.cpython-314.pyc.1906049811280`.
  * They were written on nine days between 2026-12-08 and 2026-12-24, 63 of them today. The audit
    counted 166 on 2026-12-10. **The folder is written to after adoption, every week.**
  * The charter's `check_invariants.cpython-314.pyc` reads HONEST, which means it **is what the gate
    runs**.
  * The charter pin as built: commit 1a6a2d1, checker blob 12cd517fd1cc, no interface file differing from
    its commit.
* `research/data/R-F108/bytecode_census_release_env.txt` covers the release environment
  `_env/d444991f2ac3817a`. It holds 3,660 cached files: HONEST 868 and STALE 2,792, read in 8.4 s.
  * F112 states that it copies these files *"and counted, not verified"*.
  * A STALE file is never loaded, so those 2,792 modules are recompiled at every loop start (section 11).
* `research/data/R-F108/verify_current_release.txt` is the new verify on the real release: VERIFIED.
  * bytecode: 383 (HONEST 382, ORPHAN 1);
  * the release environment's bytecode: 3,660 (HONEST 868, STALE 2,792);
  * `charter: UNPINNED` (built before this fix).

## 5. Classification

None of the stop classes applies:

* no money;
* no venue order;
* no change to the universe or to compliance;
* no §51 or §46.3 amendment;
* no append-only rewrite;
* no external send;
* no new number in a decision path.

**Is the emit block on a moved checker a ruling?** Engineering, because the rule is derived and none is
new:

* The gate's own text since Phase 1 is *"an unevaluable checker is itself reported ... blocking on the
  side of caution"*. A checker that is not the pinned one is unevaluable against the release's evidence.
* The absent-skip stands where nothing is pinned, so G1's *"existing behaviour stands"* holds for the
  working tree and for the current release, which is UNPINNED.
* The adopt refusal is R-CL365-1's shape, already ruled for the environment, applied to a second
  environment input.

RULINGS: none. **Proceed.**

## 6. Pre-mortem

*"The fix failed within a month: why?"*

1. **A legitimate charter edit silently stalls the page.** The emit blocks, and the reason is written
   to `data/health/emit_violations.jsonl`, never dropped. The adopt prints `charter: MOVED`, so the
   remedy is a new release. *Residual:* nothing pages anyone on a blocked emit except the page's own
   STALE line (section 11).
2. **`verify` starts failing on harmless caches.** Only DIFFERS refuses. STALE, FOREIGN, REJECTED and
   ORPHAN are counted, and are tested as allowed (`test_foreign_tag_rejected_magic_and_orphan_...`,
   `test_a_stale_pyc_runs_nowhere_...`).
3. **The code comparison false-alarms on an honest pyc.** Code `==` compares flags. The first test run
   proved it: the test file's own `from __future__ import annotations` leaked into a `compile()` and
   read DIFFERS. `classify_pyc` compiles with `dont_inherit=True`, as importlib's `source_to_code` does.
   Against the real release it read 382 HONEST and 0 DIFFERS.
4. **A forged pyc is planted after adoption, and nobody runs verify.** The nightly
   `HC.release.environment` now reads the same bytecode, born in SHADOW like the question itself.
5. **The gate's charter copy writes the live page.** It copies only `bridge/`, `scripts/` and
   `contract/` (no `state/` and no `__pycache__`) into a temporary folder that is removed when the gate
   ends. `APEX_CHARTER_ROOT` is restored. Both are tested.
6. **The pin false-flags a CRLF checkout.** A raw blob of a CRLF working file never equals the commit's
   LF blob. This was found on the first run: `differs_from_commit` named `check_contract.py`, which git
   calls clean. It now reads `git --no-optional-locks status`.

## 7. Research, graded

The research leg was run on 2026-12-24. Full texts were used wherever they could be read. A source
read only as an abstract is marked NOT USED.

| Grade | # | Source | Read | Finding, and its scope |
|---|---|---|---|---|
| A | 1 | PEP 3147, "PYC Repository Directories" | full | *"The timestamp is used to make sure that the pyc file match the py file"*; *"Python will import a lone pyc file if it lives where the source file would have been"*. Scope: staleness and coexisting versions, nothing on integrity. A lone pyc outside `__pycache__` is in the manifest already, so verify catches it. (grade as read: A (normative design)) |
| A | 2 | PEP 552, "Deterministic pycs" | full | *"Python will simply load the pyc without checking the hash of the source file"* (unchecked); *"Security of the hash is not a concern"*. This is why an UNCHECKED hash pyc is compared whatever its header says. (grade as read: A) |
| A | 3 | Python Language Reference §5.4.6, "Cached bytecode invalidation" | full | *"For unchecked hash-based .pyc files, Python simply assumes the cache file is valid if it exists"*. It settles which files `classify_pyc` must treat as loaded. (grade as read: A (normative)) |
| A | 4 | Thompson, "Reflections on Trusting Trust", CACM 27(8), 1984 | full (transcription, no figures) | *"No amount of source-level verification or scrutiny will protect you from using untrusted code"*. Scope: a compromised compiler. It also implies that the interpreter doing the check is itself trusted, a limit stated in section 11. (grade as read: A) |
| A | 5 | Lamb & Zacchiroli, "Reproducible Builds", IEEE Software 2022 (arXiv 2104.06020) | full (HTML) | Inputs' *"versions ... are recorded in a .buildinfo file"*, and a mismatch means *"unreproducible or ... tampered"*. Scope: build-time inputs. A run-time load from a working tree is an extension, not its claim. (grade as read: A) |
| B | 6 | in-toto specification (the project's spec of its own tool, which is free; its maintainers promote it) | full less ~8k characters | Materials and products are recorded as hashes and checked against a layout. It names its own gap: *"does not protect against attackers replaying older, as-yet unexpired layouts"*. (grade as read: B (promotes in-toto)) |
| A | 7 | Kula et al., "Do developers update their library dependencies?", EMSE 2018 (arXiv 1709.04621) | full (HTML) | **Against pinning:** *"81.5% of our studied systems still remain with an outdated dependency"*. Updating is effort done in *"'spare time'"*. Scope: Maven libraries. (grade as read: A) |
| E | 8 | Rahman, Marley, Enck & Williams, arXiv 2510.08609v2 (preprint) | full main text | **Against exact pinning:** floating constraints are less likely to leave a dependency outdated or vulnerable. Its own remedy is still a lockfile, a recorded identity. Its conclusion contradicts its abstract on one point. (grade as read: E (preprint, worth testing)) |
| NOT USED | 9 | Torres-Arias et al., "in-toto", USENIX Security 2019 | not readable (the PDF did not parse; the page has the abstract only) | Not used. #6, the specification, was read in its place. (grade as read: **NOT USED**) |

**The other way:** #7 and #8 argue that a pin goes stale and costs effort to move. Both shaped the
build:

* The pin is a record, and it refuses only a plain adopt. A moved charter is adopted by building a new
  release, which re-pins it, or with `--interim`, which names the act.
* The pin never freezes the charter's own development.

## 8. Reconciliation

* **Code against vault.** The vault's CL-244 model promises that *"the standing loops run the adopted
  commit and nothing else"* (addenda 717/783). The code ran two things outside the commit: caches and
  the charter checker.
  * WHY: an **unbuilt intent**. `_walk_files` excluded `__pycache__` for a sound reason, that the
    identity must not change when a hand run leaves a cache, and nothing compensated on the read side.
  * The `_identity_gate` guard is a **stale document**: its *"may not carry Phase 1 yet"* stopped being
    true when the charter shipped the checker.
* **Code against research.** #1-#3 agree with the code that was read: the header decides what loads.
  The verify comment's premise was an **assumption the specification overturns**:
  `PYTHONDONTWRITEBYTECODE` governs writes only (#3).
* **Vault against research.** §39 asks that *"the active implementation must be reproducible from a
  clean release manifest"*. #5 supplies the method: record every input's identity at build, and read a
  mismatch as unreproducible or tampered. The charter pin is that method applied to a run-time input.

## 9. Simulation leg

No figure, threshold or policy in a decision path moves, so step 13's gate is not owed. The
own-measurement scripts and records are in `research/data/R-F108/`.

**Simulation leg (planted run):** tests/test_f108_charter_pin_and_bytecode.py

The planted runs, each with a GREEN twin on the same path:

* A forged timestamp pyc beside an untouched source. The test first proves that a fresh interpreter
  runs it (`PLANTED` is exposed), then shows that verify fails.
* An unchecked hash pyc.
* A checked hash pyc, forged.
* An optimised (`opt-1`) forgery.
* A forged pyc in the release ENVIRONMENT, read by verify, by adopt and by the nightly question.
* An edited checker, an absent checker, and a forged checker pyc: each one switched the gate off on HEAD.
* A charter moved after the pin. Adopt refuses it for the bridge, for the checker, and for a deletion.
* The gate's suite. On HEAD it had no charter. It now has a copy, and the copy carries no `state/` and
  no `__pycache__`.

**The obvious fix, and why it was wrong:** comparing the pyc's BYTES with a fresh
`py_compile`.

* Marshal output differs across honest compiles (FLAG_REF reference sharing). The audit measured 5 of
  166 honest files that were not byte-identical.
* So the comparison is on the unmarshalled code objects, which CPython compares field by field
  (`code_richcompare`), including flags. Pre-mortem 3 is the evidence that the flags matter.

**Scenarios the research covers that this misses:**

* #4: a compromised interpreter. The checking interpreter is trusted.
* #6: the replay of an older pin. A rollback adopts an older release on purpose, and its own pin is
  read against the charter as it is now. That is the right reading.

**Agreement:** the three legs AGREE that the loops ran bytes their release did not name:

* code: verify skipped `__pycache__`, and the gate loaded an unpinned checker through the import system;
* stores: 383 and 3,660 cached files that nothing ever read, and the folder written to on nine days
  after adoption;
* literature: #1-#3 say the header alone decides, and #5 says to record every input at build.

They AGREE that no cache lies today (0 DIFFERS). They DISAGREE on one point, the cost of pinning
(#7, #8). The build answers it by refusing a plain adopt, never by freezing the charter.

## 10. What the build does that the checks do not require (R3)

* **The release ENVIRONMENT's caches are read too.** F112 had declared them *"copied and counted, not
  verified"*. Verify and adopt now refuse a forged one, and so would the nightly question.
* **The nightly question reads the bytecode between adoptions** (`HC.release.environment`). Verify
  remains a hand act.
* **The gate's checker runs from the bytes it compared**, never through the import system. This closes
  the charter-side pyc route, which neither row named.
* **The gate's suite exercises the bridge.** The four `test_charter_bridge_input_ids.py` tests were
  SKIPPED in every gate. They now run against a copy of the pinned charter, and a GREEN-to-SKIP shows
  as a regression (CL-370).
* **Every class of cache is named and counted** (HONEST, DIFFERS, STALE, FOREIGN, REJECTED, ORPHAN), so
  an absent reading can never pass for a clean one.

## 11. Leftovers

* LIMIT: the scheduled task 'AMOS Bridge' runs `bridge/serve.py` from the charter working tree, not from
  any release. That is the charter's own deployment and an operator act. The pin and the gate now read
  `bridge/serve.py`, but nothing here moves the task.
* LIMIT: a blocked emit is recorded in `emit_violations.jsonl` and shows as the page going STALE. No new
  alarm was added.
* LIMIT: 2,792 STALE caches in the release environment are recompiled at every loop start, because the
  clone copied the sources with new mtimes. This costs start-up time only. It is never a correctness
  issue.
* LIMIT: the checking interpreter is trusted (#4). The base interpreter's stdlib caches live outside
  both the release and its environment, and F108's interpreter digest is their witness.
* LIMIT: `PYTHONPYCACHEPREFIX` in the loops' environment would move the cache read outside the folder.
  It is unset on this machine (2026-12-24), and `daemon_manager` does not set it.

## 12. Break test (drill step 14)

The seven pre-adoption items:

* **Reused holdout:** none. Nothing is fitted.
* **Hindsight labels:** none.
* **Small N per cell:** stated. 383 and 3,660 real files, one real release, and one charter commit. The
  plants cover every load path the specification names.
* **Uncounted trials:** none. No strategy is scored.
* **Cost differences:** none.
* **A settled ruling it re-opens:** none.
  * The identity still excludes `__pycache__`, as `_walk_files` intends.
  * R-CL365-1's adopt shape is reused, not changed.
  * The absent-skip stands where nothing is pinned.
* **An existing module it duplicates:** none (section 2). It extends `release.py`, `tools/release.py`
  and `environment_pins.py` in place.

### Break test F108-ENVIRONMENT-PINS#1
- attack the check's own claim :: `tests/test_f108_charter_pin_and_bytecode.py` `test_plant_a_forged_pyc_beside_an_untouched_source_fails_verify` (it first proves that the interpreter RUNS the plant, then that verify fails)
- include files I did not write :: `research/data/R-F108/closure_set.txt` (the selector's closure set over the four changed paths)
- vary the world size :: `research/data/R-F108/bytecode_census_release_env.txt` (3,660 files) against `research/data/R-F108/bytecode_census_current_release.txt` (383 files)
- try the obvious fix and show it is wrong :: section 9: byte comparison is refuted by the audit's 5 of 166 honest non-identical files, and the `dont_inherit` flags case is in pre-mortem 3
- run it where I did not write the tests :: `research/data/R-F108/verify_current_release.txt` (the real release r20261207-0ba5bb7 and its environment)
- reproduce on the unchanged code first :: `research/data/R-F108/plants_on_head.txt` (f2516d499: verify OK over the forged pyc, and the gate `[]` on a forged, an edited and an absent checker)
- walk it on the AST, not on a string :: NOT PERFORMED (nothing here reads source text; the pyc reader compares code objects)

# R-F21-governance-tooling — three rows: a short hash read as a fixed string, a merge-forward outside the ledger's lock, a landing that never imports what it lands

Cluster F21-GOVERNANCE-TOOLING, rows CL-360, CL-453, CL-533. Session A5, worktree wt-A5. Researched 2026-11-12 at HEAD b7a988a3, before any claim (amos-assistant, 2026-11-12: F21 is tier 1 and ALONE, so research only until F98 and F58 land).

## 1. Route (R4, in order)

- **CL-360.** The claim: *"The DONE index compares a row's hand-written short commit hash with git's AUTOMATIC abbreviation by string equality"*. The row cites `adaptive_apex/governance/done_index.py` (`COMMIT_REF`) and `tests/test_done_index.py` (*"assert verdict.commit == \"9b0f0a2\""*).
  - **Step 2 (the failing thing's own docstring) answers half of it.** `tests/test_done_index.py` `_same_commit` reads: *"Resolved by git, never compared as text (2026-10-23, F22) ... The module was right; it resolves cited hashes through git."* The three asserts are struck and now compare by identity, and `test_a_commit_is_compared_by_identity_never_by_its_abbreviation` pins the 7- and 8-character forms of one commit as equal. **So the test half of the row is repaired, and the row was never given a disposition.**
  - **Step 4 (who consumes the value).**
    - `done_index.verify_item`'s named-commit path passes the cited text to `_commit_touches`, which runs `git show --name-only --format= <cited>`. Git resolves a prefix, so the length change does not break it.
    - `adaptive_apex/health/order_freshness.py` `freshness_of` compares `locator_commit == head`, where `head` is `rev-parse --short HEAD`. On a length mismatch it falls through to `git diff --quiet <locator> HEAD`, which resolves both, so the STATE is right and only the reason text changes.
    - No other consumer compares a short hash as text (searched for `.commit ==`, `[:7]` and `--short` across `adaptive_apex/`, `tools/` and `scripts/`).
  - **Clause (b) keeps the claim open.** The row's own consequence is the property: *"a short hash is a PREFIX of the commit id, not a fixed string ... a growth of the repository, not any change to a claim, flips BUILT-AND-VERIFIED rows"*. Growth has a second effect the equality fix does not touch. A cited prefix that later matches a second object becomes AMBIGUOUS. `git show <prefix>` gives no type hint, so a collision with ANY object (blob or tree, not only a commit) fails it. `_commit_touches` then returns None with no message, and the named commit silently names nothing. **That residual is CL-360's mechanism, still live.**
- **CL-453.** The claim and quote are in the row: `commit_guard.sync_worktree` ends with *"if fh.read() != before: return SyncResult(path, "RACED", ...)"*, then `tempfile.mkstemp`, the whole write, and `DR.replace(tmpf, full)`, with no lock.
  - **Step 2.** The docstring promises *"only if the file is byte-identical to what was read when the merge began"*. That holds at the instant of the re-read and not across the write and rename that follow.
  - **Step 4.** The ledger's writers, `tools/fold_pending/append_addendum.py` and `tools/fold_pending/note_under_addendum.py`, take `MILESTONE_LEDGER.md.lock` through `locked_append._lock`. The sync takes nothing. Confirmed by reading the code, **and reproduced (§9)**. The claim survives.
- **CL-533.** The claim and quote are in the row. Step 2: `safe_commit.plan` checks blobs, reverts, live-store classes, claims and (`commit_guard.census_regressions`) the in-place census, which reads sources as text and imports nothing. Step 5 (the store that records what happened): commits 0cd79a38 through 4481ef4f. **Reproduced (§9)**: HEAD at 0cd79a38 raises `TypeError` on `import tools.fold_clusters`. The claim survives.

## 2. Check what exists

- `tools/capability_inventory.py --check` for "importable", "landed tree", "imports at HEAD", "preflight", "sealed" and "unbound".
- `adaptive_apex/governance/deploy_gate.py` `preflight`/`static_findings` is static only (syntax and unbound module globals). It cannot see a `TypeError` raised by code that runs at import, which is CL-533's case. It is reused for nothing here, and duplicating it is not the fix.
- `adaptive_apex/governance/test_select.py` `import_time_edges` already computes the edges that run at import (function bodies stripped). **It is reused for the reverse-importer set.**
- `adaptive_apex/governance/locked_append.py` `_lock`/`_unlock` is the lock the ledger writers already take. **It is reused, not re-implemented.**
- `adaptive_apex/governance/sealed_suite.py` and `gate_copy.py` export whole trees for suites. They are too heavy for a per-commit check (§9: about 46 s just to import every library module).

## 3. Differential

- **CL-360.**
  - (a) The module compares text: refuted, it resolves through git (§1).
  - (b) Only the tests compared text: true, fixed by F22 on 2026-10-23.
  - (c) Growth can still flip a verdict through AMBIGUITY: true by construction. 0 of 20 repository commits cited in the register are ambiguous today (§9), so it is latent.
  - What separates them: `git cat-file --batch-check` over every cited hash, and reading `_commit_touches`.
- **CL-453.**
  - (a) The window is caught by RACED: refuted. RACED covers only the read-to-recheck span.
  - (b) The window is too small to matter: about 3 ms median, but silent, and it stretches to about 311 ms when `durable_replace` retries against a reader.
  - (c) The right lock is `pair_lock` (`.rwlock`): refuted. The ledger's appenders take `.lock`, and a lock nobody else takes serialises nothing.
- **CL-533.**
  - (a) A static check would catch it: refuted, `deploy_gate.static_findings` passes 0cd79a38 because the failure happens while a call runs at import.
  - (b) Import every module: catches everything that fails at import, but costs about 46 s a tree.
  - (c) Import the landed library modules plus their direct import-time importers: catches the incident at about 2 s.
  - What separates (b) and (c): the history replay in §9, which counts whether any newly-failing module in 150 commits lay outside (c)'s set.

## 4. Gap (R3)

- **CL-360.** What is missing: a cited reference that git cannot resolve to exactly one commit is never named. Today the named-commit path skips it silently and the row falls to the touch path or to "not verified" with a reason about something else. **The mechanism:** resolve each cited reference once, with the `^{commit}` peel so only commits compete, into RESOLVED (full id), AMBIGUOUS or ABSENT. Use the full id for every git call. Make an AMBIGUOUS citation say so in the verdict: *"cite more characters"*. An ABSENT one is still skipped, because the register legitimately cites vault commits. What it does that the check does not require: it names the cause, and the verdict no longer depends on how long git's abbreviation is.
- **CL-453.** What is missing: the merge-forward's final compare, write and rename are not serialised against the ledger's appenders. **The mechanism:** hold the target's `.lock` sidecar (the appenders' own lock, through `locked_append._lock`) from the final byte compare through the rename. The sidecar is taken whenever it already exists, and for the ledger always. A lock that cannot be had in the bound returns LOCKED, so the file is left as it is and no unlocked write happens. What it does beyond the check: it covers every file whose writers use the sidecar, not only the ledger.
- **CL-533.** What is missing: nothing on the commit route asks whether the tree it is about to land still imports the modules the commit touches. **The mechanism:** before `land`, materialise the would-be tree (HEAD plus the planned blobs, `.py` files under `adaptive_apex/`, `tools/`, `scripts/` and `config/`) into scratch. Import, in an isolated interpreter, every landed library module and every library module whose import-time edges reach one. Refuse a module that fails there and imports at HEAD (the same regressions-only rule as `census_regressions`), naming the module and the exception. One that already fails at HEAD is inherited and printed. What it does beyond the check: it covers any generator's output and any definition change, not only `fold_clusters`, and it names the module and the exception. The incident needed a blob build to find it.

## 5. Classification

None of the three touches money, a venue order, the universe or compliance, makes a §51 or §46.3 amendment, rewrites an append-only record, sends anything external, or puts a new number in a decision path. These are governance tools. The lock timeout and the import-check budget are operational bounds, chosen a priori (§10). Not parked.

## 6. Pre-mortem: "this failed in a month; why?"

- **CL-533.**
  - A landed module has side effects at import (it writes a store, reads the clock or spawns a process). Mitigation: import from a scratch export with a scrubbed environment and `AMOS_NO_LIVE_CLAUDE`, where `live_root` resolves to the scratch. An unguarded `tools/` script is never imported, only compiled.
  - The check is slow enough that sessions bypass the route. Bound: 2 to 4 s measured. Stated as a cost.
  - A module that imports differently on a machine without an optional package reads as a false refusal. Mitigation: regressions only, because the same interpreter runs both trees.
  - A failure only at CALL time is not seen. That is a stated limit, and the suite owns it.
- **CL-453.**
  - A writer that takes neither lock (a plain editor save) still races. That was out of scope before too, and is stated.
  - The lock is held across a `durable_replace` retry of up to about 311 ms, so appenders wait. Bounded and acceptable: their own timeout is 30 to 60 s.
- **CL-360.**
  - A vault hash cited in the register is mistaken for a repository miss. It reads ABSENT and is skipped exactly as today, with no new refusal.

## 7. Research, graded

| Grade | Source | What it says here |
|---|---|---|
| A | Ananthanarayanan et al., *Keeping Master Green at Scale*, EuroSys 2019 (Uber, SubmitQueue) | Changes that are green on their own can break the mainline once combined. Uber's iOS mainline was green about half the time before it. Their remedy is to build the would-be mainline state BEFORE landing. CL-533 is this case at small scale: a correct blob, a broken resulting tree. |
| A | Brun, Holmes, Ernst & Notkin, *Early Detection of Collaboration Conflicts and Risks*, IEEE TSE 2013 (Crystal) | Build and test conflicts are frequent, persist, and are invisible to textual merge. Speculative merging and building finds them early. |
| A | git documentation, `core.abbrev` (auto since git 2.11): the length scales with the approximate packed-object count, sized for about a 50% chance of one collision if every object were abbreviated | The 7-to-8 growth CL-360 measured is git's designed behaviour, so a short hash is a prefix with a shelf life. |
| A | The Open Group, `fcntl()` advisory locks; Gray & Reuter, *Transaction Processing* (lost update) | An advisory lock serialises only the writers that take it. Read, compare, then replace without the writers' lock is the textbook lost update. |
| B | Linux kernel, `Documentation/process/submitting-patches.rst`: cite at least 12 characters, because a short id *"may be safe today but ... may change five years from now"* (kernel.org sells nothing) | Practitioner policy built on the same growth argument. It shapes CL-360: an AMBIGUOUS citation should say "cite more", and the module must not depend on the length. |
| B | Hoare, *The Not Rocket Science Rule of Software Engineering*, 2014 (blog; Rust's bors, nothing sold) | "Automatically maintain a repository of code that always passes all the tests": test the result of the merge, not the branch. |
| B | Memon et al., *Taming Google-Scale Continuous Testing*, ICSE-SEIP 2017 (Google sells CI and cloud). **Argues the other way:** running everything before submit is unaffordable at scale, so they select and accept detection after submit. | It shapes the scope. The full import (46 s a tree) is rejected, and the targeted set is adopted on the replay's recall (§9). Behaviour after import stays with the suite and the nightly promotion. |
| E | Whether a targeted set misses a newly-failing module at import in practice | Pre-registered in §10 and measured over 150 commits. |

## 8. Reconciliation (code, vault, research)

- **CL-360.** The vault row says the module compares text. The code and its F22 note say it does not. The research (git, A) says the abbreviation grows by design. **Why they disagree:** a stale document. The row was written the day the tests went red, from the tests' asserts, and F22 fixed the tests two days later without closing the row. The reconciled picture is the residual of §4 (ambiguity), which none of the three had named.
- **CL-453.** All three agree. The code's docstring promises more than its last 3 ms deliver: an unbuilt intent.
- **CL-533.** The vault (the row) and the research (Uber, Crystal) agree. The code's route was built to prove BYTES (CL-103, CL-275, F21's revert refusal) and was never asked about the tree's behaviour. An unbuilt intent, and the literature's standard remedy.

## 9. Measured on this tree (derived from data, stores named)

- **CL-360.** Over the 22 distinct backticked hex references in vault `05-build/open-items.md`, `git cat-file --batch-check` gives 20 commits, 0 ambiguous and 2 missing (6f0f063, 95cdd3d). Both of the missing are vault commits (`git -C <vault> cat-file -t` reads commit), cited by CL-161 and CL-241. The object count is 3,518 loose plus 29,640 packed, and git abbreviates to 8. At 33k objects, a 7-character prefix collides with some object with probability about 33,000 / 2^28 ≈ 1.2e-4 per citation today, rising linearly with the object count.
- **CL-453** (scratch `measure_cl453.py`, temp repository, the live ledger untouched). A 75,000-line ledger, a blob commit's merge-forward, and an appender taking `.lock` inside the window:
  - The appended line is **LOST**, while the result reads `MERGED_UNION`.
  - The twin with no append keeps the peer's uncommitted addendum, as designed.
  - The window: a 7.3 MB write plus `durable_replace`, median 2.9 ms and max 4.2 ms over 20 runs. The merge itself takes 0.42 s, and that span is covered by RACED.
- **CL-533** (scratch `measure_cl533.py`, `git archive` of each commit into scratch):
  - At 0cd79a38~1, `tools.fold_clusters` imports OK. At 0cd79a38 it raises `TypeError: Cluster.__init__() got an unexpected keyword argument 'founded_on'`. At 4481ef4f~1 it still fails, and at 4481ef4f it is OK. That is the row's 0cd79a38-to-4481ef4f span, reproduced.
  - Cost: about 2 s export and 0.13 s import per tree.
  - Importing every library module (820) takes 46 s a tree. Four modules fail at HEAD b7a988a3, inherited.
  - The targeted-set replay over 150 first-parent commits ending at b7a988a3 (scratch `targeted_150.jsonl`):
    - 70 commits landed no `.py` file and are skipped. 80 were checked.
    - Target-set size: median 4, max 128.
    - Export: median 2.6 s, max 4.4 s.
    - Import graph (`test_select.import_time_edges` over every library file): median 5.4 s, max 7.0 s. **This is the dominant cost.**
    - Import: median 0.2 s, max 1.5 s.
    - **Newly failing modules: 0 in 80.** No module in any target set failed even at its commit. The four HEAD failures of the full import lie outside every target set.
    - The window does not reach 0cd79a38, whose positive was measured separately above. The replay therefore measures cost and the false-refusal rate (0 of 80). It does not measure recall: one real positive is on record, and it is caught.

- **CL-533, the shipped function on the incident** (`landed_imports.check`, 2026-11-13, each commit replayed as a landing over its parent):
  - 0cd79a38: REFUSED, 8 modules, 7.1 s. It names `tools/fold_clusters.py` and its importer `scripts/mc_cluster_status.py`, both with `TypeError: Cluster.__init__() got an unexpected keyword argument 'founded_on'`.
  - 4481ef4f (the repair): CLEAN, 7 modules, 6.8 s. One module that also fails at its parent is printed as inherited and not refused.
  - This build's own landing: CLEAN, 12 modules, 3.8 s. The textual pre-filter of §11 took the cost from about 8 s to about 4 s.

## 10. Simulation

Pre-registered before the gate's first run. Bounds chosen a priori:

- the import check's budget is 120 s, after which the reading is UNMEASURED and the commit is not refused (a slow check must never block a landing);
- the lock bound is 60 s, the ledger appenders' own.

Invariants:

- **I1.** Every planted landed-tree import regression (a generator's keyword against an old definition; a definition change breaking a direct importer; a syntax error) is refused. Every healthy twin lands.
- **I2.** A module that fails at HEAD too is never refused.
- **I3.** An append made under `.lock` during a merge-forward is present afterwards, in every interleaving the gate drives (before the re-read, between the re-read and the rename, after it).
- **I4.** A cited prefix made ambiguous (planted: a repository holding two objects that share it) reads AMBIGUOUS, naming the prefix. The twin, an unambiguous citation, verifies as before. A vault hash reads ABSENT and changes no verdict.
- **I5.** The replay's targeted set catches every newly-failing module the full import catches, over the same commits.

Run on fixed seeds and a fresh seed.

**Results, 2026-11-13** (`scripts/mc_f21_ninth_fold.py`):

- **Healthy, fixed seeds 360, 453, 533 and fresh seed 20261113:** GREEN, 3 of 3 checks. 30 worlds a seed for the import arm; 12 merge-forwards a seed for the lock arm, with 0 lost at every interleaving.
- **Plant `--plant-no-hint`:** RED on I4 only. The blob-shared prefix does not resolve, and the commit pair reads ABSENT.
- **Plant `--plant-no-lock`:** RED on I3 only. The in-window append is lost 4 of 4 on every seed; the before-re-read and after-rename interleavings lose nothing, as RACED and ordinary appending predict.
- **Plant `--plant-landed-only`:** RED on I1/I5 only. A signature change with unlanded importers is not refused, while the full-import oracle finds them.
- **Scenarios the research covers that the gate checks:** a generator's output against an old definition (Uber's and Crystal's combined-state break), a definition change against unlanded importers, a syntax error, an inherited failure, both halves landed together, a lost update under an advisory lock, and both collision kinds git's abbreviation growth produces.
- **Not covered:** a failure only when a function is called; a deleted module's importers (stated in the module); a writer that takes no lock at all.

## 11. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none applies, because nothing statistical is judged. The replay's 150 commits are a recall measure of one check, and are reported as such.
- **Cost differences:** the commit route gets 2 to 4 s slower per commit carrying `.py` files. Measured and stated.
- **A settled ruling it re-opens:** none.
  - CL-103's stager proof, CL-275's census and F21's revert refusal stand.
  - ARCH-06 §28.D still places full behaviour on the promotion gate. This check covers import only.
  - It does not take the full suite back into the route, which CL-554 (addendum 1079) moved to the nightly.
- **An existing module it duplicates:** none. It reuses `test_select.import_time_edges`, `locked_append._lock` and `durable_replace`, and `deploy_gate`'s static preflight is a different question.
- **Breaks found:**
  - **Cost.** The first design's reverse-importer graph parsed every library file, which is about 5.4 s of an 8 s check.
    - Fix: pre-filter by a textual match on the landed module's dotted name or file stem before the AST pass. Only a file whose text names a landed module can have an import-time edge to it.
    - The build measures the new cost and keeps the AST pass as the decider.
  - **The export failed on small trees.** The gate's first run died with `git archive ... exited 141`: `tarfile` stops at the end-of-archive marker while git is still writing padding, and closing the pipe kills git. The 17 unit tests had passed, because the race needs a tree of a few files and unlucky timing. Fix: the pipe is drained before it is closed. Found by running the gate, not by reading the code.
  - **A Windows text pipe changed a planted blob's id.** `hash-object --stdin` fed through a text-mode pipe writes CRLF, so the planted blob no longer shared its commit's prefix. The helpers now send bytes.
  - **I5 cannot be measured on history.** The 150-commit window holds no positive. I5 becomes a gate arm on planted definition changes instead, and it is stated as such, not claimed as a recall measurement.

## 12. Plant first

`tests/test_f21_ninth_fold.py`, 17 tests. The two collisions were found offline by pure hashing (`cl360 plant commit 10721` and `cl360 plant commit 11463` share `21a6f40`; the blob `cl360 blob 287769890` shares `22afc45` with the commit `cl360 plant target`, after 287,769,890 tries).

- **CL-360.** Plant: `test_cl360_a_prefix_shared_with_a_blob_still_resolves_to_its_commit`, which also asserts inside the test that the pre-fix lookup (`git show <prefix>`) fails on that repository. Twin: `test_cl360_twin_an_unshared_prefix_resolves_as_before`.
- **CL-453.** Plant: `test_cl453_an_append_in_the_merge_forward_window_survives`. Its construction was run on the pre-fix code in §9 and lost the line. Twin: `test_cl453_twin_no_append_merges_exactly_as_before`.
- **CL-533.** Plant: `test_cl533_a_generated_keyword_the_landed_tree_cannot_take_is_refused`. Pre-fix, no code on the route imported anything, and the real incident commit landed. Twin: `test_cl533_twin_the_same_landing_carrying_both_halves_is_clean`.

**Agreement:** the three legs agree on all three rows. Research says a combined tree must be checked before it lands, an advisory lock binds only writers that take it, and a short id is a prefix that ages. Our stores show each fault live: the 0cd79a38 span, the lost append in a temp repository, and git's own 7-to-8 growth. The simulation holds I1 to I5 on four seeds, and each plant breaks exactly its own invariant. Where they DISAGREE: the vault row for CL-360 named a comparison in the module that the code never made (a stale row, §8), and the replay could not measure recall on history because the window holds no positive (§11), so I5 rests on planted worlds and one real incident.

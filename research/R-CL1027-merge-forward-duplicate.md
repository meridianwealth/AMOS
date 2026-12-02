# R-CL1027 — the merge-forward after a `--blob` landing keeps a line twice when the working copy held it at another point (F119 / CL-1027)

Session A14, worktree wt-A14, 2026-12-02. Row logged by A10 from the CL-1025 landing (vault 209945e1).

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/commit_guard.py` `_sync_once`, the
clean branch: `merged = r.stdout.decode("utf-8", "replace")` then `how = "MERGED"`, with no check that
a line both sides inserted is held once. The `_exact_combination` check, whose own docstring says "a
line both sides inserted identically is counted once, as git counts an identical change", runs only
on the conflicting branch (`if merged is None or not _exact_combination(...)`).

1. **Our own data.** A10's measurement (the row's evidence cell): the door wrote CL-1025 at working
   copy line 1622; the blob put it at HEAD line 1607; `safe_commit` printed "working tree
   05-build/open-items.md: MERGED"; the copy then held the row twice and
   `tests/test_one_register.py::test_the_fault_log_parses_as_an_issuance_site` failed with "an id is
   parsed twice". Reproduced in this build's plant (§12) on HEAD 065d11ec: 4 failed, 2 passed.
2. **The docstring.** `_sync_once`: "A clean result is written only if it carries every line the
   commit added AND every line the working copy added (by multiset)". That is a floor (no line lost),
   not a ceiling: it never says a line is not held more often than both sides put it. The docstring
   is silent on the ceiling, and by clause (b) silence is not an explanation.
3. **Provenance and scope.** CL-238 built the merge-forward to keep peers' uncommitted lines; CL-737
   the closest base; CL-755 and CL-820 the endings. None scoped a line both sides inserted at
   different points.
4. **Who consumes.** Every reader of the vault working copy (`test_one_register`, the register
   parsers, `tools/register_order.py`), and the next working-tree landing of that file, which would
   commit the duplicate.

**Answered at step 2**: the docstring's guarantee is one-sided, and the defect survives the routing.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check` run 2026-12-02: "merge" 56 modules, "duplicate" 75,
"exact_combination" none (it is a private name). Of the governance hits, only `commit_guard.py`
runs `git merge-file` (Grep over `adaptive_apex`, `tools`, `scripts`: commit_guard plus two gate
scripts, `scripts/mc_cl737.py` and `scripts/mc_f21_ninth_fold.py`). `merged_correction.py` (F44) is
about a correction's two forms, `ledger_stage.py` about staging the ledger whole: neither merges.
The one ceiling mechanism is `commit_guard._exact_combination`, used only on the MERGED_UNION
branch; `_insertion_only_union` handles same-point insertions only. commit_guard's "SELF-DECLARED
PLACEHOLDER" flag is a word match in its docstring, not a seam for this.

## 3. Differential (step 4)

- **G1 (taken): the clean branch has no ceiling check.** Git keeps two non-overlapping insertions
  as two, exit 0. Separated by the plant: the same row inserted at the SAME point merges once (twin
  green on HEAD), at a different point twice (plant red on HEAD).
- **G2: the door writes the row at the wrong place in the copy.** If the door placed the row at its
  id's place, the two insertions would coincide. Rejected as THE gap: peers' uncommitted rows sit
  between, any writer (not only the door) can produce the shape, and the route is what reports
  MERGED over a doubled copy. G2 would move the symptom, not close it.
- **G3: the blob builder should place the row where the copy has it.** Rejected: HEAD's order is
  the record (by id), and the blob is built on HEAD, not on the copy.

## 4. Gap (R3)

**Missing:** a check that a line BOTH sides landed is held once after a clean merge, and a declared
action when it is not. **Today, in its absence:** the route writes the copy with the line twice and
reports MERGED; nothing names it; the next working-tree landing commits it.

**What the mechanism does that the check does not require:** it distinguishes the unambiguous case
(a NOVEL line, absent from the base, held exactly once by each side) from the ambiguous ones (a line
the base already holds, such as a code fence or a table rule, or a novel line either side holds more
than once). It repairs only the first, at HEAD's position, and NAMES the dropped copy in the result.
It refuses the second (UNVERIFIED, the copy left as it was, so `record_lacking` records it) rather
than drop by guess. A line the base already holds is left exactly as git merged it, as before.

## 5. Measured on our stores

Replay script `scratchpad replay_cl1027.py` (not committed; its outputs are carried here), on the
vault's own bytes, HEAD's `_sync_once` (065d11ec) against the build's:

- **CL-1025** (base a1cd02c8, commit 209945e1, the copy = base + a peer row + the CL-1025 row at the
  end): HEAD gives state MERGED, detail empty, the row held **2** times, the peer row kept. The
  build gives MERGED, the row held **1** time, the peer row kept, detail "1 line(s) the working copy
  held at another point than the commit kept once, at the commit's: '| **CL-1025** | ...'".
- **Twins on the register's last 40 landings** (copy = the commit + a peer row, and copy = the parent
  + a peer row; 80 pairs): **80 of 80 agree** byte for byte and by state, HEAD against the build;
  0 differ. Nothing else moved.

Exposure, derived from data: since 2026-11-02 the vault took 869 commits, 502 of them HEAD-plus-mine
by message; this repository 191. Every one passes through this merge-forward.

## 6. Classification (step 6)

None of the stop classes: no money, venue order, universe, compliance, §51/§46.3 amendment,
append-only rewrite (the working copy is merged forward, HEAD untouched) or external send. No new
number in a decision path: the rule has no threshold. Builds without a ruling.

## 7. Pre-mortem (step 7)

Assume it failed in a month. Why?
- **A real second copy was dropped.** Two writers each added the identical novel line on purpose
  in different places. Guarded: only a line held ONCE by each side and absent from the base; the
  drop is named in the result; HEAD keeps its copy, so no line HEAD holds is lost.
- **A short novel line** (a new heading both sides added) is merged once where two were meant.
  Same guard; LIMIT (a) below.
- **A moved line** (both sides moved a base line) still doubles. Out of scope: the base holds it,
  so it is left as git merged. LIMIT (b).
- **The second merge conflicts.** Then UNVERIFIED and the copy is left, not a wrong write.

## 8. Research (step 8)

Fetched 2026-12-02 by a research leg; quotes verbatim from the fetched text.

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| B | git-merge-file(1), git's own documentation (free software, sells nothing) | "A conflict occurs if both `<current>` and `<other>` have changes in a common segment of lines." "If the merge was clean, the exit value is 0." | Two insertions at separate points share no segment: no conflict, both kept, exit 0. Matches A10's measurement. |
| B | gitattributes(5), the `union` driver (same publisher; **argues the other way: keeping both needs a human check**) | "This tends to leave the added lines in the resulting file in random order and the user should verify the result." | Taking both sides is not safe unchecked. The route's MERGED was such an unchecked take. |
| B (peer-reviewed, no replication found) | Khanna, Kunal & Pierce, "A Formal Investigation of Diff3", FSTTCS 2007 | "a number of seemingly natural intuitions are incorrect in general." "Fact 4.4.2. Diff3 is not stable, even for non-conflicting runs." | A clean diff3 run is no proof the result is what either side meant: a ceiling check after a clean run is warranted. |
| B (peer-reviewed, no replication checked) | Kleppmann & Beresford, "A Conflict-Free Replicated JSON Datatype" (**argues the other way: never discard**) | "No user input should be lost due to concurrent modifications." | Why HEAD's copy is kept and the dropped one named; and why ambiguous cases are refused, not resolved. |
| B (peer-reviewed) | Apel et al., "Semistructured Merge", ESEC/FSE 2011 | "if two developers add independently two methods that are intended to be the same" ... "this mismatch goes unnoticed." | Line merge has no identity; only a key lets a tool call two additions one. Our condition (novel, once each side) is the line-level stand-in, and its limit is LIMIT (a). |
| B | PostgreSQL INSERT, ON CONFLICT (vendor docs, open source) | "Rows proposed for insertion should not duplicate each other in terms of attributes constrained by an arbiter index or constraint." | A keyed collision gets a DECLARED action or an error, never a silent double. |

No source read recommends a SILENT de-duplication; none recommends a silent double either. **Decided
on** the git specification (what the merge does) and the converging B sources: a declared action
(keep HEAD's, name it) for the unambiguous case, an error (UNVERIFIED) for the ambiguous. Nothing
leans on C. NOT USED: Mens 2002 (no full text), GNU diff3 manual (not fetched).

## 9. Reconciliation (step 9)

- **Code:** the clean branch has no ceiling; the union branch has one (`_exact_combination`).
- **Vault:** the CL-238 ruling asks the merge-forward to keep peers' lines and the commit's; the
  register's id is its natural key (`test_one_register`).
- **Research:** a clean line merge can still be wrong; a keyed collision needs a declared action.

**Why they disagree:** an **unbuilt intent**. `_exact_combination`'s rule ("a line both sides inserted
identically is counted once") was written for the conflict branch (F21) and never applied to the
clean one, where the shape only arises when the two insertions are apart.

## 10. Simulation leg (step 13)

No figure, threshold or policy moves. The store replay in §5 is the measurement.

**Simulation leg (planted run):** tests/test_cl1027_merge_forward_duplicate.py

## 11. Contract (step 11)

This row is a register row, not a health work order, so the contract is here. **Goes quiet:** a
`--blob` landing never leaves a novel line twice in the working copy while reporting MERGED.
**Must not move:** every other merge-forward outcome (§5 twins; the focused set). **By:** 2026-12-09.

## 12. Build (step 17)

`commit_guard._both_landed(base, ours, theirs)` returns (single, ambiguous). In `_sync_once`'s clean
branch: an ambiguous line held more often than either side put it → UNVERIFIED, copy left; a single
line held twice → merge again without the copy's own occurrence (HEAD's position kept), require a
clean merge holding each such line once, else UNVERIFIED; the result's detail names the line(s).
The second merge's input is written by the SAME private temp-file line `store_write_census`
already declares for `_sync_once` (NOT_RUN): a first draft used a new `open(...)` line, which
`tests/test_f98_store_writes.py` named as a new IN_PLACE site; caught at step 18 and rewritten.
Every later proof (`_added` floors, `_encode_preserving`'s raw superset, the locked compare) runs
unchanged on the result. `tools/safe_commit.py` prints the detail with the state (end-to-end test).

Tests `tests/test_cl1027_merge_forward_duplicate.py`: plant
`test_red_plant_a_row_the_copy_holds_at_another_point_is_kept_once`, twin
`test_green_twin_a_row_the_copy_holds_at_the_commits_point_merges_as_before`, plus the base-held
line left as merged, the ambiguous refusal, CRLF endings, and the route end to end. HEAD 065d11ec:
4 failed, 2 passed (the twin and the base-held case green). Build: 6 passed.

## 13. Proof (step 18)

Focused set (`tools/suite_time.py focused --paths adaptive_apex/governance/commit_guard.py`, 11 files, selector test-select-4 direct with the loop census). BEFORE, HEAD's `commit_guard` loaded through a scratch pytest plugin: 147 collected, 142 passed, 5 failed: the 4 CL-1027 plants (RED as planted) and `test_f98_store_writes::test_no_standing_loop_rewrites_a_store_in_place`, which reads source from DISK and so read the first draft's new write in both runs (it is the census finding fixed below). AFTER, final bytes: 147 collected, 147 passed. An intermediate after-run failed `test_cl836_reverify_live_head::test_twin_an_untouched_surface_still_reads_unchanged_on_a_behind_tree` on a git 'unable to write ... Permission denied' in its temp repository under load; alone it passed (1 collected, 1 passed), and it passes in the final run. Plant and twin: HEAD 065d11ec 4 failed 2 passed; build 6 passed.

## 14. Break-test (step 14)

- Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no
  figure is fitted or chosen).
- A settled ruling it re-opens: none. CL-238's "keep every line either side added" floor still
  holds; the ceiling is new and counts a line both sides landed once, as `_exact_combination`
  already does.
- An existing module it duplicates: `_exact_combination` was considered as the gate and NOT used on
  the clean branch: it counts a base-held line inserted by both sides once, so it would refuse (or
  drop) two real code fences. `_both_landed` is the narrower test, and the union branch is unchanged.

**LIMITS.** (a) A novel line each side added once, on purpose, in two places is kept once (at HEAD's),
and named. (b) A base line both sides MOVED to different points is left as git merged.

**Agreement:** code, vault and research agree a keyed row must not be doubled silently and that a
peer's line must never be lost; the research DISAGREES with any silent resolution, which is why the
repair is named in the result and every ambiguous case is refused rather than resolved.

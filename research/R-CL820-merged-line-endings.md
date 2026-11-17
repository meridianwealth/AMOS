# R-CL820 — a line the merge-forward brings in takes the COMMIT's ending (F21, CL-820)

Session A5, worktree wt-A5, 2026-11-17. Logged by A5 through the door: vault c352f587, FAULT_CLASS
K05. It was found while break-testing the CL-755 pair for the F168 four-step redo
(research/R-F168-four-step-redo.md, step 1, Q8). This is a defect in my own CL-755 build
(4d7969bf).

## 1. Route (R4)

**The claim:** the merge-forward re-terminates the lines a commit brings in.

FILE and QUOTE: `adaptive_apex/governance/commit_guard.py` `_encode_preserving` (at 4d7969bf),
docstring: *"a line the merge brought in takes the file's majority ending (what the whole file
was re-encoded to before)"*. The code: `ends = [dominant] * len(m_text)`, overridden only for
lines aligned to the working copy.

1. Our own data: the shared tree's ledger against HEAD 7d45fd94. `git diff --numstat` reads
   103 / 103, which is endings only with no text change.
2. The docstring says it outright: merged-in lines take the majority ending. It is a stated
   choice, not an accident of the code.
3. Provenance and scope: CL-755 R-CL755 §3 claims *"the shared copy stops drifting at the
   source"*. The scope of that claim was lines the copy already held. It never covered lines the
   commit brings.
4. Consumer: the zero-tolerance guard (`safe_commit.plan`, CL-755) REFUSES a working-tree commit
   whose kept lines are re-terminated against HEAD. The drift therefore becomes a refusal for the
   next session to commit from the shared tree.
5. The store of what happened: `git blame` puts 102 of the 103 lines in A1's 6ae57594 (CL-771
   CARRIES), stored LF in HEAD and CRLF on disk.

The claim SURVIVES. Clause (a) applies: the docstring and §3's "stops drifting at the source"
contradict each other, and that contradiction is the finding.

## 2. Check what exists

`capability_inventory --check "line ending"`, as in R-CL755 §11: nothing outside
`safe_commit.raw_lines` / `byte_change` reads terminators. `safe_commit._checkout_bytes` already
gives the bytes git itself would check out (F140 / CL-598). It is reused here, not duplicated.

## 3. Differential

- **G1 — merged-in lines take the majority ending** (`_encode_preserving`). Evidence: the
  docstring above, and the replay in §8.
- **G2 — a writer outside the route re-terminated the lines** (an editor, or Obsidian).
  Separating evidence: the drifted lines are EXACTLY one commit's added lines (102 of 103 blame
  to 6ae57594), and the replay of `_encode_preserving` on 6ae57594's parent reproduces the
  drift. An outside writer would not pick one commit's lines.
- **G3 — the commit itself stored the wrong ending.** Separating evidence: HEAD holds them LF
  and the copy CRLF. The commit is the reference and the copy is what moved.

G1 is the gap.

## 4. Gap (R3)

**Missing:** the merge-forward never reads the COMMITTED bytes, only the CR-folded committed
text, so it cannot know a new line's ending.

**Today:** every merged-in line takes the copy's majority ending. In a CRLF-majority ledger,
each LF-stored line a peer commits from a worktree arrives re-terminated in the shared copy,
and the next working-copy commit from there is refused.

**What the mechanism does that the check does not require:** it uses the bytes GIT would check
out (`--filters`), not the stored blob. So for an LF-stored text file on an autocrlf machine,
the merged-in line takes the CRLF git would write, and the copy matches a fresh checkout byte
for byte. The guard (blob to blob, after git's clean filter) would pass either way, but `git
diff` would not be clean. Lines the copy already held keep their own ending, so CL-755's half
stands.

## 5. Classification

Governance tooling (the commit route's merge-forward). It touches no money, venue order,
universe, compliance, §51 or §46.3, and makes no external send. It introduces no new number and
rewrites no append-only record: it writes fewer re-terminations, never more. Within the
delegation interval.

## 6. Pre-mortem

- **The committed bytes and the merged text do not line up.** The route reads committed text in
  universal-newline mode, so a lone-CR line splits in two, and an exact whole-file compare
  never held on the ledger. That was measured: the first version of this fix required equality
  and fell back on the route test. Answer: alignment on line TEXT, where an unmatched line takes
  no ending from the commit.
- **A line in both the copy and the commit, with different endings.** The copy's ending wins
  (CL-755's rule, kept). Planted: `test_twin_the_copys_own_lines_keep_their_endings`.
- **Speed on the ledger.** `align` trims the common head and tail. The incident replay over
  105k lines runs inside the test.

## 7. Research

The four-step note's step 2 quotes RFC 9413 §4.2: *"Tolerating unexpected input instead
conceals problems, making it harder, if not impossible, to fix them later"*. That is why the
fix is at the source and the guard is not loosened. It also quotes git-config `core.safecrlf`:
*"committing a file followed by checking out the same file should yield the original file in
the work tree"*. That is the property this fix gives the shared copy for merged-in lines:
it equals the checkout.

## 8. Measured on this tree

The incident replayed on git's own record. 6ae57594's parent's ledger bytes were taken as the
copy, then merged forward over 6ae57594:
- with the fix, the result is 6ae57594's bytes exactly;
- with CL-755's majority rule, `byte_change` reads at least 100 lines re-terminated.

The live measurement was 103 on the shared tree, 102 of them 6ae57594's lines.

## 9. Simulation

No figure or threshold moves, so there is no `mc_` gate. The replay in §8 is the simulation,
on git's own bytes.

## 10. Plants

`tests/test_cl820_merged_line_endings.py`, 8 nodes.

On HEAD 5e3a4aa5's code, run in a `git archive` export:
- 6 fail: the plants, plus the unit twins, which raise on the new keyword;
- the route twin `test_twin_a_crlf_line_through_the_route_stays_crlf` passes;
- the incident replay skips, because the export has no object store.

On the fix: 8 of 8 pass.

The RED plants are:
- `test_plant_a_merged_in_lf_line_keeps_the_commits_lf`;
- `test_plant_the_route_merges_forward_with_the_commits_endings`;
- `test_plant_a_clean_copy_is_brought_to_head_byte_for_byte`;
- `test_plant_the_incident_replays_clean_on_gits_record`.

**One existing assertion changed, by function identity:**
`tests/test_cl755_eol_guards.py::test_plant_the_merge_forward_keeps_each_lines_own_ending`
asserted `+ 2` CR, two new CRLF lines. That count pinned the defect: the commit's LF line came
back CRLF. It now asserts `+ 1`, plus the line's own LF. The old text is struck in a comment
beside it. The file still collects 13.

## 11. Break test (the seven)

- Reused holdout, hindsight labels, small N: not applicable. There is no parameter, and the
  incident is replayed, not fitted.
- Uncounted trials: two designs. Exact-text-guarded failed on lone-CR lines; aligned is
  shipped. Both are reported in §6.
- Cost differences: none.
- A settled ruling it re-opens: none. CL-755's zero tolerance (sent back for the four steps,
  still in force) is untouched, and this removes a false refusal it caused.
- An existing module it duplicates: none. It reuses `_checkout_bytes`, `raw_lines` and `align`.

**Agreement:** the code (its own docstring), the record (blame on 6ae57594) and the research (RFC
9413, safecrlf) agree. The route made the drift, and the copy should equal git's checkout.
Nothing disagrees.

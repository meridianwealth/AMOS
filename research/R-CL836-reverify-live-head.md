# R-CL836 — the claim's build-start re-verify reads a behind tree's own HEAD and says "unchanged" about a file a peer changed

Session A10, worktree wt-A10, 2026-11-18. F119-S28-RELEASE-FLOW, row CL-836 (K04). Logged by
me at 549d2008 (vault ce5f4ceb) during CL-737.

## 1. Route (R4)

The claim, with its file and quote: `tools/fold_claim.py` `_print_reverify`, through
`adaptive_apex/governance/safe_commit.py` `changes_since(repo, p, since)`, reads
`git log since..HEAD` in the CLAIMING tree. Measured 2026-11-18 ~14:40Z on wt-A10 at 800bc5ee,
60 commits behind. It printed *"adaptive_apex/governance/commit_guard.py: unchanged since
research"*, while 9d83837d (F21 / CL-820) had changed that file by 34 lines at the live head.

- Step 2 (its own docstring): *"BUILD-START RE-VERIFY for one surface file, WHOLE — never scoped
  ... a scoped re-verify lets stale research reach a build uncaught"*. Its purpose is that the
  builder sees every peer change. A behind tree defeats that.
- Step 4 (consumers): `fold_claim.py` claim (line 360) and the `reverify` verb (line 231).
- Step 6: CL-750's `_behind_note` already tells a behind tree to sync. That is a separate line,
  and the per-file lines still state the opposite of the truth.

Contradiction between two owners: the behind note says "you are behind", while the re-verify
says "unchanged". That contradiction is itself the finding (R4 clause a).

## 2. Check what exists

- `changes_since` has one other caller, `tests/test_wave_claims.py:418`.
- `adaptive_apex/governance/live_root.py` (`live_root`, `_git_head`) already resolves the live
  head; `_behind_note` uses it. That is reused, not duplicated.

## 3. Differential

- **G-a. The re-verify's range ends at the wrong commit.** It ends at the tree's HEAD, not the
  live head.
- **G-b. A behind tree should not claim at all.** That is a refusal policy. CL-750 ruled the
  verdict independent of the tree's position ("the sitting is read live"), so a refusal would
  re-open it, and the claim must stay grantable while research runs.

Separated by the row's own words ("states the opposite of the truth") and by CL-750's ruling.
The defect is what the lines SAY, not whether the claim is granted. G-a stands.

## 4. Gap (R3)

**Missing:** the re-verify has no notion of the live head. **What happens today:** a builder on
a behind tree reads "unchanged" for files peers changed, designs on the wrong bytes, and finds
out at the commit route, late.

## 5. Measured on our stores

The row's own measurement at 14:40Z is above. Again today: the claim for CL-836 itself, taken at
2026-11-18 ~18:30Z, printed *"NOTE: this tree is 49 commits behind the live head adc239d8"*.
`git log HEAD..adc239d8 -- tools/fold_claim.py` named 1490f7b5 (A5, 2 lines), and the re-verify
would have called that file unchanged.

## 6. Classification

The change is to what a tool PRINTS. It moves no money, order, universe, compliance, amendment,
append-only rewrite, external send, or number. No ruling is needed.

## 7. Pre-mortem

- **(i)** The live head is not in the tree's object store, as with a clone and not a worktree.
  Answer: this is SAID ("this tree's HEAD only: the live head was not read, ..."), never
  silently replaced. Test `test_an_unreadable_live_head_is_said_never_silent`.
- **(ii)** The tree is AHEAD of the live head (its own unlanded commits). Answer: then it reads
  its own HEAD, as before (`merge-base --is-ancestor live HEAD`).
- **(iii)** The uncommitted names would be read against the live head and show peers' lines as
  "uncommitted". Answer: the uncommitted diff stays against the tree's own HEAD (test
  `test_changes_since_reads_up_to_a_named_commit`).

## 8. Research

This is the estate's own tool. The relevant external fact is git's (A, official documentation):
git-worktree(1), read from the installed copy at `/mingw64/share/doc/git-doc/git-worktree.html`:
*"A git repository can support multiple working trees, allowing you to check out more than one
branch at a time. With git worktree add a new working tree is associated with the repository"*,
and *"some refs are shared between all worktrees, but others are specific to an individual
worktree. One example is HEAD"*. One repository means one object store, which is why the live
head resolves in a worktree; the test world uses a real `git worktree add` to show it. The opposing view is that a clone does not share the store, which
is pre-mortem (i), handled by saying so.

## 9. Reconciliation

- **Code:** the range ends at the tree's HEAD.
- **Vault:** the row says the re-verify exists so the builder reads every peer change.
- **Research:** worktrees share objects, so the live head is readable.

They disagree because of an unbuilt intent: the re-verify predates worktrees (§28.F, addendum
932), when every claim ran in the live tree.

## 10. Simulation leg

No figure, threshold or policy moves. The behaviour is enumerated by tests over real git
worktrees:

- behind, with the surface changed by a peer;
- behind, with the surface untouched;
- at the live head;
- the live head unreadable;
- the range end with the uncommitted names unchanged.

## 11. Build

- `changes_since(..., upto=None)` reads committed changes up to `upto`.
- `fold_claim._reverify_end` returns the live head for a behind worktree (or None), with words
  that say which.
- `_print_reverify` passes it, and its header and "unchanged" lines name the live head.

**What it does that the check does not require (R3):**

- it says WHERE it read, on every header;
- it says so when it could not read the live head;
- it keeps the uncommitted comparison against the tree's own HEAD.

## 12. Proof

- The plant `test_plant_a_behind_tree_is_not_told_its_surface_is_unchanged` was RED on HEAD; its
  output read "m.py: unchanged since research".
- `tests/test_cl836_reverify_live_head.py`: 5. On HEAD, 4 failed and 1 passed.
- With `tests/test_wave_claims.py` and `tests/test_cl750_sitting_root.py`: 41 collected, 41 passed.
- The focused set is in the addendum.

**Agreement:** the code, the vault and the research agree on the purpose (every peer change seen
before a build). They disagree only on where the range ends, which this build settles.


## R-24 (c) graded leg, restated (dated addition, 2026-11-19, session A10)

*Added at amos-assistant's word after CL-863 (21097e96): `tools/r24_conformance.py` reads a graded row only when the GRADE is the row's first cell. The sources below are already in this note above, with their grades; they are restated here in that form, nothing is re-graded upward, and where an earlier grade sits above the A/B/C/E scale (addendum 411) it is corrected here and said.*

| Grade | Source | Quoted | Where above |
|---|---|---|---|
| B | git-worktree(1), installed copy /mingw64/share/doc/git-doc/git-worktree.html (the tool's official documentation; the git project sells nothing, but a manual is not peer-reviewed, so B, not the "A" written above) | "A git repository can support multiple working trees, allowing you to check out more than one branch at a time." | the external fact, above the build |
